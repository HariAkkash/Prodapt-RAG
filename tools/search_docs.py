"""
Tool: search_docs
Purpose: Semantic search over movie review text files using ChromaDB + sentence-transformers.
Run standalone: python tools/search_docs.py "your query here"
"""

import os
import glob
import json
import chromadb
from sentence_transformers import SentenceTransformer

REVIEWS_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "reviews")
CHROMA_DIR = os.path.join(os.path.dirname(__file__), "..", ".chroma_db")
COLLECTION_NAME = "movie_reviews"

_client = None
_collection = None
_model = None


def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def _get_collection():
    global _client, _collection
    if _collection is not None:
        return _collection

    _client = chromadb.PersistentClient(path=CHROMA_DIR)

    existing = [c.name for c in _client.list_collections()]
    if COLLECTION_NAME in existing:
        _collection = _client.get_collection(COLLECTION_NAME)
        return _collection

    _collection = _client.create_collection(COLLECTION_NAME)
    _index_documents()
    return _collection


def _chunk_text(text, chunk_size=400, overlap=80):
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i : i + chunk_size])
        chunks.append(chunk)
        i += chunk_size - overlap
    return chunks


def _index_documents():
    model = _get_model()
    review_files = glob.glob(os.path.join(REVIEWS_DIR, "*.txt"))

    all_chunks, all_ids, all_metas = [], [], []
    for filepath in review_files:
        filename = os.path.basename(filepath)
        with open(filepath, "r") as f:
            text = f.read()
        chunks = _chunk_text(text)
        for idx, chunk in enumerate(chunks):
            all_chunks.append(chunk)
            all_ids.append(f"{filename}_chunk{idx}")
            all_metas.append({"source": filename, "chunk_index": idx})

    embeddings = model.encode(all_chunks).tolist()
    _collection.add(documents=all_chunks, embeddings=embeddings, ids=all_ids, metadatas=all_metas)


def search_docs(query: str, top_k: int = 3) -> dict:
    """
    Use this tool to search the movie review documents for information about
    film quality, critic opinions, director style, acting performances, themes,
    narrative analysis, or any qualitative/textual information about a film.
    Do NOT use this for box office numbers, budgets, or gross figures — use
    query_data for those.

    Input: a natural language query string
    Output: dict with 'results' list of {text, source, chunk_index} and 'query'
    """
    collection = _get_collection()
    model = _get_model()

    query_embedding = model.encode([query]).tolist()
    results = collection.query(query_embeddings=query_embedding, n_results=top_k)

    output = []
    for i in range(len(results["documents"][0])):
        output.append({
            "text": results["documents"][0][i],
            "source": results["metadatas"][0][i]["source"],
            "chunk_index": results["metadatas"][0][i]["chunk_index"],
        })

    return {"query": query, "results": output}


if __name__ == "__main__":
    import sys
    query = sys.argv[1] if len(sys.argv) > 1 else "best performance by an actor"
    result = search_docs(query)
    print(json.dumps(result, indent=2))
