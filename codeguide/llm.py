"""Talks to the LLM. Nothing else in the project calls it directly."""

import os

from dotenv import load_dotenv
from openai import OpenAI

from codeguide.config import PROJECT_FOLDER, load_config


def get_api_key(key_name):
    load_dotenv(PROJECT_FOLDER / ".env")
    key = os.getenv(key_name)
    if not key or key == "paste-your-key-here":
        raise ValueError(f"No API key. Open the .env file and fill in {key_name}.")
    return key


def ask_llm(messages, max_retries=2, llm=None):
    """llm is a name from llm_options in config.yaml. None means the normal one."""
    config = load_config()
    options = config["llm_options"][llm or config["llm"]]

    # Groq and Grok both work with the OpenAI library. Only the address changes.
    client = OpenAI(
        api_key=get_api_key(options["key_name"]),
        base_url=options["url"],
        timeout=60,
        max_retries=max_retries,
    )
    settings = {"model": options["model"], "temperature": 0}
    if "reasoning_effort" in options:
        settings["reasoning_effort"] = options["reasoning_effort"]

    response = client.chat.completions.create(messages=messages, **settings)
    return response.choices[0].message.content or ""
