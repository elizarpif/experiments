import re

from google import genai
from google.genai import types

from src.domain.entities import ExplainResult
from src.domain.ports import ExplanationGateway


class GeminiExplanationGateway(ExplanationGateway):
    def __init__(self, model: str):
        self._model = model

    @staticmethod
    def _system_prompt(item_type: str, language: str) -> str:
        lang_name = "английского" if language == "en" else "испанского"
        lang_code = "АНГЛИЙСКИЙ" if language == "en" else "ИСПАНСКИЙ"
        head = (f"Ты — профессиональный филолог и переводчик художественной литературы "
                f"с {lang_name} языка на русский.\n")
        if item_type == "phrase":
            return (head + f"Разбери {lang_code} ОБОРОТ / ИДИОМУ в контексте предложения.\n\n"
                    "Выведи результат СТРОГО по шаблону:\nRESULT:\n"
                    "ПЕРЕВОД: <2-3 точных литературных перевода на русский язык через запятую>\n"
                    "СОСТАВ: Буквально: <буквальное значение компонентов>. "
                    "Переносное значение: <образный смысл фразеологизма>.")
        return (head + f"Разбери отдельное {lang_code} СЛОВО в контексте предложения.\n\n"
                "Выведи результат СТРОГО по шаблону:\nRESULT:\n"
                "ПЕРЕВОД: <2-3 точных литературных перевода на русский язык через запятую>\n"
                "СОСТАВ: Корень/базовое слово + реальные суффиксы/приставки с их смысловым оттенком.")

    def explain(self, api_key, term, sentence, lemma, item_type, language) -> ExplainResult:
        client = genai.Client(api_key=api_key)
        user = f"Контекст: «{sentence}»\nЦелевой элемент ({language}): «{term}» (исходная форма: «{lemma}»)"
        resp = client.models.generate_content(
            model=self._model,
            contents=user,
            config=types.GenerateContentConfig(
                system_instruction=self._system_prompt(item_type, language),
                temperature=0.1, max_output_tokens=300))
        full = resp.text or ""
        block = full.split("RESULT:")[-1] if "RESULT:" in full else full

        def grab(label: str) -> str:
            m = re.search(label + r"\s*[:\-]\s*(.+)", block, re.IGNORECASE)
            return m.group(1).strip().strip("*").strip() if m else ""

        translation, breakdown = grab("ПЕРЕВОД"), grab("СОСТАВ")
        if not translation and not breakdown:
            translation = block.strip()
        return ExplainResult(translation=translation, breakdown=breakdown)
