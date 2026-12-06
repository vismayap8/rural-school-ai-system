
import json
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

BASE_FOLDER = Path(__file__).parent.parent
DATASET_FILE = BASE_FOLDER / "final_dataset" / "class6_ai_ready_v2.jsonl"
DATABASE_FOLDER = BASE_FOLDER / "ai_system" / "database"

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"


def load_dataset():
    chunks = []

    with open(DATASET_FILE, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                chunks.append(json.loads(line))

    return chunks


def build_search_index():
    DATABASE_FOLDER.mkdir(parents=True, exist_ok=True)

    print("Loading textbook dataset...")
    chunks = load_dataset()
    print("Total chunks:", len(chunks))

    print("\nLoading multilingual AI model...")
    model = SentenceTransformer(MODEL_NAME)

    texts = [chunk["chunk_text"] for chunk in chunks]

    print("\nCreating embeddings...")
    embeddings = model.encode(
        texts,
        batch_size=32,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    embeddings = np.asarray(embeddings, dtype="float32")

    print("\nBuilding FAISS search index...")
    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)

    faiss.write_index(
        index,
        str(DATABASE_FOLDER / "class6.index")
    )

    with open(
        DATABASE_FOLDER / "class6_chunks.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(chunks, file, ensure_ascii=False, indent=2)

    print("\nAI SEARCH INDEX CREATED SUCCESSFULLY!")
    print("Total indexed chunks:", index.ntotal)
    print("Saved in:", DATABASE_FOLDER)


if __name__ == "__main__":
    build_search_index()
