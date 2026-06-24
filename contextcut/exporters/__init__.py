"""Report exporters."""

from __future__ import annotations

from pathlib import Path

from contextcut.models.report import ContextReport


def export(
    report: ContextReport,
    *,
    formats: list[str] | None = None,
    output_dir: str = "./contextcut_reports",
) -> list[Path]:
    formats = formats or ["json"]
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    rid = report.run_id[:8]

    for fmt in formats:
        fmt = fmt.strip().lower()
        if fmt == "json":
            from contextcut.exporters.json_exporter import JSONExporter

            path = out / f"report_{rid}.json"
            path.write_text(JSONExporter().generate(report), encoding="utf-8")
            written.append(path)
        elif fmt == "markdown":
            from contextcut.exporters.markdown_exporter import MarkdownExporter

            path = out / f"report_{rid}.md"
            path.write_text(MarkdownExporter().generate(report), encoding="utf-8")
            written.append(path)
        elif fmt == "html":
            from contextcut.exporters.html_exporter import HTMLExporter

            path = out / f"report_{rid}.html"
            path.write_text(HTMLExporter().generate(report), encoding="utf-8")
            written.append(path)
    return written
