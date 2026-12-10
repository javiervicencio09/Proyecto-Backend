from datetime import date
from decimal import Decimal
import re
from django.contrib.auth.models import User, Group
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from zonas.models import Zona
from propiedades.models import Propiedad, ReservaVisita
from usuarios.decoradores import obtener_rol_usuario


# ==============================================================================
# 1. MANTENEDOR N° 1: ZONAS INMOBILIARIAS
# ==============================================================================

NIVELES_DEMANDA_VALIDOS = ('Alta', 'Media', 'Baja')


class ZonaSerializer(serializers.ModelSerializer):
    total_propiedades = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Zona
        fields = ['id', 'nombre', 'destacado', 'nivel_demanda', 'total_propiedades']
        read_only_fields = ['id', 'total_propiedades']

    def get_total_propiedades(self, obj) -> int:
        total_anotado = getattr(obj, 'total_propiedades', None)
        if total_anotado is not None:
            return int(total_anotado)
        return obj.propiedades.count()

    def validate_nombre(self, value: str) -> str:
        nombre = value.strip()
        if len(nombre) < 3:
            raise serializers.ValidationError('El nombre de la zona debe tener al menos 3 caracteres.')
        return nombre

    def validate_destacado(self, value: str) -> str:
        destacado = value.strip()
        if len(destacado) < 3:
            raise serializers.ValidationError('El atributo destacado debe tener al menos 3 caracteres.')
        return destacado

    def validate_nivel_demanda(self, value: str) -> str:
        valor_normalizado = value.strip().capitalize()
        if valor_normalizado not in NIVELES_DEMANDA_VALIDOS:
            raise serializers.ValidationError(
                f"Nivel de demanda inválido. Valores permitidos: {', '.join(NIVELES_DEMANDA_VALIDOS)}."
            )
        return valor_normalizado


# ==============================================================================
# 2. MANTENEDOR N° 2: PROPIEDADES (SERIALIZERS DIFERENCIADOS POR PERFIL)
# ==============================================================================

TIPOS_PROPIEDAD_VALIDOS = (
    'Casa',
    'Departamento',
    'Terreno / Parcela',
    'Oficina / Comercial',
)


class PropiedadBaseSerializer(serializers.ModelSerializer):
    """
    Validador común para Propiedades. Aplica reglas de negocio y sanitización básica.
    """
    zona_nombre = serializers.CharField(source='zona.nombre', read_only=True, default=None)

    def validate_titulo(self, value: str) -> str:
        titulo = value.strip()
        if len(titulo) < 5:
            raise serializers.ValidationError('El título de la propiedad debe tener al menos 5 caracteres.')
        return titulo

    def validate_tipo(self, value: str) -> str:
        tipo = value.strip()
        if tipo not in TIPOS_PROPIEDAD_VALIDOS:
            raise serializers.ValidationError(
                f"Tipo de inmueble inválido. Valores permitidos: {', '.join(TIPOS_PROPIEDAD_VALIDOS)}."
            )
        return tipo

    def validate_precio(self, value: str) -> str:
        precio = value.strip()
        if len(precio) < 2:
            raise serializers.ValidationError('Debes indicar un precio válido (ej. 4.500 UF o $95.000.000).')
        return precio

    def validate_habitaciones(self, value: int) -> int:
        if value < 0 or value > 100:
            raise serializers.ValidationError('El número de habitaciones debe estar entre 0 y 100.')
        return value

    def validate_banos(self, value: int) -> int:
        if value < 0 or value > 100:
            raise serializers.ValidationError('El número de baños debe estar entre 0 y 100.')
        return value


class PropiedadPublicSerializer(PropiedadBaseSerializer):
    """
    Serializer para Perfil Usuario (Supervisor / Administrativo / Otros).
    Oculta datos financieros internos (comision_agencia).
    """
    class Meta:
        model = Propiedad
        fields = [
            'id',
            'titulo',
            'tipo',
            'precio',
            'habitaciones',
            'banos',
            'descripcion',
            'zona',
            'zona_nombre',
        ]
        read_only_fields = ['id', 'zona_nombre']


