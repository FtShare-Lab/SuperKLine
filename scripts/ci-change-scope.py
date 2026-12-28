"""Classify GitHub push and PR diffs; unknown comparisons need the full matrix."""

import json
import os
import re
import subprocess
import sys
from urllib.error import URLError
from urllib.request import Request, urlopen


def documentation_only(event, base, head):
    if event not in {"push", "pull_request"} or not all(
        re.fullmatch("[0-9a-f]{40}", sha) for sha in (base, head)
    ):
        return False
    comparison = f"{base}...{head}" if event == "pull_request" else f"{base}..{head}"
    # Treat renames as deletion + addition so moving code into docs still runs CI.
    diff = subprocess.run(
        ["git", "diff", "--no-renames", "--name-only", "-z", comparison, "--"],
        capture_output=True,
    )
    if diff.returncode:
        return False
    paths = diff.stdout.split(b"\0")[:-1]
    document = rb"(?:README(?:\.en)?\.md|CHANGELOG\.md|CONTRIBUTING\.md|docs/(?:.+\.md|images/.+\.(?:png|jpe?g|webp)))"
    return bool(paths) and all(
        re.fullmatch(rb"(?:marketplace/ft-kline/)?" + document, path) for path in paths
    )


def passed_install_matrix(sha):
    base_url = f"{os.environ['GITHUB_API_URL']}/repos/{os.environ['GITHUB_REPOSITORY']}/actions"

    def read(path):
        request = Request(base_url + path, headers={
            "Authorization": "Bearer " + os.environ["GH_TOKEN"],
            "Accept": "application/vnd.github+json",
        })
        with urlopen(request, timeout=10) as response:
            return json.load(response)

    runs = read("/workflows/install.yml/runs?branch=test&event=push"
                f"&status=success&head_sha={sha}&per_page=1")["workflow_runs"]
    if not runs or runs[0]["head_sha"] != sha:
        return False
    jobs = read(f"/runs/{runs[0]['id']}/jobs?per_page=100")
    rows = jobs["jobs"]
    # A docs-only workflow skips both matrices. Only reuse an actual green run.
    return (len(rows) == jobs["total_count"]
            and all(job["conclusion"] == "success" for job in rows)
            and any(job["name"].startswith("macos-latest / Python ") for job in rows)
            and any(job["name"].startswith("DSH ") for job in rows))


def verified_code_before_docs(base, before, head):
    if not documentation_only("push", before, head):
        return False
    # A test push also represents the merged PR tree only when it contains the
    # current base. Walk back through consecutive documentation-only commits.
    history = subprocess.check_output(
        ["git", "rev-list", "--first-parent", "--max-count=32", before], text=True,
    ).splitlines()
    candidate = before
    for parent in history[1:]:
        if not documentation_only("push", parent, candidate):
            break
        candidate = parent
    if subprocess.run(["git", "merge-base", "--is-ancestor", base, candidate]).returncode:
        return False
    try:
        return passed_install_matrix(candidate)
    except (URLError, OSError, KeyError, ValueError):
        return False


if __name__ == "__main__":
    event, base, head = sys.argv[1:]
    docs = documentation_only(event, base, head)
    if not docs and event == "pull_request" and os.getenv("REUSE_TEST_PUSH") == "true":
        docs = verified_code_before_docs(base, os.environ["PREVIOUS_HEAD"], head)
    print("docs" if docs else "full")
