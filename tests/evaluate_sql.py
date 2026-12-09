"""Run: python -m tests.evaluate_sql
First checks hand-written SQL runs. Pass your LLM function to evaluate() to score generation."""
from src.agent.text_to_sql import ask
from src.agent.text_to_sql.executor import execute

CASES = [
    ("How many orders are there in total?", "SELECT COUNT(*) FROM orders"),
    ("What is the average review score, rounded to 2 decimals?",
     "SELECT ROUND(AVG(review_score), 2) FROM order_reviews"),
    ("What is the late delivery rate as a percentage with 2 decimals?",
     "SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE delivery_outcome = 'late') / "
     "NULLIF(COUNT(*) FILTER (WHERE delivery_outcome IN ('late','on_time')), 0), 2) FROM order_delivery"),
    ("What is the gross item value?",
     "SELECT SUM(i.price) FROM order_items i JOIN orders o USING (order_id) "
     "WHERE o.order_status NOT IN ('canceled','unavailable')"),
]


def evaluate(llm=None):
    passed = 0
    for question, sql in CASES:
        expected = execute(sql)
        if not expected["ok"]:
            print("REFERENCE FAILED", question, expected["error"])
        elif llm is None:
            print(question, "->", expected["rows"])
        else:
            got = ask(question, llm)
            same = got["ok"] and got["rows"] == expected["rows"]
            passed += same
            print("PASS" if same else "FAIL", question, got["sql"])
    if llm:
        print(f"{passed}/{len(CASES)} passed")


if __name__ == "__main__":
    evaluate()
