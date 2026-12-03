import asyncio

from intelligence.rag.retriever import close_retriever, get_retriever
from intelligence.schemas import RAGSearchInput

DENTRO = [
    "¿Qué timeout recomienda requests?",
    "¿Cómo configuro reintentos con backoff?",
    "¿Cómo uso una Session?",
]
FUERA = [
    "¿Cuál es la capital de Francia?",
    "¿Quién ganó el mundial de 2022?",
    "receta de milanesas",
]


async def main() -> None:
    r = await get_retriever()
    for titulo, preguntas in (("DENTRO del corpus", DENTRO), ("FUERA del corpus", FUERA)):
        print(f"\n{titulo}")
        for q in preguntas:
            o = await r.search(RAGSearchInput(query=q))
            print(f"  {o.max_dense_score:.3f}  {q}")
    await close_retriever()


asyncio.run(main())
