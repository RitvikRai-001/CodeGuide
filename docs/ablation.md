# Results

One row for each version. We never delete a row, even if the version failed.
The full scores for each question are in `evals/results`.

**These are provisional.** They use 87 dev questions, and 26 are checked by a person so far.

FastAPI commit: `86ea601`. Golden file: `cf00a47e9f95`.
Rows can be compared only if they use the same golden file.

| Version | What changed | Recall@5 | Recall@50 | MRR | nDCG@10 | Coverage@4k | Slow search (p95) | Verdict |
|---|---|---|---|---|---|---|---|---|
| E0 | Simple chunks + dense search | 0.519 | 0.803 | 0.404 | 0.430 | 0.616 | 0.12s | Baseline |
| E1 | Cut by function and heading (tree-sitter) | 0.511 | 0.789 | 0.447 | 0.447 | 0.617 | 0.11s | Inconclusive |
| E2 | Same cutting, with file and name on each chunk | 0.661 | 0.841 | 0.518 | 0.534 | 0.705 | 0.10s | **Adopted** (beat E0) |
| E3 | Dense + BM25, joined with RRF | 0.611 | 0.885 | 0.545 | 0.550 | 0.786 | 0.10s | Rejected (against E2) |
| E4 | Hybrid + bge-reranker-base | 0.596 | 0.885 | 0.498 | 0.530 | 0.772 | 28.92s | Rejected (against E2) |
| E4_small | Hybrid + small MiniLM reranker | 0.674 | 0.885 | 0.517 | 0.546 | 0.766 | 2.50s | Inconclusive (against E2) |
| E4_dense | Dense only + small MiniLM reranker | 0.621 | 0.841 | 0.499 | 0.521 | 0.701 | 2.19s | Only to explain E4 |
| E11_k2 | Hybrid, RRF with k = 2 | 0.649 | 0.885 | 0.546 | 0.561 | 0.792 | 0.11s | Rejected (against E2) |
| E11_s50 | Hybrid, scores joined 50/50 | 0.628 | 0.875 | 0.572 | 0.589 | 0.787 | 0.12s | Rejected (against E2) |
| E11_s70 | Hybrid, scores joined 70/30 | 0.667 | 0.887 | 0.562 | 0.571 | 0.766 | 0.12s | Rejected (tie with E2) |
