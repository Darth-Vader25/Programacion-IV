# API RESTful de la biblioteca personal

Backend de datos de la biblioteca. Expone los libros en formato JSON y guarda cada libro en **KeyDB**. La aplicación Flask (proyecto `biblioteca_cliente`) la consume con `requests`.

## Endpoints

| Método | Ruta | Código de éxito | Descripción |
|---|---|---|---|
| GET | `/books` | 200 | Lista todos los libros. Acepta `?criterio=titulo\|autor\|genero&texto=...` |
| GET | `/books/<id>` | 200 | Devuelve un libro |
| POST | `/books` | 201 | Crea un libro. Devuelve el libro y el encabezado `Location` |
| PUT | `/books/<id>` | 200 | Reemplaza los datos del libro. Requiere los cuatro campos |
| DELETE | `/books/<id>` | 200 | Elimina el libro |
| GET | `/health` | 200 | Comprueba la API y KeyDB. No requiere token |

## Códigos de estado

| Código | Cuándo |
|---|---|
| 200 | Operación correcta |
| 201 | Libro creado |
| 400 | JSON mal formado, campos inválidos, ID no válido o criterio de búsqueda incorrecto |
| 401 | Falta el token o es incorrecto (solo si `API_TOKEN` está definido) |
| 404 | El libro o la ruta no existen |
| 405 | Método HTTP no permitido en esa ruta |
| 409 | Ya existe un libro con el mismo título y autor |
| 500 | Error inesperado (se registra en el log) |
| 503 | KeyDB no responde |

Todas las respuestas de error tienen la misma forma:
```json
{
  "error": {
    "codigo": 400,
    "mensaje": "Los datos del libro no son válidos.",
    "campos": {
      "estado_lectura": "Estado no válido. Usa uno de: Pendiente, Leyendo, Leído."
    }
  }
}
```

## Formato del libro

```json
{
  "id": 1,
  "titulo": "El principito",
  "autor": "Antoine de Saint-Exupéry",
  "genero": "Infantil",
  "estado_lectura": "Leído",
  "creado_en": "2026-05-20T14:03:00+00:00",
  "actualizado_en": "2026-05-22T09:15:00+00:00"
}
```

Al crear o reemplazar un libro se envían solo `titulo`, `autor`, `genero` y `estado_lectura`. `id`, `creado_en` y `actualizado_en` los asigna la API. Un campo que no esté en esa lista produce un error 400.

| Campo | Reglas |
|---|---|
| `titulo` | Obligatorio, texto, máximo 200 caracteres |
| `autor` | Obligatorio, texto, máximo 150 caracteres |
| `genero` | Obligatorio, texto, máximo 100 caracteres |
| `estado_lectura` | `Pendiente`, `Leyendo` o `Leído` |

## Listado

```json
{
  "total": 1,
  "datos": [ { "id": 1, "titulo": "...", "...": "..." } ],
  "invalidos": []
}
```
`invalidos` contiene los registros almacenados con una estructura incorrecta. La API los omite en `datos` y los informa aquí.

## 1. Instalación

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env          # Windows: Copy-Item .env.example .env
```

Necesita KeyDB en ejecución. Para levantarlo con Docker:
```bash
docker run -d --name keydb -p 6379:6379 eqalpha/keydb:latest keydb-server --requirepass tu_clave --appendonly yes
```

## 2. Ejecución

```bash
python app.py
```
La API escucha en `http://127.0.0.1:5001`.

## 3. Pruebas con curl

En Windows PowerShell, usa `curl.exe` para evitar el alias de `Invoke-WebRequest`. Estos ejemplos suponen que `API_TOKEN` está definido; si no lo está, omite el encabezado `Authorization`.

