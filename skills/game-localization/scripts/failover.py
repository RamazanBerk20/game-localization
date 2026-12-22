#!/usr/bin/env python3
"""Run a checkpoint claim through a trusted host adapter, falling back on confirmed quota exhaustion."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from uuid import uuid4

sys.dont_write_bytecode = True
from check_batch import invalid_number, nonblank, unique_object
from progress import checkpoint, connect, encode, metadata, verify_inputs
from update import fingerprint


def decode(text):
    return json.loads(text, object_pairs_hook=unique_object, parse_constant=invalid_number)


def settings(args, info):
    policy = decode(args.policy.read_text(encoding="utf-8-sig"))
    brief = decode(args.brief.read_text(encoding="utf-8-sig"))
    if not isinstance(policy, dict) or any(policy.get(k) != info[k] for k in ("project", "locale")):
        raise ValueError("policy must match checkpoint project and locale")
    if policy.get("role") not in ("translate", "review"):
        raise ValueError("expected translate or review role")
    if not isinstance(brief, dict) or not all(nonblank(brief.get(k)) for k in ("style", "context", "terms")):
        raise ValueError("brief needs style, context and terms strings")
    required = brief.get("required", {})
    if not isinstance(required, dict) or any(
            not isinstance(terms, list) or not all(nonblank(t) for t in terms)
            for terms in required.values()):
        raise ValueError("required must map IDs to lists of exact literals")
    agents = policy.get("approved_agents")
    if not isinstance(agents, list):
        raise ValueError("expected approved_agents list")
    names, pools = set(), {}
    for agent in agents:
        if (not isinstance(agent, dict) or not nonblank(agent.get("id"))
                or agent["id"] in names or agent.get("kind") not in ("cloud", "local")):
            raise ValueError("expected distinct agent IDs and cloud or local kind")
        names.add(agent["id"])
        if agent["kind"] == "cloud":
            if not all(nonblank(agent.get(k)) for k in ("pool", "window")):
                raise ValueError("cloud agents need quota pool and verified window")
            if pools.setdefault(agent["pool"], agent["window"]) != agent["window"]:
                raise ValueError("conflicting windows for one quota pool")
    first = policy.get("prefer", "cloud")
    if first not in ("cloud", "local"):
        raise ValueError("prefer must be cloud or local")
    return policy["role"], sorted(agents, key=lambda a: a["kind"] != first), brief


def prepare(db):
    db.execute("""CREATE TABLE IF NOT EXISTS routes(
        attempt TEXT PRIMARY KEY, claim TEXT, role TEXT, agent TEXT,
        pool TEXT, window TEXT, brief TEXT, state TEXT, ids TEXT,
        started TEXT DEFAULT CURRENT_TIMESTAMP)""")
    db.execute("CREATE UNIQUE INDEX IF NOT EXISTS active_route ON routes(claim) WHERE state='running'")


def reserve(db, claim, role, agents, brief_hash):
    with db:
        db.execute("BEGIN IMMEDIATE")
        rows = db.execute("SELECT * FROM units WHERE owner=? ORDER BY rowid", (claim,)).fetchall()
        previous = db.execute("SELECT state FROM routes WHERE claim=? ORDER BY rowid DESC LIMIT 1",
                              (claim,)).fetchone()
        if not rows:
            if not previous or previous["state"] not in ("complete", "quota"):
                raise ValueError("no active assignment, inspect checkpoint status and claim tag")
            return "complete", None
        if any((r["draft"] is None) != (role == "translate") for r in rows):
            raise ValueError("claim and assigned role disagree")
        if db.execute("SELECT 1 FROM routes WHERE claim=? AND state='running'", (claim,)).fetchone():
            raise ValueError("active or interrupted request, reconcile before issuing a fresh claim")
        if db.execute("SELECT 1 FROM routes WHERE claim=? AND brief<>?", (claim, brief_hash)).fetchone():
            raise ValueError("handoff brief changed, reconcile before issuing a fresh claim")
        blocked = set(tuple(r) for r in db.execute(
            "SELECT pool, window FROM routes WHERE state='quota' AND pool IS NOT NULL"))
        agent = next((a for a in agents if a["kind"] == "local" or
                      (a["pool"], a["window"]) not in blocked), None)
        if agent is None:
            return "paused", None
        attempt = uuid4().hex
        pool = agent["pool"] if agent["kind"] == "cloud" else None
        db.execute("""INSERT INTO routes(attempt, claim, role, agent, pool, window, brief, state, ids)
                      VALUES (?,?,?,?,?,?,?,'running',?)""",
                   (attempt, claim, role, agent["id"], pool, agent.get("window"), brief_hash,
                    encode([r["id"] for r in rows])))
        return "running", (attempt, agent, rows, previous is not None)


def invoke(args, db, packet):
    """Commit complete replies while the adapter streams JSONL."""
    ids = {item["id"] for item in packet["items"]}
    with subprocess.Popen([str(args.adapter.resolve(strict=True))], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, encoding="utf-8") as worker:
        try:
            worker.stdin.write(encode(packet) + "\n")
            worker.stdin.close()
            for line in worker.stdout:
                if not line.strip():
                    continue
                result = decode(line)
                if not isinstance(result, dict) or not nonblank(result.get("id")) or result["id"] not in ids:
                    raise ValueError("unexpected or duplicate response ID")
                for term in packet["brief"].get("required", {}).get(result["id"], []):
                    if not isinstance(result.get("target"), str) or term not in result["target"]:
                        raise ValueError(f"{result['id']!r}: missing required literal")
                checkpoint(db, result, packet["role"] == "review", args.claim)
                ids.remove(result["id"])
            code = worker.wait()
        except BaseException:
            worker.kill()
            raise
    if code == 42:
        return "quota"
    if code == 43 and len(ids) == len(packet["items"]):
        return "unavailable"
    if code != 0 or ids:
        raise ValueError("incomplete or uncertain adapter result, reconcile before retrying")
    return "complete"


def run(args, db):
    if not nonblank(args.claim):
        raise ValueError("empty claim")
    info = metadata(db)
    brief_hash = fingerprint(args.brief)
    role, agents, brief = settings(args, info)
    prepare(db)
    while True:
        verify_inputs(args.db, info)
        if fingerprint(args.brief) != brief_hash:
            raise ValueError("handoff brief changed during dispatch")
        state, reservation = reserve(db, args.claim, role, agents, brief_hash)
        if state != "running":
            print(encode({"claim": args.claim, "state": state}))
            return 0 if state == "complete" else 2
        attempt, agent, rows, handoff = reservation
        agents.remove(agent)
        items = [json.loads(r["source"]) for r in rows]
        if role == "review":
            for item, row in zip(items, rows):
                item["draft"] = json.loads(row["draft"])
        packet = {"attempt": attempt, "claim": args.claim, "role": role, "handoff": handoff,
                  "project": info["project"], "locale": info["locale"], "agent": agent,
                  "terms_hash": info.get("terms_hash"), "brief": brief, "items": items}
        # An ambiguous failure leaves a running marker to prevent blind replays.
        outcome = invoke(args, db, packet)
        with db:
            db.execute("UPDATE routes SET state=? WHERE attempt=?", (outcome, attempt))
        print(encode({"claim": args.claim, "agent": agent["id"], "attempt": attempt,
                      "state": outcome}), file=sys.stderr, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("db", type=Path)
    parser.add_argument("claim")
    parser.add_argument("policy", type=Path)
    parser.add_argument("brief", type=Path)
    parser.add_argument("--adapter", required=True, type=Path,
                        help="trusted host executable accepting one JSON packet on stdin")
    args = parser.parse_args()
    try:
        with closing(connect(args.db)) as db:
            return run(args, db)
    except (OSError, ValueError, sqlite3.Error, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
