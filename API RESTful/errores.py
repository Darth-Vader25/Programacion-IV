"""Excepción propia de la API. app.py la convierte en una respuesta JSON uniforme."""


class ErrorAPI(Exception):
    """Error que la API devuelve al cliente.

    estado:  código HTTP (400, 401, 404...)
    mensaje: texto para el cliente
    campos:  errores por campo, por ejemplo {"titulo": "no puede estar vacío."}
    """

    def __init__(self, estado, mensaje, campos=None):
        super().__init__(mensaje)
        self.estado = estado
        self.mensaje = mensaje
        self.campos = campos or {}
