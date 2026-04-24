# Agentic RAG — Movie Reviews

A small LLM agent that answers questions over a mixed corpus of movie review documents, structured box office data, and live web search. Built for the CIT AI & Data Science Internship Assignment (Problem 2: Agentic RAG).

## What it does

The agent receives a question, decides which of three tools to call, retrieves information, and composes a grounded answer with citations. It can combine multiple sources when a question requires it, and refuses to answer when it cannot help.

**Corpus:** 10 film reviews (2022–2023) as `.txt` files + a box office CSV with 12 films.

**Tools:**
- `search_docs` — semantic search over review text using ChromaDB + sentence-transformers
- `query_data` — structured queries over the box office CSV using pandas
- `web_search` — live web search via DuckDuckGo (no API key needed)

**LLM:** Groq API (free tier) — `llama-3.1-8b-instant`

**Hard cap:** 8 tool calls per question, enforced in code.

---

## Setup

### 1. Clone and install

```bash
git clone <your-repo-url>
cd agentic_rag
pip install -r requirements.txt
```

### 2. Add your Groq API key

```bash
cp .env.example .env
# Edit .env and paste your key from https://console.groq.com
```

### 3. Index the documents (one-time)

```bash
python scripts/index_docs.py
```

This builds the local ChromaDB vector store from the review files. Takes ~30 seconds on first run. Re-running it wipes and rebuilds cleanly.

---

## Running the agent

```bash
# Ask a single question
python main.py "What did critics say about Oppenheimer?"

# Show the full tool-call trace
python main.py --trace "How did Barbie perform at the box office and what did critics say?"

# Run the full 20-question evaluation set
python main.py --eval
```

---

## Project structure

```
agentic_rag/
├── data/
│   ├── reviews/          # 10 film review .txt files
│   └── boxoffice/        # boxoffice.csv (12 films, 5 columns)
├── tools/
│   ├── search_docs.py    # ChromaDB semantic search
│   ├── query_data.py     # pandas CSV queries
│   └── web_search.py     # DuckDuckGo search
├── agent/
│   └── loop.py           # ReAct agent loop (core logic)
├── eval/
│   ├── questions.json    # 20-question evaluation set
│   └── results.json      # Generated after running --eval
├── scripts/
│   └── index_docs.py     # One-time document indexer
├── main.py               # CLI entry point
├── .env.example
└── requirements.txt
```

---

## Known failure modes

1. **Wrong tool for ambiguous questions.** A question like "How good was Barbie?" sometimes routes to `query_data` (RT score) instead of `search_docs` (critical opinion). The LLM tool descriptions are tuned to reduce this but it still happens on borderline questions.

2. **query_data misses films with partial name matches.** The keyword matching in `query_data` uses simple word overlap. "Spiderverse" won't match "Spider-Man Across the Spider-Verse". Use the full title or key words like "spider" or "verse".

3. **DuckDuckGo rate limits.** Rapid sequential `web_search` calls (e.g. during `--eval`) can trigger a rate limit. If this happens, re-run after 60 seconds.

4. **Groq JSON parsing.** The model occasionally wraps its JSON response in markdown code fences. `loop.py` strips these, but in rare cases the model returns plain prose instead of JSON. The loop falls back to treating that as a final answer.

---

## Disclosure

AI coding assistants (Claude) were used during development. All design decisions, tool schemas, and the agent loop logic were written and are fully understood by the author.
