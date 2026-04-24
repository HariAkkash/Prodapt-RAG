"""
Agentic RAG — Movie Reviews
Usage: python main.py "your question here"
       python main.py --trace "your question here"
       python main.py --eval
"""

import sys
import os
import json
import argparse
from dotenv import load_dotenv

load_dotenv()

if not os.environ.get("GROQ_API_KEY"):
    print("Error: GROQ_API_KEY not set. Copy .env.example to .env and add your key.")
    sys.exit(1)

from agent.loop import run_agent


def print_result(result: dict, show_trace: bool = False):
    print("\n" + "=" * 60)
    print(f"Q: {result['question']}")
    print("=" * 60)
    print(f"\nAnswer:\n{result['answer']}")
    print(f"\nSteps used: {result['steps_used']} / {result['max_steps']}")
    if result.get("cap_reached"):
        print("[WARNING] Hard cap was reached.")
    if show_trace:
        print("\n--- TRACE ---")
        print(result["trace"])
    print("=" * 60 + "\n")


def run_eval():
    eval_path = os.path.join(os.path.dirname(__file__), "eval", "questions.json")
    if not os.path.exists(eval_path):
        print("Eval file not found at eval/questions.json")
        sys.exit(1)

    with open(eval_path) as f:
        questions = json.load(f)

    results = []
    for i, item in enumerate(questions, 1):
        print(f"\nRunning Q{i}/{len(questions)}: {item['question']}")
        result = run_agent(item["question"])
        results.append({
            "id": i,
            "category": item.get("category", ""),
            "question": item["question"],
            "expected_tools": item.get("expected_tools", []),
            "tools_called": [s["tool"] for s in result["steps"]],
            "answer": result["answer"],
            "steps_used": result["steps_used"],
            "cap_reached": result.get("cap_reached", False),
        })
        print(f"  Tools used: {[s['tool'] for s in result['steps']]}")
        print(f"  Steps: {result['steps_used']}")

    # Summary
    print("\n" + "=" * 60)
    print("EVAL SUMMARY")
    print("=" * 60)
    by_category = {}
    for r in results:
        cat = r["category"]
        by_category.setdefault(cat, []).append(r)

    for cat, items in by_category.items():
        print(f"\n{cat} ({len(items)} questions):")
        for item in items:
            cap = " [CAP]" if item["cap_reached"] else ""
            print(f"  Q{item['id']}: tools={item['tools_called']}{cap}")

    out_path = os.path.join(os.path.dirname(__file__), "eval", "results.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nFull results saved to eval/results.json")


def main():
    parser = argparse.ArgumentParser(description="Agentic RAG — Movie Reviews")
    parser.add_argument("question", nargs="?", help="Question to ask the agent")
    parser.add_argument("--trace", action="store_true", help="Show full trace")
    parser.add_argument("--eval", action="store_true", help="Run full evaluation set")
    args = parser.parse_args()

    if args.eval:
        run_eval()
        return

    if not args.question:
        print('Usage: python main.py "your question here"')
        print('       python main.py --trace "your question here"')
        print('       python main.py --eval')
        sys.exit(1)

    result = run_agent(args.question)
    print_result(result, show_trace=args.trace)


if __name__ == "__main__":
    main()