```bash
TOKEN="cambia-este-token-por-uno-largo-y-aleatorio"
URL="http://127.0.0.1:5001"

# Comprobar la API (sin token)
curl -i $URL/health

# Crear un libro → 201
curl -i -X POST $URL/books \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"titulo": "El principito", "autor": "Antoine de Saint-Exupéry", "genero": "Infantil", "estado_lectura": "Leído"}'

# Datos inválidos → 400 con errores por campo
curl -i -X POST $URL/books \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"titulo": "", "estado_lectura": "Terminado"}'

# Listar → 200
curl -i $URL/books -H "Authorization: Bearer $TOKEN"

# Buscar por autor → 200
curl -i "$URL/books?criterio=autor&texto=saint" -H "Authorization: Bearer $TOKEN"

# Obtener un libro → 200, o 404 si no existe
curl -i $URL/books/1 -H "Authorization: Bearer $TOKEN"
curl -i $URL/books/999 -H "Authorization: Bearer $TOKEN"

# Reemplazar → 200 (requiere los cuatro campos)
curl -i -X PUT $URL/books/1 \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"titulo": "El principito", "autor": "Antoine de Saint-Exupéry", "genero": "Infantil", "estado_lectura": "Leído"}'

# Eliminar → 200, o 404 si ya no existe
curl -i -X DELETE $URL/books/1 -H "Authorization: Bearer $TOKEN"

# Sin token (con API_TOKEN definido) → 401
curl -i $URL/books
```

## 4. Despliegue en producción

**Gunicorn** (Linux o macOS; en Windows usa WSL2):
```bash
gunicorn -w 4 -b 127.0.0.1:5001 app:app
```
Gunicorn escucha solo en la interfaz local. Nginx o el cliente son los que llegan desde fuera.

**Servicio systemd** (`/etc/systemd/system/biblioteca-api.service`):
```ini
[Unit]
Description=API RESTful de la biblioteca
After=network.target

[Service]
WorkingDirectory=/opt/api_biblioteca
ExecStart=/opt/api_biblioteca/venv/bin/gunicorn -w 4 -b 127.0.0.1:5001 app:app
Restart=always

[Install]
WantedBy=multi-user.target
```
Después: `sudo systemctl enable --now biblioteca-api`.

**Nginx** si la API debe ser accesible desde otro servidor (con HTTPS, recomendado):
```nginx
server {
    listen 443 ssl;
    server_name api.biblioteca.example.com;
    # ssl_certificate y ssl_certificate_key según tu certificado

    location / {
        proxy_pass http://127.0.0.1:5001;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

**Lista de verificación**
- `API_DEBUG=0`.
- `API_TOKEN` definido con un valor largo. Sin token, cualquiera que llegue a la API puede modificar los libros.
- KeyDB con contraseña (`KEYDB_PASSWORD`) y no expuesto a internet.
- Si la API y el cliente están en el mismo servidor, la API escucha en `127.0.0.1` y no necesita estar en Nginx.

## 5. Errores y casos especiales

| Situación | Respuesta |
|---|---|
| Cuerpo sin `Content-Type: application/json` | 400 |
| JSON que no es un objeto (por ejemplo, una lista) | 400 |
| Campo que no existe en el modelo | 400 con `desconocidos` |
| ID que no es un entero positivo (`abc`, `0`) | 400 |
| `PUT` sin alguno de los cuatro campos | 400 con `"Campo obligatorio."` en ese campo |
| Título y autor repetidos | 409 |
| KeyDB apagado | 503 en las rutas de datos y en `/health` |
| Token ausente o incorrecto | 401 |

## 6. Limitaciones

- **Sin paginación:** `GET /books` devuelve todos los libros. Con muchos registros convendría añadir `?pagina=` y `?limite=`.
- **Sin control de versiones:** `PUT` reemplaza los campos enviados, sin comprobar si alguien cambió el libro antes.
- **Token compartido:** la autenticación es un token fijo, suficiente para este proyecto. Para usuarios reales se usarían JWT o OAuth.
- **`/health` hace una escritura de índices:** verifica la conexión y vuelve a crear los índices. Es inocuo, pero con muchas comprobaciones por segundo convendría un ping simple.
