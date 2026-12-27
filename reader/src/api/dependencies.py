from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer

from src.config.container import Container
from src.domain.services import (
    AnalysisService, AuthService, ExplainService, TranslationService, VocabularyService,
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_container(request: Request) -> Container:
    return request.app.state.container


def get_auth_service(c: Container = Depends(get_container)) -> AuthService:
    return c.auth_service


def get_vocab_service(c: Container = Depends(get_container)) -> VocabularyService:
    return c.vocab_service


def get_analysis_service(c: Container = Depends(get_container)) -> AnalysisService:
    return c.analysis_service


def get_explain_service(c: Container = Depends(get_container)) -> ExplainService:
    return c.explain_service


def get_translation_service(c: Container = Depends(get_container)) -> TranslationService:
    return c.translation_service


def get_current_user(
    token: str = Depends(oauth2_scheme),
    auth: AuthService = Depends(get_auth_service),
) -> str:
    return auth.authenticate(token)
