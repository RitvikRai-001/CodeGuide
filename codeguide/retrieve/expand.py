"""Query expansion: adds related words to a question.

Someone asks "how do I check who is logged in?", but the code says
get_current_user. No word is the same, so BM25 finds nothing. We ask an LLM for
related words, like "current user", "authentication" and "token".

The extra words go only to BM25. The meaning search still gets the user's own
question, because extra words could change its meaning.
"""

from codeguide.llm_cache import ask_with_cache

MAX_TERMS = 6
EXTRA_WEIGHT = 0.5  # an extra word counts half as much as the user's own words

RULES = f"""You help to search the code and docs of a Python web framework.

Give up to {MAX_TERMS} technical words or short phrases that such code or docs
would use for the topic of the question.

Rules:
- Do not repeat words that are already in the question.
- Use general technical words. Do not guess names of functions, classes or files.
- Do not answer the question.
- Reply with only the words on one line, separated by commas."""


def get_extra_terms(question):
    messages = [
        {"role": "system", "content": RULES},
        {"role": "user", "content": question},
    ]
    return read_terms(ask_with_cache(messages))


def read_terms(reply):
    """'token, current user' gives ['token', 'current user']."""
    terms = []
    for term in reply.replace("\n", ",").split(","):
        term = term.strip(" .-*\"'`")
        if term and term not in terms:
            terms.append(term)
    return terms[:MAX_TERMS]


def add_extra_words(weights, extra_weights):
    """The user's own words keep their full weight. New words get half."""
    result = dict(weights)
    for word in extra_weights:
        if word not in result:
            result[word] = EXTRA_WEIGHT
    return result
