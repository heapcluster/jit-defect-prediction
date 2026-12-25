"""Validate navigation and historical labels in the retired OpenSpec archive."""

from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
OPEN_SPEC = ROOT / "openspec"
CHANGES = OPEN_SPEC / "changes"
CURRENT_DOCS = (ROOT / "docs/index.md").resolve()
LINK = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
TITLE = re.compile(r"^# .+\n\n")


def read_links(path: Path, content: str, errors: list[str]) -> set[Path]:
    """Check clickable local paths, ignoring inline code samples."""
    targets = set()
    for link in LINK.findall(re.sub(r"`[^`\n]*`", "", content)):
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


VERIFY = ("单元测试", "集成测试", "验收测试", "非功能验证", "已知缺口与后续计划")


def check_change(folder: Path, index: set[Path], errors: list[str]) -> None:
    archived = folder.parent.name == "archive"
    for name in (".openspec.yaml", "proposal.md", "tasks.md"):
        if not (folder / name).is_file():
            errors.append(f"{folder.name}: missing {name}")
            return
    meta = (folder / ".openspec.yaml").read_text(encoding="utf-8").splitlines()
    proposal = (folder / "proposal.md").read_text(encoding="utf-8")
    withdrawn = "x-status: withdrawn" in meta
    status = "已撤回" if withdrawn else "已归档" if archived else "历史草案"
    key = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", folder.name)
    if (folder / "WITHDRAWN.md").exists() or withdrawn != bool(re.search(r"^## Withdrawal$", proposal, re.M)):
        errors.append(f"{folder.name}: inconsistent withdrawal record")
    if not withdrawn and "x-status: archived" not in meta:
        errors.append(f"{folder.name}: missing archive status")

    for name in ("proposal.md", "tasks.md"):
        if (folder / name).resolve() not in index:
            errors.append(f"{folder.name}: missing index entry for {name}")

    for path in folder.rglob("*.md"):
        delta = path.name == "spec.md"
        expected = f"（{status}，" if delta else f"> {status}。"
        check_label(path, expected, errors, in_title=delta)
        if delta:
            content = path.read_text(encoding="utf-8")
            if not content.startswith(f"# {path.parent.name} — 规格增量{expected}"):
                errors.append(f"{folder.name}: incorrect delta title for {path.parent.name}")
            if not re.search(r"^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements$", content, re.M):
                errors.append(f"{folder.name}: missing delta section for {path.parent.name}")

    if archived:
        try:
            catalog_date = date.fromisoformat(folder.name[:10])
            original_date = date.fromisoformat(next(
                line.split(": ", 1)[1] for line in meta if line.startswith("x-archived: ")
            ))
            if (folder.name[10:11] != "-" or f"x-catalog-date: {catalog_date}" not in meta
                    or catalog_date > original_date):
                raise ValueError
        except (ValueError, StopIteration):
            errors.append(f"{folder.name}: invalid catalogue or original archive date")
    specs = set(folder.glob("specs/*/spec.md"))
    tasks = (folder / "tasks.md").read_text(encoding="utf-8")
    fields = tasks.splitlines()[4:8]
    if (not tasks.startswith(f"# {key} — 任务清单\n\n")
            or len(fields) != 4
            or not all(line.startswith(f"> {name}：") and line.split("：", 1)[1].strip()
                       for line, name in zip(fields, ("提案", "负责人", "关联需求", "状态")))
            or tasks.splitlines()[8:9] != [""]):
        errors.append(f"{folder.name}: expected four task fields after the archive label")
        return
    required = specs | {folder / "proposal.md"}
    if (folder / "design.md").is_file():
        required.add(folder / "design.md")
    if read_links(folder / "tasks.md", fields[0], errors) != required:
        errors.append(f"{folder.name}: task links do not match proposal, design and specs")
    created = re.search(r"创建：(\d{4}-\d{2}-\d{2})", fields[1])
    try:
        if not created:
            raise ValueError
        date.fromisoformat(created[1])
        if "schema: spec-driven" not in meta or f"created: {created[1]}" not in meta:
            raise ValueError
    except ValueError:
        errors.append(f"{folder.name}: check schema and creation date")
    if ("skip_specs: true" in meta) != (not specs):
        errors.append(f"{folder.name}: check skip_specs and delta files")
    if re.findall(r"^## (Why|What Changes|Capabilities|Impact)$", proposal, re.M) != [
        "Why", "What Changes", "Capabilities", "Impact"
    ]:
        errors.append(f"{folder.name}: incorrect proposal sections")
    if re.findall(r"^### (New Capabilities|Modified Capabilities)$", proposal, re.M) != [
        "New Capabilities", "Modified Capabilities"
    ]:
        errors.append(f"{folder.name}: incorrect capability sections")
    design = folder / "design.md"
    if design.is_file():
        design_content = design.read_text(encoding="utf-8")
        for section in ("Context", "Goals / Non-Goals", "Decisions", "Risks / Trade-offs"):
            if not re.search(rf"^## {re.escape(section)}$", design_content, re.M):
                errors.append(f"{folder.name}: missing design section {section}")
    sections = tasks.split("\n## 测试与验证\n")
    if len(sections) != 2 or re.findall(r"^### (.+)$", sections[-1], re.M) != [
        f"{i}. {title}" for i, title in enumerate(VERIFY, 1)
    ]:
        errors.append(f"{folder.name}: expected five verification sections")


def main() -> int:
    errors: list[str] = []
    old_specs = sorted((OPEN_SPEC / "specs").glob("*/spec.md"))
    old_drafts = sorted(path for path in CHANGES.iterdir() if path.is_dir() and path.name != "archive")
    archived = sorted(path for path in (CHANGES / "archive").iterdir() if path.is_dir())
    for folder in old_drafts:
        errors.append(f"{folder.name}: historical change must be under changes/archive")

    change_index = CHANGES / "index.md"
    index = set()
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
            index = targets

    for spec in old_specs:
        check_label(spec, "> 历史规格。", errors)
    for folder in old_drafts + archived:
        check_change(folder, index, errors)
    for path in OPEN_SPEC.rglob("*.md"):
        if path not in (OPEN_SPEC / "README.md", change_index, OPEN_SPEC / "TASKS_TEMPLATE.md"):
            read_links(path, path.read_text(encoding="utf-8"), errors)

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
