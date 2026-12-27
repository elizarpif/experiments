from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src.domain import exceptions as exc

_STATUS = [
    (exc.AuthenticationError, 401),
    (exc.NotFoundError, 404),
    (exc.ConflictError, 400),
    (exc.ValidationError, 400),
    (exc.ExternalServiceUnavailable, 503),
    (exc.ExternalServiceBadGateway, 502),
    (exc.ExternalServiceError, 500),
]


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(exc.DomainError)
    async def _domain_error(_: Request, e: exc.DomainError):
        status = next((code for cls, code in _STATUS if isinstance(e, cls)), 500)
        headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
        return JSONResponse({"detail": str(e)}, status_code=status, headers=headers)
