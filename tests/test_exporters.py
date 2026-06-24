from contextcut.exporters.html_exporter import HTMLExporter
from contextcut.exporters.json_exporter import JSONExporter
from contextcut.profiler import profile


def test_json_exporter(sample_intercepts):
    report = profile(sample_intercepts)
    out = JSONExporter().generate(report)
    assert report.run_id[:8] in out or report.run_id in out


def test_html_exporter_self_contained(sample_intercepts):
    report = profile(sample_intercepts)
    html = HTMLExporter().generate(report)
    assert "http://" not in html
    assert "https://" not in html
    assert "ContextCut" in html
