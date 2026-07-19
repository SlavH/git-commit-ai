#!/usr/bin/env python3
"""git-commit-ai: Generate structured git commit messages from diffs."""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path


KEYWORD_MAP = {
    "fix": "fix",
    "bug": "fix",
    "patch": "fix",
    "hotfix": "fix",
    "add": "feat",
    "create": "feat",
    "implement": "feat",
    "new": "feat",
    "feature": "feat",
    "feat": "feat",
    "remove": "refactor",
    "delete": "refactor",
    "drop": "refactor",
    "refactor": "refactor",
    "restructure": "refactor",
    "clean": "refactor",
    "update": "chore",
    "upgrade": "chore",
    "bump": "chore",
    "change": "chore",
    "doc": "docs",
    "docs": "docs",
    "readme": "docs",
    "comment": "docs",
    "test": "test",
    "tests": "test",
    "spec": "test",
    "mock": "test",
    "style": "style",
    "format": "style",
    "lint": "style",
    "perf": "perf",
    "performance": "perf",
    "optimize": "perf",
    "speed": "perf",
    "ci": "ci",
    "cd": "ci",
    "workflow": "ci",
    "pipeline": "ci",
    "build": "build",
    "deps": "chore",
    "dependencies": "chore",
}

EXTENSION_LANG = {
    ".py": "Python",
    ".js": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".jsx": "JavaScript",
    ".rs": "Rust",
    ".go": "Go",
    ".java": "Java",
    ".rb": "Ruby",
    ".c": "C",
    ".cpp": "C++",
    ".h": "C/C++ Header",
    ".cs": "C#",
    ".php": "PHP",
    ".swift": "Swift",
    ".kt": "Kotlin",
    ".sh": "Shell",
    ".bash": "Shell",
    ".zsh": "Shell",
    ".yml": "YAML",
    ".yaml": "YAML",
    ".json": "JSON",
    ".toml": "TOML",
    ".xml": "XML",
    ".html": "HTML",
    ".css": "CSS",
    ".scss": "SCSS",
    ".md": "Markdown",
    ".txt": "Text",
    ".sql": "SQL",
    ".dockerfile": "Docker",
    ".tf": "Terraform",
    ".vue": "Vue",
    ".svelte": "Svelte",
}


def run_git(args, cwd=None):
    """Run a git command and return stdout."""
    try:
        result = subprocess.run(
            ["git"] + args,
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=30,
        )
        return result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return ""


def get_diff(use_cached=True):
    """Get the git diff to analyze."""
    if use_cached:
        diff = run_git(["diff", "--cached"])
        if diff:
            return diff
        return run_git(["diff"])
    return run_git(["diff"])


def parse_diff(diff_text):
    """Parse a unified diff and extract structured information."""
    if not diff_text:
        return None

    files_changed = []
    total_additions = 0
    total_deletions = 0
    hunks = []
    current_file = None

    for line in diff_text.split("\n"):
        if line.startswith("diff --git"):
            match = re.match(r"diff --git a/.* b/(.*)", line)
            if match:
                current_file = match.group(1)
                files_changed.append(current_file)
        elif line.startswith("+") and not line.startswith("+++"):
            total_additions += 1
        elif line.startswith("-") and not line.startswith("---"):
            total_deletions += 1
        elif line.startswith("@@"):
            hunks.append(line)

    return {
        "files": files_changed,
        "additions": total_additions,
        "deletions": total_deletions,
        "hunks": len(hunks),
        "raw": diff_text,
    }


def detect_scope(files):
    """Detect scope from file paths."""
    if not files:
        return None

    dir_counts = {}
    for f in files:
        parts = Path(f).parts
        if len(parts) > 1:
            top_dir = parts[0]
            dir_counts[top_dir] = dir_counts.get(top_dir, 0) + 1

    if dir_counts:
        return max(dir_counts, key=dir_counts.get)

    if len(files) == 1:
        p = Path(files[0])
        if p.suffix:
            return p.stem
        return p.name

    return None


