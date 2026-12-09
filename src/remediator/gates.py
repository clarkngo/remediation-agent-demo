"""Deterministic gates every proposed fix must pass before it becomes a PR.

1. It parses.
2. The project's tests still pass (behavior preserved).
3. A re-scan shows the targeted finding is gone.
4. A re-scan shows no new findings were introduced.
"""
from __future__ import annotations

import ast
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from .scanner import Finding, scan_source

IGNORE = shutil.ignore_patterns(".git", ".venv", "__pycache__", ".pytest_cache")


@dataclass
class Verdict:
    outcome: str  # fixed | no_proposal | syntax_error | tests_failed | finding_remains | new_finding
    detail: str = ""
    lines_changed: int = 0

    @property
    def ok(self):
        return self.outcome == "fixed"


def _changed(a: str, b: str) -> int:
    import difflib
    return sum(1 for l in difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm="", n=0)
               if l[:1] in "+-" and not l.startswith(("+++", "---")))


def verify(root: Path, rel: str, original: str, proposed: str | None, finding: Finding,
           test_cmd: list[str], timeout: int = 120) -> Verdict:
    if proposed is None:
        return Verdict("no_proposal")
    n = _changed(original, proposed)
    try:
        ast.parse(proposed)
    except SyntaxError as e:
        return Verdict("syntax_error", str(e), n)

    before = Counter(f.rule for f in scan_source(original, rel))
    after = Counter(f.rule for f in scan_source(proposed, rel))
    if after[finding.rule] >= before[finding.rule]:
        return Verdict("finding_remains", f"{finding.rule} still present", n)
    new = [r for r in after if after[r] > before[r]]
    if new:
        return Verdict("new_finding", ", ".join(new), n)

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(root, work, ignore=IGNORE)
        (work / rel).write_text(proposed)
        r = subprocess.run(test_cmd, cwd=work, capture_output=True, text=True, timeout=timeout)
        if r.returncode != 0:
            tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
            return Verdict("tests_failed", " | ".join(tail), n)
    return Verdict("fixed", "", n)


def default_test_cmd() -> list[str]:
    return [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"]
