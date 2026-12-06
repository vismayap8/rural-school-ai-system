
import os
import re

from dotenv import load_dotenv
from google import genai
from google.genai import types

from ai_system.answer_generator import generate_textbook_answer
from ai_system.search_engine import search_textbook, retrieve_full_chapter


load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

client = (
    genai.Client(
        api_key=API_KEY,
        http_options=types.HttpOptions(
            timeout=20000,
            retry_options=types.HttpRetryOptions(attempts=1)
        )
    )
    if API_KEY else None
)


LABELS = {
    "english": {
        "notes": "Chapter Notes",
        "intro": "Introduction",
        "content": "Retrieved Textbook Content",
        "points": "Important Points",
        "summary": "Summary",
        "questions": "Practice Questions",
        "answers": "Answer Key",
        "fill": "Fill in the blanks",
        "short": "Short-answer questions",
        "paper": "Question Paper",
        "details": "Examination Details",
        "instructions": "General Instructions",
        "distribution": "Marks Distribution",
        "activities": "Classroom Activities",
        "objective": "Learning Objective",
        "materials": "Materials Required",
        "steps": "Procedure",
        "outcome": "Expected Learning Outcome",
        "source": "Textbook Source",
        "unavailable": (
            "AI service is unavailable. This is a textbook-based "
            "fallback, not an AI-generated response."
        )
    },
    "kannada": {
        "notes": "ಅಧ್ಯಾಯದ ಟಿಪ್ಪಣಿಗಳು",
        "intro": "ಪರಿಚಯ",
        "content": "ಪಠ್ಯಪುಸ್ತಕದ ವಿಷಯ",
        "points": "ಪ್ರಮುಖ ಅಂಶಗಳು",
        "summary": "ಸಾರಾಂಶ",
        "questions": "ಅಭ್ಯಾಸ ಪ್ರಶ್ನೆಗಳು",
        "answers": "ಉತ್ತರಗಳು",
        "fill": "ಖಾಲಿ ಜಾಗ ತುಂಬಿರಿ",
        "short": "ಸಂಕ್ಷಿಪ್ತ ಉತ್ತರದ ಪ್ರಶ್ನೆಗಳು",
        "paper": "ಪ್ರಶ್ನೆ ಪತ್ರಿಕೆ",
        "details": "ಪರೀಕ್ಷೆಯ ವಿವರಗಳು",
        "instructions": "ಸಾಮಾನ್ಯ ಸೂಚನೆಗಳು",
        "distribution": "ಅಂಕಗಳ ಹಂಚಿಕೆ",
        "activities": "ತರಗತಿ ಚಟುವಟಿಕೆಗಳು",
        "objective": "ಕಲಿಕೆಯ ಉದ್ದೇಶ",
        "materials": "ಬೇಕಾಗುವ ಸಾಮಗ್ರಿಗಳು",
        "steps": "ವಿಧಾನ",
        "outcome": "ನಿರೀಕ್ಷಿತ ಕಲಿಕೆಯ ಫಲಿತಾಂಶ",
        "source": "ಪಠ್ಯಪುಸ್ತಕದ ಆಧಾರ",
        "unavailable": (
            "AI ಸೇವೆ ಲಭ್ಯವಿಲ್ಲ. ಇದು ಪಠ್ಯಪುಸ್ತಕ ಆಧಾರಿತ "
            "ಪರ್ಯಾಯ ಉತ್ತರವಾಗಿದೆ."
        )
    },
    "hindi": {
        "notes": "अध्याय के नोट्स",
        "intro": "परिचय",
        "content": "पाठ्यपुस्तक की सामग्री",
        "points": "महत्वपूर्ण बिंदु",
        "summary": "सारांश",
        "questions": "अभ्यास प्रश्न",
        "answers": "उत्तर कुंजी",
        "fill": "रिक्त स्थान भरिए",
        "short": "लघु उत्तरीय प्रश्न",
        "paper": "प्रश्न पत्र",
        "details": "परीक्षा विवरण",
        "instructions": "सामान्य निर्देश",
        "distribution": "अंकों का वितरण",
        "activities": "कक्षा गतिविधियाँ",
        "objective": "सीखने का उद्देश्य",
        "materials": "आवश्यक सामग्री",
        "steps": "प्रक्रिया",
        "outcome": "अपेक्षित सीखने का परिणाम",
        "source": "पाठ्यपुस्तक स्रोत",
        "unavailable": (
            "AI सेवा उपलब्ध नहीं है। यह पाठ्यपुस्तक पर "
            "आधारित वैकल्पिक उत्तर है।"
        )
    }
}


