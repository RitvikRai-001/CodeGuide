"""Cuts every file into chunks, embeds them and saves them in Qdrant.

Run it with:  python -m codeguide.index.build
"""

import hashlib
import uuid

from codeguide.config import load_config, snapshot_folder
from codeguide.index import embed, qdrant_store
from codeguide.ingest.chunk_naive import cut_into_chunks
from codeguide.ingest.files import list_files


def make_chunks(config, count_tokens):
    """Read every file and return all chunks with their details."""
    folder = snapshot_folder(config)
    files, _ = list_files(folder, config["leave_out"])
    commit = config["repo"]["commit"]
    all_chunks = []

    for file in files:
        text = (folder / file["file_path"]).read_text(encoding="utf-8")
        pieces = cut_into_chunks(text, config["chunk_tokens"], count_tokens)

        for number, piece in enumerate(pieces):
            all_chunks.append(add_details(piece, number, file, commit))

    return all_chunks


def add_details(piece, number, file, commit):
    """Add everything we will want to know about a chunk later."""
    path = file["file_path"]

    # The same chunk always gets the same id. Qdrant needs ids in UUID form.
    chunk_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"naive|{commit}|{path}|{number}"))

    payload = {
        "content": piece["content"],
        "content_hash": hashlib.sha256(piece["content"].encode()).hexdigest(),
        "source_type": file["source_type"],
        "language": "python" if path.endswith(".py") else "markdown",
        "file_path": path,
        "path_prefixes": get_parent_folders(path),
        "symbol": None,        # function or class name, filled in Phase 3
        "symbol_type": None,   # filled in Phase 3
        "parent_id": None,     # filled in Phase 4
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


def main():
    config = load_config()
    name = config["qdrant"]["collection"]

    # Connect first, so we find out right away if Qdrant is not running.
    client = qdrant_store.connect()
    client.get_collections()

    print("1/3 Cutting files into chunks...")
    chunks = make_chunks(config, embed.count_tokens)
    print(f"    {len(chunks)} chunks")

    print("2/3 Embedding chunks. This is the slow part...")
    vectors = embed.embed_texts([c["payload"]["content"] for c in chunks])

    print("3/3 Saving to Qdrant...")
    qdrant_store.rebuild_collection(client, name, vector_size=len(vectors[0]))
    qdrant_store.save_chunks(client, name, chunks, vectors)

    saved = client.count(name).count
    if saved != len(chunks):
        raise RuntimeError(f"Made {len(chunks)} chunks but Qdrant has {saved}.")
    print(f"Done. {saved} chunks saved in '{name}'.")


if __name__ == "__main__":
    main()
