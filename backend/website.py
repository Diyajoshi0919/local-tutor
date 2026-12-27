"""The website and the API on one address. Used by Docker (see Dockerfile).

/api/...  goes to the API in backend/main.py
the rest  is the built website in frontend/dist
While coding, use "npm run dev" instead: there, Vite does the /api part.
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend.main import app, lifespan

DIST = Path(__file__).parent.parent / "frontend" / "dist"

# lifespan is passed on because a mounted app does not run its own
site = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
site.mount("/api", app)
site.mount("/", StaticFiles(directory=DIST, html=True))
