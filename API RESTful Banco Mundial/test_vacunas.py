import httpx
from fastapi.testclient import TestClient

from app.main import app
from app.services import world_bank

client = TestClient(app)


def _mock_wb_payload():
    return [
        {"page": 1, "pages": 1, "total": 2},
        [
            {
                "indicator": {
                    "id": "SH.IMM.MEAS",
                    "value": "Immunization, measles (% of children ages 12-23 months)",
                },
                "country": {"id": "PA", "value": "Panama"},
                "countryiso3code": "PAN",
                "date": "2001",
                "value": 97.0,
            },
            {
                "indicator": {
                    "id": "SH.IMM.MEAS",
                    "value": "Immunization, measles (% of children ages 12-23 months)",
                },
                "country": {"id": "PA", "value": "Panama"},
                "countryiso3code": "PAN",
                "date": "2000",
                "value": 95.0,
            },
        ],
    ]


def test_get_vacunas_and_by_year(monkeypatch):
    world_bank._cache["data"] = None
    world_bank._cache["expires_at"] = 0.0

    def fake_get(url, params=None):
        request = httpx.Request("GET", url)
        return httpx.Response(200, json=_mock_wb_payload(), request=request)

    monkeypatch.setattr(httpx.Client, "get", fake_get)

    res_all = client.get("/vacunas")
    assert res_all.status_code == 200
    body = res_all.json()
    assert body["count"] == 2
    assert body["data"][0]["year"] == 2001

    res_2001 = client.get("/vacunas/2001")
    assert res_2001.status_code == 200
    assert res_2001.json()["coverage_pct"] == 97.0

    res_province = client.get("/vacunas/provincia/Panamá", params={"year": 2001})
    assert res_province.status_code == 200
    assert res_province.json()["simulated"] is True

    res_post = client.post("/vacunas")
    assert res_post.status_code == 405
