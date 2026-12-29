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


def list_files(folder):
    """Return two lists: the files we use and the files we skip."""
    folder = Path(folder)
    used = []
    skipped = []

    for file in sorted(folder.rglob("*")):
        if not file.is_file():
            continue

        # as_posix gives "a/b.py" on Windows too, instead of "a\b.py"
        path = file.relative_to(folder).as_posix()
        source_type = get_source_type(path)

        if source_type:
            used.append({"file_path": path, "source_type": source_type})
        else:
            skipped.append(path)

    return used, skipped
