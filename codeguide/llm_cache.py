"""Remembers LLM replies, so the same question always gives the same result.

Two reasons:
1. The LLM can reply differently each time. Then our scores would change even
   when we changed nothing.
2. Running a test again is free and quick.

We also remember how long the first reply took. Otherwise the search would look
faster than it really is.
"""

import hashlib
import json
import time

from openai import RateLimitError

from codeguide.config import PROJECT_FOLDER, load_config
from codeguide.llm import ask_llm

CACHE_FOLDER = PROJECT_FOLDER / "data" / "llm_cache"
WAIT_SECONDS = 20
MAX_TRIES = 15

# Seconds we saved by not asking the LLM again. evals/run.py adds them back.
time_saved = 0.0


def ask_with_cache(messages):
    global time_saved
    config = load_config()
    model = config["llm_options"][config["llm"]]["model"]

    # The file name depends on the model and the full message. If either
    # changes, we ask again.
    key = json.dumps([model, messages])
    file = CACHE_FOLDER / (hashlib.sha256(key.encode("utf-8")).hexdigest() + ".json")

    if file.exists():
        saved = json.loads(file.read_text(encoding="utf-8"))
        time_saved += saved["seconds"]
        return saved["text"]

    text, seconds = ask_and_wait(messages)
    CACHE_FOLDER.mkdir(parents=True, exist_ok=True)
    data = {"text": text, "seconds": seconds}
    file.write_text(json.dumps(data), encoding="utf-8")
    return text


def ask_and_wait(messages):
    """Ask the LLM. If we asked too often, wait a bit and try again."""
    for _ in range(MAX_TRIES):
        start = time.perf_counter()
        try:
            text = ask_llm(messages, max_retries=0)
            return text, time.perf_counter() - start
        except RateLimitError:
            print(f"    Too many LLM requests. Waiting {WAIT_SECONDS} seconds...")
            time.sleep(WAIT_SECONDS)
    raise RuntimeError("The LLM limit is still reached. Try again later.")
