import logging

from intelligence.config import get_settings

logger = logging.getLogger(__name__)

_tracer_provider = None


def setup_observability():
    """Registra el exportador OTLP hacia Phoenix e instrumenta LangChain/LangGraph.

    Es idempotente y nunca rompe la app: si Phoenix no está disponible,
    se registra un warning y el sistema sigue funcionando sin trazas.
    """
    global _tracer_provider
    if _tracer_provider is not None:
        return _tracer_provider

    s = get_settings()
    try:
        from openinference.instrumentation.langchain import LangChainInstrumentor
        from phoenix.otel import register

        _tracer_provider = register(
            project_name=s.phoenix_project_name,
            endpoint=f"{s.phoenix_collector_endpoint.rstrip('/')}/v1/traces",
            batch=True,
        )
        LangChainInstrumentor().instrument(tracer_provider=_tracer_provider)
        logger.info("Trazas activas -> %s", s.phoenix_collector_endpoint)
    except Exception:
        logger.warning("No se pudo activar la observabilidad", exc_info=True)
    return _tracer_provider


def shutdown_observability() -> None:
    """Vacía el buffer de spans pendientes antes de cerrar."""
    if _tracer_provider is not None:
        try:
            _tracer_provider.force_flush()
        except Exception:
            logger.warning("Error al vaciar las trazas", exc_info=True)
