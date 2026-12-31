"""Checks for E11: joining two searches by score."""

import pytest

from codeguide.retrieve.join import join_by_score, scale


def chunk(name, score):
    return {"file_path": name, "start_line": 1, "end_line": 5,
            "content_hash": name, "score": score}


def names_and_scores(chunks):
    return [(c["file_path"], pytest.approx(c["score"])) for c in chunks]


def test_scores_are_brought_to_the_range_0_to_1():
    scores = scale([chunk("a", 25), chunk("b", 15), chunk("c", 5)])
    assert list(scores.values()) == [1, 0.5, 0]
    assert scale([]) == {}
    assert list(scale([chunk("a", 3)]).values()) == [1]


def test_weights_are_used():
    meaning = [chunk("a", 0.9), chunk("b", 0.8), chunk("c", 0.7)]
    words = [chunk("c", 20), chunk("b", 10), chunk("d", 0)]
    result = join_by_score(meaning, words, meaning_share=0.7, limit=10)
    # a: 0.7*1   b: 0.7*0.5 + 0.3*0.5   c: 0.7*0 + 0.3*1   d: 0
    assert names_and_scores(result) == [("a", 0.7), ("b", 0.5), ("c", 0.3), ("d", 0)]


def test_a_chunk_in_both_lists_appears_once():
    result = join_by_score([chunk("a", 1)], [chunk("a", 9)], 0.5, 10)
    assert names_and_scores(result) == [("a", 1.0)]


def test_limit():
    meaning = [chunk("a", 3), chunk("b", 2), chunk("c", 1)]
    assert len(join_by_score(meaning, [], 0.5, 2)) == 2