def _labels(language):
    key = str(language).lower().strip()

    if "kannada" in key:
        key = "kannada"
    elif "hindi" in key:
        key = "hindi"
    else:
        key = "english"

    return LABELS[key]


def _retrieve_context(
    subject, language, chapter, class_level, medium, queries
):
    """Retrieve distinct textbook passages."""

    collected = []
    seen = set()

    for query in queries:
        results = search_textbook(
            question=query,
            subject=subject,
            language=language,
            chapter=chapter,
            class_level=class_level,
            medium=medium
        )

        for item in results:
            key = (
                item.get("book"),
                item.get("page_number"),
                item.get("chapter")
            )

            if key in seen:
                continue

            seen.add(key)
            collected.append(item)

    sources = []
    context_parts = []

    for number, item in enumerate(collected[:12], start=1):
        passage = str(
            item.get("text", item.get("chunk_text", ""))
        ).strip()[:1800]

        if not passage:
            continue

        source = {
            "id": number,
            "book": item.get("book"),
            "subject": item.get("subject"),
            "chapter": item.get("chapter"),
            "page_number": item.get("page_number"),
            "language": item.get("language"),
            "medium": item.get("medium"),
            "score": item.get("score"),
            "excerpt": passage
        }

        sources.append(source)

        context_parts.append(
            f"[Source {number}]\n"
            f"Book: {source['book']}\n"
            f"Chapter: {source['chapter']}\n"
            f"Page: {source['page_number']}\n"
            f"Text:\n{passage}"
        )

    return "\n\n".join(context_parts), sources


def _join_ocr_lines(text):
    """
    Join OCR-wrapped lines into readable paragraphs.
    Preserve blank-line paragraph boundaries.
    """

    text = str(text or "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\u00a0", " ")

    raw_paragraphs = re.split(r"\n\s*\n", text)
    paragraphs = []

    for raw_paragraph in raw_paragraphs:
        lines = []

        for line in raw_paragraph.split("\n"):
            line = re.sub(r"\s+", " ", line).strip()

            if not line:
                continue

            if re.fullmatch(
                r"(chapter\s+\d+\.indd|curiosity\s*\|?|\d{1,2}/\d{1,2}/\d{4})",
                line,
                flags=re.IGNORECASE
            ):
                continue

            if lines and lines[-1].endswith("-"):
                lines[-1] = lines[-1][:-1] + line
            else:
                lines.append(line)

        if lines:
            paragraphs.append(" ".join(lines))

    return "\n\n".join(paragraphs)


