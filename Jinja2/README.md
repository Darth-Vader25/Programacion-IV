# Biblioteca Personal — Flask + Jinja2 + KeyDB

Aplicación web para gestionar una biblioteca personal. Flask define las rutas, **Jinja2** genera todo el HTML a partir de plantillas y **KeyDB** guarda los datos mediante **redis-py**. Cada libro se guarda como un objeto JSON bajo una clave única.

## Funcionalidades

1. **Agregar libro:** formulario generado desde una plantilla.
2. **Editar libro:** formulario con los datos actuales cargados por Jinja2.
3. **Eliminar libro:** página de confirmación renderizada antes de borrar.
4. **Listado:** tabla generada con un bucle `for`.
5. **Buscar:** página propia con resultados dinámicos.

Las operaciones muestran alertas de éxito, advertencia o error con `flash()` y `get_flashed_messages()`.

## Estructura del proyecto

```
biblioteca_flask_jinja/
├── app.py                   # Rutas: leen la petición y entregan datos a las plantillas
├── config.py                # Configuración de Flask, Jinja2 y KeyDB (lee .env)
├── database.py              # Cliente de redis-py
├── crud.py                  # Operaciones CRUD y búsqueda sobre KeyDB
├── models.py                # Esquema del libro, validaciones y JSON
├── .env.example
├── .gitignore
├── requirements.txt
├── templates/
│   ├── base.html            # Layout principal: navegación, alertas y bloques
│   ├── listado.html         # Hereda de base.html
│   ├── buscar.html          # Hereda de base.html
│   ├── agregar.html         # Hereda de base.html
│   ├── editar.html          # Hereda de base.html
│   ├── eliminar.html        # Confirmación antes de borrar
│   ├── error.html           # Página 404
│   ├── _formulario.html     # Partial: formulario de agregar y editar
│   ├── _tabla_libros.html   # Partial: tabla usada por listado y búsqueda
│   ├── _invalidos.html      # Partial: aviso de registros mal formados
│   └── macros.html          # Macros: campo de formulario y badge de estado
└── static/
    └── css/
        └── estilos.css      # Estilos propios
```

### Qué hace cada parte

| Capa | Archivo | Responsabilidad |
|---|---|---|
| Rutas | `app.py` | Valida la entrada, llama a `crud.py` y elige la plantilla. **No contiene HTML.** |
| Presentación | `templates/` | Decide cómo se ve cada página con Jinja2. |
| Lógica | `crud.py`, `models.py` | Hablan con KeyDB y definen las reglas del libro. |
| Configuración | `config.py`, `.env` | Valores que cambian entre equipos. |

## 1. Instalar KeyDB

```bash
docker run -d --name keydb -p 6379:6379 eqalpha/keydb:latest keydb-server --requirepass tu_clave --appendonly yes
docker exec -it keydb keydb-cli -a tu_clave ping
```
Debe responder `PONG`.

