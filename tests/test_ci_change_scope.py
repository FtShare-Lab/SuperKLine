import io
import json
import os
import runpy
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch


scope = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/ci-change-scope.py"))
select = scope["select_suite"]
base, head = "a" * 40, "b" * 40


class ChangeScopeTests(unittest.TestCase):
    def test_push_and_dispatch(self):
        self.assertEqual(select("push", base, head), "branch")
        self.assertEqual(select("workflow_dispatch", "", head), "full")

    @patch.dict(os.environ, {"REUSE_PR": "false"})
    def test_pr_paths(self):
        cases = [
            (["README.md", "marketplace/ft-kline/README.md"], "docs"),
            (["view/kline.html", "lib/client.js.map", "marketplace/workbuddy/view/kline.html"], "focused"),
            (["tests/test_chart.py", "docs/guide.md"], "focused"),
            (["README.md", "requirements.txt"], "full"),
            (["src/client/native-sidebar.tsx", "lib/client.js"], "full"),
            ([".github/workflows/install.yml"], "full"),
            ([], "full"),
        ]
        for paths, expected in cases:
            with self.subTest(paths=paths):
                diff = subprocess.CompletedProcess([], 0, b"".join(p.encode() + b"\0" for p in paths))
                with patch("subprocess.run", return_value=diff):
                    self.assertEqual(select("pull_request", base, head), expected)

    def test_release_metadata_keeps_runtime_changes_visible(self):
        normalize = scope["release_metadata"]
        def manifest(version, dependency="1", extra_file=""):
            return {"version": version, "scripts": {"pack:release": f"pack out-v{version}.tgz"},
                    "dependencies": {"runtime": dependency}, "files": ["lib", extra_file] if extra_file else ["lib"]}
        self.assertEqual(normalize(manifest("0.10.0")), normalize(manifest("0.10.1", extra_file="!docs/images/qa")))
        self.assertNotEqual(normalize(manifest("0.10.0")), normalize(manifest("0.10.1", dependency="2")))
        self.assertNotEqual(normalize(manifest("0.10.0")), normalize(manifest("0.10.1", extra_file="!lib")))

    @patch.dict(os.environ, {"REUSE_PR": "true", "PREVIOUS_HEAD": "c" * 40})
    def test_incremental_requires_verified_previous_code(self):
        for verified in (False, True):
            for incremental in ("docs", "focused"):
                with self.subTest(verified=verified, incremental=incremental):
                    with patch.dict(select.__globals__, verified_previous_code=lambda *_: verified):
                        with patch.dict(select.__globals__, diff_suite=lambda event, *_: "full" if event == "pull_request" else incremental):
                            self.assertEqual(select("pull_request", base, head), incremental if verified else "full")

    @patch.dict(os.environ, {"GITHUB_API_URL": "https://example.invalid", "GITHUB_REPOSITORY": "org/repo",
                             "GH_TOKEN": "fixture", "PR_NUMBER": "79"})
    def test_prior_run_requires_same_pr_base_and_real_install(self):
        for number, tested_base, install, expected in [
            (79, base, "success", True), (79, base, "skipped", False),
            (79, head, "success", False), (80, base, "success", False),
        ]:
            runs = {"workflow_runs": [{"id": 1, "head_sha": head, "pull_requests": [{"number": number}]}]}
            jobs = {"jobs": [
                {"name": f"Check changed files ({tested_base})", "conclusion": "success"},
                {"name": "ubuntu-latest / Python 3.13", "conclusion": install},
                {"name": "PR acceptance", "conclusion": "success"},
            ]}

            def read(request, timeout):
                response = runs if "/workflows/" in request.full_url else jobs
                return io.BytesIO(json.dumps(response).encode())

            with patch.dict(scope["passed_pr_checks"].__globals__, urlopen=read):
                self.assertEqual(scope["passed_pr_checks"](head, base), expected)
