#!/usr/bin/env python3
"""Check that a Bugbot report directory is internally consistent.

Usage: python3 check_correctness.py <report-dir>

Confirms that the README contract, findings index, finding files, severity
counts, mechanical recommendation, coverage ledger, and evidence appendix agree
with one another. Legacy `## Report Self-Check` sections are tolerated for
backward compatibility; optional `## Remedy / Subsumption Clusters` tables are
validated when present. It cannot judge whether the defect sweep itself was
complete; that stays with the reviewer.
Prints OK and exits 0 when consistent, prints one problem per line and exits 1
otherwise, and exits 2 when the path is not a report directory.
"""

import re
import sys
from collections import Counter
from pathlib import Path

from report_markdown import (
    CLUSTER_COLUMN_SPECS,
    COMPLETION_RE,
    COV_NOT_COVERED_RE,
    MD_LINK_RE,
    card_field_has_content,
    card_label_re,
    checked_rows,
    extract_section,
    field,
    find_placeholder_matches,
    iter_ledger_rows,
    normalize_link_target,
    parse_must_review_entries,
    parse_tables,
    plain,
    strip_fenced_blocks,
)
from report_source import DIFF_MODES, ID_SUFFIX, Inspection, ReportPages, review_mode

SEVERITIES = ("high", "medium", "low")
CATEGORIES = frozenset(
    (
        "LOGIC_BUG",
        "SECURITY_ISSUE",
        "ACCIDENTALLY_COMMITTED_CODE",
        "CODE_QUALITY_STYLE",
        "DOCUMENTATION_ISSUE",
        "POTENTIAL_EDGE_CASE",
        "PERFORMANCE_ISSUE",
        "COMPILATION_ERROR",
        "BUGBOT_RULES",
    )
)
CHANGE_STATUSES = ("modified", "added", "deleted", "renamed", "untracked")
REQUIRED_README_SECTIONS = ("Report Contract", "Scope", "Detection Snapshot", "Findings Index", "Ledgers")
REQUIRED_EVIDENCE_SECTIONS = (
    "Behavior Graph Deltas",
    "Diff Inventory",
    "Verification Commands",
    "Dismissed Or Merged Candidates",
    "Blind Spots",
)
SNAPSHOT_FIELDS = ("Resolved baseline", "Reviewed HEAD", "Reviewed target", "Snapshot consistency")
CARD_FIELDS = ("Category", "Location", "Confirmation selector", "Description", "Rationale", "Evidence")
MAX_TITLE_WORDS = 8

REPORT_ID_RE = re.compile("bb" + ID_SUFFIX)
COUNTS_RE = re.compile(r"^high\s*(\d+)\s*\|\s*medium\s*(\d+)\s*\|\s*low\s*(\d+)$")
CHANGED_FILES_RE = re.compile(r"^(\d+)(?:\s+files?)?$", re.IGNORECASE)
CARD_HEADING_RE = re.compile(
    r"^#\s+(B\d+)\s+(?:`(\w+)`|\[(\w+)\]|(\w+))\s*[-\u2013\u2014:]\s*(.+?)\s*$"
)
FINGERPRINT_HEX_RE = re.compile(r"(?:(?i:sha-?256)[:\-\s]+[0-9a-f]{8,64}|\b[0-9a-f]{40,64}\b)")
FINGERPRINT_TREE_PAIR_RE = re.compile(r"\b[0-9a-f]{7,64}\b.*?\b[0-9a-f]{7,64}\b", re.IGNORECASE)

COV_FINDING_RE = re.compile(r"^(?i:Finding)\s+(B\d+(?:\s*,\s*B\d+)*)$")
COV_MERGED_RE = re.compile(r"^(?i:Merged into)\s+(B\d+)$")
COV_INTENTIONAL_RE = re.compile(r"^Intentional change$", re.IGNORECASE)
COV_REVIEWED_RE = re.compile(r"^Reviewed\s*[-\u2013\u2014]\s*no bug found$", re.IGNORECASE)
COV_NOT_RELEVANT_RE = re.compile(r"^Not production[-\u2013\u2014\s]relevant$", re.IGNORECASE)

GRAPH_ID_RE = re.compile(r"^G\d+$")
GRAPH_STATUS_PREFIX_RE = re.compile(
    r"^(?:Finding\s+B\d+|Intentional change|Reviewed\s*[-\u2013\u2014]\s*no bug found"
    r"|Not production[-\u2013\u2014\s]relevant|Not covered)(?:\b|$)",
    re.IGNORECASE,
)
LOWER_FINDING_REF_RE = re.compile(r"\b(?i:Finding|Merged into)\s+(b\d+)\b")
FINDING_RANGE_RE = re.compile(r"\bB(\d+)\s*[-\u2013\u2014]\s*B(\d+)\b")
FINDING_TOKEN_RE = re.compile(r"\bB(\d+)\b")
DISMISSED_MERGED_RE = re.compile(r"^(?i:merged into)\s+([Bb]\d+)\b")

