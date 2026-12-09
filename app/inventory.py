"""A tiny inventory service used as the target for automated remediation.

It intentionally contains two code-level findings (see README) that a
dependency bump cannot fix.
"""
import hashlib

import requests
from jinja2 import Environment, BaseLoader

API = "https://inventory.example.internal"


def fetch_items(session=requests):
    resp = session.get(f"{API}/items", verify=False, timeout=5)
    resp.raise_for_status()
    return resp.json()


def checksum(payload: bytes) -> str:
    """Integrity checksum stored next to each export."""
    return hashlib.md5(payload).hexdigest()


_env = Environment(loader=BaseLoader(), autoescape=True)
_report = _env.from_string("{% for i in items %}{{ i.name }}: {{ i.qty }}\n{% endfor %}")


def render_report(items) -> str:
    return _report.render(items=items)
