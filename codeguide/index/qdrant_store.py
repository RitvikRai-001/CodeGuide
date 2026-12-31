"""Saves chunks in Qdrant and searches them. Only this file talks to Qdrant."""

from functools import lru_cache

from qdrant_client import QdrantClient, models

from codeguide.config import load_config


@lru_cache  # connect once, then reuse the connection
def connect():
    return QdrantClient(url=load_config()["qdrant"]["url"], timeout=60)


def rebuild_collection(client, name, vector_size, sparse_names=()):
    """Delete the old collection, if there is one, and make an empty one."""
    if client.collection_exists(name):
        client.delete_collection(name)

    sparse_config = {}
    for sparse_name in sparse_names:
        # IDF means: Qdrant gives rare words a higher weight.
        sparse_config[sparse_name] = models.SparseVectorParams(
            modifier=models.Modifier.IDF
        )

    client.create_collection(
        name,
        vectors_config={
            "dense": models.VectorParams(
                size=vector_size, distance=models.Distance.COSINE
            )
        },
        sparse_vectors_config=sparse_config,
    )


def save_chunks(client, name, chunks, vectors):
    """vectors: for each chunk, a dict like {"dense": ..., "bm25_code": ...}."""
    points = []
    for chunk, vector in zip(chunks, vectors, strict=True):
        points.append(
            models.PointStruct(id=chunk["id"], vector=vector, payload=chunk["payload"])
        )
    client.upload_points(name, points, batch_size=100, wait=True)


def copy_dense_vectors(client, name, chunks):
    """Take the dense vectors from another collection with the same chunks."""
    vectors = []
    for i in range(0, len(chunks), 200):
        batch = chunks[i : i + 200]
        ids = [chunk["id"] for chunk in batch]
        points = client.retrieve(name, ids, with_payload=True, with_vectors=["dense"])
        found = {str(point.id): point for point in points}

        for chunk in batch:
            point = found.get(chunk["id"])
            new = chunk["payload"]
            if point is None or point.payload["content_hash"] != new["content_hash"]:
                raise ValueError(f"The chunks in {name} are different. Build it again.")
            vectors.append(point.vector["dense"])
    return vectors


def to_sparse(weights):
    return models.SparseVector(
        indices=list(weights.keys()), values=list(weights.values())
    )


def find_by_meaning(client, name, dense, limit):
    result = client.query_points(
        name, query=dense, using="dense", limit=limit, with_payload=True
    )
    return to_chunks(result)


def find_by_words(client, name, weights, sparse_name, limit):
    result = client.query_points(
        name, query=to_sparse(weights), using=sparse_name, limit=limit, with_payload=True
    )
    return to_chunks(result)


def find_by_both(
    client, name, dense, weights, sparse_name, limit, candidates, rrf_k, rrf_weights
):
    """Run both searches, then join the two lists with RRF.

    RRF looks only at the rank in each list, not at the scores. That is why we
    can mix them: a cosine score and a BM25 score mean different things.

    rrf_weights says how much each list counts: [meaning, words].
    """
    result = client.query_points(
        name,
        prefetch=[
            models.Prefetch(query=dense, using="dense", limit=candidates),
            models.Prefetch(
                query=to_sparse(weights), using=sparse_name, limit=candidates
            ),
        ],
        query=models.RrfQuery(rrf=models.Rrf(k=rrf_k, weights=rrf_weights)),
        limit=limit,
        with_payload=True,
    )
    return to_chunks(result)


def to_chunks(result):
    chunks = []
    for point in result.points:
        chunk = dict(point.payload)
        chunk["score"] = point.score
        chunks.append(chunk)
    return chunks
