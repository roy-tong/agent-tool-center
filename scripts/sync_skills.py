#!/usr/bin/env python3
"""Cross-platform declarative skill mounting for agent-tool-center.

Replaces fragile absolute symlinks on Windows (non-admin), Docker and forks with
a manifest-driven sync that supports ``copy``, ``hardlink`` and ``symlink`` modes,
``auto`` mode (POSIX symlink with automatic copy fallback; Windows copy), SHA-256
per-file receipts and read-only ``--check`` drift verification.

Never follows a target symlink when replacing it, and refuses to overwrite an
unmanaged target directory unless ``--force`` is explicitly given.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Tuple

RECEIPT_NAME = ".agent-tool-center-sync.json"
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
MODES = ("auto", "copy", "hardlink", "symlink")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_source_dir(repo_root: Path, rel_source: str) -> Path:
    if not isinstance(rel_source, str) or not rel_source.strip():
        raise ValueError("skill source must be a non-empty relative path")
    candidate_rel = Path(rel_source)
    if candidate_rel.is_absolute() or ".." in candidate_rel.parts:
        raise ValueError("skill source must stay inside repository: %r" % rel_source)
    root_resolved = repo_root.resolve()
    src = (root_resolved / rel_source).resolve()
    if src != root_resolved and root_resolved not in src.parents:
        raise ValueError("skill source escapes repository: %r" % rel_source)
    if not src.is_dir() or not (src / "SKILL.md").is_file():
        raise ValueError("skill source must be a directory with SKILL.md: %r" % rel_source)
    return src


def load_manifest(repo_root: Path, manifest_path: Optional[Path] = None) -> List[Dict[str, str]]:
    path = manifest_path or (repo_root / "skill-mounts.json")
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("cannot read skill manifest %s: %s" % (path, exc)) from exc
    if not isinstance(doc, dict) or doc.get("format") != "skill-mounts-v1":
        raise ValueError("skill manifest format must be skill-mounts-v1")
    rows = doc.get("skills")
    if not isinstance(rows, list) or not rows:
        raise ValueError("skill manifest skills must be a non-empty list")
    seen = set()
    clean: List[Dict[str, str]] = []
    for item in rows:
        if not isinstance(item, dict):
            raise ValueError("each skill manifest entry must be an object")
        name = item.get("name")
        source = item.get("source")
        if not isinstance(name, str) or not NAME_RE.match(name):
            raise ValueError("invalid skill name: %r" % name)
        if name in seen:
            raise ValueError("duplicate skill name in manifest: %s" % name)
        seen.add(name)
        safe_source_dir(repo_root, str(source or ""))
        clean.append({"name": name, "source": str(source)})
    return clean


def tree_hashes(src: Path) -> Dict[str, str]:
    hashes: Dict[str, str] = {}
    for dirpath, dirnames, filenames in os.walk(src, followlinks=False):
        base = Path(dirpath)
        for d in list(dirnames):
            dpath = base / d
            if d in ("__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"):
                dirnames.remove(d)
                continue
            if os.path.islink(dpath):
                raise ValueError("skill source contains directory symlink: %s" % dpath)
        for filename in sorted(filenames):
            if filename in (RECEIPT_NAME, ".DS_Store") or filename.endswith((".pyc", ".pyo")):
                continue
            fpath = base / filename
            if os.path.islink(fpath):
                raise ValueError("skill source contains file symlink: %s" % fpath)
            rel = fpath.relative_to(src).as_posix()
            hashes[rel] = sha256_file(fpath)
    return dict(sorted(hashes.items()))


def expected_hashes(repo_root: Path, src: Path) -> Dict[str, str]:
    """Tracked source file hashes when inside git; filesystem walk otherwise.

    Using `git ls-files` avoids counting gitignored runtime debris (.pytest_cache,
    local history folders) in a live source checkout as expected skill payload.
    """
    try:
        rel_src = src.resolve().relative_to(repo_root.resolve()).as_posix()
    except ValueError:
        rel_src = src.name
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_root), "ls-files", "--cached", "-z", "--", rel_src],
            capture_output=True, timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        proc = None
    if proc is not None and proc.returncode == 0 and proc.stdout:
        hashes: Dict[str, str] = {}
        for raw_rel in proc.stdout.decode("utf-8").split("\x00"):
            if not raw_rel:
                continue
            rel_path = Path(raw_rel).relative_to(Path(rel_src))
            if rel_path.parts[0] in ("__pycache__", ".pytest_cache") or rel_path.name == ".DS_Store":
                continue
            fpath = src / rel_path
            if fpath.is_file() and not os.path.islink(fpath):
                hashes[rel_path.as_posix()] = sha256_file(fpath)
        if hashes:
            return dict(sorted(hashes.items()))
    return tree_hashes(src)


def _remove_entry(path: Path) -> None:
    """Remove a file/symlink itself; never recurse through a symlink."""
    if os.path.islink(path) or path.is_file():
        os.unlink(str(path))
    elif path.is_dir():
        shutil.rmtree(str(path))


def _write_tree_files(src: Path, stage: Path, mode: str) -> int:
    count = 0
    for rel in sorted(tree_hashes(src).keys()):
        source_file = src / rel
        target_file = stage / rel
        target_file.parent.mkdir(parents=True, exist_ok=True)
        if mode == "hardlink":
            try:
                os.link(str(source_file), str(target_file))
            except OSError:
                shutil.copy2(str(source_file), str(target_file))
        else:
            shutil.copy2(str(source_file), str(target_file))
        count += 1
    return count


def _swap_into_place(stage: Path, target: Path) -> None:
    backup = target.parent / (".%s.bak-%s" % (target.name, uuid.uuid4().hex[:8]))
    moved_old = False
    if os.path.lexists(str(target)):
        os.replace(str(target), str(backup))
        moved_old = True
    try:
        os.replace(str(stage), str(target))
    except BaseException:
        if moved_old and not os.path.lexists(str(target)):
            os.replace(str(backup), str(target))
        raise
    if moved_old and os.path.lexists(str(backup)):
        _remove_entry(backup)


def apply_entry(
    repo_root: Path,
    entry: Dict[str, str],
    target_dir: Path,
    *,
    mode: str = "auto",
    force: bool = False,
) -> Dict[str, object]:
    src = safe_source_dir(repo_root, entry["source"])
    name = entry["name"]
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / name
    expected = expected_hashes(repo_root, src)

    if os.path.islink(target):
        try:
            existing_target = target.resolve()
        except OSError:
            existing_target = None
        if (mode in ("symlink", "auto")) and existing_target == src:
            return {"name": name, "action": "kept-symlink", "mode": "symlink", "files": len(expected)}

    if os.path.lexists(str(target)) and target.is_dir() and not os.path.islink(target):
        marker = target / RECEIPT_NAME
        if not marker.is_file() and not force:
            raise PermissionError(
                "refusing to overwrite unmanaged directory %s (pass --force to replace)" % target
            )

    actual_mode = mode
    if mode == "auto":
        actual_mode = "copy" if os.name == "nt" else "symlink"

    if actual_mode == "symlink":
        stage = target_dir / (".%s.stage-%s" % (name, uuid.uuid4().hex[:8]))
        try:
            os.symlink(str(src), str(stage), target_is_directory=True)
        except OSError as exc:
            if mode == "symlink" and os.name != "nt":
                # Explicit POSIX symlink requested: fall back to copy with recorded reason.
                stage = target_dir / (".%s.stage-%s" % (name, uuid.uuid4().hex[:8]))
                actual_mode = "copy"
            elif mode == "auto":
                actual_mode = "copy"
            else:
                raise exc
        if actual_mode == "symlink":
            _swap_into_place(stage, target)
            return {"name": name, "action": "linked", "mode": "symlink", "files": len(expected)}

    stage = target_dir / (".%s.stage-%s" % (name, uuid.uuid4().hex[:8]))
    stage.mkdir(parents=True, exist_ok=False)
    try:
        file_count = len(expected)
        _write_tree_files(src, stage, actual_mode)
        receipt = {
            "format": "skill-sync-receipt-v1",
            "name": name,
            "source": entry["source"],
            "mode": actual_mode,
            "files": tree_hashes(stage),
        }
        (stage / RECEIPT_NAME).write_text(
            json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        _swap_into_place(stage, target)
    except BaseException:
        if os.path.lexists(str(stage)):
            _remove_entry(stage)
        raise
    return {"name": name, "action": "synced", "mode": actual_mode, "files": file_count}


def check_entry(repo_root: Path, entry: Dict[str, str], target_dir: Path) -> Dict[str, object]:
    src = safe_source_dir(repo_root, entry["source"])
    expected = expected_hashes(repo_root, src)
    target = target_dir / entry["name"]
    if not os.path.lexists(str(target)):
        return {"name": entry["name"], "clean": False, "issues": ["missing"]}
    if os.path.islink(target):
        actual = tree_hashes(target)
        link_type = "symlink"
    elif target.is_dir():
        actual = tree_hashes(target)
        link_type = "copy"
    else:
        return {"name": entry["name"], "clean": False, "issues": ["not-a-directory"]}

    missing = sorted(set(expected) - set(actual))
    extra = [] if link_type == "symlink" else sorted(set(actual) - set(expected))
    changed = sorted(k for k in set(expected) & set(actual) if expected[k] != actual[k])
    issues: List[str] = []
    if missing:
        issues.append("missing_files:%d" % len(missing))
    if extra:
        issues.append("extra_files:%d" % len(extra))
    if changed:
        issues.append("changed_files:%d" % len(changed))
    return {
        "name": entry["name"],
        "clean": not issues,
        "link_type": link_type,
        "issues": issues,
        "missing": missing[:20],
        "extra": extra[:20],
        "changed": changed[:20],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--manifest", default=None)
    parser.add_argument("--target-dir", action="append", default=None,
                        help="destination skill root; repeat for multiple agent clients")
    parser.add_argument("--mode", choices=MODES, default="auto")
    parser.add_argument("--check", action="store_true", help="read-only SHA-256 drift check")
    parser.add_argument("--verify-manifest", action="store_true", help="validate manifest and sources only")
    parser.add_argument("--force", action="store_true", help="allow replacing unmanaged target directories")
    parser.add_argument("--only", default=None, help="comma-separated skill names to restrict to")
    args = parser.parse_args(argv)

    repo_root = Path(args.repo_root).expanduser().resolve()
    try:
        entries = load_manifest(
            repo_root, Path(args.manifest).expanduser().resolve() if args.manifest else None
        )
        if args.only:
            wanted = {name.strip() for name in args.only.split(",") if name.strip()}
            known = {e["name"] for e in entries}
            unknown = sorted(wanted - known)
            if unknown:
                raise ValueError("unknown skill names in --only: %s" % ", ".join(unknown))
            entries = [e for e in entries if e["name"] in wanted]
    except ValueError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2

    if args.verify_manifest or (not args.check and not args.target_dir):
        if not args.verify_manifest:
            print("ERROR: --target-dir is required unless --verify-manifest is used", file=sys.stderr)
            return 2
        print(json.dumps({"status": "PASS", "verified_sources": len(entries)}, ensure_ascii=False))
        return 0

    targets = [Path(p).expanduser().resolve() for p in (args.target_dir or [])]
    report: Dict[str, object] = {
        "mode": "check" if args.check else "apply",
        "target_dirs": [str(t) for t in targets],
        "results": {},
        "issues": [],
    }
    has_issues = False
    for target_dir in targets:
        per_target = []
        for entry in entries:
            try:
                res = check_entry(repo_root, entry, target_dir) if args.check else apply_entry(
                    repo_root, entry, target_dir, mode=args.mode, force=args.force
                )
            except (OSError, ValueError, PermissionError) as exc:
                res = {"name": entry["name"], "clean": False, "issues": [str(exc)]}
            else:
                if not args.check:
                    res["clean"] = True
            if not res.get("clean"):
                has_issues = True
            per_target.append(res)
        report["results"][str(target_dir)] = per_target  # type: ignore[index]

    report["status"] = "FAIL" if has_issues else "PASS"
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 1 if has_issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
