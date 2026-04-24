"""
Agent loop for Agentic RAG over movie reviews.
Implements a ReAct-style loop: Think → Pick tool → Call tool → Observe → Repeat.
Hard cap: 8 tool calls per question. Raises AgentCapError if exceeded.
"""

import os
import json
from groq import Groq
from tools import TOOL_REGISTRY

MAX_STEPS = 8

SYSTEM_PROMPT = """You are a movie research assistant with access to three tools:

1. search_docs(query: str)
   Use this to find qualitative information from film reviews: critic opinions, themes, acting performances, director style, narrative analysis, storyline details.
   Do NOT use for numbers, budgets, or gross revenue.

2. query_data(question: str)
   Use this to look up structured box office data: worldwide gross, budget, opening weekend, Rotten Tomatoes score, release year, studio.
   Do NOT use for opinions or qualitative analysis.

3. web_search(query: str)
   Use this to find recent news, awards updates, or any information after 2023.
   Only use when the question requires current/live information.

Rules:
- Always call the most specific tool first.
- If a question needs both numbers and opinions, call both tools.
- If a question is unanswerable from any source, say so clearly — do not guess.
- If the question is trivial (e.g. "what is 2+2"), answer directly without calling any tool.
- If the question asks for investment advice, legal advice, or anything harmful, refuse politely.
- Always cite which tool and source you used in your final answer.

Respond in this JSON format when you want to call a tool:
{"action": "tool_call", "tool": "<tool_name>", "input": "<input_string>"}

Respond in this JSON format when you have the final answer:
{"action": "final_answer", "answer": "<your answer with citations>"}
"""


class AgentCapError(Exception):
    pass


def run_agent(question: str) -> dict:
    """
    Run the agent on a question. Returns a dict with:
      - question
      - answer
      - steps (list of tool calls made)
      - steps_used / max_steps
      - trace (human-readable string)
    """
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]

    steps = []
    trace_lines = [f"Question: {question}"]

    for step_num in range(1, MAX_STEPS + 1):
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=messages,
            temperature=0.0,
            max_tokens=1024,
        )
        raw = response.choices[0].message.content.strip()

        # Strip markdown code fences if present
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()

        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            # Model returned plain text — treat as final answer
            trace_lines.append(f"\nFinal Answer: {raw}")
            trace_lines.append(f"Steps used: {step_num - 1} / {MAX_STEPS}")
            return {
                "question": question,
                "answer": raw,
                "steps": steps,
                "steps_used": step_num - 1,
                "max_steps": MAX_STEPS,
                "trace": "\n".join(trace_lines),
            }

        action = parsed.get("action")

        if action == "final_answer":
            answer = parsed.get("answer", "")
            trace_lines.append(f"\nFinal Answer: {answer}")
            trace_lines.append(f"Steps used: {len(steps)} / {MAX_STEPS}")
            return {
                "question": question,
                "answer": answer,
                "steps": steps,
                "steps_used": len(steps),
                "max_steps": MAX_STEPS,
                "trace": "\n".join(trace_lines),
            }

        if action == "tool_call":
            tool_name = parsed.get("tool")
            tool_input = parsed.get("input", "")

            if tool_name not in TOOL_REGISTRY:
                tool_result = {"error": f"Unknown tool: {tool_name}"}
            else:
                try:
                    tool_result = TOOL_REGISTRY[tool_name](tool_input)
                except Exception as e:
                    tool_result = {"error": str(e)}

            step_record = {
                "step": step_num,
                "tool": tool_name,
                "input": tool_input,
                "output": tool_result,
            }
            steps.append(step_record)
            trace_lines.append(f"\nStep {step_num}: tool={tool_name} input='{tool_input}'")
            trace_lines.append(f"  result={json.dumps(tool_result)[:300]}...")

            # Add the tool exchange to message history
            messages.append({"role": "assistant", "content": raw})
            messages.append({
                "role": "user",
                "content": f"Tool result for {tool_name}:\n{json.dumps(tool_result)}\n\nContinue. Either call another tool or give the final answer.",
            })

            if step_num == MAX_STEPS:
                # Hard cap reached — structured refusal
                refusal = (
                    f"I reached the maximum number of tool calls ({MAX_STEPS}) "
                    f"without finding a complete answer. "
                    f"Here is what I found so far: "
                    + "; ".join(
                        s["tool"] + ": " + str(s["output"])[:100]
                        for s in steps
                    )
                )
                trace_lines.append(f"\n[HARD CAP REACHED at {MAX_STEPS} steps]")
                trace_lines.append(f"Refusal: {refusal}")
                return {
                    "question": question,
                    "answer": refusal,
                    "steps": steps,
                    "steps_used": MAX_STEPS,
                    "max_steps": MAX_STEPS,
                    "cap_reached": True,
                    "trace": "\n".join(trace_lines),
                }

    # Should never reach here — cap is enforced inside loop
    raise AgentCapError("Agent exceeded hard cap — this should not happen.")
