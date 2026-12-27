from __future__ import annotations

import secrets

from src.domain.entities import ExplainResult
from src.domain.exceptions import (AuthenticationError, ConflictError, NotFoundError,
                                   ValidationError)
from src.domain.ports import (ExplanationGateway, PasswordHasher, TextAnalyzer, TokenIssuer,
                              LaraGateway, TranslationGateway, UserRepository, VocabularyRepository)
from src.domain.telegram_auth import TelegramAuthError, validate_telegram_init_data


def _telegram_display_name(tg_user: dict, fallback: str) -> str:
    first = tg_user.get("first_name") or fallback
    if tg_user.get("username"):
        return f"@{tg_user['username']}"
    if tg_user.get("last_name"):
        return f"{first} {tg_user['last_name']}".strip()
    return first


class AuthService:
    def __init__(self, users: UserRepository, hasher: PasswordHasher, tokens: TokenIssuer,
                 telegram_bot_token: str | None = None):
        self._users = users
        self._hasher = hasher
        self._tokens = tokens
        self._bot_token = telegram_bot_token

    def register(self, username: str, password: str) -> tuple[str, str]:
        username = username.strip().lower()
        if len(username) < 3:
            raise ValidationError("Имя пользователя должно быть от 3 символов")
        if len(password) < 4:
            raise ValidationError("Пароль должен содержать минимум 4 символа")
        if self._users.get_by_username(username):
            raise ConflictError("Пользователь с таким именем уже существует")
        self._users.create(username, self._hasher.hash(password))
        return self._tokens.create(username), username

    def login(self, username: str, password: str) -> tuple[str, str]:
        username = username.strip().lower()
        user = self._users.get_by_username(username)
        if not user or not self._hasher.verify(password, user.hashed_password):
            raise ValidationError("Неверное имя пользователя или пароль")
        return self._tokens.create(username), username

    def login_telegram(self, init_data: str) -> tuple[str, str, str]:
        from src.domain.exceptions import ExternalServiceUnavailable
        if not self._bot_token:
            raise ExternalServiceUnavailable("TELEGRAM_BOT_TOKEN не задан на сервере")
        try:
            tg_user = validate_telegram_init_data(init_data.strip(), self._bot_token)
        except TelegramAuthError as exc:
            raise ValidationError(str(exc)) from exc
        username = f"tg_{int(tg_user['id'])}"
        if not self._users.get_by_username(username):
            self._users.create(username, self._hasher.hash(secrets.token_hex(32)))
        return self._tokens.create(username), username, _telegram_display_name(tg_user, username)

    def authenticate(self, token: str) -> str:
        username = self._tokens.decode_subject(token)
        if not username or not self._users.get_by_username(username):
            raise AuthenticationError("Не авторизован или токен недействителен")
        return username

    def save_api_key(self, username: str, api_key: str) -> None:
        api_key = api_key.strip()
        if not api_key:
            raise ValidationError("Ключ не может быть пустым")
        self._users.set_api_key(username, api_key)

    def save_lara_credentials(self, username: str, key_id: str, key_secret: str) -> None:
        """Пустое поле = «не менять»: подставляется уже сохранённое значение."""
        key_id, key_secret = (key_id or "").strip(), (key_secret or "").strip()
        current = self._users.get_lara_credentials(username)
        if current:
            key_id = key_id or current[0]
            key_secret = key_secret or current[1]
        if not key_id or not key_secret:
            raise ValidationError("Укажите и ID, и Secret")
        self._users.set_lara_credentials(username, key_id, key_secret)

    def clear_lara_credentials(self, username: str) -> None:
        self._users.clear_lara_credentials(username)

    def api_key_configured(self, username: str) -> bool:
        return bool(self._users.get_api_key(username))

    def lara_configured(self, username: str) -> bool:
        return self._users.get_lara_credentials(username) is not None


