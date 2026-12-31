"""Checks for E13: matching the training questions to our chunks."""

import json
from collections import defaultdict

import pytest
import yaml

pytest.importorskip("datasets")  # only needed for training, not for the app

from evals.check_golden import GOLDEN_FILE  # noqa: E402
from finetune.train import PAIRS_FILE, add_chunks, find_chunk, shared_lines  # noqa: E402


def make_place(start, end, file_path="a.py"):
    return {"file_path": file_path, "start_line": start, "end_line": end}


def test_finds_the_chunk_with_the_most_shared_lines():
    chunks = [make_place(1, 10), make_place(11, 30), make_place(11, 30, "b.py")]
    assert find_chunk(chunks, make_place(9, 25)) == chunks[1]
    assert find_chunk(chunks, make_place(1, 5, "c.py")) is None


def test_golden_chunks_are_never_used():
    chunks = [make_place(1, 10), make_place(11, 20)]
    result = add_chunks(chunks, chunks, golden_spans=[make_place(10, 10)])
    assert [pair["chunk"] for pair in result] == [chunks[1]]


def test_pairs_file():
    pairs = [json.loads(line) for line in PAIRS_FILE.read_text(encoding="utf-8").splitlines()]
    questions = [pair["question"].lower() for pair in pairs]
    assert len(questions) == len(set(questions))

    golden = yaml.safe_load(GOLDEN_FILE.read_text(encoding="utf-8"))
    spans = [span for question in golden for span in question["gold_spans"]]
    assert not any(shared_lines(pair, span) for pair in pairs for span in spans)

    # All questions of one chunk must be in the same split.
    splits = defaultdict(set)
    for pair in pairs:
        splits[(pair["file_path"], pair["start_line"])].add(pair["split"])
    assert all(len(names) == 1 for names in splits.values())
