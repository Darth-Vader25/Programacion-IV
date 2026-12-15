"""API RESTful de la biblioteca personal (Flask + KeyDB).

Ejecución de desarrollo:
    python app.py

Ejecución en producción (desde la carpeta del proyecto):
    gunicorn -w 4 -b 127.0.0.1:5001 app:app
"""
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

import crud
from config import Config
from crud import ErrorBaseDatos, ErrorDuplicado
from errores import ErrorAPI
from models import DocumentoInvalido
from rutas import bp

MENSAJES_HTTP = {
    404: "La ruta solicitada no existe.",
    405: "El método HTTP no está permitido para esta ruta.",
}


def _respuesta_error(estado, mensaje, campos=None):
    cuerpo = {"error": {"codigo": estado, "mensaje": mensaje}}
    if campos:
        cuerpo["error"]["campos"] = campos
    return jsonify(cuerpo), estado


def crear_app(configuracion=Config):
    app = Flask(__name__)
    app.config.from_object(configuracion)
    app.register_blueprint(bp)

    @app.errorhandler(ErrorAPI)
    def _error_api(e):
        return _respuesta_error(e.estado, e.mensaje, e.campos)

    @app.errorhandler(DocumentoInvalido)
    def _error_documento(e):
        return _respuesta_error(400, str(e))

    @app.errorhandler(ErrorDuplicado)
    def _error_duplicado(e):
        return _respuesta_error(409, str(e))

    @app.errorhandler(ErrorBaseDatos)
    def _error_base_datos(e):
        app.logger.warning("Error de almacenamiento: %s", e)
        return _respuesta_error(503, f"El almacenamiento no está disponible. {e}")

    @app.errorhandler(HTTPException)
    def _error_http(e):
        mensaje = MENSAJES_HTTP.get(e.code, e.description)
        return _respuesta_error(e.code, mensaje)

    @app.errorhandler(Exception)
    def _error_inesperado(e):
        app.logger.exception("Error inesperado: %s", e)
        return _respuesta_error(500, "Error interno del servidor.")

    @app.get("/health")
    def salud():
        """Comprueba que la API responde y que KeyDB está disponible. No requiere token."""
        try:
            crud.verificar_conexion()
        except ErrorBaseDatos as e:
            return _respuesta_error(503, str(e))
        return jsonify({"estado": "ok"}), 200

    return app


app = crear_app()


if __name__ == "__main__":
    app.run(host=Config.API_HOST, port=Config.API_PORT, debug=Config.API_DEBUG)
