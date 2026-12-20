"""Minimal GitHub REST client: fetch a PR diff, post or update one review comment."""

import json
import os
import urllib.request

from .guard import check_action
from .render import MARKER

API = os.getenv("GITHUB_API_URL", "https://api.github.com")


def _request(method: str, url: str, token: str, accept: str, body: dict | None = None) -> bytes:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", accept)
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def fetch_pr_diff(repo: str, pr_number: int, token: str) -> str:
    check_action("read_diff")
    url = f"{API}/repos/{repo}/pulls/{pr_number}"
    return _request("GET", url, token, "application/vnd.github.diff").decode("utf-8", "replace")


def upsert_comment(repo: str, pr_number: int, token: str, body: str) -> None:
    """Edit PR Agent's previous comment if there is one, otherwise create a new one."""
    check_action("post_comment")
    list_url = f"{API}/repos/{repo}/issues/{pr_number}/comments?per_page=100"
    comments = json.loads(_request("GET", list_url, token, "application/vnd.github+json"))
    for comment in comments:
        if MARKER in (comment.get("body") or ""):
            url = f"{API}/repos/{repo}/issues/comments/{comment['id']}"
            _request("PATCH", url, token, "application/vnd.github+json", {"body": body})
            return
    url = f"{API}/repos/{repo}/issues/{pr_number}/comments"
    _request("POST", url, token, "application/vnd.github+json", {"body": body})
