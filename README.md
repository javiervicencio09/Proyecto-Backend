# Portal Inmobiliario Coquimbo — Web & API RESTful
## Evaluación Sumativa #4 - Programación Back End (TI3V41)

**Institución:** INACAP - Sede La Serena  
**Docente:** Alex Díaz Araos  
**Estudiante:** Javier Vicencio Zamora  
**Semestre:** Primavera 2026  
**Repositorio:** [https://github.com/javiervicencio09/Proyecto-Backend.git](https://github.com/javiervicencio09/Proyecto-Backend.git)

---

## 1. Descripción General de la Solución

Plataforma integral desarrollada sobre **Django** y **Django REST Framework (DRF)** para la gestión inmobiliaria y atención comercial en la Región de Coquimbo. El proyecto extiende los mantenedores y transacciones web desarrollados en la Evaluación Sumativa #3, exponiendo ahora sus procesos de negocio mediante una **API RESTful segura, documentada con Swagger/OpenAPI y desplegada en Amazon EC2 (AWS)**.

### Componentes Principales:
- **Aplicación Web Corporativa:** Interfaz MVC con Django Templates, Bootstrap 5, paneles diferenciados por rol y recuperación de contraseña por código OTP de 5 dígitos.
- **API RESTful (`api/`):** Exposición en formato JSON de los mantenedores (**Zonas** y **Propiedades**), la transacción operacional (**Reservas de Visitas**) y administración de **Usuarios**.
- **Autenticación JWT (`SimpleJWT`):** Obtención, renovación con rotación automática, validación de tokens y lista negra (`token_blacklist`).
- **Control de Acceso por Roles (RBAC) y Protección de Datos Sensibles:** Serializers diferenciados que reservan la información financiera y personal sensible exclusivamente para el **Perfil Administrador**, ocultándola automáticamente al **Perfil Usuario**.
- **Documentación Interactiva Swagger / OpenAPI 3.0 (`drf-spectacular`):** Disponible en `/api/docs/` con soporte nativo para el botón **Authorize** (`Bearer <JWT>`) y ejemplos JSON reales.

---

## 2. Endpoints de la API RESTful

| Categoría | Método(s) | Ruta | Descripción | Acceso por Rol |
| :--- | :--- | :--- | :--- | :--- |
| **Swagger / OpenAPI** | `GET` | `/api/docs/` | Interfaz interactiva **Swagger UI** con botón *Authorize* | Público (lectura UI) |
| **Swagger / OpenAPI** | `GET` | `/api/schema/` | Esquema OpenAPI 3.0 (YAML / JSON) | Público |
| **Autenticación JWT** | `POST` | `/api/token/` | Obtener par `access` y `refresh` token | Público (credenciales) |
| **Autenticación JWT** | `POST` | `/api/token/refresh/` | Renovar `access` token y rotar `refresh` | Público (`refresh` vigente) |
| **Autenticación JWT** | `POST` | `/api/token/verify/` | Verificar firma y vigencia de un token | Público |
| **Mantenedor 1: Zonas** | `GET` | `/api/zonas/` y `/api/zonas/{id}/` | Listar y consultar zonas (`?q=`, `?demanda=`) | Autenticado (todos) |
| **Mantenedor 1: Zonas** | `POST`, `PUT`, `PATCH` | `/api/zonas/` y `/api/zonas/{id}/` | Crear y modificar zonas | Administrador, Supervisor |
| **Mantenedor 1: Zonas** | `DELETE` | `/api/zonas/{id}/` | Eliminar zona | Exclusivo Administrador |
| **Mantenedor 2: Propiedades** | `GET` | `/api/propiedades/` y `/api/propiedades/{id}/` | Listar y consultar propiedades (`?q=`, `?tipo=`, `?zona=`) | Autenticado (campos según rol) |
| **Mantenedor 2: Propiedades** | `POST` | `/api/propiedades/` | Registrar nueva propiedad | Admin, Supervisor, Operador |
| **Mantenedor 2: Propiedades** | `PUT`, `PATCH`, `DELETE` | `/api/propiedades/{id}/` | Modificar o eliminar propiedad | Administrador, Supervisor |
| **Transacción: Visitas** | `GET` | `/api/visitas/` y `/api/visitas/{id}/` | Consultar reservas (`?q=`, `?estado=`, `?propiedad=`) | Autenticado (campos según rol) |
| **Transacción: Visitas** | `POST` | `/api/visitas/` | Registrar nueva visita comercial | Admin, Supervisor, Operador |
| **Transacción: Visitas** | `PUT`, `PATCH` | `/api/visitas/{id}/` | Modificar agenda o cambiar estado de visita | Administrador, Supervisor |
| **Transacción: Visitas** | `DELETE` | `/api/visitas/{id}/` | Eliminar registro transaccional | Exclusivo Administrador |
| **Perfil y Usuarios** | `GET` | `/api/me/` | Consultar perfil asociado al token JWT activo | Autenticado (campos según rol) |
| **Perfil y Usuarios** | `GET`, `POST`, `PUT`, `DELETE` | `/api/usuarios/` | Gestión administrativa de cuentas y roles | Exclusivo Administrador |

---

## 3. Protección de Datos Sensibles por Perfil

| Entidad | Información Pública / Operacional (Visible por Perfil Usuario y Admin) | Información Sensible Protegida (Exclusiva Perfil Administrador) | Nunca Expuesta en API |
| :--- | :--- | :--- | :--- |
| **Propiedad** | `id`, `titulo`, `tipo`, `precio`, `habitaciones`, `banos`, `descripcion`, `zona`, `zona_nombre` | `comision_agencia` *(dato financiero interno %)* | — |
| **ReservaVisita** | `id`, `propiedad`, `propiedad_titulo`, `zona_nombre`, `cliente_nombre`, `fecha_visita`, `hora_visita`, `estado`, `fecha_creacion` | `cliente_email`, `cliente_telefono`, `comentarios`, `creado_por`, `creado_por_username`, `creado_por_email` | — |
| **Usuario (`User`)** | `id`, `username`, `first_name`, `last_name`, `rol` *(en `/api/me/`)* | `email`, `is_active`, `date_joined`, `last_login` | `password` *(hash cifrado, `write_only`)* |

---

## 4. Instalación Local y Despliegue en AWS EC2

### Ejecución en Entorno Local

```bash
# 1. Clonar repositorio y activar entorno virtual
git clone https://github.com/javiervicencio09/Proyecto-Backend.git
cd Proyecto-Backend
python -m venv entorno
# Windows:
.\entorno\Scripts\activate
# Linux / macOS:
source entorno/bin/activate

# 2. Instalar dependencias y preparar variables de entorno
pip install -r requirements.txt
cp .env.example .env

# 3. Ejecutar migraciones y cargar datos de demostración
python manage.py migrate
python manage.py crear_roles
python manage.py crear_usuarios_demo

# 4. Ejecutar las 36 pruebas automatizadas (Web + API RESTful)
python manage.py test

# 5. Iniciar servidor
python manage.py runserver
```

### Actualización en Instancia Amazon EC2 (AWS)

1. Conectarse por SSH a la instancia EC2 y entrar al directorio del proyecto.
2. Verificar en `.env` que `DJANGO_ALLOWED_HOSTS` incluya la IP pública o DNS de la instancia EC2 y que el **Security Group** en AWS permita tráfico TCP entrante en el puerto utilizado (ej. `8000` o `80`).
3. Ejecutar el script de actualización automatizada:
   ```bash
   bash deploy_ec2.sh
   python manage.py runserver 0.0.0.0:8000
   ```
4. Validar remotamente:
   - **Aplicación Web:** `http://<IP_PUBLICA_EC2>:8000/`
   - **Swagger UI:** `http://<IP_PUBLICA_EC2>:8000/api/docs/`
   - **Token JWT:** `POST http://<IP_PUBLICA_EC2>:8000/api/token/`

---

## 5. Usuarios de Demostración (Web y Swagger JWT)

| Usuario | Contraseña | Rol Django | Nivel en API |
| :--- | :--- | :--- | :--- |
| `admin_demo` | `admin123` | **Administrador** | **Perfil Administrador:** CRUD completo + acceso a datos sensibles y financieros. |
| `supervisor_demo` | `super123` | **Supervisor** | **Perfil Usuario (Supervisión):** Gestión de catálogo/estados sin ver datos sensibles. |
| `operativo_demo` | `oper123` | **Administrativo** | **Perfil Usuario (Operador):** Consultas y registro comercial sin ver datos sensibles. |

---

## 6. Recomendaciones de Seguridad Basadas en IA Aplicadas

Durante la codificación de la API RESTful se aplicaron las siguientes medidas de desarrollo seguro asistidas por herramientas de Inteligencia Artificial:

1. **Política de Acceso Cerrado por Defecto (*Deny by Default*):** Configuración de `DEFAULT_PERMISSION_CLASSES = ('IsAuthenticated',)` y autenticación exclusiva `JWTAuthentication` en la capa API para impedir accesos anónimos accidentales o conflictos CSRF con sesiones web.
2. **Rotación e Invalidación de Refresh Tokens:** Activación de `ROTATE_REFRESH_TOKENS = True` y `BLACKLIST_AFTER_ROTATION = True` con `token_blacklist`, inutilizando inmediatamente cualquier Refresh Token ya consumido.
3. **Serializers Diferenciados y Anti-Overposting:** Separación estricta entre serializers administrativos y públicos (`get_serializer_class()`), uso de `write_only=True` para contraseñas y datos de contacto al registrar visitas desde perfiles operativos, y `read_only_fields` en campos de auditoría (`creado_por`).
4. **Prevención de Inferencia por Búsqueda (`?q=`):** Bloqueo de búsqueda por correo electrónico privado en `ReservaVisitaViewSet` cuando el solicitante no posee perfil Administrador.
5. **Control de Tasa de Peticiones (*Rate Limiting*):** Implementación de `AnonRateThrottle` (`30/minute`) y `UserRateThrottle` (`120/minute`) frente a ataques de fuerza bruta sobre `/api/token/` y abuso de recursos.
6. **Manejo Seguro de Excepciones JSON y Limpieza de Logs:** Implementación de `custom_exception_handler` para estandarizar errores HTTP (`400`, `401`, `403`, `404`, `500`) sin exponer *stacktraces* internos (mitigación CWE-209) y eliminación de impresión de códigos OTP en salida estándar (mitigación CWE-532).
