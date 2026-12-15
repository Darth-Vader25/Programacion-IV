# Biblioteca Personal — Flask + Jinja2 + KeyDB + Celery + correo

Aplicación web para gestionar una biblioteca personal. Al **agregar** o **eliminar** un libro, la aplicación envía un correo de confirmación. El envío se hace en segundo plano con **Celery**, que usa **KeyDB** como broker de mensajes, para que la página responda sin esperar al servidor SMTP.

## Arquitectura

```
 Navegador
     │  POST /libros/nuevo
     ▼
 Flask (app.py) ──► KeyDB (datos: libro:<id>)
     │
     │  encolar tarea (apply_async)
     ▼
 KeyDB como broker (base lógica 1)
     │
     │  consumir tarea
     ▼
 Worker de Celery (tareas_correo.py) ──► Servidor SMTP ──► Correo
```

| Archivo | Responsabilidad |
|---|---|
| `app.py` | Rutas Flask. Guarda el libro y pide encolar el correo. |
| `notificaciones.py` | Lado Flask de la cola: publica la tarea y devuelve avisos si falla. |
| `celery_app.py` | Instancia de Celery con KeyDB como broker. |
| `tareas_correo.py` | Tareas de Celery: renderizan la plantilla y envían el correo. |
| `extensiones.py` | Instancia de `Flask-Mail` compartida por la app y el worker. |
| `templates/correos/` | Plantillas del correo en texto y HTML. |
| `crud.py`, `models.py`, `database.py` | Datos de los libros en KeyDB (sin cambios). |
| `config.py`, `.env` | Configuración de Flask, KeyDB, Celery y SMTP. |

## 1. Instalar KeyDB

```bash
docker run -d --name keydb -p 6379:6379 eqalpha/keydb:latest keydb-server --requirepass tu_clave --appendonly yes
docker exec -it keydb keydb-cli -a tu_clave ping
```
Debe responder `PONG`. KeyDB sirve tanto para los datos (base 0) como para las colas de Celery (base 1).

## 2. Instalar dependencias

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
```

Incluye Gunicorn, que se usa solo en producción.

## 3. Configurar .env

```bash
cp .env.example .env          # Linux / macOS
Copy-Item .env.example .env   # Windows (PowerShell)
```

Variables nuevas en esta etapa:

| Variable | Ejemplo | Descripción |
|---|---|---|
| `CELERY_BROKER_URL` | `redis://:tu_clave@localhost:6379/1` | KeyDB como broker. Incluye la contraseña y usa la base 1 |
| `MAIL_SERVER` | `smtp.example.com` | Servidor SMTP |
| `MAIL_PORT` | `587` | Puerto SMTP (587 con TLS, 465 con SSL) |
| `MAIL_USERNAME` / `MAIL_PASSWORD` | `usuario` / `contraseña` | Credenciales SMTP. Pueden quedar vacías si el servidor no pide autenticación |
| `MAIL_USE_TLS` | `True` | Cifrado STARTTLS |
| `MAIL_USE_SSL` | `False` | Cifrado SSL directo. No lo actives junto con TLS |
| `MAIL_DEFAULT_SENDER` | `biblioteca@example.com` | Dirección remitente |
| `MAIL_SUPPRESS_SEND` | `False` | `True` no envía correos; útil para comprobar el flujo |
| `CORREO_NOTIFICACIONES` | `tu-correo@example.com` | Destinatario de las confirmaciones |

> Con Gmail, `MAIL_PASSWORD` debe ser una *contraseña de aplicación*, no la contraseña de la cuenta.
> Si la contraseña de KeyDB tiene caracteres especiales (`@`, `:`, `/`, `#`), codifícalos en formato URL (`@` → `%40`).

## 4. Ejecutar en desarrollo

Se necesitan **tres terminales**, todas con el entorno virtual activo y dentro de la carpeta del proyecto.

**Terminal 1: KeyDB** (ya está en ejecución desde el paso 1).

**Terminal 2: worker de Celery**
```bash
celery -A celery_app worker --loglevel=info
```
En Windows:
```bash
celery -A celery_app worker --loglevel=info --pool=solo
```

**Terminal 3: aplicación Flask**
```bash
python app.py
```
Abre **http://127.0.0.1:5000**.

