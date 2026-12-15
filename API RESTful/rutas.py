"""Endpoints REST de /books.

Cada función solo valida la petición, llama a crud.py y devuelve JSON.
Los errores se lanzan como ErrorAPI o como excepciones de la capa de datos;
app.py los convierte en respuestas con el código HTTP correspondiente.

    GET    /books            200  lista (acepta ?criterio=&texto= para buscar)
    GET    /books/<id>       200  un libro, o 404
    POST   /books            201  crea un libro; 400 si los datos no son válidos
    PUT    /books/<id>       200  reemplaza los datos de un libro; 400 o 404
    DELETE /books/<id>       200  elimina un libro; 404 si no existe
"""
from dataclasses import asdict

from flask import Blueprint, jsonify, request, url_for

import crud
import models
from auth import requiere_token
from errores import ErrorAPI
from models import DocumentoInvalido

bp = Blueprint("libros", __name__, url_prefix="/books")

CAMPOS = ("titulo", "autor", "genero", "estado_lectura")


def _leer_json():
    """Devuelve el cuerpo JSON como dict o lanza 400."""
    if not request.is_json:
        raise ErrorAPI(400, "El cuerpo debe enviarse como JSON (Content-Type: application/json).")
    datos = request.get_json(silent=True)
    if datos is None:
        raise ErrorAPI(400, "El cuerpo JSON no es válido.")
    if not isinstance(datos, dict):
        raise ErrorAPI(400, "El cuerpo JSON debe ser un objeto con los campos del libro.")
    return datos


def _validar_cuerpo(datos):
    """Valida los cuatro campos del libro. Si algo falla, lanza 400 con los errores por campo."""
    limpios, campos = {}, {}
    for campo in CAMPOS:
        if campo not in datos:
            campos[campo] = "Campo obligatorio."
            continue
        try:
            limpios[campo] = models.validar_campo(campo, datos[campo])
        except DocumentoInvalido as e:
            campos[campo] = str(e)

    extra = sorted(set(datos) - set(CAMPOS))
    if extra:
        campos["desconocidos"] = f"Campos no admitidos: {', '.join(extra)}."

    if campos:
        raise ErrorAPI(400, "Los datos del libro no son válidos.", campos)
    return limpios


@bp.get("")
@requiere_token
def listar():
    texto = request.args.get("texto", "").strip()
    if texto:
        criterio = request.args.get("criterio", "titulo")
        libros, invalidos = crud.buscar_libros(criterio, texto)
    else:
        libros, invalidos = crud.listar_libros()

    return jsonify({
        "total": len(libros),
        "datos": [asdict(libro) for libro in libros],
        "invalidos": invalidos,
    }), 200


@bp.get("/<libro_id>")
@requiere_token
def obtener(libro_id):
    libro = crud.obtener_libro(libro_id)
    if libro is None:
        raise ErrorAPI(404, f"No existe un libro con id {libro_id}.")
    return jsonify(asdict(libro)), 200


@bp.post("")
@requiere_token
def crear():
    datos = _validar_cuerpo(_leer_json())
    libro_id = crud.agregar_libro(
        datos["titulo"], datos["autor"], datos["genero"], datos["estado_lectura"]
    )
    libro = crud.obtener_libro(str(libro_id))

    respuesta = jsonify(asdict(libro))
    respuesta.status_code = 201
    # Location indica la URL del recurso creado, como manda HTTP
    respuesta.headers["Location"] = url_for("libros.obtener", libro_id=libro_id)
    return respuesta


@bp.put("/<libro_id>")
@requiere_token
def actualizar(libro_id):
    datos = _validar_cuerpo(_leer_json())
    libro = crud.actualizar_libro(
        libro_id,
        titulo=datos["titulo"],
        autor=datos["autor"],
        genero=datos["genero"],
        estado=datos["estado_lectura"],
    )
    if libro is None:
        raise ErrorAPI(404, f"No existe un libro con id {libro_id}.")
    return jsonify(asdict(libro)), 200


@bp.delete("/<libro_id>")
@requiere_token
def eliminar(libro_id):
    if not crud.eliminar_libro(libro_id):
        raise ErrorAPI(404, f"No existe un libro con id {libro_id}.")
    return jsonify({"mensaje": "Libro eliminado.", "id": int(libro_id)}), 200
