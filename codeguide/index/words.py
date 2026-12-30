"""Cuts text into words for BM25.

BM25 matches exact words, so we decide what a "word" is. Code has long names,
so we keep the full name AND its parts:

    OAuth2PasswordBearer -> oauth2passwordbearer, oauth2, password, bearer

The full name helps when someone types it exactly. The parts help when someone
types "password bearer".

Always use the same function for chunks and questions, or nothing will match.
"""

import re

# Very common words. They appear in most questions and tell us nothing.
SKIP = set(
    "a an and are as at be but by can do does for from how i if in into is it its "
    "my of on or so that the then there this to was what when where which who why "
    "will with you your".split()
)


def get_words(text, kind):
    """kind is 'plain' or 'code'."""
    words = []
    for name in re.findall(r"[A-Za-z0-9_]+", text):
        full = name.lower().strip("_")
        if full and full not in SKIP:
            words.append(full)

        if kind == "code":
            parts = split_name(name)
            if len(parts) > 1:
                words.extend(part for part in parts if part not in SKIP)
    return words


def split_name(name):
    """'get_current_user' gives ['get', 'current', 'user']."""
    parts = []
    for piece in name.split("_"):
        parts.extend(split_capitals(piece))
    return [part.lower() for part in parts]


def split_capitals(piece):
    """'HTTPException' gives ['HTTP', 'Exception']."""
    parts = []
    current = ""
    for i, letter in enumerate(piece):
        before = piece[i - 1] if i > 0 else ""
        after = piece[i + 1] if i + 1 < len(piece) else ""

        # passwordBearer: a capital after a small letter or a number
        new_word = letter.isupper() and (before.islower() or before.isdigit())
        # HTTPException: the last capital belongs to the next word.
        # We need 2 letters before it, so that OAuth stays in one piece.
        if letter.isupper() and after.islower() and len(current) > 1:
            new_word = True

        if new_word and current:
            parts.append(current)
            current = ""
        current += letter

    if current:
        parts.append(current)
    return parts
