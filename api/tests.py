from datetime import date, timedelta
from decimal import Decimal
from django.contrib.auth.models import Group, User
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from propiedades.models import Propiedad, ReservaVisita
from zonas.models import Zona


@override_settings(
    PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher']
)
class InmobiliariaAPIRestTestCase(APITestCase):
    """
    Batería integral de pruebas para la Evaluación Sumativa #4:
    - Autenticación JWT (obtención, renovación, rotación/blacklist y bloqueo sin token).
    - CRUD completo sobre Mantenedor 1 (Zonas), Mantenedor 2 (Propiedades) y Transacción (Visitas).
    - Control de acceso basado en roles (Administrador, Supervisor, Administrativo).
    - Protección de datos sensibles (financieros, correos privados, teléfonos y contraseñas).
    - Respuestas JSON estructuradas (200, 201, 400, 401, 403, 404) y disponibilidad de Swagger.
    """

    def setUp(self):
        cache.clear()

        # Grupos de roles
        self.grupo_admin = Group.objects.create(name='Administrador')
        self.grupo_supervisor = Group.objects.create(name='Supervisor')
        self.grupo_administrativo = Group.objects.create(name='Administrativo')

        # Usuarios por perfil
        self.admin_user = User.objects.create_user(
            username='admin_api',
            email='admin_privado@inmobiliaria.cl',
            password='PasswordSegura123!',
            first_name='Admin',
            last_name='General',
        )
        self.admin_user.groups.add(self.grupo_admin)

        self.supervisor_user = User.objects.create_user(
            username='supervisor_api',
            email='supervisor_privado@inmobiliaria.cl',
            password='PasswordSegura123!',
            first_name='Laura',
            last_name='Supervisora',
        )
        self.supervisor_user.groups.add(self.grupo_supervisor)

        self.operativo_user = User.objects.create_user(
            username='operativo_api',
            email='operativo_privado@inmobiliaria.cl',
            password='PasswordSegura123!',
            first_name='Pedro',
            last_name='Operador',
        )
        self.operativo_user.groups.add(self.grupo_administrativo)

        # Datos iniciales de negocio
        self.zona = Zona.objects.create(
            nombre='Avenida del Mar',
            destacado='Primera línea frente a la playa',
            nivel_demanda='Alta',
        )

        self.propiedad = Propiedad.objects.create(
            titulo='Departamento Costero La Serena',
            tipo='Departamento',
            precio='4.600 UF',
            habitaciones=3,
            banos=2,
            descripcion='Departamento amoblado con vista al océano.',
            comision_agencia=Decimal('3.25'),
            zona=self.zona,
        )

        self.visita = ReservaVisita.objects.create(
            propiedad=self.propiedad,
            cliente_nombre='María Fernanda Soto',
            cliente_email='maria.soto.privado@cliente.cl',
            cliente_telefono='+56 9 9988 7766',
            fecha_visita=date.today() + timedelta(days=5),
            hora_visita='10:30',
            comentarios='Dato sensible: cliente pagará 40% al contado.',
            estado='Confirmada',
            creado_por=self.admin_user,
        )

    def autenticar_con_jwt(self, username: str, password: str = 'PasswordSegura123!'):
        respuesta = self.client.post(
            reverse('api:token_obtain_pair'),
            {'username': username, 'password': password},
            format='json',
        )
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        token_acceso = respuesta.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token_acceso}')
        return respuesta.data

    # ==========================================================================
    # 1. PRUEBAS DE AUTENTICACIÓN JWT Y SEGURIDAD DE ACCESO
    # ==========================================================================

    def test_obtener_y_renovar_token_jwt_con_rotacion(self):
        tokens = self.autenticar_con_jwt('admin_api')
        self.assertIn('access', tokens)
        self.assertIn('refresh', tokens)

        # Renovar token usando refresh
        resp_refresh = self.client.post(
            reverse('api:token_refresh'),
            {'refresh': tokens['refresh']},
            format='json',
        )
        self.assertEqual(resp_refresh.status_code, status.HTTP_200_OK)
        self.assertIn('access', resp_refresh.data)
        self.assertIn('refresh', resp_refresh.data)

        # Verificar que el refresh token antiguo quedó invalidado en blacklist
        resp_reuso = self.client.post(
            reverse('api:token_refresh'),
            {'refresh': tokens['refresh']},
            format='json',
        )
        self.assertEqual(resp_reuso.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertTrue(resp_reuso.data['error'])
        self.assertEqual(resp_reuso.data['codigo_http'], 401)

    def test_endpoints_protegidos_rechazan_acceso_sin_token_con_401_json(self):
        self.client.credentials()  # Sin encabezado Authorization
        for ruta in [
            reverse('api:zona-list'),
            reverse('api:propiedad-list'),
            reverse('api:visita-list'),
            reverse('api:perfil_actual'),
        ]:
            resp = self.client.get(ruta)
            self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)
            self.assertTrue(resp.data['error'])
            self.assertEqual(resp.data['codigo_http'], 401)

    def test_token_jwt_adulterado_retorna_401_json(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer token.invalido.falso')
        resp = self.client.get(reverse('api:propiedad-list'))
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertTrue(resp.data['error'])

    # ==========================================================================
    # 2. MANTENEDOR N° 1: ZONAS (CRUD + CONTROL DE ROLES)
    # ==========================================================================

    def test_crud_zonas_y_restricciones_por_rol(self):
        # 1. Operativo puede consultar (GET), pero NO crear (403)
        self.autenticar_con_jwt('operativo_api')
        resp_get = self.client.get(reverse('api:zona-list'))
        self.assertEqual(resp_get.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_get.data['count'], 1)

        resp_post_denegado = self.client.post(
            reverse('api:zona-list'),
            {'nombre': 'San Joaquín', 'destacado': 'Barrio residencial', 'nivel_demanda': 'Alta'},
            format='json',
        )
        self.assertEqual(resp_post_denegado.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(resp_post_denegado.data['codigo_http'], 403)

        # 2. Supervisor puede crear (POST) y editar (PUT), pero NO eliminar (403)
        self.autenticar_con_jwt('supervisor_api')
        resp_post = self.client.post(
            reverse('api:zona-list'),
            {'nombre': 'San Joaquín', 'destacado': 'Zona oriente de alta plusvalía', 'nivel_demanda': 'Alta'},
            format='json',
        )
        self.assertEqual(resp_post.status_code, status.HTTP_201_CREATED)
        nueva_zona_id = resp_post.data['id']

        resp_put = self.client.put(
            reverse('api:zona-detail', args=[nueva_zona_id]),
            {'nombre': 'San Joaquín Oriente', 'destacado': 'Colegios y áreas verdes', 'nivel_demanda': 'Media'},
            format='json',
        )
        self.assertEqual(resp_put.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_put.data['nombre'], 'San Joaquín Oriente')

        resp_del_denegado = self.client.delete(reverse('api:zona-detail', args=[nueva_zona_id]))
        self.assertEqual(resp_del_denegado.status_code, status.HTTP_403_FORBIDDEN)

        # 3. Administrador sí puede eliminar (DELETE -> 200 JSON)
        self.autenticar_con_jwt('admin_api')
        resp_del = self.client.delete(reverse('api:zona-detail', args=[nueva_zona_id]))
        self.assertEqual(resp_del.status_code, status.HTTP_200_OK)
        self.assertFalse(resp_del.data['error'])
        self.assertEqual(resp_del.data['id_eliminado'], nueva_zona_id)
        self.assertFalse(Zona.objects.filter(id=nueva_zona_id).exists())

    # ==========================================================================
    # 3. MANTENEDOR N° 2: PROPIEDADES + PROTECCIÓN DE DATOS FINANCIEROS
    # ==========================================================================

    def test_proteccion_dato_financiero_comision_agencia_en_propiedades(self):
        # Perfil Usuario (Operativo y Supervisor) NO debe ver comision_agencia
        for usuario in ('operativo_api', 'supervisor_api'):
            self.autenticar_con_jwt(usuario)
            resp_usuario = self.client.get(reverse('api:propiedad-detail', args=[self.propiedad.id]))
            self.assertEqual(resp_usuario.status_code, status.HTTP_200_OK)
            self.assertNotIn('comision_agencia', resp_usuario.data)

        # Perfil Administrador SÍ visualiza comision_agencia
        self.autenticar_con_jwt('admin_api')
        resp_admin = self.client.get(reverse('api:propiedad-detail', args=[self.propiedad.id]))
        self.assertEqual(resp_admin.status_code, status.HTTP_200_OK)
        self.assertIn('comision_agencia', resp_admin.data)
        self.assertEqual(resp_admin.data['comision_agencia'], '3.25')

    def test_crud_propiedades_y_permisos(self):
        # Operativo puede crear (POST), pero no editar ni eliminar
        self.autenticar_con_jwt('operativo_api')
        resp_crear = self.client.post(
            reverse('api:propiedad-list'),
            {
                'titulo': 'Casa Familiar Peñuelas',
                'tipo': 'Casa',
                'precio': '5.100 UF',
                'habitaciones': 4,
                'banos': 3,
                'descripcion': 'Amplio patio y quincho equipado.',
                'zona': self.zona.id,
            },
            format='json',
        )
        self.assertEqual(resp_crear.status_code, status.HTTP_201_CREATED)
        prop_id = resp_crear.data['id']
        self.assertNotIn('comision_agencia', resp_crear.data)

        resp_edit_denegado = self.client.patch(
            reverse('api:propiedad-detail', args=[prop_id]),
            {'precio': '5.300 UF'},
            format='json',
        )
        self.assertEqual(resp_edit_denegado.status_code, status.HTTP_403_FORBIDDEN)

        # Supervisor puede modificar (PUT) y eliminar (DELETE)
        self.autenticar_con_jwt('supervisor_api')
        resp_put = self.client.put(
            reverse('api:propiedad-detail', args=[prop_id]),
            {
                'titulo': 'Casa Familiar Peñuelas Remodelada',
                'tipo': 'Casa',
                'precio': '5.400 UF',
                'habitaciones': 4,
                'banos': 3,
                'descripcion': 'Remodelación completa con piscina.',
                'zona': self.zona.id,
            },
            format='json',
        )
        self.assertEqual(resp_put.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_put.data['precio'], '5.400 UF')

        resp_del = self.client.delete(reverse('api:propiedad-detail', args=[prop_id]))
        self.assertEqual(resp_del.status_code, status.HTTP_200_OK)
        self.assertFalse(Propiedad.objects.filter(id=prop_id).exists())

    # ==========================================================================
    # 4. TRANSACCIÓN DEL NEGOCIO: VISITAS + PROTECCIÓN DE DATOS PERSONALES
    # ==========================================================================

    def test_proteccion_datos_sensibles_en_transaccion_visitas(self):
        # 1. Perfil Usuario (Operativo y Supervisor) NO visualiza correos privados, teléfonos ni notas
        campos_sensibles = ['cliente_email', 'cliente_telefono', 'comentarios', 'creado_por_email']
        for usuario in ('operativo_api', 'supervisor_api'):
            self.autenticar_con_jwt(usuario)
            resp = self.client.get(reverse('api:visita-detail', args=[self.visita.id]))
            self.assertEqual(resp.status_code, status.HTTP_200_OK)
            self.assertEqual(resp.data['cliente_nombre'], 'María Fernanda Soto')
            for campo in campos_sensibles:
                self.assertNotIn(campo, resp.data)

        # Verificar que un perfil no administrador no pueda inferir visitas buscando por email privado (?q=)
        self.autenticar_con_jwt('operativo_api')
        resp_busqueda_email = self.client.get(reverse('api:visita-list'), {'q': 'maria.soto.privado@cliente.cl'})
        self.assertEqual(resp_busqueda_email.data['count'], 0)

        # 2. Perfil Administrador SÍ visualiza todos los datos sensibles
        self.autenticar_con_jwt('admin_api')
        resp_admin = self.client.get(reverse('api:visita-detail', args=[self.visita.id]))
        self.assertEqual(resp_admin.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_admin.data['cliente_email'], 'maria.soto.privado@cliente.cl')
        self.assertEqual(resp_admin.data['cliente_telefono'], '+56 9 9988 7766')
        self.assertIn('40% al contado', resp_admin.data['comentarios'])
        self.assertEqual(resp_admin.data['creado_por_email'], 'admin_privado@inmobiliaria.cl')

    def test_crud_completo_y_validaciones_transaccion_visitas(self):
        # 1. Operativo agenda nueva visita (POST) -> se guarda en BD pero respuesta oculta sensibles
        self.autenticar_con_jwt('operativo_api')
        fecha_futura = (date.today() + timedelta(days=7)).isoformat()
        resp_post = self.client.post(
            reverse('api:visita-list'),
            {
                'propiedad': self.propiedad.id,
                'cliente_nombre': 'Jorge Valdivia Rojas',
                'cliente_email': 'jorge.privado@correo.cl',
                'cliente_telefono': '+56 9 5544 3322',
                'fecha_visita': fecha_futura,
                'hora_visita': '16:00',
                'comentarios': 'Requiere estacionamiento de visitas.',
            },
            format='json',
        )
        self.assertEqual(resp_post.status_code, status.HTTP_201_CREATED)
        nueva_visita_id = resp_post.data['id']
        self.assertNotIn('cliente_email', resp_post.data)
        self.assertNotIn('cliente_telefono', resp_post.data)

        # Verificar que sí se guardó correctamente en BD junto al usuario creador
        visita_bd = ReservaVisita.objects.get(id=nueva_visita_id)
        self.assertEqual(visita_bd.cliente_email, 'jorge.privado@correo.cl')
        self.assertEqual(visita_bd.creado_por, self.operativo_user)

        # 2. Validación de solape horario con visita Confirmada -> 400 Bad Request
        resp_solape = self.client.post(
            reverse('api:visita-list'),
            {
                'propiedad': self.propiedad.id,
                'cliente_nombre': 'Otro Cliente',
                'cliente_email': 'otro@correo.cl',
                'cliente_telefono': '+56 9 1234 5678',
                'fecha_visita': self.visita.fecha_visita.isoformat(),
                'hora_visita': '10:30',
            },
            format='json',
        )
        self.assertEqual(resp_solape.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(resp_solape.data['error'])
        self.assertEqual(resp_solape.data['codigo_http'], 400)

        # 3. Supervisor modifica estado de visita (PATCH -> 200 OK), pero no puede eliminar (403)
        self.autenticar_con_jwt('supervisor_api')
        resp_patch = self.client.patch(
            reverse('api:visita-detail', args=[nueva_visita_id]),
            {'estado': 'Confirmada'},
            format='json',
        )
        self.assertEqual(resp_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_patch.data['estado'], 'Confirmada')

        resp_del_supervisor = self.client.delete(reverse('api:visita-detail', args=[nueva_visita_id]))
        self.assertEqual(resp_del_supervisor.status_code, status.HTTP_403_FORBIDDEN)

        # 4. Administrador elimina registro transaccional (DELETE -> 200 OK JSON)
        self.autenticar_con_jwt('admin_api')
        resp_del_admin = self.client.delete(reverse('api:visita-detail', args=[nueva_visita_id]))
        self.assertEqual(resp_del_admin.status_code, status.HTTP_200_OK)
        self.assertFalse(ReservaVisita.objects.filter(id=nueva_visita_id).exists())

    # ==========================================================================
    # 5. PERFIL PROPIO, GESTIÓN DE USUARIOS, ERRORES 404 Y SWAGGER
    # ==========================================================================

    def test_endpoint_me_y_ocultamiento_de_contrasenas_y_correos(self):
        # Perfil Usuario en /api/me/ no expone password ni email privado
        self.autenticar_con_jwt('operativo_api')
        resp_me_oper = self.client.get(reverse('api:perfil_actual'))
        self.assertEqual(resp_me_oper.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_me_oper.data['rol'], 'Administrativo')
        self.assertNotIn('password', resp_me_oper.data)
        self.assertNotIn('email', resp_me_oper.data)

        # Operativo no puede acceder a /api/usuarios/ (403)
        resp_usuarios_denegado = self.client.get(reverse('api:usuario-list'))
        self.assertEqual(resp_usuarios_denegado.status_code, status.HTTP_403_FORBIDDEN)

        # Administrador puede listar/crear usuarios y nunca recibe el hash de password
        self.autenticar_con_jwt('admin_api')
        resp_usuarios = self.client.get(reverse('api:usuario-list'))
        self.assertEqual(resp_usuarios.status_code, status.HTTP_200_OK)
        for u in resp_usuarios.data['results']:
            self.assertNotIn('password', u)

    def test_recurso_inexistente_retorna_404_json_y_swagger_operativo(self):
        self.autenticar_con_jwt('admin_api')
        resp_404 = self.client.get(reverse('api:propiedad-detail', args=[99999]))
        self.assertEqual(resp_404.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(resp_404.data['error'])
        self.assertEqual(resp_404.data['codigo_http'], 404)

        # Swagger UI y OpenAPI Schema accesibles públicamente para poder usar Authorize
        self.client.credentials()
        resp_swagger = self.client.get(reverse('api:swagger_ui'))
        resp_schema = self.client.get(reverse('api:schema'))
        self.assertEqual(resp_swagger.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_schema.status_code, status.HTTP_200_OK)
