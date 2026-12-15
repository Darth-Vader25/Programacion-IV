from __future__ import annotations

import hashlib
import time
from typing import Any

import httpx

WORLD_BANK_URL = (
    "https://api.worldbank.org/v2/country/PAN/indicator/SH.IMM.MEAS"
)
CACHE_TTL_SECONDS = 3600

PROVINCIAS_PANAMA = [
    "Bocas del Toro",
    "Chiriquí",
    "Coclé",
    "Colón",
    "Darién",
    "Herrera",
    "Los Santos",
    "Panamá",
    "Panamá Oeste",
    "Veraguas",
    "Guna Yala",
    "Ngäbe-Buglé",
    "Emberá-Wounaan",
]

_cache: dict[str, Any] = {"expires_at": 0.0, "data": None}


def _normalize_province_name(name: str) -> str:
    return " ".join(name.strip().split()).lower()


def _find_province(name: str) -> str | None:
    target = _normalize_province_name(name)
    for prov in PROVINCIAS_PANAMA:
        if prov.lower() == target:
            return prov
    return None


def fetch_panama_measles_records(
    client: httpx.Client | None = None,
) -> list[dict[str, Any]]:
    now = time.time()
    if _cache["data"] is not None and now < _cache["expires_at"]:
        return _cache["data"]

    params = {"format": "json", "per_page": 100}
    own_client = client is None
    http_client = client or httpx.Client(timeout=10.0)

    try:
        response = http_client.get(WORLD_BANK_URL, params=params)
        response.raise_for_status()
        payload = response.json()
    finally:
        if own_client:
            http_client.close()

    if not isinstance(payload, list) or len(payload) < 2:
        raise ValueError("Respuesta inesperada del API del Banco Mundial.")

    raw_rows = payload[1] or []
    records: list[dict[str, Any]] = []

    for row in raw_rows:
        year_str = row.get("date")
        if not year_str or not str(year_str).isdigit():
            continue
        records.append(
            {
                "country": row.get("country", {}).get("value", "Panama"),
                "country_code": row.get("countryiso3code") or "PAN",
                "indicator": row.get("indicator", {}).get("id", "SH.IMM.MEAS"),
                "indicator_name": row.get("indicator", {}).get(
                    "value",
                    "Immunization, measles (% of children ages 12-23 months)",
                ),
                "year": int(year_str),
                "coverage_pct": row.get("value"),
                "unit": "% of children ages 12-23 months",
                "source": "World Bank API v2",
            }
        )

    records.sort(key=lambda item: item["year"], reverse=True)
    _cache["data"] = records
    _cache["expires_at"] = now + CACHE_TTL_SECONDS
    return records


def get_record_by_year(
    year: int, client: httpx.Client | None = None
) -> dict[str, Any] | None:
    records = fetch_panama_measles_records(client=client)
    for record in records:
        if record["year"] == year:
            return record
    return None


def simulate_province_series(
    province_name: str,
    year: int | None = None,
    client: httpx.Client | None = None,
) -> dict[str, Any] | None:
    canonical = _find_province(province_name)
    if canonical is None:
        return None

    records = fetch_panama_measles_records(client=client)
    valid_records = [r for r in records if r["coverage_pct"] is not None]

    if year is not None:
        valid_records = [r for r in valid_records if r["year"] == year]
        if not valid_records:
            return {"province": canonical, "simulated": True, "data": []}

    series = []
    for rec in valid_records:
        seed = f"{canonical}:{rec['year']}".encode("utf-8")
        digest = hashlib.sha256(seed).digest()
        delta = round(((digest[0] / 255.0) * 8.0) - 4.5, 2)
        simulated_val = max(0.0, min(100.0, round(rec["coverage_pct"] + delta, 2)))
        series.append(
            {
                "year": rec["year"],
                "national_coverage_pct": rec["coverage_pct"],
                "estimated_coverage_pct": simulated_val,
                "delta_pct": delta,
            }
        )

    return {
        "province": canonical,
        "country": "Panama",
        "indicator": "SH.IMM.MEAS",
        "simulated": True,
        "note": (
            "El Banco Mundial no publica desglose provincial para SH.IMM.MEAS; "
            "valores estimados de forma determinista a partir del dato nacional."
        ),
        "series": series,
    }