class PropiedadAdminSerializer(PropiedadBaseSerializer):
    """
    Serializer para Perfil Administrador.
    Incluye todos los campos de la entidad más la información financiera sensible (comision_agencia).
    """
    class Meta:
        model = Propiedad
        fields = [
            'id',
            'titulo',
            'tipo',
            'precio',
            'habitaciones',
            'banos',
            'descripcion',
            'zona',
            'zona_nombre',
            'comision_agencia',
        ]
        read_only_fields = ['id', 'zona_nombre']

    def validate_comision_agencia(self, value: Decimal) -> Decimal:
        if value < Decimal('0.00') or value > Decimal('100.00'):
            raise serializers.ValidationError('La comisión de agencia debe estar entre 0.00% y 100.00%.')
        return value


# ==============================================================================
# 3. TRANSACCIÓN DEL NEGOCIO: RESERVAS DE VISITAS (PROTECCIÓN DATOS SENSIBLES)
# ==============================================================================

PATRON_TELEFONO = re.compile(r'^[0-9+\-\s()]{8,30}$')


class ReservaVisitaBaseSerializer(serializers.ModelSerializer):
    """
    Reglas transaccionales compartidas para Reservas de Visitas:
    - Prohibición de fechas pasadas.
    - Formato telefónico válido.
    - Prevención de solapamiento horario en visitas confirmadas sobre la misma propiedad.
    """
    propiedad_titulo = serializers.CharField(source='propiedad.titulo', read_only=True)
    zona_nombre = serializers.CharField(source='propiedad.zona.nombre', read_only=True, default=None)

    def validate_cliente_nombre(self, value: str) -> str:
        nombre = value.strip()
        if len(nombre) < 3:
            raise serializers.ValidationError('El nombre del cliente debe contener al menos 3 caracteres.')
        return nombre

    def validate_cliente_telefono(self, value: str) -> str:
        telefono = value.strip()
        if not PATRON_TELEFONO.match(telefono):
            raise serializers.ValidationError(
                'Ingresa un número telefónico válido (mínimo 8 caracteres; solo dígitos, espacios o +).'
            )
        return telefono

    def validate_fecha_visita(self, value: date) -> date:
        # Si es creación o si se está modificando la fecha respecto a la original, no permitir pasado
        if self.instance is None or self.instance.fecha_visita != value:
            if value < date.today():
                raise serializers.ValidationError('La fecha de visita no puede ser anterior a la fecha actual.')
        return value

    def validate(self, attrs):
        propiedad = attrs.get('propiedad', getattr(self.instance, 'propiedad', None))
        fecha = attrs.get('fecha_visita', getattr(self.instance, 'fecha_visita', None))
        hora = attrs.get('hora_visita', getattr(self.instance, 'hora_visita', None))
        estado = attrs.get('estado', getattr(self.instance, 'estado', 'Pendiente'))

        if propiedad and fecha and hora:
            # Evitar conflicto si ya existe una visita Confirmada en ese bloque horario
            qs_solape = ReservaVisita.objects.filter(
                propiedad=propiedad,
                fecha_visita=fecha,
                hora_visita=hora,
                estado='Confirmada',
            )
            if self.instance is not None:
                qs_solape = qs_solape.exclude(pk=self.instance.pk)

            if qs_solape.exists() and estado in ('Pendiente', 'Confirmada'):
                raise serializers.ValidationError(
                    {
                        'hora_visita': (
                            f"Ya existe una visita confirmada para '{propiedad.titulo}' "
                            f"el {fecha} a las {hora}."
                        )
                    }
                )
        return attrs


class ReservaVisitaUsuarioSerializer(ReservaVisitaBaseSerializer):
    """
    Serializer para Perfil Usuario (Supervisor / Administrativo / Otros).
    Permite registrar reservas recibiendo correo y teléfono en escritura (write_only),
    pero JAMÁS expone correos privados, teléfonos personales, notas internas ni datos
    del usuario creador en las respuestas JSON.
    """
    cliente_email = serializers.EmailField(write_only=True, required=True)
    cliente_telefono = serializers.CharField(max_length=30, write_only=True, required=True)
    comentarios = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = ReservaVisita
        fields = [
            'id',
            'propiedad',
            'propiedad_titulo',
            'zona_nombre',
            'cliente_nombre',
            'cliente_email',
            'cliente_telefono',
            'fecha_visita',
            'hora_visita',
            'comentarios',
            'estado',
            'fecha_creacion',
        ]
        read_only_fields = ['id', 'propiedad_titulo', 'zona_nombre', 'fecha_creacion']


