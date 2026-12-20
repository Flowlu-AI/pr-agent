"""Turn a validated review into a Markdown comment."""

from .review import ReviewResult

ICONS = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🔵", "info": "⚪"}
MARKER = "<!-- pr-agent-review -->"


def render_comment(result: ReviewResult) -> str:
    lines = [MARKER, "## 🤖 PR Agent review", ""]
    if not result.ok or result.review is None:
        lines.append("⚠️ The review could not be completed safely, so nothing was posted.")
        return "\n".join(lines)

    review = result.review
    lines.append(review.summary)
    lines.append("")
    if not review.findings:
        lines.append("✅ No issues found.")
    else:
        lines.append("| | File | Line | Category | Issue |")
        lines.append("|---|---|---|---|---|")
        for f in review.findings:
            lines.append(
                f"| {ICONS[f.severity.value]} {f.severity.value} | `{f.file}` | {f.line} "
                f"| {f.category.value} | {_cell(f.title)} |"
            )
        lines.append("")
        for i, f in enumerate(review.findings, 1):
            lines.append(f"**{i}. {_cell(f.title)}** (`{f.file}:{f.line}`)")
            lines.append(f"{f.explanation}")
            if f.suggestion:
                lines.append(f"> 💡 {f.suggestion}")
            lines.append("")

    notes = []
    if result.redactions:
        notes.append(f"{result.redactions} possible secret(s) were redacted before review")
    if result.skipped_files:
        notes.append(f"{len(result.skipped_files)} sensitive file(s) were skipped")
    if result.dropped:
        notes.append(f"{len(result.dropped)} finding(s) outside the diff were discarded")
    if notes:
        lines.append("<sub>" + " · ".join(notes) + "</sub>")
    return "\n".join(lines)


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")
