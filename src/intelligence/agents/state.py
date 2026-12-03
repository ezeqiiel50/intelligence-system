import operator  # noqa: F401  (se conserva por compatibilidad con la pre-entrega)
from typing import Annotated, Optional

from langgraph.graph import MessagesState


def add_or_reset(left: list[dict] | None, right: list[dict]) -> list[dict]:
    """Reducer de `contributions`: acumula, salvo que reciba la señal de reseteo.

    `initial_state()` envía [{"reset": True}] al comenzar cada turno, para que
    el log de contribuciones sea solo el del turno actual.
    """
    if right and right[0].get("reset"):
        return right[1:]
    return (left or []) + right


class State(MessagesState):
    task: str  # consulta original del usuario
    next_agent: str  # decisión del supervisor
    instruction: str  # instrucción específica para el próximo agente
    research_output: Optional[str]  # lo que aportó el investigador
    analysis_output: Optional[str]  # lo que aportó el analista
    contributions: Annotated[list[dict], add_or_reset]  # {"agent", "step", "content"}
    step_count: int  # contador anti-bucle
    task_completed: bool
    final_answer: Optional[str]
    sources: list[dict]  # fuentes RAG usadas (se devuelven en la API)
