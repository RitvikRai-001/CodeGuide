"""Cuts every file into chunks, embeds them and saves them in Qdrant.

Run it with:  python -m codeguide.index.build E1
"""

import hashlib
import sys
import uuid
from collections import Counter

from codeguide.config import load_config, snapshot_folder, use_version
from codeguide.index import embed, qdrant_store
from codeguide.index.bm25 import chunk_weights
from codeguide.index.words import get_words
from codeguide.ingest.chunk_naive import cut_into_chunks
from codeguide.ingest.chunk_structure import cut_file
from codeguide.ingest.files import list_files
from codeguide.ingest.header import text_to_embed


MODEL_LIMIT = 510  # the most tokens of ours that the embedding model can read


def make_chunks(config, count_tokens):
    """Read every file and return all chunks with their details."""
    folder = snapshot_folder(config)
    files, _ = list_files(folder, config["leave_out"])
    commit = config["repo"]["commit"]
    chunker = config["chunker"]
    max_tokens = config["chunk_tokens"]
    all_chunks = []

    for file in files:
        text = (folder / file["file_path"]).read_text(encoding="utf-8")

        if chunker == "naive":
            pieces = cut_into_chunks(text, max_tokens, count_tokens)
        elif chunker == "structure":
            pieces = cut_file(text, file["source_type"], max_tokens, count_tokens)
        else:
            raise ValueError(f"Unknown chunker: {chunker}")

        for number, piece in enumerate(pieces):
            all_chunks.append(add_details(piece, number, file, commit, chunker))

    return all_chunks


def add_details(piece, number, file, commit, chunker="naive"):
    """Add everything we will want to know about a chunk later."""
    path = file["file_path"]

    # The same chunk always gets the same id. Qdrant needs ids in UUID form.
    key = f"{chunker}|{commit}|{path}|{number}"
    chunk_id = str(uuid.uuid5(uuid.NAMESPACE_URL, key))

    payload = {
        "content": piece["content"],
        "content_hash": hashlib.sha256(piece["content"].encode()).hexdigest(),
        "source_type": file["source_type"],
        "language": "python" if path.endswith(".py") else "markdown",
        "file_path": path,
        "path_prefixes": get_parent_folders(path),
        "symbol": piece.get("symbol"),            # function, class or heading
        "symbol_type": piece.get("symbol_type"),  # E0 chunks do not have these
        "parent_id": None,  # filled in Phase 4
        "start_line": piece["start_line"],
        "end_line": piece["end_line"],
        "commit_sha": commit,
    }
    return {"id": chunk_id, "payload": payload}


def get_parent_folders(path):
    """'a/b/c.py' gives ['a', 'a/b']. Lets us search inside one folder later."""
    parts = path.split("/")[:-1]
    folders = []
    for i in range(len(parts)):
        folders.append("/".join(parts[: i + 1]))
    return folders


def get_dense_vectors(config, client, chunks, texts):
    """Embed the texts, or copy the vectors if an older version has them."""
    if "copy_vectors_from" in config:
        old = config["copy_vectors_from"]
        print(f"2/3 Copying the dense vectors from '{old}'...")
        return qdrant_store.copy_dense_vectors(client, old, chunks)

    print("2/3 Embedding chunks. This is the slow part...")
    too_long = sum(embed.count_tokens(text) > MODEL_LIMIT for text in texts)
    print(f"    {too_long} texts are too long. The model will not see their last words.")
    return embed.embed_texts(texts)


def get_sparse_vectors(texts, kind):
    """The BM25 weights for every chunk."""
    all_words = [get_words(text, kind) for text in texts]
    average_length = sum(len(words) for words in all_words) / len(all_words)
    return [
        qdrant_store.to_sparse(chunk_weights(words, average_length))
        for words in all_words
    ]


def main():
    if len(sys.argv) != 2:
        sys.exit("Say which version to build: python -m codeguide.index.build E1")
    use_version(sys.argv[1])
    config = load_config()
    if "chunker" not in config:
        sys.exit("This version uses the collection of E3. Build E3 instead.")
    name = config["collection"]

    # Connect first, so we find out right away if Qdrant is not running.
    client = qdrant_store.connect()
    client.get_collections()

    print("1/3 Cutting files into chunks...")
    chunks = make_chunks(config, embed.count_tokens)
    print(f"    {len(chunks)} chunks")
    for kind, count in Counter(c["payload"]["symbol_type"] for c in chunks).items():
        print(f"      {kind or 'by size'}: {count}")

    with_header = config.get("header", False)
    texts = [text_to_embed(c["payload"], with_header) for c in chunks]
    dense = get_dense_vectors(config, client, chunks, texts)
    vectors = [{"dense": vector} for vector in dense]

    # For hybrid search, add the BM25 vectors. We make both kinds of words, so
    # that E3 and E3_plain can share one collection.
    sparse_names = []
    if config.get("search", "dense") != "dense":
        for kind in ["code", "plain"]:
            sparse_names.append(f"bm25_{kind}")
            for vector, sparse in zip(vectors, get_sparse_vectors(texts, kind)):
                vector[f"bm25_{kind}"] = sparse

    print("3/3 Saving to Qdrant...")
    qdrant_store.rebuild_collection(client, name, len(dense[0]), sparse_names)
    qdrant_store.save_chunks(client, name, chunks, vectors)

    saved = client.count(name).count
    if saved != len(chunks):
        raise RuntimeError(f"Made {len(chunks)} chunks but Qdrant has {saved}.")
    print(f"Done. {saved} chunks saved in '{name}'.")


if __name__ == "__main__":
    main()