Si el worker no está activo, las tareas quedan esperando en la cola de KeyDB. Se envían en cuanto el worker arranca.

## 5. Probar sin un servidor SMTP real: Mailpit

[Mailpit](https://mailpit.axllent.org/) captura los correos y los muestra en una página web.

```bash
docker run -d --name mailpit -p 1025:1025 -p 8025:8025 axllent/mailpit
```

En `.env`:
```
MAIL_SERVER=localhost
MAIL_PORT=1025
MAIL_USE_TLS=False
MAIL_USE_SSL=False
MAIL_USERNAME=
MAIL_PASSWORD=
CORREO_NOTIFICACIONES=cualquiera@ejemplo.com
```

Los correos aparecen en **http://localhost:8025**.

## 6. Qué se envía y cuándo

| Acción | Tarea encolada | Contenido del correo |
|---|---|---|
| Agregar libro (POST `/libros/nuevo`, éxito) | `enviar_notificacion_libro("agregado", ...)` | Asunto *Libro agregado: {título}*. Cuerpo con ID, título, autor, género, estado y fecha |
| Eliminar libro (POST `/libros/<id>/eliminar`, éxito) | `enviar_notificacion_libro("eliminado", ...)` | Asunto *Libro eliminado: {título}*. Mismo detalle |

El correo tiene dos versiones: texto plano (`notificacion.txt`) y HTML (`notificacion.html`). Las dos se generan con Jinja2 dentro del worker, usando los datos del libro en el momento de la acción.

La tarea recibe solo datos simples (texto y números). No recibe objetos de Flask ni conexiones, porque deben poder convertirse a JSON para viajar por KeyDB.

## 7. Manejo de errores

| Situación | Comportamiento |
|---|---|
| KeyDB no responde al publicar la tarea | El libro se guarda. La página muestra un aviso amarillo y no se envía el correo |
| `CORREO_NOTIFICACIONES` vacío | El libro se guarda. La página muestra un aviso explicando la configuración |
| Servidor SMTP temporalmente caído (`OSError`, desconexión, conexión rechazada) | El worker reintenta hasta 3 veces con espera creciente (con variación aleatoria) |
| Autenticación SMTP fallida | No se reintenta. Se registra un error claro en el log del worker |
| Acción desconocida en la tarea | Error permanente. No se reintenta |
| Título con `<script>` o caracteres especiales | Jinja2 los escapa en el HTML. El asunto del correo se envía como texto |

Los errores del envío ocurren en el worker, después de que la página ya respondió. Por eso se revisan en la consola del worker, no en la página web. Para ver el estado de los envíos, consulta el log del worker o Mailpit.

## 8. Pruebas manuales sugeridas

1. Con el worker activo, agrega un libro. Debe aparecer la alerta de éxito y, unos segundos después, el correo en Mailpit o en tu bandeja.
2. Revisa en el correo que el título, autor, género y estado coinciden con el formulario.
3. Elimina el libro desde la página de confirmación. Debe llegar el correo *Libro eliminado*.
4. Detén el worker (`Ctrl+C` en su terminal), agrega un libro y vuelve a iniciarlo. El correo debe llegar al arrancar el worker.
5. Detén KeyDB, agrega un libro. Debe aparecer el aviso de que no se pudo programar el correo, y el libro no debe haberse creado si KeyDB no responde al guardarlo.
6. Deja `CORREO_NOTIFICACIONES` vacío y agrega un libro. Debe aparecer el aviso de configuración.
7. Pon una contraseña SMTP incorrecta y revisa el log del worker: debe aparecer el error de autenticación sin reintentos.
8. Agrega un libro con título `<b>Prueba</b>`. En el correo HTML debe verse el texto literal, sin negrita.

## 9. Producción: Gunicorn y Nginx

En producción no se usa `python app.py`. Gunicorn ejecuta la aplicación y Nginx la expone al público.

**Gunicorn** (desde la carpeta del proyecto, en Linux o macOS):
```bash
gunicorn -w 4 -b 127.0.0.1:8000 app:app
```
- `app:app` significa: módulo `app.py`, variable `app`.
- Cada proceso de Gunicorn carga su propia copia de la aplicación. Esto no afecta a Celery, porque las colas están en KeyDB.
- Gunicorn no funciona en Windows. En Windows se usa WSL2.

**Worker de Celery como servicio** (ejemplo para systemd, `/etc/systemd/system/biblioteca-celery.service`):
```ini
[Unit]
Description=Worker de Celery - Biblioteca
After=network.target

[Service]
WorkingDirectory=/opt/biblioteca_flask_correo
ExecStart=/opt/biblioteca_flask_correo/venv/bin/celery -A celery_app worker --loglevel=info --concurrency=2
Restart=always

[Install]
WantedBy=multi-user.target
```
Después: `sudo systemctl enable --now biblioteca-celery`.

**Nginx** como proxy inverso (`/etc/nginx/sites-available/biblioteca`):
```nginx
server {
    listen 80;
    server_name biblioteca.example.com;

    location /static/ {
        alias /opt/biblioteca_flask_correo/static/;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```
Activa el sitio con `sudo ln -s /etc/nginx/sites-available/biblioteca /etc/nginx/sites-enabled/` y recarga con `sudo nginx -t && sudo systemctl reload nginx`.

**Lista de verificación para producción**
- `FLASK_DEBUG=0` en `.env`. Con el depurador activo, Flask permite ejecutar código desde el navegador.
- `FLASK_SECRET_KEY` definida y larga.
- `FLASK_HOST=127.0.0.1`: Gunicorn y Celery solo escuchan en local, y Nginx es la puerta pública.
- Gunicorn, el worker de Celery y Nginx leen el mismo `.env` desde la carpeta del proyecto.
- Los dos servicios (Gunicorn y Celery) se reinician solos si fallan.

Para comprobar la compatibilidad sin Nginx, ejecuta `gunicorn -w 2 -b 127.0.0.1:8000 app:app` con el worker activo, agrega un libro y verifica que el correo llega.

## Solución de problemas

- **El correo no llega y no hay errores en la página**: revisa que el worker esté en ejecución. Mira su consola: debe mostrar `Correo 'agregado' enviado a ...`, o un error.
- **`kombu.exceptions.OperationalError` o "Connection refused" en el worker**: `CELERY_BROKER_URL` no coincide con KeyDB. Revisa host, puerto, contraseña y base.
- **`WARNING ... No se pudo encolar`**: KeyDB no responde en el momento de guardar. Inicia KeyDB y prueba de nuevo.
- **`Autenticación SMTP fallida`**: revisa `MAIL_USERNAME` y `MAIL_PASSWORD`. En Gmail usa una contraseña de aplicación.
- **`SMTPServerDisconnected` o timeouts**: revisa `MAIL_PORT` y `MAIL_USE_TLS`. Puerto 587 usa TLS; puerto 465 usa `MAIL_USE_SSL=True`.
- **`ValueError: Acción de correo no válida`**: se llamó a la tarea con una acción distinta de `agregado` o `eliminado`.
- **Windows: `ValueError: ... pool` o el worker no arranca**: usa `--pool=solo`.
- **Las tareas no se ejecutan después de reiniciar KeyDB**: KeyDB se inició sin `--appendonly yes`, así que las tareas pendientes se perdieron. Vuelve a crear el contenedor con esa opción.
- **`No module named 'celery'`**: activa el entorno virtual y ejecuta `pip install -r requirements.txt`.

## Limitaciones

- **Un solo destinatario:** la aplicación no tiene usuarios, así que todos los correos van a `CORREO_NOTIFICACIONES`. Un sistema con usuarios guardaría la dirección de cada uno.
- **Sin confirmación en la página:** la página indica que el correo se programó, pero no que llegó. El resultado del envío solo queda en el log del worker.
- **Sin resultados de Celery:** se desactivó el almacenamiento de resultados (`task_ignore_result`), porque KeyDB solo es broker en esta etapa.
- **Sin protección CSRF ni autenticación:** igual que en la etapa anterior. Ejecuta la app solo en `127.0.0.1` mientras no haya control de acceso.
- **Editar no envía correo:** según el enunciado, solo se notifican agregar y eliminar. Agregar una tarea para `editar` seguiría el mismo patrón.
