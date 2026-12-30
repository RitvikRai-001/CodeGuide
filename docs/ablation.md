# Results

One row for each version. We never delete a row, even if the version failed.
The full scores for each question are in `evals/results`.

**These are provisional.** They use 26 questions, and 0 are checked by a person so far.

FastAPI commit: `86ea601`. Golden file: `aa0209c203f3`.
Rows can be compared only if they use the same golden file.

| Version | What changed | Recall@5 | Recall@50 | MRR | nDCG@10 | Coverage@4k | Slow search (p95) | Verdict |
|---|---|---|---|---|---|---|---|---|
| E0 | Simple chunks + dense search | 0.494 | 0.814 | 0.354 | 0.386 | 0.622 | 0.11s | Baseline |
