"""Jinja2 setup shared by the page routers: templates, filters, flash messages."""

from decimal import Decimal
from pathlib import Path
from typing import Any

from fastapi import Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app import __version__

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"


def _context(request: Request) -> dict[str, Any]:
    user = request.session.get("user")
    return {
        "current_user": user,
        "is_admin": bool(user and user.get("role") == "admin"),
        "flashes": request.session.pop("flashes", []),
        "app_version": __version__,
    }


def money(value: Decimal | int | float | None) -> str:
    return "" if value is None else f"€{Decimal(value):,.2f}"


def km(value: int | None) -> str:
    return "" if value is None else f"{value:,}"


templates = Jinja2Templates(directory=TEMPLATES_DIR, context_processors=[_context])
templates.env.filters["money"] = money
templates.env.filters["km"] = km


def render(
    request: Request, name: str, context: dict[str, Any] | None = None, status_code: int = 200
) -> HTMLResponse:
    return templates.TemplateResponse(request, name, context or {}, status_code=status_code)


def flash(request: Request, message: str, kind: str = "success") -> None:
    request.session.setdefault("flashes", []).append({"kind": kind, "message": message})
    # mutate-in-place is not detected by the session middleware; reassign to be safe
    request.session["flashes"] = request.session["flashes"]


def redirect(url: str) -> RedirectResponse:
    return RedirectResponse(url, status_code=303)
