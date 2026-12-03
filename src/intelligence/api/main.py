import json
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse

from intelligence.agents.graph import initial_state
from intelligence.agents.runtime import open_graph, thread_config
from intelligence.config import get_settings
from intelligence.llm import text_of
from intelligence.observability import setup_observability, shutdown_observability
from intelligence.rag.retriever import get_retriever
from intelligence.schemas import (
    ChatRequest,
    ChatResponse,
    HealthResponse,
    Source,
    StreamEvent,
)

logger = logging.getLogger("intelligence.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_observability()  # antes de crear el grafo, para instrumentar todo
    async with open_graph() as graph:
        await get_retriever()  # falla rápido si Pinecone o chunks.jsonl no andan
        app.state.graph = graph
        yield
    shutdown_observability()


app = FastAPI(
    title="Intelligence System",
    description="RAG + agentes con Supervisor (LangGraph), con checkpointer persistente.",
    version="0.1.0",
    lifespan=lifespan,
)


def get_graph(request: Request):
    return request.app.state.graph


def _agents_used(contributions: list[dict]) -> list[str]:
    """Agentes que participaron en el turno, sin repetidos y en orden."""
    seen: list[str] = []
    for c in contributions or []:
        name = c.get("agent")
        if name in ("researcher", "analyst") and name not in seen:
            seen.append(name)
    return seen


@app.post("/chat", response_model=ChatResponse, tags=["chat"])
async def chat(req: ChatRequest, graph=Depends(get_graph)) -> ChatResponse:
    try:
        out = await graph.ainvoke(
            initial_state(req.message), thread_config(req.thread_id)
        )
    except Exception:
        logger.exception("Error ejecutando el grafo (thread=%s)", req.thread_id)
        raise HTTPException(
            status_code=503,
            detail="No se pudo completar la consulta. Reintentá en unos segundos.",
        ) from None

    return ChatResponse(
        thread_id=req.thread_id,
        answer=out.get("final_answer", ""),
        sources=[Source(**s) for s in out.get("sources", [])],
        agents_used=_agents_used(out.get("contributions", [])),
    )


def _sse(event: StreamEvent) -> str:
    return f"data: {event.model_dump_json()}\n\n"


async def _stream(graph, req: ChatRequest) -> AsyncIterator[str]:
    tid = req.thread_id
    try:
        async for mode, chunk in graph.astream(
            initial_state(req.message),
            thread_config(tid),
            stream_mode=["updates", "messages"],
        ):
            if mode == "messages":
                msg, meta = chunk
                # solo los tokens de la respuesta final (no los del supervisor, etc.)
                if meta.get("langgraph_node") == "synthesizer":
                    text = text_of(msg.content)
                    if text:
                        yield _sse(StreamEvent(type="token", data=text, thread_id=tid))
            else:  # updates: {nodo: cambios}
                for node, update in chunk.items():
                    update = update or {}
                    if node == "supervisor":
                        nxt = update.get("next_agent", "")
                        yield _sse(
                            StreamEvent(
                                type="agent",
                                data=f"supervisor -> {nxt}" if nxt else "supervisor",
                                thread_id=tid,
                            )
                        )
                    elif node in ("researcher", "analyst"):
                        yield _sse(StreamEvent(type="agent", data=node, thread_id=tid))
                    elif node == "synthesizer":
                        yield _sse(
                            StreamEvent(
                                type="final",
                                data=update.get("final_answer", ""),
                                thread_id=tid,
                            )
                        )
    except Exception:
        logger.exception("Error en streaming (thread=%s)", tid)
        yield _sse(
            StreamEvent(type="error", data="No se pudo completar la consulta.", thread_id=tid)
        )


@app.post("/chat/stream", tags=["chat"])
async def chat_stream(req: ChatRequest, graph=Depends(get_graph)) -> StreamingResponse:
    return StreamingResponse(
        _stream(graph, req),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/health", response_model=HealthResponse, tags=["ops"])
async def health(graph=Depends(get_graph)) -> HealthResponse:
    try:
        await graph.checkpointer.aget_tuple(thread_config("__health__"))
        checkpointer_ok = True
    except Exception:
        checkpointer_ok = False

    try:
        vector_ok = await (await get_retriever()).ping()
    except Exception:
        vector_ok = False

    return HealthResponse(
        status="ok" if checkpointer_ok and vector_ok else "degraded",
        llm_provider=get_settings().llm_provider,
        checkpointer=checkpointer_ok,
        vector_store=vector_ok,
    )
