"""Preguntas de la actividad sobre PokeAPI.

Cada función recibe un Repositorio y devuelve un Resultado. Las funciones no imprimen
nada, así que se pueden probar y reutilizar. Los datos incompletos se anotan en las
notas y no detienen el análisis.

Unidades de PokeAPI:
- height: decímetros (10 dm = 1 m)
- weight: hectogramos (10 hg = 1 kg)
- base_stat: valor base de la estadística
"""
from collections import Counter
from dataclasses import dataclass, field

from cliente import ErrorPokeAPI

ALTURA_MINIMA_DM = 10          # "altura mayor a 10" se interpreta en decímetros de la API (1 m)
REGION_KANTO = ("kanto", 1)    # (Pokédex regional, generación de respaldo)
REGION_JOHTO = ("original-johto", 2)
TIPO_FUEGO = "fire"
TIPO_AGUA = "water"
TIPO_PLANTA = "grass"
TIPO_ELECTRICO = "electric"
CANTIDAD_TOP = 5

ETIQUETAS_DISPARADOR = {
    "level-up": "subir de nivel",
    "trade": "intercambio",
    "use-item": "usar objeto",
}


@dataclass
class Resultado:
    pregunta: str
    respuesta: str
    detalle: list = field(default_factory=list)
    notas: list = field(default_factory=list)


class Repositorio:
    """Acceso a los recursos de PokeAPI con memoria en RAM.

    Así, si varias preguntas piden el mismo Pokémon, solo se consulta una vez.
    """

    def __init__(self, cliente):
        self._cliente = cliente
        self._memoria = {}

    def _recurso(self, ruta):
        if ruta not in self._memoria:
            self._memoria[ruta] = self._cliente.obtener(ruta)
        return self._memoria[ruta]

    def pokemon(self, nombre):
        return self._recurso(f"pokemon/{nombre}/")

    def especie(self, nombre):
        return self._recurso(f"pokemon-species/{nombre}/")

    def tipo(self, nombre):
        return self._recurso(f"type/{nombre}/")

    def pokedex(self, nombre):
        return self._recurso(f"pokedex/{nombre}/")

    def generacion(self, numero):
        return self._recurso(f"generation/{numero}/")

    def cadena(self, url):
        return self._recurso(url)

    def lista(self, recurso):
        clave = f"lista:{recurso}"
        if clave not in self._memoria:
            self._memoria[clave] = self._cliente.listar_todo(f"{recurso}?limit=100000")
        return self._memoria[clave]


# ---------- Funciones auxiliares ----------

def _tipos(detalle):
    return [
        (t.get("type") or {}).get("name")
        for t in (detalle.get("types") or [])
        if (t.get("type") or {}).get("name")
    ]


def _estadistica(detalle, nombre):
    for stat in detalle.get("stats") or []:
        if (stat.get("stat") or {}).get("name") == nombre:
            return stat.get("base_stat")
    return None


def _forma_por_defecto(especie):
    for variedad in especie.get("varieties") or []:
        if variedad.get("is_default"):
            return (variedad.get("pokemon") or {}).get("name")
    return None


def _nombres_de_tipo(repo, tipo):
    datos = repo.tipo(tipo)
    if datos is None:
        raise ErrorPokeAPI(f"No se encontró el tipo '{tipo}' en PokeAPI.")
    nombres = []
    for entrada in datos.get("pokemon") or []:
        nombre = (entrada.get("pokemon") or {}).get("name")
        if nombre:
            nombres.append(nombre)
    return nombres


def _especies_de_region(repo, pokedex, generacion):
    """Especies de una región. Usa la Pokédex regional; si no existe, la generación equivalente."""
    datos = repo.pokedex(pokedex)
    if datos and datos.get("pokemon_entries"):
        especies = [
            e["pokemon_species"]
            for e in datos["pokemon_entries"]
            if e.get("pokemon_species") and e["pokemon_species"].get("name")
        ]
        return especies, f"la Pokédex '{pokedex}'"

    datos = repo.generacion(generacion)
    if datos is None:
        raise ErrorPokeAPI(f"No se encontró la Pokédex '{pokedex}' ni la generación {generacion}.")
    especies = [e for e in datos.get("pokemon_species") or [] if e.get("name")]
    return especies, f"la generación {generacion}"


def _notas_incompletos(incompletos):
    if not incompletos:
        return []
    return [f"Datos incompletos o no encontrados ({len(incompletos)}): {', '.join(incompletos)}"]


