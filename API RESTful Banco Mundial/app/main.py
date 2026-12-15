from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.routes.vacunas import router as vacunas_router

app = FastAPI(
    title="API Sarampión Panamá (SH.IMM.MEAS)",
    description="API RESTful de solo lectura sobre cobertura de vacunación contra el sarampión en Panamá.",
    version="1.0.0",
)

app.include_router(vacunas_router)


@app.middleware("http")
async def enforce_read_only(request: Request, call_next):
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        return JSONResponse(
            status_code=405,
            content={"detail": "Esta API es de solo lectura (GET-only)."},
        )
    return await call_next(request)


@app.get("/health")
def health():
    return {"status": "ok", "mode": "read-only"}
