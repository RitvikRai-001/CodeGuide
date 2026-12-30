"""Saves chunks in Qdrant and searches them. Only this file talks to Qdrant."""

from functools import lru_cache

from qdrant_client import QdrantClient, models

from codeguide.config import load_config


@lru_cache  # connect once, then reuse the connection
def connect():
    return QdrantClient(url=load_config()["qdrant"]["url"], timeout=60)


def rebuild_collection(client, name, vector_size):
    """Delete the old collection, if there is one, and make an empty one."""
    if client.collection_exists(name):
        client.delete_collection(name)

    client.create_collection(
        name,
        vectors_config={
            # "dense" is the name of these vectors. BM25 will get its own later.
            "dense": models.VectorParams(
                size=vector_size, distance=models.Distance.COSINE
            )
        },
    )


def save_chunks(client, name, chunks, vectors):
    points = []
    for chunk, vector in zip(chunks, vectors, strict=True):
        points.append(
            models.PointStruct(
                id=chunk["id"], vector={"dense": vector}, payload=chunk["payload"]
            )
        )
    client.upload_points(name, points, batch_size=100, wait=True)


def find_closest(client, name, question_vector, limit):
    """Return the chunks whose meaning is closest to the question."""
    result = client.query_points(
        name, query=question_vector, using="dense", limit=limit, with_payload=True
    )

    chunks = []
    for point in result.points:
        chunk = dict(point.payload)
        chunk["score"] = point.score
        chunks.append(chunk)
    return chunks
