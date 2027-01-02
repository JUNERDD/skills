"""Replay prior decisions and their latest evidence. Never copy a verdict into a decision."""

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from report_source import REVIEW_ID
from review_verdict import EDITS, OPEN, REGRESSIONS, SETTLED, assessment, remaining_risks, require, text


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate field {key}.")
        result[key] = value
    return result


def read_json(source):
    if isinstance(source, Path):
        require(not source.is_symlink(), f"Expected a regular work record: {source}")
        data = source.read_text(encoding="utf-8")
    else:
        data = source.read()
    obj = json.loads(data, object_pairs_hook=unique_keys)
    require(isinstance(obj, dict), "Expected a JSON object.")
    return obj


def rounds(root, before=None):
    require(not root.is_symlink(), f"Expected a local work directory: {root}")
    found = []
    for path in root.glob("[0-9]*"):
        if path.name.isdigit() and (before is None or int(path.name) < int(before)):
            require(path.is_dir() and not path.is_symlink(), f"Invalid work round: {path}")
            found.append(path)
    return sorted(found, key=lambda p: int(p.name))


def verifications(folder):
    def version(path):
        return int(path.stem.split("-")[-1])

    return sorted((p for p in folder.glob("verification-*.json")
                   if re.fullmatch(r"verification-\d+\.json", p.name)), key=version)


def lineage(reviews, source, before):
    """Only follow named parent reports in this checkout. B/F IDs never cross reports."""
    current = source["id"]
    groups = [rounds(reviews / (current + "-work"), before)]
    seen = {current}
    parent = source.get("parent")
    while parent and parent.lower() != "none":
        require(REVIEW_ID.fullmatch(parent) and parent not in seen, "Invalid or cyclic parent review ID.")
        seen.add(parent)
        folders = rounds(reviews / (parent + "-work"))
        if not folders:
            break
        groups.append(folders)
        parent = read_json(folders[-1] / "decision.json")["source"].get("parent")
    for group in reversed(groups):
        yield from group


@dataclass
class History:
    attempts: dict = field(default_factory=dict)
    settlements: dict = field(default_factory=dict)
    risks: dict = field(default_factory=dict)
    revision: str = ""

    def retries(self, plan, owner):
        """Prefer the declared source, then the exact local claim, then its shared cause."""
        # Attempts are in decision order, so each lookup points to the latest matching edit.
        by_id = {ref.rsplit("/", 1)[1]: ref for ref in self.attempts if ref.startswith(owner + "/")}
        by_cause = {cause: ref for ref, cause in self.attempts.items()}
        links = {}
        for group in plan["groups"]:
            explicit = group.get("retry_of")
            if "retry_of" in group:
                require(isinstance(explicit, str) and explicit in self.attempts,
                        "retry_of must reference an earlier edited finding in this review or its parents.")
            if group["action"] not in EDITS:
                continue
            cause = text(group, "cause")
            for key in group["ids"]:
                previous = explicit or by_id.get(key) or by_cause.get(cause)
                if previous:
                    links[key] = previous
        if links:
            text(plan, "reconsidered")
        return links

    def apply(self, folder, decision, owner, record, latest):
        source = decision["source"]["id"]
        ref = f"{source}/{folder.name}"
        for group in decision["decision"]["groups"]:
            for key in group["ids"]:
                if group["action"] in EDITS:
                    self.attempts[f"{ref}/{key}"] = text(group, "cause")
                if source == owner:
                    self.settlements.pop(key, None)
        if latest is None:
            return
        evidence = latest["verification"]
        origin = {"record": str(record), "current": latest["current"]}
        if source == owner:
            for key in evidence["findings"]:
                status = assessment(evidence["findings"], key, SETTLED | OPEN | {"Deferred"})
                if status in SETTLED:
                    self.settlements[key] = dict(origin, status=status)

        # A later re-verification may replace an earlier record. A resolution of the old
        # version must never discharge a newly observed risk with a different reference.
        resolutions = evidence.get("risk_resolutions", {})
        applicable = {k: v for k, v in resolutions.items() if k in self.risks}
        self.risks = remaining_risks(self.risks, {"risk_resolutions": applicable})
        status = assessment(evidence, "regressions", REGRESSIONS)
        if status != "Clear":
            self.risks[f"{ref}/{record.stem}"] = dict(
                origin, status=status, evidence=text(evidence["regressions"], "evidence")
            )


def history(reviews, source, original, *, before=None):
    """Derive the live claims and independent risks from prior rounds in decision order."""
    state = History()
    digest = hashlib.sha256()
    for folder in lineage(reviews, source, before):
        decision = read_json(folder / "decision.json")
        require(folder.parent.name == decision["source"]["id"] + "-work" and decision["original"] == original,
                "Prior work belongs to a different report or original baseline.")
        records = verifications(folder)
        record = records[-1] if records else None
        latest = read_json(record) if record else None
        state.apply(folder, decision, source["id"], record, latest)
        digest.update(json.dumps([folder.name, decision, record.name if record else None, latest],
                                 sort_keys=True, ensure_ascii=False).encode("utf-8"))
    state.revision = "sha256-" + digest.hexdigest()
    return state
