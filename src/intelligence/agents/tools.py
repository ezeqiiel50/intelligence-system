import asyncio
import os

import numexpr
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from intelligence.config import get_settings
from intelligence.rag.retriever import get_retriever
from intelligence.schemas import (
    CalculateInput,
    CalculateOutput,
    CleanStr,
    RAGSearchInput,
)

NO_INFO = "SIN INFORMACIÓN EN LA BASE"


# --- RAG ---------------------------------------------------------------------
async def _buscar_conocimiento(
    query: str, top_k: int = 5, category: str | None = None
):
    retriever = await get_retriever()
    out = await retriever.search(
        RAGSearchInput(query=query, top_k=top_k, category=category)
    )

    # Filtro de relevancia: si nada se parece a la consulta, no devolvemos nada
    min_score = get_settings().rag_min_dense_score
    if out.max_dense_score is not None and out.max_dense_score < min_score:
        vacio = out.model_copy(update={"chunks": []})
        return (
            f"{NO_INFO}: ningún documento es relevante para esta consulta.",
            vacio,
        )

    # (contenido para el LLM, artefacto para extraer fuentes sin parsear texto)
    return out.as_context(), out


buscar_conocimiento = StructuredTool.from_function(
    coroutine=_buscar_conocimiento,
    name="buscar_conocimiento",
    description=(
        "Busca en la base de conocimiento interna (documentación indexada) "
        "con búsqueda híbrida. Devuelve fragmentos con su documento de origen."
    ),
    args_schema=RAGSearchInput,
    response_format="content_and_artifact",
)


# --- Analista ----------------------------------------------------------------
async def _calcular(expression: str) -> str:
    try:
        # numexpr es CPU: lo sacamos del event loop
        value = await asyncio.to_thread(numexpr.evaluate, expression)
        out = CalculateOutput(expression=expression, result=float(value))
        return f"{out.expression} = {out.result}"
    except Exception as e:
        return f"Error: {e}"


calculadora = StructuredTool.from_function(
    coroutine=_calcular,
    name="calculadora",
    description="Evalúa una expresión matemática y devuelve su resultado.",
    args_schema=CalculateInput,
)


class SentimentInput(BaseModel):
    texto: CleanStr = Field(min_length=1, max_length=5000)


async def _sentimiento(texto: str) -> str:
    pos = ["sube", "crece", "positivo", "mejora", "récord", "ganancia", "éxito"]
    neg = ["baja", "cae", "negativo", "pérdida", "crisis", "riesgo", "caída"]
    t = texto.lower()
    p, n = sum(w in t for w in pos), sum(w in t for w in neg)
    label = "positivo" if p > n else "negativo" if n > p else "neutro"
    return f"{label} (pos={p}, neg={n})"


sentimiento = StructuredTool.from_function(
    coroutine=_sentimiento,
    name="sentimiento",
    description="Clasifica un texto como positivo, negativo o neutro.",
    args_schema=SentimentInput,
)


# --- Selección de tools del researcher ----------------------------------------
def get_research_tools() -> list:
    tools = [buscar_conocimiento]
    key = get_settings().tavily_api_key
    if key:
        from langchain_tavily import TavilySearch

        os.environ.setdefault("TAVILY_API_KEY", key)
        tools.append(TavilySearch(max_results=4))
    return tools
