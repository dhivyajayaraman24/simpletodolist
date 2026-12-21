"""FastAPI application entrypoint."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api import auth, tasks
from api.db import create_schema

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

app = FastAPI(
    title="Employee To-Do List",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.include_router(auth.router)
app.include_router(tasks.router)


@app.on_event("startup")
def startup() -> None:
    create_schema()


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/preview/login-credentials")
def preview_login_credentials(response: Response) -> dict[str, str]:
    show_credentials = os.environ.get("SHOW_LOGIN_CREDENTIALS", "false").casefold()
    email = os.environ.get("SEED_ADMIN_EMAIL")
    password = os.environ.get("SEED_ADMIN_PASSWORD")
    role = os.environ.get("SEED_ADMIN_ROLE", "employee")

    if show_credentials not in {"1", "true", "yes"} or not email or not password:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    response.headers["Cache-Control"] = "no-store"
    return {"email": email, "role": role, "password": password}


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
