#!/usr/bin/env python3
"""Validate a review bundle or an immutable bb/tb evidence directory."""

import argparse
import re
import sys
from pathlib import Path

import check_correctness
import check_maintainability
from report_markdown import field
from report_source import ID_SUFFIX, REVIEW_ID, ReportPages, digest_reports

LENSES = ("correctness", "maintainability")
LEGACY = {"bugbot": "correctness", "thermobot": "maintainability"}
OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
GATES = ("Pass", "Pass with caveat", "Discuss", "Changes requested", "Block")


def capture_reports(path, paired):
    paths = (path, paired) if paired else (path,)
    return tuple(ReportPages.capture(root) for root in paths)


def evidence_digest(path, paired=None):
    """Pin every report card and ledger, including evidence outside the summary."""
    return digest_reports(*capture_reports(path, paired))


def required(text, key, *, prose=False):
    value = field(text, key, prose=prose)
    if not value or value.lower() in ("todo", "tbd", "unknown") or (not prose and value.startswith("[")):
        raise ValueError(f"Missing {key} in README.md")
    return value


def evidence(report, lens, *, legacy=False):
    if lens == "correctness":
        result = check_correctness.inspect_report(report, legacy=legacy)
    else:
        result = check_maintainability.inspect_report(report)
    if result.problems:
        raise ValueError(f"{report.root}\n" + "\n".join(result.problems))

    text = report.readme
    head = required(text, "Reviewed HEAD")
    baseline = required(text, "Resolved baseline") if lens == "correctness" else field(text, "Baseline")
    # Only these historical scopes define HEAD as the recorded commit, independent of today's checkout.
    if legacy and baseline == "HEAD" and result.mode in ("uncommitted changes", "staged diff") and OID.fullmatch(head):
        baseline = head
    return {
        "id": required(text, "Report ID"),
        "repo": report.repo,
        "mode": result.mode,
        "baseline": baseline,
        "head": head,
        "fingerprint": required(text, "Input fingerprint"),
        "findings": result.findings,
        "paths": result.paths,
        "gate": required(text, "Recommendation"),
        "incomplete": required(text, "Completion").startswith("Incomplete"),
    }


def combine(sources):
    first = sources[0]
    if len(sources) == 2:
        for key in ("repo", "mode", "baseline", "head", "fingerprint"):
            if not first[key] or first[key] != sources[1][key]:
                raise ValueError(f"Evidence directories disagree on {key}. Check each scope separately.")
        other = sources[1]
        if first["paths"] != other["paths"]:
            raise ValueError(
                "Evidence directories disagree on changed files. "
                f"Only in {first['id']}: {sorted(first['paths'] - other['paths'])}. "
                f"Only in {other['id']}: {sorted(other['paths'] - first['paths'])}."
            )
    return {
        "reports": [item["id"] for item in sources],
        "repo": first["repo"], "mode": first["mode"], "baseline": first["baseline"],
        "head": first["head"], "fingerprint": first["fingerprint"],
        "findings": {key: sev for item in sources for key, sev in item["findings"].items()},
        "incomplete": any(item["incomplete"] for item in sources),
        "gate": max((item["gate"] for item in sources), key=GATES.index),
    }


def parse_report(report, paired=None):
    text = report.readme
    kind = field(text, "Report type")
    if kind in LEGACY:
        sources = [evidence(report, LEGACY[kind], legacy=True)]
        if paired:
            other = field(paired.readme, "Report type")
            if other not in LEGACY or other == kind:
                raise ValueError("Pair one Bugbot and one Thermobot directory.")
            sources.append(evidence(paired, LEGACY[other], legacy=True))
            sources.sort(key=lambda x: x["id"])
        info = combine(sources)
        return dict(info, id="+".join(info["reports"]), goal="", original="", settlements="")
    if paired:
        raise ValueError("A review bundle already contains its own evidence.")

    identifier = required(text, "Review ID")
    if not re.fullmatch("cd" + ID_SUFFIX, identifier):
        raise ValueError("Expected Review ID cd-YYYYMMDD-<id>.")
    scope = required(text, "Lenses")
    lenses = list(LENSES) if scope == "joint" else [scope]
    if lenses != [name for name in LENSES if report.root / name in report.directories]:
        raise ValueError(f"Expected evidence directories for {scope}.")
    for name in lenses:
        if f"]({name}/README.md)" not in text:
            raise ValueError(f"Link {name}/README.md in the review index.")
    info = combine([evidence(report.child(name), name) for name in lenses])
    goal = required(text, "Goal", prose=True)
    original = required(text, "Original baseline")
    parent = required(text, "Parent review")
    settlements = required(text, "Inherited settlements", prose=True)
    if not info["repo"] or not info["mode"] or not info["baseline"]:
        raise ValueError("Evidence needs a repository root, scope and baseline.")
    if info["mode"] != "pasted code":
        if not re.fullmatch(r"sha256-[0-9a-f]{64}", info["fingerprint"]):
            raise ValueError("Use the full sha256- fingerprint from inspect.")
        for label, value in (("original", original), ("baseline", info["baseline"]), ("head", info["head"])):
            if not OID.fullmatch(value):
                raise ValueError(f"Pin {label} to a full Git object ID.")
    if info["mode"] == "repair delta" and parent.lower() == "none":
        raise ValueError("A repair delta requires a parent review and the original task baseline.")
    if parent.lower() != "none" and not REVIEW_ID.fullmatch(parent):
        raise ValueError("Parent review must be a review ID, a bb+tb pair or None.")
    if parent == identifier:
        raise ValueError("A review cannot be its own parent.")
    return dict(info, id=identifier, goal=goal, original=original, parent=parent, settlements=settlements)


def load_report(path, paired=None):
    """Return the detection verdict and source identities. Neither establishes repair success."""
    return parse_report(*capture_reports(path, paired))


def load_pinned_report(path, paired=None):
    """Validate and pin one capture, so the decision covers exactly the bytes inspected."""
    reports = capture_reports(path, paired)
    return parse_report(*reports), digest_reports(*reports)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--paired", type=Path, help="Companion legacy bb/tb directory")
    args = parser.parse_args()
    try:
        info = load_report(args.report, args.paired)
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1
    coverage = "Incomplete" if info["incomplete"] else "Complete within reviewed scope"
    count = len(info["findings"])
    label = "finding" if count == 1 else "findings"
    print(f"OK: {info['id']} | {count} {label} | {coverage} | Detection: {info['gate']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
