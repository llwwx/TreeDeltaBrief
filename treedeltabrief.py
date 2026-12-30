"""Review release file-inventory changes before pushing."""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "TreeDeltaBrief"
TAGLINE = "Review release file-inventory changes before pushing."


def export_git_tree(repository, rev):
    """Read a local Git tree without checkout or network access."""
    if not isinstance(rev, str) or not rev or rev.startswith("-"):
        raise ValueError("invalid revision")

    def git(args):
        r = subprocess.run(
            ["git", "-C", str(repository), *args], capture_output=True, check=False, timeout=30
        )
        if r.returncode:
            raise ValueError("git tree command failed")
        return r.stdout

    oid = (
        git(["rev-parse", "--verify", "--end-of-options", rev + "^{tree}"]).decode("ascii").strip()
    )
    data = git(["ls-tree", "-r", "-l", "-z", oid])
    out = []
    for record in data.split(b"\0"):
        if not record:
            continue
        metadata, path = record.split(b"\t", 1)
        mode, kind, sha, size = metadata.decode("ascii").split()
        if kind != "blob":
            raise ValueError("submodule/non-blob tree entries unsupported")
        out.append({"path": path.decode("utf8"), "mode": mode, "size": int(size), "sha": sha})
    return out


def _move_candidates(before, after, removed, added):
    """Match a regular blob only when both inventories identify it unambiguously."""
    from collections import Counter

    old_counts = Counter(before.values())
    new_counts = Counter(after.values())
    destination = {after[path]: path for path in added}
    return {
        path: destination[before[path]]
        for path in removed
        if before[path][0] != "120000"
        and before[path] in destination
        and old_counts[before[path]] == new_counts[before[path]] == 1
    }


def analyze(data, base_dir):
    import re

    def parse(key):
        out = {}
        for r in rows(data, key):
            p = r["path"]
            mode = r["mode"]
            size = integer(r["size"], 0, 10**12)
            sha = r["sha"]
            if (
                not isinstance(p, str)
                or not p
                or p in out
                or mode not in ("100644", "100755", "120000")
                or not isinstance(sha, str)
                or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", sha)
            ):
                raise ValueError("invalid tree entry")
            out[p] = (mode, size, sha)
        return out

    detect = data.get("detect_moves", False)
    if not isinstance(detect, bool):
        raise ValueError("detect_moves must be a boolean")
    a = parse("before")
    b = parse("after")
    cap = integer(data["max_bytes"], 1, 10**12)
    added = sorted(b.keys() - a.keys())
    removed = sorted(a.keys() - b.keys())
    changed = sorted(p for p in a.keys() & b.keys() if a[p] != b[p])
    affected = added + changed
    executable = sorted(
        p for p in affected if b[p][0] == "100755" and (p not in a or a[p][0] != "100755")
    )
    large = sorted(p for p in affected if b[p][1] > cap)
    new_symlinks = sorted(p for p in affected if b[p][0] == "120000")
    broken = []
    for r in rows(data, "links"):
        s = r["source"]
        target = r["target"]
        if not isinstance(s, str) or not isinstance(target, str) or not s or not target:
            raise ValueError("invalid link")
        if s not in b or target not in b:
            broken.append({"source": s, "target": target})
    result = report(
        not (executable or large or broken or new_symlinks),
        {
            "added": len(added),
            "removed": len(removed),
            "changed": len(changed),
            "new_executables": len(executable),
            "large_files": len(large),
            "broken_links": len(broken),
            "changed_symlinks": len(new_symlinks),
        },
        {
            "added": added,
            "removed": removed,
            "changed": changed,
            "new_executables": executable,
            "large_files": large,
            "broken_links": broken,
            "changed_symlinks": new_symlinks,
        },
    )
    if detect:
        moves = _move_candidates(a, b, removed, added)
        result["summary"]["possible_moves"] = len(moves)
        result["details"]["possible_moves"] = [{"from": p, "to": q} for p, q in moves.items()]
        suggestions = []
        for link in broken:
            source = moves.get(link["source"], link["source"])
            target = moves.get(link["target"], link["target"])
            if source in b and target in b:
                suggestions.append({"original": link, "source": source, "target": target})
        result["details"]["link_suggestions"] = suggestions
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
