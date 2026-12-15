"""Almacenamiento de artículos en SQLite.

SQLite viene incluido en Python (módulo sqlite3) y guarda toda la información
en un solo archivo. No hay que instalar ni configurar un servidor.
"""
import sqlite3

from modelo import Articulo

# Esquema de la tabla. CREATE ... IF NOT EXISTS permite ejecutarlo varias veces sin error.
ESQUEMA = """
CREATE TABLE IF NOT EXISTS articulos (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre          TEXT    NOT NULL,
    categoria       TEXT    NOT NULL,
    cantidad        REAL    NOT NULL CHECK (cantidad > 0),
    precio_unitario REAL    NOT NULL CHECK (precio_unitario >= 0),
    descripcion     TEXT    NOT NULL DEFAULT '',
    creado_en       TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE INDEX IF NOT EXISTS ix_articulos_nombre ON articulos (nombre);
CREATE INDEX IF NOT EXISTS ix_articulos_categoria ON articulos (categoria);
"""

# Columnas permitidas para buscar. Se usa un diccionario para que nunca se
# construya SQL con texto escrito por el usuario en el nombre de la columna.
CAMPOS_BUSQUEDA = {"nombre": "nombre", "categoria": "categoria"}


class ErrorAlmacenamiento(Exception):
    """No se pudo leer o escribir en la base de datos."""


def _escapar_like(texto):
    """Escapa %, _ y \\ para que se busquen como texto normal y no como comodines."""
    return texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _desde_fila(fila):
    """Convierte una fila de SQLite en un Articulo."""
    return Articulo(
        id=fila["id"],
        nombre=fila["nombre"],
        categoria=fila["categoria"],
        cantidad=float(fila["cantidad"]),
        precio_unitario=float(fila["precio_unitario"]),
        descripcion=fila["descripcion"] or "",
    )


class RepositorioArticulos:
    """Operaciones CRUD y búsqueda sobre la tabla de artículos."""

    def __init__(self, ruta="presupuesto.db"):
        try:
            self._conexion = sqlite3.connect(ruta)
            self._conexion.row_factory = sqlite3.Row  # permite acceder por nombre de columna
            self._conexion.executescript(ESQUEMA)
        except sqlite3.Error as e:
            raise ErrorAlmacenamiento(f"No se pudo abrir la base de datos '{ruta}': {e}") from e

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.cerrar()

    def cerrar(self):
        self._conexion.close()

    # ---------- Auxiliares ----------

    def _leer(self, sql, parametros=()):
        try:
            return self._conexion.execute(sql, parametros).fetchall()
        except sqlite3.Error as e:
            raise ErrorAlmacenamiento(f"Error al leer la base de datos: {e}") from e

    def _escribir(self, sql, parametros=()):
        try:
            # 'with' confirma los cambios si todo sale bien y los revierte si hay un error
            with self._conexion:
                return self._conexion.execute(sql, parametros)
        except sqlite3.Error as e:
            raise ErrorAlmacenamiento(f"Error al guardar en la base de datos: {e}") from e

    # ---------- Operaciones ----------

    def insertar(self, articulo):
        """Guarda un artículo nuevo y devuelve su ID."""
        cursor = self._escribir(
            "INSERT INTO articulos (nombre, categoria, cantidad, precio_unitario, descripcion) "
            "VALUES (?, ?, ?, ?, ?)",
            (articulo.nombre, articulo.categoria, articulo.cantidad,
             articulo.precio_unitario, articulo.descripcion),
        )
        return cursor.lastrowid

    def listar(self):
        """Todos los artículos, en el orden en que se registraron."""
        return [_desde_fila(f) for f in self._leer("SELECT * FROM articulos ORDER BY id")]

    def obtener(self, articulo_id):
        """El artículo con ese ID, o None si no existe."""
        filas = self._leer("SELECT * FROM articulos WHERE id = ?", (articulo_id,))
        return _desde_fila(filas[0]) if filas else None

    def buscar(self, campo, texto):
        """Coincidencias parciales en 'nombre' o 'categoria', sin distinguir mayúsculas.

        Limitación: LOWER de SQLite solo cambia letras ASCII. 'Á' no se convierte a 'á'.
        """
        if campo not in CAMPOS_BUSQUEDA:
            raise ValueError(f"Campo de búsqueda no válido: {campo}")
        patron = f"%{_escapar_like(texto.lower())}%"
        sql = (
            f"SELECT * FROM articulos "
            f"WHERE LOWER({CAMPOS_BUSQUEDA[campo]}) LIKE ? ESCAPE '\\' "
            f"ORDER BY id"
        )
        return [_desde_fila(f) for f in self._leer(sql, (patron,))]

    def actualizar(self, articulo):
        """Guarda los cambios de un artículo existente. True si lo encontró."""
        if articulo.id is None:
            raise ValueError("El artículo no tiene ID; no se puede actualizar.")
        cursor = self._escribir(
            "UPDATE articulos SET nombre = ?, categoria = ?, cantidad = ?, "
            "precio_unitario = ?, descripcion = ? WHERE id = ?",
            (articulo.nombre, articulo.categoria, articulo.cantidad,
             articulo.precio_unitario, articulo.descripcion, articulo.id),
        )
        return cursor.rowcount == 1

    def eliminar(self, articulo_id):
        """Elimina el artículo con ese ID. True si existía."""
        cursor = self._escribir("DELETE FROM articulos WHERE id = ?", (articulo_id,))
        return cursor.rowcount == 1
