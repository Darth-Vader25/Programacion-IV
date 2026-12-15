# Actividad: Pokémon con PokeAPI y requests

Programa en Python que responde ocho preguntas sobre Pokémon consultando [PokeAPI](https://pokeapi.co/). Usa `requests` para las peticiones HTTP y genera un informe en Markdown con las respuestas.

## Preguntas

| Clave | Pregunta |
|---|---|
| 1a | ¿Cuántos Pokémon de tipo fuego existen en Kanto? |
| 1b | ¿Cuáles son los nombres de los Pokémon tipo agua con altura mayor a 10? |
| 2a | Cadena evolutiva completa de un Pokémon inicial (Bulbasaur, Kanto) |
| 2b | ¿Qué Pokémon de tipo eléctrico no tienen evoluciones? |
| 3a | ¿Cuál es el Pokémon con mayor ataque base en Johto? |
| 3b | ¿Cuál es el Pokémon no legendario con la velocidad más alta? |
| 4a | ¿Cuál es el hábitat más común de los Pokémon tipo planta? |
| 4b | ¿Qué Pokémon tiene el menor peso registrado en toda la API? |

## Estructura

```
pokeapi_actividad/
├── main.py            # Ejecuta las preguntas, muestra resultados y escribe el informe
├── preguntas.py       # Lógica de cada pregunta: filtrado, ordenamiento y condiciones
├── cliente.py         # Cliente HTTP: reintentos, caché, paginación y errores
├── requirements.txt   # requests
├── .gitignore
└── README.md
```

## 1. Instalación

Requiere Python 3.9 o superior.

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
```

## 2. Ejecución

```bash
python main.py
```

El programa muestra cada resultado en consola y guarda el informe completo en `resultados/respuestas.md`.

Opciones:

| Opción | Efecto |
|---|---|
| `--sin-cache` | Ignora la caché y vuelve a descargar todo |
| `--salida ruta.md` | Cambia el archivo del informe |
| `--verbose` | Muestra detalles de cada petición |

**Tiempo de ejecución.** La primera vez puede tardar varios minutos: las preguntas 3b y 4b consultan casi todos los Pokémon y especies de la API. Cada respuesta se guarda en `.cache_pokeapi/`, así que las siguientes ejecuciones son mucho más rápidas. Para borrar la caché, elimina esa carpeta o usa `--sin-cache`.

## 3. Cómo funciona

**Cliente HTTP (`cliente.py`)**
- Usa una `requests.Session` con tiempo de espera de 15 segundos.
- Reintenta automáticamente errores temporales (429, 500, 502, 503, 504), con espera creciente.
- Guarda cada respuesta en disco como JSON (caché).
- Sigue la paginación del campo `next` hasta el final.
- Un 404 devuelve `None`; un error de red o HTTP lanza `ErrorPokeAPI`.

**Lógica de las preguntas (`preguntas.py`)**
- `Repositorio` guarda en memoria lo ya consultado, así varias preguntas no piden el mismo recurso dos veces.
- Cada pregunta devuelve un `Resultado` con respuesta, detalle y notas. No imprime nada.
- Los datos incompletos (sin tipos, sin altura, sin hábitat, sin estadísticas) se omiten y se anotan en las notas. No detienen el programa.

**Programa principal (`main.py`)**
- Si una pregunta falla por un error de PokeAPI, se muestra el error y las demás preguntas siguen ejecutándose.
- Ctrl+C interrumpe el análisis sin perder la caché ya descargada.

## 4. Criterios y supuestos

Algunas preguntas admiten más de una interpretación. Estas son las decisiones tomadas:

| Tema | Decisión |
|---|---|
| "Región de Kanto" | Pokédex `kanto` de PokeAPI (151 especies). Si no existe, se usa la generación 1 |
| "Región de Johto" | Pokédex `original-johto` (152 a 251). Si no existe, se usa la generación 2 |
| Formas de un Pokémon | Se consideran las formas por defecto de cada especie, salvo en 4b, que analiza todas las formas listadas |
| Altura "mayor a 10" | La API guarda la altura en decímetros. 10 dm = 1 m. Se compara el valor de la API |
| Peso | La API lo guarda en hectogramos. 10 hg = 1 kg. Los registros con peso 0 se ignoran y se anotan |
| "Sin evoluciones" (2b) | La especie está sola en su cadena (una sola etapa). Las especies que son la última etapa de una cadena se anotan aparte |
| "No legendario" (3b) | Se excluyen las especies con `is_legendary` o `is_mythical` |
| "Hábitat más común" (4a) | Se cuentan las especies con hábitat registrado. Las que tienen hábitat `null` se anotan aparte |
| Empates | Se listan todos los Pokémon o hábitats empatados |

## 5. Manejo de errores

| Situación | Comportamiento |
|---|---|
| Sin conexión a internet o PokeAPI caída | `ErrorPokeAPI` con mensaje claro. La pregunta se marca como no respondida |
| Tiempo de espera agotado | Reintenta y, si sigue fallando, `ErrorPokeAPI` |
| Respuesta 429 (muchas peticiones) o 5xx | Reintenta con espera creciente |
| Recurso no existe (404) | Se devuelve `None`; la pregunta lo anota como dato no encontrado |
| Respuesta que no es JSON | `ErrorPokeAPI` |
| Caché dañada | Se borra ese archivo y se vuelve a descargar |
| Campo `null` o ausente (`types`, `height`, `habitat`, `stats`) | Se usa `or []`, `or {}` o `None` y el registro se anota en las notas |
| Tipo o especie inexistente | `ErrorPokeAPI` con el nombre del recurso |

## 6. Verificar los resultados

1. Revisa el informe en `resultados/respuestas.md`. Cada respuesta va acompañada de su detalle y de sus notas.
2. Confirma algunos datos en la API directamente. Por ejemplo, abre en el navegador:
   - https://pokeapi.co/api/v2/pokemon/bulbasaur/ (altura, peso, tipos y estadísticas)
   - https://pokeapi.co/api/v2/pokemon-species/bulbasaur/ (hábitat, cadena evolutiva)
   - https://pokeapi.co/api/v2/type/water/ (lista de Pokémon tipo agua)
3. Compara la cantidad de Pokémon de Kanto con la Pokédex oficial (151 especies).
4. Si cambias un criterio de la sección 4, vuelve a ejecutar con `--sin-cache` para tener datos frescos.

## 7. Limitaciones

- **Dependencia del servicio:** PokeAPI es un servicio público. Si cambia sus datos o está lenta, los resultados pueden variar.
- **Tiempo de primera ejecución:** cerca de 2 500 peticiones. Se incluye una pausa de 0.1 segundos entre peticiones por cortesía con el servicio.
- **Sin hilos paralelos:** las peticiones son secuenciales para no saturar el servicio. Usar `concurrent.futures` las haría más rápidas, pero con más riesgo de límites de uso.
- **Formas alternativas:** las formas como Mega Evolución o formas regionales se excluyen de las preguntas que piden formas por defecto.
