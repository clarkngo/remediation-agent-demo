from remediator.proposers import RuleProposer
from remediator.scanner import scan_source


def rules(src):
    return [f.rule for f in scan_source(src)]


def test_scanner_flags_and_ignores():
    assert rules("import hashlib\nhashlib.md5(b'x')") == ["PY003"]
    assert rules("import hashlib\nhashlib.md5(b'x', usedforsecurity=False)") == []
    assert rules("import subprocess\nsubprocess.run('ls', shell=True)") == ["PY001"]
    assert rules("import subprocess\nsubprocess.run(['ls'])") == []
    assert rules("from jinja2 import Environment\nEnvironment(autoescape=True)") == []
    assert rules("c.execute('SELECT 1 WHERE a = ?', (x,))") == []
    assert rules("c.execute(f'SELECT {x}')") == ["PY008"]


def test_rule_fix_adds_import():
    src = "import subprocess\n\n\ndef f(p):\n    return subprocess.run(f\"wc -l {p}\", shell=True)\n"
    out = RuleProposer().propose(src, scan_source(src)[0])
    assert "import shlex" in out and "shell=False" in out and rules(out) == []
