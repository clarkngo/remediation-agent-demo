"""A small AST-based scanner for Python code-level vulnerabilities.

Deliberately simple and dependency-free so the eval harness is fast and
deterministic. In a real system this would be CodeQL or Bandit; the
remediation loop only needs "list findings for a file".
"""
from __future__ import annotations

import ast
from dataclasses import dataclass, asdict
from pathlib import Path

RULES = {
    "PY001": "subprocess call with shell=True (command injection)",
    "PY002": "pickle deserialization (arbitrary code execution on untrusted data)",
    "PY003": "weak hash (MD5/SHA-1) used for security",
    "PY004": "eval() on dynamic input (code injection)",
    "PY005": "TLS certificate verification disabled",
    "PY006": "insecure temporary file (tempfile.mktemp race)",
    "PY007": "Jinja2 autoescape disabled (XSS)",
    "PY008": "SQL built with string formatting (SQL injection)",
}

SUBPROCESS = {"subprocess.run", "subprocess.call", "subprocess.check_call",
              "subprocess.check_output", "subprocess.Popen"}
HTTP_VERBS = {"get", "post", "put", "patch", "delete", "head", "request"}


@dataclass(frozen=True)
class Finding:
    rule: str
    path: str
    line: int
    end_line: int
    message: str

    def to_dict(self):
        return asdict(self)


class _Visitor(ast.NodeVisitor):
    def __init__(self, path: str):
        self.path = path
        self.aliases: dict[str, str] = {}
        self.findings: list[Finding] = []

    # --- import tracking so `from hashlib import md5` still resolves ---
    def visit_Import(self, node):
        for a in node.names:
            self.aliases[a.asname or a.name] = a.name

    def visit_ImportFrom(self, node):
        for a in node.names:
            self.aliases[a.asname or a.name] = f"{node.module}.{a.name}"

    def _name(self, func) -> str:
        parts = []
        while isinstance(func, ast.Attribute):
            parts.append(func.attr)
            func = func.value
        if isinstance(func, ast.Name):
            parts.append(self.aliases.get(func.id, func.id))
        else:
            return ""
        return ".".join(reversed(parts))

    def _add(self, rule, node):
        self.findings.append(Finding(rule, self.path, node.lineno,
                                     node.end_lineno or node.lineno, RULES[rule]))

    @staticmethod
    def _kw(node, name):
        for k in node.keywords:
            if k.arg == name:
                return k.value
        return None

    @staticmethod
    def _is_const(v, value):
        return isinstance(v, ast.Constant) and v.value is value

    def visit_Call(self, node):
        name = self._name(node.func)
        attr = node.func.attr if isinstance(node.func, ast.Attribute) else ""

        if name in SUBPROCESS and self._is_const(self._kw(node, "shell"), True):
            self._add("PY001", node)

        if name in {"pickle.loads", "pickle.load"}:
            self._add("PY002", node)

        weak = name in {"hashlib.md5", "hashlib.sha1"} or (
            name == "hashlib.new" and node.args and isinstance(node.args[0], ast.Constant)
            and str(node.args[0].value).lower() in {"md5", "sha1"})
        if weak and not self._is_const(self._kw(node, "usedforsecurity"), False):
            self._add("PY003", node)

        if name == "eval" and node.args and not isinstance(node.args[0], ast.Constant):
            self._add("PY004", node)

        if (name.startswith("requests.") or attr in HTTP_VERBS) and \
                self._is_const(self._kw(node, "verify"), False):
            self._add("PY005", node)

        if name == "tempfile.mktemp":
            self._add("PY006", node)

        if name in {"jinja2.Environment", "Environment"} and \
                not self._is_const(self._kw(node, "autoescape"), True):
            self._add("PY007", node)

        if attr in {"execute", "executemany"} and node.args and _is_formatted(node.args[0]):
            self._add("PY008", node)

        self.generic_visit(node)


def _is_formatted(arg) -> bool:
    if isinstance(arg, ast.JoinedStr):
        return any(isinstance(v, ast.FormattedValue) for v in arg.values)
    if isinstance(arg, ast.BinOp) and isinstance(arg.op, (ast.Mod, ast.Add)):
        return True
    if isinstance(arg, ast.Call) and isinstance(arg.func, ast.Attribute) and arg.func.attr == "format":
        return True
    return False


def scan_source(source: str, path: str = "<string>") -> list[Finding]:
    tree = ast.parse(source)
    v = _Visitor(path)
    v.visit(tree)
    return sorted(v.findings, key=lambda f: (f.line, f.rule))


def scan_path(root: Path) -> list[Finding]:
    root = Path(root)
    files = [root] if root.is_file() else sorted(
        p for p in root.rglob("*.py")
        if not any(part.startswith(".") or part in {"tests", "evals"} for part in p.relative_to(root).parts))
    out = []
    for f in files:
        out += scan_source(f.read_text(), str(f))
    return out
