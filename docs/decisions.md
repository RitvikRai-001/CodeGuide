# Decisions

## Decided
- **FastAPI version:** 0.170.2, commit `86ea601667aad411a5a55214bcd709d0b93fa099`.
  It was the newest release on 29 Dec 2026. All golden answers use this commit.
- **Folders:** `fastapi`, `docs/en` and `docs_src`. Over half of the English
  docs load their code samples from `docs_src`, so we need it.
- **File types:** `.py` is code, `.md` is docs. Other files are skipped and counted.

## Open: decide before Phase 1
1. Leave out `release-notes.md`?
2. Leave out the AI helper notes in `fastapi/.agents`?
3. Leave out the `_non_an` samples (older-style copies of other samples)?
4. Leave out empty `.py` files?
