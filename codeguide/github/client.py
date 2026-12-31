"""Talks to GitHub. Nothing else in the project calls GitHub directly."""

import io
import os
import zipfile
from pathlib import Path

import requests

API = "https://api.github.com"


def make_headers():
    # A token is optional. Without one, GitHub allows fewer requests per hour.
    token = os.getenv("GITHUB_TOKEN")
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}


def get_latest_commit(owner, repo, branch="master"):
    """Return the id (SHA) of the newest commit on a branch."""
    url = f"{API}/repos/{owner}/{repo}/commits/{branch}"
    response = requests.get(url, headers=make_headers(), timeout=30)
    response.raise_for_status()  # stop with a clear error if GitHub says no
    return response.json()["sha"]


def download_repository_snapshot(owner, repo, commit, folders, save_to):
    """Download the repo at one exact commit and save only the chosen folders.

    Returns how many files were saved.
    """
    # The normal download page. Unlike the API, it has no low hourly limit.
    url = f"https://github.com/{owner}/{repo}/archive/{commit}.zip"
    response = requests.get(url, headers=make_headers(), timeout=300)
    response.raise_for_status()

    save_to = Path(save_to)
    saved = 0

    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        for item in archive.infolist():
            if item.is_dir():
                continue

            # GitHub puts everything inside one top folder. Remove its name.
            path = item.filename.split("/", 1)[1]

            if is_wanted(path, folders):
                target = save_to / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(item))
                saved += 1

    if saved == 0:
        raise ValueError(f"No files found in {folders}. Check config.yaml.")
    return saved


def is_wanted(path, folders):
    """True if the file is inside one of the chosen folders."""
    if ".." in path.split("/"):
        return False
    for folder in folders:
        if path.startswith(folder + "/"):
            return True
    return False
