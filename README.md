# TreeDeltaBrief

**Review release file-inventory changes before pushing.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Interactive local demo

Open [demo/index.html](demo/index.html) in a browser and analyze redacted JSON locally. The browser uses ASCII path/key ordering, does not distinguish integral float literals from integers, and is intended for preview only. Use the Python CLI for the full contract.

![Actual browser demo](assets/browser.png)

## Why

Compare before/after file inventories; classify added/removed/changed assets, newly executable paths, large newly changed files and local README links that target absent files.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
treedeltabrief examples/clean.json
treedeltabrief examples/flagged.json --json
```

Or run without installing: `python treedeltabrief.py examples/clean.json`.

## Input contract

before/after list {path,mode,size,sha} (Git mode 100644/100755/120000, SHA hex 40 or 64 chars); links: [{source,target}] relative to repository root; max_bytes positive. Inputs may be exported from Git. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from treedeltabrief import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
added: 1
removed: 0
changed: 1
new_executables: 0
large_files: 0
broken_links: 0
changed_symlinks: 0
exit: 0
```
### Flagged fixture

```text
added: 1
removed: 0
changed: 1
new_executables: 1
large_files: 1
broken_links: 1
changed_symlinks: 0
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Inventory-only check. Does not interpret arbitrary Markdown or track renames; link targets already resolved relative to root, symlink content not followed.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.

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
