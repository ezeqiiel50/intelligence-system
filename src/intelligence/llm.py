from langchain_core.language_models.chat_models import BaseChatModel

from intelligence.config import get_settings


def get_chat_model(temperature: float = 0.0) -> BaseChatModel:
    s = get_settings()
    if s.llm_provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=s.gemini_model,
            google_api_key=s.google_api_key,
            temperature=temperature,
            max_retries=s.llm_max_retries,
            timeout=s.llm_timeout,
        )

    from langchain_openai import ChatOpenAI  # requiere pip install ".[openai]"

    return ChatOpenAI(
        model=s.openai_model,
        api_key=s.openai_api_key,
        temperature=temperature,
        max_retries=s.llm_max_retries,
        timeout=s.llm_timeout,
    )


def text_of(content) -> str:
    """Normaliza el contenido de un mensaje (str o lista de bloques) a texto."""
    if isinstance(content, str):
        return content
    return "".join(
        p.get("text", "") if isinstance(p, dict) else str(p) for p in content
    )
