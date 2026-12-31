"""Instruction files must not cite things that don't exist (CI runs this).
   python tools/check_refs.py
Checks CLAUDE.md, REVIEW.md and .claude/skills/*/*.md: a backticked repo path must exist, and a D-, Q- or B-
number must be a row in the logs. Placeholders (<x>, *), absolute paths, `~` and `..` paths are skipped.
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_ids  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TOP = r"(?:config|docs|scripts|tools|macros|update|tests|mainsail-theme|usb|boot|splash|design|\.claude|\.github)"
PATH = re.compile(rf"^(?:{TOP}/[^<>*?{{}}$~\s]*|install\.sh|README\.md|CLAUDE\.md|REVIEW\.md)$")
ID = re.compile(r"\b([DQB])-(\d{2,3})\b")
TICKS = re.compile(r"`([^`\n]+)`")
LOCAL_ONLY = ("logs/", "backups/")  # git-ignored, so absent in CI


def instruction_files(root):
    files = [os.path.join(root, "CLAUDE.md"), os.path.join(root, "REVIEW.md")]
    return [f for f in files if os.path.exists(f)] + sorted(glob.glob(os.path.join(root, ".claude", "skills", "*", "*.md")))


def check(root, known_ids):
    """Problems as 'file:line: text'."""
    problems = []
    for path in instruction_files(root):
        rel = os.path.relpath(path, root).replace(os.sep, "/")
        with open(path, encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                for tick in TICKS.findall(line):
                    token = tick.split()[0].split("#")[0].rstrip(".,;:)")
                    token = re.sub(r":\d+$", "", token)
                    if ".." in token or token.startswith(LOCAL_ONLY) or not PATH.match(token):
                        continue
                    if not os.path.exists(os.path.join(root, token)):
                        problems.append(f"{rel}:{n}: no such path `{token}`")
                for letter, num in ID.findall(line):
                    if (letter, int(num)) not in known_ids:
                        problems.append(f"{rel}:{n}: {letter}-{num} is not in the logs")
    return problems


def main():
    problems = check(ROOT, set(check_ids.find_ids(check_ids.log_files())))
    print("\n".join(problems) if problems else "ok: every path and ID the instruction files cite exists")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
