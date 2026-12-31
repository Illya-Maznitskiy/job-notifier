"""
Project coding rules:
- Use type hints and short docstrings (max 12 words)
- Minimal logging/comments, for non-obvious logic, and marking some sections
- Handle errors and resources properly
- Stick to concise, essential code changes only
"""

import os
import asyncio

import uvicorn

from src.api.fastapi_app import app


async def main() -> None:
    """Start FastAPI server with telegram bot and background jobs."""
    port = int(os.getenv("PORT", 8000))
    # No access log, it's only /healthz pings
    config = uvicorn.Config(
        app, host="0.0.0.0", port=port, access_log=False
    )
    server = uvicorn.Server(config)
    await server.serve()


if __name__ == "__main__":
    asyncio.run(main())
