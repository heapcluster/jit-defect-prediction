"""生成单元测试行覆盖率与分支覆盖率报告（Python 标准库实现）。"""
from __future__ import annotations

import ast
import html
import json
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BACKEND = ROOT / "backend"
REPORT = HERE / "coverage_report"
REPORT.mkdir(parents=True, exist_ok=True)

for _path in (ROOT, BACKEND):
    _text = str(_path)
    if _text not in sys.path:
        sys.path.insert(0, _text)

TARGETS = {
    BACKEND / "app" / "services" / "validation.py": [
        "parse_time_utc", "parse_bool", "label_int", "author_timestamp",
        "normalize_table", "detect_line", "expected_columns", "normalize_feature_rows",
    ],
    BACKEND / "app" / "services" / "clean.py": [
        "_allowed_clean_columns", "_stats", "_normalize_operations", "_dedup", "_to_float",
        "_missing", "_quantile", "_outlier", "_label", "_apply",
    ],
    BACKEND / "app" / "services" / "predict.py": [
        "_features", "_feature_count", "preflight", "run_predict", "public_row",
    ],
    ROOT / "data_model" / "metrics.py": ["binary_predictions", "compute_metrics", "confusion"],
    ROOT / "data_model" / "features.py": [
        "_is_fix", "_subsystem", "_entropy", "update", "recent_count",
        "_features_from_state", "feature_vector",
    ],
    ROOT / "data_model" / "szz.py": ["_removed_ranges", "introducing_commits", "label_commits"],
}


def _norm(path: str | Path) -> str:
    return str(Path(path).resolve()).lower()


def _executable_lines(path: Path, function_names: list[str]) -> tuple[set[int], list[str]]:
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    ranges = [
        (node.lineno, node.end_lineno)
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in function_names
    ]
    lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt):
            is_docstring = (
                isinstance(node, ast.Expr)
                and isinstance(node.value, ast.Constant)
                and isinstance(node.value.value, str)
            )
            if not is_docstring and any(start <= node.lineno <= end for start, end in ranges):
                lines.add(node.lineno)
    return lines, source.splitlines()


def _decision_branches(path: Path, function_names: list[str]) -> list[dict]:
    """提取 if / for / while 的两个分支目标。false 为 None 表示越过整个判断。"""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    ranges = [
        (node.lineno, node.end_lineno)
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in function_names
    ]
    blocks: dict[int, list[ast.stmt]] = {}
    for parent in ast.walk(tree):
        for field in ("body", "orelse", "finalbody"):
            block = getattr(parent, field, None)
            if isinstance(block, list) and all(isinstance(item, ast.stmt) for item in block):
                for child in block:
                    blocks[id(child)] = block

    def _after(node: ast.stmt) -> int | None:
        block = blocks.get(id(node))
        if block:
            index = next((i for i, item in enumerate(block) if item is node), None)
            if index is not None and index + 1 < len(block):
                return block[index + 1].lineno
        return None

    decisions: list[dict] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.stmt):
            continue
        if not any(start <= node.lineno <= end for start, end in ranges):
            continue
        if isinstance(node, ast.If):
            decisions.append({
                "line": node.lineno,
                "end": node.end_lineno,
                "true": node.body[0].lineno,
                "false": node.orelse[0].lineno if node.orelse else _after(node),
                "kind": "if",
            })
        elif isinstance(node, (ast.For, ast.While)):
            decisions.append({
                "line": node.lineno,
                "end": node.end_lineno,
                "true": node.body[0].lineno,
                "false": node.orelse[0].lineno if node.orelse else _after(node),
                "kind": type(node).__name__.lower(),
            })
    return decisions


