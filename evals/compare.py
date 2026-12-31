"""Compares a new version with the one it must beat, and gives a verdict.

Run it with:  python -m evals.compare E1

It uses the questions named in test_on in config.yaml. To see the scores on
other questions:  python -m evals.compare E8 vague
"""

import json
import sys

import numpy as np

from codeguide.config import load_config, use_version
from evals.gate import verdict
from evals.run import RESULTS_FOLDER, SCORES

MAX_SECONDS = 3.0        # slow searches (p95) must stay under this
MAX_DROP_RECALL = 0.01   # recall@5 over all questions may not drop more
MAX_DROP_TYPE = 0.10     # recall@5 of one question type may not drop more


def load_result(name, test):
    file = RESULTS_FOLDER / f"{name}_{test}.json"
    if not file.exists():
        sys.exit(f"No result for {name}. Run: python -m evals.run {name} {test}")
    return json.loads(file.read_text(encoding="utf-8"))


def check_same_test(old, new):
    """Scores can be compared only if both versions took the same test."""
    for key in ["commit", "golden_file", "split"]:
        if old[key] != new[key]:
            sys.exit(f"Not comparable: {key} is different. Run both versions again.")
    if [r["id"] for r in old["rows"]] != [r["id"] for r in new["rows"]]:
        sys.exit("Not comparable: the questions are different.")


def get_scores(result, score, question_type=None):
    rows = result["rows"]
    if question_type:
        rows = [row for row in rows if row["type"] == question_type]
    return [row[score] for row in rows]


def find_problems(old, new):
    """Check that nothing important got worse."""
    problems = []

    drop = old["average"]["recall@5"] - new["average"]["recall@5"]
    if drop > MAX_DROP_RECALL:
        problems.append(f"recall@5 dropped by {drop:.3f}")

    for name in sorted({row["type"] for row in old["rows"]}):
        before = np.mean(get_scores(old, "recall@5", name))
        after = np.mean(get_scores(new, "recall@5", name))
        if before - after > MAX_DROP_TYPE:
            problems.append(f"recall@5 of {name} dropped by {before - after:.3f}")

    if new["p95_seconds"] > MAX_SECONDS:
        problems.append(f"search is too slow: {new['p95_seconds']:.2f}s")
    return problems


def find_pair(config, test):
    """Load the results of both versions for one test."""
    old = load_result(config["beat"], test)
    new = load_result(config["version"], test)
    check_same_test(old, new)
    return old, new


def decide(gate_result, problems):
    if gate_result == "FAIL" or problems:
        return "REJECT"
    elif gate_result == "PASS":
        return "ADOPT"
    else:
        return "INCONCLUSIVE"


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit("Say which version to check: python -m evals.compare E1")
    use_version(sys.argv[1])
    config = load_config()
    if "beat" not in config:
        sys.exit("This version has nothing to beat.")

    test = config.get("test_on", "dev")
    if len(sys.argv) == 3:
        test = sys.argv[2]
    old, new = find_pair(config, test)

    print(f"\nDecided on the {test} questions ({len(new['rows'])}).")
    print(f"{'':<14}{old['name']:>8}{new['name']:>8}{'change':>9}")
    for score in SCORES:
        before, after = old["average"][score], new["average"][score]
        mark = "  <- main score" if score == config["main_score"] else ""
        print(f"{score:<14}{before:>8.3f}{after:>8.3f}{after - before:>+9.3f}{mark}")

    before = get_scores(old, config["main_score"])
    after = get_scores(new, config["main_score"])
    better = sum(b > a for a, b in zip(before, after))
    worse = sum(b < a for a, b in zip(before, after))
    print(f"\nOn the main score: {better} questions better, {worse} worse.")

    problems = find_problems(old, new)
    gate_result = verdict(before, after)
    if test != "dev" and (gate_result != "PASS" or problems):
        print("It did not pass here, so the normal questions are not needed.")
    elif test != "dev":
        # It must not get worse on the normal questions either.
        normal_old, normal_new = find_pair(config, "dev")
        change = normal_new["average"]["recall@5"] - normal_old["average"]["recall@5"]
        print(f"On the normal questions, recall@5 changed by {change:+.3f}.")
        for problem in find_problems(normal_old, normal_new):
            problems.append(f"normal questions: {problem}")
    for problem in problems:
        print(f"Problem: {problem}")

    print(f"Gate: {gate_result}")
    print(f"VERDICT: {decide(gate_result, problems)}")


if __name__ == "__main__":
    main()
