"""Evaluate a proposer against the labeled cases in evals/cases/.

Each case has a vulnerable target.py, a behavior test, and the rule(s) the
scanner should report. For every case we measure:

  detection   did the scanner report exactly the expected rules?
  outcome     what happened to the proposed fix at the gates

and summarize:

  fix rate          fixed / vulnerable cases
  proposal precision  fixed / proposals made (how often a proposal was good)
  caught bad fixes  proposals the gates rejected (would have been bad PRs)
  unsafe merges     bad proposals that passed the gates (should be 0)

Usage: python evals/run_evals.py [--proposer rules|claude|ollama] [--model NAME] [--out evals/results]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "src"))

from remediator.gates import default_test_cmd, verify  # noqa: E402
from remediator.proposers import get_proposer  # noqa: E402
from remediator.scanner import scan_source  # noqa: E402


def run(proposer_name: str, out_dir: Path, model: str | None = None) -> dict:
    proposer = get_proposer(proposer_name, model)
    label = proposer_name + (f"-{model.replace(':', '-')}" if model else "")
    rows = []
    for case in sorted((ROOT / "cases").iterdir()):
        if not case.is_dir():
            continue
        meta = json.loads((case / "case.json").read_text())
        src = (case / "target.py").read_text()
        found = scan_source(src, "target.py")
        got = sorted(f.rule for f in found)
        detected = got == sorted(meta["expect"])
        row = {"case": case.name, "expect": meta["expect"], "got": got,
               "detected": detected, "note": meta["note"]}
        if meta["expect"] and found:
            t0 = time.time()
            proposed = proposer.propose(src, found[0])
            v = verify(case, "target.py", src, proposed, found[0], default_test_cmd())
            if proposed is not None:
                import difflib
                pdir = out_dir / "patches" / label
                pdir.mkdir(parents=True, exist_ok=True)
                (pdir / f"{case.name}.diff").write_text("".join(difflib.unified_diff(
                    src.splitlines(True), proposed.splitlines(True), "a/target.py", "b/target.py")))
            row.update(outcome=v.outcome, detail=v.detail, lines_changed=v.lines_changed,
                       seconds=round(time.time() - t0, 1))
        else:
            row.update(outcome="n/a (decoy)" if not meta["expect"] else "missed")
        rows.append(row)
        print(f"{case.name:32s} detect={'ok' if detected else 'MISS'}  {row['outcome']}  {row.get('detail', '')}")

    vuln = [r for r in rows if r["expect"]]
    outcomes = Counter(r["outcome"] for r in vuln)
    proposals = sum(1 for r in vuln if r["outcome"] not in ("no_proposal", "missed"))
    fixed = outcomes["fixed"]
    decoys = [r for r in rows if not r["expect"]]
    summary = {
        "proposer": label,
        "cases": len(rows),
        "vulnerable_cases": len(vuln),
        "detection_recall": f"{sum(r['detected'] for r in vuln)}/{len(vuln)}",
        "decoy_false_positives": sum(1 for r in decoys if r["got"]),
        "fixed": fixed,
        "fix_rate": round(fixed / len(vuln), 3),
        "proposals": proposals,
        "proposal_precision": round(fixed / proposals, 3) if proposals else None,
        "caught_bad_fixes": proposals - fixed,
        "no_proposal": outcomes["no_proposal"],
        "outcomes": dict(outcomes),
    }
    if hasattr(proposer, "usage"):
        summary["usage"] = proposer.usage
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{label}.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=2))
    (out_dir / f"{label}.md").write_text(_markdown(summary, rows))
    return summary


def _markdown(s, rows) -> str:
    out = [f"# Eval results: `{s['proposer']}` proposer", "",
           "| Metric | Value |", "|---|---|",
           f"| Vulnerable cases | {s['vulnerable_cases']} (+{s['cases'] - s['vulnerable_cases']} decoy) |",
           f"| Detection recall | {s['detection_recall']} |",
           f"| Decoy false positives | {s['decoy_false_positives']} |",
           f"| Fixed (passed all gates) | {s['fixed']} |",
           f"| Fix rate | {s['fix_rate']:.0%} |",
           f"| Proposal precision | {s['proposal_precision']:.0%} |" if s["proposal_precision"] is not None else "| Proposal precision | n/a |",
           f"| Bad fixes caught by gates | {s['caught_bad_fixes']} |",
           f"| No proposal (left for a human) | {s['no_proposal']} |",
           "", "| Case | Expected | Outcome | Lines changed | Note |", "|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['case']} | {', '.join(r['expect']) or 'none'} | {r['outcome']} | "
                   f"{r.get('lines_changed', '')} | {r['note']} |")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--proposer", default="rules", choices=["rules", "claude", "ollama"])
    ap.add_argument("--model", default=None, help="model name for claude/ollama")
    ap.add_argument("--out", default=str(ROOT / "results"))
    a = ap.parse_args()
    print(json.dumps(run(a.proposer, Path(a.out), a.model), indent=2))
