#!/usr/bin/env python3
"""Snapshot an official game resource directory and report changes since a baseline."""
import argparse
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from update import fingerprint


def inventory(root):
    files = {}
    pending = [root]
    while pending:
        for path in pending.pop().iterdir():
            if path.is_symlink():
                raise ValueError(f"link in resource directory, inspect separately: {path}")
            if path.is_dir():
                pending.append(path)
            elif path.is_file():
                before = path.stat()
                digest = fingerprint(path)
                after = path.stat()
                if (before.st_mtime_ns, before.st_size) != (after.st_mtime_ns, after.st_size):
                    raise ValueError(f"resource changed during scan: {path}")
                files[path.relative_to(root).as_posix()] = digest
            else:
                raise ValueError(f"unexpected resource type: {path}")
    if not files:
        raise ValueError("empty inventory, verify the resource directory")
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("resources", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--build", help="game build identifier, when known")
    parser.add_argument("--previous", type=Path, help="accepted inventory JSON")
    args = parser.parse_args()
    try:
        root = args.resources.resolve(strict=True)
        for path in (args.output, args.previous):
            if path and path.resolve().is_relative_to(root):
                raise ValueError("store inventories outside the resource directory")
        files = inventory(root)
        report = {"initial_files": len(files)}
        if args.previous:
            old = json.loads(args.previous.read_text(encoding="utf-8"))
            if not isinstance(old, dict) or not isinstance(old.get("files"), dict) or not old["files"]:
                raise ValueError("invalid previous inventory")
            prior = old["files"]
            report = {
                "build_changed": old.get("build") != args.build,
                "added": sorted(files.keys() - prior.keys()),
                "changed": sorted(k for k in files.keys() & prior.keys() if files[k] != prior[k]),
                "removed": sorted(prior.keys() - files.keys()),
            }
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump({"build": args.build, "files": files}, stream, indent=2, sort_keys=True)
        print(json.dumps(report, ensure_ascii=False, indent=2))
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
