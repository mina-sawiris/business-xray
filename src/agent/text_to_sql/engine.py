"""Question -> SQL -> result. `llm` is any function that takes a prompt and returns text."""
import re
from typing import Callable

from .executor import execute
from .schema_context import build_context

PROMPT = """You write one PostgreSQL SELECT query. Return only SQL, no explanation.
Use only the tables and columns listed. If the data cannot answer the question, return NO_QUERY.

{context}

Conversation, page and filters:
{history}

Question: {question}
{feedback}"""


def ask(question: str, llm: Callable[[str], str], history: str = "", retries: int = 2) -> dict:
    context = build_context()
    feedback = ""
    for _ in range(retries + 1):
        reply = llm(PROMPT.format(context=context, history=history, question=question, feedback=feedback))
        sql = re.sub(r"^```(?:sql)?|```$", "", reply.strip(), flags=re.IGNORECASE).strip()
        if sql == "NO_QUERY":
            return {"ok": False, "sql": None, "columns": [], "rows": [], "truncated": False,
                    "error": "The available data cannot answer this question"}
        result = execute(sql)
        if result["ok"]:
            return result  # empty rows is a valid answer
        feedback = f"Your previous query:\n{sql}\nfailed with: {result['error']}\nFix it."
    return result
