"""Reads config.yaml so that settings live in one place."""

from pathlib import Path

import yaml

PROJECT_FOLDER = Path(__file__).parent.parent


def load_config():
    text = (PROJECT_FOLDER / "config.yaml").read_text(encoding="utf-8")
    return yaml.safe_load(text)


def snapshot_folder(config):
    """Where the downloaded copy is kept. The commit is part of the path."""
    repo = config["repo"]
    return PROJECT_FOLDER / config["data_folder"] / repo["name"] / repo["commit"]
