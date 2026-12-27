from fastapi import APIRouter, Depends

from src.api.dependencies import (
    get_analysis_service, get_current_user, get_explain_service, get_translation_service,
)
from src.api.schemas import AnalyzeRequest, ExplainRequest, TranslateRequest
from src.domain.services import AnalysisService, ExplainService, TranslationService

router = APIRouter(prefix="/api", tags=["text"])


@router.post("/analyze")
def analyze(data: AnalyzeRequest, user: str = Depends(get_current_user),
            svc: AnalysisService = Depends(get_analysis_service)):
    return svc.analyze(user, data.text, data.language)


@router.post("/explain")
def explain(data: ExplainRequest, user: str = Depends(get_current_user),
            svc: ExplainService = Depends(get_explain_service)):
    r = svc.explain(user, data.text, data.sentence, data.lemma, data.item_type, data.language)
    return {"translation": r.translation, "breakdown": r.breakdown}


@router.post("/translate")
def translate(data: TranslateRequest, user: str = Depends(get_current_user),
              svc: TranslationService = Depends(get_translation_service)):
    return svc.translate(data.text, data.from_lang, data.to_lang, user)
