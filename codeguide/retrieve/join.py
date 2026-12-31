"""Joins two search results by their scores, with a weight for each.

RRF uses only the rank, so it cannot see if number 1 was much better than
number 2, or only a little. Here we use the scores themselves.

The problem: a meaning score is at most 1, but a BM25 score can be 25. So first
we bring both to the range 0 to 1, and only then add them.
"""


def scale(chunks):
    """Return {place: score from 0 to 1}. The best chunk gets 1, the last gets 0."""
    if not chunks:
        return {}
    scores = [chunk["score"] for chunk in chunks]
    low, high = min(scores), max(scores)
    if high == low:
        return {get_place(chunk): 1.0 for chunk in chunks}
    return {get_place(chunk): (chunk["score"] - low) / (high - low) for chunk in chunks}


def get_place(chunk):
    """Tells us if a chunk from one list is the same as one from the other."""
    return (
        chunk["file_path"],
        chunk["start_line"],
        chunk["end_line"],
        chunk["content_hash"],
    )


def join_by_score(by_meaning, by_words, meaning_share, limit):
    """final score = share * meaning score + (1 - share) * words score"""
    meaning_scores = scale(by_meaning)
    word_scores = scale(by_words)

    joined = {}
    for chunk in by_meaning + by_words:
        place = get_place(chunk)
        # A chunk that is missing from one list gets 0 for that list.
        score = meaning_share * meaning_scores.get(place, 0)
        score += (1 - meaning_share) * word_scores.get(place, 0)
        joined[place] = {**chunk, "score": score}

    best_first = sorted(joined.values(), key=lambda c: c["score"], reverse=True)
    return best_first[:limit]
