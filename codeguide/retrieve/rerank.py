"""Puts the search results in a better order.

The embedding model reads the question and the chunk separately. It never sees
them together, so it mixes up chunks that look alike.

A reranker (a cross-encoder) reads the question AND the chunk together and gives
one score: how well does this chunk answer this question? That is more accurate
but slow, so we use it only on the best few chunks, not on all of them.
"""

from functools import lru_cache

from codeguide.ingest.header import text_to_embed


@lru_cache  # load each model once, then reuse it
def get_reranker(model_name):
    # Imported here because it is slow, and the tests do not need it.
    from sentence_transformers import CrossEncoder

    return CrossEncoder(model_name, max_length=512)


def get_scores(model_name, question, texts):
    pairs = [(question, text) for text in texts]
    return get_reranker(model_name).predict(pairs).tolist()


def rerank(question, chunks, model_name, how_many):
    """Reorder the first how_many chunks. The rest stay below them, unchanged.

    Always give it the user's original question.
    """
    top = chunks[:how_many]
    rest = chunks[how_many:]

    # The header tells the reranker which file and class a chunk is from.
    texts = [text_to_embed(chunk, with_header=True) for chunk in top]
    scores = get_scores(model_name, question, texts)
    for chunk, score in zip(top, scores, strict=True):
        chunk["score"] = score

    top.sort(key=lambda chunk: chunk["score"], reverse=True)
    return top + rest
