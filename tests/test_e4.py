"""Checks for E4: reordering the results."""

from codeguide.retrieve import rerank as rerank_module


def make_chunks(names):
    return [
        {"content": n, "file_path": "a.py", "symbol": None, "symbol_type": "file",
         "score": 0}
        for n in names
    ]


def fake_scores(model_name, question, texts):
    """Pretend the reranker likes chunks that contain the question."""
    return [1.0 if question in text else 0.0 for text in texts]


def test_best_chunk_moves_to_the_top(monkeypatch):
    monkeypatch.setattr(rerank_module, "get_scores", fake_scores)
    chunks = make_chunks(["one", "two", "three", "four"])
    result = rerank_module.rerank("three", chunks, "any", how_many=3)
    assert [c["content"] for c in result] == ["three", "one", "two", "four"]


def test_chunks_below_the_limit_are_not_touched(monkeypatch):
    monkeypatch.setattr(rerank_module, "get_scores", fake_scores)
    chunks = make_chunks(["one", "two", "three", "four"])
    result = rerank_module.rerank("four", chunks, "any", how_many=3)
    assert [c["content"] for c in result] == ["one", "two", "three", "four"]