def detect_type_from_files(files, raw_diff):
    """Detect commit type from file names and diff content."""
    type_scores = {
        "feat": 0, "fix": 0, "docs": 0, "test": 0,
        "refactor": 0, "chore": 0, "style": 0, "perf": 0,
        "ci": 0, "build": 0,
    }

    for f in files:
        fname = f.lower()
        if "test" in fname or "spec" in fname:
            type_scores["test"] += 3
        if "readme" in fname or "changelog" in fname or "doc" in fname:
            type_scores["docs"] += 3
        if "dockerfile" in fname or "docker-compose" in fname:
            type_scores["chore"] += 2
        if ".github" in fname or "workflow" in fname:
            type_scores["ci"] += 3
        if "Makefile" in f or "justfile" in f:
            type_scores["build"] += 2
        if f.endswith((".css", ".scss", ".less", ".styl")):
            type_scores["style"] += 1

    if raw_diff:
        diff_lower = raw_diff.lower()
        for keyword, ctype in KEYWORD_MAP.items():
            count = diff_lower.count(keyword)
            if count > 0:
                type_scores[ctype] += count

    best_type = max(type_scores, key=type_scores.get)
    if type_scores[best_type] == 0:
        return "chore"
    return best_type


def detect_keywords_from_diff(raw_diff):
    """Extract meaningful keywords from diff content."""
    keywords = set()
    diff_lower = raw_diff.lower()
    for keyword in KEYWORD_MAP:
        if keyword in diff_lower:
            keywords.add(keyword)
    return keywords


def summarize_changes(diff_info):
    """Generate a short summary of the changes."""
    files = diff_info["files"]
    additions = diff_info["additions"]
    deletions = diff_info["deletions"]

    parts = []
    if len(files) == 1:
        fname = Path(files[0]).name
        parts.append(f"update {fname}")
    elif len(files) <= 3:
        names = [Path(f).name for f in files]
        parts.append(f"update {', '.join(names)}")
    else:
        ext_counts = {}
        for f in files:
            ext = Path(f).suffix or "other"
            ext_counts[ext] = ext_counts.get(ext, 0) + 1
        main_ext = max(ext_counts, key=ext_counts.get)
        lang = EXTENSION_LANG.get(main_ext, main_ext)
        parts.append(f"update {len(files)} {lang} files")

    if additions > 0 and deletions > 0:
        parts.append(f"({additions}+ {deletions}-)")
    elif additions > 0:
        parts.append(f"(+{additions})")
    elif deletions > 0:
        parts.append(f"(-{deletions})")

    return " ".join(parts)


def generate_body(diff_info):
    """Generate a commit body describing the changes."""
    files = diff_info["files"]
    additions = diff_info["additions"]
    deletions = diff_info["deletions"]

    lines = []
    ext_counts = {}
    for f in files:
        ext = Path(f).suffix or "no extension"
        ext_counts[ext] = ext_counts.get(ext, 0) + 1

    ext_parts = []
    for ext, count in sorted(ext_counts.items(), key=lambda x: -x[1]):
        lang = EXTENSION_LANG.get(ext, ext)
        ext_parts.append(f"{count} {lang}")

    if ext_parts:
        lines.append(f"Changed files: {', '.join(ext_parts)}")

    if additions > 0 or deletions > 0:
        lines.append(f"Net change: +{additions}/-{deletions} lines")

    if len(files) > 0:
        lines.append("")
        for f in files[:10]:
            lines.append(f"- {f}")
        if len(files) > 10:
            lines.append(f"- ... and {len(files) - 10} more")

    return "\n".join(lines)


def generate_commit_message(diff_text):
    """Generate a conventional commit message from diff text."""
    diff_info = parse_diff(diff_text)
    if not diff_info:
        return None

    commit_type = detect_type_from_files(diff_info["files"], diff_info["raw"])
    scope = detect_scope(diff_info["files"])
    summary = summarize_changes(diff_info)
    body = generate_body(diff_info)

    if scope:
        header = f"{commit_type}({scope}): {summary}"
    else:
        header = f"{commit_type}: {summary}"

    return f"{header}\n\n{body}"