class ReservaVisitaAdminSerializer(ReservaVisitaBaseSerializer):
    """
    Serializer para Perfil Administrador.
    Retorna la totalidad de los campos de la transacción, incluyendo datos personales
    y sensibles del cliente (correo privado, teléfono personal, comentarios) y auditoría.
    """
    creado_por_username = serializers.CharField(source='creado_por.username', read_only=True, default=None)
    creado_por_email = serializers.EmailField(source='creado_por.email', read_only=True, default=None)

    class Meta:
        model = ReservaVisita
        fields = [
            'id',
            'propiedad',
            'propiedad_titulo',
            'zona_nombre',
            'cliente_nombre',
            'cliente_email',
            'cliente_telefono',
            'fecha_visita',
            'hora_visita',
            'comentarios',
            'estado',
            'creado_por',
            'creado_por_username',
            'creado_por_email',
            'fecha_creacion',
        ]
        read_only_fields = [
            'id',
            'propiedad_titulo',
            'zona_nombre',
            'creado_por',
            'creado_por_username',
            'creado_por_email',
            'fecha_creacion',
        ]


# ==============================================================================
# 4. USUARIOS Y PERFILES (NUNCA EXPONE CONTRASEÑAS)
# ==============================================================================

ROLES_SISTEMA = (
    ('Administrador', 'Administrador'),
    ('Supervisor', 'Supervisor'),
    ('Administrativo', 'Administrativo'),
)


class RolUsuarioField(serializers.ChoiceField):
    """
    Campo personalizado que serializa el rol efectivo del usuario en lectura
    y valida la asignación de grupo de rol en escritura.
    """
    def get_attribute(self, instance):
        return obtener_rol_usuario(instance) or 'Sin Rol'


class PerfilUsuarioPublicoSerializer(serializers.ModelSerializer):
    """
    Vista reducida de perfil propio para usuarios no administradores.
    No expone contraseñas, correos electrónicos privados ni banderas internas de permisos.
    """
    rol = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'rol']
        read_only_fields = fields

    def get_rol(self, obj) -> str:
        return obtener_rol_usuario(obj) or 'Sin Rol'


class UsuarioAdminSerializer(serializers.ModelSerializer):
    """
    Serializer administrativo de usuarios (exclusivo Perfil Administrador).
    La contraseña solo se admite en escritura cifrada (write_only) y nunca se retorna.
    """
    rol = RolUsuarioField(choices=ROLES_SISTEMA, default='Administrativo')
    password = serializers.CharField(
        write_only=True,
        required=False,
        min_length=8,
        style={'input_type': 'password'},
        help_text='Contraseña del usuario (mínimo 8 caracteres; nunca se expone en respuestas JSON).'
    )

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'rol',
            'is_active',
            'date_joined',
            'last_login',
            'password',
        ]
        read_only_fields = ['id', 'date_joined', 'last_login']

    def validate_password(self, value: str) -> str:
        validate_password(value, self.instance)
        return value

    def create(self, validated_data):
        rol_nombre = validated_data.pop('rol', 'Administrativo')
        password = validated_data.pop('password', None)
        if not password:
            raise serializers.ValidationError({'password': 'Debes especificar una contraseña al crear un usuario.'})

        user = User(**validated_data)
        user.set_password(password)
        user.is_staff = rol_nombre == 'Administrador'
        user.save()

        grupo, _ = Group.objects.get_or_create(name=rol_nombre)
        user.groups.set([grupo])
        return user

    def update(self, instance, validated_data):
        rol_nombre = validated_data.pop('rol', None)
        password = validated_data.pop('password', None)

        for attr, val in validated_data.items():
            setattr(instance, attr, val)

        if password:
            instance.set_password(password)

        if rol_nombre:
            grupo, _ = Group.objects.get_or_create(name=rol_nombre)
            instance.groups.set([grupo])
            if not instance.is_superuser:
                instance.is_staff = rol_nombre == 'Administrador'

        instance.save()
        return instance
