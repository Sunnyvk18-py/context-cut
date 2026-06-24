from contextcut.analyzers.history_bloat import HistoryBloatAnalyzer
from contextcut.analyzers.redundancy import RedundancyAnalyzer
from contextcut.analyzers.tool_bloat import ToolBloatAnalyzer


def test_history_analyzer(sample_intercepts):
    issues = HistoryBloatAnalyzer().analyze(sample_intercepts)
    assert any(i.issue_type == "history_bloat" for i in issues)


def test_tool_bloat_analyzer(sample_intercepts):
    issues = ToolBloatAnalyzer().analyze(sample_intercepts)
    assert any(i.issue_type == "tool_bloat" for i in issues)


def test_redundancy_analyzer(sample_intercepts):
    issues = RedundancyAnalyzer().analyze(sample_intercepts)
    assert len(issues) >= 1
