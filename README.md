<div align="center">

<img src="assets/banner.svg" alt="TreeDeltaBrief · Review release file-inventory changes before pushing." width="100%">

**Review release file-inventory changes before pushing.**

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/TreeDeltaBrief/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

## Why TreeDeltaBrief?

- An executable appears in a release.
- A large blob enters the tree.
- A link loses its target.

<img src="assets/concept.svg" alt="Compare clean and flagged examples · new_executables" width="100%">

## Quick start

Open [demo/index.html](demo/index.html) locally in your browser. Select either fixture or edit the input.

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

<img src="assets/demo.svg" alt="TreeDeltaBrief terminal output for both fixtures, exit codes 0 and 1" width="100%">

## How it works

Compare before/after file inventories; classify added/removed/changed assets, newly executable paths, large newly changed files and local README links that target absent files.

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

Inventory-only check. Does not interpret arbitrary Markdown or track renames; link targets already resolved relative to root, symlink content not followed.

## Export real Git inventories locally

```python
from pathlib import Path
from treedeltabrief import export_git_tree, analyze

repo = Path(".")
before = export_git_tree(repo, "v0.1.0")
after = export_git_tree(repo, "HEAD")
print(analyze({"before": before, "after": after, "links": [], "max_bytes": 10_000_000}, repo))
```
Requires Git installed and both refs present locally. No checkout, push, or network access. UTF-8 Git paths and blob entries are supported; submodules are intentionally rejected.

## Reference

The local inventory exporter uses [git ls-tree](https://git-scm.com/docs/git-ls-tree.html). It adds release-specific hints rather than replacing Git diff.

## Development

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
