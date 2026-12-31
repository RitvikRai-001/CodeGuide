"""Checks for E3: words, BM25 weights and joining two searches."""

from qdrant_client import QdrantClient

from codeguide.index import qdrant_store as store
from codeguide.index.bm25 import chunk_weights, question_weights, word_id
from codeguide.index.words import get_words, split_name


def test_names_are_split():
    assert split_name("OAuth2PasswordBearer") == ["oauth2", "password", "bearer"]
    assert split_name("get_current_user") == ["get", "current", "user"]
    assert split_name("HTTPException") == ["http", "exception"]
    assert split_name("__call__") == ["call"]


def test_code_words_keep_the_full_name_and_the_parts():
    assert get_words("OAuth2PasswordBearer", "code") == [
        "oauth2passwordbearer", "oauth2", "password", "bearer"
    ]
    assert get_words("OAuth2PasswordBearer", "plain") == ["oauth2passwordbearer"]
    assert get_words("How do I use a header?", "code") == ["use", "header"]


def test_repeated_words_count_more_but_less_each_time():
    def weight(count):
        words = ["x"] * count + ["other"] * (10 - count)
        return chunk_weights(words, average_length=10)[word_id("x")]

    assert weight(1) < weight(2) < weight(3)
    assert weight(2) - weight(1) > weight(3) - weight(2)


def test_long_chunks_get_lower_weights():
    short = chunk_weights(["x"] + ["y"] * 4, average_length=10)[word_id("x")]
    long = chunk_weights(["x"] + ["y"] * 40, average_length=10)[word_id("x")]
    assert short > long


def test_hybrid_search_joins_both_lists():
    texts = ["alpha name", "beta exactname", "gamma name", "delta name"]
    dense = [[1.0, 0.0], [0.9, 0.4], [0.0, 1.0], [-1.0, 0.0]]
    chunks = []
    vectors = []
    for i, text in enumerate(texts):
        weights = chunk_weights(get_words(text, "code"), 2)
        vectors.append({"dense": dense[i], "bm25_code": store.to_sparse(weights)})
        chunks.append(
            {"id": f"00000000-0000-0000-0000-00000000000{i}",
             "payload": {"content": text, "content_hash": text}}
        )

    client = QdrantClient(":memory:")
    store.rebuild_collection(client, "test", 2, ["bm25_code"])
    store.save_chunks(client, "test", chunks, vectors)

    question = question_weights(["exactname"])
    by_meaning = store.find_by_meaning(client, "test", [1.0, 0.0], 4)
    by_words = store.find_by_words(client, "test", question, "bm25_code", 4)
    both = store.find_by_both(
        client, "test", [1.0, 0.0], question, "bm25_code", 4, 50, 61, [1, 1]
    )
    assert by_meaning[0]["content"] == "alpha name"
    assert [c["content"] for c in by_words] == ["beta exactname"]
    assert both[0]["content"] == "beta exactname"  # high in both lists
    assert round(both[0]["score"], 5) == round(1 / 62 + 1 / 61, 5)

    assert len(store.copy_dense_vectors(client, "test", chunks)) == 4
