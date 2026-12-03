import asyncio
import logging

from intelligence.config import get_settings

logger = logging.getLogger(__name__)


class AsyncEmbedder:
    """Embeddings async con batching y reintentos con backoff exponencial."""

    def __init__(self, batch_size: int = 50, max_retries: int = 5):
        s = get_settings()
        self._provider = s.llm_provider
        self._dim = s.embedding_dim
        self._batch = batch_size
        self._retries = max_retries

        if self._provider == "gemini":
            from langchain_google_genai import GoogleGenerativeAIEmbeddings

            self._client = GoogleGenerativeAIEmbeddings(
                model=f"models/{s.gemini_embedding_model}",
                google_api_key=s.google_api_key,
            )
        else:
            from langchain_openai import OpenAIEmbeddings

            self._client = OpenAIEmbeddings(
                model=s.openai_embedding_model,
                api_key=s.openai_api_key,
                dimensions=self._dim,
            )

    async def _retry(self, make_call):
        for attempt in range(self._retries):
            try:
                return await make_call()
            except Exception as e:  # cuota / errores transitorios
                if attempt == self._retries - 1:
                    raise
                wait = 2**attempt * 5
                logger.warning(
                    "Embeddings: %s. Reintentando en %ss...", type(e).__name__, wait
                )
                await asyncio.sleep(wait)

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        out: list[list[float]] = []
        for i in range(0, len(texts), self._batch):
            batch = texts[i : i + self._batch]
            if self._provider == "gemini":
                call = lambda b=batch: self._client.aembed_documents(  # noqa: E731
                    b,
                    task_type="RETRIEVAL_DOCUMENT",
                    output_dimensionality=self._dim,
                )
            else:
                call = lambda b=batch: self._client.aembed_documents(b)  # noqa: E731
            out.extend(await self._retry(call))
        return out

    async def aembed_query(self, text: str) -> list[float]:
        if self._provider == "gemini":
            return await self._retry(
                lambda: self._client.aembed_query(
                    text,
                    task_type="RETRIEVAL_QUERY",
                    output_dimensionality=self._dim,
                )
            )
        return await self._retry(lambda: self._client.aembed_query(text))