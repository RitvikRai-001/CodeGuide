"""BM25: gives each word in a chunk a weight.

A word gets a high weight when it appears often in the chunk, but each extra
time counts a little less. Long chunks get lower weights, because they contain
more words anyway.

The third part of BM25, "rare words matter more" (IDF), is done by Qdrant,
because it knows how many chunks contain each word.
"""

import zlib
from collections import Counter

K1 = 1.2   # how quickly repeated words stop counting
B = 0.75   # how much we punish long chunks


def word_id(word):
    """Qdrant wants numbers, not words. The same word always gives the same number."""
    return zlib.crc32(word.encode("utf-8"))


def chunk_weights(words, average_length):
    """Return {word number: weight} for one chunk."""
    length_factor = 1 - B + B * len(words) / average_length
    weights = {}
    for word, count in Counter(words).items():
        weights[word_id(word)] = count * (K1 + 1) / (count + K1 * length_factor)
    return weights


def question_weights(words):
    """In a question every word counts once. Qdrant adds the IDF part."""
    return {word_id(word): 1.0 for word in words}
