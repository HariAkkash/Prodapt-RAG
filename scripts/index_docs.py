"""
scripts/index_docs.py
Run this once before using the agent to build the ChromaDB vector store.
Usage: python scripts/index_docs.py
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import glob
import chromadb
from sentence_transformers import SentenceTransformer

REVIEWS_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "reviews")
CHROMA_DIR  = os.path.join(os.path.dirname(__file__), "..", ".chroma_db")
COLLECTION  = "movie_reviews"


def chunk_text(text, chunk_size=400, overlap=80):
    words = text.split()
    chunks, i = [], 0
    while i < len(words):
        chunks.append(" ".join(words[i : i + chunk_size]))
        i += chunk_size - overlap
    return chunks


def main():
    print("Loading embedding model (all-MiniLM-L6-v2)...")
    model = SentenceTransformer("all-MiniLM-L6-v2")

    client = chromadb.PersistentClient(path=CHROMA_DIR)

    # Wipe and recreate so re-runs are idempotent
    existing = [c.name for c in client.list_collections()]
    if COLLECTION in existing:
        client.delete_collection(COLLECTION)
        print(f"Deleted existing collection '{COLLECTION}'")

    collection = client.create_collection(COLLECTION)
    print(f"Created collection '{COLLECTION}'")

    review_files = glob.glob(os.path.join(REVIEWS_DIR, "*.txt"))
    if not review_files:
        print(f"No .txt files found in {REVIEWS_DIR}")
        sys.exit(1)

    all_chunks, all_ids, all_metas = [], [], []
    for filepath in review_files:
        filename = os.path.basename(filepath)
        with open(filepath, encoding="utf-8") as f:
            text = f.read()
        chunks = chunk_text(text)
        for idx, chunk in enumerate(chunks):
            all_chunks.append(chunk)
            all_ids.append(f"{filename}_chunk{idx}")
            all_metas.append({"source": filename, "chunk_index": idx})
        print(f"  Indexed {filename} → {len(chunks)} chunks")

    print(f"\nEmbedding {len(all_chunks)} chunks...")
    embeddings = model.encode(all_chunks, show_progress_bar=True).tolist()

    collection.add(
        documents=all_chunks,
        embeddings=embeddings,
        ids=all_ids,
        metadatas=all_metas,
    )
    print(f"\nDone. {len(all_chunks)} chunks stored in {CHROMA_DIR}")

    # Quick sanity check
    print("\nSanity check — querying 'best acting performance':")
    q_emb = model.encode(["best acting performance"]).tolist()
    results = collection.query(query_embeddings=q_emb, n_results=3)
    for i, (doc, meta) in enumerate(zip(results["documents"][0], results["metadatas"][0])):
        print(f"  [{i+1}] {meta['source']} chunk {meta['chunk_index']}: {doc[:120]}...")


if __name__ == "__main__":
    main()
