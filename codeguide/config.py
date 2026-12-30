"""Reads config.yaml so that settings live in one place."""

from pathlib import Path

import yaml

PROJECT_FOLDER = Path(__file__).parent.parent

_chosen_version = None  # None means: use the version written in config.yaml


def use_version(name):
    """Switch to another version, for example "E1". Used when we test one."""
    global _chosen_version
    _chosen_version = name


def load_config():
    """Return all settings, plus the settings of the version in use."""
    text = (PROJECT_FOLDER / "config.yaml").read_text(encoding="utf-8")
    config = yaml.safe_load(text)

    name = _chosen_version or config["version"]
    if name not in config["versions"]:
        raise ValueError(f"No version called {name} in config.yaml.")

    config["version"] = name
    config.update(config["versions"][name])
    return config


def snapshot_folder(config):
    """Where the downloaded copy is kept. The commit is part of the path."""
    repo = config["repo"]
    return PROJECT_FOLDER / config["data_folder"] / repo["name"] / repo["commit"]
