"""Fail if tracked files look like they contain a secret.

Pattern based, so it catches the usual mistakes (a pasted private key, a token,
a password=value line, a committed .env), not every possible leak.
"""
import re
import subprocess
import sys

PATTERNS = {
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "AWS access key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "GitHub token": re.compile(r"gh[pousr]_[A-Za-z0-9]{36}"),
    "password assignment": re.compile(r"(?i)(password|passwd|api_key|secret)\s*[:=]\s*['\"]?[^\s'\"${}<>]{6,}"),
    "bcrypt hash": re.compile(r"\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}"),
}
BLOCKED_FILES = re.compile(r"(^|/)(\.env|.*\.(pem|key|p12|pfx)|id_(rsa|ed25519)[^/]*)$")
SKIP = re.compile(r"\.(png|jpg|jpeg|gif)$|^scripts/check_secrets\.py$")


def main() -> int:
    files = subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True).stdout.split()
    problems = []
    for f in files:
        if BLOCKED_FILES.search(f):
            problems.append(f"{f}: file type must never be committed")
            continue
        if SKIP.search(f):
            continue
        try:
            lines = open(f, encoding="utf-8").read().splitlines()
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        for n, line in enumerate(lines, 1):
            for name, rx in PATTERNS.items():
                if rx.search(line):
                    problems.append(f"{f}:{n}: possible {name}")
    for p in problems:
        print(p)
    print(f"{len(files)} tracked file(s) scanned, {len(problems)} finding(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
