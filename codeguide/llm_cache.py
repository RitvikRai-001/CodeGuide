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

from openai import APIConnectionError, RateLimitError

from codeguide.config import PROJECT_FOLDER, load_config
from codeguide.llm import ask_llm

CACHE_FOLDER = PROJECT_FOLDER / "data" / "llm_cache"
WAIT_SECONDS = 20
MAX_TRIES = 15

# evals/run.py adds this to the time it measured, to get the real search time.
# It is above 0 when we used a saved reply, and below 0 when we had to wait.
time_to_add = 0.0


def ask_with_cache(messages, llm=None):
    global time_to_add
    config = load_config()
    options = config["llm_options"][llm or config["llm"]]

    # The file name depends on the model, its settings and the full message.
    # If any of them changes, we ask again.
    parts = [options["model"], messages]
    if "reasoning_effort" in options:
        parts.append(options["reasoning_effort"])
    key = json.dumps(parts)
    file = CACHE_FOLDER / (hashlib.sha256(key.encode("utf-8")).hexdigest() + ".json")

    if file.exists():
        saved = json.loads(file.read_text(encoding="utf-8"))
        time_to_add += saved["seconds"]
        return saved["text"]

    text, seconds = ask_and_wait(messages, llm)
    CACHE_FOLDER.mkdir(parents=True, exist_ok=True)
    data = {"text": text, "seconds": seconds}
    file.write_text(json.dumps(data), encoding="utf-8")
    return text


def ask_and_wait(messages, llm=None):
    """Ask the LLM. If it is busy or the connection drops, wait and try again."""
    global time_to_add
    for _ in range(MAX_TRIES):
        start = time.perf_counter()
        try:
            text = ask_llm(messages, max_retries=0, llm=llm)
            return text, time.perf_counter() - start
        except RateLimitError:
            print(f"    Too many LLM requests. Waiting {WAIT_SECONDS} seconds...")
        except APIConnectionError:
            print(f"    The connection dropped. Waiting {WAIT_SECONDS} seconds...")
        time.sleep(WAIT_SECONDS)
        time_to_add -= time.perf_counter() - start  # do not count the waiting
    raise RuntimeError("The LLM still does not answer. Try again later.")
