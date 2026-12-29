"""Small checks for Phase 0. They do not need the internet."""

from codeguide.github.client import is_wanted
from codeguide.ingest.files import get_source_type, is_left_out, list_files

FOLDERS = ["fastapi", "docs/en", "docs_src"]


def test_keeps_only_chosen_folders():
    assert is_wanted("fastapi/routing.py", FOLDERS)
    assert is_wanted("docs/en/docs/index.md", FOLDERS)
    assert not is_wanted("docs/fr/docs/index.md", FOLDERS)
    assert not is_wanted("tests/test_app.py", FOLDERS)
    assert not is_wanted("fastapi/../secret.py", FOLDERS)


def test_source_type():
    assert get_source_type("fastapi/routing.py") == "code"
    assert get_source_type("docs/en/docs/index.md") == "docs"
    assert get_source_type("docs/en/logo.png") is None


def test_list_files_reports_skipped_files(tmp_path):
    (tmp_path / "app.py").write_text("x = 1")
    (tmp_path / "logo.png").write_text("not code")
    (tmp_path / "empty.py").write_text("")
    (tmp_path / "old_app.py").write_text("x = 1")
    used, skipped = list_files(tmp_path, ["old_"])
    assert used == [{"file_path": "app.py", "source_type": "code"}]
    assert skipped == ["empty.py", "logo.png", "old_app.py"]


def test_left_out():
    leave_out = ["_non_an"]
    assert is_left_out("docs_src/security/tutorial001_non_an.py", leave_out)
    assert not is_left_out("docs_src/security/tutorial001.py", leave_out)
