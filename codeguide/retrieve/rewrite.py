"""Multi-query: asks the same question in several ways.

People often do not use the words of the docs. "Run something after responding"
is called a "background task" there. So we ask a small, fast LLM to write the
question again in the words of the docs. Then we search with the user's own
question and with every rewrite, and join the results.

How this differs from query expansion (expand.py):
- Expansion adds loose words, and only BM25 uses them.
- A rewrite is a full question, so the meaning search can use it too.
"""

from codeguide.config import load_config
from codeguide.llm_cache import ask_with_cache
from codeguide.retrieve.join import get_place

RULES = """You help to search the code and docs of {project}.

The user's question may be vague or use everyday words. Write it again in
{count} different ways, using the words that the {project} docs and code use.

Rules:
- Keep the meaning. Do not answer the question.
- If the question could mean different things, cover different meanings.
- Each one must be a short, complete question.
- Reply with only the questions, one on each line, without numbers."""


def get_rewrites(question):
    config = load_config()
    count = config["rewrites"]
    rules = RULES.format(project=config["repo"]["name"], count=count)
    messages = [
        {"role": "system", "content": rules},
        {"role": "user", "content": question},
    ]
    reply = ask_with_cache(messages, config["rewrite_llm"])
    return read_rewrites(reply, count)


def read_rewrites(reply, count):
    """One question on each line. Also works if the LLM adds numbers anyway."""
    rewrites = []
    for line in reply.splitlines():
        line = line.strip(" -*\"'")
        if line[:1].isdigit() and line[1:2] in (".", ")"):
            line = line[2:].strip()
        if line and line not in rewrites:
            rewrites.append(line)
    return rewrites[:count]


def join_questions(own, others, own_share):
    """Join the results of the user's question with those of the rewrites.

    own:    chunks found with the user's own question
    others: one list of chunks for each rewrite

    With own_share 0.5, the user's question decides half of the score. The
    rewrites share the other half, so one bad rewrite cannot do much harm.
    """
    if not others:
        return own

    joined = {}
    shares = [own_share] + [(1 - own_share) / len(others)] * len(others)
    for chunks, share in zip([own] + others, shares, strict=True):
        for chunk in chunks:
            place = get_place(chunk)
            if place not in joined:
                joined[place] = {**chunk, "score": 0.0}
            joined[place]["score"] += share * chunk["score"]

    return sorted(joined.values(), key=lambda c: c["score"], reverse=True)
