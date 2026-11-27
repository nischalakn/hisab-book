"""FastAPI application entry point (supports standalone API, single-container SPA, and /api prefix)."""

from pathlib import Path
from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.routers import alerts, auth, budgets, categories, expenses, groups, incomes, reports, savings

settings = get_settings()

app = FastAPI(
    title="Hisab Book API",
    description="Expense, Income & Savings Tracker API with monthly budgets, threshold alerts, and group splitting.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    """Return a consistent JSON error payload for HTTP exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": "http_error", "detail": exc.detail},
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    """Return a consistent JSON error payload for request validation failures."""
    return JSONResponse(
        status_code=422,
        content={"error": "validation_error", "detail": exc.errors()},
    )


api_router = APIRouter()


@api_router.get("/health", tags=["Health"])
def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok"}


api_router.include_router(auth.router)
api_router.include_router(categories.router)
api_router.include_router(expenses.router)
api_router.include_router(incomes.router)
api_router.include_router(budgets.router)
api_router.include_router(alerts.rules_router)
api_router.include_router(alerts.alerts_router)
api_router.include_router(reports.router)
api_router.include_router(savings.router)
api_router.include_router(groups.router)

# Mount at root (local dev / two-container mode) AND under /api (single-container / Vercel mode)
app.include_router(api_router)
app.include_router(api_router, prefix="/api")

# Optional single-container static SPA serving when /app/static exists
STATIC_DIR = Path(__file__).resolve().parents[1] / "static"
if STATIC_DIR.is_dir():
    assets_dir = STATIC_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        candidate = STATIC_DIR / full_path
        if full_path and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(STATIC_DIR / "index.html"))
