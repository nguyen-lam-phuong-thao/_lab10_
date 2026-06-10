from __future__ import annotations

from pathlib import Path

import pandas as pd

from core.config import load_settings
from core.utils import read_json
from retrieval.index import LocalEmbeddingIndex


def main() -> None:
    settings = load_settings(Path.cwd())
    df = pd.DataFrame(read_json(settings.paths.clean_json))
    index = LocalEmbeddingIndex.build(df=df, settings=settings)
    print(f"Built {len(index.documents)} embedding documents")
    print(settings.paths.embeddings_json)
    print(settings.paths.chroma_dir)


if __name__ == "__main__":
    main()
