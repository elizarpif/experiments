"""Composition root: the only place that knows both domain and infra."""
from dataclasses import dataclass

from src.config.settings import Settings
from src.domain.ports import TextAnalyzer
from src.domain.services import (
    AnalysisService, AuthService, ExplainService, TranslationService, VocabularyService,
)


@dataclass
class Container:
    auth_service: AuthService
    vocab_service: VocabularyService
    analysis_service: AnalysisService
    explain_service: ExplainService
    translation_service: TranslationService


def build_container(settings: Settings, analyzer: TextAnalyzer | None = None) -> Container:
    from src.infra.argos_translator import ArgosTranslationGateway
    from src.infra.lara_translator import LaraTranslationGateway
    from src.infra.gemini_explainer import GeminiExplanationGateway
    from src.infra.security import JwtTokenIssuer, Pbkdf2Hasher
    from src.infra.sqlite_repositories import SqliteUserRepository, SqliteVocabularyRepository

    users = SqliteUserRepository(settings.db_path)
    vocab = SqliteVocabularyRepository(settings.db_path)
    if analyzer is None:
        from src.infra.nlp_service import MultilingualNLPService
        analyzer = MultilingualNLPService(vocab, data_dir=str(settings.data_dir))

    auth = AuthService(
        users,
        Pbkdf2Hasher(),
        JwtTokenIssuer(settings.secret_key, settings.jwt_algorithm, settings.access_token_expire_days),
        settings.telegram_bot_token,
    )
    return Container(
        auth_service=auth,
        vocab_service=VocabularyService(vocab),
        analysis_service=AnalysisService(vocab, analyzer),
        explain_service=ExplainService(users, GeminiExplanationGateway(settings.gemini_model)),
        translation_service=TranslationService(ArgosTranslationGateway(), users, LaraTranslationGateway()),
    )
