from intelligence.agents.graph import initial_state, route
from intelligence.agents.state import add_or_reset
from intelligence.agents.supervisor import supervisor_node
from intelligence.agents.tools import calculadora, sentimiento


def test_route_traduce_finish_a_synthesizer():
    assert route({"next_agent": "FINISH"}) == "synthesizer"
    assert route({"next_agent": "analyst"}) == "analyst"


def test_initial_state_resetea_campos_de_trabajo():
    s = initial_state("hola")
    assert s["step_count"] == 0
    assert s["research_output"] == ""
    assert s["task"] == "hola"
    assert s["contributions"] == [{"reset": True}]


async def test_supervisor_corta_al_superar_max_steps():
    out = await supervisor_node({"task": "x", "step_count": 999})
    assert out["next_agent"] == "FINISH"


async def test_calculadora():
    r = await calculadora.ainvoke({"expression": "(2 + 3) * 4"})
    assert "20" in r


async def test_sentimiento():
    r = await sentimiento.ainvoke({"texto": "hay ganancia, éxito y todo sube"})
    assert r.startswith("positivo")


def test_contributions_acumula_y_resetea():
    acumulado = add_or_reset([{"agent": "researcher"}], [{"agent": "analyst"}])
    assert [c["agent"] for c in acumulado] == ["researcher", "analyst"]
    # un turno nuevo descarta lo anterior
    assert add_or_reset(acumulado, [{"reset": True}]) == []
