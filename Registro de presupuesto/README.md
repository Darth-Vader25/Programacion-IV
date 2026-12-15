# Presupuesto: gestión de artículos (línea de comandos)

Aplicación de consola en Python para llevar el control de insumos, costos y otros componentes de un presupuesto. Permite registrar, buscar, editar, eliminar y listar artículos. Los datos se guardan en una base de datos SQLite local.

## Requisitos

- Python 3.9 o superior.
- Sin dependencias externas: SQLite viene incluido en Python.

## 1. Ejecución

```bash
cd presupuesto_articulos
python app.py                 # Windows también: py app.py
```

Por defecto usa el archivo `presupuesto.db` de la carpeta actual; se crea la primera vez. Para usar otro archivo:
```bash
python app.py --db mi_presupuesto.db
```

## 2. Menú

```
===== PRESUPUESTO: ARTÍCULOS =====
1. Registrar artículo
2. Buscar artículos
3. Editar artículo
4. Eliminar artículo
5. Listar todos los artículos
6. Salir
```

| Opción | Qué hace |
|---|---|
| 1 | Pide nombre, categoría, cantidad, precio unitario y descripción (opcional) |
| 2 | Busca por nombre o por categoría, sin distinguir mayúsculas |
| 3 | Edita un artículo por ID o nombre. Enter mantiene el valor actual |
| 4 | Elimina un artículo por ID o nombre, previa confirmación |
| 5 | Muestra la tabla completa con total general |
| 6 | Sale del programa |

### Ejemplo de sesión

```
Elige una opción: 1
--- Registrar artículo ---
Nombre: Lápices
Categoría: Materiales
Cantidad (ejemplo: 10 o 2.5): 10
Precio unitario (ejemplo: 0.50): 0,5
Descripción (opcional, Enter para omitir): Caja de 12
✔ Artículo registrado con ID 1. Total: 5.00

Elige una opción: 5
  ID  Nombre                 Categoría      Cantidad      Precio        Total  Descripción
------------------------------------------------------------------------------------------
   1  Lápices                Materiales           10        0.50         5.00  Caja de 12

1 artículo(s). Total general: 5.00
```

### Seleccionar un artículo (editar y eliminar)

Puedes escribir el **ID** o el **nombre**:
- Si escribes un ID, se usa ese artículo directamente.
- Si escribes un nombre y hay una sola coincidencia, se usa ese artículo.
- Si hay varias coincidencias, se prefiere la que tiene el mismo nombre exacto. Si aun así quedan varias, la aplicación muestra la lista y pide el ID.

Para **borrar la descripción** al editar, escribe `-`.

## 3. Reglas de validación

| Campo | Regla | Ejemplo de error |
|---|---|---|
| Nombre | Obligatorio, máximo 100 caracteres | «El campo 'nombre' no puede estar vacío.» |
| Categoría | Obligatoria, máximo 60 caracteres | «El campo 'categoria' no puede estar vacío.» |
| Cantidad | Número mayor que 0. Acepta `10`, `2.5` o `2,5` | «La cantidad debe ser mayor que 0.» |
| Precio unitario | Número mayor o igual que 0 | «El precio unitario no puede ser negativo.» |
| Descripción | Opcional, máximo 300 caracteres | «El campo 'descripcion' admite un máximo de 300 caracteres.» |
| ID | Entero positivo | «El ID debe ser un número entero positivo.» |

Los errores no cancelan la operación: la aplicación vuelve a pedir ese dato. Se rechazan `nan`, `inf`, textos y números negativos donde no corresponden.

**Nota sobre el formato numérico:** usa punto o coma como decimal, sin separador de miles. `1,000` se interpreta como `1.0`, no como mil.

El **total** de cada artículo es cantidad × precio unitario, redondeado a centavos.

## 4. Almacenamiento

Los artículos se guardan en la tabla `articulos` de SQLite:

| Columna | Tipo | Notas |
|---|---|---|
| `id` | INTEGER | Clave primaria, autoincremental |
| `nombre` | TEXT | Obligatorio |
| `categoria` | TEXT | Obligatorio |
| `cantidad` | REAL | Mayor que 0 (restricción en la base de datos) |
| `precio_unitario` | REAL | Mayor o igual que 0 (restricción en la base de datos) |
| `descripcion` | TEXT | Puede estar vacía |
| `creado_en` | TEXT | Fecha y hora de registro |

Las consultas usan parámetros (`?`), nunca concatenación de texto del usuario, para evitar inyección SQL.

## 5. Estructura del código

```
presupuesto_articulos/
├── app.py              # Interfaz de terminal: menú, pedido de datos, tabla
├── modelo.py           # Clase Articulo y reglas de validación (sin base de datos)
├── repositorio.py      # Acceso a SQLite: insertar, listar, buscar, actualizar, eliminar
├── test_presupuesto.py # Pruebas de validaciones y del repositorio
├── requirements.txt
├── .gitignore
└── README.md
```

Cada capa solo depende de la siguiente: `app.py` usa `modelo.py` y `repositorio.py`, y `repositorio.py` usa `modelo.py`. Así se puede cambiar SQLite por otro almacenamiento sin tocar las reglas, o cambiar la terminal por una interfaz web sin tocar la base de datos.

Manejo de errores:
- Datos inválidos: `ErrorValidacion`, con un mensaje claro que se muestra y vuelve a pedir el dato.
- Base de datos inaccesible o dañada: `ErrorAlmacenamiento`, que muestra el mensaje y devuelve al menú sin cerrar el programa.
- Ctrl+C dentro de una operación: cancela esa operación y vuelve al menú.
- Ctrl+C o fin de entrada en el menú: el programa termina cerrando la base de datos.

## 6. Pruebas

```bash
python -m unittest -v
```

Las pruebas cubren:
- Validaciones: separadores decimales, valores inválidos, campos vacíos o demasiado largos, IDs.
- Repositorio: insertar, obtener, listar, buscar (con el símbolo `%` tratado como texto), actualizar, eliminar.

Las pruebas usan una base de datos temporal y no tocan `presupuesto.db`.

## 7. Limitaciones

- **Acentos en la búsqueda:** `LOWER` de SQLite solo convierte letras ASCII. Buscar `lápi` encuentra `Lápices`, pero buscar `LÁPI` no encuentra `Lápices`. Para corregirlo se normalizaría el texto en Python antes de guardarlo.
- **Nombres repetidos:** se permiten artículos con el mismo nombre. Al editar o eliminar por nombre, la aplicación pide el ID si hay varias coincidencias exactas.
- **Un usuario a la vez:** SQLite admite un escritor simultáneo. Para varios usuarios se usaría un servidor de base de datos.
- **Números de punto flotante:** los precios y cantidades se guardan como `REAL`. Para contabilidad formal se guardarían en centavos enteros o con `decimal.Decimal`.
- **Sin historial:** los cambios sobrescriben los datos anteriores.
