# TurnoFácil

Sistema web de gestión y reservación de turnos desarrollado como proyecto final de **Programación de Computadoras IV** en la Universidad Interamericana de Panamá (UIP).

## Descripción

TurnoFácil facilita la organización de citas dentro de una institución. Permite a los clientes reservar servicios, consultar sus turnos y cancelar sus propias reservaciones. Los administradores pueden gestionar los turnos de todos los usuarios, agregar servicios y consultar el historial completo de reservaciones mediante la sección de Reportería.

El proyecto es un prototipo académico con una interfaz inspirada en la identidad visual de la UIP; no es una plataforma oficial de la universidad.

## Funcionalidades

### Cliente

- Registro, inicio y cierre de sesión.
- Consulta del catálogo de servicios activos.
- Reservación de citas indicando servicio, fecha, hora y notas opcionales.
- Consulta y cancelación de sus propios turnos.

### Administrador

- Reservación de turnos y consulta de los turnos activos de todos los usuarios.
- Creación de servicios con una duración de 5 a 480 minutos.
- Actualización de estados: pendiente, confirmado, atendido y cancelado.
- Acceso desde el panel a Reportería, una vista de consulta del historial completo.

Los turnos atendidos y cancelados dejan de aparecer en la tabla principal del administrador, pero permanecen almacenados en MySQL y se muestran en Reportería.

## Tecnologías utilizadas

| Tecnología | Versión / detalle | Propósito |
| --- | --- | --- |
| Python | 3.x | Lógica del backend |
| Flask | 3.1.0 | Servidor web, rutas y API REST |
| MySQL | Servidor relacional | Persistencia de datos |
| mysql-connector-python | 9.1.0 | Conexión entre Python y MySQL |
| PyJWT | 2.10.1 | Generación y validación de JWT |
| Werkzeug | 3.1.3 | Hashing y verificación de contraseñas |
| python-dotenv | 1.0.1 | Carga de variables de entorno |
| HTML5 y Jinja2 | — | Estructura y herencia de plantillas |
| CSS3 | — | Diseño visual y adaptación de la interfaz |
| JavaScript | Fetch API, async/await | Consumo de la API y actualización dinámica |
| Git y GitHub | — | Control de versiones y trabajo colaborativo |

## Arquitectura

La aplicación utiliza una **arquitectura monolítica modular** que combina el renderizado de plantillas del lado del servidor (SSR) mediante Flask y Jinja2 con una API REST que recibe y devuelve datos en formato JSON.

```mermaid
flowchart TD
    A[Usuario / navegador] --> B[HTML, CSS y JavaScript]
    B <-->|HTTP / JSON| C[Flask - app.py]
    C --- D[auth_middleware.py]
    E[config.py / variables de entorno] --> D
    E --> F[db.py]
    C <--> F
    F <-->|SQL| G[(MySQL - turnofacil_db)]
```

- **Presentación:** plantillas HTML, estilos CSS y JavaScript.
- **Aplicación:** Flask, endpoints, validaciones y control de acceso.
- **Datos:** MySQL, consultas SQL parametrizadas, relaciones y restricciones.

## Estructura del proyecto

```text
Proyecto_Final/
├── app.py
├── auth_middleware.py
├── config.py
├── db.py
├── requirements.txt
├── schema.sql
├── static/
│   ├── css/
│   │   └── style.css
│   ├── images/
│   │   └── logo-uip.webp
│   └── js/
│       └── app.js
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── dashboard.html
│   └── reportes.html
└── README.md
```

| Archivo | Responsabilidad |
| --- | --- |
| `app.py` | Rutas HTML, endpoints REST y operaciones sobre los datos. |
| `auth_middleware.py` | Validación de API Key, generación y verificación de JWT y control de roles. |
| `config.py` | Configuración de seguridad y conexión a MySQL. |
| `db.py` | Función reutilizable para establecer conexiones con MySQL. |
| `schema.sql` | Creación de la base de datos, tablas, restricciones y servicios iniciales. |
| `requirements.txt` | Dependencias de Python. |
| `templates/` | Plantilla base y vistas de acceso, dashboard y Reportería. |
| `static/` | Estilos, imágenes y JavaScript. |

## Instalación y ejecución

### 1. Requisitos previos

- Python 3 en una versión compatible con las dependencias del proyecto.
- MySQL Server instalado y en ejecución.
- MySQL Workbench (opcional, recomendado para importar el esquema).
- Git (opcional si se descarga el repositorio como ZIP).

Descarga o clona el repositorio y abre una terminal en la carpeta `Proyecto_Final`, donde se encuentran `app.py` y `requirements.txt`.

### 2. Crear el entorno virtual e instalar las dependencias

En Windows (PowerShell):

```powershell
py -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Si deseas activar el entorno virtual en PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

En Linux o macOS:

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
```

### 3. Configurar la base de datos

1. Inicia el servidor MySQL.
2. Abre `schema.sql` en MySQL Workbench y ejecuta el script completo una vez en una instalación nueva.
3. Comprueba que se haya creado la base de datos `turnofacil_db` con sus tablas `usuarios`, `servicios` y `turnos`.

El script incluye tres servicios iniciales:

| Servicio | Duración |
| --- | ---: |
| Consulta General | 30 minutos |
| Asesoría Técnica | 45 minutos |
| Revisión de Expediente | 20 minutos |

No es necesario ejecutar el script cada vez que se inicia Flask. Ejecutarlo repetidamente puede duplicar los servicios iniciales.

### 4. Configurar las variables de entorno

