#!/usr/bin/env python3
"""Refuses a table that the app could not use. Run by CI before anything is published.

  check_table.py                      check the table and its signature
  check_table.py --previous FILE      also compare with the table that is live now
"""
import argparse
import base64
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile

TABLE, SIG, KEY = "aa_protocol.json", "aa_protocol.json.sig", "public_key.pem"
GROUPS = {"control", "media", "sensor", "input", "navigation", "playback", "phone", "bluetooth",
          "notification", "carControl", "wifiProjection", "wifiBootstrap"}


def no_repeats(pairs):
    d = dict(pairs)
    if len(d) != len(pairs):
        raise ValueError("a name appears twice")
    return d


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=no_repeats)


def number(version):
    return [int(x) for x in re.split(r"[.-]", version)]


def content_errors(t):
    errors = []
    if t.get("schema") != 1:
        errors.append("schema must be 1")
    if not re.fullmatch(r"\d{4}\.\d{1,2}\.\d{1,2}-\d+", str(t.get("version"))):
        errors.append("version must look like 2026.12.11-1")
    try:
        datetime.date.fromisoformat(t.get("checkedOn", ""))
    except (TypeError, ValueError):
        errors.append("checkedOn must be a date")
    groups = t.get("groups", {})
    if set(groups) != GROUPS:
        errors.append(f"groups differ: {sorted(set(groups) ^ GROUPS)}")
    for g, ids in groups.items():
        seen = {}
        for name, i in ids.items():
            if not re.fullmatch(r"[A-Z][A-Z0-9_]*", name):
                errors.append(f"{g}: odd name {name!r}")
            if type(i) is not int or not 0 <= i <= 0xFFFF:
                errors.append(f"{g}.{name}: {i!r} is not an id")
            elif i in seen:
                errors.append(f"{g}: {name} and {seen[i]} share {i}")
            else:
                seen[i] = name
    for g, names in t.get("verified", {}).items():
        unknown = set(names) - set(groups.get(g, {}))
        if unknown:
            errors.append(f"verified lists unknown ids in {g}: {sorted(unknown)}")
    return errors


def compare(old, new):
    """Returns (errors, description of the changes)."""
    errors, notes = [], []
    for g, ids in old["groups"].items():
        for name, i in ids.items():
            now = new["groups"].get(g, {}).get(name)
            if now is None:
                errors.append(f"{g}.{name} was removed; installed apps need it")
            elif now != i:
                notes.append(f"changed: {g}.{name} {i} -> {now}")
    for g, ids in new["groups"].items():
        notes += [f"new: {g}.{n} = {i}" for n, i in ids.items() if n not in old["groups"].get(g, {})]
    if old != new and not number(new["version"]) > number(old["version"]):
        errors.append(f"version must go up from {old['version']}")
    return errors, notes


def signature_error():
    if not os.path.isfile(SIG):
        return "not signed yet"
    with open(SIG) as f, tempfile.NamedTemporaryFile() as der:
        try:
            der.write(base64.b64decode(f.read().strip(), validate=True))
        except ValueError:
            return "unreadable signature"
        der.flush()
        ok = subprocess.run(["openssl", "dgst", "-sha256", "-verify", KEY, "-signature", der.name, TABLE],
                            capture_output=True).returncode == 0
    return None if ok else "the signature does not belong to this table"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--previous")
    a = p.parse_args()
    try:
        table = load(TABLE)
        errors = content_errors(table)
    except (ValueError, OSError) as e:
        sys.exit(f"{TABLE}: {e}")
    notes = []
    if a.previous and not errors:
        more, notes = compare(load(a.previous), table)
        errors += more
    problem = signature_error()
    if problem:
        errors.append(problem)
    lines = [f"Table {table.get('version')}, Android Auto {table.get('androidAutoVersion')}"]
    lines += [f"- {n}" for n in notes] + [f"- ERROR: {e}" for e in errors]
    print("\n".join(lines))
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a") as f:
            f.write("\n".join(lines) + "\n")
    sys.exit(bool(errors))


if __name__ == "__main__":
    main()
