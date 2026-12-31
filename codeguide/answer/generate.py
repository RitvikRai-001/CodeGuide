"""The full path: question -> search -> LLM -> checked answer."""

from codeguide.answer.citations import check_answer, refuse
from codeguide.answer.prompt import build_messages
from codeguide.llm import ask_llm
from codeguide.retrieve.search import search


def answer_question(question):
    chunks = search(question)
    if not chunks:
        return refuse("The search found nothing.")

    text = ask_llm(build_messages(question, chunks))
    return check_answer(text, chunks)
