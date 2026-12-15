"""Cliente HTTP para PokeAPI.

Incluye:
- Sesión de requests con tiempo de espera y reintentos automáticos (códigos 429 y 5xx).
- Caché en disco: cada respuesta se guarda como JSON, así que no se vuelve a pedir.
- Paginación: sigue el campo 'next' hasta llegar al final de la lista.
- Errores claros: de red, HTTP o de formato. Un 404 se devuelve como None.
"""
import hashlib
import json
import logging
import time
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

URL_BASE = "https://pokeapi.co/api/v2/"
TIEMPO_ESPERA = 15              # segundos por petición
PAUSA_ENTRE_PETICIONES = 0.1    # segundos; cortesía con un servicio público
CARPETA_CACHE = Path(".cache_pokeapi")

log = logging.getLogger(__name__)


class ErrorPokeAPI(Exception):
    """Error al consultar PokeAPI: red, código HTTP o formato de respuesta."""


class ClientePokeAPI:
    def __init__(self, url_base=URL_BASE, carpeta_cache=CARPETA_CACHE, usar_cache=True):
        self.url_base = url_base.rstrip("/") + "/"
        self.usar_cache = usar_cache
        self.carpeta_cache = Path(carpeta_cache)
        if self.usar_cache:
            self.carpeta_cache.mkdir(parents=True, exist_ok=True)

        self.peticiones_red = 0
        self.desde_cache = 0

        self.sesion = requests.Session()
        self.sesion.headers.update({
            "User-Agent": "actividad-pokeapi-curso/1.0",
            "Accept": "application/json",
        })
        # Reintenta solo los errores temporales. Con backoff_factor=1 espera 0, 2, 4... segundos.
        reintentos = Retry(
            total=4,
            backoff_factor=1,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset({"GET"}),
            raise_on_status=False,  # el código final lo revisa obtener()
        )
        adaptador = HTTPAdapter(max_retries=reintentos)
        self.sesion.mount("https://", adaptador)
        self.sesion.mount("http://", adaptador)

    def _url(self, ruta):
        """Acepta una ruta relativa ('pokemon/pikachu/') o una URL completa (la del campo 'next')."""
        return ruta if ruta.startswith("http") else self.url_base + ruta.lstrip("/")

    def _archivo_cache(self, url):
        """Nombre de archivo estable derivado de la URL."""
        resumen = hashlib.sha1(url.encode("utf-8")).hexdigest()
        return self.carpeta_cache / f"{resumen}.json"

    def obtener(self, ruta):
        """Devuelve el JSON del recurso, o None si PokeAPI responde 404."""
        url = self._url(ruta)
        archivo = self._archivo_cache(url)

        if self.usar_cache and archivo.exists():
            try:
                datos = json.loads(archivo.read_text(encoding="utf-8"))
                self.desde_cache += 1
                return datos
            except (json.JSONDecodeError, OSError):
                log.warning("Caché dañada, se descarga de nuevo: %s", archivo.name)
                archivo.unlink(missing_ok=True)

        try:
            respuesta = self.sesion.get(url, timeout=TIEMPO_ESPERA)
        except requests.exceptions.Timeout as e:
            raise ErrorPokeAPI(f"Tiempo de espera agotado al consultar {url}") from e
        except requests.exceptions.ConnectionError as e:
            raise ErrorPokeAPI(f"No se pudo conectar con PokeAPI ({url})") from e
        except requests.exceptions.RequestException as e:
            raise ErrorPokeAPI(f"Error de red al consultar {url}: {e}") from e

        self.peticiones_red += 1
        time.sleep(PAUSA_ENTRE_PETICIONES)

        if respuesta.status_code == 404:
            log.debug("Recurso no encontrado: %s", url)
            return None
        if not respuesta.ok:
            raise ErrorPokeAPI(f"PokeAPI respondió HTTP {respuesta.status_code} en {url}")

        try:
            datos = respuesta.json()
        except ValueError as e:
            raise ErrorPokeAPI(f"La respuesta de {url} no es JSON válido") from e

        if self.usar_cache:
            archivo.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
        return datos

    def listar_todo(self, ruta):
        """Sigue la paginación (campo 'next') y devuelve todos los elementos de 'results'."""
        elementos = []
        url = ruta
        while url:
            pagina = self.obtener(url)
            if pagina is None:
                break
            elementos.extend(pagina.get("results") or [])
            url = pagina.get("next")
        return elementos
