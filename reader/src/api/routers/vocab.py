from fastapi import APIRouter, Depends

from src.api.dependencies import get_current_user, get_vocab_service
from src.api.schemas import SourceCreateRequest, SourceRenameRequest, VocabSaveRequest
from src.domain.services import VocabularyService

router = APIRouter(prefix="/api", tags=["vocab"])


@router.post("/vocab/save")
def save_vocab(data: VocabSaveRequest, user: str = Depends(get_current_user),
               svc: VocabularyService = Depends(get_vocab_service)):
    item_id = svc.save(
        user, item_type=data.item_type, term=data.term, lemma=data.lemma,
        sentence=data.context_sentence, status=data.status, translation=data.translation,
        breakdown=data.breakdown, source=data.source, language=data.language,
    )
    return {"status": "ok", "item_id": item_id}


@router.get("/vocab")
def list_vocab(language: str = "es", source: str | None = None, search: str | None = None,
               limit: int = 20, offset: int = 0, user: str = Depends(get_current_user),
               svc: VocabularyService = Depends(get_vocab_service)):
    return svc.list(user, language=language, source=source, search=search, limit=limit, offset=offset)


@router.patch("/vocab/{item_id}/source")
def update_item_source(item_id: int, source: str, user: str = Depends(get_current_user),
                       svc: VocabularyService = Depends(get_vocab_service)):
    svc.update_item_source(user, item_id, source)
    return {"status": "ok"}


@router.patch("/vocab/{item_id}/status")
def update_status(item_id: int, status: str, user: str = Depends(get_current_user),
                  svc: VocabularyService = Depends(get_vocab_service)):
    svc.update_status(user, item_id, status)
    return {"status": "ok"}


@router.delete("/vocab/{item_id}")
def delete_vocab(item_id: int, user: str = Depends(get_current_user),
                 svc: VocabularyService = Depends(get_vocab_service)):
    svc.delete(user, item_id)
    return {"status": "deleted"}


@router.get("/sources")
def get_sources(user: str = Depends(get_current_user),
                svc: VocabularyService = Depends(get_vocab_service)):
    return {"user_id": user, "sources": svc.sources(user)}


@router.get("/sources/details")
def get_sources_details(user: str = Depends(get_current_user),
                        svc: VocabularyService = Depends(get_vocab_service)):
    return {"sources": svc.sources_detailed(user)}


@router.post("/sources")
def create_source(data: SourceCreateRequest, user: str = Depends(get_current_user),
                  svc: VocabularyService = Depends(get_vocab_service)):
    svc.create_source(user, data.name, data.language)
    return {"status": "ok"}


@router.patch("/sources/{name}")
def rename_source(name: str, data: SourceRenameRequest, user: str = Depends(get_current_user),
                  svc: VocabularyService = Depends(get_vocab_service)):
    svc.rename_source(user, name, data.name)
    return {"status": "ok"}


@router.delete("/sources/{name}")
def delete_source(name: str, user: str = Depends(get_current_user),
                  svc: VocabularyService = Depends(get_vocab_service)):
    svc.delete_source(user, name)
    return {"status": "deleted"}
