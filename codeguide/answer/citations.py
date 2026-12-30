"""Checks that the LLM named real sources. If it did not, we refuse to answer."""

import re

from codeguide.answer.prompt import NOT_FOUND

REFUSAL = "I could not find a supported answer in the FastAPI code or docs I searched."


def check_answer(text, chunks):
    """Return the answer with its sources, or a refusal with the reason."""
    if NOT_FOUND in text:
        return refuse("The LLM said the sources do not answer this.", text)

    # Finds every [S1], [S2] and so on, and keeps just the numbers.
    numbers = sorted({int(n) for n in re.findall(r"\[S(\d+)\]", text)})

    if not numbers:
        return refuse("The LLM gave no sources for its answer.", text)

    if numbers[0] < 1 or numbers[-1] > len(chunks):
        return refuse("The LLM named a source that does not exist.", text)

    sources = []
    for number in numbers:
        chunk = chunks[number - 1]
        sources.append(
            {
                "label": f"S{number}",
                "file_path": chunk["file_path"],
                "start_line": chunk["start_line"],
                "end_line": chunk["end_line"],
            }
        )
    return {"answered": True, "answer": text, "sources": sources, "reason": None}


def refuse(reason, llm_text=""):
    """llm_text is what the LLM really wrote. It helps us find problems."""
    return {
        "answered": False,
        "answer": REFUSAL,
        "sources": [],
        "reason": reason,
        "llm_text": llm_text,
    }
