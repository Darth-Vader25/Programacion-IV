# Biblioteca Personal — KeyDB + redis-py

Aplicación de consola en Python para gestionar una biblioteca personal. Esta versión usa **KeyDB**, un almacenamiento en memoria compatible con el protocolo de Redis. Cada libro se guarda como un **objeto JSON** bajo una clave única, y la aplicación se comunica con el servidor mediante **redis-py**.

## Funcionalidades

1. Agregar nuevo libro (título, autor, género y estado de lectura)
2. Actualizar cualquier dato de un libro, incluido el estado de lectura
3. Eliminar un libro
4. Ver el listado de libros
5. Buscar libros por título, autor o género (coincidencia parcial, sin distinguir mayúsculas)
6. Salir

## Estructura del proyecto

```
biblioteca_keydb/
├── main.py            # Menú interactivo
├── crud.py            # Operaciones CRUD (SET, GET, DEL, SCAN...) y traducción de errores
├── models.py          # Esquema, validaciones y serialización JSON
├── database.py        # Conexión a KeyDB con redis-py y lectura de .env
├── .env.example       # Plantilla de variables de conexión
├── .gitignore         # Evita subir .env y el entorno virtual
├── requirements.txt   # Dependencias
└── README.md
```

## 1. Instalar KeyDB

KeyDB usa el puerto `6379` por defecto, igual que Redis. Para el curso se recomienda **Docker**, porque funciona igual en Windows, Linux y macOS.

**Opción A: Docker (recomendada)**

Instala Docker Desktop (Windows/macOS) o Docker Engine (Linux) y ejecuta:
```bash
docker run -d --name keydb -p 6379:6379 eqalpha/keydb:latest keydb-server --requirepass tu_clave --appendonly yes
```
- `--requirepass` define la contraseña. Reemplaza `tu_clave` por la que vayas a usar en `.env`.
- `--appendonly yes` guarda los datos en disco además de la memoria, para no perderlos al reiniciar.

Verifica que el servidor responde:
```bash
docker exec -it keydb keydb-cli -a tu_clave ping
```
Debe responder `PONG`.

**Opción B: instalación nativa en Linux**

Sigue la guía de compilación o de paquetes en https://docs.keydb.dev/ y arranca el servicio. Después verifica con `keydb-cli ping` (o con `redis-cli ping`, porque el protocolo es el mismo).

**Windows sin Docker**

KeyDB no tiene instalador oficial para Windows. Usa Docker Desktop (opción A) o WSL2 con Ubuntu (opción B).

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

## 3. Configurar la conexión (.env)

Copia la plantilla y edita los valores:
```bash
# Linux / macOS
cp .env.example .env
# Windows (PowerShell)
Copy-Item .env.example .env
```

Contenido de `.env`:
```
KEYDB_HOST=localhost
KEYDB_PORT=6379
KEYDB_PASSWORD=tu_clave
KEYDB_DB=0
KEYDB_TIMEOUT=5
```

| Variable | Valor por defecto | Descripción |
|---|---|---|
| `KEYDB_HOST` | `localhost` | Dirección del servidor |
| `KEYDB_PORT` | `6379` | Puerto del servidor |
| `KEYDB_PASSWORD` | *(vacío)* | Contraseña; déjala vacía si el servidor no la tiene |
| `KEYDB_DB` | `0` | Número de base lógica (0 a 15 por defecto) |
| `KEYDB_TIMEOUT` | `5` | Segundos de espera para conectar y leer |

No subas el archivo `.env` a un repositorio: `.gitignore` ya lo excluye.

## 4. Ejecutar la aplicación

```bash
python main.py
```

Al iniciar, la aplicación envía un `PING` al servidor. Si no responde, muestra un mensaje claro y termina.

## 5. Cómo se guardan los datos

KeyDB no tiene tablas ni documentos. Todo se guarda como pares **clave → valor**:

| Clave | Valor | Uso |
|---|---|---|
| `libro:<id>` | Cadena JSON con los datos del libro | Un libro por clave |
| `libros:contador` | Entero | Genera los IDs con `INCR` |
| `unico:<titulo>\|<autor>` | ID del libro | Impide dos libros con el mismo título y autor |

Ejemplo del valor de `libro:1`:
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

Campos del libro:

| Campo | Tipo | Reglas |
|---|---|---|
| `id` | Entero | Lo asigna la aplicación con `INCR`; debe coincidir con la clave |
| `titulo` | Texto | Obligatorio, máximo 200 caracteres |
| `autor` | Texto | Obligatorio, máximo 150 caracteres |
| `genero` | Texto | Obligatorio, máximo 100 caracteres |
| `estado_lectura` | Texto | `Pendiente`, `Leyendo` o `Leído` |
| `creado_en` / `actualizado_en` | Fecha ISO 8601 en UTC | Los asigna la aplicación |