def _clean_textbook_paragraph(text):
    """Clean common OCR errors and remove non-explanatory fragments."""

    text = str(text or "")
    text = text.replace("\u00a0", " ")
    text = text.replace("\ufffd", " ")

    replacements = [
        (r"\bbasedona\b", "based on a"),
        (r"\bona(?=\s)", "on a"),
        (r"\bwitha\b", "with a"),
        (r"\binthe\b", "in the"),
        (r"\bforthe\b", "for the"),
        (r"\btothe\b", "to the"),
        (r"\bfromthe\b", "from the"),
        (r"\bof the\b", "of the")
    ]

    for pattern, replacement in replacements:
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

    text = re.sub(
        r"\bfig(?:ure)?\.?\s*\d+(?:\.\d+)?\s*[:.)-]?",
        " ",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(
        r"\btable\s*\d+(?:\.\d+)?\s*[:.)-]?",
        " ",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(r"[¢©®™]", " ", text)
    text = re.sub(r"[\u200b-\u200f]", "", text)

    text = re.sub(r"\s+", " ", text).strip()
    text = text.strip("•-–— ")

    if not text:
        return ""

    unwanted_patterns = [
        r"chapter\s+\d+\.indd",
        r"curiosity\s*\|",
        r"\d{1,2}/\d{1,2}/\d{4}",
        r"^fig(?:ure)?\.?\s*\d+",
        r"^table\s+\d+",
        r"^activity\s+\d+",
        r"^fill in the blanks",
        r"^state whether",
        r"^let us enhance",
        r"^let us experiment",
        r"^which of the options",
        r"^column i\b",
        r"^column ii\b",
        r"^more to know\b",
        r"^magnet says\b",
        r"^observe and record\b",
        r"^write your prediction\b",
        r"^record your observations\b",
        r"^discuss with your friends\b",
        r"^answer the following\b",
        r"^match the following\b"
    ]

    lower = text.lower()

    if any(re.search(pattern, lower) for pattern in unwanted_patterns):
        return ""

    letters = sum(char.isalpha() for char in text)
    total = sum(char.isalnum() for char in text)

    if total == 0 or letters / total < 0.65:
        return ""

    if len(text.split()) < 5:
        return ""

    if re.search(r"[@#$%^*_~=<>|]", text):
        return ""

    if re.fullmatch(r"[\d\s.,:/-]+", text):
        return ""

    return text


def _sentences_from_sources(sources):
    """Extract cleaned sentences after joining OCR-wrapped lines."""

    sentences = []

    for source in sources:
        text = _join_ocr_lines(source.get("excerpt", ""))

        parts = re.split(r"(?<=[.!?।])\s+", text)

        for part in parts:
            part = _clean_textbook_paragraph(part)

            if part:
                sentences.append({
                    "text": part,
                    "source": source
                })

    return sentences


def _source_label(source, labels):
    return (
        f"[{labels['source']}: "
        f"{source.get('book')}, "
        f"Page {source.get('page_number')}]"
    )


def _local_notes(sources, language):
    """Create cleaner textbook-based fallback notes."""

    labels = _labels(language)

    chapter = next(
        (
            source.get("chapter")
            for source in sources
            if source.get("chapter")
        ),
        labels["notes"]
    )

    output = [
        f"# {labels['notes']}",
        "",
        f"## {chapter}",
        "",
        f"## {labels['intro']}",
        "These notes are prepared from the selected textbook chapter.",
        "",
        f"## {labels['points']}",
        ""
    ]

    seen = set()
    paragraph_count = 0

    for source in sources:
        excerpt = source.get("excerpt", "")

        if not excerpt:
            continue

        joined_text = _join_ocr_lines(excerpt)

        if not joined_text:
            continue

        joined_text = re.sub(r"\s+", " ", joined_text).strip()
        sentences = re.split(r"(?<=[.!?।])\s+", joined_text)

        clean_sentences = []

        for sentence in sentences:
            clean = _clean_textbook_paragraph(sentence)

            if not clean:
                continue

            key = re.sub(r"\W+", "", clean.lower())

            if not key or key in seen:
                continue

            seen.add(key)
            clean_sentences.append(clean)

        if not clean_sentences:
            continue

        for index in range(0, len(clean_sentences), 2):
            group = clean_sentences[index:index + 2]
            paragraph = " ".join(group).strip()

            if paragraph:
                output.append(paragraph)
                output.append("")
                paragraph_count += 1

        output.append(_source_label(source, labels))
        output.append("")

    if paragraph_count == 0:
        output.append(
            "The retrieved textbook passages could not be "
            "converted into readable notes. Please check the "
            "source textbook."
        )

    output.extend([
        "",
        f"## {labels['summary']}",
        "These notes are based on the readable textbook passages "
        "retrieved for this chapter."
    ])

    return "\n".join(output)


def _word_positions(sentence):
    """Find possible words for textbook-based fill-in-the-blanks."""

    ignored = {
        "this", "that", "with", "from", "have", "were",
        "their", "there", "which", "about", "into",
        "the", "and", "for", "are", "was", "has"
    }

    matches = []

    for match in re.finditer(r"[^\W_]+", sentence, flags=re.UNICODE):
        word = match.group()

        if len(word) >= 4 and not word.isdigit():
            if word.lower() not in ignored:
                matches.append(match)

    return matches


def _make_local_questions(sources, count, language):
    """Create extractive questions from textbook sentences."""

    labels = _labels(language)
    sentences = _sentences_from_sources(sources)

    if not sentences:
        return (
            "Not enough readable textbook sentences were retrieved.",
            []
        )

    questions = []
    answers = []
    used = set()

    for index in range(count):
        item = sentences[index % len(sentences)]
        sentence = item["text"]
        source = item["source"]

        positions = _word_positions(sentence)

        if positions:
            match = positions[index % len(positions)]

            blanked = (
                sentence[:match.start()]
                + "______"
                + sentence[match.end():]
            )

            if blanked in used:
                blanked = sentence

            used.add(blanked)

            questions.append(
                f"{index + 1}. {labels['fill']}: {blanked}"
            )

            answers.append(
                f"{index + 1}. {match.group()} "
                f"{_source_label(source, labels)}"
            )
        else:
            questions.append(f"{index + 1}. {sentence}")

            answers.append(
                f"{index + 1}. {sentence} "
                f"{_source_label(source, labels)}"
            )

    return "\n".join(questions), answers


def _local_question_paper(
    sources, language, question_count, total_marks,
    difficulty, class_level=6
):
    """Create a textbook-based question paper."""

    labels = _labels(language)

    questions, answers = _make_local_questions(
        sources, question_count, language
    )

    question_lines = questions.splitlines()

    total_units = total_marks * 100
    base_units = total_units // question_count
    remainder = total_units % question_count

    question_output = []
    answer_output = []
    distribution = []

    for index in range(question_count):
        units = base_units + (1 if index < remainder else 0)
        marks = units / 100

        question_text = (
            question_lines[index]
            if index < len(question_lines)
            else f"{index + 1}. Refer to the retrieved textbook passages."
        )

        answer_text = (
            answers[index]
            if index < len(answers)
            else "Refer to the corresponding textbook passage."
        )

        question_output.append(
            f"{question_text} ({marks:g} marks)"
        )

        answer_output.append(answer_text)
        distribution.append(marks)

    return "\n".join([
        f"# {labels['paper']}",
        "",
        f"## {labels['details']}",
        f"Class: {class_level}",
        f"Maximum Marks: {total_marks}",
        f"Difficulty requested: {difficulty}",
        "",
        f"## {labels['instructions']}",
        "Answer all questions. Use the selected textbook chapter.",
        "",
        "## Question Paper",
        *question_output,
        "",
        f"## {labels['distribution']}",
        " + ".join(f"{mark:g}" for mark in distribution),
        f" = {sum(distribution):g} marks",
        "",
        f"## {labels['answers']}",
        *answer_output,
        "",
        "Note: This is an extractive fallback paper. "
        "It has not been independently difficulty-calibrated."
    ])


def _local_activities(sources, language):
    """Create classroom activities in the selected language."""

    labels = _labels(language)
    sentences = _sentences_from_sources(sources)

    if not sentences:
        if "kannada" in str(language).lower():
            return "ಚಟುವಟಿಕೆಗಳನ್ನು ರಚಿಸಲು ಸಾಕಷ್ಟು ಪಠ್ಯಪುಸ್ತಕ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ."
        elif "hindi" in str(language).lower():
            return "गतिविधियाँ तैयार करने के लिए पर्याप्त पाठ्यपुस्तक सामग्री उपलब्ध नहीं है।"
        return "Not enough textbook content to suggest activities."

    if "kannada" in str(language).lower():

        activities = [
            (
                "ಪಠ್ಯಪುಸ್ತಕ ಓದು ಮತ್ತು ಚರ್ಚೆ",
                "ಪಾಠದಲ್ಲಿರುವ ವಿಷಯಗಳನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳುವುದು.",
                "ಪಠ್ಯಪುಸ್ತಕ ಮತ್ತು ನೋಟ್ ಪುಸ್ತಕ",
                "ವಿದ್ಯಾರ್ಥಿಗಳು ಪಠ್ಯಪುಸ್ತಕದ ಒಂದು ಭಾಗವನ್ನು ಓದಬೇಕು. ನಂತರ ತಾವು ಅರ್ಥಮಾಡಿಕೊಂಡ ವಿಷಯಗಳನ್ನು ಪರಸ್ಪರ ಚರ್ಚಿಸಬೇಕು.",
                "ವಿದ್ಯಾರ್ಥಿಗಳು ಪಾಠದ ಮುಖ್ಯ ಅಂಶಗಳನ್ನು ಗುರುತಿಸುತ್ತಾರೆ."
            ),
            (
                "ಮುಖ್ಯ ಪದಗಳ ಸಂಗ್ರಹ",
                "ಪಾಠದಲ್ಲಿರುವ ಪ್ರಮುಖ ಪದಗಳನ್ನು ಗುರುತಿಸುವುದು.",
                "ಪಠ್ಯಪುಸ್ತಕ ಮತ್ತು ಕಾಗದ",
                "ವಿದ್ಯಾರ್ಥಿಗಳು ಪಾಠದಲ್ಲಿರುವ ಮುಖ್ಯ ಪದಗಳನ್ನು ಹುಡುಕಿ, ಅವುಗಳ ಅರ್ಥಗಳನ್ನು ತಮ್ಮ ನೋಟ್ ಪುಸ್ತಕದಲ್ಲಿ ಬರೆಯಬೇಕು.",
                "ವಿದ್ಯಾರ್ಥಿಗಳಿಗೆ ಪಾಠದ ಪ್ರಮುಖ ಪದಗಳ ಪರಿಚಯವಾಗುತ್ತದೆ."
            ),
            (
                "ಜೋಡಿಯಾಗಿ ವಿವರಣೆ",
                "ಪಠ್ಯಪುಸ್ತಕದ ವಿಷಯಗಳನ್ನು ಸರಳವಾಗಿ ವಿವರಿಸುವುದು.",
                "ಪಠ್ಯಪುಸ್ತಕ",
                "ವಿದ್ಯಾರ್ಥಿಗಳನ್ನು ಜೋಡಿಗಳಾಗಿ ವಿಂಗಡಿಸಿ. ಪ್ರತಿಯೊಬ್ಬರೂ ಪಾಠದ ಒಂದು ಮುಖ್ಯ ಅಂಶವನ್ನು ತಮ್ಮ ಸಂಗಾತಿಗೆ ವಿವರಿಸಬೇಕು.",
                "ವಿದ್ಯಾರ್ಥಿಗಳು ವಿಷಯವನ್ನು ಸರಳವಾಗಿ ವಿವರಿಸುವ ಕೌಶಲ್ಯ ಬೆಳೆಸಿಕೊಳ್ಳುತ್ತಾರೆ."
            ),
            (
                "ಪರಿಕಲ್ಪನಾ ನಕ್ಷೆ",
                "ಪಾಠದ ಮಾಹಿತಿಯನ್ನು ಕ್ರಮಬದ್ಧವಾಗಿ ಜೋಡಿಸುವುದು.",
                "ಕಾಗದ ಮತ್ತು ಪೆನ್ಸಿಲ್",
                "ಕಾಗದದ ಮಧ್ಯದಲ್ಲಿ ಪಾಠದ ಮುಖ್ಯ ವಿಷಯವನ್ನು ಬರೆದು, ಅದರ ಸುತ್ತಲೂ ಸಂಬಂಧಿಸಿದ ಪ್ರಮುಖ ಅಂಶಗಳನ್ನು ಸಂಪರ್ಕಿಸಿ ನಕ್ಷೆ ರಚಿಸಬೇಕು.",
                "ವಿದ್ಯಾರ್ಥಿಗಳು ವಿಷಯಗಳ ನಡುವಿನ ಸಂಬಂಧವನ್ನು ದೃಶ್ಯ ರೂಪದಲ್ಲಿ ಅರ್ಥಮಾಡಿಕೊಳ್ಳುತ್ತಾರೆ."
            ),
            (
                "ಪಠ್ಯಪುಸ್ತಕದಲ್ಲಿ ಉತ್ತರ ಹುಡುಕಿ",
                "ಪಠ್ಯಪುಸ್ತಕದಿಂದ ಸರಿಯಾದ ಮಾಹಿತಿಯನ್ನು ಹುಡುಕುವುದು.",
                "ಪಠ್ಯಪುಸ್ತಕ",
                "ಶಿಕ್ಷಕರು ಆಯ್ಕೆ ಮಾಡಿದ ಪಾಠದ ಬಗ್ಗೆ ಒಂದು ಪ್ರಶ್ನೆಯನ್ನು ಕೇಳಬೇಕು. ವಿದ್ಯಾರ್ಥಿಗಳು ಪಠ್ಯಪುಸ್ತಕದಲ್ಲಿ ಉತ್ತರವನ್ನು ಹುಡುಕಿ, ಸಂಬಂಧಿಸಿದ ಪುಟ ಸಂಖ್ಯೆಯನ್ನು ತಿಳಿಸಬೇಕು.",
                "ವಿದ್ಯಾರ್ಥಿಗಳು ಪಠ್ಯಪುಸ್ತಕವನ್ನು ಬಳಸಿ ಮಾಹಿತಿಯನ್ನು ಹುಡುಕಲು ಕಲಿಯುತ್ತಾರೆ."
            )
        ]

        closing_note = (
            "ಈ ಚಟುವಟಿಕೆಗಳು ಆಯ್ಕೆ ಮಾಡಿದ ಪಾಠದ ಕಲಿಕೆಗೆ ಸಹಾಯ ಮಾಡುತ್ತವೆ. "
            "ಶಿಕ್ಷಕರು ತರಗತಿಯ ಅಗತ್ಯಕ್ಕೆ ಅನುಗುಣವಾಗಿ ಬದಲಾವಣೆ ಮಾಡಬಹುದು."
        )

    elif "hindi" in str(language).lower():

        activities = [
            (
                "पाठ्यपुस्तक पढ़ना और चर्चा",
                "पाठ की मुख्य बातों को समझना।",
                "पाठ्यपुस्तक और कॉपी",
                "विद्यार्थी पाठ्यपुस्तक का एक भाग पढ़ें और समझी गई बातों पर चर्चा करें।",
                "विद्यार्थी पाठ के मुख्य विचार पहचान सकेंगे।"
            ),
            (
                "महत्वपूर्ण शब्दों का संग्रह",
                "पाठ के नए और महत्वपूर्ण शब्द पहचानना।",
                "पाठ्यपुस्तक और कागज",
                "विद्यार्थी पाठ में दिए गए महत्वपूर्ण शब्द खोजें और उनके अर्थ कॉपी में लिखें।",
                "विद्यार्थियों को पाठ की शब्दावली समझने में मदद मिलेगी।"
            ),
            (
                "जोड़ी में समझाना",
                "पाठ की जानकारी सरल भाषा में समझाना।",
                "पाठ्यपुस्तक",
                "विद्यार्थियों को जोड़ियों में बाँटें। प्रत्येक विद्यार्थी अपने साथी को पाठ का एक मुख्य विचार समझाए।",
                "विद्यार्थी अपने विचार स्पष्ट रूप से समझाना सीखेंगे।"
            ),
            (
                "अवधारणा मानचित्र",
                "पाठ की जानकारी को व्यवस्थित करना।",
                "कागज और पेंसिल",
                "कागज के बीच में पाठ का मुख्य विषय लिखें और उससे संबंधित महत्वपूर्ण विचारों को जोड़कर मानचित्र बनाएँ।",
                "विद्यार्थी विचारों के बीच संबंध समझ सकेंगे।"
            ),
            (
                "पाठ्यपुस्तक में उत्तर खोजें",
                "पाठ्यपुस्तक से सही जानकारी खोजना।",
                "पाठ्यपुस्तक",
                "शिक्षक पाठ से संबंधित एक प्रश्न पूछें। विद्यार्थी पुस्तक में उत्तर और संबंधित पृष्ठ संख्या खोजें।",
                "विद्यार्थी पाठ्यपुस्तक से जानकारी खोजना सीखेंगे।"
            )
        ]

        closing_note = (
            "ये गतिविधियाँ चुने गए पाठ को समझने में सहायता करती हैं। "
            "शिक्षक कक्षा की आवश्यकता के अनुसार इनमें बदलाव कर सकते हैं।"
        )

    else:

        activities = [
            (
                "Textbook Reading and Discussion",
                "Understand the main ideas in the chapter.",
                "Textbook and notebook",
                "Learners read one passage from the textbook and discuss what they understood.",
                "Learners identify the main ideas."
            ),
            (
                "Key Word Collection",
                "Identify important words from the chapter.",
                "Textbook and paper",
                "Learners find important words and write their meanings in their notebooks.",
                "Learners become familiar with chapter vocabulary."
            ),
            (
                "Pair Explanation",
                "Explain textbook ideas in simple language.",
                "Textbook",
                "Divide learners into pairs. Each learner explains one important idea to their partner.",
                "Learners practise explaining concepts."
            ),
            (
                "Concept Map",
                "Organise information from the chapter.",
                "Paper and pencil",
                "Write the main chapter topic in the centre and connect related ideas around it.",
                "Learners organise related information visually."
            ),
            (
                "Find the Textbook Evidence",
                "Locate information in the textbook.",
                "Textbook",
                "Ask a question about the selected chapter. Learners find the answer and the relevant page number.",
                "Learners practise finding information in their textbook."
            )
        ]

        closing_note = (
            "These activities support learning from the selected chapter. "
            "Teachers can adapt them to the classroom."
        )

    output = [f"# {labels['activities']}", ""]

    for index, activity in enumerate(activities, start=1):
        title, objective, materials, steps, outcome = activity

        output.extend([
            f"## {index}. {title}",
            f"**{labels['objective']}:** {objective}",
            f"**{labels['materials']}:** {materials}",
            f"**{labels['steps']}:** {steps}",
            f"**{labels['outcome']}:** {outcome}",
            ""
        ])

    output.append(closing_note)

    return "\n".join(output)


def _local_fallback(
    feature_name,
    sources,
    language,
    question_count=10,
    total_marks=25,
    difficulty="mixed",
    class_level=6
):
    """Select the appropriate local fallback."""

    if feature_name == "Chapter Notes":
        return _local_notes(sources, language)

    if feature_name == "Practice Questions":
        labels = _labels(language)

        questions, answers = _make_local_questions(
            sources, question_count, language
        )

        return "\n".join([
            f"# {labels['questions']}",
            "",
            questions,
            "",
            f"## {labels['answers']}",
            *answers,
            "",
            "Questions are based on retrieved textbook statements. "
            "They are not independently verified comprehension questions."
        ])

    if feature_name == "Question Paper":
        return _local_question_paper(
            sources,
            language,
            question_count,
            total_marks,
            difficulty,
            class_level
        )

    if feature_name == "Classroom Activities":
        return _local_activities(sources, language)

    return "No local fallback is available for this feature."


def _generate_feature(
    feature_name,
    instructions,
    subject,
    language,
    chapter,
    class_level=6,
    medium=None,
    queries=None,
    question_count=10,
    total_marks=25,
    difficulty="mixed",
    full_chapter=False
):
    """Shared textbook-grounded generation for learning features."""

    if not chapter or not subject or not language:
        return {
            "success": False,
            "answer": "Please select a subject, language and chapter.",
            "sources": []
        }

    try:
        if full_chapter:
            print("Retrieving the complete selected chapter...")

            retrieved = retrieve_full_chapter(
                subject=subject,
                language=language,
                chapter=chapter,
                class_level=class_level,
                medium=medium
            )

            sources = []

            for item in retrieved:
                passage = str(
                    item.get("text", item.get("chunk_text", ""))
                ).strip()

                if not passage:
                    continue

                source = dict(item)
                source["excerpt"] = passage
                sources.append(source)

            context_parts = []

            for number, source in enumerate(sources, start=1):
                context_parts.append(
                    f"[Source {number}]\n"
                    f"Book: {source.get('book', 'Textbook')}\n"
                    f"Chapter: {source.get('chapter', chapter)}\n"
                    f"Page: {source.get('page_number', 'Unknown')}\n"
                    f"Text:\n{source['excerpt']}"
                )

            context = "\n\n".join(context_parts)

        else:
            context, sources = _retrieve_context(
                subject=subject,
                language=language,
                chapter=chapter,
                class_level=class_level,
                medium=medium,
                queries=queries or [chapter]
            )

    except Exception as error:
        return {
            "success": False,
            "answer": "Textbook retrieval failed: " + str(error),
            "sources": []
        }

    if not sources:
        return {
            "success": False,
            "answer": "No relevant textbook passages were found.",
            "sources": []
        }

    prompt = f"""
You are an educational AI assistant for the Karnataka
State Board Digital Learning Platform.

CLASS: {class_level}
SUBJECT: {subject}
MEDIUM: {medium or "Not specified"}
CONTENT LANGUAGE: {language}
CHAPTER: {chapter}
FEATURE: {feature_name}

TEXTBOOK PASSAGES:
{context}

TASK:
{instructions}

IMPORTANT RULES:
1. Base educational facts on supplied textbook passages.
2. Do not invent facts.
3. Use language suitable for Class {class_level}.
4. Respond in {language}.
5. Use clear headings and numbering.
6. Include source references such as [Source 1].
7. Acknowledge if passages are insufficient.
"""

    if client is not None:
        try:
            print(f"{feature_name}: Trying Gemini once...")

            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.3,
                    max_output_tokens=3000
                )
            )

            answer = response.text

            if not answer or not answer.strip():
                raise RuntimeError("Gemini returned an empty response.")

            return {
                "success": True,
                "answer": answer,
                "sources": sources,
                "generated_by_ai": True,
                "ai_provider": "Gemini",
                "fallback_used": False,
                "status": "ai_generated"
            }

        except Exception as error:
            print("Gemini unavailable:", str(error))

    try:
        print(f"{feature_name}: Using textbook-based fallback...")

        fallback_answer = _local_fallback(
            feature_name=feature_name,
            sources=sources,
            language=language,
            question_count=question_count,
            total_marks=total_marks,
            difficulty=difficulty,
            class_level=class_level
        )

        return {
            "success": True,
            "answer": fallback_answer,
            "sources": sources,
            "generated_by_ai": False,
            "ai_provider": "Textbook-based fallback",
            "fallback_used": True,
            "status": "textbook_fallback"
        }

    except Exception as error:
        return {
            "success": False,
            "answer": "Textbook fallback failed: " + str(error),
            "sources": sources,
            "generated_by_ai": False,
            "fallback_used": True,
            "status": "fallback_error"
        }


