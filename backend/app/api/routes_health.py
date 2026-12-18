from fastapi import APIRouter

from ..nlp.pipeline import get_nlp
from ..services.context import engine
from ..services.speech import speech_service
from inference import predict_answer

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health():
    meta = predict_answer.model_metadata()
    return {"status": "ok", "model_loaded": predict_answer.is_model_loaded(), "model": meta.get("model_name"), "test_macro_f1": (meta.get("test_metrics") or {}).get("macro_f1"),
            "spacy_model": get_nlp().model_name, "questions": len(engine.by_id), "speech": {"library_installed": speech_service.library_available(), "model_cached": speech_service.model_cached()}}
