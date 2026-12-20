from pr_agent.audit import events
from pr_agent.render import render_comment
from pr_agent.review import run_review

from .conftest import SAMPLE_DIFF, FakeReviewer, finding, review_json


def test_valid_review_is_accepted_and_sorted():
    reviewer = FakeReviewer(
        review_json([finding(severity="low", line=13, category="maintainability", title="Blank line"),
                     finding(severity="critical")])
    )
    result = run_review(SAMPLE_DIFF, reviewer)
    assert result.ok
    assert [f.severity.value for f in result.review.findings] == ["critical", "low"]


def test_secrets_never_reach_the_model():
    reviewer = FakeReviewer(review_json([]))
    result = run_review(SAMPLE_DIFF, reviewer)
    sent = reviewer.calls[0]["diff"]
    assert "sk-live-abcdefghijklmnopqrstuvwxyz123456" not in sent
    assert "[REDACTED]" in sent
    assert result.redactions == 1


def test_garbage_output_is_retried_then_fails_closed():
    reviewer = FakeReviewer("this is not json", '{"summary": "x", "findings": "nope"}')
    result = run_review(SAMPLE_DIFF, reviewer)
    assert not result.ok
    assert len(reviewer.calls) == 2
    assert reviewer.calls[1]["feedback"]  # the model was told what was wrong
    assert "could not be completed safely" in render_comment(result)


def test_retry_can_recover():
    reviewer = FakeReviewer("oops", review_json([finding()]))
    result = run_review(SAMPLE_DIFF, reviewer)
    assert result.ok and len(result.review.findings) == 1


def test_unexpected_fields_are_rejected():
    bad = review_json([{**finding(), "run_command": "rm -rf /"}])
    result = run_review(SAMPLE_DIFF, FakeReviewer(bad, bad))
    assert not result.ok


def test_invalid_severity_is_rejected():
    bad = review_json([finding(severity="apocalyptic")])
    result = run_review(SAMPLE_DIFF, FakeReviewer(bad, bad))
    assert not result.ok


def test_hallucinated_file_and_line_are_dropped():
    reviewer = FakeReviewer(
        review_json([finding(), finding(file="does/not/exist.py"), finding(line=999)])
    )
    result = run_review(SAMPLE_DIFF, reviewer)
    assert len(result.review.findings) == 1
    assert len(result.dropped) == 2
    assert sum(e["event"] == "finding_dropped" for e in events()) == 2


def test_empty_diff_skips_the_model():
    reviewer = FakeReviewer()
    result = run_review("", reviewer)
    assert result.ok and reviewer.calls == []


def test_comment_renders_table_and_notes():
    result = run_review(SAMPLE_DIFF, FakeReviewer(review_json([finding()])))
    comment = render_comment(result)
    assert "SQL injection" in comment
    assert "`app/users.py`" in comment
    assert "redacted" in comment


def test_code_fences_are_stripped():
    from pr_agent.llm import _strip_fences

    assert _strip_fences('```json\n{"a": 1}\n```') == '{"a": 1}'
    assert _strip_fences('{"a": 1}') == '{"a": 1}'


def test_provider_selection(monkeypatch):
    import pr_agent.llm as llm

    class Fake:
        def __init__(self, *a, **k):
            pass

    monkeypatch.setattr(llm, "ClaudeReviewer", type("C", (Fake,), {}))
    monkeypatch.setattr(llm, "OpenAIReviewer", type("O", (Fake,), {}))
    monkeypatch.delenv("PR_AGENT_PROVIDER", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    assert type(llm.make_reviewer()).__name__ == "C"
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    monkeypatch.setenv("OPENAI_API_KEY", "x")
    assert type(llm.make_reviewer()).__name__ == "O"
    monkeypatch.setattr(llm, "GeminiReviewer", type("G", (Fake,), {}))
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    assert type(llm.make_reviewer()).__name__ == "G"  # Gemini wins when present
    monkeypatch.delenv("GEMINI_API_KEY")
    monkeypatch.delenv("OPENAI_API_KEY")
    import pytest

    with pytest.raises(RuntimeError):
        llm.make_reviewer()
