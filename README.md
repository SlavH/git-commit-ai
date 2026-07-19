# git-commit-ai

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/SlavH/git-commit-ai)

Generate structured git commit messages and PR descriptions from your diffs using intelligent rule-based analysis. No external LLM or API keys required.

## Features

- **Conventional commit messages** — Automatically generates `type(scope): description` format
- **PR description generation** — Creates detailed pull request descriptions with file groupings
- **Smart type detection** — Analyzes file types, diff keywords, and naming patterns to determine commit type
- **Scope detection** — Extracts scope from directory structure
- **Git hook integration** — Install as a `prepare-commit-msg` hook for automatic generation
- **Zero dependencies** — Uses only Python standard library

## Installation

```bash
pip install git-commit-ai
```

Or from source:

```bash
git clone https://github.com/SlavH/git-commit-ai.git
cd git-commit-ai
pip install -e .
```

## Usage

### Generate a commit message

```bash
# Stage your changes, then:
git add -A
git-commit-ai --diff
```

This analyzes your staged changes and outputs a conventional commit message:

```
fix(src): update app.py (+12 -3)
```

### Generate a PR description

```bash
git-commit-ai describe --diff
```

Outputs a full markdown PR description with summary, file changes, and a test plan checklist.

### Install as git hook

```bash
git-commit-ai install
```

This installs a `prepare-commit-msg` hook that automatically generates commit messages when you commit without a message.

## How It Works

1. **Reads** the git diff (staged or unstaged)
2. **Parses** changed files, additions, and deletions
3. **Detects** commit type from keywords (`fix`, `add`, `remove`, `refactor`, etc.) and file patterns
4. **Extracts** scope from the most common directory prefix
5. **Generates** a formatted conventional commit message

### Supported Commit Types

| Type | Trigger Keywords |
|------|-----------------|
| `feat` | add, create, implement, new, feature |
| `fix` | fix, bug, patch, hotfix |
| `docs` | doc, docs, readme, comment |
| `test` | test, tests, spec, mock |
| `refactor` | remove, delete, drop, refactor, clean |
| `chore` | update, upgrade, bump, change, deps |
| `style` | style, format, lint |
| `perf` | perf, performance, optimize, speed |
| `ci` | ci, cd, workflow, pipeline |
| `build` | build |

## Examples

### Commit message output

```bash
$ git-commit-ai --diff
fix(auth): update login validation (+15 -8)

Changed files: 2 Python
Net change: +15/-8 lines

- src/auth/login.py
- src/auth/validators.py
```

### PR description output

```bash
$ git-commit-ai describe --diff
## Summary

This PR contains a **feat** change.
**45** additions, **12** deletions across **5** file(s).

## Changes

### src
- `src/app.py`
- `src/utils.py`

### tests
- `tests/test_app.py`

## Test Plan

- [ ] Changes have been tested locally
- [ ] No breaking changes introduced
- [ ] Documentation updated if needed
```

## License

MIT License - see [LICENSE](LICENSE) for details.
