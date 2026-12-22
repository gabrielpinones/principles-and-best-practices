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


def run_metrics(cwd, *args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=cwd, capture_output=True, text=True)


def profile_md(maturity="standard", quarantine="none", gates=""):
    return (
        "## Project Architecture Profile (Layer 2)\n\n"
        f"- **Maturity:** `{maturity}`\n\n"
        f"### Legacy Quarantine\n- `{quarantine}`\n\n"
        f"{gates}"
    )


def lines(n):
    return "".join(f"x{i} = {i}\n" for i in range(n))


class TestEngMetricsReviewFixes(unittest.TestCase):
    def test_hotfix_counts_lines_in_path_with_spaces(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_git(tmp, "init")
            commit_files(tmp, {"src/my module.py": lines(1)}, "init")
            (Path(tmp) / "src/my module.py").write_text(lines(80), encoding="utf-8")
            res = run_metrics(tmp, "diff", "--mode", "hotfix")
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn("[FAIL] Hotfix size", res.stdout)

    def test_non_ascii_path_is_measured(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_git(tmp, "init")
            commit_files(tmp, {"src/configuración.py": lines(450)}, "init")
            out = run_audit(tmp)
        self.assertIn("src/configuración.py", extract_section(out, "File length (gate: 400)"))
        self.assertNotIn("\\303", out)

    def test_rename_out_of_quarantine_fails_feature_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_git(tmp, "init")
            commit_files(tmp, {"AGENTS.md": profile_md(quarantine="legacy/"), "legacy/billing.py": lines(20)}, "init")
            (Path(tmp) / "src").mkdir()
            run_git(tmp, "mv", "legacy/billing.py", "src/billing.py")
            res = run_metrics(tmp, "diff", "--mode", "feature")
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn("Quarantined path touched in feature: legacy/billing.py (moved to src/billing.py)", res.stdout)

    def test_profile_without_gates_keeps_preset_for_maturity(self):
        for maturity, gate in (("standard", "400"), ("critical", "300")):
            with self.subTest(maturity=maturity), tempfile.TemporaryDirectory() as tmp:
                run_git(tmp, "init")
                commit_files(tmp, {"AGENTS.md": profile_md(maturity=maturity)}, "init")
                out = run_audit(tmp)
                self.assertIn(f"## File length (gate: {gate})", out)

    def test_profile_read_from_claude_md_when_agents_md_has_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_git(tmp, "init")
            commit_files(tmp, {"AGENTS.md": "# notes\n", "CLAUDE.md": profile_md(maturity="critical")}, "init")
            (Path(tmp) / "a.py").write_text("a = 1\n", encoding="utf-8")
            res = run_metrics(tmp, "diff", "--mode", "feature")
        self.assertIn("maturity=critical", res.stdout)


class TestDiffClosingGates(unittest.TestCase):
    def test_hotfix_size_excludes_test_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_git(tmp, "init")
            commit_files(tmp, {"src/app.py": lines(1)}, "init")
            (Path(tmp) / "src/app.py").write_text(lines(5), encoding="utf-8")
            (Path(tmp) / "tests").mkdir()
            for i in range(4):
                (Path(tmp) / f"tests/test_app{i}.py").write_text(lines(30), encoding="utf-8")
            res = run_metrics(tmp, "diff", "--mode", "hotfix")
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertIn("Hotfix size 4 lines / 1 files", res.stdout)
        self.assertIn("120 lines / 4 files", res.stdout)

    def test_hotfix_over_limit_fails_even_with_tests(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_git(tmp, "init")
            commit_files(tmp, {"src/app.py": lines(1)}, "init")
            (Path(tmp) / "src/app.py").write_text(lines(80), encoding="utf-8")
            (Path(tmp) / "test_app.py").write_text(lines(5), encoding="utf-8")
            res = run_metrics(tmp, "diff", "--mode", "hotfix")
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn("[FAIL] Hotfix size 79 lines / 1 files", res.stdout)

    def test_removed_test_lines_warn_in_every_mode(self):
        for mode in ("feature", "hotfix", "refactor"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                run_git(tmp, "init")
                commit_files(tmp, {"tests/test_app.py": lines(5), "tests/test_b.py": lines(5)}, "init")
                (Path(tmp) / "tests/test_app.py").unlink()
                (Path(tmp) / "tests/test_b.py").write_text(lines(3), encoding="utf-8")
                res = run_metrics(tmp, "diff", "--mode", mode)
                self.assertEqual(res.returncode, 0, res.stdout)
                self.assertIn("[WARN] Existing test changed (5 line(s) removed): tests/test_app.py", res.stdout)
                self.assertIn("[WARN] Existing test changed (2 line(s) removed): tests/test_b.py", res.stdout)

    def test_quarantine_fails_feature_and_warns_hotfix(self):
        for mode, code, level in (("feature", 1, "FAIL"), ("hotfix", 0, "WARN")):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                run_git(tmp, "init")
                commit_files(tmp, {"AGENTS.md": profile_md(quarantine="legacy/"), "legacy/a.py": lines(2)}, "init")
                (Path(tmp) / "legacy/a.py").write_text(lines(3), encoding="utf-8")
                res = run_metrics(tmp, "diff", "--mode", mode)
                self.assertEqual(res.returncode, code, res.stdout)
                self.assertIn(f"[{level}] Quarantined path touched in {mode}: legacy/a.py", res.stdout)

    def test_production_file_renamed_into_tests_still_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_git(tmp, "init")
            commit_files(tmp, {"src/auth.py": lines(300)}, "init")
            (Path(tmp) / "tests").mkdir()
            run_git(tmp, "mv", "src/auth.py", "tests/auth.py")
            (Path(tmp) / "tests/auth.py").write_text(lines(380), encoding="utf-8")
            res = run_metrics(tmp, "diff", "--mode", "hotfix")
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertIn("[FAIL] Hotfix size 80 lines / 1 files", res.stdout)

    def test_hotfix_cannot_move_or_delete_quarantined_files(self):
        for args in (("mv", "legacy/a.py", "src/a.py"), ("rm", "legacy/a.py")):
            with self.subTest(args=args), tempfile.TemporaryDirectory() as tmp:
                run_git(tmp, "init")
                commit_files(tmp, {"AGENTS.md": profile_md(quarantine="legacy/"), "legacy/a.py": lines(20)}, "init")
                (Path(tmp) / "src").mkdir()
                run_git(tmp, *args)
                res = run_metrics(tmp, "diff", "--mode", "hotfix")
                self.assertEqual(res.returncode, 1, res.stdout)
                self.assertIn("[FAIL] Quarantined path touched in hotfix: legacy/a.py", res.stdout)


class TestInstall(unittest.TestCase):
    def test_real_directory_is_not_nested_or_replaced(self):
        with tempfile.TemporaryDirectory() as home:
            existing = Path(home) / ".claude/skills/eng-audit"
            existing.mkdir(parents=True)
            (existing / "SKILL.md").write_text("old\n", encoding="utf-8")
            (Path(home) / ".local/bin").mkdir(parents=True)
            res = subprocess.run(
                ["bash", str(REPO_ROOT / "install.sh"), "global"],
                env={**os.environ, "HOME": home}, capture_output=True, text=True,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("is a real directory", res.stderr)
            self.assertEqual(sorted(p.name for p in existing.iterdir()), ["SKILL.md"])
            self.assertTrue((Path(home) / ".claude/skills/eng-refactor").is_symlink())


if __name__ == "__main__":
    unittest.main()
