"""ContextCut — Agent Context Budget Profiler."""

from contextcut.exporters import export
from contextcut.models.report import ContextReport, LLMIntercept, NodeProfile, PatchResult, WasteIssue
from contextcut.profiler import ContextProfiler, profile
from contextcut.report import print_report
from contextcut.wrapper import (
    ContextCutWrapper,
    analyze,
    get_last_report,
    get_run,
    patch_run,
    profile_session,
    wrap,
)

__version__ = "0.1.0"

profiler = ContextProfiler()

__all__ = [
    "ContextCutWrapper",
    "ContextReport",
    "LLMIntercept",
    "NodeProfile",
    "PatchResult",
    "WasteIssue",
    "analyze",
    "export",
    "get_last_report",
    "get_run",
    "patch_run",
    "print_report",
    "profile",
    "profile_session",
    "profiler",
    "wrap",
]
