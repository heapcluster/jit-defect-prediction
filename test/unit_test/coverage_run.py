"""生成单元测试行覆盖率报告（Python 标准库 trace 实现）。"""
from __future__ import annotations

import ast
import html
import json
import sys
import trace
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
        "_stats", "_normalize_operations", "_dedup", "_to_float", "_missing",
        "_quantile", "_outlier", "_label", "_balance", "_apply",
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


def _percent(covered: int, total: int) -> float:
    return round(covered * 100 / total, 2) if total else 0.0


def _pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _write_pdf(summary: list[dict], overall: float) -> None:
    lines = [
        "Unit Test Coverage Report",
        f"Overall line coverage: {overall}%",
        "Scope: core unit-testable functions",
        "",
    ]
    lines.extend(f"{item['file']}: {item['line_coverage_percent']}%" for item in summary)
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

    runner = trace.Trace(count=1, trace=0, ignoredirs=[sys.prefix])
    exit_code = runner.runfunc(pytest.main, ["-q", str(HERE / "tests")])
    if exit_code:
        return int(exit_code)

    executed: dict[str, set[int]] = {}
    for (filename, lineno), count in runner.results().counts.items():
        if count > 0:
            executed.setdefault(_norm(filename), set()).add(lineno)

    summary: list[dict] = []
    detail_parts: list[str] = []
    total_lines = 0
    total_covered = 0

    for path, functions in TARGETS.items():
        executable, source_lines = _executable_lines(path, functions)
        hit = executable & executed.get(_norm(path), set())
        missed = executable - hit
        total_lines += len(executable)
        total_covered += len(hit)
        percent = _percent(len(hit), len(executable))
        rel = path.relative_to(ROOT).as_posix()
        summary.append({
            "file": rel,
            "executable_lines": len(executable),
            "covered_lines": len(hit),
            "missed_lines": sorted(missed),
            "line_coverage_percent": percent,
        })

        lines_html = []
        for number, text in enumerate(source_lines, start=1):
            status = "hit" if number in hit else ("miss" if number in executable else "skip")
            lines_html.append(
                f'<div class="line {status}"><span class="num">{number}</span>'
                f'<code>{html.escape(text) or "&nbsp;"}</code></div>'
            )
        detail_parts.append(
            f'<section><h2>{html.escape(rel)} — {percent}%</h2>'
            f'<p>可执行行 {len(executable)}，已覆盖 {len(hit)}，未覆盖 {len(missed)}</p>'
            f'<div class="source">{"".join(lines_html)}</div></section>'
        )

    overall = _percent(total_covered, total_lines)
    rows_html = "".join(
        f'<tr><td>{html.escape(item["file"])}</td><td>{item["executable_lines"]}</td>'
        f'<td>{item["covered_lines"]}</td><td>{item["line_coverage_percent"]}%</td></tr>'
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
<h1>单元测试行覆盖率报告</h1>
<p>生成时间：{datetime.now().isoformat(timespec="seconds")}</p>
<p>统计工具：Python 标准库 trace（离线环境未安装 pytest-cov）；统计范围：核心被测函数</p>
<p class="badge">总体行覆盖率：{overall}%（{total_covered}/{total_lines}）</p>
<table><tr><th>文件</th><th>可执行行</th><th>已覆盖</th><th>覆盖率</th></tr>{rows_html}</table>
{''.join(detail_parts)}
</body></html>"""
    (REPORT / "index.html").write_text(report_html, encoding="utf-8")
    _write_pdf(summary, overall)

    payload = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "tool": "Python stdlib trace",
        "note": "pytest-cov 未安装且离线，采用标准库 trace 统计核心被测函数行覆盖率",
        "overall_line_coverage_percent": overall,
        "covered_lines": total_covered,
        "executable_lines": total_lines,
        "files": summary,
    }
    (REPORT / "summary.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    text = "\n".join(
        [f"{item['file']}: {item['line_coverage_percent']}%" for item in summary]
        + [f"TOTAL: {overall}%"]
    )
    (REPORT / "coverage.txt").write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
