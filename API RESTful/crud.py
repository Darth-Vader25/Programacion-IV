"""Operaciones CRUD y búsqueda sobre KeyDB usando redis-py.

Comandos utilizados:
    INCR   -> genera el ID de cada libro
    SET    -> crea o actualiza un libro (SET NX para garantizar unicidad)
    GET    -> lee un libro por su clave
    MGET   -> lee varios libros en una sola ida y vuelta
    DEL    -> elimina un libro y su clave de unicidad
    SCAN   -> recorre las claves libro:* sin bloquear el servidor
    EXISTS -> comprueba si ya existe un título y autor
"""
import dataclasses
from contextlib import contextmanager

from redis.exceptions import (
    AuthenticationError,
    ConnectionError as RedisConnectionError,
    RedisError,
    ResponseError,
    TimeoutError as RedisTimeoutError,
)

import database
import models
from models import DocumentoInvalido

MENSAJE_DUPLICADO = "Ya existe un libro con ese título y autor."
TAMANO_LOTE = 500


class ErrorBaseDatos(Exception):
    """Error amigable para mostrar al usuario."""


class ErrorDuplicado(ErrorBaseDatos):
    """El título y autor ya existen. La API lo responde con 409."""


@contextmanager
def operacion():
    """Traduce las excepciones de redis-py a mensajes comprensibles.

    AuthenticationError es subclase de ConnectionError, por eso se captura primero.
    """
    try:
        yield
    except AuthenticationError as e:
        raise ErrorBaseDatos(
            "Autenticación fallida: revisa KEYDB_PASSWORD en el archivo .env."
        ) from e
    except (RedisConnectionError, RedisTimeoutError) as e:
        raise ErrorBaseDatos(
            "No se pudo conectar con KeyDB. Verifica que el servicio esté activo "
            "y que KEYDB_HOST y KEYDB_PORT en .env sean correctos."
        ) from e
    except ResponseError as e:
        raise ErrorBaseDatos(f"KeyDB rechazó la operación: {e}") from e
    except RedisError as e:
        raise ErrorBaseDatos(f"Error inesperado de KeyDB: {e}") from e


def _claves_libros():
    """SCAN sobre 'libro:*'. A diferencia de KEYS, no bloquea el servidor con bases grandes."""
    return [
        clave
        for clave in database.cliente().scan_iter(match=f"{models.PREFIJO_LIBRO}*", count=TAMANO_LOTE)
        if models.es_clave_libro(clave)
    ]


def _valores(claves):
    """Lee los valores con MGET en lotes. Devuelve pares (clave, valor)."""
    pares = []
    for i in range(0, len(claves), TAMANO_LOTE):
        lote = claves[i:i + TAMANO_LOTE]
        pares.extend(zip(lote, database.cliente().mget(lote)))
    return pares


def _convertir(pares):
    """Separa los libros válidos de los valores mal formados (no detiene la aplicación)."""
    libros, invalidos = [], []
    for clave, valor in pares:
        if valor is None:  # la clave se borró mientras la leíamos
            continue
        try:
            libros.append(models.json_a_libro(valor, clave))
        except DocumentoInvalido as e:
            invalidos.append(f"{clave}: {e}")
    libros.sort(key=lambda libro: libro.id)
    return libros, invalidos


def verificar_conexion():
    """Comprueba que KeyDB responde (PING). Se llama al iniciar la aplicación."""
    with operacion():
        database.cliente().ping()


def cerrar():
    database.cerrar_conexion()


