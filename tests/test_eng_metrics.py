import importlib.machinery
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "eng-metrics"

_loader = importlib.machinery.SourceFileLoader("eng_metrics", str(SCRIPT))
_spec = importlib.util.spec_from_loader("eng_metrics", _loader)
eng_metrics = importlib.util.module_from_spec(_spec)
_loader.exec_module(eng_metrics)


def run_git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


def commit_files(cwd, files, message, name="Alice", email="alice@example.com"):
    for rel, content in files.items():
        path = Path(cwd) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    run_git(cwd, "add", *files.keys())
    run_git(
        cwd,
        "-c",
        "commit.gpgsign=false",
        "-c",
        f"user.name={name}",
        "-c",
        f"user.email={email}",
        "commit",
        "-m",
        message,
    )


def run_audit(cwd, env=None):
    res = subprocess.run(
        [sys.executable, str(SCRIPT), "audit"],
        cwd=cwd,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    return res.stdout


def extract_section(output, heading):
    marker = f"## {heading}"
    start = output.find(marker)
    if start == -1:
        return ""
    rest = output[start + len(marker) :]
    nxt = rest.find("\n## ")
    return rest if nxt == -1 else rest[:nxt]


class TestEngMetricsAudit(unittest.TestCase):
    def _build_coupling_repo(self, repo):
        run_git(repo, "init")
        for i in range(3):
            commit_files(repo, {"alpha.py": f"a = {i}\n", "beta.py": f"b = {i}\n"}, f"pair {i}")
        for i in range(3):
            commit_files(repo, {"solo.py": f"s = {i}\n"}, f"solo {i}")

    def test_change_coupling_reports_paired_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._build_coupling_repo(tmp)
            out = run_audit(tmp)
        coupling = extract_section(out, "Change coupling (files changed together)")
        rows = [line for line in coupling.splitlines() if "`alpha.py`" in line and "`beta.py`" in line]
        self.assertEqual(len(rows), 1, coupling)
        self.assertIn("| 3 |", rows[0])

    def test_change_coupling_excludes_solo_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._build_coupling_repo(tmp)
            out = run_audit(tmp)
        coupling = extract_section(out, "Change coupling (files changed together)")
        self.assertNotIn("solo.py", coupling)

    def test_single_owner_skips_single_email_with_two_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_git(tmp, "init")
            commit_files(tmp, {"app.py": "x = 1\n"}, "c1", name="Alice One", email="alice@example.com")
            commit_files(tmp, {"app.py": "x = 2\n"}, "c2", name="Alice Two", email="alice@example.com")
            commit_files(tmp, {"app.py": "x = 3\n"}, "c3", name="Alice One", email="alice@example.com")
            out = run_audit(tmp)
        owner = extract_section(out, "Single owner (bus factor)")
        self.assertIn("Single-author history", owner)

    def test_single_owner_flags_file_at_80_percent_or_more(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_git(tmp, "init")
            for i in range(4):
                commit_files(tmp, {"owned.py": f"x = {i}\n"}, f"a{i}", name="Alice", email="alice@example.com")
            commit_files(tmp, {"owned.py": "x = 99\n"}, "b0", name="Bob", email="bob@example.com")
            out = run_audit(tmp)
        owner = extract_section(out, "Single owner (bus factor)")
        rows = [line for line in owner.splitlines() if "`owned.py`" in line]
        self.assertEqual(len(rows), 1, owner)
        self.assertIn("| 5 |", rows[0])
        self.assertIn("80%", rows[0])

    def test_complexity_skipped_when_lizard_not_on_path(self):
        git_bin = shutil.which("git")
        self.assertIsNotNone(git_bin)
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            bin_dir = Path(tmp) / "bin"
            bin_dir.mkdir()
            os.symlink(git_bin, bin_dir / "git")
            run_git(repo, "init")
            commit_files(repo, {"app.py": "def f():\n    return 1\n"}, "init")
            env = dict(os.environ)
            env["PATH"] = str(bin_dir)
            out = run_audit(repo, env=env)
        ccn = extract_section(out, "Hotspots (commits x complexity)")
        self.assertIn("lizard not installed", ccn)

    @unittest.skipUnless(shutil.which("lizard"), "lizard not installed")
    def test_complexity_table_lists_branching_function(self):
        code = (
            "def classify(x):\n"
            "    if x < 0:\n"
            "        return 'neg'\n"
            "    elif x == 0:\n"
            "        return 'zero'\n"
            "    else:\n"
            "        return 'pos'\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            run_git(tmp, "init")
            commit_files(tmp, {"branchy.py": code}, "add classify")
            out = run_audit(tmp)
        ccn = extract_section(out, "Hotspots (commits x complexity)")
        rows = [line for line in ccn.splitlines() if "`branchy.py`" in line]
        self.assertEqual(len(rows), 1, ccn)
        self.assertIn("classify:1", rows[0])
        self.assertIn("CCN ", rows[0])


if __name__ == "__main__":
    unittest.main()
