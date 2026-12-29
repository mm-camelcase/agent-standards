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

    def settings(self) -> Optional[dict]:
        """A checkout has no GitHub settings, so the settings checks do not apply."""
        return None


class RemoteRepo:
    """A repo on GitHub, read through the `gh` command with GET requests only."""

    def __init__(self, owner: str, name: str, runner=None):
        self.slug = "%s/%s" % (owner, name)
        self._run = runner or _gh
        self._paths = None
        self._branch = None
        self._info = None
        self._settings = None

    def info(self) -> dict:
        if self._info is None:
            self._info = json.loads(self._run("repos/%s" % self.slug))
        return self._info

    def paths(self) -> frozenset:
        if self._paths is None:
            self._branch = self.info()["default_branch"]
            tree = json.loads(self._run("repos/%s/git/trees/%s?recursive=1" % (self.slug, quote(self._branch, safe=""))))
            self._paths = frozenset(i["path"] for i in tree.get("tree", []) if i.get("type") == "blob")
        return self._paths

    def read(self, path: str) -> Optional[str]:
        if path not in self.paths():
            return None
        url = "repos/%s/contents/%s?ref=%s" % (self.slug, quote(path), quote(self._branch, safe=""))
        return self._run(url, raw=True)

    def settings(self) -> Optional[dict]:
        """The GitHub settings the G checks read. A switch that cannot be read counts as off."""
        if self._settings is None:
            info = self.info()
            scans = info.get("security_and_analysis") or {}
            reporting = self._try("repos/%s/private-vulnerability-reporting" % self.slug)
            self._settings = {
                "public": info.get("visibility") == "public",
                "delete_branch_on_merge": bool(info.get("delete_branch_on_merge")),
                "dependency_alerts": self._try("repos/%s/vulnerability-alerts" % self.slug) is not None,
                "secret_scanning": _enabled(scans, "secret_scanning"),
                "push_protection": _enabled(scans, "secret_scanning_push_protection"),
                "vulnerability_reporting": bool(reporting and json.loads(reporting).get("enabled")),
                "rules": self._rules(info["default_branch"]),
            }
        return self._settings

    def _rules(self, branch: str) -> list:
        listed = self._try("repos/%s/rulesets" % self.slug)
        rules = []
        for item in json.loads(listed) if listed else []:
            detail = json.loads(self._run("repos/%s/rulesets/%d" % (self.slug, item["id"])))
            include = ((detail.get("conditions") or {}).get("ref_name") or {}).get("include") or []
            on_default = bool({"~DEFAULT_BRANCH", "~ALL", "refs/heads/" + branch} & set(include))
            rules.append({
                "active": detail.get("enforcement") == "active",
                "default_branch": detail.get("target") == "branch" and on_default,
                "bypass": len(detail.get("bypass_actors") or []),
                "types": sorted(rule.get("type", "") for rule in detail.get("rules") or []),
            })
        return rules

    def _try(self, endpoint: str) -> Optional[str]:
        """Read an endpoint that answers with an error when the feature is off."""
        try:
            return self._run(endpoint)
        except RuntimeError:
            return None


def _enabled(scans: dict, key: str) -> bool:
    return (scans.get(key) or {}).get("status") == "enabled"


def _gh(endpoint: str, raw: bool = False) -> str:
    command = ["gh", "api", "--method", "GET", endpoint]
    if raw:
        command += ["-H", "Accept: application/vnd.github.raw"]
    done = subprocess.run(command, capture_output=True)
    if done.returncode != 0:
        raise RuntimeError("gh api %s failed: %s" % (endpoint, done.stderr.decode(errors="replace").strip()[:200]))
    return done.stdout.decode("utf-8", errors="replace")


def load_standard(root) -> Standard:
    """Read the shared block, the template placeholders and the shared CI workflow's address from this repo."""
    root = Path(root)
    block = parse_block((root / "shared" / "rules-block.md").read_text(encoding="utf-8"))
    if block is None:
        raise ValueError("shared/rules-block.md has no rules block")
    template = (root / "templates" / "AGENTS.md").read_text(encoding="utf-8")
    shared_ci = json.loads((root / "repos.json").read_text(encoding="utf-8")).get("shared_ci", "")
    return Standard(block_version=block[0], block_body=normalise(block[1]), placeholders=placeholders_in(template), shared_ci=shared_ci)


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
