"""
check_text_hygiene.py - read-only scan of the files tracked by git for text corruption.

Why: generated text sometimes contains stray characters from other scripts in the middle of a
word (for example CJK or Cyrillic inside a Persian string). This scan reports them with the
file, line number and the code points involved. It looks at tracked text files only (binary
files, the lock file and anything git does not track are skipped), so runtime data such as
backend/data/raw is never scanned.

Checks (heuristics, not proof of correctness):
  1. characters from scripts that must not appear in this repository:
     Cyrillic, Greek, Thai, Devanagari, Hangul, Japanese kana, CJK ideographs and punctuation,
     Latin letters with diacritics (Latin-1 letters, Latin Extended-A/B and Additional,
     e.g. Vietnamese or Hungarian accents).
  2. a Persian/Arabic letter directly touching an ASCII letter with no space, ZWNJ or digit
     between them (a Persian word immediately followed by Latin letters). Digits next to
     letters are normal (ticker codes) and ignored.

It cannot detect a wrong word written entirely in ASCII or entirely in Persian.
Exit code: 0 = nothing found, 1 = findings, 2 = not inside a git repository.

Run from anywhere inside the repository:
    python backend/tools/check_text_hygiene.py
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

FORBIDDEN = re.compile(
    "["
    "\u0370-\u03ff"  # Greek
    "\u0400-\u052f"  # Cyrillic (+ supplement)
    "\u0900-\u097f"  # Devanagari
    "\u0e00-\u0e7f"  # Thai
    "\u3000-\u9fff"  # CJK punctuation, kana, CJK ideographs
    "\uac00-\ud7af"  # Hangul syllables
    "\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u00ff"  # Latin-1 accented letters (not the x and division signs)
    "\u0100-\u024f"  # Latin Extended-A/B
    "\u1e00-\u1eff"  # Latin Extended Additional
    "]"
)
# letters only: Arabic punctuation such as the Persian comma and question mark may touch Latin text
PERSIAN = "\u0621-\u063a\u0641-\u064a\u0671-\u06d3\u06fa-\u06fc"
GLUED = re.compile(f"[{PERSIAN}][A-Za-z]|[A-Za-z][{PERSIAN}]")
SKIP_NAMES = {"package-lock.json"}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def main() -> int:
    try:
        root = Path(git("rev-parse", "--show-toplevel").strip())
        tracked = [line for line in git("ls-files", "-z").split("\0") if line]
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("not inside a git repository (or git is not installed)")
        return 2

    findings = 0
    scanned = 0
    for name in tracked:
        path = root / name
        if path.name in SKIP_NAMES or not path.is_file():
            continue
        raw = path.read_bytes()
        if b"\0" in raw:  # binary
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            print(f"{name}: not valid UTF-8")
            findings += 1
            continue
        scanned += 1
        for number, line in enumerate(text.splitlines(), start=1):
            bad = sorted({ch for ch in FORBIDDEN.findall(line)})
            glued = GLUED.search(line)
            if not bad and not glued:
                continue
            findings += 1
            reasons = []
            if bad:
                reasons.append("forbidden script: " + " ".join(f"{ch!r} U+{ord(ch):04X}" for ch in bad))
            if glued:
                reasons.append(f"Persian glued to Latin: {glued.group(0)!r}")
            print(f"{name}:{number}: {'; '.join(reasons)}")
            print(f"    {line.strip()[:160]}")

    print(f"\nscanned {scanned} tracked text files, findings: {findings}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
