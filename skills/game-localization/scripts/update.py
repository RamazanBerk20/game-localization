#!/usr/bin/env python3
"""Plan and merge an incremental localization from two full game exports."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from check_batch import (check_batch, check_translation, read_rows,
                         source_constraints, validate_row)


def require_valid(manifest, targets):
    errors = list(check_batch(manifest, targets))
    if errors:
        raise ValueError("\n".join(errors))


def compare(old, approved, current):
    require_valid(old, approved)
    if not current:
        raise ValueError("empty current manifest, verify extraction")
    for field in ("project", "source_locale", "target_locale", "locale"):
        labels = {row[field] for rows in (old, current) for row in rows.values()
                  if isinstance(row.get(field), str) and row[field]}
        if len(labels) > 1:
            raise ValueError(f"inconsistent {field}: {sorted(labels)}")

    groups = {name: [] for name in
              ("new", "changed", "review", "reused", "keep", "hold", "removed")}
    for key, row in current.items():
        try:
            validate_row(row)
            if row["action"] == "translate":
                source_constraints(row)
        except ValueError as error:
            raise ValueError(f"{key!r}: {error}") from error
        if row["action"] != "translate":
            group = row["action"]
        elif key not in approved:
            group = "new"
        elif row["source"] != old[key]["source"]:
            group = "changed"
        elif requires_review(old[key], row, approved[key]):
            group = "review"
        else:
            group = "reused"
        groups[group].append(key)
    groups["removed"] = [key for key in old if key not in current]
    return groups


def requires_review(previous, row, target):
    # Exclude locations, build numbers and file metadata from semantic identity.
    fields = ("context", "speaker", "listener", "branch", "condition", "intent",
              "timing", "max_utf8_bytes", "review_key")
    if any(previous.get(k) != row.get(k) for k in fields):
        return True
    for k in ("locked", "movable"):
        if set(previous.get(k, [])) != set(row.get(k, [])):
            return True
    try:
        check_translation(row, target)
    except ValueError:
        return True
    return False


def write_rows(path, rows):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False), file=stream)


def fingerprint(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1048576), b""):
            digest.update(chunk)
    return digest.hexdigest()


def collect(args):
    paths = {key: getattr(args, key) for key in ("previous", "approved", "current")}
    if args.glossary:
        paths["glossary"] = args.glossary
    stamps = {key: fingerprint(path) for key, path in paths.items()}
    old, approved, current = map(read_rows, (args.previous, args.approved, args.current))
    groups = compare(old, approved, current)
    if any(fingerprint(path) != stamps[key] for key, path in paths.items()):
        raise ValueError("input changed while reading, retry with stable snapshots")
    return {"inputs": stamps, "ids": groups}, old, approved, current


def plan(folder, state, old, approved, current):
    folder.mkdir(parents=True, exist_ok=False)
    groups = state["ids"]
    queue = set(groups["new"] + groups["changed"])
    write_rows(folder / "translate.jsonl", (r for k, r in current.items() if k in queue))
    write_rows(folder / "review.jsonl", (current[k] for k in groups["review"]))
    write_rows(folder / "history.jsonl",
               ({"id": k, "previous": old[k], "approved": approved[k]}
                for k in groups["changed"] + groups["review"]))
    state["batches"] = {name: fingerprint(folder / name) for name in
                        ("translate.jsonl", "review.jsonl", "history.jsonl")}
    (folder / "plan.json").write_text(json.dumps(state, ensure_ascii=False, indent=2)
                                      + "\n", encoding="utf-8")


def responses(folder, filename, keys):
    path = folder / filename
    rows = read_rows(path) if keys or path.exists() else {}
    missing = set(keys) - rows.keys()
    extra = rows.keys() - set(keys)
    if missing or extra:
        raise ValueError(f"{filename}: missing {sorted(missing)}, unexpected {sorted(extra)}")
    return rows


def merge(folder, state, approved, current):
    saved = json.loads((folder / "plan.json").read_text(encoding="utf-8"))
    state["batches"] = {name: fingerprint(folder / name) for name in
                        ("translate.jsonl", "review.jsonl", "history.jsonl")}
    if saved != state:
        raise ValueError("stale plan or modified input, prepare a fresh plan")
    groups = state["ids"]
    targets = {k: approved[k] for k in groups["reused"]}
    targets.update(responses(folder, "translations.jsonl", groups["new"] + groups["changed"]))
    targets.update(responses(folder, "decisions.jsonl", groups["review"]))
    require_valid(current, targets)
    write_rows(folder / "merged.jsonl", (targets[k] for k in current if k in targets))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "merge"))
    parser.add_argument("previous", type=Path, help="previous full source JSONL")
    parser.add_argument("approved", type=Path, help="approved targets for previous source")
    parser.add_argument("current", type=Path, help="current full source JSONL")
    parser.add_argument("folder", type=Path, help="new plan folder, reused for merge")
    parser.add_argument("--glossary", type=Path, help="pin the approved glossary snapshot")
    args = parser.parse_args()
    try:
        state, old, approved, current = collect(args)
        if args.command == "plan":
            plan(args.folder, state, old, approved, current)
        else:
            merge(args.folder, state, approved, current)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    print(" ".join(f"{k}={len(v)}" for k, v in state["ids"].items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
