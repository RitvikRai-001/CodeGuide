# Code Guide

An AI assistant that answers questions about a codebase and shows the file and
lines behind each answer. It currently covers one codebase: FastAPI.

**Status:** Phase 1, the simple first version. It is weak on purpose. Later
versions must beat it on a test set before they are kept.

## How it works

Once, to prepare:

    FastAPI files -> cut into chunks -> turn into numbers -> save in Qdrant

For every question:

    question -> find the 8 closest chunks -> LLM answers -> check its sources

## Setup (Windows, Command Prompt)

You need Python 3.11 or newer, Docker Desktop, and an API key from
Groq (console.groq.com) or Grok (console.x.ai).

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    copy .env.example .env

Open `.env` and paste your key. If you use Grok, also set `llm: grok` in `config.yaml`.

## Run

    docker compose up -d
    python -m codeguide.setup_corpus
    python -m codeguide.index.build E0
    python -m codeguide.retrieve.search "How do I add middleware?"
    python -m codeguide.ask "How do I add middleware?"

For the web version, run `python -m uvicorn codeguide.api:app` and open
http://127.0.0.1:8000/docs

To run the checks: `python -m pytest`

To score the search on the golden questions: `python -m evals.run E0`

## If something goes wrong

| Message | What to do |
|---|---|
| Connection refused, or "actively refused it" | Qdrant is off. Start Docker Desktop, then `docker compose up -d` |
| Collection `e0_naive` doesn't exist | Run `python -m codeguide.index.build E0` |
| No API key | Open `.env` and paste your key |
| 401 from the LLM | The key is wrong, or `llm` in `config.yaml` names the other company |
| 429 from the LLM | Too many requests. Wait a minute and try again |

## Plan

See `docs/CodeGuide_Build_Directive_Part_1.pdf` and `docs/decisions.md`.
