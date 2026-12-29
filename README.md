# Code Guide

An AI assistant that answers questions about a codebase and shows the exact
file and lines behind each answer. It currently covers one codebase: FastAPI.

**Status:** Phase 0 (setup) is built. It cannot answer questions yet.

## Setup (Windows)

You need Python 3.11 or newer. Docker Desktop is needed from Phase 1.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```
python -m codeguide.setup_corpus
python -m pytest
```

The first command downloads FastAPI and counts its files. The second runs the checks.

## Plan

See `docs/CodeGuide_Build_Directive_Part_1.pdf`. Choices are recorded in `docs/decisions.md`.
