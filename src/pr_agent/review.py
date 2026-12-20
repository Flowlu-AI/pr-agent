"""The review pipeline: sanitize -> ask the model -> validate -> filter -> sort.

Fails closed: if the model can't produce a valid review, no review is posted.
"""

from dataclasses import dataclass, field

from pydantic import ValidationError

from .audit import audit
from .diff import commentable_lines, parse_diff
from .guard import check_action, redact, strip_denied_files
from .llm import Reviewer
from .schema import SEVERITY_RANK, Finding, Review

MAX_DIFF_CHARS = 60_000
MAX_ATTEMPTS = 2


@dataclass
class ReviewResult:
    ok: bool
    review: Review | None = None
    dropped: list[Finding] = field(default_factory=list)
    redactions: int = 0
    skipped_files: list[str] = field(default_factory=list)
    error: str = ""


def run_review(diff_text: str, reviewer: Reviewer) -> ReviewResult:
    check_action("read_diff")

    diff_text, skipped = strip_denied_files(diff_text)
    diff_text, redactions = redact(diff_text)
    if redactions:
        audit("secrets_redacted", count=redactions)
    if len(diff_text) > MAX_DIFF_CHARS:
        audit("diff_truncated", original_chars=len(diff_text))
        diff_text = diff_text[:MAX_DIFF_CHARS]

    files = parse_diff(diff_text)
    allowed_lines = commentable_lines(files)
    if not allowed_lines:
        audit("nothing_to_review")
        return ReviewResult(
            ok=True,
            review=Review(summary="No reviewable changes.", findings=[]),
            redactions=redactions,
            skipped_files=skipped,
        )

    feedback = None
    review: Review | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        raw = reviewer.complete(diff_text, feedback)
        try:
            review = Review.model_validate_json(raw)
            audit("model_output_valid", attempt=attempt)
            break
        except ValidationError as exc:
            feedback = _short_errors(exc)
            audit("model_output_rejected", attempt=attempt, errors=feedback)

    if review is None:
        return ReviewResult(
            ok=False,
            error="Model output failed validation; no review posted.",
            redactions=redactions,
            skipped_files=skipped,
        )

    # Drop findings that point at files or lines not in this diff (hallucinations).
    kept: list[Finding] = []
    dropped: list[Finding] = []
    for finding in review.findings:
        if finding.line in allowed_lines.get(finding.file, set()):
            kept.append(finding)
        else:
            dropped.append(finding)
            audit("finding_dropped", file=finding.file, line=finding.line, reason="not_in_diff")

    kept.sort(key=lambda f: (SEVERITY_RANK[f.severity], f.file, f.line))
    review = Review(summary=review.summary, findings=kept)
    return ReviewResult(
        ok=True, review=review, dropped=dropped, redactions=redactions, skipped_files=skipped
    )


def _short_errors(exc: ValidationError) -> str:
    parts = []
    for err in exc.errors()[:5]:
        loc = ".".join(str(x) for x in err["loc"])
        parts.append(f"{loc or 'root'}: {err['msg']}")
    return "; ".join(parts)