## 2. Instalar dependencias

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
```

## 3. Configurar .env

```bash
cp .env.example .env          # Linux / macOS
Copy-Item .env.example .env   # Windows (PowerShell)
```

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

Con `FLASK_DEBUG=1`, Jinja2 usa `StrictUndefined`: una variable mal escrita en una plantilla produce un error visible en lugar de quedar vacía. Usa `FLASK_DEBUG=0` en uso normal.

## 4. Ejecutar

```bash
python app.py
```
Abre **http://127.0.0.1:5000**.

## 5. Rutas

| Método | Ruta | Función | Plantilla | Descripción |
|---|---|---|---|---|
| GET | `/` | `inicio` | — | Redirige al listado |
| GET | `/libros` | `listar` | `listado.html` | Tabla con todos los libros |
| GET | `/libros/buscar` | `buscar` | `buscar.html` | Formulario y resultados (`?criterio=...&texto=...`) |
| GET, POST | `/libros/nuevo` | `agregar` | `agregar.html` | Formulario (GET) o guardado (POST) |
| GET, POST | `/libros/<id>/editar` | `editar` | `editar.html` | Formulario cargado (GET) o actualización (POST) |
| GET, POST | `/libros/<id>/eliminar` | `eliminar` | `eliminar.html` | Confirmación (GET) o borrado (POST) |
| — | Otra ruta | `no_encontrado` | `error.html` | Página 404 |

## 6. Uso de Jinja2 en el proyecto

**Herencia.** `base.html` define la estructura común con los bloques `titulo` y `contenido`. Las demás páginas empiezan con `{% extends "base.html" %}` y solo rellenan sus bloques.

```jinja
{% extends "base.html" %}
{% block titulo %}Listado{% endblock %}
{% block contenido %} ... {% endblock %}
```

**Variables.** Las rutas pasan datos con `render_template`, y las plantillas los muestran con `{{ }}`:
```jinja
<td>{{ libro.titulo }}</td>
```
Jinja2 escapa el texto automáticamente, así que un título con `<script>` se muestra como texto.

**Bucles.** `listado.html` y `_tabla_libros.html` usan `for`. El bloque `else` de `_tabla_libros.html` muestra una fila cuando la lista está vacía:
```jinja
{% for libro in libros %}
  <tr>...</tr>
{% else %}
  <tr><td colspan="6">No hay libros para mostrar.</td></tr>
{% endfor %}
```

**Condicionales.** Se usan para mostrar errores, marcar la opción seleccionada y elegir el color del estado:
```jinja
{% if errores.get(nombre) %} is-invalid{% endif %}
{% if valores['estado_lectura'] == estado %}selected{% endif %}
```
En `macros.html`, la macro `badge_estado` usa `if / elif / else` para elegir la clase CSS.

**Includes.** Los partials evitan repetir código. La tabla de libros aparece en el listado y en la búsqueda sin escribirla dos veces:
```jinja
{% include "_tabla_libros.html" %}
{% with libros = resultados %}{% include "_tabla_libros.html" %}{% endwith %}
```

**Macros.** `macros.html` define `campo` y `badge_estado`. Se importan con:
```jinja
{% from "macros.html" import campo, badge_estado %}
```

**Filtros y acceso a cadenas.** `libro.creado_en[:19]|replace("T", " ")` recorta la fecha ISO y quita la "T". `invalidos|length` cuenta elementos.

**Estructura del menú.** `base.html` genera los enlaces con un bucle sobre una lista definida en la plantilla. La clase `active` depende de `request.endpoint`.

**Mensajes flash.** `base.html` recorre `get_flashed_messages(with_categories=true)`. La categoría (`success`, `danger`, `warning`) coincide con las clases de alerta de Bootstrap.

**Control de espacios.** `app.py` activa `trim_blocks` y `lstrip_blocks` para que el HTML generado no tenga líneas vacías donde van las etiquetas `{% %}`.

## 7. Validaciones de formularios

Los campos se validan en el servidor. Si hay errores, el formulario conserva lo escrito y muestra el mensaje debajo de cada campo.

| Campo | Regla | Mensaje de ejemplo |
|---|---|---|
| Título | Obligatorio, máximo 200 caracteres | El campo 'titulo' no puede estar vacío. |
| Autor | Obligatorio, máximo 150 caracteres | El campo 'autor' admite un máximo de 150 caracteres. |
| Género | Obligatorio, máximo 100 caracteres | El campo 'genero' no puede estar vacío. |
| Estado | `Pendiente`, `Leyendo` o `Leído` | Estado no válido. Usa uno de: Pendiente, Leyendo, Leído. |
| Duplicado | Mismo título y autor que otro libro | Ya existe un libro con ese título y autor. |

Otras alertas:

| Situación | Alerta |
|---|---|
| KeyDB apagado o host incorrecto | No se pudo conectar con KeyDB… (danger) |
| Contraseña incorrecta | Autenticación fallida… (danger) |
| ID inexistente | No existe un libro con ese ID. (warning) |
| Registro con JSON dañado | Aviso amarillo en el listado o la búsqueda |
| Búsqueda sin resultados | No hay libros que coincidan… |
| Libro eliminado | Libro «…» eliminado. (success) |

## 8. Pruebas manuales sugeridas

1. Abre `/libros` sin libros: debe aparecer el aviso para agregar el primero.
2. Agrega un libro con el título vacío: el campo debe marcarse en rojo y conservar los demás valores.
3. Agrega el mismo título y autor dos veces: la segunda vez debe aparecer el error de duplicado.
4. Edita un libro: los campos deben llegar cargados; cambia el estado y guarda.
5. Haz clic en **Eliminar**: debe abrirse la página de confirmación antes de borrar.
6. Busca por autor en `/libros/buscar` con mayúsculas distintas: debe encontrarlo.
7. Busca un texto que no exista: debe aparecer el aviso de búsqueda sin resultados.
8. Detén KeyDB y recarga `/libros`: debe aparecer el error de conexión, sin el aviso de lista vacía.

## Solución de problemas

- **`jinja2.exceptions.TemplateNotFound`**: ejecuta la app desde la carpeta del proyecto, donde está `templates/`.
- **`jinja2.exceptions.UndefinedError`** con `FLASK_DEBUG=1`: una plantilla usa una variable que la ruta no envía. Revisa el nombre en `render_template`.
- **La tabla no tiene estilos**: Bootstrap se carga desde internet.
- **Las alertas se pierden al reiniciar**: define `FLASK_SECRET_KEY` en `.env`.
- **Puerto 5000 ocupado**: cambia `FLASK_PORT`. En macOS, AirPlay puede usarlo.
- **`ModuleNotFoundError: No module named 'flask'`**: activa el entorno virtual y ejecuta `pip install -r requirements.txt`.

## Limitaciones

- **CSRF:** los formularios no incluyen token CSRF. Un proyecto real usaría Flask-WTF o `flask-wtf.csrf`.
- **Autenticación:** cualquiera con acceso a la URL puede modificar los libros. Para uso personal, ejecuta la app solo en `127.0.0.1`.
- **Búsqueda:** recorre todas las claves `libro:*` con `SCAN`. Es adecuada para una biblioteca personal.
