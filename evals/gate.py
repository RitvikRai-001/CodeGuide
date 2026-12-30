"""Decides if a new version is really better, or just lucky.

We use it from Phase 3, when there are two versions to compare.
"""

import numpy as np


def verdict(old_scores, new_scores, min_gain=0.03, min_net_wins=5):
    """Compare two versions. Both lists: one score per question, same order."""
    if len(old_scores) != len(new_scores):
        raise ValueError("Both versions must be tested on the same questions.")

    change = np.array(new_scores, dtype=float) - np.array(old_scores, dtype=float)
    wins = (change > 0).sum()
    losses = (change < 0).sum()

    # Pick questions at random 10,000 times and look at the average change.
    # If it is nearly always above 0, the gain is probably not luck.
    random = np.random.default_rng(7)  # fixed, so we get the same result each time
    samples = random.choice(change, size=(10_000, len(change))).mean(axis=1)
    low, high = np.percentile(samples, [5, 95])

    if change.mean() >= min_gain and wins - losses >= min_net_wins and low > 0:
        return "PASS"
    elif high < min_gain:
        return "FAIL"
    else:
        return "INCONCLUSIVE"
