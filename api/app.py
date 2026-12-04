"""Serves the API and the built React site from one address.

Kept separate from api/main.py so the API routes stay untouched. The hosted image runs
`uvicorn api.app:app`; local development still uses `api.main:app`.
"""
import os
from pathlib import Path

from fastapi.staticfiles import StaticFiles

from api.main import app

WEB_DIR = Path(os.environ.get("WEB_DIR", "/srv/web"))

# Mounted last, so /predict/* and /health* are matched first and everything else is the site.
if WEB_DIR.is_dir():
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="site")
