from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    username: str
    password: str


class TelegramLoginRequest(BaseModel):
    init_data: str


class ApiKeyRequest(BaseModel):
    api_key: str


class LaraCredentialsRequest(BaseModel):
    access_key_id: str = ""
    access_key_secret: str = ""


class AnalyzeRequest(BaseModel):
    text: str
    language: str = "es"


class ExplainRequest(BaseModel):
    text: str
    sentence: str = ""
    lemma: str = ""
    item_type: str = "word"
    language: str = "es"


class TranslateRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)
    from_lang: str = Field("en", max_length=5)
    to_lang: str = Field("ru", max_length=5)


class VocabSaveRequest(BaseModel):
    item_type: str
    term: str
    lemma: str
    context_sentence: str = ""
    status: str
    translation: str = ""
    breakdown: str = ""
    source: str = "Общее"
    language: str = "es"


class SourceCreateRequest(BaseModel):
    name: str
    language: str = "es"


class SourceRenameRequest(BaseModel):
    name: str
