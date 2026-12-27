import logging

from argostranslate import package, translate

from src.domain.exceptions import ExternalServiceError, NotFoundError, ValidationError
from src.domain.ports import TranslationGateway

log = logging.getLogger("uvicorn.error")


def ensure_argos_package(from_code: str, to_code: str) -> None:
    langs = translate.get_installed_languages()
    src = next((l for l in langs if l.code == from_code), None)
    dst = next((l for l in langs if l.code == to_code), None)
    if src and dst and src.get_translation(dst):
        log.info("Языковой пакет Argos %s -> %s уже установлен.", from_code, to_code)
        return
    package.update_package_index()
    pkg = next((p for p in package.get_available_packages()
                if p.from_code == from_code and p.to_code == to_code), None)
    if pkg is None:
        log.warning("Пакет %s -> %s не найден в официальном репозитории Argos.", from_code, to_code)
        return
    package.install_from_path(pkg.download())


class ArgosTranslationGateway(TranslationGateway):
    def translate(self, text: str, from_lang: str, to_lang: str) -> str:
        langs = translate.get_installed_languages()
        src = next((l for l in langs if l.code == from_lang), None)
        dst = next((l for l in langs if l.code == to_lang), None)
        if not src or not dst:
            raise ValidationError(f"Языковая пара {from_lang}->{to_lang} не установлена на сервере")
        tr = src.get_translation(dst)
        if not tr:
            raise NotFoundError(f"Прямой перевод {from_lang}->{to_lang} недоступен")
        try:
            return tr.translate(text)
        except Exception as e:
            raise ExternalServiceError(f"Ошибка перевода: {e}") from e