def _etapas(nodo, es_raiz=True):
    """Aplana la cadena evolutiva en una lista de etapas."""
    if not nodo:
        return []
    nombre = (nodo.get("species") or {}).get("name")
    hijos = nodo.get("evolves_to") or []
    etapas = [{"nombre": nombre, "raiz": es_raiz, "evoluciona": bool(hijos)}]
    for hijo in hijos:
        etapas.extend(_etapas(hijo, es_raiz=False))
    return etapas


def _describir_condicion(detalles):
    """Convierte evolution_details de PokeAPI en texto legible."""
    if not detalles:
        return "condición no especificada"
    d = detalles[0]
    partes = []
    if d.get("min_level"):
        partes.append(f"nivel {d['min_level']}")
    if d.get("item"):
        partes.append(f"objeto {(d['item'] or {}).get('name', '?')}")
    if d.get("held_item"):
        partes.append(f"objeto equipado {(d['held_item'] or {}).get('name', '?')}")
    if d.get("min_happiness"):
        partes.append(f"felicidad {d['min_happiness']}")
    if d.get("time_of_day"):
        partes.append(f"de {d['time_of_day']}")
    if not partes:
        disparador = (d.get("trigger") or {}).get("name")
        partes.append(ETIQUETAS_DISPARADOR.get(disparador, disparador or "condición especial"))
    return ", ".join(partes)


def _caminos(nodo, condicion=None, previos=()):
    """Todos los caminos de la cadena. Cada paso es (nombre, condición para llegar a él)."""
    if not nodo:
        return []
    nombre = (nodo.get("species") or {}).get("name") or "desconocido"
    actual = previos + ((nombre, condicion),)
    hijos = nodo.get("evolves_to") or []
    if not hijos:
        return [actual]
    caminos = []
    for hijo in hijos:
        condicion_hijo = _describir_condicion(hijo.get("evolution_details") or [])
        caminos.extend(_caminos(hijo, condicion_hijo, actual))
    return caminos


def _formatear_camino(camino):
    texto = camino[0][0].capitalize()
    for nombre, condicion in camino[1:]:
        texto += f" → {nombre.capitalize()} ({condicion})"
    return texto


# ---------- Preguntas: Clasificación por tipos ----------

def q1a_fuego_kanto(repo):
    especies, fuente = _especies_de_region(repo, *REGION_KANTO)
    fuego, incompletos = [], []
    for especie in especies:
        nombre = especie["name"]
        detalle = repo.pokemon(nombre)
        if detalle is None or not _tipos(detalle):
            incompletos.append(nombre)
            continue
        if TIPO_FUEGO in _tipos(detalle):
            fuego.append(nombre)

    return Resultado(
        pregunta="1a. ¿Cuántos Pokémon de tipo fuego existen en Kanto?",
        respuesta=f"{len(fuego)} Pokémon de tipo fuego, de {len(especies)} especies de {fuente}.",
        detalle=sorted(fuego),
        notas=["Se cuentan las especies y su forma por defecto."] + _notas_incompletos(incompletos),
    )


def q1b_agua_altos(repo):
    altos, incompletos = [], []
    for nombre in _nombres_de_tipo(repo, TIPO_AGUA):
        detalle = repo.pokemon(nombre)
        if detalle is None or detalle.get("height") is None:
            incompletos.append(nombre)
            continue
        if not detalle.get("is_default"):
            continue
        if detalle["height"] > ALTURA_MINIMA_DM:
            altos.append((nombre, detalle["height"]))

    altos.sort()
    return Resultado(
        pregunta=f"1b. Pokémon tipo agua con altura mayor a {ALTURA_MINIMA_DM}",
        respuesta=f"{len(altos)} Pokémon tipo agua tienen altura mayor a {ALTURA_MINIMA_DM}.",
        detalle=[f"{n}: {h} dm ({h / 10:.1f} m)" for n, h in altos],
        notas=[
            "La altura de PokeAPI está en decímetros: 10 dm equivalen a 1 m.",
            "Solo se consideran las formas por defecto de cada especie.",
        ] + _notas_incompletos(incompletos),
    )


# ---------- Preguntas: Evoluciones ----------

def q2a_cadena_evolutiva(repo, especie="bulbasaur"):
    datos = repo.especie(especie)
    if datos is None:
        raise ErrorPokeAPI(f"No existe la especie '{especie}'.")
    url = (datos.get("evolution_chain") or {}).get("url")
    if not url:
        raise ErrorPokeAPI(f"'{especie}' no tiene cadena evolutiva registrada.")
    cadena = repo.cadena(url)
    if cadena is None or not cadena.get("chain"):
        raise ErrorPokeAPI(f"La cadena evolutiva de '{especie}' no tiene datos.")

    caminos = _caminos(cadena["chain"])
    etapas = {e["nombre"] for e in _etapas(cadena["chain"]) if e["nombre"]}
    return Resultado(
        pregunta=f"2a. Cadena evolutiva de {especie.capitalize()}",
        respuesta=(
            f"{especie.capitalize()} pertenece a una cadena de {len(etapas)} etapas "
            f"con {len(caminos)} camino(s) evolutivo(s)."
        ),
        detalle=[_formatear_camino(c) for c in caminos],
        notas=["Cada flecha muestra la condición para pasar a la siguiente etapa."],
    )


