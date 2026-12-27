from src.domain.exceptions import ExternalServiceBadGateway, ExternalServiceUnavailable
from src.domain.ports import LaraGateway


# Lara требует региональные коды; в приложении используются короткие.
LARA_LANG_CODES = {"en": "en-GB", "es": "es-ES", "ru": "ru-RU"}


def _lara_code(code: str) -> str:
    return LARA_LANG_CODES.get(code.lower(), code)


class LaraTranslationGateway(LaraGateway):
    def translate(self, text: str, from_lang: str, to_lang: str,
                  key_id: str, key_secret: str) -> str:
        try:
            from lara_sdk import Credentials, Translator
        except ImportError:
            raise ExternalServiceUnavailable("Lara SDK не установлен (pip install lara-sdk)")
        try:
            translator = Translator(Credentials(access_key_id=key_id, access_key_secret=key_secret))
            result = translator.translate(text, source=_lara_code(from_lang), target=_lara_code(to_lang))
            return result.translation
        except Exception as e:
            raise ExternalServiceBadGateway(f"Ошибка Lara Translate: {e}")
