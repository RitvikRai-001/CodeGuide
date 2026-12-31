"""Turns text into a list of numbers that represents its meaning."""

from functools import lru_cache

from codeguide.config import PROJECT_FOLDER, load_config


@lru_cache  # load the model once, then reuse it
def get_model():
    # Imported here because it is slow, and the tests do not need it.
    from sentence_transformers import SentenceTransformer

    name = load_config()["embedding_model"]
    if name.startswith("models/"):  # a model that we trained ourselves
        folder = PROJECT_FOLDER / name
        if not folder.exists():
            raise FileNotFoundError(f"No model in {folder}. Train it first.")
        name = str(folder)
    return SentenceTransformer(name)


def count_tokens(text):
    return len(get_model().tokenizer.tokenize(text))


def embed_texts(texts):
    """Embed many texts. Used once, when we build the index."""
    return get_model().encode(texts, batch_size=32, show_progress_bar=True).tolist()


def embed_question(question):
    """Embed one question, with the same model as the chunks."""
    return get_model().encode(question).tolist()
