"""Minimal application shell for Phase 0 bootstrap validation."""

from fastapi import FastAPI


def create_app() -> FastAPI:
    """Create the transport shell without initializing Agent OS domain services."""
    app = FastAPI(title="Taro Agent OS", version="0.0.0")

    @app.get("/healthz", tags=["operations"])
    def health() -> dict[str, str]:
        return {"status": "ok", "phase": "0"}

    return app


app = create_app()
