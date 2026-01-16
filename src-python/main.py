#!/usr/bin/env python3
"""Main entry point for the Interview Assistant sidecar."""

import uvicorn

from interview_assistant.api.app import create_app
from interview_assistant.core.config import settings


def main():
    """Run the FastAPI server."""
    app = create_app()

    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_level="debug" if settings.debug else "info",
    )


if __name__ == "__main__":
    main()