def _run_with_tracing(run) -> tuple[int, dict[str, set[int]], dict[str, set[tuple[int, int]]]]:
    """只跟踪目标文件，同时记录执行过的行和相邻行之间的跳转。"""
    lines: dict[str, set[int]] = {}
    arcs: dict[str, set[tuple[int, int]]] = {}
    targets = {_norm(path) for path in TARGETS}
    previous: dict[object, int | None] = {}

    def _tracer(frame, event, arg):
        filename = frame.f_code.co_filename.lower()
        if filename not in targets:
            return None
        if event == "call":
            previous[frame] = None
        elif event == "line":
            lineno = frame.f_lineno
            lines.setdefault(filename, set()).add(lineno)
            last = previous.get(frame)
            if last is not None:
                arcs.setdefault(filename, set()).add((last, lineno))
            previous[frame] = lineno
        elif event == "return":
            previous.pop(frame, None)
        return _tracer

    sys.settrace(_tracer)
    try:
        exit_code = run()
    finally:
        sys.settrace(None)
    return int(exit_code), lines, arcs


def _branch_counts(path: Path, arcs: dict[str, set[tuple[int, int]]]) -> tuple[int, int]:
    seen = arcs.get(_norm(path), set())
    covered = 0
    for decision in _decision_branches(path, TARGETS[path]):
        if (decision["line"], decision["true"]) in seen:
            covered += 1
        false_target = decision["false"]
        if false_target is not None:
            hit = (decision["line"], false_target) in seen
        else:
            hit = any(src == decision["line"] and dst > decision["end"] for src, dst in seen)
        if hit:
            covered += 1
    return covered, 2 * len(_decision_branches(path, TARGETS[path]))


def _percent(covered: int, total: int) -> float:
    return round(covered * 100 / total, 2) if total else 0.0


def _pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _write_pdf(summary: list[dict], overall: float, branch_overall: float) -> None:
    lines = [
        "Unit Test Coverage Report",
        f"Overall line coverage: {overall}%",
        f"Overall branch coverage: {branch_overall}%",
        "Scope: core unit-testable functions",
        "Branch scope: if / for / while decisions",
        "",
    ]
    lines.extend(
        f"{item['file']}: line {item['line_coverage_percent']}% / branch {item['branch_coverage_percent']}%"
        for item in summary
    )
    stream_lines = ["BT", "/F1 16 Tf", "50 792 Td", f"({_pdf_escape(lines[0])}) Tj"]
    for line in lines[1:]:
        stream_lines.append("0 -22 Td")
        stream_lines.append(f"/F1 11 Tf ({_pdf_escape(line)}) Tj")
    stream_lines.append("ET")
    stream = "\n".join(stream_lines).encode("latin-1")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream",
    ]
    output = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(f"{number} 0 obj\n".encode())
        output.extend(body)
        output.extend(b"\nendobj\n")
    xref_pos = len(output)
    output.extend(f"xref\n0 {len(objects) + 1}\n".encode())
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode())
    output.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode()
    )
    (REPORT / "coverage_report.pdf").write_bytes(output)


