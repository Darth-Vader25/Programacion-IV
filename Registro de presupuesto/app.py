"""Aplicación de consola para gestionar artículos de un presupuesto.

Uso:
    python app.py                  # usa presupuesto.db en la carpeta actual
    python app.py --db otro.db     # usa otro archivo de base de datos

Esta capa solo pide datos, muestra mensajes y llama al repositorio.
Las reglas de validación están en modelo.py y el almacenamiento en repositorio.py.
"""
import argparse
import dataclasses
import sys

from modelo import (
    Articulo,
    ErrorValidacion,
    validar_busqueda,
    validar_categoria,
    validar_cantidad,
    validar_descripcion,
    validar_id,
    validar_nombre,
    validar_precio,
)
from repositorio import ErrorAlmacenamiento, RepositorioArticulos

MENU = """
===== PRESUPUESTO: ARTÍCULOS =====
1. Registrar artículo
2. Buscar artículos
3. Editar artículo
4. Eliminar artículo
5. Listar todos los artículos
6. Salir
"""

ANCHO_NOMBRE = 22
ANCHO_CATEGORIA = 13
ANCHO_DESCRIPCION = 30


# ---------- Formato y pedido de datos ----------

def _formato_numero(valor):
    """Muestra 10.0 como '10' y 2.5 como '2.5', con separador de miles."""
    return f"{valor:,.2f}".rstrip("0").rstrip(".")


def _dinero(valor):
    return f"{valor:,.2f}"


def _recortar(texto, ancho):
    """Acorta un texto largo con '...' para que la tabla quede alineada."""
    return texto if len(texto) <= ancho else texto[:ancho - 3] + "..."


def pedir_campo(mensaje, validador):
    """Pide un dato hasta que sea válido. Devuelve el valor ya validado."""
    while True:
        texto = input(mensaje)
        try:
            return validador(texto)
        except ErrorValidacion as e:
            print(f"  ⚠ {e}")


def _pedir_cambio(etiqueta, valor_actual, validador):
    """Para editar: Enter conserva el valor actual. Devuelve el nuevo valor o None."""
    while True:
        texto = input(f"{etiqueta} [{valor_actual}]: ").strip()
        if texto == "":
            return None
        try:
            return validador(texto)
        except ErrorValidacion as e:
            print(f"  ⚠ {e}")


def _validar_descripcion_edicion(texto):
    """En edición, '-' borra la descripción. Cualquier otro texto se valida normalmente."""
    return "" if texto == "-" else validar_descripcion(texto)


# ---------- Tabla ----------

def mostrar_tabla(articulos):
    """Imprime los artículos en columnas alineadas, con total general al final."""
    if not articulos:
        print("\nNo se encontraron artículos.")
        return

    encabezado = (
        f"{'ID':>4}  {'Nombre':<{ANCHO_NOMBRE}} {'Categoría':<{ANCHO_CATEGORIA}} "
        f"{'Cantidad':>9} {'Precio':>11} {'Total':>12}  Descripción"
    )
    print()
    print(encabezado)
    print("-" * len(encabezado))
    for a in articulos:
        print(
            f"{a.id:>4}  "
            f"{_recortar(a.nombre, ANCHO_NOMBRE):<{ANCHO_NOMBRE}} "
            f"{_recortar(a.categoria, ANCHO_CATEGORIA):<{ANCHO_CATEGORIA}} "
            f"{_formato_numero(a.cantidad):>9} "
            f"{_dinero(a.precio_unitario):>11} "
            f"{_dinero(a.total):>12}  "
            f"{_recortar(a.descripcion, ANCHO_DESCRIPCION)}"
        )
    suma = sum(a.total for a in articulos)
    print(f"\n{len(articulos)} artículo(s). Total general: {_dinero(suma)}")


# ---------- Selección de un artículo existente ----------

def seleccionar_articulo(repo):
    """Pide un ID o un nombre y devuelve el artículo elegido, o None si no hay selección."""
    texto = input("ID o nombre del artículo: ").strip()
    if not texto:
        print("✖ Debes ingresar un ID o un nombre.")
        return None

    # Si son solo dígitos, se trata como ID
    if texto.isdecimal():
        articulo = repo.obtener(int(texto))
        if articulo is None:
            print(f"✖ No existe un artículo con ID {texto}.")
        return articulo

    coincidencias = repo.buscar("nombre", texto)
    if not coincidencias:
        print(f"✖ No se encontró ningún artículo con el nombre «{texto}».")
        return None

    # Si hay coincidencia exacta (sin distinguir mayúsculas), se prefiere sobre las parciales
    exactas = [a for a in coincidencias if a.nombre.lower() == texto.lower()]
    opciones = exactas or coincidencias
    if len(opciones) == 1:
        return opciones[0]

    print(f"Hay {len(opciones)} artículos con ese nombre. Elige uno por su ID:")
    mostrar_tabla(opciones)
    ids_validos = {a.id for a in opciones}
    while True:
        try:
            elegido = validar_id(input("ID del artículo: "))
        except ErrorValidacion as e:
            print(f"  ⚠ {e}")
            continue
        if elegido in ids_validos:
            return next(a for a in opciones if a.id == elegido)
        print("  ⚠ Ese ID no está en la lista.")