def generate_pr_description(diff_text):
    """Generate a detailed PR description from diff text."""
    diff_info = parse_diff(diff_text)
    if not diff_info:
        return "No changes detected."

    commit_type = detect_type_from_files(diff_info["files"], diff_info["raw"])
    keywords = detect_keywords_from_diff(diff_info["raw"])

    lines = []
    lines.append("## Summary")
    lines.append("")
    lines.append(f"This PR contains a **{commit_type}** change.")
    lines.append(f"**{diff_info['additions']}** additions, **{diff_info['deletions']}** deletions "
                 f"across **{len(diff_info['files'])}** file(s).")
    lines.append("")

    lines.append("## Changes")
    lines.append("")
    file_groups = {}
    for f in diff_info["files"]:
        parts = Path(f).parts
        group = parts[0] if len(parts) > 1 else "root"
        file_groups.setdefault(group, []).append(f)

    for group, group_files in sorted(file_groups.items()):
        lines.append(f"### {group}")
        for f in group_files:
            lines.append(f"- `{f}`")
        lines.append("")

    if keywords:
        lines.append("## Detected Patterns")
        lines.append("")
        lines.append(f"Keywords found: {', '.join(sorted(keywords))}")
        lines.append("")

    lines.append("## Test Plan")
    lines.append("")
    lines.append("- [ ] Changes have been tested locally")
    lines.append("- [ ] No breaking changes introduced")
    lines.append("- [ ] Documentation updated if needed")

    return "\n".join(lines)


def install_hook():
    """Install as a git prepare-commit-msg hook."""
    git_dir = run_git(["rev-parse", "--git-dir"])
    if not git_dir:
        print("Error: Not in a git repository.", file=sys.stderr)
        return False

    hook_path = Path(git_dir) / "hooks" / "prepare-commit-msg"
    script_path = Path(__file__).resolve()

    hook_content = f"""#!/bin/sh
# git-commit-ai prepare-commit-msg hook
# Generates commit message from diff if no message provided
COMMIT_MSG_FILE=$1
COMMIT_SOURCE=$2

if [ -z "$COMMIT_SOURCE" ]; then
    DIFF=$(git diff --cached)
    if [ -n "$DIFF" ]; then
        NEW_MSG=$(python -c "from src.cli import generate_commit_message; print(generate_commit_message('''$DIFF'''))" 2>/dev/null)
        if [ -n "$NEW_MSG" ]; then
            echo "$NEW_MSG" > "$COMMIT_MSG_FILE"
        fi
    fi
fi
"""

    hook_path.parent.mkdir(parents=True, exist_ok=True)
    hook_path.write_text(hook_content)

    if sys.platform != "win32":
        hook_path.chmod(0o755)

    print(f"Hook installed at: {hook_path}")
    return True


def main():
    parser = argparse.ArgumentParser(
        prog="git-commit-ai",
        description="Generate structured git commit messages and PR descriptions from diffs",
    )
    parser.add_argument(
        "--diff",
        action="store_true",
        help="Read git diff and generate a commit message",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="git-commit-ai 0.1.0",
    )

    subparsers = parser.add_subparsers(dest="command")

    describe_parser = subparsers.add_parser(
        "describe",
        help="Generate a PR description from git diff",
    )
    describe_parser.add_argument(
        "--diff",
        action="store_true",
        help="Read git diff and generate PR description",
    )

    subparsers.add_parser(
        "install",
        help="Install as a git prepare-commit-msg hook",
    )

    args = parser.parse_args()

    if args.command == "install":
        success = install_hook()
        sys.exit(0 if success else 1)

    if args.command == "describe":
        diff_text = get_diff()
        if not diff_text:
            print("No changes detected. Nothing to describe.", file=sys.stderr)
            sys.exit(1)
        print(generate_pr_description(diff_text))
        sys.exit(0)

    if args.diff or args.command is None:
        diff_text = get_diff()
        if not diff_text:
            print("No changes detected. Nothing to commit.", file=sys.stderr)
            sys.exit(1)
        print(generate_commit_message(diff_text))
        sys.exit(0)

    parser.print_help()
    sys.exit(1)


if __name__ == "__main__":
    main()
