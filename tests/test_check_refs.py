"""check_refs.py: dangling paths and IDs in instruction files are caught, placeholders are not."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import check_refs  # noqa: E402


def test_dangling_and_placeholders(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "PLAN.md").write_text("x", encoding="utf-8")
    (tmp_path / "CLAUDE.md").write_text(
        "See `docs/PLAN.md` and `docs/GONE.md#top`, `scripts/pi.sh '<cmd>'`, `config/<type>/printer.cfg`,\n"
        "`logs/ssh-<date>.log`, `../fork/CLAUDE.md`, `~/.claude/x.md`, D-102 and D-999, Q-NNN, D-NEW.\n",
        encoding="utf-8")
    problems = check_refs.check(str(tmp_path), {("D", 102)})
    assert problems == [
        "CLAUDE.md:1: no such path `docs/GONE.md`",
        "CLAUDE.md:1: no such path `scripts/pi.sh`",
        "CLAUDE.md:2: D-999 is not in the logs",
    ]


def test_this_repo_is_clean():
    import check_ids
    ids = set(check_ids.find_ids(check_ids.log_files()))
    assert check_refs.check(check_refs.ROOT, ids) == []
