"""Our own MCP server. It lets an AI app use our GitHub functions as tools.

Start it with:  python -m codeguide.github.mcp_server
"""

from fastmcp import FastMCP

from codeguide.config import load_config, snapshot_folder
from codeguide.github import client

mcp = FastMCP("codeguide-github")


@mcp.tool
def get_latest_commit(owner: str, repo: str, branch: str = "master") -> str:
    """Get the id (SHA) of the newest commit on a branch."""
    return client.get_latest_commit(owner, repo, branch)


@mcp.tool
def download_repository_snapshot() -> str:
    """Download the repo and commit written in config.yaml."""
    config = load_config()
    repo = config["repo"]
    folder = snapshot_folder(config)
    saved = client.download_repository_snapshot(
        repo["owner"], repo["name"], repo["commit"], config["folders"], folder
    )
    return f"Saved {saved} files to {folder}"


if __name__ == "__main__":
    mcp.run()