def q2b_electricos_sin_evolucion(repo):
    sin_evolucion, fin_de_cadena, incompletos = [], [], []
    for nombre in _nombres_de_tipo(repo, TIPO_ELECTRICO):
        detalle = repo.pokemon(nombre)
        if detalle is None:
            incompletos.append(nombre)
            continue
        if not detalle.get("is_default"):
            continue

        especie_nombre = (detalle.get("species") or {}).get("name")
        especie = repo.especie(especie_nombre) if especie_nombre else None
        url = ((especie or {}).get("evolution_chain") or {}).get("url")
        cadena = repo.cadena(url) if url else None
        if cadena is None or not cadena.get("chain"):
            incompletos.append(nombre)
            continue

        etapas = _etapas(cadena["chain"])
        actual = next((e for e in etapas if e["nombre"] == especie_nombre), None)
        if actual is None:
            incompletos.append(nombre)
            continue

        if len(etapas) == 1:
            sin_evolucion.append(especie_nombre)
        elif not actual["raiz"] and not actual["evoluciona"]:
            fin_de_cadena.append(especie_nombre)

    notas = [
        "'Sin evoluciones' significa que la especie está sola en su cadena (una sola etapa).",
        "Se consideran las formas por defecto.",
    ]
    if fin_de_cadena:
        notas.append(
            "Última etapa de su cadena (sí evolucionó, pero no evoluciona más): "
            + ", ".join(sorted(fin_de_cadena))
        )
    return Resultado(
        pregunta="2b. Pokémon de tipo eléctrico sin evoluciones",
        respuesta=f"{len(sin_evolucion)} Pokémon de tipo eléctrico no tienen evoluciones.",
        detalle=sorted(sin_evolucion),
        notas=notas + _notas_incompletos(incompletos),
    )


# ---------- Preguntas: Estadísticas de batalla ----------

def q3a_mayor_ataque_johto(repo):
    especies, fuente = _especies_de_region(repo, *REGION_JOHTO)
    valores, incompletos = [], []
    for especie in especies:
        nombre = especie["name"]
        detalle = repo.pokemon(nombre)
        ataque = _estadistica(detalle, "attack") if detalle else None
        if ataque is None:
            incompletos.append(nombre)
            continue
        valores.append((nombre, ataque))

    if not valores:
        return Resultado(
            pregunta="3a. Pokémon con mayor ataque base en Johto",
            respuesta="No hay datos de ataque para la región.",
            notas=_notas_incompletos(incompletos),
        )

    maximo = max(a for _, a in valores)
    mejores = sorted(n for n, a in valores if a == maximo)
    top = sorted(valores, key=lambda x: x[1], reverse=True)[:CANTIDAD_TOP]
    return Resultado(
        pregunta="3a. Pokémon con mayor ataque base en Johto",
        respuesta=f"{', '.join(mejores)} con ataque base {maximo}.",
        detalle=[f"{n}: ataque {a}" for n, a in top],
        notas=[f"Se analizaron las especies de {fuente}."] + _notas_incompletos(incompletos),
    )


def q3b_mas_rapido_no_legendario(repo):
    velocidades, excluidos, incompletos = [], 0, []
    for entrada in repo.lista("pokemon-species"):
        nombre = entrada.get("name")
        if not nombre:
            continue
        especie = repo.especie(nombre)
        if especie is None:
            incompletos.append(nombre)
            continue
        if especie.get("is_legendary") or especie.get("is_mythical"):
            excluidos += 1
            continue

        forma = _forma_por_defecto(especie) or nombre
        detalle = repo.pokemon(forma)
        velocidad = _estadistica(detalle, "speed") if detalle else None
        if velocidad is None:
            incompletos.append(forma)
            continue
        velocidades.append((forma, velocidad))

    if not velocidades:
        return Resultado(
            pregunta="3b. Pokémon no legendario con la velocidad más alta",
            respuesta="No hay datos de velocidad.",
            notas=_notas_incompletos(incompletos),
        )

    maximo = max(v for _, v in velocidades)
    mejores = sorted(n for n, v in velocidades if v == maximo)
    top = sorted(velocidades, key=lambda x: x[1], reverse=True)[:CANTIDAD_TOP]
    return Resultado(
        pregunta="3b. Pokémon no legendario con la velocidad más alta",
        respuesta=f"{', '.join(mejores)} con velocidad base {maximo}.",
        detalle=[f"{n}: velocidad {v}" for n, v in top],
        notas=[
            f"Se excluyeron {excluidos} especies legendarias o míticas.",
            "Se consideran las formas por defecto.",
        ] + _notas_incompletos(incompletos),
    )


