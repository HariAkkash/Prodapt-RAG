# Design Document — Agentic RAG over Movie Reviews

## Overview

This project is a small reasoning agent that answers questions over three data sources: unstructured film review text, a structured box office CSV, and the live web. The agent decides which source to consult, retrieves from it, and composes a final answer with citations. It enforces a hard cap of 8 tool calls per question.

---

## Agent Loop

The loop is implemented in `agent/loop.py` as a plain Python `for` loop. There are no framework abstractions — every decision is visible in the code.

**Step-by-step:**

1. A user question is received.
2. The question and a system prompt (defining all three tools) are sent to the Groq LLM.
3. The model responds with a JSON object. Two shapes are possible:
   - `{"action": "tool_call", "tool": "<name>", "input": "<string>"}` — the model wants to call a tool.
   - `{"action": "final_answer", "answer": "<string>"}` — the model has enough information to answer.
4. If it is a tool call, the tool is executed and its result is appended to the message history as a user turn. The loop continues.
5. If it is a final answer, the answer is returned along with a trace of all steps taken.
6. If the loop reaches step 8 without a final answer, a structured refusal is returned immediately. No further LLM call is made.

**Why a `for` loop, not a `while` loop:**
A `for loop` with `range(1, MAX_STEPS + 1)` makes the cap impossible to accidentally bypass. The loop cannot iterate more than `MAX_STEPS` times by construction.

**How infinite loops are prevented:**
- The `for` loop hard-caps iterations at 8.
- On step 8, before the LLM is called again, the code returns a refusal directly.
- Tool errors are caught and returned as `{"error": "..."}` — they do not crash the loop.

---

## Tool Schemas

### `search_docs`

| Field | Value |
|---|---|
| **Name** | `search_docs` |
| **Description** | Use to find qualitative information from film reviews: critic opinions, themes, performances, director style, narrative analysis. Do NOT use for numbers, budgets, or gross revenue. |
| **Input** | Natural language query string |
| **Output** | `{"query": str, "results": [{"text": str, "source": str, "chunk_index": int}]}` |
| **Implementation** | ChromaDB PersistentClient + `all-MiniLM-L6-v2` embeddings. Documents are chunked at 400 words with 80-word overlap. Top-3 chunks returned by cosine similarity. |

### `query_data`

| Field | Value |
|---|---|
| **Name** | `query_data` |
| **Description** | Use to look up structured box office data: worldwide gross, budget, opening weekend, Rotten Tomatoes score, release year, studio. Do NOT use for opinions or qualitative analysis. |
| **Input** | Natural language question about film statistics |
| **Output** | `{"question": str, "result": str, "rows_returned": int, "source": str}` |
| **Implementation** | pandas DataFrame loaded from `boxoffice.csv`. Keyword matching dispatches to specific aggregations (idxmax, nlargest, filters). Falls back to full table if no match. |

### `web_search`

| Field | Value |
|---|---|
| **Name** | `web_search` |
| **Description** | Use to find recent or live information: awards news, current events, anything after 2023. Only use when recency is required — do not use for questions answerable from the documents or CSV. |
| **Input** | Short search query (under 10 words) |
| **Output** | `{"query": str, "results": [{"title": str, "snippet": str, "url": str}]}` |
| **Implementation** | DuckDuckGo via `duckduckgo-search` library. No API key required. Returns top 3 results. |

---

## Tool Routing

Tool selection is driven entirely by the LLM reading the tool descriptions in the system prompt. The system prompt is written to make the boundaries unambiguous:

- `search_docs` owns: opinions, quality, themes, performances, narrative
- `query_data` owns: numbers, grosses, budgets, scores, years, studios
- `web_search` owns: recency, news, anything post-2023

For multi-tool questions, the model calls the first tool, receives the result, and then decides whether a second tool is needed before composing the final answer. This is the standard ReAct (Reason + Act) pattern.

---

## Citation Strategy

The final answer prompt instructs the model to attribute each claim to its source. The trace logs the exact tool, input, and raw output for every step, so citations can be verified against the trace.

---

## Refusal Conditions

The agent returns a refusal (no tool called) when:
- The question requests financial or legal advice
- The question is outside the film domain entirely
- The question asks for harmful or deceptive content

The agent returns a partial answer with a cap notice when:
- 8 tool calls are exhausted without a complete answer (loop-inducing questions)

The agent returns an honest "not in my data" response when:
- A film or time period is not covered by the corpus (handled by the LLM reasoning over empty tool results)
