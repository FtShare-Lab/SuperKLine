"""Classify GitHub push and PR diffs; unknown comparisons need the full matrix."""

import json
import os
import re
import subprocess
import sys
from urllib.error import URLError
from urllib.request import Request, urlopen


DOCUMENT = re.compile(
    rb"(?:marketplace/ft-kline/)?(?:README(?:\.en)?\.md|CHANGELOG\.md|CONTRIBUTING\.md"
    rb"|docs/(?:.+\.md|images/.+\.(?:png|jpe?g|webp)))"
)
# Keep unknown paths on the complete matrix. Only shared display assets and
# test cases are known to be covered by the Ubuntu 3.13 browser/package job.
DISPLAY_OR_TEST = re.compile(
    rb"(?:(?:marketplace/(?:ft-kline|workbuddy)/)?(?:view/kline\.html|locale/[^/]+\.json)"
    rb"|lib/(?:client\.js(?:\.map)?|client/generated-view\.js)"
    rb"|tests/(?:.+\.test\.(?:mjs|ts)|(?:.*/)?test_[^/]+\.py))"
)


# These files run in Linux CI or generate the release archive there.
PACKAGING = {b"scripts/build-release-package.mjs", b"scripts/ci-change-scope.py",
             b"lib/types/client/generated-view.d.ts"}
RELEASE_JSON = re.compile(
    rb"(?:(?:marketplace/(?:ft-kline|workbuddy)/)?(?:package\.json|codex_runtime/catalog-(?:cli|desktop)\.json)"
    rb"|config/dsh-tool-catalog\.json|plugins/ftai/package\.json|\.codebuddy-plugin/marketplace\.json"
    rb"|(?:marketplace|plugins)/(?:ft-kline|workbuddy)/(?:\.(?:codex|codebuddy)-plugin/)?plugin\.json)"
)


def release_metadata(manifest):
    """Ignore only version pins, archive filenames and documentation image packaging."""
    version = manifest.pop("version", None)
    if isinstance(version, str) and re.fullmatch(r"\d+\.\d+\.\d+", version):
        for key in ("pack:release", "pack:codex", "smoke:codex-package"):
            scripts = manifest.get("scripts", {})
            if key in scripts:
                scripts[key] = scripts[key].replace(f"-v{version}.", "-v<VERSION>.")
    if "files" in manifest:
        manifest["files"] = [name for name in manifest["files"]
                             if not name.lstrip("!").startswith("docs/images/")]
    for plugin in manifest.get("plugins", []):
        if isinstance(plugin, dict) and plugin.get("name") == "superkline":
            plugin.pop("version", None)
    return manifest


def only_release_metadata(path, base, head):
    try:
        values = [release_metadata(json.loads(subprocess.check_output(
            ["git", "show", f"{rev}:{path.decode()}"], stderr=subprocess.DEVNULL,
        ))) for rev in (base, head)]
        return values[0] == values[1]
    except (subprocess.CalledProcessError, ValueError, TypeError, AttributeError):
        return False


def diff_suite(event, base, head):
    if event not in {"push", "pull_request"} or not all(
        re.fullmatch("[0-9a-f]{40}", sha) for sha in (base, head)
    ):
        return "full"
    comparison = f"{base}...{head}" if event == "pull_request" else f"{base}..{head}"
    # Treat renames as deletion + addition so moving code into docs still runs CI.
    diff = subprocess.run(
        ["git", "diff", "--no-renames", "--name-only", "-z", comparison, "--"],
        capture_output=True,
    )
    if diff.returncode:
        return "full"
    paths = diff.stdout.split(b"\0")[:-1]
    if paths and all(DOCUMENT.fullmatch(path) for path in paths):
        return "docs"
    remaining = [p for p in paths if not (DOCUMENT.fullmatch(p) or DISPLAY_OR_TEST.fullmatch(p) or p in PACKAGING)]
    if paths and not remaining:
        return "focused"
    if remaining and all(RELEASE_JSON.fullmatch(p) for p in remaining):
        # Use the same merge base as the three-dot PR diff for blob comparisons.
        if event == "pull_request":
            base = subprocess.check_output(["git", "merge-base", base, head], text=True).strip()
        if all(only_release_metadata(p, base, head) for p in remaining):
            return "focused"
    return "full"


def passed_pr_checks(sha, base):
    base_url = f"{os.environ['GITHUB_API_URL']}/repos/{os.environ['GITHUB_REPOSITORY']}/actions"

    def read(path):
        request = Request(base_url + path, headers={
            "Authorization": "Bearer " + os.environ["GH_TOKEN"],
            "Accept": "application/vnd.github+json",
        })
        with urlopen(request, timeout=10) as response:
            return json.load(response)

    runs = read("/workflows/install.yml/runs?event=pull_request"
                f"&status=success&head_sha={sha}&per_page=10")["workflow_runs"]
    for run in runs:
        if run["head_sha"] != sha or not any(
            str(pr["number"]) == os.environ["PR_NUMBER"] for pr in run["pull_requests"]
        ):
            continue
        jobs = read(f"/runs/{run['id']}/jobs?per_page=100")["jobs"]
        passed = {job["name"] for job in jobs if job["conclusion"] == "success"}
        # The scope job records the base SHA at execution time. An older base
        # or a docs-only pass cannot vouch for the candidate's runtime.
        if {f"Check changed files ({base})", "ubuntu-latest / Python 3.13", "PR acceptance"} <= passed:
            return True
    return False


def verified_previous_code(base, before, head):
    # Find the code revision immediately preceding adjacent documentation edits.
    history = subprocess.check_output(
        ["git", "rev-list", "--first-parent", "--max-count=32", before], text=True,
    ).splitlines()
    candidate = before
    for parent in history[1:]:
        if diff_suite("push", parent, candidate) != "docs":
            break
        candidate = parent
    # Equal file trees on unrelated histories can merge into the base differently.
    for older, newer in ((base, candidate), (candidate, head)):
        if subprocess.run(["git", "merge-base", "--is-ancestor", older, newer]).returncode:
            return False
    try:
        return passed_pr_checks(candidate, base)
    except (URLError, OSError, KeyError, ValueError):
        return False


def select_suite(event, base, head):
    if event == "push":
        return "branch"
    suite = diff_suite(event, base, head)
    if suite != "docs" and event == "pull_request" and os.getenv("REUSE_PR") == "true":
        before = os.environ["PREVIOUS_HEAD"]
        incremental = diff_suite("push", before, head)
        if incremental in {"docs", "focused"} and incremental != suite and verified_previous_code(base, before, head):
            return incremental
    return suite


if __name__ == "__main__":
    print(select_suite(*sys.argv[1:]))
