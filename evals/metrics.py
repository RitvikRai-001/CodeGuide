"""The scores. Each function looks at ONE question and gives a number from 0 to 1.

chunks: search results, best first.
spans:  the gold lines that prove the answer.
"""

import math


def shared_lines(chunk, span):
    """How many lines the chunk and the gold span have in common."""
    if chunk["file_path"] != span["file_path"]:
        return 0
    start = max(chunk["start_line"], span["start_line"])
    end = min(chunk["end_line"], span["end_line"])
    return max(0, end - start + 1)


def is_hit(chunk, span):
    """True if they share at least half the lines of the shorter one."""
    chunk_size = chunk["end_line"] - chunk["start_line"] + 1
    span_size = span["end_line"] - span["start_line"] + 1
    return shared_lines(chunk, span) >= min(chunk_size, span_size) / 2


def first_hit_rank(chunks, span):
    """The position (1, 2, 3...) of the first chunk that hits, or None."""
    for rank, chunk in enumerate(chunks, start=1):
        if is_hit(chunk, span):
            return rank
    return None


def recall_at(k, chunks, spans):
    """What share of the gold spans did we find in the top k?"""
    found = 0
    for span in spans:
        if first_hit_rank(chunks[:k], span):
            found += 1
    return found / len(spans)


def reciprocal_rank(chunks, spans):
    """1 / rank of the first correct chunk. The average of this is MRR."""
    ranks = [first_hit_rank(chunks, span) for span in spans]
    ranks = [rank for rank in ranks if rank]
    if not ranks:
        return 0.0
    return 1 / min(ranks)


def ndcg_at(k, chunks, spans):
    """Like recall, but a correct chunk near the top is worth more."""
    score = 0
    for span in spans:
        rank = first_hit_rank(chunks[:k], span)
        if rank:
            score += 1 / math.log2(rank + 1)

    # The best possible score: gold spans at positions 1, 2, 3...
    best = sum(1 / math.log2(rank + 1) for rank in range(1, len(spans) + 1))
    return min(1.0, score / best)  # one chunk can hold two spans


def coverage(chunks, spans, max_tokens, count_tokens):
    """If the LLM can read only max_tokens, what share of gold lines does it see?

    This is fair to small chunks. Big chunks look good in recall just because
    they hold more text.
    """
    packed = []
    used = 0
    for chunk in chunks:
        used += count_tokens(chunk["content"])
        if used > max_tokens:
            break
        packed.append(chunk)

    gold_lines = set()
    seen_lines = set()
    for span in spans:
        for line in range(span["start_line"], span["end_line"] + 1):
            gold_lines.add((span["file_path"], line))
    for chunk in packed:
        for line in range(chunk["start_line"], chunk["end_line"] + 1):
            seen_lines.add((chunk["file_path"], line))
    return len(gold_lines & seen_lines) / len(gold_lines)
