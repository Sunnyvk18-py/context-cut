"""Waste analyzers."""

from contextcut.analyzers.history_bloat import HistoryBloatAnalyzer
from contextcut.analyzers.rag_bloat import RAGBloatAnalyzer
from contextcut.analyzers.redundancy import RedundancyAnalyzer
from contextcut.analyzers.system_prompt import SystemPromptAnalyzer
from contextcut.analyzers.tool_bloat import ToolBloatAnalyzer

ALL_ANALYZERS = [
    RedundancyAnalyzer(),
    ToolBloatAnalyzer(),
    HistoryBloatAnalyzer(),
    SystemPromptAnalyzer(),
    RAGBloatAnalyzer(),
]

__all__ = ["ALL_ANALYZERS"]
