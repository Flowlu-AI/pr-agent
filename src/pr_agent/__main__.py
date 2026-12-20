"""Command line entry point.

Local:   python -m pr_agent --diff-file examples/sample.diff
Actions: python -m pr_agent --github   (reads the PR from the Actions environment)
"""

import argparse
import json
import os
import sys

from dotenv import load_dotenv

from .llm import make_reviewer
from .render import render_comment
from .review import run_review


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(prog="pr_agent", description="AI pull request reviewer")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--diff-file", help="Review a local .diff file and print the comment")
    source.add_argument("--github", action="store_true", help="Review the current PR in GitHub Actions")
    parser.add_argument("--dry-run", action="store_true", help="Print the comment instead of posting")
    args = parser.parse_args(argv)

    reviewer = make_reviewer()

    if args.diff_file:
        with open(args.diff_file, encoding="utf-8") as fh:
            diff_text = fh.read()
        result = run_review(diff_text, reviewer)
        print(render_comment(result))
        return 0 if result.ok else 1

    from .github import fetch_pr_diff, upsert_comment

    repo = os.environ["GITHUB_REPOSITORY"]
    token = os.environ["GITHUB_TOKEN"]
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as fh:
        pr_number = json.load(fh)["pull_request"]["number"]

    diff_text = fetch_pr_diff(repo, pr_number, token)
    result = run_review(diff_text, reviewer)
    comment = render_comment(result)
    if args.dry_run or not result.ok:
        print(comment)
    else:
        upsert_comment(repo, pr_number, token, comment)
    return 0 if result.ok else 1


if __name__ == "__main__":
    sys.exit(main())
