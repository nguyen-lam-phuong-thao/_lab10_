from __future__ import annotations

from pathlib import Path

from core.config import load_settings
from retrieval.llm import build_llm, llm_provider_config


def main() -> None:
    settings = load_settings(Path.cwd())
    summary = llm_provider_config(settings)
    llm = build_llm(settings=settings, temperature=0.0)

    print(f"provider={summary['provider']}")
    print(f"model={summary['model_name']}")
    print(f"api_key_env={summary['api_key_env']}")
    print(f"api_key_present={summary['api_key_present']}")
    if summary["base_url"]:
        print(f"base_url={summary['base_url']}")
    print(f"client={llm.__class__.__name__}")


if __name__ == "__main__":
    main()
