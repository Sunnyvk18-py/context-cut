"""JSON report exporter."""

import json

from contextcut.models.report import ContextReport


class JSONExporter:
    def generate(self, report: ContextReport) -> str:
        return json.dumps(report.model_dump_json_safe(), indent=2, default=str)