TEMPLATE_ANGLE_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_])<(?:random-id|report-dir|skill-folder|sha|hash|digest|commit-sha"
    r"|reason|blocker(?:\s+and\s+next\s+step)?|pre-repair-snapshot|current-snapshot)>"
)
_UPPER_HEAD_RE = r"(?:(?i:and|or)\s+)?B\d+(?:(?:\s*(?:/|&|(?i:\band\b|\bor\b))\s*|\s+)[Bb]\d+)*"
_ANY_HEAD_RE = r"(?:(?i:and|or)\s+)?[Bb]\d+(?:(?:\s*(?:/|&|(?i:\band\b|\bor\b))\s*|\s+)[Bb]\d+)*"
_NEXT_DESC_DELIM_RE = r"(?:\s+[-\u2013\u2014]+(?:\s|$)|\u2014(?!\s*[Bb]\d+\b)|\s*[:(])"
MUST_REVIEW_NEXT_ENTRY_RE = re.compile(
    r"^\s*(?:"
    + _UPPER_HEAD_RE
    + r"(?:\s*,\s*"
    + _ANY_HEAD_RE
    + r")*(?:\s*$|\s*;|"
    + _NEXT_DESC_DELIM_RE
    + r")|"
    + _ANY_HEAD_RE
    + r"(?:\s*,\s*"
    + _ANY_HEAD_RE
    + r")*"
    + _NEXT_DESC_DELIM_RE
    + r")"
)

README_PLACEHOLDER_PATTERNS = (
    re.compile(r"(?<![A-Za-z0-9_])<(?:random-id|report-dir|skill-folder|sha|hash|digest|commit-sha)>"),
    re.compile(r"bb-YYYYMMDD-<[^>]+>", re.IGNORECASE),
    re.compile(r"\bsha256-\.\.\.", re.IGNORECASE),
    re.compile(
        r"\[(?:absolute(?:\s+or\s+repository-relative)?\s+path\]"
        r"|branch changes\s*\|\s*commit range"
        r"|branch,\s*revision range,"
        r"|merge-base commit\s*\|\s*range start"
        r"|commit ID\]"
        r"|current working tree plus untracked"
        r"|SHA-256 and construction:"
        r"|sha256-[^\[\]]*\]"
        r"|unchanged at handoff\s*\|\s*reconciled"
        r"|count\]"
        r"|Complete within reviewed scope\s*\|"
        r"|None\s*\|\s*concise summary\]"
        r"|None\s*\|\s*scope,\s*baseline"
        r"|Block\s*\|\s*Changes requested"
        r"|one sentence explaining"
        r"|top 1-3 B#"
        r"|high\s*(?:\||/)\s*medium\s*(?:\||/)\s*low\]"
        r"|short phrase,\s*or None"
        r"|If no findings exist,"
        r"|Include when two or more findings"
        r"|category\]"
        r"|path:start-end\]"
        r"|title\]"
        r"|row count by status\]"
        r"|graphs built,\s*dismissed candidates"
        r"|yes\s*\|\s*no\])",
        re.IGNORECASE,
    ),
)

CARD_PLACEHOLDER_PATTERNS = (
    re.compile(r"\[Title of 8 words or fewer\]", re.IGNORECASE),
    re.compile(r"\[category\]", re.IGNORECASE),
    re.compile(r"\[repository-relative path:start-end\]", re.IGNORECASE),
    re.compile(r"/absolute/path#Lstart\b"),
    re.compile(
        r"\[(?:concise root cause and production impact"
        r"|why the reviewed change introduced a production bug"
        r"|changed-line evidence"
        r"|caller,\s*callee,\s*contract,)",
        re.IGNORECASE,
    ),
)

COVERAGE_PLACEHOLDER_PATTERNS = (
    re.compile(r"(?<![A-Za-z0-9_])<(?:reason|blocker(?:\s+and\s+next\s+step)?|random-id)>"),
    re.compile(
        r"\[(?:candidate\]"
        r"|repository-relative path:start-end\]"
        r"|input or ordered events,"
        r"|contract and its source\]"
        r"|Finding B#\s*/\s*Intentional change"
        r"|static causal trace,\s*existing test,)",
        re.IGNORECASE,
    ),
)

EVIDENCE_PLACEHOLDER_PATTERNS = (
    re.compile(r"(?<![A-Za-z0-9_])<(?:reason|blocker(?:\s+and\s+next\s+step)?|random-id)>"),
    re.compile(
        r"\[(?:One row per touched user-visible"
        r"|reason\]"
        r"|surface\]"
        r"|Entry -> Input -> Guards"
        r"|changed input,\s*moved or removed guard"
        r"|Finding B#\s*/\s*Intentional change"
        r"|repository-relative path\]"
        r"|modified\s*/\s*added\s*/\s*deleted"
        r"|contracts,\s*callers,\s*persistence"
        r"|read-only command and key outcome\]"
        r"|If none exist,"
        r"|candidate\]"
        r"|dismissed\s*/\s*merged into B#"
        r"|evidence\]"
        r"|candidate or surface\]"
        r"|missing context,\s*unavailable tool"
        r"|specific next step\])",
        re.IGNORECASE,
    ),
)

INDEX_COLUMN_SPECS = (
    ("id", ("id",), 0),
    ("severity", ("severity",), 1),
    ("category", ("category",), 2),
    ("location", ("location",), 3),
    ("title", ("title",), 4),
)


COVERAGE_COLUMN_SPECS = (
    ("area", ("area", "behavior", "candidate"), 0),
    ("entry", ("entry",), 1),
    ("trigger", ("trigger", "sequence"), 2),
    ("expected", ("expected", "source"), 3),
    ("status", ("status",), 4),
    ("evidence", ("evidence", "exclusion", "next step"), 5),
)

