# Biblioteca Personal — Flask + KeyDB

Aplicación web para gestionar una biblioteca personal. Se construye con **Flask** para las rutas y las vistas, y usa **KeyDB** como almacenamiento en memoria mediante **redis-py**. Cada libro se guarda como un objeto JSON bajo una clave única.

## Funcionalidades

1. **Agregar libro:** formulario con título, autor, género y estado de lectura.
2. **Editar libro:** formulario con los datos cargados. Permite cambiar cualquier campo.
3. **Eliminar libro:** botón en el listado, con confirmación previa.
4. **Listado:** tabla ordenada por ID con el estado de cada libro.
5. **Búsqueda:** filtro por título, autor o género, sin distinguir mayúsculas.

Las operaciones muestran alertas de éxito, advertencia o error (Bootstrap).

## Estructura del proyecto

```
biblioteca_flask/
├── app.py              # Rutas Flask y coordinación entre vistas y lógica
├── config.py           # Configuración de Flask y KeyDB (lee .env)
├── database.py         # Cliente de redis-py para KeyDB
├── crud.py             # Operaciones CRUD y búsqueda sobre KeyDB
├── models.py           # Esquema del libro, validaciones y JSON
├── .env.example        # Plantilla de variables de entorno
├── .gitignore          # Excluye .env y el entorno virtual
├── requirements.txt    # Dependencias
├── templates/          # Vistas HTML (Jinja2)
│   ├── base.html       # Plantilla común: menú, alertas y Bootstrap
│   ├── listado.html    # Listado y búsqueda
│   ├── agregar.html    # Página para agregar
│   ├── editar.html     # Página para editar
│   ├── _formulario.html# Formulario compartido por agregar y editar
│   └── error.html      # Página 404
├── static/
│   └── css/
│       └── estilos.css # Estilos propios
└── README.md
```

Separación de responsabilidades:
- **Vistas (`templates/`):** solo muestran datos y formularios.
- **Rutas (`app.py`):** leen la petición, validan los datos, llaman a `crud.py` y eligen la respuesta.
- **Lógica (`crud.py`, `models.py`):** hablan con KeyDB y definen las reglas del libro.
- **Configuración (`config.py`, `.env`):** valores que cambian entre equipos.

## 1. Instalar KeyDB

Para el curso se recomienda **Docker**:
```bash
docker run -d --name keydb -p 6379:6379 eqalpha/keydb:latest keydb-server --requirepass tu_clave --appendonly yes
```
Verifica que responde:
```bash
docker exec -it keydb keydb-cli -a tu_clave ping
```
Debe responder `PONG`. En Linux también puedes compilar KeyDB según la guía de https://docs.keydb.dev/. En Windows usa Docker Desktop o WSL2.

## 2. Instalar dependencias

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
```

## 3. Configurar el archivo .env

```bash
# Linux / macOS
cp .env.example .env
# Windows (PowerShell)
Copy-Item .env.example .env
```

Edita `.env`:
```
FLASK_SECRET_KEY=una-clave-larga-y-aleatoria
FLASK_HOST=127.0.0.1
FLASK_PORT=5000
FLASK_DEBUG=0

