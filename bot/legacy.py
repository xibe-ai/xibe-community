"""The names this bot answered to before agentty became xibe.

They live HERE and nowhere else, so a server set up before the rename keeps
working untouched:

  $XIBE_* / $PUBLIC_XIBE_*   fall back to $AGENTTY_* / $PUBLIC_AGENTTY_*
  GITHUB_REPO                agentty-org/agentty (or 1ay1/agentty) -> xibe-ai/xibe
  the agent binary           `xibe`, else `agentty` if only that is installed
  ~/.cache/xibe-bot          ~/.cache/agentty-bot when only the old one exists
  release assets             xibe-<os>-<arch>, else the agentty-<os>-<arch> copies
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

NAME, LEGACY_NAME = "xibe", "agentty"
REPO = "xibe-ai/xibe"
LEGACY_REPOS = {"agentty-org/agentty", "1ay1/agentty"}


def env(name: str, default: str | None = None) -> str | None:
    """$NAME, else its pre-rename spelling (XIBE -> AGENTTY), else default."""
    v = os.environ.get(name)
    if v is None and "XIBE" in name:
        v = os.environ.get(name.replace("XIBE", "AGENTTY"))
    return default if v is None else v


def repo(value: str | None) -> str:
    """GitHub owner/name, with the pre-rename coordinates mapped to the new repo.
    (GitHub redirects the old URL, but search's `repo:` qualifier does not.)"""
    v = (value or "").strip().strip("/") or REPO
    return REPO if v.lower() in LEGACY_REPOS else v


def agent_bin() -> str:
    """The agent executable: $XIBE_BIN / $AGENTTY_BIN, else `xibe` on PATH,
    else `agentty` (a host that hasn't installed the renamed binary yet)."""
    v = env("XIBE_BIN")
    if v:
        return v
    if shutil.which(NAME) or not shutil.which(LEGACY_NAME):
        return NAME
    return LEGACY_NAME


def path_or_legacy(path: str | Path) -> str:
    """`path` (with ~ expanded); if it doesn't exist but the same path spelled
    with the old name does, the old one — so a moved-over host keeps its state
    (e.g. the public agent's login under ~/.cache/agentty-bot/home)."""
    p = Path(os.path.expanduser(str(path)))
    if not p.exists():
        old = Path(str(p).replace(NAME, LEGACY_NAME))
        if old != p and old.exists():
            return str(old)
    return str(p)


def release_assets(rel: dict) -> list[dict]:
    """The downloadable builds of a release, one per platform: the xibe-*
    assets, or the agentty-* ones for a release that predates the rename. Since
    the rename every build is published under both names, so counting all
    assets would double it."""
    assets = rel.get("assets") or []
    for prefix in (NAME + "-", LEGACY_NAME + "-"):
        hit = [a for a in assets if str(a.get("name", "")).lower().startswith(prefix)]
        if hit:
            return hit
    return list(assets)
