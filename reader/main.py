"""Entry point shim: keeps `uvicorn main:app` working."""
from src.main import app  # noqa: F401