def ask_teaching_assistant(
    question,
    subject,
    language,
    chapter="All Chapters",
    class_level=6,
    medium=None
):
    """Answer a teacher's question using the answer generator."""

    return generate_textbook_answer(
        question=question,
        subject=subject,
        language=language,
        chapter=chapter,
        class_level=class_level,
        medium=medium
    )


def generate_chapter_notes(
    subject, language, chapter, class_level=6, medium=None
):
    """Generate structured notes using the complete selected chapter."""

    return _generate_feature(
        feature_name="Chapter Notes",
        instructions="""
Create clear, concise and well-organized notes for Class 6.

Include:
1. A short introduction.
2. Important concepts and explanations.
3. Important definitions and facts.
4. Textbook examples where available.
5. A short chapter summary.

Use simple language suitable for Class 6.
Avoid repeating the same information.
Do not include unrelated exercises or OCR fragments.
Do not invent facts.
Include textbook page references where possible.
""",
        subject=subject,
        language=language,
        chapter=chapter,
        class_level=class_level,
        medium=medium,
        full_chapter=True
    )


def generate_practice_questions(
    subject,
    language,
    chapter,
    class_level=6,
    medium=None,
    question_count=10
):
    """Generate textbook-based practice questions."""

    question_count = max(1, min(int(question_count), 20))

    return _generate_feature(
        feature_name="Practice Questions",
        instructions=f"""
Generate exactly {question_count} questions.
Include questions supported by the textbook passages.
Provide an answer key and source references.
Respond in {language}.
""",
        subject=subject,
        language=language,
        chapter=chapter,
        class_level=class_level,
        medium=medium,
        question_count=question_count,
        queries=[
            f"{chapter} concepts and important facts",
            f"{chapter} definitions and examples",
            f"{chapter} explanations and key ideas"
        ]
    )


