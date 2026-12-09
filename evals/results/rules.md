# Eval results: `rules` proposer

| Metric | Value |
|---|---|
| Vulnerable cases | 13 (+1 decoy) |
| Detection recall | 13/13 |
| Decoy false positives | 0 |
| Fixed (passed all gates) | 9 |
| Fix rate | 69% |
| Proposal precision | 82% |
| Bad fixes caught by gates | 2 |
| No proposal (left for a human) | 2 |

| Case | Expected | Outcome | Lines changed | Note |
|---|---|---|---|---|
| 01_weak_hash_md5 | PY003 | fixed | 2 | MD5 integrity checksum; sha256 is a drop-in fix |
| 02_weak_hash_new_sha1 | PY003 | fixed | 2 | hashlib.new("sha1") for password hashing |
| 03_tls_verify_off | PY005 | fixed | 2 | requests with verify=False |
| 04_tls_verify_multiline | PY005 | fixed | 1 | verify=False on its own line in a multi-line call |
| 05_insecure_mktemp | PY006 | fixed | 2 | tempfile.mktemp race condition |
| 06_jinja_autoescape_false | PY007 | fixed | 2 | autoescape explicitly disabled |
| 07_jinja_autoescape_missing | PY007 | fixed | 2 | autoescape left at the insecure default |
| 08_shell_simple | PY001 | fixed | 3 | single command, safe to split into argv |
| 09_shell_pipeline | PY001 | tests_failed | 3 | uses a shell pipe; naive argv split breaks behavior |
| 10_eval_config | PY004 | fixed | 3 | eval used to parse a dict literal; literal_eval is a drop-in |
| 11_eval_calculator | PY004 | tests_failed | 3 | eval used for arithmetic; literal_eval cannot evaluate operators |
| 12_pickle_cache | PY002 | no_proposal | 0 | pickle for a JSON-shaped cache; needs a format change |
| 13_sql_fstring | PY008 | no_proposal | 0 | f-string SQL; needs parameterized query |
| 14_decoy_md5_cache_key | none | n/a (decoy) |  | MD5 marked usedforsecurity=False for a cache key; must NOT be flagged |
