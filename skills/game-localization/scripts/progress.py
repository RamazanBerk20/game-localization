#!/usr/bin/env python3
"""Durable per-string translation and review checkpoints (Python 3.9+)."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile

sys.dont_write_bytecode = True
from check_batch import (check_translation, invalid_number, nonblank, read_rows,
                         source_constraints, unique_object, validate_row)
from update import fingerprint, requires_review


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True)


def connect(path):
    # Opening a misspelled checkpoint must never create a new empty job.
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True, timeout=15)
    db.execute("PRAGMA synchronous=FULL")
    db.row_factory = sqlite3.Row
    return db


def metadata(db):
    record = db.execute("SELECT info FROM job").fetchone()
    if not record:
        raise ValueError("incomplete job metadata, recover a saved checkpoint")
    return json.loads(record[0])


def prior_results(args, info):
    if not args.carry:
        return {}
    with closing(connect(args.carry)) as old:
        prior = metadata(old)
        for field in ("project", "locale"):
            if info[field] != prior[field]:
                raise ValueError(f"cannot transfer a different {field}")
        changed_terms = info.get("terms_hash") != prior.get("terms_hash")
        saved = {}
        for record in old.execute("SELECT * FROM units WHERE draft IS NOT NULL"):
            saved[record["id"]] = (record, changed_terms)
        return saved


def transfer(row, prior):
    if not prior or row["action"] != "translate":
        return None, None
    old, changed_terms = prior
    source = json.loads(old["source"])
    if source["source"] != row["source"]:
        return None, None
    best = old["approved"] or old["draft"]
    # Even a previous approval may need another review, never a blind rewrite.
    if changed_terms or requires_review(source, row, json.loads(best)):
        return best, None
    return old["draft"], old["approved"]


def init(args):
    if not nonblank(args.project) or not nonblank(args.locale):
        raise ValueError("project and locale must be nonblank")
    info = {"project": args.project, "locale": args.locale}
    for label, path in (("manifest", args.manifest), ("terms", args.glossary)):
        if path:
            info[label] = os.path.relpath(path.resolve(), args.db.resolve().parent)
            info[label + "_hash"] = fingerprint(path)
    rows = read_rows(args.manifest)
    if not rows or fingerprint(args.manifest) != info["manifest_hash"]:
        raise ValueError("empty or unstable manifest")
    saved = prior_results(args, info)
    for key, row in rows.items():
        validate_row(row)
        if row.get("target_locale", args.locale) != args.locale:
            raise ValueError(f"{key!r}: target locale mismatch")
        if row["action"] == "translate":
            source_constraints(row)
    args.db.touch(exist_ok=False)
    with closing(connect(args.db)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE job(info TEXT NOT NULL)")
        db.execute("INSERT INTO job VALUES (?)", (encode(info),))
        db.execute("""CREATE TABLE units(
            id TEXT PRIMARY KEY, source TEXT NOT NULL, action TEXT NOT NULL,
            draft TEXT, approved TEXT, owner TEXT)""")
        for key, row in rows.items():
            draft, approved = transfer(row, saved.get(key))
            db.execute("INSERT INTO units VALUES (?, ?, ?, ?, ?, NULL)",
                       (key, encode(row), row["action"], draft, approved))
        status(db)


def verify_inputs(path, info):
    for label in ("manifest", "terms"):
        if label in info and fingerprint(path.resolve().parent / info[label]) != info[label + "_hash"]:
            raise ValueError(f"{label} changed, reconcile inputs and use init --carry")


def status(db):
    counts = dict(db.execute("""SELECT CASE
        WHEN action != 'translate' THEN action
        WHEN approved IS NOT NULL THEN 'approved'
        WHEN draft IS NOT NULL THEN 'review'
        ELSE 'pending' END AS stage, count(*) FROM units GROUP BY stage"""))
    info = metadata(db)
    for stage in ("pending", "review", "approved", "hold", "keep"):
        counts.setdefault(stage, 0)
    counts["claims"] = dict(db.execute(
        "SELECT owner, count(*) FROM units WHERE owner IS NOT NULL GROUP BY owner"))
    print(encode({"project": info["project"], "locale": info["locale"], **counts}))


def queue(db, args):
    if args.limit is not None and args.limit < 1:
        raise ValueError("limit must be positive")
    if args.claim is not None and not nonblank(args.claim):
        raise ValueError("empty claim")
    with db:
        db.execute("BEGIN IMMEDIATE")
        if args.claim and db.execute("SELECT 1 FROM units WHERE owner=?", (args.claim,)).fetchone():
            raise ValueError("claim is already active, inspect status before retrying")
        rows = db.execute("""SELECT * FROM units WHERE action='translate'
            AND approved IS NULL AND owner IS NULL AND (draft IS NULL)=?
            ORDER BY rowid LIMIT ?""", (args.command == "resume", args.limit or -1)).fetchall()
        if args.claim:
            db.executemany("UPDATE units SET owner=? WHERE id=?",
                           ((args.claim, r["id"]) for r in rows))
    for record in rows:
        item = json.loads(record["source"])
        if args.command == "review":
            item = {"source_record": item, "draft": json.loads(record["draft"])}
        print(encode(item))


def checkpoint(db, result, approve, claim):
    if not isinstance(result, dict) or not nonblank(result.get("id")):
        raise ValueError("expected target object with a nonblank ID")
    key = result["id"]
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM units WHERE id=?", (key,)).fetchone()
        if not row or row["action"] != "translate":
            raise ValueError(f"{key!r}: unknown or protected ID")
        check_translation(json.loads(row["source"]), result)
        data = encode(result)
        existing = row["approved" if approve else "draft"]
        if existing == data:
            return
        if existing is not None:
            raise ValueError(f"{key!r}: conflicting saved result")
        if row["owner"] != claim:
            raise ValueError(f"{key!r}: wrong or expired claim")
        if approve and row["draft"] is None:
            raise ValueError(f"{key!r}: save a draft before approval")
        sql = ("UPDATE units SET approved=?, owner=NULL WHERE id=?" if approve else
               "UPDATE units SET draft=?, owner=NULL WHERE id=?")
        db.execute(sql, (data, key))


def ingest(db, args):
    errors = 0
    stream = args.file.open("rb") if args.file else sys.stdin.buffer
    try:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                target = json.loads(line.decode("utf-8-sig"), object_pairs_hook=unique_object,
                                    parse_constant=invalid_number)
                checkpoint(db, target, args.command == "approve", args.claim)
            except ValueError as error:
                print(f"line {number}: {error}", file=sys.stderr)
                errors += 1
    finally:
        if args.file:
            stream.close()
    status(db)
    if errors:
        raise ValueError(f"{errors} rejected line(s), valid results remain saved")


def export(db, output):
    if db.execute("""SELECT 1 FROM units WHERE action='translate'
                      AND approved IS NULL LIMIT 1""").fetchone():
        raise ValueError("unfinished translations or reviews, check status")
    temp = tempfile.NamedTemporaryFile(dir=output.parent, mode="w", encoding="utf-8",
                                       newline="\n", delete=False)
    name = Path(temp.name)
    try:
        with temp as stream:
            for row in db.execute("SELECT * FROM units WHERE approved IS NOT NULL ORDER BY rowid"):
                check_translation(json.loads(row["source"]), json.loads(row["approved"]))
                print(row["approved"], file=stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(name, output)  # Publish only a complete file, never replace a prior export.
    finally:
        name.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("init", "status", "resume", "review", "save", "approve", "release", "export"):
        sub = commands.add_parser(command)
        sub.add_argument("db", type=Path)
        if command == "init":
            sub.add_argument("manifest", type=Path)
            sub.add_argument("--project", required=True)
            sub.add_argument("--locale", required=True)
            sub.add_argument("--glossary", type=Path)
            sub.add_argument("--carry", type=Path)
        if command in ("resume", "review", "save", "approve"):
            sub.add_argument("--claim", help="unique work assignment tag")
        if command in ("resume", "review"):
            sub.add_argument("--limit", type=int)
        if command in ("save", "approve"):
            sub.add_argument("file", type=Path, nargs="?", help="target JSONL, defaults to stdin")
        if command == "release":
            sub.add_argument("tag")
        if command == "export":
            sub.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "init":
            init(args)
            return 0
        with closing(connect(args.db)) as db:
            if args.command == "status":
                status(db)
                return 0
            verify_inputs(args.db, metadata(db))
            if args.command in ("resume", "review"):
                queue(db, args)
            elif args.command in ("save", "approve"):
                ingest(db, args)
            elif args.command == "release":
                with db:
                    db.execute("UPDATE units SET owner=NULL WHERE owner=?", (args.tag,))
                status(db)
            else:
                export(db, args.output)
    except (OSError, sqlite3.Error, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