class VocabularyService:
    def __init__(self, repo: VocabularyRepository):
        self._repo = repo

    def save(self, user_id: str, **fields) -> int:
        return self._repo.save_or_update(user_id=user_id, **fields)

    def list(self, user_id: str, **filters) -> dict:
        return self._repo.list_items(user_id, **filters)

    def update_status(self, user_id: str, item_id: int, status: str) -> None:
        if not self._repo.update_status(user_id, item_id, status):
            raise NotFoundError("Запись не найдена")

    def update_item_source(self, user_id: str, item_id: int, source: str) -> None:
        source = (source or "").strip() or "Общее"
        if not self._repo.update_item_source(user_id, item_id, source):
            raise NotFoundError("Запись не найдена")

    def delete(self, user_id: str, item_id: int) -> None:
        if not self._repo.delete(user_id, item_id):
            raise NotFoundError("Запись не найдена")

    def sources(self, user_id: str) -> list[str]:
        return self._repo.get_sources(user_id)

    DEFAULT_SOURCE = "Общее"

    def sources_detailed(self, user_id: str) -> list[dict]:
        return self._repo.list_sources_detailed(user_id)

    def _exists(self, user_id: str, name: str) -> bool:
        return any(s["name"] == name for s in self._repo.list_sources_detailed(user_id))

    def create_source(self, user_id: str, name: str, language: str) -> None:
        name = (name or "").strip()
        if not name:
            raise ValidationError("Название источника не может быть пустым")
        if self._exists(user_id, name):
            raise ConflictError("Такой источник уже есть")
        self._repo.create_source(user_id, name, language)

    def rename_source(self, user_id: str, old: str, new: str) -> None:
        new = (new or "").strip()
        if old == self.DEFAULT_SOURCE or new == self.DEFAULT_SOURCE:
            raise ValidationError("Этот источник нельзя переименовать")
        if not new:
            raise ValidationError("Название источника не может быть пустым")
        if not self._exists(user_id, old):
            raise NotFoundError("Источник не найден")
        if new == old:
            return
        if self._exists(user_id, new):
            raise ConflictError("Такой источник уже есть")
        self._repo.rename_source(user_id, old, new)

    def delete_source(self, user_id: str, name: str) -> None:
        if name == self.DEFAULT_SOURCE:
            raise ValidationError("Этот источник нельзя удалить")
        if not self._exists(user_id, name):
            raise NotFoundError("Источник не найден")
        self._repo.delete_source(user_id, name)


class AnalysisService:
    def __init__(self, repo: VocabularyRepository, analyzer: TextAnalyzer):
        self._repo = repo
        self._analyzer = analyzer

    def analyze(self, user_id: str, text: str, language: str) -> dict:
        user_dict = self._repo.get_user_dict(user_id, language=language)
        phrases, rare_words = self._analyzer.process_chapter(
            text=text, user_id=user_id, user_dict=user_dict, language=language)
        return {"phrases": phrases, "rare_words": rare_words}


class ExplainService:
    def __init__(self, users: UserRepository, gateway: ExplanationGateway):
        self._users = users
        self._gateway = gateway

    def explain(self, user_id: str, text: str, sentence: str, lemma: str,
                item_type: str, language: str) -> ExplainResult:
        key = self._users.get_api_key(user_id)
        if not key:
            raise ValidationError(
                "API-ключ Gemini не найден. Пожалуйста, укажите ваш личный ключ в настройках профиля (⚙️ API Ключ).")
        try:
            return self._gateway.explain(key, text.strip(), (sentence or "").strip(),
                                         lemma.strip(), item_type, language)
        except Exception as e:  # preserve legacy behavior: HTTP 200 with the error text
            return ExplainResult(translation=f"Ошибка Gemini: {e}", breakdown="")


class TranslationService:
    """Uses the user's Lara Translate keys when saved, otherwise the local gateway."""

    def __init__(self, gateway: TranslationGateway, users: UserRepository | None = None,
                 lara: LaraGateway | None = None):
        self._gateway = gateway
        self._users = users
        self._lara = lara

    def translate(self, text: str, from_lang: str, to_lang: str, username: str | None = None) -> dict:
        text = text.strip()
        if not text:
            raise ValidationError("Текст пуст")
        creds = self._users.get_lara_credentials(username) if (self._users and self._lara and username) else None
        if creds:
            translated = self._lara.translate(text, from_lang, to_lang, creds[0], creds[1])
            return {"translated_text": translated, "breakdown": "", "engine": "lara"}
        return {"translated_text": self._gateway.translate(text, from_lang, to_lang),
                "breakdown": "", "engine": "argos"}
