"""Finds the chunks closest to a question. No LLM and no API key needed.

Run it with:  python -m codeguide.retrieve.search "your question"
"""

import sys

from codeguide.config import load_config
from codeguide.index import embed, qdrant_store
from codeguide.index.bm25 import question_weights
from codeguide.index.words import get_words
from codeguide.retrieve.expand import add_extra_words, get_extra_terms
from codeguide.retrieve.join import join_by_score
from codeguide.retrieve.rerank import rerank
from codeguide.retrieve.rewrite import get_rewrites, join_questions


def search(question, limit=None):
    """Return the best chunks. Without a limit, use top_k from config.yaml."""
    config = load_config()
    limit = limit or config["top_k"]

    if "rewrites" in config:
        return find_with_rewrites(question, config)[:limit]
    elif "reranker" not in config:
        return find_chunks(question, limit, config)

    # The reranker needs more chunks than we return, so that it has a choice.
    how_many = config["rerank_top"]
    chunks = find_chunks(question, max(limit, how_many), config)
    return rerank(question, chunks, config["reranker"], how_many)[:limit]


def find_with_rewrites(question, config):
    """Search with the user's question and with each rewrite, then join."""
    how_many = 2 * config["candidates"]  # keep all chunks from both searches
    own = find_chunks(question, how_many, config)
    others = [find_chunks(r, how_many, config) for r in get_rewrites(question)]
    return join_questions(own, others, config["own_share"])


def find_chunks(question, limit, config):
    """Search by meaning, by words, or both."""
    client = qdrant_store.connect()
    name = config["collection"]
    kind = config.get("search", "dense")

    if kind == "dense":
        dense = embed.embed_question(question)
        return qdrant_store.find_by_meaning(client, name, dense, limit)

    weights = question_weights(get_words(question, config["words"]))
    if config.get("expand"):
        extra_words = get_words(" ".join(get_extra_terms(question)), config["words"])
        weights = add_extra_words(weights, question_weights(extra_words))
    sparse_name = f"bm25_{config['words']}"

    if kind == "bm25":
        return qdrant_store.find_by_words(client, name, weights, sparse_name, limit)
    elif kind == "hybrid":
        dense = embed.embed_question(question)
        return qdrant_store.find_by_both(
            client,
            name,
            dense,
            weights,
            sparse_name,
            limit,
            config["candidates"],
            config["rrf_k"],
            config["rrf_weights"],
        )
    elif kind == "weighted":
        dense = embed.embed_question(question)
        how_many = config["candidates"]
        by_meaning = qdrant_store.find_by_meaning(client, name, dense, how_many)
        by_words = qdrant_store.find_by_words(
            client, name, weights, sparse_name, how_many
        )
        return join_by_score(by_meaning, by_words, config["meaning_share"], limit)
    else:
        raise ValueError(f"Unknown search: {kind}")


def main():
    if len(sys.argv) != 2:
        sys.exit('Put your question in quotes: ... search "your question"')

    for number, chunk in enumerate(search(sys.argv[1]), start=1):
        place = f"{chunk['file_path']} lines {chunk['start_line']}-{chunk['end_line']}"
        print(f"{number}. {chunk['score']:.3f}  {place}")


if __name__ == "__main__":
    main()
