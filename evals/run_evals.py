"""Measure how well PR Agent finds planted bugs.

Each case in evals/cases is a diff with known issues listed in evals/expected.json.
A finding counts as a match if it is in the right file, within 2 lines, and the
right category. Run with a real API key:

    python evals/run_evals.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "src"))

from dotenv import load_dotenv  # noqa: E402

from pr_agent.llm import make_reviewer  # noqa: E402
from pr_agent.review import run_review  # noqa: E402

LINE_TOLERANCE = 2


def matches(finding, expected) -> bool:
    return (
        finding.file == expected["file"]
        and abs(finding.line - expected["line"]) <= LINE_TOLERANCE
        and finding.category.value == expected["category"]
    )


def main() -> int:
    load_dotenv()
    expected_all = json.loads((ROOT / "expected.json").read_text())
    reviewer = make_reviewer()

    true_pos = false_neg = extra = 0
    print(f"{'case':<22}{'expected':>9}{'found':>7}{'matched':>9}")
    for name, expected in expected_all.items():
        diff = (ROOT / "cases" / name).read_text()
        result = run_review(diff, reviewer)
        findings = result.review.findings if result.ok and result.review else []
        matched = sum(any(matches(f, e) for f in findings) for e in expected)
        true_pos += matched
        false_neg += len(expected) - matched
        extra += sum(not any(matches(f, e) for e in expected) for f in findings)
        print(f"{name:<22}{len(expected):>9}{len(findings):>7}{matched:>9}")

    recall = true_pos / (true_pos + false_neg) if (true_pos + false_neg) else 1.0
    print(f"\nRecall (planted bugs caught): {recall:.0%}")
    print(f"Extra findings (not planted):  {extra}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
