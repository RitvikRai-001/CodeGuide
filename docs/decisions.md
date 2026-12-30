# Decisions

## Decided
- **FastAPI version:** 0.170.2, commit `86ea601667aad411a5a55214bcd709d0b93fa099`.
  It was the newest release on 29 Dec 2026. All golden answers use this commit.
- **Folders:** `fastapi`, `docs/en` and `docs_src`. Over half of the English
  docs load their code samples from `docs_src`, so we need it.
- **File types:** `.py` is code, `.md` is docs. Other files are skipped and counted.
- **Left out:** release notes, AI helper notes (`fastapi/.agents`), `_non_an`
  samples and empty files. This leaves 520 files. The cost: Code Guide cannot
  answer "when was this added?". To undo it, edit `leave_out` in `config.yaml`
  before the golden set is frozen.
- **E0 chunks:** whole lines, up to 510 tokens, no overlap. The model reads 512
  and uses 2 of them itself.
- **Citations:** the LLM only names a source number, like [S1]. Our code turns
  it into the file and lines, so the LLM cannot make up a file name.
- **No source, no answer:** if the LLM names no source, or one that does not
  exist, we refuse to answer.

## Known limits of E0
- A cited range covers the whole chunk, not the exact lines.
- We check that a cited source exists. We do not check that it proves the claim.
- Functions can be cut in half.

## Golden questions
- Claude wrote the first 30 from the FastAPI files, without using our search.
  A person must read the lines before a question is marked `verified_by_me`.
- The five "issue" questions take their idea from the titles of real GitHub
  issues. The answers come from the 0.170.2 files, not from the issue threads.
- Known limit: some answers also appear in other places in FastAPI. We list the
  best place, so a search that finds another correct place scores lower.
- Version 1 has 150 questions: 100 dev and 50 test. The first 30 are all dev,
  because we had already looked at their search results.
- The first 26-question score (`evals/results/E0.json`) was only a trial. It
  cannot be compared with scores on the 150 questions.

## Experiments
- E2 is compared with E0, because E1 did not win. So E2 tests two things
  together: cutting by structure, and the header. The E1 row shows what the
  cutting does alone.
- E2 is decided by coverage@4k, like E1, because its chunks are smaller than
  the ones in E0. We chose this before running it.
- E2 chunks have at most 440 tokens instead of 510, to leave room for the header.
- E3 is decided by recall@5. Its chunks are the same as in E2, so this score is
  fair here. We chose this before running it.
- Only E3 can be adopted. E3_plain and E3_bm25 are there to explain the result.
- We wrote BM25 ourselves, because we need our own way to cut code names into
  words. There is no stemming, and a short list of common words is skipped.
- E4 is hybrid search plus a reranker, compared with E2. Hybrid lost alone, but
  it puts more correct chunks in the top 20 (0.810 against 0.732), and the
  reranker can only move up what is already there. We decided this before
  running E4.
- E4 and E4_small can both be adopted. If both pass, we take the faster one
  unless the slower one also beats it. E4_dense only explains the result.
- We rerank 20 chunks, not 50, and start with bge-reranker-base instead of the
  larger bge-reranker-v2-m3, because this laptop has no fast graphics card set
  up and our limit is 3 seconds.
