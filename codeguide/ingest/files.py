"""Decides which downloaded files we will use."""

from pathlib import Path


def get_source_type(path):
    """Return 'code', 'docs' or None. None means we do not use this file."""
    if path.endswith(".py"):
        return "code"
    elif path.endswith(".md"):
        return "docs"
    else:
        return None


def is_left_out(path, leave_out):
    """True if the path contains any text from the leave_out list."""
    for text in leave_out:
        if text in path:
            return True
    return False


def list_files(folder, leave_out):
    """Return two lists: the files we use and the files we skip."""
    folder = Path(folder)
    if not folder.exists():
        raise FileNotFoundError(
            "FastAPI is not downloaded yet. Run: python -m codeguide.setup_corpus"
        )

    used = []
    skipped = []

    for file in sorted(folder.rglob("*")):
        if not file.is_file():
            continue

        # as_posix gives "a/b.py" on Windows too, instead of "a\b.py"
        path = file.relative_to(folder).as_posix()
        source_type = get_source_type(path)
        is_empty = file.stat().st_size == 0

        if source_type is None or is_empty or is_left_out(path, leave_out):
            skipped.append(path)
        else:
            used.append({"file_path": path, "source_type": source_type})

    return used, skipped
