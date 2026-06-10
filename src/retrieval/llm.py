from __future__ import annotations

from core.config import Settings, normalized_provider, require_llm_credentials


def llm_provider_config(settings: Settings) -> dict[str, str | bool]:
    provider = normalized_provider(settings)
    api_key_env_map = {
        "gemini": "GOOGLE_API_KEY",
        "openai": "OPENAI_API_KEY",
        "anthropic": "ANTHROPIC_API_KEY",
        "openrouter": "OPENROUTER_API_KEY",
        "ollama": "",
        "custom": "CUSTOM_LLM_API_KEY",
    }
    api_key_present_map = {
        "gemini": bool(settings.google_api_key),
        "openai": bool(settings.openai_api_key),
        "anthropic": bool(settings.anthropic_api_key),
        "openrouter": bool(settings.openrouter_api_key),
        "ollama": True,
        "custom": bool(settings.custom_llm_api_key),
    }
    base_url_map = {
        "gemini": "",
        "openai": "",
        "anthropic": "",
        "openrouter": settings.openrouter_base_url,
        "ollama": settings.ollama_base_url,
        "custom": settings.custom_llm_base_url or "",
    }
    return {
        "provider": provider,
        "model_name": settings.model_name,
        "api_key_env": api_key_env_map.get(provider, ""),
        "api_key_present": api_key_present_map.get(provider, False),
        "base_url": base_url_map.get(provider, ""),
    }


def build_llm(settings: Settings, temperature: float = 0.0):
    provider = normalized_provider(settings)
    require_llm_credentials(settings)

    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=settings.model_name,
            google_api_key=settings.google_api_key,
            temperature=temperature,
        )
    if provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=settings.model_name,
            api_key=settings.openai_api_key,
            temperature=temperature,
        )
    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=settings.model_name,
            api_key=settings.anthropic_api_key,
            temperature=temperature,
        )
    if provider == "openrouter":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=settings.model_name,
            api_key=settings.openrouter_api_key,
            base_url=settings.openrouter_base_url,
            temperature=temperature,
        )
    if provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(
            model=settings.model_name,
            base_url=settings.ollama_base_url,
            temperature=temperature,
        )
    if provider == "custom":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=settings.model_name,
            api_key=settings.custom_llm_api_key or "unused",
            base_url=settings.custom_llm_base_url,
            temperature=temperature,
        )
    raise RuntimeError(f"Unsupported LLM provider: {settings.llm_provider}")
