from fastapi import APIRouter
from schemas import LearningRequest
from services.content_service import (
    make_notes, answer_question, make_question_paper, make_activity
)

router = APIRouter(prefix="/ai", tags=["Learning Features"])

@router.post("/notes")
def notes(payload: LearningRequest):
    language = payload.language or payload.medium
    result = make_notes(payload.subject, payload.chapter, language, payload.format or "Detailed")
    return {"notes": result, "language": language}

@router.post("/explain")
def explain(payload: LearningRequest):
    language = payload.language or payload.medium
    answer = answer_question(payload.subject, payload.chapter, language, payload.question or "")
    return {"answer": answer, "language": language}

@router.post("/question-paper")
def question_paper(payload: LearningRequest):
    language = payload.language or payload.medium
    result = make_question_paper(
        payload.subject, payload.chapter, language,
        payload.number_of_questions or 5, payload.total_marks or 20
    )
    return result

@router.post("/teaching-feedback")
def teaching_feedback(payload: LearningRequest):
    language = payload.language or payload.medium
    explanation = (payload.explanation or "").strip()
    word_count = len(explanation.split())
    if language.lower() == "kannada":
        feedback = (
            f"ಬೋಧನಾ ಪ್ರತಿಕ್ರಿಯೆ\n\n"
            f"• ನಿಮ್ಮ ವಿವರಣೆಯಲ್ಲಿ {word_count} ಪದಗಳಿವೆ.\n"
            f"• ಸರಳ ವಾಕ್ಯಗಳನ್ನು ಬಳಸಿ.\n"
            f"• ದೈನಂದಿನ ಜೀವನದ ಉದಾಹರಣೆ ನೀಡಿ.\n"
            f"• ವಿದ್ಯಾರ್ಥಿಗಳಿಗೆ ಪ್ರಶ್ನೆಗಳನ್ನು ಕೇಳಿ.\n"
            f"• ಕೊನೆಯಲ್ಲಿ ಮುಖ್ಯ ವಿಷಯವನ್ನು ಸಾರಾಂಶಗೊಳಿಸಿ.\n\n"
            f"ಇದು ಪ್ರಾಥಮಿಕ ನಿಯಮಾಧಾರಿತ ಪ್ರತಿಕ್ರಿಯೆ; AI ಮೌಲ್ಯಮಾಪನವಲ್ಲ."
        )
    else:
        feedback = (
            f"Teaching Feedback\n\n"
            f"• Your explanation has {word_count} words.\n"
            f"• Use simple sentences.\n"
            f"• Give a daily-life example.\n"
            f"• Ask students questions.\n"
            f"• Summarise the main concept at the end.\n\n"
            f"This is basic rule-based feedback, not AI evaluation."
        )
    return {"feedback": feedback, "word_count": word_count}

@router.post("/classroom-activity")
def classroom_activity(payload: LearningRequest):
    language = payload.language or payload.medium
    return make_activity(payload.subject, payload.chapter, language, payload.activity_type or "Any")
