from fastapi import APIRouter, HTTPException, Query

from app.services.world_bank import (
    PROVINCIAS_PANAMA,
    fetch_panama_measles_records,
    get_record_by_year,
    simulate_province_series,
)

router = APIRouter(prefix="/vacunas", tags=["Vacunas - Sarampión Panamá"])


@router.get("")
def listar_vacunas(
    desde: int | None = Query(default=None, ge=1960, le=2100),
    hasta: int | None = Query(default=None, ge=1960, le=2100),
):
    records = fetch_panama_measles_records()
    if desde is not None:
        records = [r for r in records if r["year"] >= desde]
    if hasta is not None:
        records = [r for r in records if r["year"] <= hasta]

    return {
        "count": len(records),
        "read_only": True,
        "data": records,
    }


@router.get("/provincia/{nombre}")
def vacunas_por_provincia(
    nombre: str,
    year: int | None = Query(default=None, ge=1960, le=2100),
):
    result = simulate_province_series(province_name=nombre, year=year)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error": "Provincia o comarca no encontrada",
                "available": PROVINCIAS_PANAMA,
            },
        )
    return result


@router.get("/{year}")
def vacunas_por_anio(year: int):
    if year < 1960 or year > 2100:
        raise HTTPException(status_code=400, detail="Año fuera de rango válido.")

    record = get_record_by_year(year)
    if record is None:
        raise HTTPException(
            status_code=404,
            detail=f"No existe registro para el año {year}.",
        )
    return record