def agregar_libro(titulo, autor, genero, estado):
    """Crea el libro y devuelve su ID.

    Orden de operaciones:
      1. Valida los datos antes de tocar la base de datos.
      2. Comprueba que el título y autor no existan (EXISTS).
      3. Genera el ID con INCR y reserva la clave única con SET NX.
      4. Guarda el JSON con SET. Si falla, libera la clave única.
    """
    titulo = models.validar_campo("titulo", titulo)
    autor = models.validar_campo("autor", autor)
    genero = models.validar_campo("genero", genero)
    estado = models.validar_campo("estado_lectura", estado)

    unica = models.clave_unica(titulo, autor)
    with operacion():
        r = database.cliente()
        if r.exists(unica):
            raise ErrorDuplicado(MENSAJE_DUPLICADO)

        libro_id = r.incr(models.CLAVE_CONTADOR)
        # NX: solo se escribe si la clave no existe (evita dos libros iguales en una carrera)
        if not r.set(unica, libro_id, nx=True):
            raise ErrorDuplicado(MENSAJE_DUPLICADO)

        libro = models.nuevo_libro(libro_id, titulo, autor, genero, estado)
        try:
            r.set(models.clave_libro(libro_id), models.libro_a_json(libro))
        except RedisError:
            r.delete(unica)
            raise
    return libro_id


def listar_libros():
    """Devuelve (libros, invalidos)."""
    with operacion():
        pares = _valores(_claves_libros())
    return _convertir(pares)


def obtener_libro(id_texto):
    """Devuelve el Libro o None si la clave no existe."""
    libro_id = models.validar_id(id_texto)
    clave = models.clave_libro(libro_id)
    with operacion():
        valor = database.cliente().get(clave)
    if valor is None:
        return None
    return models.json_a_libro(valor, clave)


def actualizar_libro(id_texto, titulo=None, autor=None, genero=None, estado=None):
    """Actualiza solo los campos recibidos (no vacíos). Devuelve el libro actualizado o None."""
    libro_id = models.validar_id(id_texto)
    clave = models.clave_libro(libro_id)

    cambios = {}
    for nombre, valor in (("titulo", titulo), ("autor", autor),
                          ("genero", genero), ("estado_lectura", estado)):
        if valor not in (None, ""):
            cambios[nombre] = models.validar_campo(nombre, valor)

    if not cambios:
        return obtener_libro(id_texto)

    with operacion():
        r = database.cliente()
        valor_actual = r.get(clave)
        if valor_actual is None:
            return None

        actual = models.json_a_libro(valor_actual, clave)
        nuevo = dataclasses.replace(actual, **cambios, actualizado_en=models.ahora_iso())

        # Si cambian título o autor, hay que mover la clave única
        vieja_unica = models.clave_unica(actual.titulo, actual.autor)
        nueva_unica = models.clave_unica(nuevo.titulo, nuevo.autor)
        if nueva_unica != vieja_unica:
            if not r.set(nueva_unica, libro_id, nx=True):
                raise ErrorDuplicado(MENSAJE_DUPLICADO)
            r.delete(vieja_unica)

        r.set(clave, models.libro_a_json(nuevo))
    return nuevo


def eliminar_libro(id_texto):
    """Devuelve True si se eliminó, False si la clave no existía."""
    libro_id = models.validar_id(id_texto)
    clave = models.clave_libro(libro_id)
    with operacion():
        r = database.cliente()
        valor = r.get(clave)
        if valor is None:
            return False

        try:
            libro = models.json_a_libro(valor, clave)
        except DocumentoInvalido:
            libro = None  # si está mal formado no sabemos su título; solo borramos la clave

        # Borra la clave única solo si apunta a este libro
        if libro is not None:
            unica = models.clave_unica(libro.titulo, libro.autor)
            if r.get(unica) == str(libro_id):
                r.delete(unica)
        r.delete(clave)
    return True


def buscar_libros(criterio, texto):
    """criterio: 'titulo', 'autor' o 'genero'. Coincidencia parcial sin distinguir mayúsculas.

    Devuelve (libros, invalidos). Una lista vacía significa que no hubo resultados.
    KeyDB no indexa texto por defecto, así que se recorren las claves con SCAN y se filtra en Python.
    """
    if criterio not in ("titulo", "autor", "genero"):
        raise DocumentoInvalido("Criterio de búsqueda no válido.")
    buscado = models.normalizar(texto or "")
    if not buscado:
        raise DocumentoInvalido("El texto de búsqueda no puede estar vacío.")

    with operacion():
        pares = _valores(_claves_libros())
    libros, invalidos = _convertir(pares)
    coincidencias = [
        libro for libro in libros
        if buscado in models.normalizar(getattr(libro, criterio))
    ]
    return coincidencias, invalidos
