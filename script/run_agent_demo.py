from __future__ import annotations

from pathlib import Path
import sys

from core.config import load_settings
from retrieval import LocalEmbeddingIndex, build_agent, run_agent_question


def main() -> None:
    question = " ".join(sys.argv[1:]).strip() or "What is the most recent paper in the corpus about?"
    settings = load_settings(Path.cwd())
    index = LocalEmbeddingIndex.load(settings=settings)
    agent = build_agent(settings=settings, index=index)
    answer = run_agent_question(agent, question)
    print(answer)


if __name__ == "__main__":
    main()
