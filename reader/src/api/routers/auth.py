from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from src.api.dependencies import get_auth_service, get_current_user
from src.api.schemas import ApiKeyRequest, LaraCredentialsRequest, RegisterRequest, TelegramLoginRequest
from src.domain.services import AuthService

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _token_response(token: str, username: str, display_name: str | None = None) -> dict:
    return {
        "access_token": token,
        "token_type": "bearer",
        "username": username,
        "display_name": display_name or username,
    }


@router.post("/register")
def register(data: RegisterRequest, auth: AuthService = Depends(get_auth_service)):
    token, username = auth.register(data.username, data.password)
    return _token_response(token, username)


@router.post("/telegram")
def telegram_login(data: TelegramLoginRequest, auth: AuthService = Depends(get_auth_service)):
    token, username, display_name = auth.login_telegram(data.init_data)
    return _token_response(token, username, display_name)


@router.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends(), auth: AuthService = Depends(get_auth_service)):
    token, username = auth.login(form.username, form.password)
    return _token_response(token, username)


@router.post("/api-key")
def save_api_key(
    data: ApiKeyRequest,
    current_user: str = Depends(get_current_user),
    auth: AuthService = Depends(get_auth_service),
):
    auth.save_api_key(current_user, data.api_key)
    return {"status": "ok", "message": "API ключ успешно сохранен"}


@router.get("/api-key")
def api_key_status(current_user: str = Depends(get_current_user),
                   auth: AuthService = Depends(get_auth_service)):
    return {"configured": auth.api_key_configured(current_user)}


@router.get("/lara")
def lara_status(current_user: str = Depends(get_current_user),
                auth: AuthService = Depends(get_auth_service)):
    return {"configured": auth.lara_configured(current_user)}


@router.post("/lara")
def save_lara(data: LaraCredentialsRequest, current_user: str = Depends(get_current_user),
              auth: AuthService = Depends(get_auth_service)):
    auth.save_lara_credentials(current_user, data.access_key_id, data.access_key_secret)
    return {"status": "ok", "message": "Lara Translate сохранён"}


@router.delete("/lara")
def delete_lara(current_user: str = Depends(get_current_user),
                auth: AuthService = Depends(get_auth_service)):
    auth.clear_lara_credentials(current_user)
    return {"status": "ok", "message": "Lara Translate удалён"}
