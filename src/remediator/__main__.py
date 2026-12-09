"""CLI.

  python -m remediator scan PATH
  python -m remediator fix PATH [--proposer rules|claude] [--root .] [--report out.md]

`fix` applies only proposals that pass every gate, and writes a PR body
listing the evidence for each one.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .gates import default_test_cmd, verify
from .proposers import get_proposer
from .scanner import RULES, scan_path


def main(argv=None):
    ap = argparse.ArgumentParser(prog="remediator")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan")
    s.add_argument("path")
    s.add_argument("--json", action="store_true")
    f = sub.add_parser("fix")
    f.add_argument("path")
    f.add_argument("--root", default=".")
    f.add_argument("--proposer", default="rules", choices=["rules", "claude", "ollama"])
    f.add_argument("--model", default=None)
    f.add_argument("--report", default=None)
    a = ap.parse_args(argv)

    if a.cmd == "scan":
        found = scan_path(Path(a.path))
        if a.json:
            print(json.dumps([x.to_dict() for x in found], indent=2))
        else:
            for x in found:
                print(f"{x.path}:{x.line}  {x.rule}  {x.message}")
            print(f"{len(found)} finding(s)")
        return 0

    root = Path(a.root).resolve()
    proposer = get_proposer(a.proposer, a.model)
    rows = []
    # Re-scan after each applied fix so line numbers stay correct.
    # Failed findings are remembered by (file, rule, source text) since lines can shift.
    def key(x):
        text = Path(x.path).read_text().splitlines()[x.line - 1].strip()
        return (x.path, x.rule, text)

    failed = set()
    while True:
        pending = [x for x in scan_path(Path(a.path)) if key(x) not in failed]
        if not pending:
            break
        x = pending[0]
        path = Path(x.path).resolve()
        rel = str(path.relative_to(root))
        original = path.read_text()
        proposed = proposer.propose(original, x)
        v = verify(root, rel, original, proposed, x, default_test_cmd())
        rows.append((rel, x, v))
        print(f"{rel}:{x.line} {x.rule} -> {v.outcome} {v.detail}")
        if v.ok:
            path.write_text(proposed)
        else:
            failed.add(key(x))

    fixed = [r for r in rows if r[2].ok]
    if a.report:
        lines = ["Automated remediation. Every change below passed all gates:",
                 "parses, test suite passes, targeted finding gone on re-scan, no new findings.", "",
                 "| File | Rule | Issue | Lines changed |", "|---|---|---|---|"]
        lines += [f"| `{rel}` | {x.rule} | {RULES[x.rule]} | {v.lines_changed} |" for rel, x, v in fixed]
        skipped = [r for r in rows if not r[2].ok]
        if skipped:
            lines += ["", "Not fixed automatically (needs a human):", ""]
            lines += [f"- `{rel}:{x.line}` {x.rule}: {v.outcome}" for rel, x, v in skipped]
        lines += ["", f"Proposer: `{proposer.name}`"]
        Path(a.report).write_text("\n".join(lines) + "\n")
    print(f"{len(fixed)} fixed, {len(rows) - len(fixed)} left for a human")
    return 0


if __name__ == "__main__":
    sys.exit(main())
