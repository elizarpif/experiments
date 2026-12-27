from src.config.container import Container
from src.config.settings import Settings
from src.domain.entities import ExplainResult, User
from src.domain.ports import (
    ExplanationGateway, PasswordHasher, TextAnalyzer, TokenIssuer, TranslationGateway,
    UserRepository, VocabularyRepository,
)
from src.domain.services import (
    AnalysisService, AuthService, ExplainService, TranslationService, VocabularyService,
)
from src.main import create_app


class FakeUsers(UserRepository):
    def __init__(self):
        self.users, self.keys = {}, {}

    def get_by_username(self, username):
        u = self.users.get(username)
        return User(id=u[0], username=username, hashed_password=u[1]) if u else None

    def create(self, username, hashed_password):
        self.users[username] = (len(self.users) + 1, hashed_password)

    def set_api_key(self, username, api_key):
        self.keys[username] = api_key

    def get_api_key(self, username):
        return self.keys.get(username)

    def set_lara_credentials(self, username, key_id, key_secret):
        self.lara = getattr(self, "lara", {})
        self.lara[username] = (key_id, key_secret)

    def clear_lara_credentials(self, username):
        getattr(self, "lara", {}).pop(username, None)

    def get_lara_credentials(self, username):
        return getattr(self, "lara", {}).get(username)


class FakeLara:
    def translate(self, text, from_lang, to_lang, key_id, key_secret):
        if key_secret == "bad":
            from src.domain.exceptions import ExternalServiceBadGateway
            raise ExternalServiceBadGateway("Ошибка Lara Translate: Unauthorized")
        return "LARA:" + text


class FakeVocab(VocabularyRepository):
    def __init__(self):
        self.items, self._id = {}, 0
        self.declared = {}

    def save_or_update(self, user_id, item_type, term, lemma, sentence, status,
                       translation="", breakdown="", source="Общее", language="es"):
        self._id += 1
        self.items[self._id] = dict(user_id=user_id, term=term, lemma=lemma, status=status,
                                    language=language, source=source)
        return self._id

    def get_user_dict(self, user_id, language="es"):
        return {}

    def list_items(self, user_id, language, source, search, limit, offset):
        rows = [dict(id=i, **v) for i, v in self.items.items()
                if v["user_id"] == user_id and v["language"] == language]
        return {"total": len(rows), "items": rows[offset:offset + limit],
                "has_more": False, "sources": []}

    def update_status(self, user_id, item_id, status):
        it = self.items.get(item_id)
        if not it or it["user_id"] != user_id:
            return False
        it["status"] = status
        return True

    def update_item_source(self, user_id, item_id, source):
        it = self.items.get(item_id)
        if not it or it["user_id"] != user_id:
            return False
        it["source"] = source
        return True

    def delete(self, user_id, item_id):
        it = self.items.get(item_id)
        if not it or it["user_id"] != user_id:
            return False
        del self.items[item_id]
        return True

    def append_context_if_exists(self, user_id, lemma, sentence, language):
        return False

    def get_sources(self, user_id):
        names = {v["source"] for v in self.items.values() if v["user_id"] == user_id}
        names |= {n for (u, n) in self.declared if u == user_id}
        return sorted(names)

    def list_sources_detailed(self, user_id):
        counts = {}
        for v in self.items.values():
            if v["user_id"] == user_id:
                counts[v["source"]] = counts.get(v["source"], 0) + 1
        names = set(counts) | {n for (u, n) in self.declared if u == user_id} | {"Общее"}
        return sorted(({"name": n, "language": None if n == "Общее" else self.declared.get((user_id, n), "es"),
                        "words": counts.get(n, 0)} for n in names),
                      key=lambda x: (x["name"] == "Общее", x["name"].lower()))

    def create_source(self, user_id, name, language):
        self.declared[(user_id, name)] = language

    def rename_source(self, user_id, old, new):
        for v in self.items.values():
            if v["user_id"] == user_id and v["source"] == old:
                v["source"] = new
        self.declared[(user_id, new)] = self.declared.pop((user_id, old), "es")

    def delete_source(self, user_id, name):
        for v in self.items.values():
            if v["user_id"] == user_id and v["source"] == name:
                v["source"] = "Общее"
        self.declared.pop((user_id, name), None)


class FakeHasher(PasswordHasher):
    def hash(self, password):
        return "h:" + password

    def verify(self, password, hashed):
        return hashed == "h:" + password


class FakeTokens(TokenIssuer):
    def create(self, subject):
        return "tok-" + subject

    def decode_subject(self, token):
        return token[4:] if token.startswith("tok-") else None


class FakeAnalyzer(TextAnalyzer):
    def process_chapter(self, text, user_id, user_dict, language):
        return {"phrases": [], "rare_words": [{"lemma": text}]}


class FakeExplainer(ExplanationGateway):
    def explain(self, api_key, term, sentence, lemma, item_type, language):
        return ExplainResult("перевод:" + term, "состав")


class FakeTranslator(TranslationGateway):
    def translate(self, text, from_lang, to_lang):
        return text.upper()


def make_client():
    from fastapi.testclient import TestClient
    users, vocab = FakeUsers(), FakeVocab()
    container = Container(
        auth_service=AuthService(users, FakeHasher(), FakeTokens(), None),
        vocab_service=VocabularyService(vocab),
        analysis_service=AnalysisService(vocab, FakeAnalyzer()),
        explain_service=ExplainService(users, FakeExplainer()),
        translation_service=TranslationService(FakeTranslator(), users, FakeLara()),
    )
    settings = Settings(secret_key="x", telegram_bot_token=None, db_path=":memory:")
    return TestClient(create_app(settings=settings, container=container))


def auth_headers(client, name="alice"):
    r = client.post("/api/auth/register", json={"username": name, "password": "pass1234"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}
