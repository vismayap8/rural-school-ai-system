
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

from ai_system.search_engine import search_textbook

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

client = genai.Client(api_key=API_KEY) if API_KEY else None


def is_quota_exhausted(error):
    message = str(error).lower()
    keywords = [
        "resource_exhausted",
        "quota exceeded",
        "daily limit",
        "requests per day",
        "free_tier_requests",
        "429"
    ]
    return any(word in message for word in keywords)


def is_temporary_error(error):
    message = str(error).lower()
    keywords = [
        "503", "500", "502", "504",
        "timeout", "timed out", "connection"
    ]
    return any(word in message for word in keywords)


def build_textbook_fallback(results, sources):
    if not results:
        return (
            "I could not find relevant information "
            "in the selected textbook chapter."
        )

    answer = (
        "## Textbook-Based Answer\n\n"
        "Gemini is currently unavailable. "
        "The following information is taken from the "
        "selected textbook passages:\n\n"
    )

    for index, item in enumerate(results, start=1):
        content = item.get("chunk_text", "").strip()

        if not content:
            content = item.get("text", "").strip()

        if not content:
            continue

        page = item.get("page_number", "N/A")

        answer += (
            f"### Textbook Passage {index}\n"
            f"{content}\n\n"
            f"Source page: {page}\n\n"
        )

    answer += (
        "These are retrieved textbook passages, "
        "not an AI-generated explanation."
    )

    return answer


def generate_textbook_answer(
    question,
    subject,
    language,
    chapter="All Chapters",
    class_level=6,
    medium=None
):
    if not question or not question.strip():
        return {
            "success": False,
            "answer": "Please enter a question.",
            "sources": [],
            "generated_by_ai": False,
            "fallback_used": False,
            "ai_provider": "None",
            "status": "empty_question"
        }

    try:
        class_level = int(class_level)
    except (TypeError, ValueError):
        return {
            "success": False,
            "answer": "Invalid class selection.",
            "sources": [],
            "generated_by_ai": False,
            "fallback_used": False,
            "ai_provider": "None",
            "status": "invalid_class"
        }

    if class_level != 6:
        return {
            "success": False,
            "answer": (
                "Currently, only Class 6 textbook content "
                "is supported."
            ),
            "sources": [],
            "generated_by_ai": False,
            "fallback_used": False,
            "ai_provider": "None",
            "status": "unsupported_class"
        }

    try:
        results = search_textbook(
            question=question,
            subject=subject,
            language=language,
            chapter=chapter,
            class_level=class_level,
            medium=medium
        )

        if not results:
            return {
                "success": False,
                "answer": (
                    "I could not find relevant information "
                    "in the selected textbook. Please try "
                    "a question related to the chapter."
                ),
                "sources": [],
                "generated_by_ai": False,
                "fallback_used": False,
                "ai_provider": "Textbook",
                "status": "no_results"
            }

        sources = []

        for item in results:
            sources.append({
                "subject": item.get("subject", subject),
                "chapter": item.get("chapter", chapter),
                "page_number": item.get("page_number", "N/A"),
                "text": item.get(
                    "chunk_text",
                    item.get("text", "")
                )
            })

        context = "\n\n".join(
            item["text"] for item in sources if item["text"]
        )

        fallback_answer = build_textbook_fallback(
            results, sources
        )

        if client is None:
            return {
                "success": True,
                "answer": fallback_answer,
                "sources": sources,
                "generated_by_ai": False,
                "fallback_used": True,
                "ai_provider": "Textbook",
                "status": "textbook_fallback"
            }

        prompt = f"""
You are a helpful teaching assistant for Karnataka
State Board Class 6 teachers.

Answer the teacher's question using ONLY the textbook
content provided below.

Instructions:
- Answer in {language}.
- Explain clearly in simple language.
- Organize the answer using headings and bullet points.
- Do not invent facts beyond the textbook.
- If the textbook does not contain the answer,
  clearly say so.
- Do not include unrelated information.

Subject: {subject}
Chapter: {chapter}
Question: {question}

TEXTBOOK CONTENT:
{context}
"""

        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=MODEL_NAME,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.3
                    )
                )

                answer = response.text

                if answer and answer.strip():
                    return {
                        "success": True,
                        "answer": answer.strip(),
                        "sources": sources,
                        "generated_by_ai": True,
                        "fallback_used": False,
                        "ai_provider": "Gemini",
                        "status": "ai_generated"
                    }

                break

            except Exception as error:
                if is_quota_exhausted(error):
                    print("Gemini quota exhausted.")
                    break

                if is_temporary_error(error) and attempt < 2:
                    print(
                        f"Gemini temporary error. "
                        f"Retrying ({attempt + 1}/2)..."
                    )
                    time.sleep(2)
                    continue

                print("Gemini error:", error)
                break

        return {
            "success": True,
            "answer": fallback_answer,
            "sources": sources,
            "generated_by_ai": False,
            "fallback_used": True,
            "ai_provider": "Textbook",
            "status": "textbook_fallback"
        }

    except Exception as error:
        return {
            "success": False,
            "answer": "Textbook answering failed: " + str(error),
            "sources": [],
            "generated_by_ai": False,
            "fallback_used": True,
            "ai_provider": "Textbook",
            "status": "fallback_error"
        }
