"""Dashboard configuration."""

import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./contextcut.db")
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")
