from legacy_analyzer.workflows import analyze_workflow


def test_spd2010_activities_map_to_power_automate(samples):
    r = analyze_workflow(samples / "workflows" / "leave-approval-2010.xoml")
    assert r.kind == "SharePoint Designer 2010 workflow"
    patterns = [f.pattern for f in r.findings]
    assert patterns.count("EmailActivity") == 2
    assert {"WaitForActivity", "CollectDataTask", "ImpersonationSequence", "LogToHistoryListActivity"} <= set(patterns)
    assert {f.pattern for f in r.findings if f.disposition == "escalate"} == {"ImpersonationSequence"}


def test_steps_are_kept_as_locations(samples):
    r = analyze_workflow(samples / "workflows" / "leave-approval-2010.xoml")
    wait = next(f for f in r.findings if f.pattern == "WaitForActivity")
    assert wait.location == "Manager approval" and wait.detail == "FieldName=Approval"


def test_spd2013_uses_aliases_and_flags_unknown_activities(samples):
    r = analyze_workflow(samples / "workflows" / "expense-routing-2013.xaml")
    patterns = {f.pattern for f in r.findings}
    assert {"SendEmail", "SingleTask", "HttpSend", "Flowchart", "If", "WriteToHistory"} <= patterns
    unknown = [f for f in r.findings if f.pattern == "unknown"]
    assert [f.detail for f in unknown] == ["RunTimeTransform"]
    assert "Sequence" not in patterns  # containers are not counted as work


def test_empty_workflow_warns(tmp_path):
    p = tmp_path / "empty.xoml"
    p.write_text('<RootWorkflowActivityWithData xmlns="http://schemas.microsoft.com/winfx/2006/xaml/workflow"/>')
    assert analyze_workflow(p).warnings