def main() -> int:
    import pytest

    exit_code, executed, arcs = _run_with_tracing(
        lambda: pytest.main(["-q", str(HERE / "tests" / "backend")])
    )
    if exit_code:
        return exit_code

    summary: list[dict] = []
    detail_parts: list[str] = []
    total_lines = 0
    total_covered = 0
    total_branches = 0
    total_branches_covered = 0

    for path, functions in TARGETS.items():
        executable, source_lines = _executable_lines(path, functions)
        hit = executable & executed.get(_norm(path), set())
        missed = executable - hit
        branches_covered, branches_total = _branch_counts(path, arcs)
        total_lines += len(executable)
        total_covered += len(hit)
        total_branches += branches_total
        total_branches_covered += branches_covered
        percent = _percent(len(hit), len(executable))
        branch_percent = _percent(branches_covered, branches_total)
        rel = path.relative_to(ROOT).as_posix()
        summary.append({
            "file": rel,
            "executable_lines": len(executable),
            "covered_lines": len(hit),
            "missed_lines": sorted(missed),
            "line_coverage_percent": percent,
            "branch_total": branches_total,
            "branch_covered": branches_covered,
            "branch_coverage_percent": branch_percent,
        })

        lines_html = []
        for number, text in enumerate(source_lines, start=1):
            status = "hit" if number in hit else ("miss" if number in executable else "skip")
            lines_html.append(
                f'<div class="line {status}"><span class="num">{number}</span>'
                f'<code>{html.escape(text) or "&nbsp;"}</code></div>'
            )
        detail_parts.append(
            f'<section><h2>{html.escape(rel)} — 行 {percent}% / 分支 {branch_percent}%</h2>'
            f'<p>可执行行 {len(executable)}，已覆盖 {len(hit)}，未覆盖 {len(missed)}；'
            f'判断分支 {branches_total} 个，已覆盖 {branches_covered} 个</p>'
            f'<div class="source">{"".join(lines_html)}</div></section>'
        )

    overall = _percent(total_covered, total_lines)
    branch_overall = _percent(total_branches_covered, total_branches)
    rows_html = "".join(
        f'<tr><td>{html.escape(item["file"])}</td><td>{item["executable_lines"]}</td>'
        f'<td>{item["covered_lines"]}</td><td>{item["line_coverage_percent"]}%</td>'
        f'<td>{item["branch_total"]}</td><td>{item["branch_covered"]}</td>'
        f'<td>{item["branch_coverage_percent"]}%</td></tr>'
        for item in summary
    )
    report_html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>单元测试覆盖率报告</title>
<style>
body {{ font-family: Consolas, "Microsoft YaHei", monospace; margin: 24px; color: #1f2937; }}
h1 {{ color: #0f172a; }} table {{ border-collapse: collapse; margin-bottom: 24px; }}
th, td {{ border: 1px solid #cbd5e1; padding: 6px 12px; text-align: left; }}
th {{ background: #e2e8f0; }} .source {{ border: 1px solid #cbd5e1; max-height: 420px; overflow: auto; }}
.line {{ display: flex; white-space: pre; }} .num {{ width: 52px; flex: none; color: #64748b; text-align: right; padding-right: 10px; }}
.hit {{ background: #ecfdf5; }} .miss {{ background: #fef2f2; }} .skip {{ background: #fff; }}
.badge {{ font-size: 18px; font-weight: bold; color: #047857; }}
</style></head><body>
<h1>单元测试覆盖率报告</h1>
<p>生成时间：{datetime.now().isoformat(timespec="seconds")}</p>
<p>统计工具：Python 标准库 sys.settrace（离线环境未安装 pytest-cov）；统计范围：核心被测函数；分支范围：if / for / while 判断</p>
<p class="badge">总体行覆盖率：{overall}%（{total_covered}/{total_lines}）　总体分支覆盖率：{branch_overall}%（{total_branches_covered}/{total_branches}）</p>
<table><tr><th>文件</th><th>可执行行</th><th>已覆盖行</th><th>行覆盖率</th><th>分支数</th><th>已覆盖分支</th><th>分支覆盖率</th></tr>{rows_html}</table>
{''.join(detail_parts)}
</body></html>"""
    (REPORT / "index.html").write_text(report_html, encoding="utf-8")
    _write_pdf(summary, overall, branch_overall)

    payload = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "tool": "Python stdlib sys.settrace",
        "note": "pytest-cov 未安装且离线，采用标准库统计核心被测函数行覆盖率与 if/for/while 分支覆盖率",
        "overall_line_coverage_percent": overall,
        "covered_lines": total_covered,
        "executable_lines": total_lines,
        "overall_branch_coverage_percent": branch_overall,
        "covered_branches": total_branches_covered,
        "total_branches": total_branches,
        "files": summary,
    }
    (REPORT / "summary.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    text = "\n".join(
        [
            f"{item['file']}: line {item['line_coverage_percent']}% / branch {item['branch_coverage_percent']}%"
            for item in summary
        ]
        + [f"TOTAL: {overall}%", f"TOTAL_BRANCH: {branch_overall}%"]
    )
    (REPORT / "coverage.txt").write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
