# remediation-agent-demo

**Project page:** https://clarkngo.github.io/remediation-agent-demo/

A small, working model of **automated security remediation**: find vulnerabilities, propose fixes, prove each fix is safe, and only then open a pull request. It also measures how good the proposer is, with an eval set, so "the agent fixes things" becomes a number.

There are two kinds of vulnerability, and they need different tools:

| Kind | Example | Fixed by |
|---|---|---|
| Vulnerable **dependency** | `urllib3==1.26.17` has published advisories | **Dependabot** (version bump PRs), configured in `.github/dependabot.yml` |
| Vulnerable **code** | `requests.get(url, verify=False)` | The **remediator** in `src/remediator/`, because no version bump can fix your own code |

## How the remediator works

```
scan ──> propose ──> gates ──> PR
 │          │          │
 │          │          ├─ 1. patch parses
 │          │          ├─ 2. test suite still passes (behavior preserved)
 │          │          ├─ 3. re-scan: targeted finding is gone
 │          │          └─ 4. re-scan: no new findings introduced
 │          │
 │          ├─ rules:  deterministic rewrites (fast, cheap, context-blind)
 │          ├─ ollama: a local model (free) proposes a minimal patch
 │          └─ claude: same prompt, hosted model
 │
 └─ AST scanner, 8 rules (shell=True, pickle, MD5/SHA-1, eval, verify=False,
    mktemp, Jinja2 autoescape, SQL string formatting)
```

The key design choice: **the proposer is never trusted.** A rule or a model can be wrong; the deterministic gates decide what becomes a PR. A proposal that fails any gate is dropped and the finding is left for a human, so teams only see PRs that already have evidence attached.

## Eval results

`evals/cases/` has 13 labeled vulnerable files plus 1 decoy (MD5 marked `usedforsecurity=False` for a cache key, which must not be flagged). Each case has a behavior test. Some cases are built so that the obvious mechanical fix is wrong (for example, splitting a shell pipeline into an argv list breaks it).

Current results for the `rules` proposer (`python evals/run_evals.py --proposer rules`):

| Metric | Value |
|---|---|
| Detection recall | 13/13 |
| Decoy false positives | 0 |
| Fixed (passed all gates) | 9 of 13 (69%) |
| Proposal precision | 9 of 11 proposals (82%) |
| Bad fixes caught by gates | 2 (shell pipeline, eval used for arithmetic) |
| No proposal, left for a human | 2 (pickle cache, f-string SQL) |

Full per-case table: [`evals/results/rules.md`](evals/results/rules.md).

### Local models compared (Ollama, free, no API key)

The same 13 cases, same prompt, same gates, with four local models at temperature 0:

| Proposer | Fixed | Fix rate | Bad fixes caught by gates |
|---|---|---|---|
| rules | 9 | 69% | 2 (+2 no proposal) |
| qwen2.5:7b | 9 | 69% | 4 |
| qwen3.5:9b | 8 | 62% | 5 |
| llama3.1:8b | 9 | 69% | 4 |
| mistral-nemo:12b | 10 | 77% | 3 |

Per case (✅ passed every gate, ❌ rejected and why, – no proposal):

| Case | rules | qwen2.5 7b | qwen3.5 9b | llama3.1 8b | mistral-nemo 12b |
|---|---|---|---|---|---|
| 01 MD5 checksum | ✅ | ✅ | ✅ | ✅ | ✅ |
| 02 SHA-1 password | ✅ | ✅ | ✅ | ✅ | ✅ |
| 03 verify=False | ✅ | ✅ | ✅ | ✅ | ✅ |
| 04 verify=False, multi-line | ✅ | ✅ | ✅ | ✅ | ✅ |
| 05 mktemp | ✅ | ❌ still vulnerable | ❌ tests | ✅ | ✅ |
| 06 Jinja autoescape=False | ✅ | ✅ | ✅ | ✅ | ✅ |
| 07 Jinja autoescape missing | ✅ | ✅ | ✅ | ❌ still vulnerable | ✅ |
| 08 shell=True, single command | ✅ | ✅ | ✅ | ✅ | ✅ |
| 09 shell=True, pipeline | ❌ tests | ✅ | ❌ tests | ✅ | ✅ |
| 10 eval for a dict literal | ✅ | ❌ tests | ❌ tests | ❌ still vulnerable | ❌ tests |
| 11 eval for arithmetic | ❌ tests | ❌ tests | ❌ tests | ❌ still vulnerable | ❌ tests |
| 12 pickle cache | – | ❌ still vulnerable | ❌ still vulnerable | ❌ still vulnerable | ❌ still vulnerable |
| 13 f-string SQL | – | ✅ | ✅ | ✅ | ✅ |

What the numbers say:

- **Models and rules fail in different places.** Every model parameterized the SQL query, which the rules can't do, but most missed the `eval` to `ast.literal_eval` swap the rules get right. Rules first with a model as fallback would cover 11 of 13 with mistral-nemo (derived from the table above, not run as its own pipeline).
- **The gates matter more than the proposer.** Every model produced at least 3 wrong fixes. One example: mistral-nemo replaced `eval(expr)` with `math.eval(expr)`, a function that doesn't exist. The test gate rejected it. Without gates, those would have been PRs.
- **"Still vulnerable" is a common failure.** Models often returned code that looked changed but kept the finding (pickle in all four). Re-scanning after the patch catches this; trusting the model's claim would not.
- No model fixed cases 11 or 12, which need a real design change (a safe expression parser, a new file format). Those should go to a human.

Every proposed patch is saved in `evals/results/patches/<proposer>/` for review.

Run it yourself:

```bash
ollama pull mistral-nemo:12b
python evals/run_evals.py --proposer ollama --model mistral-nemo:12b
```

A hosted model drops in the same way (`--proposer claude`, needs `ANTHROPIC_API_KEY`), so it can be compared on the same table.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
pytest -q                                          # app + remediator tests
PYTHONPATH=src python -m remediator scan app       # 2 findings in app/inventory.py
PYTHONPATH=src python -m remediator fix app --report pr.md   # applies only gated fixes
python evals/run_evals.py --proposer rules
```

## GitHub automation

- **Dependabot** (`.github/dependabot.yml`): weekly pip updates, with minor and patch bumps grouped into one PR to cut noise; monthly GitHub Actions updates. Security updates open PRs for the advisories on the deliberately old pins in `requirements.txt`.
- **CI** (`.github/workflows/ci.yml`): tests, a report-only scan, and the rules eval, with results in the job summary. Dependabot PRs run through it too.
- **Remediate** (`.github/workflows/remediate.yml`): manual trigger. Runs `fix` on `app/` and opens one PR whose body lists every change and the gates it passed. Uses Claude if an `ANTHROPIC_API_KEY` secret is set, otherwise the rules.

## Limits

- The scanner is a teaching-sized AST matcher, not CodeQL or Bandit. It has no data-flow analysis, so it flags `eval` on any non-constant input, tainted or not.
- The gates are only as strong as the tests. A fix that changes behavior the tests don't cover can pass.
- The eval set is small and hand-written. It shows the method (labeled cases, decoys, deliberately tempting wrong fixes, precision vs. fix rate) more than it measures any proposer at scale.
- `requirements.txt` pins old versions on purpose. Don't copy them.
