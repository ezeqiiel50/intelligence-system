from fastapi.testclient import TestClient

from intelligence.api.main import _agents_used, app


class FakeGraph:
    async def ainvoke(self, state, config):
        return {
            "final_answer": f"eco: {state['task']}",
            "sources": [{"source": "a.md", "snippet": "x", "score": 0.5}],
            "contributions": [
                {"agent": "researcher"},
                {"agent": "analyst"},
                {"agent": "researcher"},
            ],
        }


def _client() -> TestClient:
    app.state.graph = FakeGraph()
    return TestClient(app)


def test_chat_devuelve_respuesta_validada():
    r = _client().post("/chat", json={"message": "hola", "thread_id": "t-1"})
    assert r.status_code == 200
    body = r.json()
    assert body["answer"] == "eco: hola"
    assert body["thread_id"] == "t-1"
    assert body["sources"][0]["source"] == "a.md"
    assert body["agents_used"] == ["researcher", "analyst"]


def test_chat_rechaza_mensaje_vacio():
    assert _client().post("/chat", json={"message": "   "}).status_code == 422


def test_chat_rechaza_thread_id_invalido():
    r = _client().post("/chat", json={"message": "hola", "thread_id": "../x"})
    assert r.status_code == 422


def test_agents_used_sin_repetidos():
    assert _agents_used([{"agent": "analyst"}, {"agent": "analyst"}]) == ["analyst"]
