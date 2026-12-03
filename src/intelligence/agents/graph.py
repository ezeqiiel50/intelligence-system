from typing import Literal

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import END, START, StateGraph

from intelligence.agents.state import State
from intelligence.agents.supervisor import sin_informacion, supervisor_node
from intelligence.agents.workers import analyst_node, research_node
from intelligence.llm import get_chat_model, text_of

NO_INFO_ANSWER = "No encontré información sobre esto en la documentación disponible."


def conversation_history(messages: list, limit: int = 6, max_chars: int = 600) -> str:
    """Turnos previos (usuario y respuestas finales), sin los logs internos de agentes.

    Excluye el turno actual: corta antes del último mensaje del usuario.
    """
    items: list[tuple[str, str]] = []
    for m in messages:
        if isinstance(m, HumanMessage):
            items.append(("Usuario", text_of(m.content)[:max_chars]))
        elif getattr(m, "name", None) == "final":
            items.append(("Asistente", text_of(m.content)[:max_chars]))
    last_user = max((i for i, (r, _) in enumerate(items) if r == "Usuario"), default=0)
    return "\n".join(f"{r}: {t}" for r, t in items[:last_user][-limit:])


async def synthesizer_node(state: State) -> dict:
    # Sin información en la base: respuesta fija, sin llamar al LLM
    if sin_informacion(state.get("research_output")):
        return {
            "final_answer": NO_INFO_ANSWER,
            "task_completed": True,
            "messages": [AIMessage(content=NO_INFO_ANSWER, name="final")],
        }

    history = conversation_history(state.get("messages", []))
    context = f"Historial previo (solo contexto):\n{history}\n\n" if history else ""
    resp = await get_chat_model(temperature=0.3).ainvoke(
        f"{context}"
        f"Consulta: {state['task']}\n\n"
        f"Investigación:\n{state.get('research_output')}\n\n"
        f"Análisis:\n{state.get('analysis_output')}\n\n"
        "Redactá la respuesta final clara y concisa para el usuario. "
        "Basate únicamente en la investigación y el análisis de arriba. "
        "Si un dato (por ejemplo una fórmula) no figura en ellos, indicá que "
        "no está en la documentación en lugar de completarlo con conocimiento propio."
    )
    answer = text_of(resp.content)
    return {
        "final_answer": answer,
        "task_completed": True,
        "messages": [AIMessage(content=answer, name="final")],
    }


def route(state: State) -> Literal["researcher", "analyst", "synthesizer"]:
    n = state["next_agent"]
    return "synthesizer" if n == "FINISH" else n


def initial_state(message: str) -> dict:
    """Entrada de cada turno. Resetea los campos de trabajo.

    Con un checkpointer, el estado de la conversación persiste entre mensajes.
    Sin este reseteo, el step_count y los outputs del turno anterior
    contaminarían el siguiente. Los `messages` sí se acumulan (el historial).
    """
    return {
        "task": message,
        "messages": [("user", message)],
        "instruction": "",
        "research_output": "",
        "analysis_output": "",
        "next_agent": "",
        "step_count": 0,
        "final_answer": "",
        "task_completed": False,
        "sources": [],
        "contributions": [{"reset": True}],
    }


def build_graph(checkpointer=None):
    builder = StateGraph(State)
    builder.add_node("supervisor", supervisor_node)
    builder.add_node("researcher", research_node)
    builder.add_node("analyst", analyst_node)
    builder.add_node("synthesizer", synthesizer_node)

    builder.add_edge(START, "supervisor")
    builder.add_conditional_edges("supervisor", route)
    builder.add_edge("researcher", "supervisor")
    builder.add_edge("analyst", "supervisor")
    builder.add_edge("synthesizer", END)

    return builder.compile(checkpointer=checkpointer)
