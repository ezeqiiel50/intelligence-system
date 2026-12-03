from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Proveedor
    llm_provider: Literal["gemini", "openai"] = "gemini"

    # Gemini
    google_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"
    gemini_embedding_model: str = "gemini-embedding-001"

    # OpenAI (opcional)
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"

    embedding_dim: int = 768

    # LLM (aplica a ambos proveedores)
    llm_timeout: int = Field(default=60, ge=1)
    llm_max_retries: int = Field(default=2, ge=0, le=10)

    # Pinecone
    pinecone_api_key: str
    pinecone_index_name: str
    pinecone_namespace: str = "requests-docs"
    pinecone_cloud: str = "aws"
    pinecone_region: str = "us-east-1"

    # RAG
    docs_dir: str = "data/docs"
    chunks_file: str = "data/chunks.jsonl"
    chunk_size_tokens: int = 600
    chunk_overlap_tokens: int = 80
    rag_dense_weight: float = Field(default=0.5, ge=0, le=1)
    rag_sparse_weight: float = Field(default=0.5, ge=0, le=1)
    # Similitud coseno mínima para considerar que hay información relevante.
    # 0.0 = filtro desactivado. Se calibra con scripts/calibrar_umbral.py
    rag_min_dense_score: float = Field(default=0.0, ge=0, le=1)

    # Agentes
    max_steps: int = Field(default=6, ge=1, le=20)
    tavily_api_key: str | None = None  # opcional: habilita búsqueda web

    # Checkpointer
    checkpoint_db_path: str = "./data/checkpoints.sqlite"

    # Observabilidad
    phoenix_collector_endpoint: str = "http://localhost:6006"
    phoenix_project_name: str = "intelligence-system"

    # API
    api_host: str = "0.0.0.0"
    api_port: int = Field(default=8000, ge=1, le=65535)

    @model_validator(mode="after")
    def check_provider_key(self) -> "Settings":
        if self.llm_provider == "gemini" and not self.google_api_key:
            raise ValueError("LLM_PROVIDER=gemini requiere GOOGLE_API_KEY")
        if self.llm_provider == "openai" and not self.openai_api_key:
            raise ValueError("LLM_PROVIDER=openai requiere OPENAI_API_KEY")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
