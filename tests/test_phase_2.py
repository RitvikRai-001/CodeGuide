"""Checks the scores with small examples you can work out by hand."""

import pytest

from evals import metrics
from evals.gate import verdict


def chunk(file, start, end, content="one two"):
    return {"file_path": file, "start_line": start, "end_line": end, "content": content}


def span(file, start, end):
    return {"file_path": file, "start_line": start, "end_line": end}


WRONG = chunk("other.py", 1, 10)
RIGHT_A = chunk("a.py", 1, 10)
RIGHT_B = chunk("b.py", 1, 10)
GOLD_A = span("a.py", 1, 10)
GOLD_B = span("b.py", 1, 10)


def test_hit_needs_half_of_the_shorter_one():
    assert metrics.is_hit(chunk("a.py", 1, 100), span("a.py", 50, 55))   # span inside
    assert metrics.is_hit(chunk("a.py", 1, 10), span("a.py", 6, 15))     # half
    assert not metrics.is_hit(chunk("a.py", 1, 10), span("a.py", 9, 18))  # too little
    assert not metrics.is_hit(chunk("b.py", 1, 10), span("a.py", 1, 10))  # other file


def test_correct_chunk_at_rank_7():
    chunks = [WRONG] * 6 + [RIGHT_A]
    assert metrics.recall_at(5, chunks, [GOLD_A]) == 0
    assert metrics.recall_at(8, chunks, [GOLD_A]) == 1
    assert metrics.reciprocal_rank(chunks, [GOLD_A]) == pytest.approx(1 / 7)


def test_two_correct_places_and_one_found():
    chunks = [WRONG, RIGHT_A, WRONG]
    assert metrics.recall_at(5, chunks, [GOLD_A, GOLD_B]) == 0.5
    assert metrics.reciprocal_rank(chunks, [GOLD_A, GOLD_B]) == 0.5


def test_nothing_found():
    assert metrics.recall_at(5, [WRONG], [GOLD_A]) == 0
    assert metrics.reciprocal_rank([WRONG], [GOLD_A]) == 0
    assert metrics.ndcg_at(10, [WRONG], [GOLD_A]) == 0


def test_ndcg_likes_a_higher_position():
    assert metrics.ndcg_at(10, [RIGHT_A, RIGHT_B], [GOLD_A, GOLD_B]) == pytest.approx(1)
    top = metrics.ndcg_at(10, [RIGHT_A, WRONG, WRONG], [GOLD_A])
    low = metrics.ndcg_at(10, [WRONG, WRONG, RIGHT_A], [GOLD_A])
    assert top == 1
    assert low == pytest.approx(0.5)  # 1 / log2(3 + 1)


def test_coverage_stops_when_the_space_is_full():
    def count_words(text):
        return len(text.split())

    chunks = [WRONG, chunk("a.py", 1, 5)]  # 2 words each, and half the gold lines
    assert metrics.coverage(chunks, [GOLD_A], 4, count_words) == 0.5
    assert metrics.coverage(chunks, [GOLD_A], 3, count_words) == 0


def test_gate():
    old = [0] * 87
    assert verdict(old, [1] * 9 + [0] * 78) == "PASS"
    assert verdict(old, old) == "FAIL"
    assert verdict(old, [1] * 3 + [0] * 84) == "INCONCLUSIVE"  # 3 wins may be luck