# ---------- Preguntas: Extras ----------

def q4a_habitat_planta(repo):
    conteo, sin_habitat, incompletos = Counter(), [], []
    for nombre in _nombres_de_tipo(repo, TIPO_PLANTA):
        detalle = repo.pokemon(nombre)
        if detalle is None:
            incompletos.append(nombre)
            continue
        if not detalle.get("is_default"):
            continue

        especie_nombre = (detalle.get("species") or {}).get("name")
        especie = repo.especie(especie_nombre) if especie_nombre else None
        if especie is None:
            incompletos.append(nombre)
            continue

        habitat = (especie.get("habitat") or {}).get("name")
        if habitat:
            conteo[habitat] += 1
        else:
            sin_habitat.append(especie_nombre)

    if not conteo:
        return Resultado(
            pregunta="4a. Hábitat más común de los Pokémon tipo planta",
            respuesta="No hay hábitats registrados para este tipo.",
            notas=_notas_incompletos(incompletos),
        )

    maximo = conteo.most_common(1)[0][1]
    mas_comunes = sorted(h for h, c in conteo.items() if c == maximo)
    return Resultado(
        pregunta="4a. Hábitat más común de los Pokémon tipo planta",
        respuesta=f"{', '.join(mas_comunes)}, con {maximo} Pokémon tipo planta.",
        detalle=[f"{h}: {c}" for h, c in conteo.most_common()],
        notas=[
            f"No se cuentan {len(sin_habitat)} especies sin hábitat registrado en la API.",
        ] + _notas_incompletos(incompletos),
    )


def q4b_menor_peso(repo):
    pesos, ceros, incompletos = [], [], []
    for entrada in repo.lista("pokemon"):
        nombre = entrada.get("name")
        if not nombre:
            continue
        detalle = repo.pokemon(nombre)
        peso = detalle.get("weight") if detalle else None
        if peso is None:
            incompletos.append(nombre)
            continue
        if peso <= 0:
            ceros.append(nombre)  # un peso de 0 casi siempre es un dato faltante
            continue
        pesos.append((nombre, peso))

    if not pesos:
        return Resultado(
            pregunta="4b. Pokémon con el menor peso registrado",
            respuesta="No hay datos de peso.",
            notas=_notas_incompletos(incompletos),
        )

    minimo = min(p for _, p in pesos)
    mejores = sorted(n for n, p in pesos if p == minimo)
    notas = [
        "El peso de PokeAPI está en hectogramos: 10 hg equivalen a 1 kg.",
        "Se analizan todas las formas listadas en la API, no solo las por defecto.",
    ]
    if ceros:
        notas.append(f"Se ignoraron {len(ceros)} registros con peso 0: {', '.join(sorted(ceros))}")
    return Resultado(
        pregunta="4b. Pokémon con el menor peso registrado",
        respuesta=f"{', '.join(mejores)} con {minimo / 10:.1f} kg ({minimo} hg).",
        notas=notas + _notas_incompletos(incompletos),
    )


# Orden de ejecución: (clave, título, función)
PREGUNTAS = [
    ("1a", "1a. ¿Cuántos Pokémon de tipo fuego existen en Kanto?", q1a_fuego_kanto),
    ("1b", f"1b. Pokémon tipo agua con altura mayor a {ALTURA_MINIMA_DM}", q1b_agua_altos),
    ("2a", "2a. Cadena evolutiva de Bulbasaur", q2a_cadena_evolutiva),
    ("2b", "2b. Pokémon de tipo eléctrico sin evoluciones", q2b_electricos_sin_evolucion),
    ("3a", "3a. Pokémon con mayor ataque base en Johto", q3a_mayor_ataque_johto),
    ("3b", "3b. Pokémon no legendario con la velocidad más alta", q3b_mas_rapido_no_legendario),
    ("4a", "4a. Hábitat más común de los Pokémon tipo planta", q4a_habitat_planta),
    ("4b", "4b. Pokémon con el menor peso registrado", q4b_menor_peso),
]
