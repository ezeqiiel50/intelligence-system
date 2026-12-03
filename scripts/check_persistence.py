import asyncio

from intelligence.agents.graph import initial_state
from intelligence.agents.runtime import open_graph, thread_config

THREAD = "demo-persistencia"


async def main() -> None:
    cfg = thread_config(THREAD)

    # Fase 1: primer turno
    async with open_graph() as graph:
        out = await graph.ainvoke(
            initial_state("¿Qué timeout recomienda la documentación de requests?"), cfg
        )
        print("TURNO 1:", out["final_answer"][:300], "\n")

    print("--- se cerró todo (simula reinicio del servidor) ---\n")
    await asyncio.sleep(45)

    # Fase 2: grafo y conexión nuevos sobre el mismo archivo
    async with open_graph() as graph:
        snap = await graph.aget_state(cfg)
        print("Mensajes recuperados del checkpoint:", len(snap.values["messages"]))
        print("Pregunta guardada:", snap.values["task"], "\n")

        out = await graph.ainvoke(
            initial_state("Resumilo en una sola frase, por favor."), cfg
        )
        print("TURNO 2 (seguimiento):", out["final_answer"])


asyncio.run(main())
