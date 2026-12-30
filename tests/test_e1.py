"""Checks for E1: cutting by structure, and comparing two versions."""

from codeguide.ingest.chunk_structure import cut_file
from evals.compare import decide, find_problems


def count_words(text):
    return len(text.split())


CODE = """import os

# Says hello.
@decorator
def hello():
    return 1

class Big:
    x = 1

    def one(self):
        return 1

    def two(self):
        return 2
"""

DOCS = """# Title

Intro text here.

## First

```bash
# not a heading
```

### Inner

More text here.
"""


def names(chunks):
    return [(c["symbol"], c["start_line"], c["end_line"]) for c in chunks]


def test_small_file_stays_whole():
    chunks = cut_file(CODE, "code", 1000, count_words)
    assert len(chunks) == 1
    assert chunks[0]["symbol_type"] == "file"


def test_code_is_cut_by_function_and_method():
    chunks = cut_file(CODE, "code", 9, count_words)
    assert names(chunks) == [
        (None, 1, 2),        # the import
        ("hello", 3, 6),     # with its comment and decorator
        ("Big", 8, 10),      # the top of the class
        ("Big.one", 11, 12),
        ("Big.two", 14, 15),
    ]


def test_docs_are_cut_by_heading():
    chunks = cut_file(DOCS, "docs", 9, count_words)
    assert names(chunks) == [
        ("Title", 1, 4),
        ("Title > First", 5, 10),
        ("Title > First > Inner", 11, 14),
    ]


def make_result(recall, seconds=0.1):
    rows = [{"type": "docs", "recall@5": recall}]
    return {"rows": rows, "average": {"recall@5": recall}, "p95_seconds": seconds}


def test_getting_worse_is_a_problem():
    assert find_problems(make_result(0.5), make_result(0.5)) == []
    assert find_problems(make_result(0.5), make_result(0.3))
    assert find_problems(make_result(0.5), make_result(0.5, seconds=9))


def test_decide():
    assert decide("PASS", []) == "ADOPT"
    assert decide("PASS", ["slow"]) == "REJECT"
    assert decide("INCONCLUSIVE", []) == "INCONCLUSIVE"
