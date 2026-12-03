from functools import lru_cache

from intelligence.agents.state import State
from intelligence.config import get_settings
from intelligence.llm import get_chat_model
from intelligence.schemas import SupervisorDecision

SYSTEM = """Sos el supervisor de un equipo con dos especialistas:
- researcher: busca información en la base de conocimiento interna y, si está disponible, en la web.
- analyst: calcula y analiza datos ya obtenidos.

Estado actual:
- Investigación: {research}
- Análisis: {analysis}

RÚBRICA DE VALIDACIÓN (todas deben cumplirse para elegir FINISH):
1. La investigación contiene datos concretos (cifras/fechas/fuentes), no generalidades.
2. El análisis usa esos datos y muestra resultados numéricos explícitos.
3. Ambos outputs responden a la consulta original, sin contradicciones entre sí.

Reglas:
- Si falta investigación -> researcher.
- Si hay investigación pero no análisis -> analyst.
- Si algún output incumple la rúbrica -> reenviá al agente correspondiente
  con una instrucción que diga QUÉ corregir.
- Si todo cumple -> FINISH (en instruction poné "n/a").
Consulta original: {task}"""


def sin_informacion(texto: str | None) -> bool:
    """True si el researcher informó que la base no tiene nada relevante."""
    return "sin información en la base" in (texto or "").lower()


@lru_cache
def _decider():
    return get_chat_model().with_structured_output(SupervisorDecision)


async def supervisor_node(state: State) -> dict:
    step = state.get("step_count", 0) + 1

    if step > get_settings().max_steps:  # condición de parada dura
        return {"next_agent": "FINISH", "step_count": step}

    # Atajo determinista: si la base no tiene información, no hay nada más que hacer
    if sin_informacion(state.get("research_output")):
        return {
            "next_agent": "FINISH",
            "step_count": step,
            "messages": [
                ("assistant", "[supervisor] -> FINISH: la base no tiene información relevante")
            ],
        }

    d = await _decider().ainvoke(
        [
            (
                "system",
                SYSTEM.format(
                    research=state.get("research_output") or "(vacío)",
                    analysis=state.get("analysis_output") or "(vacío)",
                    task=state["task"],
                ),
            ),
            ("user", "Decidí cuál es el próximo paso."),
        ]
    )
    if d is None:  # el LLM no devolvió una salida estructurada válida
        return {"next_agent": "FINISH", "step_count": step}

    return {
        "next_agent": d.next,
        "instruction": d.instruction,
        "step_count": step,
        "messages": [("assistant", f"[supervisor] -> {d.next}: {d.reason}")],
    }
