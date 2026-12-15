# Biblioteca Personal — MongoDB + pymongo

Aplicación de consola en Python para gestionar una biblioteca personal. Esta versión reemplaza las tablas relacionales de MariaDB por una **colección de MongoDB**, donde cada libro es un **documento JSON**.

## Funcionalidades

1. Agregar nuevo libro (título, autor, género y estado de lectura)
2. Actualizar cualquier campo de un libro, incluido el estado de lectura
3. Eliminar un libro
4. Ver el listado de libros
5. Buscar libros por título, autor o género (búsqueda parcial, sin distinguir mayúsculas)
6. Salir

## Relacional vs. documental: qué cambia

| Concepto | MariaDB (versión anterior) | MongoDB (esta versión) |
|---|---|---|
| Contenedor | Tabla `libros` | Colección `libros` |
| Registro | Fila | Documento JSON (BSON) |
| Identificador | `INT AUTO_INCREMENT` | `ObjectId` de 24 caracteres hexadecimales |
| Esquema | Obligatorio, definido con `CREATE TABLE` | Flexible; la validación se hace en la aplicación (`models.py`) |
| Restricción de unicidad | `UNIQUE (titulo, autor)` | Índice único `uq_titulo_autor` con collation sin distinguir mayúsculas |
| Acceso desde Python | SQLAlchemy (ORM) | `pymongo` (diccionarios y consultas con filtros) |

## Estructura del proyecto

```
biblioteca_mongo/
├── main.py            # Menú interactivo
├── crud.py            # Operaciones CRUD, búsqueda y traducción de errores
├── models.py          # Esquema del documento y validaciones
├── database.py        # Cliente, colección, índices y cadena de conexión
├── requirements.txt   # Dependencias
└── README.md
```

## 1. Instalar MongoDB

Tienes dos opciones. Puedes elegir **una**.

### Opción A: MongoDB local

**Windows**
1. Descarga *MongoDB Community Server* desde https://www.mongodb.com/try/download/community
2. Ejecuta el instalador, deja marcada la opción **Install MongoDB as a Service** y conserva el puerto `27017`.
3. Opcional: instala **MongoDB Shell (mongosh)** desde la misma página, para probar la conexión.

**Ubuntu / Debian**

Sigue la guía oficial para tu versión: https://www.mongodb.com/docs/manual/tutorial/install-mongodb-on-ubuntu/
Después inicia el servicio:
```bash
sudo systemctl enable --now mongod
sudo systemctl status mongod
```

**Alternativa rápida con Docker (cualquier sistema)**
```bash
docker run -d --name mongo -p 27017:27017 mongo:7
```

Verifica que el servidor responde:
```bash
mongosh --eval "db.runCommand({ ping: 1 })"
```
Debe devolver `{ ok: 1 }`.

### Opción B: MongoDB Atlas (en la nube)

1. Crea una cuenta gratuita en https://www.mongodb.com/cloud/atlas
2. Crea un cluster **M0 (Free)**.
3. En **Database Access**, crea un usuario con contraseña y permisos de lectura y escritura.
4. En **Network Access**, agrega tu IP actual (o `0.0.0.0/0` solo para pruebas de clase).
5. En **Database → Connect → Drivers → Python**, copia la cadena `mongodb+srv://...`.
6. Reemplaza `<password>` por la contraseña del usuario. Esa es tu `MONGO_URI`.

## 2. Instalar dependencias de Python

Se recomienda un entorno virtual:
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
```

## 3. Configurar la conexión

La cadena de conexión se toma de la variable de entorno `MONGO_URI`. Si no existe, se usa `mongodb://localhost:27017`.

| Variable | Valor por defecto | Descripción |
|---|---|---|
| `MONGO_URI` | `mongodb://localhost:27017` | Cadena de conexión local o de Atlas |
| `MONGO_DB` | `biblioteca` | Nombre de la base de datos |
| `MONGO_COLECCION` | `libros` | Nombre de la colección |
| `MONGO_TIMEOUT_MS` | `5000` | Tiempo máximo de espera para conectar (ms) |

**Linux / macOS**
```bash
# Local
export MONGO_URI="mongodb://localhost:27017"

# Atlas
export MONGO_URI="mongodb+srv://usuario:contraseña@cluster0.xxxxx.mongodb.net/"
```

