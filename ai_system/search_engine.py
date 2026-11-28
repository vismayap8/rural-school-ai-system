
import json
import re
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer


BASE_FOLDER = Path(__file__).parent.parent
DATABASE_FOLDER = BASE_FOLDER / "ai_system" / "database"

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"

TOP_K = 5
MIN_SCORE = 0.35
SEMANTIC_WEIGHT = 0.70
KEYWORD_WEIGHT = 0.30

# Load the embedding model only when semantic search is required.
model = None


def get_model():
    global model

    if model is None:
        print("Loading textbook search model...")
        model = SentenceTransformer(MODEL_NAME)

    return model


# Cache each class database after its first use.
class_databases = {}


def load_class_database(class_level):
    if class_level not in [6, 7, 8, 9, 10]:
        raise ValueError("Supported classes are 6 to 10.")

    if class_level in class_databases:
        return class_databases[class_level]

    index_file = DATABASE_FOLDER / f"class{class_level}.index"
    chunks_file = DATABASE_FOLDER / f"class{class_level}_chunks.json"

    if not index_file.exists() or not chunks_file.exists():
        raise FileNotFoundError(
            f"Class {class_level} textbook database is not available yet."
        )

    index = faiss.read_index(str(index_file))

    with open(chunks_file, "r", encoding="utf-8") as file:
        chunks = json.load(file)

    if index.ntotal != len(chunks):
        raise ValueError(
            f"Class {class_level}: index and chunks count do not match."
        )

    class_databases[class_level] = {
        "index": index,
        "chunks": chunks
    }

    return class_databases[class_level]


def tokenize(text):
    return re.findall(r"[^\W_]+", text.lower(), flags=re.UNICODE)


def keyword_score(question, content):
    question_words = set(tokenize(question))
    content_words = set(tokenize(content))

    if not question_words:
        return 0.0

    return len(question_words & content_words) / len(question_words)


def is_duplicate(new_text, existing_texts):
    new_words = set(tokenize(new_text))

    if not new_words:
        return True

    for old_text in existing_texts:
        old_words = set(tokenize(old_text))

        if old_words:
            similarity = len(new_words & old_words) / len(
                new_words | old_words
            )

            if similarity >= 0.85:
                return True

    return False


def search_textbook(
    question,
    subject,
    language,
    chapter="All Chapters",
    class_level=6,
    medium=None
):
    if not question or not question.strip():
        return []

    database = load_class_database(class_level)

    index = database["index"]
    chunks = database["chunks"]

    candidate_indices = [
        i for i, chunk in enumerate(chunks)
        if chunk.get("subject") == subject
        and chunk.get("content_language") == language
        and (
            chapter == "All Chapters"
            or chunk.get("chapter") == chapter
        )
        and (
            medium is None
            or chunk.get("medium") == medium
        )
        and not (
            subject == "Kannada"
            and language == "Kannada"
            and chunk.get("medium") == "English Medium"
        )
    ]

    if not candidate_indices:
        return []

    question_embedding = get_model().encode(
        [question],
        convert_to_numpy=True,
        normalize_embeddings=True
    ).astype("float32")

    candidate_vectors = np.vstack([
        index.reconstruct(i) for i in candidate_indices
    ]).astype("float32")

    temporary_index = faiss.IndexFlatIP(
        candidate_vectors.shape[1]
    )

    temporary_index.add(candidate_vectors)

    semantic_scores, positions = temporary_index.search(
        question_embedding,
        len(candidate_indices)
    )

    results = []

    for score, position in zip(
        semantic_scores[0], positions[0]
    ):
        original_index = candidate_indices[position]
        chunk = chunks[original_index]

        lexical_score = keyword_score(
            question,
            chunk.get("chunk_text", "")
        )

        final_score = (
            SEMANTIC_WEIGHT * float(score)
            + KEYWORD_WEIGHT * lexical_score
        )

        if final_score >= MIN_SCORE:
            results.append({
                "score": round(final_score, 3),
                "semantic_score": round(float(score), 3),
                "keyword_score": round(lexical_score, 3),
                "book": chunk.get("book", "Unknown"),
                "subject": chunk.get("subject", "Unknown"),
                "language": chunk.get("content_language", "Unknown"),
                "medium": chunk.get("medium", "Unknown"),
                "chapter": chunk.get("chapter", "Not identified"),
                "page_number": chunk.get("page_number", "Unknown"),
                "text": chunk.get("chunk_text", "")
            })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    unique_results = []
    seen_texts = []

    for result in results:
        if not is_duplicate(result["text"], seen_texts):
            unique_results.append(result)
            seen_texts.append(result["text"])

        if len(unique_results) >= TOP_K:
            break

    return unique_results


def retrieve_full_chapter(
    subject,
    language,
    chapter,
    class_level=6,
    medium=None
):
    """Retrieve all matching textbook passages for a chapter."""

    database = load_class_database(class_level)
    chunks = database["chunks"]

    chapter_chunks = [
        chunk for chunk in chunks
        if chunk.get("subject") == subject
        and chunk.get("content_language") == language
        and chunk.get("chapter") == chapter
        and (
            medium is None
            or chunk.get("medium") == medium
        )
        and not (
            subject == "Kannada"
            and language == "Kannada"
            and chunk.get("medium") == "English Medium"
        )
    ]

    def page_sort_key(chunk):
        page = chunk.get("page_number", 0)

        try:
            return int(page)
        except (ValueError, TypeError):
            return 0

    chapter_chunks.sort(key=page_sort_key)

    results = []
    seen_texts = set()

    for chunk in chapter_chunks:
        text = chunk.get("chunk_text", "").strip()

        if not text or text in seen_texts:
            continue

        seen_texts.add(text)

        results.append({
            "book": chunk.get("book", "Unknown"),
            "subject": chunk.get("subject", "Unknown"),
            "language": chunk.get("content_language", "Unknown"),
            "medium": chunk.get("medium", "Unknown"),
            "chapter": chunk.get("chapter", "Not identified"),
            "page_number": chunk.get("page_number", "Unknown"),
            "text": text
        })

    return results