KEYDB_HOST=localhost
KEYDB_PORT=6379
KEYDB_PASSWORD=tu_clave
KEYDB_DB=0
KEYDB_TIMEOUT=5
```

| Variable | Valor por defecto | Descripción |
|---|---|---|
| `FLASK_SECRET_KEY` | Clave temporal aleatoria | Firma las alertas y la sesión. Si la defines, las alertas sobreviven a reinicios |
| `FLASK_HOST` | `127.0.0.1` | Dirección donde escucha la app |
| `FLASK_PORT` | `5000` | Puerto de la app |
| `FLASK_DEBUG` | `0` | `1` activa el modo depuración (solo desarrollo) |
| `KEYDB_HOST` / `KEYDB_PORT` | `localhost` / `6379` | Servidor KeyDB |
| `KEYDB_PASSWORD` | *(vacío)* | Contraseña de KeyDB |
| `KEYDB_DB` | `0` | Base lógica de KeyDB |
| `KEYDB_TIMEOUT` | `5` | Segundos de espera de conexión |

## 4. Ejecutar la aplicación

```bash
python app.py
```

Abre en el navegador: **http://127.0.0.1:5000**

Alternativa con el comando de Flask:
```bash
flask --app app run
```

## 5. Rutas

| Método | Ruta | Función | Descripción |
|---|---|---|---|
| GET | `/` | `inicio` | Redirige al listado |
| GET | `/libros` | `listar` | Listado completo. Con `?criterio=titulo&texto=...` muestra la búsqueda |
| GET, POST | `/libros/nuevo` | `agregar` | Muestra el formulario (GET) o guarda el libro (POST) |
| GET, POST | `/libros/<id>/editar` | `editar` | Muestra el formulario con los datos (GET) o actualiza el libro (POST) |
| POST | `/libros/<id>/eliminar` | `eliminar` | Elimina el libro |
| — | Cualquier otra ruta | `no_encontrado` | Página 404 |

## 6. Cómo se guardan los datos en KeyDB

| Clave | Valor | Uso |
|---|---|---|
| `libro:<id>` | Objeto JSON del libro | Un libro por clave |
| `libros:contador` | Entero | Genera los IDs con `INCR` |
| `unico:<titulo>\|<autor>` | ID del libro | Evita duplicados de título y autor |

Ejemplo de valor de `libro:1`:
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

## 7. Validaciones de formularios

Cada campo se valida en el servidor, aunque el navegador ya lo haga. Si hay errores, el formulario conserva lo escrito y marca cada campo con su mensaje.

| Campo | Regla | Mensaje de ejemplo |
|---|---|---|
| Título | Obligatorio, máximo 200 caracteres | El campo 'titulo' no puede estar vacío. |
| Autor | Obligatorio, máximo 150 caracteres | El campo 'autor' admite un máximo de 150 caracteres. |
| Género | Obligatorio, máximo 100 caracteres | El campo 'genero' no puede estar vacío. |
| Estado | Debe ser `Pendiente`, `Leyendo` o `Leído` | Estado no válido. Usa uno de: Pendiente, Leyendo, Leído. |
| Duplicado | Mismo título y autor que otro libro | Ya existe un libro con ese título y autor. |

Otras situaciones que la app maneja con alertas:

| Situación | Alerta |
|---|---|
| KeyDB apagado o host incorrecto | No se pudo conectar con KeyDB… (danger) |
| Contraseña incorrecta | Autenticación fallida… (danger) |
| ID inexistente al editar o eliminar | No existe un libro con ese ID. (warning) |
| Registro con JSON dañado | Aparece en un aviso amarillo sobre el listado |
| Búsqueda sin resultados | No hay libros que coincidan con la búsqueda. |
| Libro eliminado | Libro eliminado. (success) |

## 8. Pruebas manuales sugeridas

1. Abre `/libros` sin libros: debe aparecer el mensaje para agregar el primero.
2. Agrega un libro dejando el título vacío: el formulario debe marcar el campo.
3. Agrega el mismo título y autor dos veces: la segunda vez debe mostrar el duplicado.
4. Edita un libro, cambia el estado a `Leído` y guarda: debe aparecer la alerta de éxito.
5. Busca por autor con mayúsculas distintas: debe encontrar el libro.
6. Elimina un libro: debe pedir confirmación y luego mostrar la alerta.
7. Detén KeyDB y recarga el listado: debe aparecer el error de conexión.

## Solución de problemas

- **"No se pudo conectar con KeyDB"**: revisa `docker ps` y que `KEYDB_PORT` coincida con el puerto publicado.
- **"Autenticación fallida"**: `KEYDB_PASSWORD` debe ser igual a `--requirepass`.
- **La tabla no tiene estilos**: Bootstrap se carga desde internet; revisa la conexión.
- **Las alertas desaparecen al reiniciar**: define `FLASK_SECRET_KEY` en `.env`. Sin esa variable, la app genera una clave nueva en cada arranque.
- **`jinja2.exceptions.TemplateNotFound`**: ejecuta la app desde la carpeta del proyecto, donde está `templates/`.
- **Puerto 5000 ocupado** (en macOS, AirPlay puede usarlo): cambia `FLASK_PORT` en `.env`.
- **`ModuleNotFoundError: No module named 'flask'`**: activa el entorno virtual y ejecuta `pip install -r requirements.txt`.

## Limitaciones y siguientes pasos

- **Protección CSRF:** los formularios no incluyen token CSRF. Para un entorno real se usaría Flask-WTF.
- **Autenticación:** cualquiera que acceda a la URL puede modificar los libros. Para uso personal, ejecuta la app solo en `127.0.0.1`.
- **Búsqueda:** recorre todas las claves `libro:*` con `SCAN`. Es adecuada para una biblioteca personal.
- **Modo depuración:** déjalo en `FLASK_DEBUG=0` salvo para desarrollo, porque el depurador permite ejecutar código.
