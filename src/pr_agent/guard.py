"""Guardrails: what the agent may touch, and what never leaves the machine.

Two jobs:
1. An allow-list of actions. Anything not on it is refused and logged.
2. Redaction. Secrets in the diff are masked before the diff is sent to the LLM.
"""

import fnmatch
import re
from pathlib import Path, PurePosixPath

from .audit import audit

ALLOWED_ACTIONS = frozenset({"read_diff", "read_file", "post_comment"})

# Files the agent may never read, even if they appear in a pull request.
DENIED_PATTERNS = (
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
    "id_rsa*",
    "*secret*",
    "*credential*",
    ".git/*",
    ".github/workflows/*",
)

SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_\-]{20,}"),  # OpenAI-style keys
    re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),  # GitHub tokens
    re.compile(r"AKIA[0-9A-Z]{16}"),  # AWS access key IDs
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(
        r"(?i)\b(password|passwd|secret|api_key|apikey|token)\b(\s*[:=]\s*)(['\"]?)(?!\[REDACTED\])[^\s'\"]{6,}\3"
    ),
]


class GuardError(Exception):
    """Raised when the agent tries something it is not allowed to do."""


def check_action(action: str) -> None:
    if action not in ALLOWED_ACTIONS:
        audit("action_denied", action=action)
        raise GuardError(f"Action '{action}' is not on the allow-list")
    audit("action_allowed", action=action)


def is_denied_path(path: str) -> bool:
    p = PurePosixPath(path)
    name = p.name
    for pattern in DENIED_PATTERNS:
        if fnmatch.fnmatch(name, pattern) or fnmatch.fnmatch(str(p), pattern):
            return True
    return False


def safe_read_file(repo_root: Path, relative_path: str, max_bytes: int = 50_000) -> str:
    """Read a file inside the repo, refusing secrets and path traversal."""
    check_action("read_file")
    root = repo_root.resolve()
    target = (root / relative_path).resolve()
    if root not in target.parents and target != root:
        audit("read_denied", path=relative_path, reason="outside_repo")
        raise GuardError(f"'{relative_path}' is outside the repository")
    if is_denied_path(relative_path):
        audit("read_denied", path=relative_path, reason="denied_pattern")
        raise GuardError(f"'{relative_path}' matches a denied pattern")
    data = target.read_bytes()[:max_bytes]
    return data.decode("utf-8", errors="replace")


def redact(text: str) -> tuple[str, int]:
    """Mask likely secrets. Returns (clean_text, number_of_redactions)."""
    count = 0

    def _mask(match: re.Match) -> str:
        nonlocal count
        count += 1
        if match.lastindex and match.lastindex >= 2:
            return f"{match.group(1)}{match.group(2)}[REDACTED]"
        return "[REDACTED]"

    for pattern in SECRET_PATTERNS:
        text = pattern.sub(_mask, text)
    return text, count


def strip_denied_files(diff_text: str) -> tuple[str, list[str]]:
    """Remove whole file sections for denied paths from a diff."""
    kept: list[str] = []
    removed: list[str] = []
    skipping = False
    for line in diff_text.splitlines(keepends=True):
        if line.startswith("diff --git"):
            parts = line.split()
            path = parts[-1][2:] if len(parts) >= 4 else ""
            skipping = is_denied_path(path)
            if skipping:
                removed.append(path)
        if not skipping:
            kept.append(line)
    return "".join(kept), removed
