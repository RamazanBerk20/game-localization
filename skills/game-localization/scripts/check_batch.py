#!/usr/bin/env python3
"""Read-only checks for the portable game localization batch format."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate field {key!r}")
        result[key] = value
    return result


def invalid_number(value):
    raise ValueError(f"invalid JSON number {value}")


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def read_rows(path):
    records = {}
    with path.open(encoding="utf-8-sig") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line, object_pairs_hook=unique_object,
                                 parse_constant=invalid_number)
                if not isinstance(row, dict) or not nonblank(row.get("id")):
                    raise ValueError("expected an object with a nonblank string id")
                json.dumps(row, ensure_ascii=False).encode("utf-8")
                if row["id"] in records:
                    raise ValueError(f"duplicate id {row['id']!r}")
                records[row["id"]] = row
            except ValueError as error:
                raise ValueError(f"{path}:{number}: {error}") from error
    return records


def occurrences(value, tokens):
    """Reject overlapping literal matches instead of guessing token boundaries."""
    spans = []
    for token in tokens:
        start = value.find(token)
        while start != -1:
            spans.append((start, token))
            start = value.find(token, start + 1)
    spans.sort()
    end = 0
    for start, token in spans:
        if start < end:
            raise ValueError("overlapping protected literals, use a native parser")
        end = start + len(token)
    return [token for _, token in spans]


def source_constraints(row):
    locked = row.get("locked")
    movable = row.get("movable", [])
    if not isinstance(locked, list) or not isinstance(movable, list):
        raise ValueError("expected locked array and optional movable array")
    tokens = locked + movable
    if any(not isinstance(t, str) or not t for t in tokens):
        raise ValueError("protected literals must be nonempty strings")
    if len(set(tokens)) != len(tokens):
        raise ValueError("declare each protected literal once")
    limit = row.get("max_utf8_bytes")
    if "max_utf8_bytes" in row and (type(limit) is not int or limit < 1):
        raise ValueError("invalid max_utf8_bytes")
    original = occurrences(row["source"], tokens)
    absent = set(tokens) - set(original)
    if absent:
        raise ValueError(f"declared literals absent from source {sorted(absent)!r}")
    return locked, tokens, original, limit


def check_translation(row, output):
    locked, tokens, original, limit = source_constraints(row)
    if output is None:
        raise ValueError("missing translation")
    if set(output) - {"id", "target", "note"}:
        raise ValueError("unexpected fields in translation")
    if not isinstance(output.get("note", ""), str):
        raise ValueError("note must be a string")
    target = output.get("target")
    if not nonblank(target):
        raise ValueError("empty or invalid translation")
    translated = occurrences(target, tokens)
    before, after = Counter(original), Counter(translated)
    if before != after:
        raise ValueError(f"literal mismatch, missing {dict(before-after)!r}, extra {dict(after-before)!r}")
    if [t for t in original if t in locked] != [t for t in translated if t in locked]:
        raise ValueError("locked literal order changed")
    size = len(target.encode("utf-8"))
    if limit and size > limit:
        raise ValueError(f"{size} UTF-8 bytes exceeds limit of {limit}")


def validate_row(row):
    if row.get("action") not in ("translate", "keep", "hold"):
        raise ValueError("invalid action")
    if not isinstance(row.get("source"), str) or not nonblank(row.get("context")):
        raise ValueError("expected string source and nonblank context")


def check_batch(manifest, targets):
    if not manifest:
        yield "empty manifest"
    for key in sorted(targets.keys() - manifest.keys()):
        yield f"{key!r}: unknown target ID"
    for key, row in manifest.items():
        try:
            validate_row(row)
            action = row["action"]
            if action == "translate":
                check_translation(row, targets.get(key))
            elif key in targets:
                raise ValueError(f"target forbidden for {action} ID")
        except ValueError as error:
            yield f"{key!r}: {error}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("targets", type=Path)
    args = parser.parse_args()
    try:
        manifest, targets = read_rows(args.manifest), read_rows(args.targets)
    except OSError as error:
        print(error, file=sys.stderr)
        return 2
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    errors = list(check_batch(manifest, targets))
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    counts = Counter(row["action"] for row in manifest.values())
    print(f"Declared checks passed. Translated {counts['translate']}, "
          f"kept {counts['keep']}, held {counts['hold']}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
