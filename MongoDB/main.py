"""Aplicación de consola para gestionar una biblioteca personal (MongoDB + pymongo)."""
import sys

import crud
import models
from crud import ErrorBaseDatos
from models import DocumentoInvalido, ESTADOS_LECTURA


def pedir_texto(mensaje, obligatorio=True):
    while True:
        valor = input(mensaje).strip()
        if valor or not obligatorio:
            return valor
        print("  ⚠ Este campo no puede estar vacío.")


def pedir_estado(obligatorio=True):
    opciones = ", ".join(f"{i}) {e}" for i, e in enumerate(ESTADOS_LECTURA, 1))
    while True:
        valor = input(f"Estado de lectura ({opciones}): ").strip()
        if not valor and not obligatorio:
            return ""
        if valor.isdigit() and 1 <= int(valor) <= len(ESTADOS_LECTURA):
            return ESTADOS_LECTURA[int(valor) - 1]
        print("  ⚠ Opción no válida.")


def pedir_id(mensaje="ID del libro (24 caracteres): "):
    while True:
        valor = input(mensaje).strip()
        try:
            models.validar_id(valor)
            return valor
        except DocumentoInvalido as e:
            print(f"  ⚠ {e}")


def mostrar_libros(libros, invalidos=()):
    if not libros:
        print("\nNo se encontraron libros.")
    else:
        print(f"\n{'ID':<26}{'Título':<30}{'Autor':<22}{'Género':<16}{'Estado':<10}")
        print("-" * 104)
        for l in libros:
            print(f"{l.id:<26}{l.titulo[:28]:<30}{l.autor[:20]:<22}"
                  f"{l.genero[:14]:<16}{l.estado_lectura:<10}")
    if invalidos:
        print(f"\n⚠ {len(invalidos)} documento(s) con estructura incorrecta fueron omitidos:")
        for linea in invalidos:
            print(f"   - {linea}")


def opcion_agregar():
    print("\n--- Agregar nuevo libro ---")
    titulo = pedir_texto("Título: ")
    autor = pedir_texto("Autor: ")
    genero = pedir_texto("Género: ")
    estado = pedir_estado()
    libro_id = crud.agregar_libro(titulo, autor, genero, estado)
    print(f"✔ Libro agregado con ID {libro_id}.")


def opcion_actualizar():
    print("\n--- Actualizar libro ---")
    libro_id = pedir_id()
    libro = crud.obtener_libro(libro_id)
    if libro is None:
        print("✖ No existe un libro con ese ID.")
        return
    print(f"Libro actual: {libro.titulo} | {libro.autor} | {libro.genero} | {libro.estado_lectura}")
    print("(Deja vacío lo que no quieras cambiar)")
    titulo = pedir_texto("Nuevo título: ", obligatorio=False)
    autor = pedir_texto("Nuevo autor: ", obligatorio=False)
    genero = pedir_texto("Nuevo género: ", obligatorio=False)
    estado = pedir_estado(obligatorio=False)
    actualizado = crud.actualizar_libro(libro_id, titulo, autor, genero, estado)
    if actualizado is None:
        print("✖ El libro ya no existe.")
    else:
        print("✔ Libro actualizado.")


def opcion_eliminar():
    print("\n--- Eliminar libro ---")
    libro_id = pedir_id()
    libro = crud.obtener_libro(libro_id)
    if libro is None:
        print("✖ No existe un libro con ese ID.")
        return
    confirmar = input(f"¿Eliminar '{libro.titulo}'? (s/n): ").strip().lower()
    if confirmar == "s":
        if crud.eliminar_libro(libro_id):
            print("✔ Libro eliminado.")
        else:
            print("✖ El libro ya no existe.")
    else:
        print("Operación cancelada.")


def opcion_listar():
    print("\n--- Listado de libros ---")
    libros, invalidos = crud.listar_libros()
    mostrar_libros(libros, invalidos)


def opcion_buscar():
    print("\n--- Buscar libros ---")
    print("1) Por título\n2) Por autor\n3) Por género")
    criterios = {"1": "titulo", "2": "autor", "3": "genero"}
    eleccion = input("Buscar por: ").strip()
    if eleccion not in criterios:
        print("✖ Opción no válida.")
        return
    texto = pedir_texto("Texto a buscar: ")
    libros, invalidos = crud.buscar_libros(criterios[eleccion], texto)
    mostrar_libros(libros, invalidos)


MENU = """
===== BIBLIOTECA PERSONAL (MongoDB) =====
1. Agregar nuevo libro
2. Actualizar información de un libro
3. Eliminar libro existente
4. Ver listado de libros
5. Buscar libros
6. Salir
"""

ACCIONES = {
    "1": opcion_agregar,
    "2": opcion_actualizar,
    "3": opcion_eliminar,
    "4": opcion_listar,
    "5": opcion_buscar,
}


def main():
    # Comprueba la conexión, crea los índices y falla de forma clara si MongoDB no responde
    try:
        crud.verificar_conexion()
    except ErrorBaseDatos as e:
        print(f"✖ {e}")
        print("  Revisa MONGO_URI y que el servidor de MongoDB esté en ejecución.")
        sys.exit(1)

    try:
        while True:
            print(MENU)
            opcion = input("Elige una opción: ").strip()
            if opcion == "6":
                print("¡Hasta pronto!")
                break
            accion = ACCIONES.get(opcion)
            if accion is None:
                print("✖ Opción no válida.")
                continue
            try:
                accion()
            except (ErrorBaseDatos, DocumentoInvalido) as e:
                print(f"✖ {e}")
            except (KeyboardInterrupt, EOFError):
                print("\nOperación cancelada.")
    finally:
        crud.cerrar()


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma finalizado.")