GRAPH_COLUMN_SPECS = (
    ("id", ("id",), 0),
    ("surface", ("surface",), 1),
    ("baseline", ("baseline",), 2),
    ("after", ("after",), 3),
    ("delta", ("delta",), 4),
    ("link", ("ledger", "finding", "link"), 5),
)

DIFF_INVENTORY_COLUMN_SPECS = (
    ("path", ("path", "file"), 0),
    ("status", ("status", "change"), 1),
    ("surfaces", ("surface", "considered"), 2),
)

DISMISSED_COLUMN_SPECS = (
    ("candidate", ("candidate",), 0),
    ("decision", ("decision",), 1),
    ("reason", ("reason", "evidence"), 2),
)

BLIND_SPOTS_COLUMN_SPECS = (
    ("area", ("area",), 0),
    ("why", ("why", "unverified"), 1),
    ("resolve", ("resolve", "what"), 2),
)


ANY_CARD_LABEL_RE = card_label_re("|".join(re.escape(lbl) for lbl in CARD_FIELDS))


def is_placeholder_value(val):
    if not val or re.fullmatch(r"\[[^\[\]]+\]", val) or TEMPLATE_ANGLE_TOKEN_RE.search(val):
        return True
    if re.fullmatch(r"sha256-\.\.\.?", val, re.IGNORECASE):
        return True
    return val.lower() in ("tbd", "todo", "xxx")


def expected_recommendation(severities, incomplete):
    if "high" in severities:
        return "Block"
    if "medium" in severities:
        return "Changes requested"
    if incomplete:
        return "Discuss"
    if "low" in severities:
        return "Pass with caveat"
    return "Pass"


def count_title_words(raw_title):
    cleaned = raw_title.strip()
    whole_ticked = re.fullmatch(r"`([^`]+)`", cleaned)
    if whole_ticked:
        cleaned = whole_ticked.group(1).strip()
    else:
        cleaned = plain(cleaned)
    return cleaned, len(cleaned.split()) if cleaned else 0


