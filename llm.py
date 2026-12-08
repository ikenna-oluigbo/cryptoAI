"""
Shared LLM configuration for all agents.

Defaults to Groq. To run on a local Ollama model instead, put this in .env:
    LLM_PROVIDER=ollama
Optional overrides: GROQ_MODEL, OLLAMA_MODEL, OLLAMA_BASE_URL
"""

import os

from dotenv import load_dotenv

try:
    import crewai.llms.cache as _crewai_cache
    _crewai_cache.mark_cache_breakpoint = lambda msg: msg
except (ImportError, AttributeError):
    pass

from crewai import LLM

load_dotenv()


def _build_llm():
    provider = os.getenv("LLM_PROVIDER", "groq").strip().lower()

    if provider == "ollama":
        return LLM(
            model=os.getenv("OLLAMA_MODEL", "ollama/qwen3.6:latest"),
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            temperature=0.0,
        )

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is not set. Add it to your .env file, "
            "or set LLM_PROVIDER=ollama to use a local model."
        )
    return LLM(
        model=os.getenv("GROQ_MODEL", "groq/openai/gpt-oss-120b"),
        temperature=0.0,
        api_key=api_key,
    )


llm = _build_llm()
