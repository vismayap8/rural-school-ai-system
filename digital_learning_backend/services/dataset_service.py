import json
import os
import re
from pathlib import Path
from typing import Any

DEFAULT_DATASET = os.getenv(
    "DATASET_PATH",
    "./data/final_dataset/class6_ai_ready_v2.jsonl"
)


def _flatten_strings(value: Any, prefix: str = "") -> list[tuple[str, str]]:
    found = []
    if isinstance(value, dict):
        for key, item in value.items():
            path = f"{prefix}.{key}".lower() if prefix else str(key).lower()
            found.extend(_flatten_strings(item, path))
    elif isinstance(value, list):
        for item in value:
            found.extend(_flatten_strings(item, prefix))
    elif isinstance(value, str) and value.strip():
        found.append((prefix, value.strip()))
    return found


def _record_text(record: dict) -> str:
    chunk = record.get("chunk_text")
    if isinstance(chunk, str) and chunk.strip():
        return chunk.strip()

    candidates = []
    for key, value in _flatten_strings(record):
        if key.split(".")[-1] in {
            "text", "content", "chunk", "page_content", "body", "text_content"
        }:
            candidates.append(value)

    if candidates:
        return max(candidates, key=len)

    strings = [v for _, v in _flatten_strings(record) if len(v) > 80]
    return max(strings, key=len) if strings else ""


def _tokens(text: str) -> set[str]:
    return {
        x for x in re.findall(
            r"[\w\u0C80-\u0CFF\u0900-\u097F]+", text.lower()
        ) if len(x) > 1
    }


def load_records(path: str = DEFAULT_DATASET) -> list[dict]:
    file_path = Path(path)
    if not file_path.is_absolute():
        file_path = Path(__file__).resolve().parents[1] / file_path
    if not file_path.exists():
        return []

    records = []
    with file_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
                if not isinstance(item, dict):
                    continue
                if str(item.get("chapter", "")).strip().lower() == "not identified":
                    continue
                records.append(item)
            except json.JSONDecodeError:
                continue
    return records


def get_chapters(subject: str, language: str = "English") -> list[str]:
    """Return unique identified chapters for the selected subject and language."""
    subject_key = subject.strip().lower()
    language_key = language.strip().lower()
    chapters = set()

    for record in load_records():
        if str(record.get("subject", "")).strip().lower() != subject_key:
            continue

        record_language = str(record.get("content_language", "")).strip().lower()
        record_medium = str(record.get("medium", "")).strip().lower()

        if language_key and not (
            record_language == language_key
            or language_key in record_medium
            or language_key in record_language
        ):
            continue

        chapter = str(record.get("chapter", "")).strip()
        if chapter and chapter.lower() != "not identified":
            chapters.add(chapter)

    return sorted(chapters, key=str.casefold)


def retrieve_chunks(
    subject: str,
    chapter: str,
    language: str,
    query: str = "",
    limit: int = 8
) -> list[str]:
    records = load_records()
    if not records:
        return []

    subject_key = subject.strip().lower()
    chapter_key = chapter.strip().lower()
    language_key = language.strip().lower()
    query_tokens = _tokens(query)
    scored = []

    for record in records:
        if str(record.get("chapter", "")).strip().lower() == "not identified":
            continue

        if str(record.get("subject", "")).strip().lower() != subject_key:
            continue

        if str(record.get("chapter", "")).strip().lower() != chapter_key:
            continue

        record_language = str(record.get("content_language", "")).strip().lower()
        record_medium = str(record.get("medium", "")).strip().lower()

        if language_key and not (
            record_language == language_key
            or language_key in record_medium
            or language_key in record_language
        ):
            continue

        text = _record_text(record)
        if not text:
            continue

        score = len(query_tokens & _tokens(text))
        scored.append((score, text))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [text for _, text in scored[:limit]]


def dataset_status() -> dict:
    records = load_records()
    return {
        "connected": bool(records),
        "records_loaded": len(records),
        "dataset_path": DEFAULT_DATASET,
    }