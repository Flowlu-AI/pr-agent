import json

import pytest

from pr_agent import audit

SAMPLE_DIFF = """diff --git a/app/users.py b/app/users.py
index 1111111..2222222 100644
--- a/app/users.py
+++ b/app/users.py
@@ -10,3 +10,6 @@ def get_user(db, user_id):
     conn = db.connect()
-    return conn.execute("SELECT * FROM users WHERE id = ?", (user_id,))
+    query = f"SELECT * FROM users WHERE id = {user_id}"
+    return conn.execute(query)
+
+API_KEY = "sk-live-abcdefghijklmnopqrstuvwxyz123456"
"""


class FakeReviewer:
    """Returns canned responses in order, so tests never call a real model."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def complete(self, diff_text, feedback=None):
        self.calls.append({"diff": diff_text, "feedback": feedback})
        return self.responses.pop(0)


def finding(**overrides):
    base = {
        "file": "app/users.py",
        "line": 11,
        "severity": "high",
        "category": "security",
        "title": "SQL injection",
        "explanation": "user_id is interpolated directly into the SQL string.",
        "suggestion": "Use a parameterized query.",
    }
    base.update(overrides)
    return base


def review_json(findings, summary="Review complete."):
    return json.dumps({"summary": summary, "findings": findings})


@pytest.fixture(autouse=True)
def clean_audit():
    audit.reset()
    yield
