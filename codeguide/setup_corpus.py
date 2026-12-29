"""Phase 0: download FastAPI at our fixed commit and count the files.

Run it with:  python -m codeguide.setup_corpus
"""

from collections import Counter

from codeguide.config import load_config, snapshot_folder
from codeguide.github.client import download_repository_snapshot
from codeguide.ingest.files import list_files


def main():
    config = load_config()
    repo = config["repo"]
    folder = snapshot_folder(config)

    print(f"Repo:   {repo['owner']}/{repo['name']} {repo['tag']}")
    print(f"Commit: {repo['commit']}")

    # Always download again, so a half-finished download can never be used.
    saved = download_repository_snapshot(
        repo["owner"], repo["name"], repo["commit"], config["folders"], folder
    )
    print(f"Saved {saved} files to {folder}\n")

    used, skipped = list_files(folder, config["leave_out"])

    print("Files we will use:")
    for config_folder in config["folders"]:
        inside = [f for f in used if f["file_path"].startswith(config_folder + "/")]
        counts = Counter(f["source_type"] for f in inside)
        print(f"  {config_folder:<10} code: {counts['code']:<5} docs: {counts['docs']}")
    print(f"  Total: {len(used)}")
    print(f"\nSkipped (images, empty files and the leave_out list): {len(skipped)}")


if __name__ == "__main__":
    main()