**Windows (PowerShell)**
```powershell
$env:MONGO_URI="mongodb://localhost:27017"
# o bien
$env:MONGO_URI="mongodb+srv://usuario:contraseña@cluster0.xxxxx.mongodb.net/"
```

Si la contraseña tiene caracteres especiales (`@`, `:`, `/`, `#`, `%`), debes codificarlos en formato URL (por ejemplo, `@` → `%40`).

También puedes editar el valor por defecto en `database.py`, aunque es preferible usar la variable de entorno para no subir credenciales al repositorio.

## 4. Ejecutar la aplicación

```bash
python main.py
```

Al iniciar, la aplicación comprueba la conexión, crea los índices necesarios y muestra el menú. Si MongoDB no responde, muestra un mensaje claro y termina.

## 5. Estructura del documento

Cada libro se guarda como un documento como este:

```json
{
  "_id": "ObjectId('6650a1b2c3d4e5f607182930')",
  "titulo": "Cien años de soledad",
  "autor": "Gabriel García Márquez",
  "genero": "Realismo mágico",
  "estado_lectura": "Leído",
  "creado_en": "2026-05-20T14:03:00Z",
  "actualizado_en": "2026-05-22T09:15:00Z"
}
```

| Campo | Tipo | Obligatorio | Reglas |
|---|---|---|---|
| `_id` | ObjectId | Sí (lo genera MongoDB) | Se muestra como texto de 24 caracteres |
| `titulo` | String | Sí | Máximo 200 caracteres, no vacío |
| `autor` | String | Sí | Máximo 150 caracteres, no vacío |
| `genero` | String | Sí | Máximo 100 caracteres, no vacío |
| `estado_lectura` | String | Sí | `Pendiente`, `Leyendo` o `Leído` |
| `creado_en` | Date | Sí (lo asigna la app) | Fecha de creación en UTC |
| `actualizado_en` | Date | Sí (lo asigna la app) | Fecha de la última modificación en UTC |

Restricción de unicidad: no pueden existir dos libros con el mismo título y autor (sin distinguir mayúsculas ni acentos).

## 6. Ejemplos de uso

**Agregar un libro**
```
Título: El principito
Autor: Antoine de Saint-Exupéry
Género: Infantil
Estado de lectura (1) Pendiente, 2) Leyendo, 3) Leído): 3
✔ Libro agregado con ID 6650a1b2c3d4e5f607182930.
```

**Entradas no válidas (la aplicación las rechaza)**

| Entrada | Mensaje |
|---|---|
| ID `123` | El ID debe tener 24 caracteres hexadecimales. |
| Estado `Terminado` | Estado no válido. Usa uno de: Pendiente, Leyendo, Leído. |
| Título vacío | El campo 'titulo' no puede estar vacío. |
| Mismo título y autor que otro libro | Ya existe un libro con ese título y autor. |

**Búsqueda sin resultados**
```
Buscar por: 2
Texto a buscar: Tolkien
No se encontraron libros.
```

## Solución de problemas

- **"No se pudo conectar con MongoDB"**: el servidor no está en ejecución o la `MONGO_URI` es incorrecta. En Linux revisa `sudo systemctl status mongod`; con Docker, `docker ps`; en Atlas, revisa que tu IP esté en *Network Access*.
- **"Autenticación fallida"**: el usuario o la contraseña de la `MONGO_URI` no coinciden con los de Atlas o con los de tu servidor local.
- **"La cadena de conexión no es válida"**: revisa que empiece con `mongodb://` o `mongodb+srv://` y que la contraseña esté codificada en formato URL.
- **"documento(s) con estructura incorrecta fueron omitidos"**: algún documento de la colección fue insertado fuera de la aplicación y no cumple el esquema (por ejemplo, falta un campo o el estado no es válido). La aplicación lo informa y sigue funcionando. Puedes corregirlo con `mongosh` o eliminarlo.
- **Error de índice al iniciar**: si ya existía un índice `uq_titulo_autor` sin la collation indicada, elimínalo en `mongosh` con `db.libros.dropIndex("uq_titulo_autor")` y vuelve a ejecutar la aplicación.
- **`ModuleNotFoundError: No module named 'pymongo'`**: activa el entorno virtual y vuelve a ejecutar `pip install -r requirements.txt`.
