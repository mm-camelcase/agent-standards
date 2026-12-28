"""Switch settings on at GitHub. The only file in this repo that writes to GitHub.

Every call here turns a protection on. There is no call that turns one off,
deletes anything, or changes a repo's files. A test holds this file to that.
"""

import json
import subprocess

ON = {"status": "enabled"}

# check ID -> (method, endpoint pattern, body or None)
CALLS = {
    "G1": ("PATCH", "repos/%s", {"delete_branch_on_merge": True}),
    "G2": ("PUT", "repos/%s/vulnerability-alerts", None),
    "G3": ("PATCH", "repos/%s", {"security_and_analysis": {"secret_scanning": ON, "secret_scanning_push_protection": ON}}),
    "G4": ("PUT", "repos/%s/private-vulnerability-reporting", None),
}


def switch_on(slug: str, check: str, runner=None) -> None:
    """Switch one setting on for one repo. Raises if GitHub refuses."""
    method, pattern, body = CALLS[check]
    (runner or _gh)(method, pattern % slug, body)


def _gh(method: str, endpoint: str, body) -> None:
    command = ["gh", "api", "--method", method, endpoint]
    data = None
    if body is not None:
        command += ["--input", "-"]
        data = json.dumps(body).encode("utf-8")
    done = subprocess.run(command, input=data, capture_output=True)
    if done.returncode != 0:
        reason = (done.stderr or done.stdout).decode(errors="replace").strip()[:200]
        raise RuntimeError("gh api %s %s failed: %s" % (method, endpoint, reason))
