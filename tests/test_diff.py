from pr_agent.diff import commentable_lines, parse_diff

from .conftest import SAMPLE_DIFF


def test_added_lines_get_new_file_numbers():
    files = parse_diff(SAMPLE_DIFF)
    assert [f.path for f in files] == ["app/users.py"]
    lines = files[0].added_lines
    assert lines[11].strip().startswith("query = f")
    assert 12 in lines and 13 in lines and 14 in lines


def test_context_and_removed_lines_are_not_commentable():
    allowed = commentable_lines(parse_diff(SAMPLE_DIFF))["app/users.py"]
    assert 10 not in allowed  # context line


def test_deleted_file_is_ignored():
    diff = """diff --git a/old.py b/old.py
--- a/old.py
+++ /dev/null
@@ -1,2 +0,0 @@
-print("bye")
-x = 1
"""
    assert parse_diff(diff) == []
