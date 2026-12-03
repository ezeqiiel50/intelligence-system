from typing import TypedDict

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph import END, START, StateGraph


class S(TypedDict, total=False):
    n: int


async def _inc(state: S) -> dict:
    return {"n": state.get("n", 0) + 1}


def _graph(saver):
    b = StateGraph(S)
    b.add_node("inc", _inc)
    b.add_edge(START, "inc")
    b.add_edge("inc", END)
    return b.compile(checkpointer=saver)


def _cfg(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}


async def test_estado_sobrevive_al_reinicio(tmp_path):
    db = str(tmp_path / "cp.sqlite")

    async with AsyncSqliteSaver.from_conn_string(db) as saver:
        out = await _graph(saver).ainvoke({"n": 0}, _cfg("t1"))
        assert out["n"] == 1

    # "reinicio": se cierra la conexión y se abre una nueva sobre el mismo archivo
    async with AsyncSqliteSaver.from_conn_string(db) as saver:
        g = _graph(saver)
        assert (await g.aget_state(_cfg("t1"))).values["n"] == 1
        # otro thread no ve el estado de t1
        assert (await g.aget_state(_cfg("t2"))).values == {}
