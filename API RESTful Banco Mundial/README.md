# API Sarampión Panamá (SH.IMM.MEAS)

API RESTful de solo lectura (`GET-only`) desarrollada con **FastAPI** para consultar la cobertura histórica de vacunación contra el sarampión en niños de 12 a 23 meses en Panamá, usando el indicador `SH.IMM.MEAS` del Banco Mundial.

## Estructura del proyecto

```text
vacunas-panama-api/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── routes/
│   │   ├── __init__.py
│   │   └── vacunas.py
│   └── services/
│       ├── __init__.py
│       └── world_bank.py
├── tests/
│   ├── __init__.py
│   └── test_vacunas.py
├── requirements.txt
└── README.md
```

## Instalación y ejecución

```bash
python -m venv .venv
source .venv/bin/activate  # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Documentación interactiva disponible en: `http://127.0.0.1:8000/docs`

## Endpoints disponibles

- `GET /vacunas` — Devuelve todos los registros disponibles (admite filtros opcionales `?desde=2000&hasta=2023`).
- `GET /vacunas/{año}` — Devuelve el registro correspondiente al año indicado (ej. `/vacunas/2001`).
- `GET /vacunas/provincia/{nombre}` — Devuelve una estimación simulada por provincia o comarca (ej. `/vacunas/provincia/Panamá`).
- `GET /health` — Verificación de estado de la API.

Cualquier método distinto de `GET`, `HEAD` u `OPTIONS` responde con `405 Method Not Allowed`.

## Pruebas unitarias

```bash
pytest -v
```
