"""Validate navigation and historical labels in the retired OpenSpec archive."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
OPEN_SPEC = ROOT / "openspec"
CHANGES = OPEN_SPEC / "changes"
CURRENT_DOCS = (ROOT / "docs/index.md").resolve()
LINK = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
TITLE = re.compile(r"^# .+\n\n")


def read_links(path: Path, content: str, errors: list[str]) -> set[Path]:
    """Resolve local links in maintained navigation, ignoring old snapshot references."""
    targets = set()
    for link in LINK.findall(content):
        url = urlsplit(link)
        if url.scheme or url.netloc or not url.path:
            continue
        target = (path.parent / unquote(url.path)).resolve()
        if ROOT not in target.parents or not target.exists():
            errors.append(f"{path.relative_to(ROOT)}: broken navigation link {link}")
        targets.add(target)
    return targets


def check_label(path: Path, expected: str, errors: list[str], *, in_title: bool = False) -> None:
    content = path.read_text(encoding="utf-8")
    heading = TITLE.match(content)
    if heading is None:
        errors.append(f"{path.relative_to(ROOT)}: missing level-one title")
        return
    if in_title:
        label = heading.group().partition("\n")[0]
        labelled = expected in label
    else:
        label = content[heading.end():].partition("\n")[0]
        labelled = label.startswith(expected)
    if not labelled or CURRENT_DOCS not in read_links(path, label, errors):
        errors.append(f"{path.relative_to(ROOT)}: expected {expected} with a link to docs/index.md")


def main() -> int:
    errors: list[str] = []
    old_specs = sorted((OPEN_SPEC / "specs").glob("*/spec.md"))
    old_drafts = sorted(path for path in CHANGES.iterdir() if path.is_dir() and path.name != "archive")
    archived = sorted(path for path in (CHANGES / "archive").iterdir() if path.is_dir())

    change_index = CHANGES / "index.md"
    for path in (OPEN_SPEC / "README.md", change_index, OPEN_SPEC / "TASKS_TEMPLATE.md"):
        if not path.is_file():
            errors.append(f"{path.relative_to(ROOT)}: missing navigation document")
            continue
        targets = read_links(path, path.read_text(encoding="utf-8"), errors)
        if CURRENT_DOCS not in targets:
            errors.append(f"{path.relative_to(ROOT)}: missing link to docs/index.md")
        if path.name == "README.md" and change_index.resolve() not in targets:
            errors.append("openspec/README.md: missing link to the historical change index")
        if path == change_index:
            required = [
                draft / filename
                for draft in old_drafts
                for filename in ("proposal.md", "tasks.md")
            ]
            for entry in archived:
                name = "WITHDRAWN.md" if (entry / "WITHDRAWN.md").is_file() else "proposal.md"
                required.append(entry / name)
            for entry in required:
                if entry.resolve() not in targets:
                    errors.append(f"{entry.relative_to(ROOT)}: missing from the historical change index")

    for spec in old_specs:
        check_label(spec, "> 历史规格。", errors)
    for draft in old_drafts:
        for path in draft.rglob("*.md"):
            if path.name == "spec.md":
                check_label(path, "（历史草案，", errors, in_title=True)
            else:
                check_label(path, "> 历史草案。", errors)

    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print(
        f"OpenSpec archive: {len(old_specs)} former specs, {len(old_drafts)} legacy drafts, "
        f"{len(archived)} archived changes; 0 errors"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
