"""Responde las preguntas de la actividad con PokeAPI y genera un informe en Markdown.

Uso:
    python main.py                       # usa caché y guarda resultados/respuestas.md
    python main.py --sin-cache           # vuelve a descargar todo
    python main.py --salida mi_informe.md
    python main.py --verbose             # muestra más detalle de las peticiones
"""
import argparse
import logging
import sys
import time
from pathlib import Path

from cliente import ClientePokeAPI, ErrorPokeAPI
from preguntas import PREGUNTAS, Repositorio, Resultado

MAXIMO_DETALLE_EN_CONSOLA = 20


def parsear_argumentos():
    parser = argparse.ArgumentParser(description="Preguntas de la actividad con PokeAPI.")
    parser.add_argument("--sin-cache", action="store_true", help="ignora la caché y descarga de nuevo")
    parser.add_argument("--salida", default="resultados/respuestas.md", help="archivo del informe")
    parser.add_argument("--verbose", action="store_true", help="muestra mensajes de depuración")
    return parser.parse_args()


def ejecutar(repo):
    """Ejecuta cada pregunta. Si una falla, las demás siguen."""
    resultados = []
    for _clave, titulo, funcion in PREGUNTAS:
        inicio = time.perf_counter()
        print(f"\nConsultando: {titulo} ...", flush=True)
        try:
            resultado = funcion(repo)
        except ErrorPokeAPI as e:
            resultado = Resultado(pregunta=titulo, respuesta="No se pudo responder.", notas=[str(e)])
        tiempo = time.perf_counter() - inicio
        mostrar(resultado, tiempo)
        resultados.append(resultado)
    return resultados


def mostrar(resultado, tiempo):
    print("=" * 72)
    print(resultado.pregunta)
    print("-" * 72)
    print(f"Respuesta: {resultado.respuesta}")
    for linea in resultado.detalle[:MAXIMO_DETALLE_EN_CONSOLA]:
        print(f"  • {linea}")
    restantes = len(resultado.detalle) - MAXIMO_DETALLE_EN_CONSOLA
    if restantes > 0:
        print(f"  ... y {restantes} más (completo en el informe)")
    for nota in resultado.notas:
        print(f"  ⚠ {nota}")
    print(f"  (tiempo: {tiempo:.1f} s)")


def construir_markdown(resultados):
    lineas = [
        "# Actividad PokeAPI: respuestas",
        "",
        f"Generado el {time.strftime('%Y-%m-%d %H:%M')}.",
        "",
    ]
    for r in resultados:
        lineas += [f"## {r.pregunta}", "", f"**Respuesta:** {r.respuesta}", ""]
        if r.detalle:
            lineas += [f"- {linea}" for linea in r.detalle] + [""]
        if r.notas:
            lineas += ["**Notas:**", ""] + [f"- {nota}" for nota in r.notas] + [""]
    return "\n".join(lineas)


def main():
    args = parsear_argumentos()
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )

    cliente = ClientePokeAPI(usar_cache=not args.sin_cache)
    repo = Repositorio(cliente)

    try:
        resultados = ejecutar(repo)
    except KeyboardInterrupt:
        print("\nAnálisis interrumpido. Lo ya descargado queda en caché para la próxima vez.")
        return 1

    salida = Path(args.salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(construir_markdown(resultados), encoding="utf-8")

    print(
        f"\nInforme guardado en {salida}. "
        f"Peticiones de red: {cliente.peticiones_red}; respuestas desde caché: {cliente.desde_cache}."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
