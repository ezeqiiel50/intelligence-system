import re
from functools import lru_cache

from langchain_core.messages import ToolMessage
from langgraph.prebuilt import create_react_agent

from intelligence.agents.state import State
from intelligence.agents.tools import NO_INFO, calculadora, get_research_tools, sentimiento
from intelligence.llm import get_chat_model, text_of
from intelligence.schemas import RAGSearchOutput, Source

_NO_INFO_RE = re.compile(re.escape(NO_INFO) + r":?[^.\n]*\.?", re.IGNORECASE)


# --- Researcher ----------------------------------------------------------------
@lru_cache
def _researcher_agent():
    tools = get_research_tools()
    web = (
        "Si la base interna no alcanza o necesitás información actual, "
        "usá la búsqueda web. "
        if len(tools) > 1
        else ""
    )
    return create_react_agent(
        get_chat_model(),
        tools=tools,
        prompt=(
            "Sos un investigador. Tu único trabajo es buscar información. "
            "Consultá SIEMPRE primero la base de conocimiento interna con "
            f"buscar_conocimiento. {web}"
            "Devolvé datos concretos (cifras, fechas, fuentes: nombre del "
            "documento). NO analices ni concluyas: eso lo hace otro agente. "
            "Usá únicamente lo que devuelvan las herramientas; no uses "
            "conocimiento propio."
        ),
    )


async def research_node(state: State) -> dict:
    result = await _researcher_agent().ainvoke(
        {"messages": [("user", state["instruction"])]}
    )
    output = text_of(result["messages"][-1].content)

    # Fuentes: salen del artefacto de la tool, sin parsear texto
    seen: dict[tuple, dict] = {
        (s["source"], s["snippet"]): s for s in state.get("sources", [])
    }
    rag_calls = 0
    found_chunks = False
    used_other_tool = False
    for m in result["messages"]:
        if not isinstance(m, ToolMessage):
            continue
        if isinstance(m.artifact, RAGSearchOutput):
            rag_calls += 1
            for c in m.artifact.chunks:
                found_chunks = True
                src = Source(
                    source=c.metadata.source, snippet=c.text[:200], score=c.score
                )
                seen.setdefault((src.source, src.snippet), src.model_dump())
        else:
            used_other_tool = True  # p. ej. búsqueda web

    # La decisión "no hay información" se toma con los datos, no con el texto del LLM
    if rag_calls and not found_chunks and not used_other_tool:
        output = NO_INFO
    elif found_chunks:
        output = _NO_INFO_RE.sub("", output).strip()
        if not output:  # el modelo solo había escrito la frase
            output = "\n\n".join(
                f"({s['source']}) {s['snippet']}" for s in seen.values()
            )

    return {
        "research_output": output,
        "sources": list(seen.values()),
        "contributions": [
            {"agent": "researcher", "step": state["step_count"], "content": output}
        ],
        "messages": [("assistant", f"[researcher] {output}")],
    }


# --- Analyst -------------------------------------------------------------------
@lru_cache
def _analyst_agent():
    return create_react_agent(
        get_chat_model(),
        tools=[calculadora, sentimiento],
        prompt=(
            "Sos un analista. Recibís datos ya obtenidos y los procesás con tus "
            "herramientas (cálculos, sentimiento). No busques información nueva. "
            "Mostrá los resultados numéricos explícitamente."
        ),
    )


async def analyst_node(state: State) -> dict:
    prompt = (
        f"{state['instruction']}\n\n"
        f"DATOS A ANALIZAR:\n{state.get('research_output')}"
    )
    result = await _analyst_agent().ainvoke({"messages": [("user", prompt)]})
    output = text_of(result["messages"][-1].content)

    # Registrar las herramientas que realmente se ejecutaron
    tool_trace: list[str] = []
    for message in result["messages"]:
        for call in getattr(message, "tool_calls", []):
            tool_trace.append(f"Solicitud: {call.get('name')} - {call.get('args')}")
        if isinstance(message, ToolMessage):
            tool_trace.append(
                f"Resultado: {message.name} - {text_of(message.content)}"
            )

    if tool_trace:
        trace_msg = "[HERRAMIENTAS DEL ANALISTA]\n" + "\n".join(tool_trace)
    else:
        trace_msg = "[ADVERTENCIA] No se registraron ejecuciones de herramientas."

    return {
        "analysis_output": output,
        "contributions": [
            {"agent": "analyst", "step": state["step_count"], "content": output}
        ],
        "messages": [("assistant", trace_msg), ("assistant", f"[analyst] {output}")],
    }
