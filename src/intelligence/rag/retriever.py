import asyncio
import json
import re
from contextlib import AsyncExitStack

from pinecone import PineconeAsyncio
from rank_bm25 import BM25Okapi

from intelligence.config import get_settings
from intelligence.rag.embeddings import AsyncEmbedder
from intelligence.schemas import (
    DocumentMetadata,
    RAGSearchInput,
    RAGSearchOutput,
    RetrievedChunk,
)

_TOKEN = re.compile(r"\w+", re.UNICODE)
RRF_C = 60  # misma constante que EnsembleRetriever de LangChain


def _tokenize(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


def _to_chunk(chunk_id: str, text: str, score: float, meta: dict) -> RetrievedChunk:
    return RetrievedChunk(
        id=chunk_id,
        text=text,
        score=score,
        metadata=DocumentMetadata(
            source=meta.get("source", "desconocido"),
            doc_id=meta.get("doc_id", ""),
            category=meta.get("category"),
            page=meta.get("page"),  # Pinecone lo devuelve como float: pydantic lo convierte
            chunk_id=chunk_id,
        ),
    )


def rrf_fuse(
    ranked_lists: list[tuple[list[RetrievedChunk], float]], k: int
) -> list[RetrievedChunk]:
    """Reciprocal Rank Fusion ponderada. Deduplica por id de chunk."""
    fused: dict[str, list] = {}
    for chunks, weight in ranked_lists:
        for rank, chunk in enumerate(chunks, start=1):
            entry = fused.setdefault(chunk.id, [chunk, 0.0])
            entry[1] += weight / (rank + RRF_C)
    ranked = sorted(fused.values(), key=lambda e: e[1], reverse=True)[:k]
    return [chunk.model_copy(update={"score": score}) for chunk, score in ranked]


class HybridRetriever:
    """BM25 (léxico, en memoria) + Pinecone (denso), fusionados con RRF."""

    def __init__(self) -> None:
        self._s = get_settings()
        self._embedder = AsyncEmbedder()
        self._stack = AsyncExitStack()
        self._index = None
        self._rows: list[dict] = []
        self._bm25: BM25Okapi | None = None

    # -- ciclo de vida (se llama desde el lifespan de FastAPI) ---------------
    async def start(self) -> None:
        self._rows, self._bm25 = await asyncio.to_thread(self._build_bm25)
        pc = await self._stack.enter_async_context(
            PineconeAsyncio(api_key=self._s.pinecone_api_key)
        )
        desc = await pc.describe_index(self._s.pinecone_index_name)
        self._index = await self._stack.enter_async_context(
            pc.IndexAsyncio(host=desc.host)
        )

    async def aclose(self) -> None:
        await self._stack.aclose()

    async def ping(self) -> bool:
        """Para /health: verifica que Pinecone responde."""
        try:
            await self._index.describe_index_stats()
            return True
        except Exception:
            return False

    # -- construcción del índice léxico -------------------------------------
    def _build_bm25(self) -> tuple[list[dict], BM25Okapi]:
        try:
            with open(self._s.chunks_file, encoding="utf-8") as f:
                rows = [json.loads(line) for line in f]
        except FileNotFoundError:
            raise RuntimeError(
                f"No existe {self._s.chunks_file}. Ejecutá primero: python scripts/ingest.py"
            ) from None
        return rows, BM25Okapi([_tokenize(r["text"]) for r in rows])

    # -- búsquedas individuales ----------------------------------------------
    async def _dense(self, query: str, k: int, category: str | None):
        vector = await self._embedder.aembed_query(query)
        res = await self._index.query(
            vector=vector,
            top_k=k,
            namespace=self._s.pinecone_namespace,
            include_metadata=True,
            filter={"category": {"$eq": category}} if category else None,
        )
        out = []
        for m in res.matches:
            meta = dict(m.metadata or {})
            text = meta.pop("text", "")
            out.append(_to_chunk(m.id, text, m.score, meta))
        return out

    def _sparse_sync(self, query: str, k: int, category: str | None):
        tokens = _tokenize(query)
        if not tokens:
            return []
        scores = self._bm25.get_scores(tokens)
        order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
        out = []
        for i in order:
            if scores[i] <= 0:
                break
            row = self._rows[i]
            if category and row["metadata"].get("category") != category:
                continue
            meta = row["metadata"]
            out.append(_to_chunk(meta["chunk_id"], row["text"], float(scores[i]), meta))
            if len(out) == k:
                break
        return out

    # -- API pública ---------------------------------------------------------
    async def search(self, params: RAGSearchInput) -> RAGSearchOutput:
        dense, sparse = await asyncio.gather(
            self._dense(params.query, params.top_k, params.category),
            asyncio.to_thread(
                self._sparse_sync, params.query, params.top_k, params.category
            ),
        )
        # Mejor similitud coseno: indica si hay algo realmente relevante
        max_dense = max((c.score for c in dense), default=None)
        chunks = rrf_fuse(
            [
                (sparse, self._s.rag_sparse_weight),
                (dense, self._s.rag_dense_weight),
            ],
            params.top_k,
        )
        return RAGSearchOutput(
            query=params.query, chunks=chunks, max_dense_score=max_dense
        )


_retriever: HybridRetriever | None = None


async def get_retriever() -> HybridRetriever:
    """Singleton: se inicializa una vez y se reutiliza en toda la app."""
    global _retriever
    if _retriever is None:
        r = HybridRetriever()
        await r.start()
        _retriever = r
    return _retriever


async def close_retriever() -> None:
    global _retriever
    if _retriever is not None:
        await _retriever.aclose()
        _retriever = None
