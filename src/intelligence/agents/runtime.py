from contextlib import asynccontextmanager
from pathlib import Path

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from intelligence.agents.graph import build_graph
from intelligence.config import get_settings
from intelligence.rag.retriever import close_retriever


def thread_config(thread_id: str) -> dict:
    """Config de LangGraph que selecciona la conversación a retomar."""
    return {"configurable": {"thread_id": thread_id}}


@asynccontextmanager
async def open_graph():
    """Grafo compilado con checkpointer SQLite. Cierra la DB y el retriever al salir."""
    path = Path(get_settings().checkpoint_db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    async with AsyncSqliteSaver.from_conn_string(str(path)) as saver:
        try:
            yield build_graph(saver)
        finally:
            await close_retriever()
