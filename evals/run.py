"""Runs every golden question through search and saves the scores.

Run it with:       python -m evals.run E0
Badly worded ones: python -m evals.run E0 vague
                   python -m evals.run E0 vague2
At the very end:   python -m evals.run E0 test
                   python -m evals.run E0 vague_test

Normally it uses only the dev questions. The test questions stay hidden until
the end, so that we cannot tune our search to fit them.

It tests search only. Most versions use no LLM, so they are free and need no API
key. Versions with "expand" or "rewrites" use the LLM to change the question.
"""

import hashlib
import json
import sys
import time

import numpy as np

from codeguide import llm_cache
from codeguide.config import PROJECT_FOLDER, load_config, snapshot_folder, use_version
from codeguide.index.embed import count_tokens
from codeguide.retrieve.expand import get_extra_terms
from codeguide.retrieve.rewrite import get_rewrites
from codeguide.retrieve.search import search
from evals import metrics
from evals.check_golden import (
    GOLDEN_FILE,
    VAGUE_FILE,
    VAGUE_FILE_2,
    check,
    load_questions,
    load_vague_questions,
)

RESULTS_FOLDER = PROJECT_FOLDER / "evals" / "results"
CANDIDATES = 50
TESTS = ["dev", "vague", "vague2", "test", "vague_test"]
SCORES = ["recall@5", "recall@50", "mrr", "ndcg@10", "coverage@4k"]


def get_questions(test):
    """Return the questions of one test, and a code that changes if they change."""
    questions = load_questions()
    files = GOLDEN_FILE.read_bytes()
    if test.startswith("vague"):
        file = VAGUE_FILE_2 if test == "vague2" else VAGUE_FILE
        questions = load_vague_questions(file)
        files += file.read_bytes()

    split = "test" if test.endswith("test") else "dev"
    # Unanswerable questions have no correct chunk, so search cannot be scored.
    chosen = [
        q for q in questions if q["split"] == split and q["type"] != "unanswerable"
    ]
    return chosen, hashlib.sha256(files).hexdigest()[:12]


def score_question(question):
    """Search once and work out every score for this question."""
    llm_cache.time_to_add = 0.0
    start = time.perf_counter()
    chunks = search(question["question"], limit=CANDIDATES)
    seconds = time.perf_counter() - start + llm_cache.time_to_add

    spans = question["gold_spans"]
    row = {
        "id": question["id"],
        "type": question.get("style", question["type"]),
        "recall@5": metrics.recall_at(5, chunks, spans),
        "recall@50": metrics.recall_at(50, chunks, spans),
        "mrr": metrics.reciprocal_rank(chunks, spans),
        "ndcg@10": metrics.ndcg_at(10, chunks, spans),
        "coverage@4k": metrics.coverage(chunks, spans, 4000, count_tokens),
        "seconds": seconds,
        "gold_ranks": [metrics.first_hit_rank(chunks, span) for span in spans],
    }
    # Save what the LLM wrote. The reply is already saved, so this is instant.
    config = load_config()
    if "expand" in config:
        row["extra_terms"] = get_extra_terms(question["question"])
    elif "rewrites" in config:
        row["rewrites"] = get_rewrites(question["question"])
    return row


def average(rows):
    return {name: float(np.mean([row[name] for row in rows])) for name in SCORES}


def print_table(rows):
    print(f"\n{'':<14}{'questions':>10}" + "".join(f"{name:>13}" for name in SCORES))
    types = list(dict.fromkeys(row["type"] for row in rows))
    for name in types + ["ALL"]:
        group = [row for row in rows if name in (row["type"], "ALL")]
        scores = average(group)
        numbers = "".join(f"{scores[s]:>13.3f}" for s in SCORES)
        print(f"{name:<14}{len(group):>10}{numbers}")


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit("Say which version to test: python -m evals.run E0")
    name = sys.argv[1]
    test = sys.argv[2] if len(sys.argv) == 3 else "dev"
    if test not in TESTS:
        sys.exit(f"The second word can only be one of: {', '.join(TESTS)}")
    use_version(name)

    config = load_config()
    check(load_questions(), snapshot_folder(config))
    answerable, questions_code = get_questions(test)

    search("warm up")  # loads the model, so it does not count in the first timing
    rows = [score_question(q) for q in answerable]
    seconds = [row["seconds"] for row in rows]
    verified = sum(q["verified_by_me"] for q in answerable)

    result = {
        "name": name,
        "split": test,
        "commit": config["repo"]["commit"],
        "golden_file": questions_code,
        "questions": len(rows),
        "verified_questions": verified,
        "config": config,
        "average": average(rows),
        "p50_seconds": float(np.percentile(seconds, 50)),
        "p95_seconds": float(np.percentile(seconds, 95)),
        "rows": rows,
    }
    RESULTS_FOLDER.mkdir(exist_ok=True)
    file = RESULTS_FOLDER / f"{name}_{test}.json"
    file.write_text(json.dumps(result, indent=2), encoding="utf-8")

    print_table(rows)
    print(f"\nSearch time: usually {result['p50_seconds']:.2f}s, "
          f"slow ones {result['p95_seconds']:.2f}s")

    missed = [row for row in rows if row["recall@5"] < 1]
    print(f"\nNot fully found in the top 5: {len(missed)}")
    for row in missed:
        print(f"  {row['id']:<12} correct places were at rank {row['gold_ranks']}")

    if verified < len(rows):
        print(f"\nNOT FINAL: you have verified {verified} of {len(rows)} questions.")
    print(f"Saved to {file.relative_to(PROJECT_FOLDER)}")


if __name__ == "__main__":
    main()
