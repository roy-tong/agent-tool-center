#!/usr/bin/env python3
"""Explicit, append-only personal design preference ledger."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

DECISION_SCHEMA = "product-ux-ui.preference-decision/1"
PROFILE_SCHEMA = "product-ux-ui.preference-profile/1"
DEFAULT_STORE = Path(__file__).resolve().parent.parent / "preferences" / "decisions.jsonl"
DEFAULTS = Path(__file__).resolve().parent.parent / "preferences" / "defaults.json"
KEY_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,63}$")


def norm(value):
    return " ".join(str(value or "").split()).strip()


def now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_defaults():
    data = json.loads(DEFAULTS.read_text(encoding="utf-8"))
    if data.get("schema") != "product-ux-ui.preference-defaults/1" or not isinstance(data.get("rules"), list):
        raise ValueError("invalid built-in preference defaults")
    return data["rules"]


def content_fingerprint(record):
    return json.dumps({
        "statement": record["statement"],
        "scenario": record["scenario"],
        "exceptions": record["exceptions"],
        "applies_to": record.get("applies_to", {}),
    }, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def validate_record(record, index="record"):
    if not isinstance(record, dict) or record.get("schema") != DECISION_SCHEMA:
        raise ValueError(index + ": expected " + DECISION_SCHEMA)
    if not isinstance(record.get("key"), str) or not KEY_RE.fullmatch(record["key"]):
        raise ValueError(index + ": key must be 2-64 lowercase letters, digits or hyphens")
    for field in ("statement", "scenario", "confirmed_by", "confirmed_at", "evidence"):
        if not norm(record.get(field)):
            raise ValueError(index + ": " + field + " is required")
    exceptions = record.get("exceptions")
    if not isinstance(exceptions, list) or not exceptions or not all(norm(item) for item in exceptions):
        raise ValueError(index + ": exceptions must be a non-empty array; record an explicit exception or boundary")
    if record.get("status") not in ("active", "retracted"):
        raise ValueError(index + ": invalid status")
    if not isinstance(record.get("revision"), int) or isinstance(record.get("revision"), bool) or record["revision"] < 1:
        raise ValueError(index + ": revision must be a positive integer")
    if record.get("applies_to") is not None and not isinstance(record["applies_to"], dict):
        raise ValueError(index + ": applies_to must be an object")
    try:
        datetime.fromisoformat(record["confirmed_at"].replace("Z", "+00:00"))
    except (ValueError, AttributeError) as exc:
        raise ValueError(index + ": confirmed_at must be ISO 8601") from exc
    return record


def read_decisions(path):
    store = Path(path)
    if not store.exists():
        return []
    records = []
    for line_number, line in enumerate(store.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError("invalid JSONL at line %d" % line_number) from exc
        records.append(validate_record(record, "line %d" % line_number))
    return records


def latest_by_key(records):
    latest = {}
    for record in records:
        latest[record["key"]] = record
    return latest


def profile(records, store):
    active = []
    retracted = []
    for key, current in latest_by_key(records).items():
        fingerprint = content_fingerprint(current)
        confirmations = sum(
            record["key"] == key and record["status"] == "active" and content_fingerprint(record) == fingerprint
            for record in records
        )
        item = dict(current)
        item["confirmation_count"] = confirmations
        if current["status"] == "active":
            active.append(item)
        else:
            retracted.append(item)
    active.sort(key=lambda item: item["key"])
    retracted.sort(key=lambda item: item["key"])
    return {
        "schema": PROFILE_SCHEMA,
        "store": str(store),
        "defaults": load_defaults(),
        "personal_preferences": active,
        "retracted": retracted,
        "counts": {"default": len(load_defaults()), "active": len(active), "retracted": len(retracted), "decisions": len(records)},
        "boundary": "Only explicitly confirmed decisions are stored. One-off observations are not promoted automatically; scenario and exceptions travel with each preference.",
    }


def write_decisions(path, records):
    store = Path(path)
    store.parent.mkdir(parents=True, exist_ok=True)
    payload = "".join(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n" for record in records)
    fd, temporary = tempfile.mkstemp(prefix=store.name + ".", dir=str(store.parent), text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, store)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def decision_from_args(args, status="active", revision=1):
    record = {
        "schema": DECISION_SCHEMA,
        "key": args.key,
        "statement": norm(args.statement),
        "scenario": norm(args.scenario),
        "exceptions": [norm(item) for item in args.exception],
        "applies_to": {
            "platform": norm(args.platform) or "any",
            "components": [norm(item) for item in args.component if norm(item)],
            "project": norm(args.project) or None,
        },
        "evidence": norm(args.evidence),
        "confirmed_by": norm(args.confirmed_by),
        "confirmed_at": norm(args.confirmed_at) or now_iso(),
        "status": status,
        "revision": revision,
    }
    return validate_record(record)


def add_decision_arguments(parser):
    parser.add_argument("--key", required=True, help="Stable lowercase preference key")
    parser.add_argument("--statement", required=True, help="Confirmed design decision")
    parser.add_argument("--scenario", required=True, help="Where this decision applies")
    parser.add_argument("--exception", action="append", required=True, help="Applicable exception or boundary; repeat as needed")
    parser.add_argument("--evidence", required=True, help="Reviewed artifact, diff or conversation reference")
    parser.add_argument("--confirmed-by", required=True, help="Person who explicitly confirmed the decision")
    parser.add_argument("--confirmed-at", help="ISO 8601 time; defaults to current UTC time")
    parser.add_argument("--platform", default="any")
    parser.add_argument("--component", action="append", default=[])
    parser.add_argument("--project")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="product_ui_audit.py preferences")
    sub = parser.add_subparsers(dest="command", required=True)

    def store_arg(command):
        command.add_argument("--store", default=str(DEFAULT_STORE), help="Preference JSONL store")

    list_p = sub.add_parser("list")
    store_arg(list_p)
    record_p = sub.add_parser("record")
    add_decision_arguments(record_p)
    store_arg(record_p)
    revise_p = sub.add_parser("revise")
    add_decision_arguments(revise_p)
    store_arg(revise_p)
    retract_p = sub.add_parser("retract")
    retract_p.add_argument("key")
    retract_p.add_argument("--reason", required=True)
    retract_p.add_argument("--confirmed-by", required=True)
    retract_p.add_argument("--confirmed-at")
    store_arg(retract_p)
    args = parser.parse_args(argv)

    try:
        records = read_decisions(args.store)
        if args.command == "list":
            result = profile(records, args.store)
        elif args.command in ("record", "revise"):
            latest = latest_by_key(records).get(args.key)
            decision = decision_from_args(args)
            if args.command == "record":
                if latest and latest["status"] == "active" and content_fingerprint(latest) != content_fingerprint(decision):
                    raise ValueError("preference key already has different content; use revise or choose a new key")
                decision["revision"] = latest["revision"] if latest else 1
            else:
                if not latest or latest["status"] != "active":
                    raise ValueError("cannot revise a missing or retracted preference")
                if content_fingerprint(latest) == content_fingerprint(decision):
                    raise ValueError("content is unchanged; use record to add a confirmation")
                decision["revision"] = latest["revision"] + 1
            validate_record(decision)
            records.append(decision)
            write_decisions(args.store, records)
            result = profile(records, args.store)
            result["recorded"] = decision
        else:
            latest = latest_by_key(records).get(args.key)
            if not latest or latest["status"] != "active":
                raise ValueError("cannot retract a missing or already retracted preference")
            if not norm(args.reason):
                raise ValueError("reason is required")
            decision = dict(latest)
            decision.update({
                "status": "retracted",
                "confirmed_by": norm(args.confirmed_by),
                "confirmed_at": norm(args.confirmed_at) or now_iso(),
                "retraction_reason": norm(args.reason),
            })
            validate_record(decision)
            records.append(decision)
            write_decisions(args.store, records)
            result = profile(records, args.store)
            result["recorded"] = decision
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print("design_preferences: " + str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
