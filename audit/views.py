"""Views of a repo. The only file here that touches disk, network or other programs.

Everything in this file reads. Nothing in it writes to a repo.
"""

import json
import os
import subprocess
from pathlib import Path
from typing import Optional
from urllib.parse import quote

from audit.checks import Standard, normalise, parse_block, placeholders_in

SKIP_DIRS = {".git", "node_modules", "target", "build", "dist", "__pycache__", ".venv"}
PRIVATE_LIST = "repos.local.json"


class LocalRepo:
    """A checkout on disk."""

    def __init__(self, root):
        self.root = Path(root).resolve()
        self._paths = None

    def paths(self) -> frozenset:
        if self._paths is None:
            self._paths = frozenset(self._list())
        return self._paths

    def _list(self):
        if (self.root / ".git").exists():
            out = subprocess.run(
                ["git", "-C", str(self.root), "ls-files", "--cached", "--others", "--exclude-standard"],
                capture_output=True, text=True, check=True,
            ).stdout
            return [line for line in out.splitlines() if (self.root / line).is_file()]
        found = []
        for folder, dirs, files in os.walk(self.root):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for name in files:
                found.append(str((Path(folder) / name).relative_to(self.root)).replace(os.sep, "/"))
        return found

    def read(self, path: str) -> Optional[str]:
        target = (self.root / path).resolve()
        if self.root not in target.parents or not target.is_file():
            return None
        return target.read_text(encoding="utf-8", errors="replace")


class RemoteRepo:
    """A repo on GitHub, read through the `gh` command with GET requests only."""

    def __init__(self, owner: str, name: str, runner=None):
        self.slug = "%s/%s" % (owner, name)
        self._run = runner or _gh
        self._paths = None
        self._branch = None

    def paths(self) -> frozenset:
        if self._paths is None:
            self._branch = json.loads(self._run("repos/%s" % self.slug))["default_branch"]
            tree = json.loads(self._run("repos/%s/git/trees/%s?recursive=1" % (self.slug, quote(self._branch, safe=""))))
            self._paths = frozenset(i["path"] for i in tree.get("tree", []) if i.get("type") == "blob")
        return self._paths

    def read(self, path: str) -> Optional[str]:
        if path not in self.paths():
            return None
        url = "repos/%s/contents/%s?ref=%s" % (self.slug, quote(path), quote(self._branch, safe=""))
        return self._run(url, raw=True)


def _gh(endpoint: str, raw: bool = False) -> str:
    command = ["gh", "api", "--method", "GET", endpoint]
    if raw:
        command += ["-H", "Accept: application/vnd.github.raw"]
    done = subprocess.run(command, capture_output=True)
    if done.returncode != 0:
        raise RuntimeError("gh api %s failed: %s" % (endpoint, done.stderr.decode(errors="replace").strip()[:200]))
    return done.stdout.decode("utf-8", errors="replace")


def load_standard(root) -> Standard:
    """Read the current shared block and the template placeholders from this repo."""
    root = Path(root)
    block = parse_block((root / "shared" / "rules-block.md").read_text(encoding="utf-8"))
    if block is None:
        raise ValueError("shared/rules-block.md has no rules block")
    template = (root / "templates" / "AGENTS.md").read_text(encoding="utf-8")
    return Standard(block_version=block[0], block_body=normalise(block[1]), placeholders=placeholders_in(template))


def load_repos(path, include_private: bool = True) -> dict:
    """Read the list of repos to audit.

    Private repos are not named in the tracked list. They sit beside it in
    `repos.local.json`, which git ignores, and are added here when that file exists.
    """
    path = Path(path)
    config = json.loads(path.read_text(encoding="utf-8"))
    private = path.with_name(PRIVATE_LIST)
    if include_private and private.is_file():
        extra = json.loads(private.read_text(encoding="utf-8")).get("repos", [])
        known = {repo["name"] for repo in config["repos"]}
        repeated = sorted(repo["name"] for repo in extra if repo["name"] in known)
        if repeated:
            raise ValueError("%s repeats a repo from %s: %s" % (PRIVATE_LIST, path.name, ", ".join(repeated)))
        config["repos"] = config["repos"] + extra
    return config