### Operaciones CRUD y comandos de KeyDB

| Acción del menú | Comandos principales |
|---|---|
| 1. Agregar | `EXISTS` (duplicado), `INCR` (ID), `SET ... NX` (reserva el título y autor), `SET` (guarda el JSON) |
| 2. Actualizar | `GET`, `SET` (y `SET NX` + `DEL` si cambia título o autor) |
| 3. Eliminar | `GET`, `DEL` (libro y clave única) |
| 4. Listar | `SCAN` con `MATCH libro:*`, `MGET` en lotes |
| 5. Buscar | `SCAN` y `MGET`, luego filtro en Python sin distinguir mayúsculas |

## 6. Ejemplos de uso

**Agregar un libro**
```
Título: El principito
Autor: Antoine de Saint-Exupéry
Género: Infantil
Estado de lectura (1) Pendiente, 2) Leyendo, 3) Leído): 3
✔ Libro agregado con ID 1.
```

**Entradas no válidas (la aplicación las rechaza)**

| Entrada | Mensaje |
|---|---|
| ID `abc` o `0` | El ID debe ser un número entero positivo. |
| Estado `Terminado` | Estado no válido. Usa uno de: Pendiente, Leyendo, Leído. |
| Título vacío | El campo 'titulo' no puede estar vacío. |
| Mismo título y autor que otro libro | Ya existe un libro con ese título y autor. |
| ID inexistente | No existe un libro con ese ID. |

**Búsqueda sin resultados**
```
Buscar por: 2
Texto a buscar: Tolkien
No se encontraron libros.
```

## 7. Inspeccionar los datos desde la consola

Útil para entender cómo se guardan las claves:
```bash
docker exec -it keydb keydb-cli -a tu_clave
```
```
GET libro:1                          # devuelve el JSON del libro
GET libros:contador                  # último ID generado
KEYS unico:*                         # solo para depuración; en producción conviene SCAN
SCAN 0 MATCH libro:* COUNT 100       # recorrido seguro de las claves de libros
TTL libro:1                          # -1 significa que la clave no expira
DEL libro:1                          # borra manualmente (no borra su clave única)
```

## Manejo de errores

| Situación | Mensaje mostrado |
|---|---|
| Servidor apagado o host/puerto incorrectos | No se pudo conectar con KeyDB… |
| Contraseña incorrecta | Autenticación fallida… revisa KEYDB_PASSWORD |
| Clave no encontrada (ID inexistente) | No existe un libro con ese ID. |
| Valor con JSON inválido o campos faltantes | Se omite y se informa en el listado o búsqueda |
| Duplicado de título y autor | Ya existe un libro con ese título y autor. |
| Comando rechazado por el servidor | KeyDB rechazó la operación… |

## Solución de problemas

- **"No se pudo conectar con KeyDB"**: revisa que el contenedor esté activo (`docker ps`) y que `KEYDB_HOST` y `KEYDB_PORT` coincidan con el `-p` de Docker.
- **"Autenticación fallida"**: `KEYDB_PASSWORD` en `.env` debe ser igual al valor de `--requirepass`.
- **El programa no encuentra `.env`**: ejecuta `python main.py` desde la carpeta del proyecto, donde está el archivo.
- **Los datos desaparecen al reiniciar**: el servidor se inició sin `--appendonly yes`. Vuelve a crear el contenedor con esa opción.
- **Registro omitido en el listado**: alguien modificó la clave `libro:<id>` fuera de la aplicación. Corrígela con `SET` o bórrala con `DEL`.
- **`ModuleNotFoundError: No module named 'redis'`**: activa el entorno virtual y ejecuta `pip install -r requirements.txt`.

## Limitaciones y decisiones de diseño

- **Búsqueda:** KeyDB no tiene índices de texto por defecto, así que buscar recorre todas las claves `libro:*`. Es adecuado para una biblioteca personal. Para grandes volúmenes se usarían estructuras auxiliares o el módulo de búsqueda de Redis/KeyDB.
- **Unicidad:** la comprobación `EXISTS` seguida de `SET NX` evita duplicados en la práctica, pero no es una transacción completa. Una mejora para el curso sería usar un script Lua o `WATCH`.
- **Persistencia:** KeyDB guarda los datos en memoria. Con `--appendonly yes` también los escribe en disco.
- **Por qué `SCAN` y no `KEYS`:** `KEYS` recorre todo el espacio de claves de una vez y puede bloquear el servidor; `SCAN` lo hace por partes.
