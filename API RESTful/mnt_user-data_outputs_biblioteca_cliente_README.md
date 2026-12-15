# Biblioteca personal — cliente Flask

Aplicación web que muestra y edita los libros. **No guarda datos**: cada operación CRUD es una petición HTTP a la API REST (`api_biblioteca`) usando `requests`. Las vistas se generan con Jinja2 a partir de las respuestas.

## Arquitectura

```
Navegador ──► Flask (app.py) ──► cliente_api.py ──► HTTP (requests) ──► API REST ──► KeyDB
                  │                     │
                  │                     └─ traduce errores de red, 4xx, 5xx y JSON inválido
                  └─ plantillas Jinja2 (templates/)
```

| Archivo | Responsabilidad |
|---|---|
| `app.py` | Rutas y vistas. Valida el formulario, llama al cliente y muestra mensajes |
| `cliente_api.py` | Cliente HTTP: `listar`, `obtener`, `crear`, `actualizar`, `eliminar` |
| `validaciones.py` | Reglas de los formularios (las mismas que la API) |
| `config.py` | Lee `.env`: URL de la API, token y tiempo de espera |
| `templates/` | Vistas Jinja2 con herencia (`base.html`), macros y partials |
| `static/` | Estilos propios |

## 1. Requisitos

La API debe estar en ejecución antes que el cliente. Ver `api_biblioteca/README.md`.

## 2. Instalación

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env          # Windows: Copy-Item .env.example .env
```

Configura `.env`: `API_BASE_URL` apuntando a la API y `API_TOKEN` igual al de la API.

## 3. Ejecución

Terminal 1 (KeyDB), terminal 2 (API) y terminal 3 (cliente):
```bash
# Terminal 3
python app.py
```
Abre **http://127.0.0.1:5000**.

## 4. Variables de entorno

| Variable | Ejemplo | Descripción |
|---|---|---|
| `API_BASE_URL` | `http://127.0.0.1:5001` | URL base de la API. Debe empezar con `http://` o `https://` |
| `API_TOKEN` | `token-largo` | Token Bearer. Igual al de la API; vacío si la API no lo exige |
| `API_TIMEOUT` | `10` | Segundos de espera por petición |
| `FLASK_SECRET_KEY` | `clave-larga` | Firma los mensajes flash |
| `FLASK_HOST` / `FLASK_PORT` | `127.0.0.1` / `5000` | Dónde escucha el cliente |
| `FLASK_DEBUG` | `0` | `1` solo en desarrollo |

Si `API_BASE_URL` no tiene un formato válido, la aplicación no arranca y muestra el motivo.

## 5. Cómo se usa la API

| Acción en la web | Petición a la API | Éxito | Errores que se muestran |
|---|---|---|---|
| Ver el listado | `GET /books` | 200 | Aviso si la API no responde |
| Buscar | `GET /books?criterio=...&texto=...` | 200 | Aviso si el criterio no es válido |
| Agregar | `POST /books` | 201 | 400: errores junto a cada campo. 409: título y autor repetidos |
| Ver para editar | `GET /books/<id>` | 200 | 404: "No existe un libro con id…" |
| Guardar cambios | `PUT /books/<id>` | 200 | 400 y 404 como arriba |
| Eliminar | `DELETE /books/<id>` | 200 | 404 si ya no existe |

Los avisos de registros mal formados que llegan en `invalidos` se muestran en el listado y en la búsqueda.

## 6. Manejo de errores

| Situación | Clase de error | Mensaje al usuario |
|---|---|---|
| API apagada o URL incorrecta | `ErrorDeRed` | No se pudo conectar con la API… (alerta roja) |
| API tarda más que `API_TIMEOUT` | `ErrorDeRed` | La API tardó demasiado en responder. |
| Error 5xx de la API | `ErrorDeRespuesta` | La API tuvo un error interno (HTTP 500). |
| Respuesta que no es JSON | `ErrorDeRespuesta` | La API respondió con algo que no es JSON. |
| Respuesta con formato inesperado | `ErrorDeRespuesta` | La API devolvió un listado con un formato inesperado. |
| Libro sin todos sus campos | Se descarta | Aviso: "Registro descartado por datos incompletos…" |
| Validación (400) | `ErrorSolicitud` | Errores junto a cada campo del formulario |
| No encontrado (404) | `ErrorSolicitud` | Aviso amarillo |
| Duplicado (409) | `ErrorSolicitud` | Ya existe un libro con ese título y autor. |
| Token incorrecto (401) | `ErrorSolicitud` | El token no es válido. |

Los reintentos automáticos solo se aplican a `GET`, `PUT` y `DELETE` ante errores 502, 503 y 504. `POST` no se reintenta, para no crear el mismo libro dos veces.

## 7. Pruebas manuales sugeridas

1. Con la API en marcha, abre `/libros` y comprueba que aparecen los libros.
2. Agrega un libro con el título vacío: el error debe aparecer junto al campo.
3. Agrega el mismo título y autor dos veces: debe aparecer el aviso de duplicado.
4. Edita un libro y cambia su estado: debe guardarse y volver al listado.
5. Busca por autor con mayúsculas distintas.
6. Elimina un libro desde la página de confirmación.
7. Detén la API y recarga `/libros`: debe aparecer el aviso de conexión, sin mostrar un listado vacío.
8. Cambia `API_TOKEN` en el cliente a un valor incorrecto: debe aparecer "El token no es válido.".
9. Cambia `API_BASE_URL` a `ftp://...`: la aplicación no debe arrancar y debe indicar el motivo.

## 8. Producción con Gunicorn y Nginx

**Gunicorn** para el cliente (Linux o macOS; en Windows usa WSL2):
```bash
gunicorn -w 4 -b 127.0.0.1:8000 app:app
```

**Nginx** con el cliente y la API en el mismo servidor. La API no se expone: solo el cliente la llama desde `127.0.0.1`.
```nginx
server {
    listen 80;
    server_name biblioteca.example.com;

    location /static/ {
        alias /opt/biblioteca_cliente/static/;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

**Cliente y API en servidores distintos.** Expón la API solo por HTTPS con `api_biblioteca/README.md` (sección 4), y en el cliente configura:
```
API_BASE_URL=https://api.biblioteca.example.com
API_TOKEN=<el mismo token de la API>
```

**Lista de verificación**
- `FLASK_DEBUG=0` y `FLASK_SECRET_KEY` definida.
- `API_BASE_URL` con `https://` cuando la API esté en otro servidor. Un token viajando en `http://` por internet puede ser leído.
- Mismo `API_TOKEN` en el cliente y en la API.
- Cliente y API leen su propio `.env` desde su carpeta.

## 9. Limitaciones

- **Sin notificaciones por correo:** el proyecto con Celery (`biblioteca_flask_correo`) mantiene esa función. Para integrarla aquí, el correo debería enviarse desde la API, que es quien conoce las operaciones.
- **Validación duplicada:** `validaciones.py` repite las reglas de la API. Si cambian en un lado, hay que cambiarlas en el otro.
- **Sin paginación:** el listado descarga todos los libros en una sola petición.
- **Sin control de sesiones:** cualquiera con acceso a la URL puede usar la aplicación. Para uso personal, ejecútala solo en `127.0.0.1`.
- **Sin protección CSRF:** igual que en la etapa anterior; Flask-WTF la añadiría.
