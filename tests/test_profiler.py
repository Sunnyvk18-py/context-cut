from contextcut.profiler import profile


def test_profile_produces_report(sample_intercepts):
    report = profile(sample_intercepts, agent_name="test-agent")
    assert report.total_tokens > 0
    assert report.waste_score >= 0
    assert len(report.issues) >= 2
    assert len(report.nodes) == 3


def test_waste_score_bounded(sample_intercepts):
    report = profile(sample_intercepts)
    assert 0 <= report.waste_score <= 100
