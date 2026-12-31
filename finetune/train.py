"""Fine-tunes the embedding model on our own questions (E13).

Run it on a computer with a GPU, for example in Colab:
    python -m finetune.train

We use MNRL (MultipleNegativesRankingLoss). In a batch of 32 questions and their
32 chunks, every question must find its own chunk. The other 31 chunks count as
wrong answers, so we never have to write wrong pairs ourselves.
"""

import json

import torch
import yaml
from datasets import Dataset
from sentence_transformers import (
    SentenceTransformerTrainer,
    SentenceTransformerTrainingArguments,
)
from sentence_transformers.sentence_transformer.evaluation import (
    InformationRetrievalEvaluator,
)
from sentence_transformers.sentence_transformer.losses import (
    MultipleNegativesRankingLoss,
)

from codeguide.config import PROJECT_FOLDER, load_config, use_version
from codeguide.index.build import make_chunks
from codeguide.index.embed import count_tokens, get_model
from codeguide.ingest.header import text_to_embed
from evals.check_golden import GOLDEN_FILE

PAIRS_FILE = PROJECT_FOLDER / "finetune" / "pairs_v1.jsonl"
SAVE_TO = PROJECT_FOLDER / "models" / "bge-small-fastapi"
CHECKPOINTS = PROJECT_FOLDER / "models" / "checkpoints"

BATCH_SIZE = 32        # more = more wrong answers per question, but more memory
ROUNDS = 3             # few, because with little data the model starts to memorise
LEARNING_RATE = 2e-5   # small steps, so it does not forget what it already knows


def shared_lines(chunk, place):
    """How many lines the two have in common. 0 if the files are different."""
    if chunk["file_path"] != place["file_path"]:
        return 0
    start = max(chunk["start_line"], place["start_line"])
    end = min(chunk["end_line"], place["end_line"])
    return max(0, end - start + 1)


def count_lines(place):
    return place["end_line"] - place["start_line"] + 1


def find_chunk(chunks, pair):
    """The chunk that a question belongs to, or None if nothing fits well."""
    best = max(chunks, key=lambda chunk: shared_lines(chunk, pair))
    shorter = min(count_lines(best), count_lines(pair))
    if shared_lines(best, pair) >= shorter / 2:
        return best
    return None


def add_chunks(pairs, chunks, golden_spans):
    """Give every question its chunk. Leave out chunks with a golden answer."""
    result = []
    for pair in pairs:
        chunk = find_chunk(chunks, pair)
        if chunk is None:
            continue
        if any(shared_lines(chunk, span) for span in golden_spans):
            continue
        result.append({**pair, "chunk": chunk})
    return result


def load_pairs(chunks):
    lines = PAIRS_FILE.read_text(encoding="utf-8").splitlines()
    pairs = [json.loads(line) for line in lines]

    golden = yaml.safe_load(GOLDEN_FILE.read_text(encoding="utf-8"))
    golden_spans = [span for question in golden for span in question["gold_spans"]]

    result = add_chunks(pairs, chunks, golden_spans)
    print(f"{len(result)} of {len(pairs)} questions have a chunk that we can use")
    return result


def make_dataset(pairs):
    """Two columns: the question and the text of its chunk."""
    return Dataset.from_dict(
        {
            "question": [pair["question"] for pair in pairs],
            "chunk": [text_to_embed(pair["chunk"], True) for pair in pairs],
        }
    )


def make_checker(pairs, chunks):
    """Searches ALL chunks for each val question, like our real search does."""
    corpus = {str(i): text_to_embed(chunk, True) for i, chunk in enumerate(chunks)}
    numbers = {id(chunk): str(i) for i, chunk in enumerate(chunks)}
    return InformationRetrievalEvaluator(
        queries={str(i): pair["question"] for i, pair in enumerate(pairs)},
        corpus=corpus,
        relevant_docs={str(i): {numbers[id(p["chunk"])]} for i, p in enumerate(pairs)},
        accuracy_at_k=[5],
        precision_recall_at_k=[5, 50],
        mrr_at_k=[10],
        ndcg_at_k=[10],
        map_at_k=[100],
        name="val",
    )


def train(model, dataset, checker):
    has_gpu = torch.cuda.is_available()
    settings = SentenceTransformerTrainingArguments(
        output_dir=str(CHECKPOINTS),
        num_train_epochs=ROUNDS,
        per_device_train_batch_size=BATCH_SIZE,
        learning_rate=LEARNING_RATE,
        warmup_steps=0.1,  # start with tiny steps for the first 10%
        fp16=has_gpu,      # faster on a GPU
        # Never put the same chunk in one batch twice. Otherwise a correct
        # chunk would count as a wrong answer.
        batch_sampler="no_duplicates",
        # Check after every round and keep the best one.
        eval_strategy="epoch",
        save_strategy="epoch",
        save_total_limit=1,
        load_best_model_at_end=True,
        metric_for_best_model=f"eval_{checker.primary_metric}",
        logging_steps=10,
        report_to="none",
        seed=7,
    )
    SentenceTransformerTrainer(
        model=model,
        args=settings,
        train_dataset=dataset,
        loss=MultipleNegativesRankingLoss(model),
        evaluator=checker,
    ).train()


def main():
    use_version("E2")  # the same chunks as our best version
    if not torch.cuda.is_available():
        print("No GPU found. This will be very slow.")

    chunks = [chunk["payload"] for chunk in make_chunks(load_config(), count_tokens)]
    print(f"{len(chunks)} chunks")

    pairs = load_pairs(chunks)
    train_pairs = [pair for pair in pairs if pair["split"] == "train"]
    val_pairs = [pair for pair in pairs if pair["split"] == "val"]
    print(f"{len(train_pairs)} for training, {len(val_pairs)} for checking")

    model = get_model()
    checker = make_checker(val_pairs, chunks)
    before = checker(model)
    train(model, make_dataset(train_pairs), checker)
    after = checker(model)

    print(f"\n{'val questions':<16}{'before':>8}{'after':>8}")
    for name in ["recall@5", "recall@50", "mrr@10", "ndcg@10"]:
        key = f"val_cosine_{name}"
        print(f"{name:<16}{before[key]:>8.3f}{after[key]:>8.3f}")

    model.save_pretrained(str(SAVE_TO))
    print(f"\nSaved to {SAVE_TO}")
    if after[checker.primary_metric] <= before[checker.primary_metric]:
        print("WARNING: it did not get better. Do not build E13 with this model.")


if __name__ == "__main__":
    main()
