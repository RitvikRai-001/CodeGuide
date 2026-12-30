"""Small checks for Phase 1. No internet, Qdrant or API key needed."""

from codeguide.answer.citations import check_answer
from codeguide.answer.prompt import build_messages
from codeguide.index.build import add_details, get_parent_folders
from codeguide.ingest.chunk_naive import cut_into_chunks


def count_words(text):
    """A simple stand-in for the real token counter."""
    return len(text.split())


CHUNK = {"file_path": "a.py", "start_line": 5, "end_line": 9, "content": "x = 1"}


def test_chunks_have_correct_lines():
    text = "one two\nthree four\nfive six"
    chunks = cut_into_chunks(text, 4, count_words)
    assert [(c["start_line"], c["end_line"]) for c in chunks] == [(1, 2), (3, 3)]
    assert chunks[0]["content"] == "one two\nthree four"


def test_no_text_is_lost_and_no_chunk_is_too_big():
    text = "\n".join(f"line number {i}" for i in range(100))
    chunks = cut_into_chunks(text, 10, count_words)
    assert "\n".join(c["content"] for c in chunks) == text
    assert all(count_words(c["content"]) <= 10 for c in chunks)


def test_very_long_line_is_split():
    chunks = cut_into_chunks("word " * 50, 10, count_words)
    assert len(chunks) > 1
    assert all(count_words(c["content"]) <= 10 for c in chunks)
    assert all(c["start_line"] == 1 and c["end_line"] == 1 for c in chunks)


def test_blank_file_gives_no_chunks():
    assert cut_into_chunks("\n\n", 10, count_words) == []


def test_chunk_id_is_stable_and_unique():
    file = {"file_path": "a/b.py", "source_type": "code"}
    first = add_details(CHUNK, 0, file, "abc")
    again = add_details(CHUNK, 0, file, "abc")
    second = add_details(CHUNK, 1, file, "abc")
    assert first["id"] == again["id"]
    assert first["id"] != second["id"]


def test_parent_folders():
    assert get_parent_folders("a/b/c.py") == ["a", "a/b"]


def test_prompt_shows_source_and_lines():
    messages = build_messages("What is x?", [CHUNK])
    assert "[S1] a.py lines 5-9" in messages[1]["content"]


def test_good_answer_keeps_its_source():
    result = check_answer("x is 1 [S1].", [CHUNK])
    assert result["answered"]
    assert result["sources"][0]["file_path"] == "a.py"


def test_bad_answers_are_refused():
    assert not check_answer("NOT_FOUND", [CHUNK])["answered"]
    assert not check_answer("x is 1.", [CHUNK])["answered"]        # no source
    assert not check_answer("x is 1 [S7].", [CHUNK])["answered"]   # fake source


def test_code_in_answer_is_not_mistaken_for_a_source():
    assert not check_answer("Use items[1].", [CHUNK])["answered"]


def test_refusal_keeps_what_the_llm_wrote():
    result = check_answer("x is 1.", [CHUNK])
    assert result["llm_text"] == "x is 1."
    assert "x is 1." not in result["answer"]
