"""Entry point for the Jim backend service."""

import uvicorn
from config.settings import settings


def main():
    uvicorn.run(
        "api.server:app",
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level,
        reload=False,
    )


if __name__ == "__main__":
    main()