# ---------- Acciones del menú ----------

def registrar(repo):
    print("\n--- Registrar artículo ---")
    nombre = pedir_campo("Nombre: ", validar_nombre)
    categoria = pedir_campo("Categoría: ", validar_categoria)
    cantidad = pedir_campo("Cantidad (ejemplo: 10 o 2.5): ", validar_cantidad)
    precio = pedir_campo("Precio unitario (ejemplo: 0.50): ", validar_precio)
    descripcion = pedir_campo("Descripción (opcional, Enter para omitir): ", validar_descripcion)

    articulo = Articulo(nombre, categoria, cantidad, precio, descripcion)
    nuevo_id = repo.insertar(articulo)
    print(f"✔ Artículo registrado con ID {nuevo_id}. Total: {_dinero(articulo.total)}")


def buscar(repo):
    print("\n--- Buscar artículos ---")
    print("1) Por nombre\n2) Por categoría")
    criterios = {"1": "nombre", "2": "categoria"}
    opcion = input("Buscar por: ").strip()
    if opcion not in criterios:
        print("✖ Opción no válida.")
        return

    texto = pedir_campo("Texto a buscar: ", validar_busqueda)
    mostrar_tabla(repo.buscar(criterios[opcion], texto))


def editar(repo):
    print("\n--- Editar artículo ---")
    articulo = seleccionar_articulo(repo)
    if articulo is None:
        return

    print(f"Editando «{articulo.nombre}» (ID {articulo.id}). Enter mantiene el valor actual.")
    campos = [
        ("nombre", "Nombre", articulo.nombre, validar_nombre),
        ("categoria", "Categoría", articulo.categoria, validar_categoria),
        ("cantidad", "Cantidad", _formato_numero(articulo.cantidad), validar_cantidad),
        ("precio_unitario", "Precio unitario", _formato_numero(articulo.precio_unitario), validar_precio),
        ("descripcion", "Descripción (- para borrar)", articulo.descripcion or "-",
         _validar_descripcion_edicion),
    ]

    cambios = {}
    for clave, etiqueta, actual, validador in campos:
        nuevo = _pedir_cambio(etiqueta, actual, validador)
        if nuevo is not None:
            cambios[clave] = nuevo

    if not cambios:
        print("No se hicieron cambios.")
        return

    # replace() crea una copia con los cambios y conserva el ID
    actualizado = dataclasses.replace(articulo, **cambios)
    if repo.actualizar(actualizado):
        print(f"✔ Artículo actualizado. Nuevo total: {_dinero(actualizado.total)}")
    else:
        print("✖ El artículo ya no existe.")


def eliminar(repo):
    print("\n--- Eliminar artículo ---")
    articulo = seleccionar_articulo(repo)
    if articulo is None:
        return

    confirmar = input(f"¿Eliminar «{articulo.nombre}» (ID {articulo.id})? (s/n): ").strip().lower()
    if confirmar != "s":
        print("Operación cancelada.")
        return

    if repo.eliminar(articulo.id):
        print("✔ Artículo eliminado.")
    else:
        print("✖ El artículo ya no existe.")


def listar(repo):
    print("\n--- Listado de artículos ---")
    mostrar_tabla(repo.listar())


ACCIONES = {
    "1": registrar,
    "2": buscar,
    "3": editar,
    "4": eliminar,
    "5": listar,
}


# ---------- Programa principal ----------

def parsear_argumentos(argv):
    parser = argparse.ArgumentParser(description="Gestión de artículos de un presupuesto.")
    parser.add_argument("--db", default="presupuesto.db", help="archivo de base de datos SQLite")
    return parser.parse_args(argv)


def main(argv=None):
    args = parsear_argumentos(argv)

    try:
        repo = RepositorioArticulos(args.db)
    except ErrorAlmacenamiento as e:
        print(f"✖ {e}")
        return 1

    print("Bienvenido. Gestiona los artículos de tu presupuesto.")
    try:
        while True:
            print(MENU)
            opcion = input("Elige una opción: ").strip()
            if opcion == "6":
                print("¡Hasta pronto!")
                break

            accion = ACCIONES.get(opcion)
            if accion is None:
                print("✖ Opción no válida. Elige un número del 1 al 6.")
                continue

            try:
                accion(repo)
            except ErrorAlmacenamiento as e:
                print(f"✖ {e}")
            except KeyboardInterrupt:
                print("\nOperación cancelada.")
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma finalizado.")
    finally:
        repo.cerrar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
