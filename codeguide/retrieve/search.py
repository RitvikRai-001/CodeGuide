"""Finds the chunks closest to a question. No LLM and no API key needed.

Run it with:  python -m codeguide.retrieve.search "your question"
"""

import sys

from codeguide.config import load_config
from codeguide.index import embed, qdrant_store


def search(question, limit=None):
    """Return the closest chunks. Without a limit, use top_k from config.yaml."""
    config = load_config()
    client = qdrant_store.connect()
    vector = embed.embed_question(question)
    return qdrant_store.find_closest(
        client, config["qdrant"]["collection"], vector, limit or config["top_k"]
    )


def main():
    if len(sys.argv) != 2:
        sys.exit('Put your question in quotes: ... search "your question"')

    for number, chunk in enumerate(search(sys.argv[1]), start=1):
        place = f"{chunk['file_path']} lines {chunk['start_line']}-{chunk['end_line']}"
        print(f"{number}. {chunk['score']:.3f}  {place}")


if __name__ == "__main__":
    main()