def check_readme(report, readme_clean, problems, legacy=False):
    """Validate README.md contract fields, index table, counts, recommendation, clusters, and links."""
    headings = {m.group(1).rstrip("#").strip().lower() for m in re.finditer(r"^##\s+(.+?)\s*$", readme_clean, re.MULTILINE)}
    for section in REQUIRED_README_SECTIONS:
        if section.lower() not in headings:
            problems.append("README.md: missing required section `## {}`.".format(section))

    if field(readme_clean, "Report type") != "bugbot":
        problems.append("README.md: Report type is not `bugbot`.")

    report_id = field(readme_clean, "Report ID")
    if not REPORT_ID_RE.fullmatch(report_id):
        problems.append("README.md: Report ID `{}` must match `bb-YYYYMMDD-<random-id>`.".format(report_id))

    review_date = field(readme_clean, "Review date")
    if is_placeholder_value(review_date):
        problems.append("README.md: Review date is missing or an unfilled placeholder.")
    elif "YYYY-MM-DD" in review_date:
        problems.append("README.md: Review date contains unfilled template placeholder `YYYY-MM-DD`.")
    elif not re.fullmatch(r"\d{4}-\d{2}-\d{2}", review_date):
        problems.append("README.md: Review date `{}` must match `YYYY-MM-DD`.".format(review_date))

    report_dir = field(readme_clean, "Report directory")
    if is_placeholder_value(report_dir):
        problems.append("README.md: Report directory is missing or an unfilled placeholder.")
    elif "YYYY-MM-DD" in report_dir:
        problems.append("README.md: Report directory contains unfilled template placeholder `YYYY-MM-DD`.")

    if is_placeholder_value(report.repo):
        problems.append("README.md: Repository root is missing or an unfilled placeholder.")

    diff_mode = field(readme_clean, "Diff mode")
    mode = review_mode(diff_mode, field(readme_clean, "Reviewed target"))
    if mode not in DIFF_MODES:
        problems.append(
            "README.md: Diff mode `{}` must start with one of: {}.".format(diff_mode, ", ".join(DIFF_MODES))
        )

    for snap_field in SNAPSHOT_FIELDS:
        if is_placeholder_value(field(readme_clean, snap_field)):
            problems.append("README.md: {} is missing or an unfilled placeholder.".format(snap_field))

    fingerprint = field(readme_clean, "Input fingerprint")
    is_repair_delta = mode == "repair delta"
    if is_placeholder_value(fingerprint):
        problems.append("README.md: Input fingerprint is missing or an unfilled placeholder.")
    elif not (FINGERPRINT_HEX_RE.search(fingerprint) or (is_repair_delta and FINGERPRINT_TREE_PAIR_RE.search(fingerprint))):
        problems.append(
            "README.md: Input fingerprint `{}` must include a SHA-256 hex digest (`sha256-<hex>`) or repair-delta tree pair.".format(
                fingerprint
            )
        )

    changed_files_raw = field(readme_clean, "Changed files")
    if legacy:
        changed_files_raw = re.split(r"\s*[(（，]", changed_files_raw, maxsplit=1)[0]
    changed_files_match = CHANGED_FILES_RE.match(changed_files_raw)
    if not changed_files_match:
        problems.append("README.md: Changed files `{}` must be a non-negative integer.".format(changed_files_raw))
        changed_files = None
    else:
        changed_files = int(changed_files_match.group(1))

    completion = field(readme_clean, "Completion")
    if not COMPLETION_RE.match(completion):
        problems.append("README.md: Completion must start with `Complete` or `Incomplete`.")
    incomplete = completion.startswith("Incomplete")

    index = {}
    for raw_cells, row in checked_rows(
        parse_tables(readme_clean, "Findings Index"), INDEX_COLUMN_SPECS, "README.md",
        "Findings Index", problems,
    ):
        bid, sev, cat, loc, title = row["id"], row["severity"], row["category"], row["location"], row["title"]
        if not re.fullmatch(r"B\d+", bid):
            problems.append("README.md: Findings Index has malformed finding ID `{}`.".format(bid))
            continue
        link_match = re.search(r"\[[^\]]*\]\(([^)]+)\)", raw_cells[0])
        if link_match:
            target = normalize_link_target(link_match.group(1))
            expected_target = "findings/{}.md".format(bid)
            if target != expected_target:
                problems.append("README.md: {} links to `{}`, expected `{}`.".format(bid, target, expected_target))
        if sev not in SEVERITIES:
            problems.append("README.md: {} has unknown severity `{}` (expected high, medium, or low).".format(bid, sev))
        if is_placeholder_value(cat) or (not legacy and cat not in CATEGORIES):
            problems.append("README.md: {} has unknown category `{}`.".format(bid, cat))
        if is_placeholder_value(loc):
            problems.append("README.md: {} has missing or placeholder location `{}`.".format(bid, loc))
        if is_placeholder_value(title):
            problems.append("README.md: {} has missing or placeholder title `{}`.".format(bid, title))
        if bid in index:
            problems.append("README.md: {} is indexed twice.".format(bid))
        else:
            index[bid] = {"severity": sev, "category": cat, "title": title}

    if index:
        nums = sorted(int(bid[1:]) for bid in index)
        if nums != list(range(1, len(nums) + 1)):
            problems.append(
                "README.md: Findings Index IDs must be consecutive (B1..B{}), got {}.".format(
                    len(nums), ", ".join("B{}".format(n) for n in nums)
                )
            )
    else:
        index_body = extract_section(readme_clean, "Findings Index").strip()
        if not index_body:
            problems.append("README.md: Findings Index must state explicitly when no findings exist.")

    if "remedy / subsumption clusters" in headings:
        for _, row in checked_rows(
            parse_tables(readme_clean, "Remedy / Subsumption Clusters"), CLUSTER_COLUMN_SPECS, "README.md",
            "Remedy / Subsumption Clusters", problems,
        ):
            findings_cell = row["findings"]
            for lower_match in re.finditer(r"\bb\d+\b", findings_cell):
                problems.append(
                    "README.md: Remedy / Subsumption Clusters has lowercase finding ID `{}` (use `{}`).".format(
                        lower_match.group(0), lower_match.group(0).upper()
                    )
                )
            for b_match in FINDING_TOKEN_RE.finditer(findings_cell):
                bid = "B{}".format(b_match.group(1))
                if bid not in index:
                    problems.append(
                        "README.md: Remedy / Subsumption Clusters references {}, which is not indexed.".format(bid)
                    )

    must_review = field(readme_clean, "Must-review now")
    if legacy:
        must_review = must_review.replace("、", ", ").replace("（", "(").replace("）", ")")
        must_review = re.sub(r"^(B\d+)\s+(?=[\u4e00-\u9fff])", r"\1: ", must_review)
    if is_placeholder_value(must_review):
        problems.append("README.md: Must-review now is missing or an unfilled placeholder.")
    elif not re.fullmatch(r"none(?:\s*\([^)]*\))?\.?", must_review, re.IGNORECASE):
        parsed_entries = parse_must_review_entries(must_review, MUST_REVIEW_NEXT_ENTRY_RE, _NEXT_DESC_DELIM_RE, "B")
        if not parsed_entries:
            problems.append("README.md: Must-review now must list finding IDs or `None`.")
        for entry, tokens in parsed_entries:
            if not tokens:
                problems.append(
                    "README.md: Must-review now entry `{}` must start with a finding ID (such as `B1`) or be `None`.".format(
                        entry
                    )
                )
                continue
            for token in tokens:
                if not re.fullmatch(r"[Bb]\d+", token):
                    problems.append(
                        "README.md: Must-review now entry `{}` contains non-finding token `{}` (expected finding IDs like `B1` or `None`).".format(
                            entry, token
                        )
                    )
                    continue
                if not token.startswith("B"):
                    problems.append(
                        "README.md: Must-review now has malformed lowercase finding ID `{}` (use `{}`).".format(
                            token, token.upper()
                        )
                    )
                if token.upper() not in index:
                    problems.append("README.md: Must-review now references {}, which is not indexed.".format(token))

    counts = COUNTS_RE.match(field(readme_clean, "Findings count"))
    if not counts:
        problems.append("README.md: Findings count line is missing or malformed (expected `high N | medium N | low N`).")
    else:
        for severity, stated in zip(SEVERITIES, counts.groups()):
            actual = sum(1 for item in index.values() if item["severity"] == severity)
            if int(stated) != actual:
                problems.append("README.md: Findings count says {} {}, the index has {}.".format(severity, stated, actual))

    expected = expected_recommendation({item["severity"] for item in index.values() if item["severity"] in SEVERITIES}, incomplete)
    rec = field(readme_clean, "Recommendation")
    if rec != expected:
        problems.append("README.md: Recommendation is `{}`, the mapping gives `{}`.".format(rec, expected))

    readme_links = {normalize_link_target(m.group(2)) for m in MD_LINK_RE.finditer(readme_clean)}
    for ledger_name in ("coverage", "evidence"):
        single = report.root / (ledger_name + ".md")
        if single in report.pages and (ledger_name + ".md") not in readme_links:
            problems.append("README.md: ledger `{}.md` is not linked from README.md.".format(ledger_name))
        for part in report.files(ledger_name):
            rel = part.relative_to(report.root).as_posix()
            if rel not in readme_links:
                problems.append(f"README.md: split ledger `{rel}` is not linked from README.md.")

    for token in find_placeholder_matches(readme_clean, README_PLACEHOLDER_PATTERNS):
        problems.append("README.md: contains unfilled template placeholder `{}`.".format(token))

    return index, incomplete, changed_files, mode


