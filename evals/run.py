"""Runs every golden question through search and saves the scores.

Run it with:       python -m evals.run E0
At the very end:   python -m evals.run E0 test

Normally it uses only the dev questions. The test questions stay hidden until
the end, so that we cannot tune our search to fit them.

It tests search only. No LLM is used, so it is free and needs no API key.
"""

import hashlib
import json
import sys
import time

import numpy as np

from codeguide.config import PROJECT_FOLDER, load_config, snapshot_folder, use_version
from codeguide.index.embed import count_tokens
from codeguide.retrieve.search import search
from evals import metrics
from evals.check_golden import GOLDEN_FILE, check, load_questions

RESULTS_FOLDER = PROJECT_FOLDER / "evals" / "results"
CANDIDATES = 50
SCORES = ["recall@5", "recall@50", "mrr", "ndcg@10", "coverage@4k"]


def score_question(question):
    """Search once and work out every score for this question."""
    start = time.perf_counter()
    chunks = search(question["question"], limit=CANDIDATES)
    seconds = time.perf_counter() - start

    spans = question["gold_spans"]
    return {
        "id": question["id"],
        "type": question["type"],
        "recall@5": metrics.recall_at(5, chunks, spans),
        "recall@50": metrics.recall_at(50, chunks, spans),
        "mrr": metrics.reciprocal_rank(chunks, spans),
        "ndcg@10": metrics.ndcg_at(10, chunks, spans),
        "coverage@4k": metrics.coverage(chunks, spans, 4000, count_tokens),
        "seconds": seconds,
        "gold_ranks": [metrics.first_hit_rank(chunks, span) for span in spans],
    }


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
    split = "dev"
    if len(sys.argv) == 3:
        if sys.argv[2] != "test":
            sys.exit('The second word can only be "test".')
        split = "test"
    use_version(name)

    config = load_config()
    questions = load_questions()
    check(questions, snapshot_folder(config))

    # Unanswerable questions have no correct chunk, so search cannot be scored.
    answerable = [
        q for q in questions if q["split"] == split and q["type"] != "unanswerable"
    ]

    search("warm up")  # loads the model, so it does not count in the first timing
    rows = [score_question(q) for q in answerable]
    seconds = [row["seconds"] for row in rows]
    verified = sum(q["verified_by_me"] for q in answerable)

    result = {
        "name": name,
        "split": split,
        "commit": config["repo"]["commit"],
        "golden_file": hashlib.sha256(GOLDEN_FILE.read_bytes()).hexdigest()[:12],
        "questions": len(rows),
        "verified_questions": verified,
        "config": config,
        "average": average(rows),
        "p50_seconds": float(np.percentile(seconds, 50)),
        "p95_seconds": float(np.percentile(seconds, 95)),
        "rows": rows,
    }
    RESULTS_FOLDER.mkdir(exist_ok=True)
    file = RESULTS_FOLDER / f"{name}_{split}.json"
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
