"""Login/logout, dashboard and health pages."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, Response

from app import services
from app.deps import CurrentUser, DbSession, authenticate, login_session
from app.web import flash, redirect, render

router = APIRouter(include_in_schema=False)


def _safe_next(url: str | None) -> str:
    # only allow local paths, never "//evil.example" or absolute URLs
    if url and url.startswith("/") and not url.startswith("//"):
        return url
    return "/"


@router.get("/login", response_class=HTMLResponse)
def login_form(request: Request, next: str = "/") -> Response:
    if request.session.get("user"):
        return redirect(_safe_next(next))
    return render(request, "login.html", {"next": _safe_next(next), "username": ""})


@router.post("/login", response_class=HTMLResponse)
async def login_submit(request: Request, db: DbSession) -> Response:
    form = await request.form()
    username = str(form.get("username", ""))
    password = str(form.get("password", ""))
    next_url = _safe_next(str(form.get("next", "/")))

    errors: dict[str, str] = {}
    if not username.strip():
        errors["username"] = "Username is required"
    if not password:
        errors["password"] = "Password is required"
    user = None if errors else authenticate(db, username, password)
    if user is None:
        context = {
            "next": next_url,
            "username": username,
            "errors": errors,
            "login_error": "" if errors else "Invalid username or password",
        }
        return render(request, "login.html", context, status_code=401)

    login_session(request, user)
    flash(request, f"Welcome, {user.full_name}")
    return redirect(next_url)


@router.post("/logout")
def logout(request: Request) -> Response:
    request.session.clear()
    flash(request, "You have been logged out")
    return redirect("/login")


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request, db: DbSession, user: CurrentUser) -> Response:
    counts = services.dashboard_counts(db)
    return render(request, "dashboard.html", {"counts": counts})


@router.get("/health", response_class=HTMLResponse)
def health_page(request: Request) -> Response:
    db_ok = request.app.state.db.is_healthy()
    return render(request, "health.html", {"db_ok": db_ok})
