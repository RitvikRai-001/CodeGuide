"""Checks for E8: rewriting the question and joining the results."""

import json
import sys

import pytest

from codeguide import config, llm_cache
from codeguide.retrieve import rewrite, search
from codeguide.retrieve.rewrite import join_questions, read_rewrites
from evals import compare
from evals.check_golden import VAGUE_FILE_2, load_vague_questions


@pytest.fixture
def use_e8():
    config.use_version("E8")
    yield
    config.use_version(None)


def make_chunk(name, score):
    return {
        "file_path": name,
        "start_line": 1,
        "end_line": 9,
        "content_hash": name,
        "score": score,
    }


def test_reading_the_rewrites():
    assert read_rewrites("How do I A?\n\nHow do I B?", 3) == ["How do I A?", "How do I B?"]
    assert read_rewrites('1. First?\n2) Second?\n- "Third?"', 3) == ["First?", "Second?", "Third?"]
    assert read_rewrites("422 error?", 3) == ["422 error?"]
    assert read_rewrites("a\nb\nc\nd", 3) == ["a", "b", "c"]
    assert read_rewrites("", 3) == []


def test_own_question_counts_half():
    own = [make_chunk("a", 1.0), make_chunk("b", 0.4)]
    others = [[make_chunk("b", 1.0)], [make_chunk("b", 1.0), make_chunk("c", 1.0)]]
    result = join_questions(own, others, own_share=0.5)
    scores = {c["file_path"]: round(c["score"], 3) for c in result}
    assert scores == {"b": 0.7, "a": 0.5, "c": 0.25}
    assert [c["file_path"] for c in result] == ["b", "a", "c"]


def test_no_rewrites_gives_the_normal_result():
    own = [make_chunk("a", 1.0)]
    assert join_questions(own, [], own_share=0.5) == own


def test_every_rewrite_is_searched(use_e8, monkeypatch):
    asked = []

    def fake_find(question, limit, config):
        asked.append(question)
        return [make_chunk(question, 1.0)]

    monkeypatch.setattr(search, "find_chunks", fake_find)
    monkeypatch.setattr(rewrite, "ask_with_cache", lambda messages, llm: "x?\ny?\nz?")
    chunks = search.search("mine?", limit=2)
    assert asked == ["mine?", "x?", "y?", "z?"]
    assert len(chunks) == 2
    assert chunks[0]["file_path"] == "mine?"


def test_rewrites_use_the_small_llm(use_e8, tmp_path, monkeypatch):
    used = []

    def fake_llm(messages, max_retries, llm=None):
        used.append(llm)
        assert "fastapi" in messages[0]["content"]
        return "x?"

    monkeypatch.setattr(llm_cache, "CACHE_FOLDER", tmp_path)
    monkeypatch.setattr(llm_cache, "ask_llm", fake_llm)
    assert rewrite.get_rewrites("mine?") == ["x?"]
    assert used == ["groq_small"]


def test_normal_questions_are_skipped_after_a_miss(tmp_path, monkeypatch, capsys):
    # E8 has no result for the normal questions here, and must not ask for one.
    scores = {"recall@5": 0.0, "recall@50": 0.0, "mrr": 0.0, "ndcg@10": 0.0, "coverage@4k": 0.0}
    rows = [{"id": str(i), "type": "vague", **scores} for i in range(10)]
    for name in ("E2", "E8"):
        result = {
            "name": name, "commit": "c", "golden_file": "g", "split": "vague2",
            "average": scores, "rows": rows, "p95_seconds": 1.0,
        }
        (tmp_path / f"{name}_vague2.json").write_text(json.dumps(result))
    monkeypatch.setattr(compare, "RESULTS_FOLDER", tmp_path)
    monkeypatch.setattr(sys, "argv", ["compare", "E8"])
    compare.main()
    config.use_version(None)
    printed = capsys.readouterr().out
    assert "not needed" in printed
    assert "VERDICT: REJECT" in printed


def test_new_vague_questions():
    first = load_vague_questions()
    new = load_vague_questions(VAGUE_FILE_2)
    assert len(new) == 47
    assert all(q["split"] == "dev" and q["gold_spans"] for q in new)
    # No question is used in both tests.
    assert not {q["twin_of"] for q in first} & {q["twin_of"] for q in new}
