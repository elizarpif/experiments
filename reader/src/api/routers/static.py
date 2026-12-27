from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, HTMLResponse



def build_static_router(static_dir: Path) -> APIRouter:
    router = APIRouter(include_in_schema=False)

    def _file(name: str, media_type: str) -> FileResponse:
        path = static_dir / name
        if not path.exists():
            raise HTTPException(status_code=404, detail="Not found")
        return FileResponse(path, media_type=media_type)

    @router.get("/", response_class=HTMLResponse)
    def index():
        return _file("index.html", "text/html")

    @router.get("/style.css")
    def style():
        return _file("style.css", "text/css")

    @router.get("/favicon.ico")
    def favicon():
        return _file("favicon_io/favicon.ico", "image/x-icon")

    @router.get("/app.js")
    def app_js():
        return _file("app.js", "application/javascript")

    return router
