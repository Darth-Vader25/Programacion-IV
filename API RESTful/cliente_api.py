"""Cliente HTTP de la API de biblioteca (requests).

Toda operación CRUD de la aplicación Flask pasa por esta clase. Las excepciones se separan así:

    ErrorDeRed          sin conexión, DNS o tiempo de espera agotado
    ErrorDeRespuesta    error 5xx, respuesta que no es JSON o con formato inesperado
    ErrorSolicitud      error 4xx: validación (400), no encontrado (404), duplicado (409)...

Todas heredan de ErrorAPI, que trae un mensaje para el usuario y, si aplica,
los errores por campo.
"""
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

RUTA_LIBROS = "/books"
CAMPOS_LIBRO = ("id", "titulo", "autor", "genero", "estado_lectura")


class ErrorAPI(Exception):
    def __init__(self, mensaje, estado=None, campos=None):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.estado = estado
        self.campos = campos or {}


class ErrorDeRed(ErrorAPI):
    pass


class ErrorDeRespuesta(ErrorAPI):
    pass


class ErrorSolicitud(ErrorAPI):
    pass


def _es_libro(item):
    return isinstance(item, dict) and all(campo in item for campo in CAMPOS_LIBRO)


def _leer_libro(cuerpo):
    if not _es_libro(cuerpo):
        raise ErrorDeRespuesta("La API devolvió un libro con datos incompletos.")
    return cuerpo


def _leer_listado(cuerpo):
    """Devuelve (libros válidos, avisos). Los registros incompletos se descartan con aviso."""
    if not isinstance(cuerpo, dict) or not isinstance(cuerpo.get("datos"), list):
        raise ErrorDeRespuesta("La API devolvió un listado con un formato inesperado.")

    libros = []
    avisos = [str(a) for a in (cuerpo.get("invalidos") or [])]
    for item in cuerpo["datos"]:
        if _es_libro(item):
            libros.append(item)
        else:
            avisos.append(f"Registro descartado por datos incompletos: {str(item)[:80]}")
    return libros, avisos


class ClienteBiblioteca:
    def __init__(self, url_base, token=None, tiempo_espera=10):
        self.url_base = url_base.rstrip("/")
        self.tiempo_espera = tiempo_espera

        self.sesion = requests.Session()
        self.sesion.headers.update({"Accept": "application/json"})
        if token:
            self.sesion.headers["Authorization"] = f"Bearer {token}"

        # Reintenta solo operaciones seguras o idempotentes (GET, PUT, DELETE) ante errores 502-504.
        # POST no se reintenta: podría crear el libro dos veces.
        reintentos = Retry(
            total=2,
            backoff_factor=0.5,
            status_forcelist=(502, 503, 504),
            allowed_methods=frozenset({"GET", "PUT", "DELETE"}),
            raise_on_status=False,
        )
        adaptador = HTTPAdapter(max_retries=reintentos)
        self.sesion.mount("http://", adaptador)
        self.sesion.mount("https://", adaptador)

    def _url(self, sufijo=""):
        return f"{self.url_base}{RUTA_LIBROS}{sufijo}"

    def _solicitar(self, metodo, url, **kwargs):
        try:
            respuesta = self.sesion.request(metodo, url, timeout=self.tiempo_espera, **kwargs)
        except requests.exceptions.Timeout as e:
            raise ErrorDeRed("La API tardó demasiado en responder.") from e
        except requests.exceptions.ConnectionError as e:
            raise ErrorDeRed(
                "No se pudo conectar con la API de la biblioteca. Verifica API_BASE_URL."
            ) from e
        except requests.exceptions.RequestException as e:
            raise ErrorDeRed(f"Error de red al comunicarse con la API: {e}") from e
        return self._interpretar(respuesta)

    @staticmethod
    def _interpretar(respuesta):
        estado = respuesta.status_code
        try:
            cuerpo = respuesta.json()
        except ValueError:
            cuerpo = None

        if estado >= 500:
            raise ErrorDeRespuesta(f"La API tuvo un error interno (HTTP {estado}).", estado)

        if estado >= 400:
            detalle = cuerpo.get("error") if isinstance(cuerpo, dict) else None
            if not isinstance(detalle, dict):
                detalle = {}
            raise ErrorSolicitud(
                detalle.get("mensaje") or f"La API rechazó la solicitud (HTTP {estado}).",
                estado,
                detalle.get("campos") or {},
            )

        if cuerpo is None:
            raise ErrorDeRespuesta("La API respondió con algo que no es JSON.", estado)
        return cuerpo

    # ---------- Operaciones CRUD ----------

    def listar(self, criterio=None, texto=None):
        parametros = {"criterio": criterio or "titulo", "texto": texto} if texto else None
        cuerpo = self._solicitar("GET", self._url(), params=parametros)
        return _leer_listado(cuerpo)

    def obtener(self, libro_id):
        return _leer_libro(self._solicitar("GET", self._url(f"/{libro_id}")))

    def crear(self, datos):
        return _leer_libro(self._solicitar("POST", self._url(), json=datos))

    def actualizar(self, libro_id, datos):
        return _leer_libro(self._solicitar("PUT", self._url(f"/{libro_id}"), json=datos))

    def eliminar(self, libro_id):
        cuerpo = self._solicitar("DELETE", self._url(f"/{libro_id}"))
        if not isinstance(cuerpo, dict) or "id" not in cuerpo:
            raise ErrorDeRespuesta("La API no confirmó la eliminación del libro.")
        return True
