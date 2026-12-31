"""Checks for E7: extra words, the LLM cache and the vague questions."""

from collections import Counter

import httpx
from openai import APIConnectionError

from codeguide import llm_cache
from codeguide.retrieve.expand import add_extra_words, read_terms
from evals.check_golden import load_vague_questions


def test_reading_the_reply():
    assert read_terms("token, current user, OAuth2") == ["token", "current user", "OAuth2"]
    assert read_terms('- token\n- "session"\n') == ["token", "session"]
    assert read_terms("a, a, b") == ["a", "b"]
    assert len(read_terms("a,b,c,d,e,f,g,h")) == 6
    assert read_terms("") == []


def test_own_words_keep_their_full_weight():
    own = {1: 1.0, 2: 1.0}
    extra = {2: 1.0, 3: 1.0}
    assert add_extra_words(own, extra) == {1: 1.0, 2: 1.0, 3: 0.5}


def test_llm_is_asked_only_once(tmp_path, monkeypatch):
    asked = []

    def fake_llm(messages, max_retries, llm=None):
        asked.append(messages)
        return "reply"

    monkeypatch.setattr(llm_cache, "CACHE_FOLDER", tmp_path)
    monkeypatch.setattr(llm_cache, "ask_llm", fake_llm)
    monkeypatch.setattr(llm_cache, "time_to_add", 0.0)

    messages = [{"role": "user", "content": "hello"}]
    assert llm_cache.ask_with_cache(messages) == "reply"
    assert llm_cache.time_to_add == 0
    assert llm_cache.ask_with_cache(messages) == "reply"
    assert llm_cache.time_to_add > 0
    assert len(asked) == 1


def test_vague_questions():
    questions = load_vague_questions()
    assert Counter(q["split"] for q in questions) == {"dev": 40, "test": 20}
    assert len({q["id"] for q in questions}) == 60
    assert all(q["gold_spans"] for q in questions)


def test_dropped_connection_is_tried_again(monkeypatch):
    tries = []

    def fake_llm(messages, max_retries, llm=None):
        tries.append(1)
        if len(tries) == 1:
            raise APIConnectionError(request=httpx.Request("POST", "http://test"))
        return "reply"

    monkeypatch.setattr(llm_cache, "ask_llm", fake_llm)
    monkeypatch.setattr(llm_cache, "WAIT_SECONDS", 0.05)
    monkeypatch.setattr(llm_cache, "time_to_add", 0.0)

    text, _ = llm_cache.ask_and_wait([])
    assert text == "reply"
    assert llm_cache.time_to_add < -0.04  # the waiting is taken off
