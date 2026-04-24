"""
Tool: query_data
Purpose: Query the structured box office CSV using natural language translated to pandas.
Run standalone: python tools/query_data.py "highest grossing film"
"""

import os
import json
import sys
import pandas as pd

CSV_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "boxoffice", "boxoffice.csv")

_df = None


def _get_df():
    global _df
    if _df is None:
        _df = pd.read_csv(CSV_PATH)
    return _df


def query_data(question: str) -> dict:
    """
    Use this tool to answer questions about box office performance, budgets,
    gross revenue, Rotten Tomatoes scores, release years, studios, or any
    numerical/structured data about films. Do NOT use this for opinions,
    reviews, director style, or qualitative analysis — use search_docs for those.

    Input: a natural language question about film statistics or structured data
    Output: dict with 'question', 'result' (string or table), 'rows_returned'
    """
    df = _get_df()
    q = question.lower()

    # Highest grossing
    if any(w in q for w in ["highest gross", "most money", "highest earning", "top grossing", "biggest box office"]):
        row = df.loc[df["worldwide_gross_million_usd"].idxmax()]
        return {
            "question": question,
            "result": f"{row['title']} ({row['year']}) — ${row['worldwide_gross_million_usd']}M worldwide gross",
            "rows_returned": 1,
            "source": "boxoffice.csv",
        }

    # Lowest grossing
    if any(w in q for w in ["lowest gross", "least money", "worst box office", "lowest earning"]):
        row = df.loc[df["worldwide_gross_million_usd"].idxmin()]
        return {
            "question": question,
            "result": f"{row['title']} ({row['year']}) — ${row['worldwide_gross_million_usd']}M worldwide gross",
            "rows_returned": 1,
            "source": "boxoffice.csv",
        }

    # Highest RT score
    if any(w in q for w in ["highest rated", "best rotten tomatoes", "best rt", "top rated", "highest rt"]):
        top = df.nlargest(3, "rotten_tomatoes_score")[["title", "year", "rotten_tomatoes_score"]]
        return {
            "question": question,
            "result": top.to_string(index=False),
            "rows_returned": len(top),
            "source": "boxoffice.csv",
        }

    # Budget query
    if any(w in q for w in ["budget", "cost", "expensive", "cheapest"]):
        if any(w in q for w in ["most expensive", "highest budget", "biggest budget"]):
            row = df.loc[df["budget_million_usd"].idxmax()]
        elif any(w in q for w in ["cheapest", "lowest budget", "smallest budget"]):
            row = df.loc[df["budget_million_usd"].idxmin()]
        else:
            # Try to find specific film
            matched = _find_film(df, q)
            if matched is not None:
                return {
                    "question": question,
                    "result": f"{matched['title']} ({matched['year']}) — Budget: ${matched['budget_million_usd']}M",
                    "rows_returned": 1,
                    "source": "boxoffice.csv",
                }
            # Fall back to full budget table
            table = df[["title", "year", "budget_million_usd"]].to_string(index=False)
            return {"question": question, "result": table, "rows_returned": len(df), "source": "boxoffice.csv"}
        return {
            "question": question,
            "result": f"{row['title']} ({row['year']}) — Budget: ${row['budget_million_usd']}M",
            "rows_returned": 1,
            "source": "boxoffice.csv",
        }

    # Compare two films
    if "compare" in q or "vs" in q or "versus" in q:
        table = df[["title", "year", "budget_million_usd", "worldwide_gross_million_usd", "rotten_tomatoes_score"]].to_string(index=False)
        return {"question": question, "result": table, "rows_returned": len(df), "source": "boxoffice.csv"}

    # Specific film lookup
    matched = _find_film(df, q)
    if matched is not None:
        row_dict = matched.to_dict()
        result_lines = [f"{k}: {v}" for k, v in row_dict.items()]
        return {
            "question": question,
            "result": "\n".join(result_lines),
            "rows_returned": 1,
            "source": "boxoffice.csv",
        }

    # A24 / studio filter
    for studio in df["studio"].unique():
        if studio.lower() in q:
            subset = df[df["studio"] == studio][["title", "year", "worldwide_gross_million_usd", "rotten_tomatoes_score"]]
            return {"question": question, "result": subset.to_string(index=False), "rows_returned": len(subset), "source": "boxoffice.csv"}

    # Year filter
    for year in df["year"].unique():
        if str(year) in q:
            subset = df[df["year"] == year][["title", "director", "worldwide_gross_million_usd", "rotten_tomatoes_score"]]
            return {"question": question, "result": subset.to_string(index=False), "rows_returned": len(subset), "source": "boxoffice.csv"}

    # Default: return full table summary
    summary = df[["title", "year", "worldwide_gross_million_usd", "rotten_tomatoes_score", "studio"]].to_string(index=False)
    return {"question": question, "result": summary, "rows_returned": len(df), "source": "boxoffice.csv"}


def _find_film(df, query_lower):
    for _, row in df.iterrows():
        title_words = row["title"].lower().split()
        if any(word in query_lower for word in title_words if len(word) > 3):
            return row
    return None


if __name__ == "__main__":
    question = sys.argv[1] if len(sys.argv) > 1 else "highest grossing film"
    result = query_data(question)
    print(json.dumps(result, indent=2))
