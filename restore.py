#!/usr/bin/env python3
"""Restore OpenBot agent profiles and local skills, with pinned external references."""
import argparse
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path


def dir_sha256(path: str) -> str:
    h = hashlib.sha256()
    files = []
    for root, dirs, fnames in os.walk(path):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for fn in sorted(fnames):
            if fn.endswith(".pyc"):
                continue
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, path).replace(os.sep, "/")
            files.append((rel, full))
    files.sort(key=lambda x: x[0])
    for rel, full in files:
        h.update(rel.encode("utf-8") + b"\0")
        with open(full, "rb") as f:
            data = f.read()
        h.update(str(len(data)).encode("ascii") + b"\0")
        h.update(data + b"\0")
    return h.hexdigest()


def fetch_pinned_git(repo: str, commit: str, dst: str) -> int:
    if shutil.which("git") is None:
        print("ERROR: 'git' is required to fetch external dependency.", file=sys.stderr)
        return 1
    os.makedirs(dst, exist_ok=True)
    steps = [
        ["git", "-C", dst, "init", "-q"],
        ["git", "-C", dst, "remote", "add", "origin", repo],
        ["git", "-C", dst, "fetch", "-q", "--depth", "1", "origin", commit],
    ]
    for cmd in steps:
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            # Fallback to full shallowless clone if remote forbids SHA fetch
            shutil.rmtree(dst, ignore_errors=True)
            r2 = subprocess.run(["git", "clone", "-q", repo, dst], capture_output=True, text=True)
            if r2.returncode != 0:
                print(f"ERROR: failed to clone {repo}: {r2.stderr.strip()}", file=sys.stderr)
                return 1
            break
    target_ref = commit if os.path.exists(os.path.join(dst, ".git", "FETCH_HEAD")) else commit
    r = subprocess.run(["git", "-C", dst, "checkout", "-q", target_ref], capture_output=True, text=True)
    if r.returncode != 0:
        print(f"ERROR: failed to checkout {commit}: {r.stderr.strip()}", file=sys.stderr)
        return 1
    head = subprocess.check_output(["git", "-C", dst, "rev-parse", "HEAD"], text=True).strip()
    if head != commit:
        print(f"ERROR: commit mismatch for {repo}: got {head}, expected {commit}", file=sys.stderr)
        return 1
    shutil.rmtree(os.path.join(dst, ".git"), ignore_errors=True)
    return 0