Crea un archivo llamado `.env` en la misma carpeta que `app.py` y `config.py` con el siguiente contenido de ejemplo:

```dotenv
SECRET_KEY=tu_clave_secreta_jwt
API_KEY=tu_api_key
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=tu_contrasena_mysql
DB_NAME=turnofacil_db
```

Sustituye los valores de ejemplo por los correspondientes a tu instalación de MySQL y genera claves propias. Para generar una clave aleatoria puedes utilizar `python -c "import secrets; print(secrets.token_hex(32))"` con el entorno virtual activo (o usar su ejecutable de Python directamente).

No compartas el archivo `.env` ni las credenciales reales en GitHub. Se recomienda agregar `.env`, `venv/`, `.venv/`, `__pycache__/`, `*.pyc` y `.vscode/` a `.gitignore`.

### 5. Iniciar la aplicación

Con el entorno virtual activo:

```bash
python app.py
```

En Windows también puedes ejecutarla sin activar el entorno virtual:

```powershell
.\venv\Scripts\python.exe app.py
```

Abre en el navegador: **http://127.0.0.1:5001/**

Para detener Flask, presiona `Ctrl + C` en la terminal. El servidor incluido es de desarrollo local, con `debug=True`.

## Base de datos

La base de datos `turnofacil_db` está formada por tres tablas relacionadas:

| Tabla | Información almacenada |
| --- | --- |
| `usuarios` | Identificador, nombre, correo único, hash de contraseña, rol y fecha de creación. |
| `servicios` | Identificador, nombre, duración en minutos e indicador de servicio activo. |
| `turnos` | Usuario, servicio, fecha, hora, estado, notas y fecha de creación de la reservación. |

```mermaid
erDiagram
    USUARIOS ||--o{ TURNOS : reserva
    SERVICIOS ||--o{ TURNOS : corresponde
```

- Un usuario puede tener múltiples turnos y un servicio puede estar asociado a múltiples turnos.
- `ON DELETE CASCADE`: al eliminar un usuario desde MySQL, también se eliminan sus turnos.
- `ON DELETE RESTRICT`: impide eliminar servicios con turnos asociados.
- `UNIQUE (servicio_id, fecha_turno, hora_turno)`: impide duplicar un turno para el mismo servicio en la misma fecha y hora exactas. La API responde con HTTP 409 ante este conflicto.

## API REST

La API recibe y devuelve información en formato JSON. Las solicitudes incluyen la cabecera `X-API-KEY` y, para las operaciones autenticadas, `Authorization: Bearer <token>`.

| Método | Endpoint | Acceso | Función |
| --- | --- | --- | --- |
| POST | `/api/auth/register` | API Key | Registrar un usuario y generar un JWT. |
| POST | `/api/auth/login` | API Key | Validar credenciales y generar un JWT. |
| GET | `/api/servicios` | API Key + JWT | Consultar servicios activos. |
| POST | `/api/servicios` | API Key + JWT + Admin | Crear un servicio. |
| GET | `/api/turnos` | API Key + JWT | Consultar todos los turnos (admin) o los propios (cliente). |
| POST | `/api/turnos` | API Key + JWT | Crear una reservación pendiente. |
| PATCH | `/api/turnos/<id>/estado` | API Key + JWT | Cambiar el estado de un turno; el cliente solo puede cancelar los propios. |

Rutas de navegación: `/` (acceso), `/dashboard` (panel principal) y `/reportes` (historial). El acceso a estas vistas se controla desde JavaScript; la API verifica la autenticación y los permisos de las operaciones protegidas.

## Seguridad y autenticación

- Las contraseñas se almacenan mediante hashing con Werkzeug, no como texto plano.
- Los JWT se firman con HS256 y tienen una vigencia de ocho horas.
- El frontend conserva el token y los datos de sesión en `localStorage` y los elimina al cerrar sesión.
- Los decoradores de Python centralizan la validación de API Key, JWT y roles.
- La API restringe la consulta de turnos por usuario y la creación de servicios al administrador.
- Las operaciones de escritura utilizan transacciones con `commit()` y `rollback()` ante errores de MySQL.

## Demostración de uso

1. Crea una cuenta de administrador y otra de cliente para las pruebas locales.
2. Ingresa como administrador y registra un servicio.
3. Cierra sesión e ingresa como cliente. Selecciona el servicio y reserva un turno.
4. Regresa al panel administrativo y cambia el estado del turno a confirmado o atendido.
5. Abre Reportería y verifica que el turno atendido permanezca en el historial aunque ya no aparezca en la tabla de turnos activos.

## Posibles mejoras a futuro

- Estadísticas, filtros y exportación de información en Reportería.
- Notificaciones y recuperación de contraseñas.
- Validación de solapamientos según la duración de los servicios y liberación de horarios cancelados.
- Corrección del formato de visualización de la hora.
- Protección de las rutas HTML desde el servidor y restricción del registro público de administradores.
- Refuerzo de la gestión de sesiones, dado que el JWT se almacena en el navegador y la API Key es visible en el HTML.

Estas mejoras no forman parte de la versión actual. El proyecto está destinado al desarrollo y a las pruebas académicas locales, no a un despliegue de producción.

## Integrantes

- Alain Oda Gallardo
- Nicol Yip
- Moises Arcia
- Juan Perez

**Universidad Interamericana de Panamá**  
Facultad de Ingeniería, Arquitectura y Diseño  
Materia: Programación de Computadoras IV  
Profesor: Abdel Gadiel Martínez Lassonde  
Diciembre de 2026
