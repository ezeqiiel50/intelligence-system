import argparse
import asyncio
import json

from intelligence.rag.retriever import close_retriever, get_retriever
from intelligence.schemas import RAGSearchInput


async def evaluate(golden_path: str, k: int) -> None:
    with open(golden_path, encoding="utf-8") as f:
        golden = json.load(f)
    retriever = await get_retriever()

    recalls, precisions = [], []
    for i, item in enumerate(golden, 1):
        expected = item["documento_id_esperado"]
        out = await retriever.search(RAGSearchInput(query=item["pregunta"], top_k=k))
        ids = [c.metadata.doc_id for c in out.chunks]
        relevant = sum(1 for x in ids if x == expected)
        recalls.append(1.0 if relevant else 0.0)
        precisions.append(relevant / k)
        print(f"{i:<3}{expected:<20}R={recalls[-1]:.2f} P={precisions[-1]:.2f} {ids}")

    n = len(golden)
    print(f"\nRecall@{k}: {sum(recalls) / n:.2f} | Precision@{k}: {sum(precisions) / n:.2f}")
    await close_retriever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--golden", default="data/golden_set.json")
    ap.add_argument("--k", type=int, default=5)
    args = ap.parse_args()
    asyncio.run(evaluate(args.golden, args.k))
