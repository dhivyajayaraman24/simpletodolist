"""FastAPI application entrypoint."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Response, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ValidationError

from api import auth, tasks
from api.db import create_schema
from api.settings import SeedPreviewSettings

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

app = FastAPI(
    title="Employee To-Do List",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.include_router(auth.router)
app.include_router(tasks.router)


class PreviewLoginCredentials(BaseModel):
    """Preview-only login credential response."""

    email: str
    role: str
    password: str


@app.on_event("startup")
def startup() -> None:
    create_schema()


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get(
    "/api/preview/login-credentials",
    response_model=PreviewLoginCredentials,
)
def preview_login_credentials(response: Response) -> PreviewLoginCredentials:
    response.headers["Cache-Control"] = "no-store"
    try:
        settings = SeedPreviewSettings()
    except ValidationError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            headers={"Cache-Control": "no-store"},
        ) from None

    if (
        settings.production
        or not settings.show_login_credentials
        or not settings.seed_admin_email
        or not settings.seed_admin_password
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            headers={"Cache-Control": "no-store"},
        )

    return PreviewLoginCredentials(
        email=settings.seed_admin_email,
        role=settings.seed_admin_role,
        password=settings.seed_admin_password,
    )


if FRONTEND_DIST.exists():
    assets_path = FRONTEND_DIST / "assets"
    if assets_path.exists():
        app.mount("/assets", StaticFiles(directory=assets_path), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def serve_react(path: str) -> FileResponse:
        if path.startswith("api/"):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
        requested = FRONTEND_DIST / path
        if requested.is_file():
            return FileResponse(requested)
        return FileResponse(FRONTEND_DIST / "index.html")
