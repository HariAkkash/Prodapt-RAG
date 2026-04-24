"""
ui.py — Streamlit web UI for Agentic RAG
Run: streamlit run ui.py
"""

import os
import sys
import json
import time
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

if not os.environ.get("GROQ_API_KEY"):
    st.error("GROQ_API_KEY not set. Copy .env.example to .env and add your key.")
    st.stop()

from agent.loop import run_agent

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="CineRAG",
    page_icon="🎬",
    layout="centered",
)

# ── Styles ───────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Mono:wght@400;500&family=DM+Sans:wght@300;400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.main > div { padding-top: 2rem; }

.brand {
    font-family: 'DM Serif Display', serif;
    font-size: 2.6rem;
    letter-spacing: -0.5px;
    color: #f0ece3;
    margin: 0;
    line-height: 1;
}
.brand span { color: #e8613a; }
.tagline {
    font-family: 'DM Sans', sans-serif;
    font-size: 0.85rem;
    font-weight: 300;
    color: #888;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    margin-top: 6px;
}
.header-wrap {
    border-bottom: 1px solid #2a2a2a;
    padding-bottom: 1.4rem;
    margin-bottom: 2rem;
}

/* answer card */
.answer-card {
    background: #161616;
    border: 1px solid #2c2c2c;
    border-left: 3px solid #e8613a;
    border-radius: 8px;
    padding: 1.2rem 1.4rem;
    margin-top: 1rem;
    font-size: 0.97rem;
    line-height: 1.75;
    color: #d4d0c8;
}

/* step trace */
.step-row {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 8px 0;
    border-bottom: 1px solid #222;
    font-family: 'DM Mono', monospace;
    font-size: 0.78rem;
    color: #777;
}
.step-row:last-child { border-bottom: none; }
.step-badge {
    background: #1f1f1f;
    border: 1px solid #333;
    border-radius: 4px;
    padding: 1px 7px;
    font-size: 0.72rem;
    color: #e8613a;
    white-space: nowrap;
    margin-top: 1px;
}
.tool-name {
    color: #7eb8f7;
    font-weight: 500;
}
.step-input { color: #aaa; }

.meta-row {
    display: flex;
    gap: 12px;
    margin-top: 0.8rem;
    font-size: 0.78rem;
    color: #555;
    font-family: 'DM Mono', monospace;
}
.meta-pill {
    background: #1a1a1a;
    border: 1px solid #2a2a2a;
    border-radius: 20px;
    padding: 2px 10px;
}
.cap-warn {
    background: #2a1a10;
    border: 1px solid #5a2a10;
    color: #e8613a;
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 0.82rem;
    margin-top: 8px;
}

/* suggestion chips */
.chip-row { display: flex; flex-wrap: wrap; gap: 8px; margin: 1rem 0 1.5rem; }
.chip {
    background: #161616;
    border: 1px solid #2e2e2e;
    border-radius: 20px;
    padding: 5px 14px;
    font-size: 0.8rem;
    color: #999;
    cursor: pointer;
    transition: all 0.15s;
}
.chip:hover { border-color: #e8613a; color: #e8613a; }

/* input override */
div[data-testid="stTextInput"] input {
    background: #111 !important;
    border: 1px solid #2e2e2e !important;
    border-radius: 8px !important;
    color: #f0ece3 !important;
    font-family: 'DM Sans', sans-serif !important;
    font-size: 0.95rem !important;
    padding: 0.6rem 1rem !important;
}
div[data-testid="stTextInput"] input:focus {
    border-color: #e8613a !important;
    box-shadow: 0 0 0 2px rgba(232,97,58,0.12) !important;
}

/* button */
.stButton > button {
    background: #e8613a !important;
    color: #fff !important;
    border: none !important;
    border-radius: 8px !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 500 !important;
    padding: 0.5rem 1.6rem !important;
    font-size: 0.9rem !important;
    transition: opacity 0.15s !important;
}
.stButton > button:hover { opacity: 0.88 !important; }

/* expander */
.streamlit-expanderHeader {
    font-family: 'DM Mono', monospace !important;
    font-size: 0.8rem !important;
    color: #555 !important;
}

/* history items */
.hist-item {
    padding: 10px 14px;
    background: #111;
    border: 1px solid #222;
    border-radius: 6px;
    margin-bottom: 8px;
    cursor: pointer;
    font-size: 0.85rem;
    color: #888;
    transition: border-color 0.15s;
}
.hist-item:hover { border-color: #444; color: #ccc; }
.hist-q { color: #ccc; font-size: 0.85rem; margin-bottom: 3px; }
.hist-steps { font-family: 'DM Mono', monospace; font-size: 0.72rem; color: #555; }

section[data-testid="stSidebar"] { background: #0d0d0d; }
</style>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────────
if "history" not in st.session_state:
    st.session_state.history = []
if "pending_question" not in st.session_state:
    st.session_state.pending_question = ""

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🎬 CineRAG")
    st.markdown("<div style='font-size:0.78rem;color:#555;margin-bottom:1.2rem'>Agentic RAG · Movie corpus</div>", unsafe_allow_html=True)

    st.markdown("<div style='font-size:0.75rem;color:#555;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:8px'>Data sources</div>", unsafe_allow_html=True)
    st.markdown("""
<div style='font-size:0.82rem;color:#777;line-height:1.8'>
📄 10 film reviews (.txt)<br>
📊 boxoffice.csv (12 films)<br>
🌐 Live web (DuckDuckGo)
</div>
""", unsafe_allow_html=True)

    st.divider()

    st.markdown("<div style='font-size:0.75rem;color:#555;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:8px'>Model</div>", unsafe_allow_html=True)
    st.markdown("<div style='font-family:monospace;font-size:0.8rem;color:#7eb8f7'>llama-3.1-8b-instant</div>", unsafe_allow_html=True)
    st.markdown("<div style='font-size:0.78rem;color:#555;margin-top:4px'>via Groq API · free tier</div>", unsafe_allow_html=True)

    st.divider()

    if st.session_state.history:
        st.markdown("<div style='font-size:0.75rem;color:#555;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:8px'>Recent</div>", unsafe_allow_html=True)
        for item in reversed(st.session_state.history[-5:]):
            st.markdown(f"""
<div class='hist-item'>
  <div class='hist-q'>{item['question'][:60]}{'…' if len(item['question'])>60 else ''}</div>
  <div class='hist-steps'>{item['steps_used']} step{'s' if item['steps_used']!=1 else ''} · {', '.join(set(s['tool'] for s in item['steps'])) or 'no tools'}</div>
</div>""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class='header-wrap'>
  <div class='brand'>Cine<span>RAG</span></div>
  <div class='tagline'>Agentic retrieval over movie reviews &amp; box office data</div>
</div>
""", unsafe_allow_html=True)

# ── Suggestion chips ──────────────────────────────────────────────────────────
SUGGESTIONS = [
    "What did critics say about Oppenheimer?",
    "Highest grossing film in the dataset?",
    "Compare Barbie and Oppenheimer budgets",
    "Recent awards news for Spider-Verse?",
    "What themes does Poor Things explore?",
]

st.markdown("<div style='font-size:0.78rem;color:#555;margin-bottom:6px'>Try asking</div>", unsafe_allow_html=True)
cols = st.columns(len(SUGGESTIONS))
for i, (col, q) in enumerate(zip(cols, SUGGESTIONS)):
    with col:
        if st.button(q[:28]+"…" if len(q)>28 else q, key=f"chip_{i}"):
            st.session_state.pending_question = q

# ── Input ─────────────────────────────────────────────────────────────────────
question_input = st.text_input(
    "Ask a question",
    value=st.session_state.pending_question,
    placeholder="e.g. What was Top Gun Maverick's worldwide gross?",
    label_visibility="collapsed",
    key="question_input",
)

col_ask, col_clear = st.columns([1, 5])
with col_ask:
    ask = st.button("Ask", use_container_width=True)
with col_clear:
    if st.button("Clear history", use_container_width=False):
        st.session_state.history = []
        st.rerun()

# ── Run agent ─────────────────────────────────────────────────────────────────
question = question_input.strip()
if ask and question:
    st.session_state.pending_question = ""

    with st.spinner("Thinking…"):
        t0 = time.time()
        try:
            result = run_agent(question)
            elapsed = time.time() - t0
            result["elapsed"] = round(elapsed, 2)
            st.session_state.history.append(result)
        except Exception as e:
            st.error(f"Agent error: {e}")
            st.stop()

# ── Display latest result ─────────────────────────────────────────────────────
if st.session_state.history:
    result = st.session_state.history[-1]

    st.markdown(f"<div class='answer-card'>{result['answer']}</div>", unsafe_allow_html=True)

    # Meta row
    tools_used = list(set(s["tool"] for s in result["steps"])) if result["steps"] else []
    tools_str = " · ".join(tools_used) if tools_used else "no tools"
    elapsed_str = f"{result.get('elapsed','?')}s"
    cap_str = " · ⚠ cap reached" if result.get("cap_reached") else ""

    st.markdown(f"""
<div class='meta-row'>
  <span class='meta-pill'>⚡ {elapsed_str}</span>
  <span class='meta-pill'>🔧 {tools_str}</span>
  <span class='meta-pill'>↩ {result['steps_used']} / {result['max_steps']} steps{cap_str}</span>
</div>
""", unsafe_allow_html=True)

    if result.get("cap_reached"):
        st.markdown("<div class='cap-warn'>⚠ Hard cap reached at 8 steps. Partial answer returned.</div>", unsafe_allow_html=True)

    # Trace expander
    if result["steps"]:
        with st.expander(f"Trace — {result['steps_used']} tool call{'s' if result['steps_used']!=1 else ''}"):
            for step in result["steps"]:
                output_preview = json.dumps(step["output"])[:180] + ("…" if len(json.dumps(step["output"])) > 180 else "")
                st.markdown(f"""
<div class='step-row'>
  <span class='step-badge'>step {step['step']}</span>
  <div>
    <span class='tool-name'>{step['tool']}</span>
    <span class='step-input'> ← "{step['input']}"</span><br>
    <span style='color:#555'>{output_preview}</span>
  </div>
</div>""", unsafe_allow_html=True)

# ── Empty state ───────────────────────────────────────────────────────────────
else:
    st.markdown("""
<div style='text-align:center;padding:3rem 0;color:#333'>
  <div style='font-size:2.5rem;margin-bottom:0.5rem'>🎬</div>
  <div style='font-size:0.9rem'>Ask anything about the film corpus</div>
</div>
""", unsafe_allow_html=True)