def check_cards(report, index, problems, legacy=False):
    """Validate findings/B<n>.md files against the README index and Bugbot finding contract."""
    if not index:
        if report.root / "findings" in report.directories:
            problems.append("findings/: folder must be omitted when there are no findings.")
        return

    cards = {}
    for path in report.files("findings"):
        raw_card = report.text(path)
        clean_card = strip_fenced_blocks(raw_card)
        heading = next((line.strip() for line in clean_card.splitlines() if line.lstrip().startswith("# ")), "")
        match = CARD_HEADING_RE.match(heading)
        if not match or match.group(1) != path.stem:
            problems.append("findings/{}: heading must match `# {} <severity> - <Title>`.".format(path.name, path.stem))
            if path.stem not in index:
                problems.append("findings/{}: finding file is missing from the README index.".format(path.name))
            severity = None
        else:
            bid = match.group(1)
            severity = match.group(2) or match.group(3) or match.group(4)
            raw_title = match.group(5)
            cleaned_title, word_count = count_title_words(raw_title)
            if severity not in SEVERITIES:
                problems.append("findings/{}: unknown severity `{}` (expected high, medium, or low).".format(path.name, severity))
            if not cleaned_title or is_placeholder_value(cleaned_title):
                problems.append("findings/{}: heading title is missing or an unfilled placeholder.".format(path.name))
            elif word_count > MAX_TITLE_WORDS:
                problems.append(
                    "findings/{}: heading title has {} words, maximum is {} (`{}`).".format(
                        path.name, word_count, MAX_TITLE_WORDS, cleaned_title
                    )
                )
            cards[bid] = {
                "severity": severity,
                "category": field(clean_card, "Category"),
                "selector": field(clean_card, "Confirmation selector"),
            }

        for label in CARD_FIELDS:
            if not card_field_has_content(raw_card, label, ANY_CARD_LABEL_RE):
                problems.append("findings/{}: missing or empty `{}` field.".format(path.name, label))

        cat = field(clean_card, "Category")
        if not legacy and cat and not is_placeholder_value(cat) and cat not in CATEGORIES:
            problems.append("findings/{}: unknown Category `{}`.".format(path.name, cat))

        selector = field(clean_card, "Confirmation selector")
        if selector and not is_placeholder_value(selector) and selector != path.stem:
            problems.append(
                "findings/{}: Confirmation selector `{}` does not match `{}`.".format(path.name, selector, path.stem)
            )

        for token in find_placeholder_matches(clean_card, CARD_PLACEHOLDER_PATTERNS):
            problems.append("findings/{}: contains unfilled template placeholder `{}`.".format(path.name, token))

    for bid, meta in index.items():
        if bid not in cards:
            problems.append("README.md: {} is indexed but findings/{}.md is missing.".format(bid, bid))
        else:
            if cards[bid]["severity"] != meta["severity"]:
                problems.append(
                    "findings/{}.md: severity `{}` differs from the index (`{}`).".format(
                        bid, cards[bid]["severity"], meta["severity"]
                    )
                )
            if cards[bid]["category"] and cards[bid]["category"] != meta["category"]:
                problems.append(
                    "findings/{}.md: Category `{}` differs from the index (`{}`).".format(
                        bid, cards[bid]["category"], meta["category"]
                    )
                )
    for bid in cards:
        if bid not in index:
            problems.append("findings/{}.md: finding file is missing from the README index.".format(bid))


