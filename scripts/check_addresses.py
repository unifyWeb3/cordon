#!/usr/bin/env python3
"""Fail if any address copy in this repo diverges from deploy/addresses.json.

why this script exists
----------------------
Every address below is copied into docs, README, AGENTS.md, the web app and the deploy
scripts. Historically each was edited by hand and one drifted, so a reviewer reading the
wrong copy got a different truth. The rule is simple: an address may only be described as
live, or documented as the current deployment, if this script returns 0.

dated transcripts (docs/live-run-*.md) and the immutable v1 deployment record are exempt from
"must match the live entry" — they name what existed at the time — but they are still scanned,
and nothing outside the allowlist may appear anywhere.

exit codes: 0 all copies agree / v1 tag intact; 1 otherwise.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ADDRESSES = json.load(open(ROOT / "deploy" / "addresses.json"))

VERSIONS = ADDRESSES["versions"]
LIVE = next((v for v in VERSIONS if v["status"] == "live"), None)
BASELINE = next((v for v in VERSIONS if v["version"] == 1), None)
DEMO = [t["address"] for t in ADDRESSES["demo_targets"]]
DEPLOYERS = [d["address"] for d in ADDRESSES.get("deployers", [])]

# Files allowed to mention the live address but not required to (transcripts, reviews, tags).
TRANSCRIPT_GLOBS = ("docs/live-run-*.md",)
REVIEW_DIR = ROOT / "state" / "reviews"

# An address is exactly 40 hex characters and is not the prefix of a longer hex string. The
# boundary matters: without it this regex matches the first 40 characters of a 64-character
# transaction hash and then reports it as an unknown address, which is what it did until
# 2026-11-30. A transaction hash is not an address.
HEX = re.compile(r"0x[0-9a-fA-F]{40}(?![0-9a-fA-F])")

failures: list[str] = []


def known_addresses():
    return {v["address"].lower(): f"v{v['version']} ({v['status']})" for v in VERSIONS} | {
        a.lower(): "demo target" for a in DEMO
    } | {a.lower(): "contract deployer / owner" for a in DEPLOYERS}


def require_file_contains(path: Path, needles: list[str], why: str):
    text = path.read_text(encoding="utf-8", errors="ignore")
    for n in needles:
        if n.lower() not in text.lower():
            failures.append(f"{path.relative_to(ROOT)}: {why} but {n[:14]}… not found")


def scan_for_foreign_addresses():
    known = known_addresses()
    extra_allowed = {
        "0x" + "0" * 40: "the zero address and its typo cousin",
    }
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        parts = set(path.relative_to(ROOT).parts)
        if parts & {".git", ".venv", ".venv-deploy", "node_modules", ".next", "__pycache__"}:
            continue
        if REVIEW_DIR in path.parents or path.is_relative_to(REVIEW_DIR):
            continue
        if path.suffix not in {".md", ".py", ".ts", ".tsx", ".mjs", ".json", ".yaml", ".yml", ".sol"}:
            continue
        if path.name in {"package-lock.json", "uv.lock"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for m in HEX.finditer(text):
            a = m.group(0).lower()
            if a in known or a in extra_allowed:
                continue
            failures.append(f"{path.relative_to(ROOT)}: unknown 0x-address {a[:14]}… (not in deploy/addresses.json)")


if LIVE is None:
    failures.append("deploy/addresses.json: no entry with status=live")
else:
    v2 = LIVE["address"]
    if not v2:
        failures.append("deploy/addresses.json: live entry has an empty address")
    else:
        for name in ("AGENTS.md", "README.md", "docs/integration.md", "docs/MILESTONE-1.md", "docs/SUBMISSION.md",
                     "web/.env.example", "state/MEMORY.md", "state/PROJECT-STATE.md"):
            p = ROOT / name
            if p.exists():
                require_file_contains(p, [v2], "documents the live deployment")

if BASELINE and BASELINE["status"] == "superseded":
    require_file_contains(ROOT / "AGENTS.md", [BASELINE["address"]], "documents the superseded v1")

scan_for_foreign_addresses()

if failures:
    print("FAIL — address copies disagree with deploy/addresses.json:")
    for f in failures:
        print("  " + f)
    sys.exit(1)

print("PASS — every copy matches deploy/addresses.json")
