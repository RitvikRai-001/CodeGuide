"""Checks the golden questions and shows the lines that prove each answer.

Check them all:   python -m evals.check_golden
Read one:         python -m evals.check_golden lookup-001
"""

import sys
from collections import Counter

import yaml

from codeguide.config import PROJECT_FOLDER, load_config, snapshot_folder

GOLDEN_FILE = PROJECT_FOLDER / "evals" / "golden" / "questions_v1.yaml"
VAGUE_FILE = PROJECT_FOLDER / "evals" / "golden" / "vague_v1.yaml"
VAGUE_FILE_2 = PROJECT_FOLDER / "evals" / "golden" / "vague_v2.yaml"
TYPES = ["single_file", "docs", "multi_hop", "issue", "unanswerable"]


def load_questions():
    return yaml.safe_load(GOLDEN_FILE.read_text(encoding="utf-8"))


def load_vague_questions(file=VAGUE_FILE):
    """The badly worded twins. Each one gets the proof lines of its original."""
    originals = {q["id"]: q for q in load_questions()}
    questions = []
    for twin in yaml.safe_load(file.read_text(encoding="utf-8")):
        original = originals[twin["twin_of"]]
        if twin["split"] != original["split"]:
            raise ValueError(f"{twin['id']}: must have the same split as its original")
        questions.append({**original, **twin})
    return questions


def read_span(folder, span):
    """Return the lines of one gold span, with line numbers."""
    lines = (folder / span["file_path"]).read_text(encoding="utf-8").split("\n")
    start, end = span["start_line"], span["end_line"]
    if not 1 <= start <= end <= len(lines):
        raise ValueError(f"Bad line numbers: {span}")
    return [f"{n}: {lines[n - 1]}" for n in range(start, end + 1)]


def check(questions, folder):
    """Stop with an error if anything is wrong."""
    ids = [q["id"] for q in questions]
    if len(ids) != len(set(ids)):
        raise ValueError("Two questions have the same id.")

    for q in questions:
        if q["type"] not in TYPES:
            raise ValueError(f"{q['id']}: unknown type {q['type']}")
        if q["split"] not in ["dev", "test"]:
            raise ValueError(f"{q['id']}: split must be dev or test")

        has_spans = len(q["gold_spans"]) > 0
        should_have_spans = q["type"] != "unanswerable"
        if has_spans != should_have_spans:
            raise ValueError(f"{q['id']}: gold_spans do not fit the type")

        for span in q["gold_spans"]:
            read_span(folder, span)


def show(question, folder):
    print(f"\n{question['id']} ({question['type']})")
    print(f"Question: {question['question']}")
    print(f"Answer:   {question['answer']}")
    for span in question["gold_spans"]:
        print(f"\n--- {span['file_path']}")
        print("\n".join(read_span(folder, span)))


def main():
    questions = load_questions()
    folder = snapshot_folder(load_config())
    check(questions, folder)

    if len(sys.argv) == 2:
        for question in questions:
            if question["id"] == sys.argv[1]:
                show(question, folder)
                return
        sys.exit(f"No question with id {sys.argv[1]}")

    print("All questions are valid.")
    for name, count in Counter(q["type"] for q in questions).items():
        print(f"  {name:<13} {count}")
    splits = Counter(q["split"] for q in questions)
    verified = sum(q["verified_by_me"] for q in questions)
    print(f"  Total: {len(questions)} ({splits['dev']} dev, {splits['test']} test)")
    print(f"  Verified by you: {verified}")


if __name__ == "__main__":
    main()
