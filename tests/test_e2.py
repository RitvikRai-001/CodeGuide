"""Checks for E2: the header on top of each chunk."""

from codeguide.ingest.header import text_to_embed

METHOD = {
    "file_path": "fastapi/security/oauth2.py",
    "symbol": "OAuth2PasswordBearer.__call__",
    "symbol_type": "method",
    "content": "return param",
}


def test_header_has_file_and_name():
    assert text_to_embed(METHOD, with_header=True) == (
        "File: fastapi/security/oauth2.py\n"
        "Method: OAuth2PasswordBearer.__call__\n\n"
        "return param"
    )


def test_no_header_for_older_versions():
    assert text_to_embed(METHOD, with_header=False) == "return param"


def test_whole_file_has_only_the_file_line():
    whole_file = {**METHOD, "symbol": None, "symbol_type": "file"}
    assert text_to_embed(whole_file, True) == (
        "File: fastapi/security/oauth2.py\n\nreturn param"
    )


def test_original_text_is_not_changed():
    text_to_embed(METHOD, with_header=True)
    assert METHOD["content"] == "return param"