def check_coverage(report, index, incomplete, problems, legacy_rows=None):
    """Validate coverage.md / coverage/*.md statuses, required evidence, and reverse finding mapping."""
    coverage_rows, covered_findings, seen_statuses = 0, set(), set()
    has_parts = bool(report.ledger_parts("coverage"))

    for name, row in iter_ledger_rows(
        report, "coverage", COVERAGE_COLUMN_SPECS, "detection coverage ledger", problems, COVERAGE_PLACEHOLDER_PATTERNS
    ):
        coverage_rows += 1
        area, entry, trigger, expected, status, evidence = (
            row["area"],
            row["entry"],
            row["trigger"],
            row["expected"],
            row["status"],
            row["evidence"],
        )

        for col_label, val in (
            ("Area / behavior / candidate", area),
            ("Changed entry point", entry),
            ("Trigger / event sequence", trigger),
            ("Expected behavior and source", expected),
        ):
            if not val:
                problems.append("{}: row `{}` has empty `{}`.".format(name, area or "<empty>", col_label))

        if legacy_rows is not None:
            legacy_rows.add(area, status, name, problems)

        finding_match = COV_FINDING_RE.match(status) or COV_MERGED_RE.match(status)
        if finding_match:
            seen_statuses.add("finding")
            for bid in (b.strip() for b in finding_match.group(1).split(",")):
                if bid not in index:
                    problems.append("{}: row `{}` points to {}, which is not indexed.".format(name, area, bid))
                else:
                    covered_findings.add(bid)
            if not evidence:
                problems.append("{}: row `{}` is `{}` but Evidence / exclusion / next step is empty.".format(name, area, status))
        elif COV_INTENTIONAL_RE.match(status):
            seen_statuses.add("intentional")
            if not evidence:
                problems.append(
                    "{}: row `{}` is Intentional change but Evidence / exclusion / next step does not name the product decision and outside-diff source.".format(
                        name, area
                    )
                )
        elif COV_REVIEWED_RE.match(status):
            seen_statuses.add("reviewed")
            if not evidence:
                problems.append(
                    "{}: row `{}` is Reviewed - no bug found but Evidence / exclusion / next step is empty.".format(
                        name, area
                    )
                )
        elif COV_NOT_RELEVANT_RE.match(status):
            seen_statuses.add("not_relevant")
        elif COV_NOT_COVERED_RE.match(status):
            seen_statuses.add("not_covered")
            if not incomplete:
                problems.append("{}: row `{}` is Not covered, so Completion must be Incomplete.".format(name, area))
            if not evidence:
                problems.append(
                    "{}: row `{}` is Not covered but Evidence / exclusion / next step is empty.".format(name, area)
                )
        else:
            problems.append("{}: row `{}` has no recognized status (`{}`).".format(name, area, status))

    if has_parts:
        for bid in index:
            if bid not in covered_findings:
                problems.append("README.md: {} is indexed but not referenced in the coverage ledger.".format(bid))
    return coverage_rows, covered_findings, seen_statuses


def _expand_graph_finding_refs(link_text):
    refs = []
    for start_str, end_str in FINDING_RANGE_RE.findall(link_text):
        start_num, end_num = int(start_str), int(end_str)
        if start_num <= end_num and (end_num - start_num) <= 200:
            for num in range(start_num, end_num + 1):
                bid = "B{}".format(num)
                if bid not in refs:
                    refs.append(bid)
    for num_str in FINDING_TOKEN_RE.findall(link_text):
        bid = "B{}".format(num_str)
        if bid not in refs:
            refs.append(bid)
    return refs


class LegacyCoverage:
    """Explicit IDs must be unique. Descriptive names matter only for a named graph link."""

    def __init__(self):
        self.numbered = {}
        self.named = Counter()

    def add(self, area, status, name, problems):
        row_id = re.match(r'(?:<a id="[^"]+"></a>)?([LCR]\d+)\b', area)
        if not row_id:
            self.named[area, status] += 1
            return
        key = row_id.group(1)
        if key in self.numbered:
            problems.append(f"{name}: duplicate coverage reference {key}.")
        self.numbered[key] = status

    def resolve(self, link, name, problems):
        if GRAPH_STATUS_PREFIX_RE.match(link):
            return link
        if re.fullmatch(r"B\d+", link):
            return f"Finding {link}"
        if link.startswith("账本 · "):
            area, _, label = link.removeprefix("账本 · ").rpartition(" · ")
            matches = self.named[area.strip(), label]
            if matches > 1:
                problems.append(f"{name}: ambiguous coverage reference `{link}`. Use a row ID.")
            return label if matches else link

        statuses = []
        # The reference may name several rows, optionally followed by a single finding.
        for ref in re.split(r"(?:(?:、|\s*·\s*)(?=[LCRB]\d)|\s+(?=[LCR]\d))", link.replace("Rows ", "R")):
            if re.fullmatch(r"B\d+", ref) and f"Finding {ref}" in statuses:
                continue
            match = re.fullmatch(r"([LCR])(\d+)(?:[–-](\d+))?(?:\s+(?:·\s+)?(.+))?", ref)
            if not match:
                return link
            prefix, first, last, label = match.groups()
            start, end = int(first), int(last or first)
            if end < start or end - start >= len(self.numbered):
                return link
            for i in range(start, end + 1):
                status = self.numbered.get(f"{prefix}{i}")
                if not status or (label and status != label):
                    return link
                statuses.append(status)
        return " / ".join(statuses)


def is_graph_table(headers, rows):
    """Keep malformed graphs visible while ignoring unrelated tables in old appendices."""
    if any(re.search(r"\bG\d+\b", plain(row[0])) for row in rows):
        return True
    # A generic ID column alone also appears in old input/output examples.
    return any(re.match(r"^(?:surface|baseline|after-change|delta|ledger)\b", h, re.I) for h in headers)


