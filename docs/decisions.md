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
