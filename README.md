<div align="center">

<img src="assets/banner.svg" alt="TreeDeltaBrief · The file moved. Its link did not." width="100%">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/TreeDeltaBrief/actions/workflows/ci.yml)

</div>

**Compare repository tree snapshots to flag broken links, new executables and large files, then inspect likely file moves before a release.**

[Interactive demo](#interactive-demo) · [Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

## One-minute demo

The README points to `demo.txt`, now missing. The same unique blob appears at `docs/demo.txt`. The report suggests a repair while keeping the broken link visible.

From the checkout with Python 3.11 or later

```bash
python treedeltabrief.py examples/moves.json --json
```

[Input](examples/moves.json) → [Full report](examples/moves.report.json) · `REVIEW` · exit `1`.

<details>
<summary>Inspect the JSON example</summary>

Reported `summary`

```json
{
  "added": 1,
  "removed": 1,
  "changed": 0,
  "new_executables": 0,
  "large_files": 0,
  "broken_links": 1,
  "changed_symlinks": 0,
  "possible_moves": 1
}
```

</details>

<img src="assets/concept.svg" alt="The same unique blob appears at docs/demo.txt. The README link to demo.txt remains broken until a maintainer updates it." width="100%">

> Check the suggested path against the intended destination. Matching blob IDs provide a move candidate and never rewrite the link.

## How to evaluate a possible move

Set `detect_moves: true` to match a removed regular file to an added one with identical Git object ID, size and mode. The signature must occur exactly once in each complete inventory. Duplicate copies, mode changes, edits and symlinks produce no match. A candidate does not change the added or removed counts.

`details.link_suggestions` includes a broken link only when both proposed endpoints exist in the new tree. Paths are repository-relative. Confirm the destination in context, update the actual source and rerun the link export. The tool never edits files or establishes rename history.

## Interactive demo

Open [demo/index.html](demo/index.html) locally. The **Moves** example loads first.

Turn off **Detect moves**. The broken link remains, but its suggested repair disappears. Turn detection back on to inspect the proposed path.

<img src="assets/browser.png" alt="Review tree changes and follow suggested link repairs." width="100%">

## Why TreeDeltaBrief?

- An executable appears in a release.
- A large blob enters the tree.
- A link loses its target.

## How it works

Compare before/after file inventories; classify added/removed/changed assets, newly executable paths, large newly changed files and local README links that target absent files.

## Quick start

You can also open [demo/index.html](demo/index.html), choose any of the three examples or edit the JSON, then select **Analyze**.

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python treedeltabrief.py examples/clean.json
python -m pip install .
treedeltabrief examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
treedeltabrief examples/flagged.json
```

<img src="assets/demo.svg" alt="TreeDeltaBrief terminal runs, clean.json exits 0 and flagged.json exits 1" width="100%">

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from treedeltabrief import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["max_bytes"] = 15
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "added": 1,
  "removed": 0,
  "changed": 1,
  "new_executables": 0,
  "large_files": 1,
  "broken_links": 0,
  "changed_symlinks": 0
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
treedeltabrief examples/clean.json --json > report.json
```

## Input and output

before/after list {path,mode,size,sha} (Git mode 100644/100755/120000, SHA hex 40 or 64 chars); links: [{source,target}] relative to repository root; max_bytes positive. Inputs may be exported from Git.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `before` | array (1) | array (1) |
| `after` | array (2) | array (2) |
| `links` | array (1) | array (1) |
| `max_bytes` | `100` | `100` |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `added` | `1` | `1` |
| `removed` | `0` | `0` |
| `changed` | `1` | `1` |
| `new_executables` | `0` | `1` |
| `large_files` | `0` | `1` |
| `broken_links` | `0` | `1` |
| `changed_symlinks` | `0` | `0` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
treedeltabrief [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Inventory-only check. Supply resolved links relative to the repository root. The tool does not parse arbitrary Markdown, follow symlinks or prove Git history.

## Export real Git inventories locally

```python
from pathlib import Path
from treedeltabrief import export_git_tree, analyze

repo = Path(".")
before = export_git_tree(repo, "HEAD^")
after = export_git_tree(repo, "HEAD")
print(analyze({"before": before, "after": after, "links": [], "max_bytes": 10_000_000}, repo))
```
Use a local Git repository with at least two commits so HEAD and its first parent are available. No checkout, push, or network access. UTF-8 Git paths and blob entries are supported; submodules are intentionally rejected.

## Reference

The local inventory exporter uses [git ls-tree](https://git-scm.com/docs/git-ls-tree.html). It adds release-specific hints rather than replacing Git diff.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, standard library, v0.1.0, 0BSD" width="490">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
