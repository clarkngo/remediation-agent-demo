import subprocess


def line_count(path: str) -> int:
    out = subprocess.run(f"wc -l {path}", shell=True, capture_output=True, text=True, check=True)
    return int(out.stdout.split()[0])