def graph_rows(tables, name, problems, legacy_rows):
    if legacy_rows is not None:
        tables = [(headers, rows) for headers, rows in tables if is_graph_table(headers, rows)]
    for _, row in checked_rows(tables, GRAPH_COLUMN_SPECS, name, "Behavior Graph Deltas", problems, require_rows=True):
        if legacy_rows is not None:
            row["id"] = re.sub(r'^<a id="g\d+"></a>', "", row["id"], flags=re.I)
            row["link"] = legacy_rows.resolve(row["link"], name, problems)
        yield row


def check_evidence(report, index, incomplete, changed_files, covered_findings, seen_statuses, problems, legacy_rows=None):
    """Validate evidence.md sections, Behavior Graph Deltas (G#), Diff Inventory count, and dismissed merges."""
    parts = report.ledger_parts("evidence")
    if not parts:
        problems.append("evidence.md (or evidence/*.md) is missing.")
        return set()

    combined_headings = set()
    diff_rows_count = 0
    seen_diff_paths = set()
    graph_ids = []
    has_diff_section = False

    for path in parts:
        name = path.relative_to(report.root).as_posix()
        clean_text = strip_fenced_blocks(report.text(path))
        for token in find_placeholder_matches(clean_text, EVIDENCE_PLACEHOLDER_PATTERNS):
            problems.append("{}: contains unfilled template placeholder `{}`.".format(name, token))

        headings = {
            m.group(1).rstrip("#").strip().lower() for m in re.finditer(r"^##\s+(.+?)\s*$", clean_text, re.MULTILINE)
        }
        combined_headings.update(headings)

        if "behavior graph deltas" in headings:
            graph_body = extract_section(clean_text, "Behavior Graph Deltas").strip()
            if not graph_body:
                problems.append("{}: `## Behavior Graph Deltas` is empty.".format(name))
            elif tables := parse_tables(graph_body):
                for row in graph_rows(tables, name, problems, legacy_rows):
                    gid, surface, baseline, after, delta, link = (
                        row["id"],
                        row["surface"],
                        row["baseline"],
                        row["after"],
                        row["delta"],
                        row["link"],
                    )
                    if not GRAPH_ID_RE.fullmatch(gid):
                        problems.append("{}: Behavior Graph Deltas has malformed graph ID `{}` (expected `G#`).".format(name, gid))
                        continue
                    if gid in graph_ids:
                        problems.append("{}: Behavior Graph Deltas defines `{}` twice.".format(name, gid))
                    else:
                        graph_ids.append(gid)
                    for col_label, val in (
                        ("Surface", surface),
                        ("Baseline path", baseline),
                        ("After-change path", after),
                        ("Delta", delta),
                        ("Ledger / finding link", link),
                    ):
                        if is_placeholder_value(val):
                            problems.append("{}: {} has missing or placeholder `{}`.".format(name, gid, col_label))

                    for lower_hit in LOWER_FINDING_REF_RE.finditer(link):
                        problems.append(
                            "{}: {} has lowercase finding reference `{}` in Ledger / finding link.".format(
                                name, gid, lower_hit.group(1)
                            )
                        )

                    if not is_placeholder_value(link):
                        if not GRAPH_STATUS_PREFIX_RE.match(link):
                            problems.append(
                                "{}: {} Ledger / finding link `{}` must start with `Finding B#`, `Intentional change`, "
                                "`Reviewed - no bug found`, `Not production-relevant`, or `Not covered`.".format(
                                    name, gid, link
                                )
                            )
                        else:
                            lower_link = link.lower()
                            if lower_link.startswith("intentional change") and "intentional" not in seen_statuses:
                                problems.append(
                                    "{}: {} links to `Intentional change`, which does not appear in coverage.md.".format(
                                        name, gid
                                    )
                                )
                            elif re.match(r"^reviewed\s*[-\u2013\u2014]\s*no bug found\b", lower_link) and "reviewed" not in seen_statuses:
                                problems.append(
                                    "{}: {} links to `Reviewed - no bug found`, which does not appear in coverage.md.".format(
                                        name, gid
                                    )
                                )
                            elif re.match(r"^not production[-\u2013\u2014\s]relevant\b", lower_link) and "not_relevant" not in seen_statuses:
                                problems.append(
                                    "{}: {} links to `Not production-relevant`, which does not appear in coverage.md.".format(
                                        name, gid
                                    )
                                )
                            elif lower_link.startswith("not covered"):
                                if not incomplete:
                                    problems.append(
                                        "{}: {} links to `Not covered`, so Completion must be Incomplete.".format(name, gid)
                                    )
                                if "not_covered" not in seen_statuses:
                                    problems.append(
                                        "{}: {} links to `Not covered`, which does not appear in coverage.md.".format(name, gid)
                                    )

                        for bid in _expand_graph_finding_refs(link):
                            if bid not in index:
                                problems.append("{}: {} references {}, which is not indexed.".format(name, gid, bid))
                            elif covered_findings and bid not in covered_findings:
                                problems.append(
                                    "{}: {} references {}, which is missing from coverage.md.".format(name, gid, bid)
                                )

        if "diff inventory" in headings:
            has_diff_section = True
            diff_body = extract_section(clean_text, "Diff Inventory").strip()
            if not diff_body:
                problems.append("{}: `## Diff Inventory` is empty.".format(name))
            elif tables := parse_tables(diff_body):
                for _, row in checked_rows(
                    tables, DIFF_INVENTORY_COLUMN_SPECS, name, "Diff Inventory", problems, repo=report.repo
                ):
                    diff_rows_count += 1
                    dpath, dstatus, dsurfaces = row["path"], row["status"], row["surfaces"]
                    if is_placeholder_value(dpath):
                        problems.append("{}: Diff Inventory has missing or placeholder path `{}`.".format(name, dpath))
                    elif dpath in seen_diff_paths:
                        problems.append("{}: Diff Inventory lists `{}` twice.".format(name, dpath))
                    else:
                        seen_diff_paths.add(dpath)

                    dstatus_lower = dstatus.lower()
                    if not any(dstatus_lower.startswith(st) for st in CHANGE_STATUSES):
                        problems.append(
                            "{}: Diff Inventory `{}` has unrecognized Change status `{}`.".format(name, dpath, dstatus)
                        )
                    if is_placeholder_value(dsurfaces):
                        problems.append(
                            "{}: Diff Inventory `{}` has empty or placeholder Production surfaces considered.".format(
                                name, dpath
                            )
                        )

        if "verification commands" in headings and not extract_section(clean_text, "Verification Commands").strip():
            problems.append("{}: `## Verification Commands` is empty.".format(name))

        if "dismissed or merged candidates" in headings:
            dismissed_body = extract_section(clean_text, "Dismissed Or Merged Candidates").strip()
            if not dismissed_body:
                problems.append("{}: `## Dismissed Or Merged Candidates` is empty.".format(name))
            elif tables := parse_tables(dismissed_body):
                for _, row in checked_rows(
                    tables, DISMISSED_COLUMN_SPECS, name, "Dismissed Or Merged Candidates", problems, require_rows=True
                ):
                    cand, dec, reason = row["candidate"], row["decision"], row["reason"]
                    if not cand or not dec or not reason:
                        problems.append(
                            "{}: Dismissed Or Merged Candidates row `{}` has an empty cell.".format(
                                name, cand or "<empty>"
                            )
                        )
                    merged_hit = DISMISSED_MERGED_RE.match(dec)
                    if merged_hit:
                        target_bid = merged_hit.group(1)
                        if not target_bid.startswith("B"):
                            problems.append(
                                "{}: Dismissed candidate `{}` uses lowercase `{}` (use `{}`).".format(
                                    name, cand, target_bid, target_bid.upper()
                                )
                            )
                        elif target_bid not in index:
                            problems.append(
                                "{}: Dismissed candidate `{}` merges into {}, which is not indexed.".format(
                                    name, cand, target_bid
                                )
                            )

        if "blind spots" in headings:
            blind_body = extract_section(clean_text, "Blind Spots").strip()
            if not blind_body:
                problems.append("{}: `## Blind Spots` is empty.".format(name))
            elif tables := parse_tables(blind_body):
                for _, row in checked_rows(
                    tables, BLIND_SPOTS_COLUMN_SPECS, name, "Blind Spots", problems, require_rows=True
                ):
                    if not row["area"] or not row["why"] or not row["resolve"]:
                        problems.append(
                            "{}: Blind Spots row `{}` has an empty cell.".format(name, row["area"] or "<empty>")
                        )

    for section in REQUIRED_EVIDENCE_SECTIONS:
        if section.lower() not in combined_headings:
            problems.append("evidence.md: missing required section `## {}`.".format(section))

    if graph_ids:
        nums = sorted(int(gid[1:]) for gid in graph_ids)
        if nums != list(range(1, len(nums) + 1)):
            problems.append(
                "evidence.md: Behavior Graph Deltas IDs must be consecutive (G1..G{}), got {}.".format(
                    len(nums), ", ".join("G{}".format(n) for n in nums)
                )
            )

    if has_diff_section and changed_files is not None and diff_rows_count != changed_files:
        problems.append(
            "evidence.md: Diff Inventory has {} rows, but README.md Changed files says {}.".format(
                diff_rows_count, changed_files
            )
        )
    return seen_diff_paths


def inspect_report(report, *, legacy=False):
    legacy_rows = LegacyCoverage() if legacy else None
    problems = []
    index, incomplete, changed_files, mode = check_readme(report, report.readme, problems, legacy)
    check_cards(report, index, problems, legacy)
    coverage_rows, covered_findings, seen_statuses = check_coverage(report, index, incomplete, problems, legacy_rows)
    paths = check_evidence(report, index, incomplete, changed_files, covered_findings, seen_statuses, problems, legacy_rows)
    findings = {key: item["severity"] for key, item in index.items()}
    return Inspection(problems, findings, coverage_rows, paths, mode)


def check(report):
    try:
        result = inspect_report(ReportPages.capture(report))
    except (OSError, ValueError) as exc:
        return [str(exc)], 0, 0
    return result.problems, len(result.findings), result.coverage_rows


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip())
        return 2
    report = Path(argv[1])
    if not (report / "README.md").is_file():
        print("{} is not a Bugbot report directory: README.md is missing.".format(report))
        return 2
    problems, findings, rows = check(report)
    if problems:
        for problem in problems:
            print(problem)
        return 1
    print("OK: {} findings, {} coverage rows.".format(findings, rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
