import uuid
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

# Texto sin espacios sobrantes en los extremos
CleanStr = Annotated[str, StringConstraints(strip_whitespace=True)]


# ---------------------------------------------------------------------------
# 1. Documentos y RAG
# ---------------------------------------------------------------------------
class DocumentMetadata(BaseModel):
    """Metadatos guardados junto a cada chunk en Pinecone."""

    source: str = Field(description="Ruta relativa del archivo de origen")
    doc_id: str = Field(default="", description="Nombre del archivo sin extensión")
    category: str | None = Field(
        default=None, description="Carpeta padre del documento"
    )
    page: int | None = Field(default=None, ge=0)
    chunk_id: str = ""


class RetrievedChunk(BaseModel):
    id: str
    text: str
    score: float
    metadata: DocumentMetadata


# ---------------------------------------------------------------------------
# 2. Tools de los agentes
# ---------------------------------------------------------------------------
class RAGSearchInput(BaseModel):
    """Entrada de la tool de búsqueda en la base de conocimiento."""

    query: CleanStr = Field(min_length=3, max_length=500)
    top_k: int = Field(default=5, ge=1, le=10)
    category: str | None = Field(
        default=None, description="Filtrar por categoría de documento (opcional)"
    )


class RAGSearchOutput(BaseModel):
    query: str
    chunks: list[RetrievedChunk]
    max_dense_score: float | None = None  # mejor similitud coseno encontrada

    def as_context(self) -> str:
        """Texto listo para pasarle al LLM como contexto."""
        if not self.chunks:
            return "No se encontraron documentos relevantes."
        return "\n\n".join(
            f"[{i}] ({c.metadata.source}) {c.text}"
            for i, c in enumerate(self.chunks, start=1)
        )


class CalculateInput(BaseModel):
    """Entrada de la tool de cálculo del analista."""

    expression: CleanStr = Field(
        min_length=1,
        max_length=200,
        pattern=r"^[0-9+\-*/().,%\s\^]+$",
        description="Expresión aritmética, ej: '(120 * 1.21) / 4'",
    )


class CalculateOutput(BaseModel):
    expression: str
    result: float


# ---------------------------------------------------------------------------
# 3. Supervisor
# ---------------------------------------------------------------------------
WorkerName = Literal["researcher", "analyst"]
# Un único Literal (no una unión): es más estable en structured output con Gemini
NextStep = Literal["researcher", "analyst", "FINISH"]


class SupervisorDecision(BaseModel):
    """Decisión estructurada del Supervisor: a quién delegar o terminar."""

    next: NextStep
    instruction: str = Field(
        description="Instrucción específica y autocontenida para el agente elegido"
    )
    reason: str


# ---------------------------------------------------------------------------
# 4. API
# ---------------------------------------------------------------------------
class ChatRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "message": "¿Qué dice la documentación sobre los límites de uso?",
                "thread_id": "usuario-123-sesion-1",
            }
        }
    )

    message: CleanStr = Field(min_length=1, max_length=4000)
    thread_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        min_length=1,
        max_length=100,
        pattern=r"^[A-Za-z0-9_\-]+$",
        description="Identifica la conversación; el checkpointer la retoma con este ID",
    )


class Source(BaseModel):
    source: str
    snippet: str
    score: float | None = None


class ChatResponse(BaseModel):
    thread_id: str
    answer: str
    sources: list[Source] = Field(default_factory=list)
    agents_used: list[WorkerName] = Field(default_factory=list)


class StreamEvent(BaseModel):
    """Evento enviado por SSE en el endpoint de streaming."""

    type: Literal["agent", "token", "final", "error"]
    data: str
    thread_id: str


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    llm_provider: str
    checkpointer: bool
    vector_store: bool
