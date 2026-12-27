from dataclasses import dataclass


@dataclass
class User:
    id: int
    username: str
    hashed_password: str
    gemini_api_key: str | None = None


@dataclass
class ExplainResult:
    translation: str
    breakdown: str