def generate_question_paper(
    subject,
    language,
    chapter,
    class_level=6,
    medium=None,
    question_count=10,
    total_marks=25,
    difficulty="mixed"
):
    """Generate a structured textbook-based question paper."""

    question_count = max(1, min(int(question_count), 30))
    total_marks = max(1, min(int(total_marks), 100))

    return _generate_feature(
        feature_name="Question Paper",
        instructions=f"""
Create a complete question paper with exactly {question_count}
questions and {total_marks} total marks.
Difficulty: {difficulty}
Include examination details, instructions, questions,
marks distribution, complete answer key and marking scheme.
The marks must add up to exactly {total_marks}.
Use only supplied textbook passages.
Respond in {language}.
""",
        subject=subject,
        language=language,
        chapter=chapter,
        class_level=class_level,
        medium=medium,
        question_count=question_count,
        total_marks=total_marks,
        difficulty=difficulty,
        queries=[
            f"{chapter} main concepts",
            f"{chapter} important definitions and facts",
            f"{chapter} examples and explanations",
            f"{chapter} textbook activities and exercises"
        ]
    )


def generate_classroom_activities(
    subject,
    language,
    chapter,
    class_level=6,
    medium=None
):
    """Suggest simple classroom activities based on textbook content."""

    return _generate_feature(
        feature_name="Classroom Activities",
        instructions="""
Suggest five safe, age-appropriate classroom activities.
Include an activity title, learning objective, materials,
preparation, instructions and expected learning outcome.
Prefer affordable activities suitable for rural government schools.
Base educational facts on supplied textbook passages.
Respond in the selected content language.
""",
        subject=subject,
        language=language,
        chapter=chapter,
        class_level=class_level,
        medium=medium,
        queries=[
            f"{chapter} concepts and learning objectives",
            f"{chapter} examples and applications",
            f"{chapter} important facts and explanations"
        ]
    )

