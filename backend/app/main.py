"""FastAPI application factory.

Run (repo root):  .\\.venv\\Scripts\\python -m uvicorn app.main:app --reload --app-dir backend
"""

from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from app import __version__
from app.config import Settings, get_settings
from app.db import Database
from app.deps import LoginRequired, PermissionDenied
from app.routers import api, pages, pages_leasing, pages_master, test_api
from app.seed import init_database
from app.services import Conflict, NotFound, ValidationFailed
from app.web import redirect, render

APP_DIR = Path(__file__).resolve().parent


def _is_api(request: Request) -> bool:
    return request.url.path.startswith("/api")


def _error_page(request: Request, status: int, title: str, message: str) -> Response:
    context = {"status": status, "title": title, "message": message}
    return render(request, "error.html", context, status_code=status)


def _register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(LoginRequired)
    async def login_required(request: Request, exc: LoginRequired) -> Response:
        if _is_api(request):
            return JSONResponse({"detail": "Not authenticated"}, status_code=401)
        target = request.url.path + (f"?{request.url.query}" if request.url.query else "")
        return redirect(f"/login?next={quote(target)}")

    @app.exception_handler(PermissionDenied)
    async def permission_denied(request: Request, exc: PermissionDenied) -> Response:
        message = "You do not have permission to do this"
        if _is_api(request):
            return JSONResponse({"detail": message}, status_code=403)
        return _error_page(request, 403, "Access denied", message)

    @app.exception_handler(NotFound)
    async def not_found(request: Request, exc: NotFound) -> Response:
        if _is_api(request):
            return JSONResponse({"detail": str(exc)}, status_code=404)
        return _error_page(request, 404, "Not found", str(exc))

    @app.exception_handler(Conflict)
    async def conflict(request: Request, exc: Conflict) -> Response:
        return JSONResponse({"detail": exc.message}, status_code=409)

    @app.exception_handler(ValidationFailed)
    async def validation_failed(request: Request, exc: ValidationFailed) -> Response:
        return JSONResponse({"detail": "Validation failed", "errors": exc.errors}, status_code=422)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> Response:
        if _is_api(request):
            return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
        title = "Not found" if exc.status_code == 404 else "Error"
        return _error_page(request, exc.status_code, title, str(exc.detail))


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    db = Database(settings.database_url)
    init_database(db, with_sample_data=True)

    app = FastAPI(title=settings.app_name, version=__version__)
    app.state.settings = settings
    app.state.db = db

    app.add_middleware(SessionMiddleware, secret_key=settings.secret_key, same_site="lax")
    app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
    _register_error_handlers(app)

    app.include_router(pages.router)
    app.include_router(pages_master.router)
    app.include_router(pages_leasing.router)
    app.include_router(api.router)
    if settings.enable_test_api:
        app.include_router(test_api.router)
    return app


app = create_app()
