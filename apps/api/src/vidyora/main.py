"""Starting point of the backend."""

from fastapi import FastAPI

from vidyora.core.settings import get_settings
from vidyora.modules.system.router import router as system_router


def create_app() -> FastAPI:
    # The interactive API page is useful while building, but stays off in production.
    show_docs = get_settings().environment != "production"
    app = FastAPI(
        title="VIDYORA API",
        version="0.1.0",
        docs_url="/docs" if show_docs else None,
        redoc_url=None,
        openapi_url="/openapi.json" if show_docs else None,
    )
    app.include_router(system_router)
    return app


app = create_app()