def restore_bot(
    bundle_dir: str,
    manifest: dict,
    slug: str,
    dest: str,
    verify: bool,
    ext_used: dict,
) -> int:
    bots = manifest.get("bots", {})
    if slug not in bots:
        print(f"ERROR: unknown bot slug '{slug}'. Available: {', '.join(sorted(bots))}", file=sys.stderr)
        return 1
    info = bots[slug]
    target_skills_dir = os.path.join(dest, slug, ".agents", "skills")
    os.makedirs(target_skills_dir, exist_ok=True)
    shutil.copytree(os.path.join(bundle_dir, "agents", slug), os.path.join(dest, slug), dirs_exist_ok=True)
    store_dir = os.path.join(bundle_dir, "skills_store")
    restored = 0
    external_count = 0
    for sk in info.get("skills", []):
        if sk.get("source") == "external" or not sk.get("store_key"):
            ref = sk.get("external_ref", "unknown")
            ext_used.setdefault(ref, []).append(f"{slug}/{sk['name']}")
            external_count += 1
            continue
        src = os.path.join(store_dir, sk["store_key"])
        if not os.path.isdir(src):
            print(f"ERROR: missing store entry {src} for {slug}/{sk['name']}", file=sys.stderr)
            return 1
        base = target_skills_dir if sk["enabled"] else os.path.join(dest, slug, ".openbot", "skills-disabled")
        dst = os.path.join(base, sk["name"])
        shutil.copytree(src, dst)
        if verify:
            actual = dir_sha256(dst)
            if actual != sk["sha256"]:
                print(f"ERROR: hash mismatch for {slug}/{sk['name']}: {actual} != {sk['sha256']}", file=sys.stderr)
                return 1
        restored += 1
    msg = f"Restored {restored} local skills for '{slug}' -> {target_skills_dir}"
    if external_count:
        msg += f" ({external_count} external ref(s) recorded)"
    print(msg)
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Restore OpenBot agent skills from portable bundle.")
    grp = p.add_mutually_exclusive_group(required=True)
    grp.add_argument("--bot", help="Restore a single bot by slug.")
    grp.add_argument("--all", action="store_true", help="Restore all bots in manifest.")
    p.add_argument("--dest", required=True, help="Target clean directory.")
    p.add_argument("--with-muse-xkit", action="store_true", help="Fetch pinned muse-xkit runtime into <dest>/muse-xkit.")
    p.add_argument("--muse-xkit-dir", help="Optional local path to an existing muse-xkit checkout (offline mode).")
    p.add_argument("--verify", action="store_true", help="Verify SHA-256 hash of each restored local skill directory.")
    args = p.parse_args()

    bundle_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(bundle_dir, "manifest.json"), "r", encoding="utf-8") as f:
        manifest = json.load(f)

    ext_file = manifest.get("external_deps_file", "external.json")
    ext_path = os.path.join(bundle_dir, ext_file)
    ext_deps = {}
    if os.path.isfile(ext_path):
        with open(ext_path, "r", encoding="utf-8") as f:
            ext_deps = json.load(f).get("dependencies", {})

    os.makedirs(args.dest, exist_ok=False)
    slugs = sorted(manifest.get("bots", {})) if args.all else [args.bot]
    ext_used: dict = {}
    for slug in slugs:
        rc = restore_bot(bundle_dir, manifest, slug, args.dest, args.verify, ext_used)
        if rc != 0:
            return rc

    if args.with_muse_xkit:
        xdst = os.path.join(args.dest, "muse-xkit")
        if args.muse_xkit_dir:
            if not os.path.isdir(args.muse_xkit_dir):
                print(f"ERROR: --muse-xkit-dir not found: {args.muse_xkit_dir}", file=sys.stderr)
                return 1
            shutil.copytree(args.muse_xkit_dir, xdst, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            print(f"Copied local muse-xkit -> {xdst}")
        elif os.path.isdir(os.path.join(bundle_dir, "muse-xkit")):
            shutil.copytree(os.path.join(bundle_dir, "muse-xkit"), xdst)
            print(f"Copied bundled muse-xkit -> {xdst}")
        else:
            mx = ext_deps.get("muse-xkit")
            if not mx:
                print("ERROR: missing 'muse-xkit' entry in external.json", file=sys.stderr)
                return 1
            rc = fetch_pinned_git(mx["repo"], mx["commit"], xdst)
            if rc != 0:
                return rc
            print(f"Fetched pinned muse-xkit ({mx['commit'][:12]}) -> {xdst}")

    for file in Path(args.dest).rglob("*"):
        if file.is_file() and file.read_bytes().startswith(b"#!"):
            file.chmod(file.stat().st_mode | 0o100)
        if file.name == "avis" and args.with_muse_xkit:
            runtime = shlex.quote(str(Path(args.dest).resolve() / "muse-xkit" / "scripts" / "xkit.py"))
            file.write_text(file.read_text(encoding="utf-8").replace("/opt/muse-xkit/scripts/xkit.py", runtime), encoding="utf-8")

    if ext_used:
        print("\nExternal skills not vendored in this repo (install separately):")
        for ref, items in sorted(ext_used.items()):
            meta = ext_deps.get(ref, {})
            url = meta.get("url", "unknown")
            commit = meta.get("commit", "")
            pin = f" @ {commit[:12]}" if commit else ""
            print(f"  - {ref} ({len(items)} skills){pin}: {url}")
            if meta.get("notes"):
                print(f"    {meta['notes']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
