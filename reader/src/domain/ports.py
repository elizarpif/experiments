from abc import ABC, abstractmethod

from src.domain.entities import ExplainResult, User


class UserRepository(ABC):
    @abstractmethod
    def get_by_username(self, username: str) -> User | None: ...

    @abstractmethod
    def create(self, username: str, hashed_password: str) -> None: ...

    @abstractmethod
    def set_api_key(self, username: str, api_key: str) -> None: ...

    @abstractmethod
    def get_api_key(self, username: str) -> str | None: ...

    @abstractmethod
    def set_lara_credentials(self, username: str, key_id: str, key_secret: str) -> None: ...

    @abstractmethod
    def clear_lara_credentials(self, username: str) -> None: ...

    @abstractmethod
    def get_lara_credentials(self, username: str) -> tuple[str, str] | None: ...


class VocabularyRepository(ABC):
    @abstractmethod
    def save_or_update(self, user_id: str, item_type: str, term: str, lemma: str,
                       sentence: str, status: str, translation: str = "",
                       breakdown: str = "", source: str = "Общее",
                       language: str = "es") -> int: ...

    @abstractmethod
    def get_user_dict(self, user_id: str, language: str = "es") -> dict: ...

    @abstractmethod
    def list_items(self, user_id: str, language: str | None = None,
                   source: str | None = None, search: str | None = None,
                   limit: int = 20, offset: int = 0) -> dict: ...

    @abstractmethod
    def update_status(self, user_id: str, item_id: int, status: str) -> bool: ...

    @abstractmethod
    def update_item_source(self, user_id: str, item_id: int, source: str) -> bool: ...

    @abstractmethod
    def delete(self, user_id: str, item_id: int) -> bool: ...

    @abstractmethod
    def append_context_if_exists(self, user_id: str, lemma: str, sentence: str,
                                 language: str = "es") -> bool: ...

    @abstractmethod
    def get_sources(self, user_id: str) -> list[str]: ...

    @abstractmethod
    def list_sources_detailed(self, user_id: str) -> list[dict]: ...

    @abstractmethod
    def create_source(self, user_id: str, name: str, language: str) -> None: ...

    @abstractmethod
    def rename_source(self, user_id: str, old: str, new: str) -> None: ...

    @abstractmethod
    def delete_source(self, user_id: str, name: str) -> None: ...


class ExplanationGateway(ABC):
    @abstractmethod
    def explain(self, api_key: str, term: str, sentence: str, lemma: str,
                item_type: str, language: str) -> ExplainResult: ...


class TranslationGateway(ABC):
    @abstractmethod
    def translate(self, text: str, from_lang: str, to_lang: str) -> str:
        """Raises ValidationError / NotFoundError / ExternalServiceUnavailable."""


class LaraGateway(ABC):
    @abstractmethod
    def translate(self, text: str, from_lang: str, to_lang: str,
                  key_id: str, key_secret: str) -> str:
        """Raises ExternalServiceBadGateway / ExternalServiceUnavailable."""


class TextAnalyzer(ABC):
    @abstractmethod
    def process_chapter(self, text: str, user_id: str, user_dict: dict,
                        language: str = "es") -> tuple[list, list]: ...


class PasswordHasher(ABC):
    @abstractmethod
    def hash(self, password: str) -> str: ...

    @abstractmethod
    def verify(self, password: str, hashed: str) -> bool: ...


class TokenIssuer(ABC):
    @abstractmethod
    def create(self, subject: str) -> str: ...

    @abstractmethod
    def decode_subject(self, token: str) -> str | None: ...
