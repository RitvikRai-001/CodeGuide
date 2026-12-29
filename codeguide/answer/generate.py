"""The full path: question -> search -> LLM -> checked answer."""

import os

from dotenv import load_dotenv
from openai import OpenAI

from codeguide.answer.citations import check_answer, refuse
from codeguide.answer.prompt import build_messages
from codeguide.config import PROJECT_FOLDER, load_config
from codeguide.retrieve.search import search


def get_api_key(key_name):
    load_dotenv(PROJECT_FOLDER / ".env")
    key = os.getenv(key_name)
    if not key or key == "paste-your-key-here":
        raise ValueError(f"No API key. Open the .env file and fill in {key_name}.")
    return key


def ask_llm(messages):
    config = load_config()
    options = config["llm_options"][config["llm"]]

    # Groq and Grok both work with the OpenAI library. Only the address changes.
    client = OpenAI(
        api_key=get_api_key(options["key_name"]), base_url=options["url"], timeout=60
    )
    response = client.chat.completions.create(
        model=options["model"], messages=messages, temperature=0
    )
    return response.choices[0].message.content or ""


def answer_question(question):
    chunks = search(question)
    if not chunks:
        return refuse("The search found nothing.")

    text = ask_llm(build_messages(question, chunks))
    return check_answer(text, chunks)
