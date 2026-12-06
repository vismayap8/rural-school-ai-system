from fastapi import APIRouter
from schemas import LearningRequest
from services.content_service import textbook_content
from services.dataset_service import get_chapters

router = APIRouter(prefix="/textbook", tags=["Textbook"])


@router.get("/chapters")
def list_chapters(subject: str, language: str = "English"):
    return {
        "subject": subject,
        "language": language,
        "chapters": get_chapters(subject, language)
    }


@router.post("/content")
def get_textbook_content(payload: LearningRequest):
    language = payload.language or payload.medium

    content = textbook_content(
        payload.subject,
        payload.chapter,
        language
    )

    return {
        "content": content,
        "language": language,
        "chapter": payload.chapter
    }