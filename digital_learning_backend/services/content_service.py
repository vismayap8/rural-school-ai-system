from services.dataset_service import retrieve_chunks

KN = {
    "introduction": "ಪರಿಚಯ",
    "concepts": "ಪ್ರಮುಖ ಪರಿಕಲ್ಪನೆಗಳು",
    "definitions": "ವ್ಯಾಖ್ಯಾನಗಳು",
    "examples": "ಉದಾಹರಣೆಗಳು",
    "summary": "ಸಾರಾಂಶ",
    "no_data": "ಈ ಅಧ್ಯಾಯದ ಪಠ್ಯಪುಸ್ತಕದ ಮಾಹಿತಿ ಇನ್ನೂ ಡೇಟಾಸೆಟ್‌ನಲ್ಲಿ ಲಭ್ಯವಿಲ್ಲ.",
    "source_note": "ಇದು ಲಭ್ಯವಿರುವ ಪಠ್ಯಪುಸ್ತಕದ ಭಾಗಗಳ ಆಧಾರದ ಮೇಲೆ ಸಿದ್ಧಪಡಿಸಿದ ಪ್ರಾಥಮಿಕ ವಿಷಯವಾಗಿದೆ.",
    "define": "ಈ ಅಧ್ಯಾಯದ ಒಂದು ಪ್ರಮುಖ ಪದವನ್ನು ವ್ಯಾಖ್ಯಾನಿಸಿ.",
    "points": "ಈ ವಿಷಯದ ಬಗ್ಗೆ ಎರಡು ಪ್ರಮುಖ ಅಂಶಗಳನ್ನು ಬರೆಯಿರಿ.",
    "example_q": "ಈ ಅಧ್ಯಾಯಕ್ಕೆ ಸಂಬಂಧಿಸಿದ ಒಂದು ಉದಾಹರಣೆ ನೀಡಿ.",
    "explain": "ಮುಖ್ಯ ಪರಿಕಲ್ಪನೆಯನ್ನು ನಿಮ್ಮದೇ ಮಾತುಗಳಲ್ಲಿ ವಿವರಿಸಿ.",
    "brief": "ಕೆಳಗಿನ ಪ್ರಶ್ನೆಗೆ ಸಂಕ್ಷಿಪ್ತವಾಗಿ ಉತ್ತರಿಸಿ.",
    "objective": "ಉದ್ದೇಶ",
    "materials": "ಸಾಮಗ್ರಿಗಳು",
    "steps": "ಹಂತಗಳು",
    "outcome": "ನಿರೀಕ್ಷಿತ ಫಲಿತಾಂಶ",
}
EN = {
    "introduction": "Introduction",
    "concepts": "Important Concepts",
    "definitions": "Definitions",
    "examples": "Examples",
    "summary": "Summary",
    "no_data": "Textbook content for this chapter is not available in the dataset yet.",
    "source_note": "This is preliminary content prepared from the available textbook passages.",
    "define": "Define an important term from this chapter.",
    "points": "Write two important points about this topic.",
    "example_q": "Give an example related to this chapter.",
    "explain": "Explain the main concept in your own words.",
    "brief": "Answer the following question briefly.",
    "objective": "Objective",
    "materials": "Materials",
    "steps": "Steps",
    "outcome": "Expected Outcome",
}

def labels(language: str):
    return KN if language.lower() == "kannada" else EN

def textbook_content(subject: str, chapter: str, language: str) -> str:
    chunks = retrieve_chunks(subject, chapter, language, limit=10)
    if not chunks:
        return labels(language)["no_data"]
    return "\n\n".join(chunks)

def make_notes(subject: str, chapter: str, language: str, fmt: str) -> str:
    chunks = retrieve_chunks(subject, chapter, language, limit=8)
    L = labels(language)
    if not chunks:
        return f"{chapter}\n\n{L['no_data']}"
    joined = "\n\n".join(chunks)
    if fmt == "Short Notes":
        joined = joined[:1800]
    elif fmt == "Exam Revision":
        joined = joined[:1200]
    return (
        f"{chapter}\n\n"
        f"1. {L['introduction']}\n{chunks[0]}\n\n"
        f"2. {L['concepts']}\n{joined}\n\n"
        f"3. {L['definitions']}\n{L['source_note']}\n\n"
        f"4. {L['examples']}\n{L['source_note']}\n\n"
        f"5. {L['summary']}\n{chunks[-1]}\n"
    )

def answer_question(subject: str, chapter: str, language: str, question: str) -> str:
    chunks = retrieve_chunks(subject, chapter, language, query=question, limit=4)
    if not chunks:
        return labels(language)["no_data"]
    return "\n\n".join(chunks)

def make_question_paper(subject: str, chapter: str, language: str, count: int, marks: int):
    L = labels(language)
    templates = [L["define"], L["points"], L["example_q"], L["explain"], L["brief"]]
    chunks = retrieve_chunks(subject, chapter, language, limit=5)
    questions = []
    each = max(1, marks // max(1, count))
    for i in range(max(1, min(count, 30))):
        qtext = templates[i % len(templates)]
        if chunks and i == 0:
            qtext = (L["define"] if language.lower() == "kannada" else L["define"]) + f"\n({chapter})"
        questions.append({"question": qtext, "marks": each})
    key = [
        chunks[0] if chunks else L["no_data"]
    ]
    return {"title": f"{chapter}", "questions": questions, "answer_key": key, "source_status": "dataset" if chunks else "dataset_not_connected"}

def make_activity(subject: str, chapter: str, language: str, activity_type: str):
    if language.lower() == "kannada":
        return {
            "title": f"{chapter} - ಗುಂಪು ಚಟುವಟಿಕೆ",
            "objective": f"{chapter} ವಿಷಯವನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳುವುದು",
            "materials": "ಕಾಗದ, ಪೆನ್ಸಿಲ್, ಫಲಕ ಮತ್ತು ಸ್ಥಳೀಯವಾಗಿ ಲಭ್ಯವಿರುವ ವಸ್ತುಗಳು",
            "steps": ["ವಿಷಯವನ್ನು ಪರಿಚಯಿಸಿ.", "ವಿದ್ಯಾರ್ಥಿಗಳನ್ನು ಸಣ್ಣ ಗುಂಪುಗಳಾಗಿ ವಿಂಗಡಿಸಿ.", "ಪ್ರತಿ ಗುಂಪಿಗೆ ಸರಳ ಕಾರ್ಯ ನೀಡಿ.", "ಗುಂಪುಗಳು ತಮ್ಮ ಉತ್ತರಗಳನ್ನು ಹಂಚಿಕೊಳ್ಳಲಿ.", "ಕಲಿತ ಅಂಶಗಳನ್ನು ಸಾರಾಂಶಗೊಳಿಸಿ."],
            "outcome": "ವಿದ್ಯಾರ್ಥಿಗಳು ಭಾಗವಹಿಸಿ ವಿಷಯವನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳುತ್ತಾರೆ."
        }
    return {
        "title": f"{chapter} - Group Activity",
        "objective": f"Help students understand {chapter}.",
        "materials": "Paper, pencils, blackboard and locally available materials.",
        "steps": ["Introduce the topic.", "Divide students into small groups.", "Give each group a simple task.", "Ask groups to share their answers.", "Summarise the learning points."],
        "outcome": "Students participate and understand the topic."
    }
