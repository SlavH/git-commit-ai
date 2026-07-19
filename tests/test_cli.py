"""Tests for git-commit-ai CLI."""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.cli import (
    parse_diff,
    detect_type_from_files,
    detect_scope,
    generate_commit_message,
    generate_pr_description,
    summarize_changes,
    generate_body,
    detect_keywords_from_diff,
)

SAMPLE_DIFF = """\
diff --git a/src/app.py b/src/app.py
index 1234567..abcdefg 100644
--- a/src/app.py
+++ b/src/app.py
@@ -1,10 +1,15 @@
 import os
+import sys
 from pathlib import Path
 
-def old_function():
-    pass
+def new_function():
+    return "hello"
+
+def fix_bug():
+    return True
 
 def main():
-    old_function()
+    new_function()
+    fix_bug()
     print("done")
"""

SAMPLE_DIFF_MULTI = """\
diff --git a/README.md b/README.md
index aaa..bbb 100644
--- a/README.md
+++ b/README.md
@@ -1,3 +1,4 @@
 # My Project
+Updated docs
+Added installation instructions
 
diff --git a/src/utils.py b/src/utils.py
index ccc..ddd 100644
--- a/src/utils.py
+++ b/src/utils.py
@@ -1,5 +1,8 @@
 def helper():
-    return None
+    return "fixed"
+
+def add_feature():
+    return True
"""


def test_parse_diff():
    result = parse_diff(SAMPLE_DIFF)
    assert result is not None
    assert "src/app.py" in result["files"]
    assert result["additions"] > 0
    assert result["deletions"] > 0
    assert result["hunks"] == 1


def test_parse_diff_empty():
    result = parse_diff("")
    assert result is None

    result = parse_diff(None)
    assert result is None


def test_detect_type_from_files_fix():
    commit_type = detect_type_from_files(
        ["src/bugfix.py"], SAMPLE_DIFF
    )
    assert commit_type == "fix"


def test_detect_type_from_files_docs():
    commit_type = detect_type_from_files(
        ["README.md", "docs/guide.md"], "diff --git a/README.md"
    )
    assert commit_type == "docs"


def test_detect_scope():
    scope = detect_scope(["src/app.py", "src/utils.py"])
    assert scope == "src"

    scope = detect_scope(["README.md"])
    assert scope == "README"


def test_detect_scope_empty():
    scope = detect_scope([])
    assert scope is None


def test_generate_commit_message():
    msg = generate_commit_message(SAMPLE_DIFF)
    assert msg is not None
    assert msg.startswith("fix(src):")
    assert "src/app.py" in msg


def test_generate_commit_message_multi():
    msg = generate_commit_message(SAMPLE_DIFF_MULTI)
    assert msg is not None
    assert "(" in msg
    assert "):" in msg


def test_generate_commit_message_empty():
    msg = generate_commit_message("")
    assert msg is None


def test_generate_pr_description():
    desc = generate_pr_description(SAMPLE_DIFF)
    assert "## Summary" in desc
    assert "## Changes" in desc
    assert "src/app.py" in desc
    assert "Test Plan" in desc


def test_generate_pr_description_empty():
    desc = generate_pr_description("")
    assert "No changes detected" in desc


def test_summarize_changes():
    diff_info = parse_diff(SAMPLE_DIFF)
    summary = summarize_changes(diff_info)
    assert "app.py" in summary
    assert "+" in summary


def test_generate_body():
    diff_info = parse_diff(SAMPLE_DIFF)
    body = generate_body(diff_info)
    assert "src/app.py" in body
    assert "Python" in body


def test_detect_keywords():
    keywords = detect_keywords_from_diff(SAMPLE_DIFF)
    assert "fix" in keywords
    assert "new" in keywords


def test_detect_keywords_none():
    keywords = detect_keywords_from_diff("just some random text")
    assert len(keywords) == 0


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
