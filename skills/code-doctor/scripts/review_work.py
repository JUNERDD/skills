#!/usr/bin/env python3
"""Record one scoped repair decision, compare both baselines, and append independent verdicts.

begin and close consume JSON on stdin. See references/decision.md and verification.md.
A valid record may describe an incomplete repair. Only the evidence can justify its labels.
"""

import argparse
import json
import sys
from pathlib import Path

from check_report import OID, load_pinned_report
from review_history import history, read_json, rounds, verifications
from review_paths import ReviewPaths
from review_snapshot import capture_snapshot_tree, pin_revision, resolve_repo_root, verify_snapshots
from review_verdict import decisions, require, text, verdict


def append(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def begin(args, plan):
    source, digest = load_pinned_report(args.report, args.paired)
    paths = ReviewPaths(args.exclude)
    repo = resolve_repo_root(args.repo)
    if source["repo"] and Path(source["repo"]).resolve() != repo:
        text(plan, "checkout_reason")
    goal = source["goal"] or text(plan, "goal")
    base = source["original"] or args.base or source["baseline"]
    if not source["original"] and source["mode"] == "repair delta":
        require(args.base, "Recover the original baseline of the legacy repair delta with --base.")
    require(OID.fullmatch(base), "Recover and pin the original commit/tree ID.")
    require(not args.base or args.base == base, "Cannot change the original baseline.")
    base = pin_revision(repo, base, "--base")
    selected = set(args.only or source["findings"])
    require(selected <= source["findings"].keys(), "Requested IDs must belong to the named source.")
    actions = decisions(plan, selected)
    mode = "priority"
    if args.only:
        mode = "only"
    elif args.all:
        mode = "all"
    root = repo / "tmp" / "reviews" / (source["id"] + "-work")
    previous = rounds(root)
    if previous:
        prior = read_json(previous[-1] / "decision.json")
        require(digest == prior["evidence_digest"] and paths.prefixes == ReviewPaths(prior["excludes"]).prefixes,
                "Report contents or scope exclusions changed since the prior round.")
        require((goal, base, source) == (prior["goal"], prior["original"], prior["source"]),
                "Source, goal or original baseline changed. Resolve the drift before continuing.")
        text(plan, "inherited")
    prior_work = history(root.parent, source, base)
    retries = prior_work.retries(plan, source["id"])
    before = args.pre_snapshot or capture_snapshot_tree(repo, paths)
    require(OID.fullmatch(before), "Use a full pre-repair tree ID.")
    before = pin_revision(repo, before, "--pre-snapshot", tree=True)
    context = {
        "source": source, "report": str(args.report.resolve()),
        "evidence_digest": digest, "excludes": paths.prefixes,
        "paired": str(args.paired.resolve()) if args.paired else None,
        "goal": goal, "original": base, "before": before, "repo": str(repo),
        "selection": mode, "actions": actions, "decision": plan,
        "retries": retries,
        "previous": previous[-1].name if previous else None,
        "verification_only": bool(args.pre_snapshot),
    }
    number = int(previous[-1].name) + 1 if previous else 1
    folder = root / f"{number:04d}"
    folder.mkdir(parents=True, exist_ok=False)
    append(folder / "decision.json", context)
    return folder


def inspect_round(folder):
    """Reload evidence and prior verdicts for every comparison, including a repeated close."""
    folder = folder.resolve()
    context = read_json(folder / "decision.json")
    paired = Path(context["paired"]) if context["paired"] else None
    source, digest = load_pinned_report(Path(context["report"]), paired)
    require(digest == context["evidence_digest"], "Review evidence changed since the decision.")
    require(source == context["source"], "Review source drifted since the decision.")
    require(context["actions"] == decisions(context["decision"], set(context["actions"])),
            "Decision and actions disagree.")
    repo = Path(context["repo"])
    reviews = repo / "tmp" / "reviews"
    require(folder.name.isdigit() and folder.parent == reviews / (source["id"] + "-work"),
            "Use the numbered round in this report's work directory.")
    delta = verify_snapshots(repo, context["original"], context["before"], exclude=context["excludes"])
    prior = history(reviews, source, context["original"], before=folder.name)
    # Older decisions may include stale settlements. The append-only records always win.
    delta["prior_settlements"] = {k: v for k, v in prior.settlements.items() if k not in context["actions"]}
    delta["prior_regressions"] = prior.risks
    delta["history_revision"] = prior.revision
    return context, delta


def close(folder, current, result, revision=None):
    context, delta = inspect_round(folder)
    require(current == delta["current_snapshot"], "Worktree drifted after compare. Recheck affected evidence.")
    require(revision is None or revision == delta["history_revision"],
            "Prior work changed after compare. Recheck earlier decisions and verification records.")
    context.update(prior_settlements=delta["prior_settlements"], prior_regressions=delta["prior_regressions"])
    summary = verdict(context, result, has_delta=bool(delta["repair"]["changed_files_count"]))
    record = {
        "current": current, "verification": result, "summary": summary,
        "history_revision": delta["history_revision"],
        "cumulative_fingerprint": delta["cumulative"]["input_fingerprint"],
        "repair_fingerprint": delta["repair"]["input_fingerprint"],
        "index_hazards": delta["repair"]["index_state"]["hazard_files"],
    }
    existing = verifications(folder)
    version = int(existing[-1].stem.split("-")[-1]) + 1 if existing else 1
    path = folder / f"verification-{version:04d}.json"
    append(path, record)
    return dict(summary, record=str(path), index_hazards=record["index_hazards"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    start = sub.add_parser("begin", help="Read decisions from stdin and pin A and B before editing.")
    start.add_argument("report", type=Path)
    start.add_argument("--paired", type=Path)
    start.add_argument("--repo", default=".")
    start.add_argument("--exclude", action="append", help="Carry the review's repository exclusions into both comparisons")
    start.add_argument("--base", help="Original commit/tree for a legacy report")
    start.add_argument("--pre-snapshot", help="Existing B for verification of an earlier repair only")
    choice = start.add_mutually_exclusive_group()
    choice.add_argument("--only", nargs="+", help="Explicitly selected source IDs")
    choice.add_argument("--all", action="store_true", help="User explicitly requested all findings")
    compare = sub.add_parser("compare", help="Show A to C and B to C with one captured C.")
    compare.add_argument("folder", type=Path)
    finish = sub.add_parser("close", help="Read verification evidence from stdin and derive delivery status.")
    finish.add_argument("folder", type=Path)
    finish.add_argument("--current", required=True, help="C printed by compare")
    finish.add_argument("--history", help="history_revision from compare, to reject superseded prior evidence")
    args = parser.parse_args()
    try:
        if args.command == "begin":
            print(begin(args, read_json(sys.stdin)))
        elif args.command == "compare":
            _, delta = inspect_round(args.folder)
            print(json.dumps(delta, ensure_ascii=False, indent=2))
        else:
            print(json.dumps(close(args.folder, args.current, read_json(sys.stdin), args.history), ensure_ascii=False, indent=2))
    except (KeyError, OSError, ValueError, RuntimeError) as exc:
        print(f"Review work: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
