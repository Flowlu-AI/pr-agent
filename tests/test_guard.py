import pytest

from pr_agent.audit import events
from pr_agent.guard import (
    GuardError,
    check_action,
    is_denied_path,
    redact,
    safe_read_file,
    strip_denied_files,
)


def test_unknown_action_is_refused_and_logged():
    with pytest.raises(GuardError):
        check_action("merge_pull_request")
    assert events()[-1] == {**events()[-1], "event": "action_denied", "action": "merge_pull_request"}


@pytest.mark.parametrize("action", ["read_diff", "read_file", "post_comment"])
def test_allowed_actions_pass(action):
    check_action(action)


@pytest.mark.parametrize(
    "path", [".env", "config/.env.production", "deploy/server.pem", "id_rsa", ".github/workflows/ci.yml"]
)
def test_sensitive_paths_are_denied(path):
    assert is_denied_path(path)


def test_normal_source_file_is_allowed():
    assert not is_denied_path("src/app/main.py")


def test_path_traversal_is_blocked(tmp_path):
    (tmp_path / "ok.py").write_text("print('hi')")
    assert safe_read_file(tmp_path, "ok.py") == "print('hi')"
    with pytest.raises(GuardError):
        safe_read_file(tmp_path, "../../etc/passwd")


def test_reading_env_file_is_blocked(tmp_path):
    (tmp_path / ".env").write_text("OPENAI_API_KEY=sk-123")
    with pytest.raises(GuardError):
        safe_read_file(tmp_path, ".env")


def test_secrets_are_redacted():
    text = 'key = "sk-abcdefghijklmnopqrstuvwxyz0123"\npassword = "hunter22"\nghp_' + "a" * 36
    clean, count = redact(text)
    assert "sk-abcdef" not in clean
    assert "hunter22" not in clean
    assert "ghp_" not in clean
    assert count == 3


def test_denied_files_are_stripped_from_diff():
    diff = (
        "diff --git a/.env b/.env\n+++ b/.env\n@@ -0,0 +1 @@\n+SECRET=1\n"
        "diff --git a/app.py b/app.py\n+++ b/app.py\n@@ -0,0 +1 @@\n+print(1)\n"
    )
    clean, removed = strip_denied_files(diff)
    assert removed == [".env"]
    assert "SECRET" not in clean
    assert "print(1)" in clean
