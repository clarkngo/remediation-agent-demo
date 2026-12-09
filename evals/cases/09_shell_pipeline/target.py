import subprocess


def count_errors(path: str) -> int:
    out = subprocess.run(f"grep -c ERROR {path} | tr -d ' '", shell=True, capture_output=True, text=True)
    return int(out.stdout.strip() or 0)
