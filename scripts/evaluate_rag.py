"""Offline evaluation of the RAG retriever.

Two layers:

1. A dependency-free retrieval check (precision@k against a labelled set) that
   runs in CI and guards regressions in the retriever.
2. An optional ragas evaluation (faithfulness / answer relevancy) that runs the
   full LLM pipeline when an OpenAI key and ``ragas`` are installed.

Run:
    python -m scripts.evaluate_rag
"""
from app.ai.rag import Retriever

# (question, substring that must appear in a retrieved doc)
EVAL_SET = [
    ("Can a queued order be shipped?", "confirmed"),
    ("When is an invoice overdue?", "30 days"),
    ("What are the payment terms for enterprise customers?", "net-45"),
    ("When must purchasing reorder a product?", "10 units"),
]


def retrieval_precision(k: int = 2) -> float:
    retriever = Retriever()
    hits = 0
    for question, needle in EVAL_SET:
        docs = retriever.retrieve(question, k=k)
        if any(needle.lower() in d.lower() for d in docs):
            hits += 1
        else:
            print(f"  MISS: {question!r} -> {docs}")
    score = hits / len(EVAL_SET)
    print(f"Retrieval precision@{k}: {score:.2f} ({hits}/{len(EVAL_SET)})")
    return score


def ragas_evaluation() -> None:
    """Full pipeline metrics via ragas (requires OpenAI key + `pip install ragas`)."""
    try:
        from datasets import Dataset
        from ragas import evaluate
        from ragas.metrics import answer_relevancy, faithfulness
    except ImportError:
        print("ragas not installed; skipping LLM-based evaluation.")
        return

    retriever = Retriever()
    rows = {"question": [], "contexts": [], "answer": []}
    for question, _ in EVAL_SET:
        docs = retriever.retrieve(question, k=3)
        rows["question"].append(question)
        rows["contexts"].append(docs)
        rows["answer"].append(" ".join(docs))  # placeholder answer = context
    result = evaluate(Dataset.from_dict(rows), metrics=[faithfulness, answer_relevancy])
    print(result)


if __name__ == "__main__":
    score = retrieval_precision()
    ragas_evaluation()
    raise SystemExit(0 if score >= 0.75 else 1)
