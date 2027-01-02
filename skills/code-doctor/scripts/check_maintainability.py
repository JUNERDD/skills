#!/usr/bin/env python3
"""Check that a Thermobot report directory is internally consistent.

Usage: python3 check_maintainability.py <report-dir>

Confirms that the README contract, findings index, finding cards, severity
counts, recommendation, and ledgers agree with one another. It cannot judge
whether the review itself was complete; that stays with the reviewer.
Prints OK and exits 0 when consistent, prints one problem per line and exits 1
otherwise, and exits 2 when the path is not a report directory.
"""

import re
import sys
from pathlib import Path

from report_markdown import (
    CLUSTER_COLUMN_SPECS,
    COMPLETION_RE,
    COV_NOT_COVERED_RE,
    MD_LINK_RE,
    card_field_has_content,
    card_label_re,
    field,
    find_placeholder_matches,
    iter_ledger_rows,
    normalize_link_target,
    parse_must_review_entries,
    parse_tables,
    plain,
    resolve_columns,
    strip_fenced_blocks,
)
from report_source import ID_SUFFIX, MODES, REVIEW_ID, Inspection, ReportPages, review_mode

SEVERITIES = ("Blocker", "Major", "Minor", "Question")
FILE_CLASSES = frozenset(("source", "test", "config", "docs", "generated", "vendored"))
REQUIRED_README_SECTIONS = ("Report Contract", "Scope", "Review Snapshot", "Findings Index", "Ledgers")
SNAPSHOT_FIELDS = ("Reviewed HEAD", "Input fingerprint", "Snapshot consistency")
COMMON_CARD_FIELDS = ("Surface", "Look here first", "Confidence", "Impact", "Structural failure", "Evidence")
ALL_CARD_LABELS = COMMON_CARD_FIELDS + ("Simpler path", "Needed context")

REPORT_ID_RE = re.compile("tb" + ID_SUFFIX)
COUNTS_RE = re.compile(r"^Blocker\s*(\d+)\s*\|\s*Major\s*(\d+)\s*\|\s*Minor\s*(\d+)\s*\|\s*Question\s*(\d+)$")
CARD_HEADING_RE = re.compile(r"^#\s+(F\d+)\s+(?:`(\w+)`|\[(\w+)\]|(\w+))(?:\s|$|[-\u2013\u2014:])")

COV_FINDING_RE = re.compile(r"^(?i:Finding)\s+(F\d+(?:\s*,\s*F\d+)*)$")
COV_MERGED_RE = re.compile(r"^(?i:Merged into)\s+(F\d+)$")
COV_REVIEWED_RE = re.compile(r"^Reviewed\s*[-\u2013\u2014]\s*no issue$", re.IGNORECASE)
COV_INTENTIONAL_RE = re.compile(r"^Intentional exception$", re.IGNORECASE)
COV_NOT_RELEVANT_RE = re.compile(r"^Not review-relevant$", re.IGNORECASE)
COV_SOURCE_REF_RE = re.compile(r"(?i:discovered from)\s+(F\d+(?:\s*,\s*F\d+)*)\b")

THRESHOLD_RE = re.compile(r"^(under 350|crossed 350|already over 350|excluded)$", re.IGNORECASE)
FILE_FINDING_ANY_RE = re.compile(r"\b(?i:Finding|Merged into)\s+(F\d+(?:\s*,\s*F\d+)*)\b")
FILE_FINDING_SEG_RE = re.compile(r"^(?i:Finding|Merged into)\s+(F\d+(?:\s*,\s*F\d+)*)(?:\b|$)")
FILE_WAIVED_RE = re.compile(r"^waived\s*[-\u2013\u2014:]\s*\S", re.IGNORECASE)
FILE_EXCLUDED_RE = re.compile(r"^excluded\s*[-\u2013\u2014:]\s*\S", re.IGNORECASE)
FILE_REVIEWED_RE = re.compile(r"^reviewed\s*[-\u2013\u2014]\s*no issue\b", re.IGNORECASE)
FILE_NOT_COVERED_RE = re.compile(r"^not covered(?:\s*[-\u2013\u2014:]|\s*$)", re.IGNORECASE)
FILE_NOT_COVERED_REASON_RE = re.compile(r"^not covered\s*[-\u2013\u2014:]\s*\S", re.IGNORECASE)

TEMPLATE_ANGLE_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_])<(?:random-id|report-dir|skill-folder|sha|hash|digest|commit-sha"
    r"|reason|blocker(?:\s+and\s+next\s+step)?|diagnosis|decision)>"
)
_UPPER_HEAD_RE = r"(?:(?i:and|or)\s+)?F\d+(?:(?:\s*(?:/|&|(?i:\band\b|\bor\b))\s*|\s+)[Ff]\d+)*"
_ANY_HEAD_RE = r"(?:(?i:and|or)\s+)?[Ff]\d+(?:(?:\s*(?:/|&|(?i:\band\b|\bor\b))\s*|\s+)[Ff]\d+)*"
_NEXT_DESC_DELIM_RE = r"(?:\s+[-\u2013\u2014]+(?:\s|$)|\u2014(?!\s*[Ff]\d+\b)|\s*[:(])"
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
    re.compile(r"tb-YYYYMMDD-<[^>]+>", re.IGNORECASE),
    re.compile(r"\bsha256-\.\.\.", re.IGNORECASE),
    re.compile(
        r"\[(?:absolute(?:\s+or\s+repository-relative)?\s+path\]"
        r"|Blocker,\s*Major,\s*Minor,\s*or\s*Question\]"
        r"|Complete within reviewed scope\s*\||Block\s*\|\s*Changes requested"
        r"|HEAD\s*\|\s*(?:merge-base|commit SHA)"
        r"|None\s*\|\s*settled intent|None found\s*\||None\s*\|\s*inferred scope"
        r"|one sentence|top 1-3 F#|high\s*(?:\||,)\s*medium|short phrase,"
        r"|If no findings exist,|Include when two or more findings|candidate count by status\]"
        r"|file count;\s*files (?:over|>=) 350 lines\]"
        r"|read-only command|working tree\s*\||one-line risk)",
        re.IGNORECASE,
    ),
)

COVERAGE_PLACEHOLDER_PATTERNS = (
    re.compile(r"(?<![A-Za-z0-9_])<(?:reason|blocker(?:\s+and\s+next\s+step)?|random-id)>"),
    re.compile(
        r"\[(?:area or candidate\]|initial inventory,\s*discovered from F#"
        r"|file or entry-point links\]|Finding F#,"
        r"|concrete structural conclusion,|short conclusion,\s*or blocker)",
        re.IGNORECASE,
    ),
)

FILES_PLACEHOLDER_PATTERNS = (
    re.compile(r"(?<![A-Za-z0-9_])<(?:reason|blocker(?:\s+and\s+next\s+step)?|diagnosis|decision)>"),
    re.compile(
        r"\[(?:source,\s*test,\s*config,"
        r"|under 350,\s*crossed 350,|diagnosis;\s*Finding F#)",
        re.IGNORECASE,
    ),
)

CARD_PLACEHOLDER_PATTERNS = (
    re.compile(r"\[Short title\]", re.IGNORECASE),
    re.compile(r"\[Blocker,\s*Major,\s*Minor,\s*or\s*Question\]", re.IGNORECASE),
    re.compile(r"/abs/path/(?:file|other)\.ts\b"),
    re.compile(
        r"\[(?:file,\s*module,\s*component,\s*API,|high,\s*medium,\s*or\s*low"
        r"|one or two sentences:|simpler model,\s*canonical owner,"
        r"|what the reviewed change does instead|one to three sentences:"
        r"|the intent,\s*ownership,\s*or\s*constraint|file:line pointers,)",
        re.IGNORECASE,
    ),
)

COVERAGE_COLUMN_SPECS = (
    ("area", ("area", "candidate"), 0),
    ("source", ("source",), 1),
    ("entry", ("entry",), 2),
    ("status", ("status",), 3),
    ("evidence", ("evidence", "next step"), 4),
)

FILES_COLUMN_SPECS = (
    ("path", ("path", "file"), 0),
    ("cls", ("class",), 1),
    ("baseline", ("baseline", "base"), 2),
    ("current", ("current", "now"), 3),
    ("threshold", ("threshold",), 4),
    ("decision", ("boundary", "decision"), 5),
)


FINGERPRINT_VALID_RE = re.compile(
    r"^(?:n/a\b)|(?:(?i:sha-?256)[:\-\s]+[0-9a-f]{8,64}|\b[0-9a-f]{40,64}\b|\b[0-9a-f]{7,64}\b.*?\b[0-9a-f]{7,64}\b)",
    re.IGNORECASE,
)


ANY_CARD_LABEL_RE = card_label_re("|".join(re.escape(lbl) for lbl in ALL_CARD_LABELS))


def is_placeholder_value(val):
    if not val or re.fullmatch(r"\[[^\[\]]+\]", val) or TEMPLATE_ANGLE_TOKEN_RE.search(val):
        return True
    if re.fullmatch(r"sha256-\.\.\.?", val, re.IGNORECASE):
        return True
    return val.lower() in ("tbd", "todo", "xxx")


def expected_recommendation(severities, incomplete):
    if "Blocker" in severities:
        return "Block"
    if "Major" in severities:
        return "Changes requested"
    if "Question" in severities or incomplete:
        return "Discuss"
    if "Minor" in severities:
        return "Pass with caveat"
    return "Pass"


def check_readme(report, readme_clean, problems):
    """Validate README.md contract fields, index table, counts, recommendation, and links."""
    headings = {m.group(1).rstrip("#").strip().lower() for m in re.finditer(r"^##\s+(.+?)\s*$", readme_clean, re.MULTILINE)}
    for section in REQUIRED_README_SECTIONS:
        if section.lower() not in headings:
            problems.append("README.md: missing required section `## {}`.".format(section))

    if field(readme_clean, "Report type") != "thermobot":
        problems.append("README.md: Report type is not `thermobot`.")

    report_id = field(readme_clean, "Report ID")
    if not REPORT_ID_RE.fullmatch(report_id):
        problems.append("README.md: Report ID `{}` must match `tb-YYYYMMDD-<random-id>`.".format(report_id))

    review_date = field(readme_clean, "Review date")
    if review_date:
        if "YYYY-MM-DD" in review_date:
            problems.append("README.md: Review date contains unfilled template placeholder `YYYY-MM-DD`.")
        elif not re.fullmatch(r"\d{4}-\d{2}-\d{2}", review_date):
            problems.append("README.md: Review date `{}` must match `YYYY-MM-DD`.".format(review_date))

    report_dir = field(readme_clean, "Report directory")
    if report_dir and "YYYY-MM-DD" in report_dir:
        problems.append("README.md: Report directory contains unfilled template placeholder `YYYY-MM-DD`.")

    for snap_field in SNAPSHOT_FIELDS:
        if is_placeholder_value(field(readme_clean, snap_field)):
            problems.append("README.md: {} is missing or an unfilled placeholder.".format(snap_field))

    fingerprint_val = field(readme_clean, "Input fingerprint")
    if not is_placeholder_value(fingerprint_val) and not FINGERPRINT_VALID_RE.search(fingerprint_val):
        problems.append(
            "README.md: Input fingerprint `{}` must include a SHA-256 hex digest (`sha256-<hex>`) or `N/A for pasted code`.".format(
                fingerprint_val
            )
        )

    scope_reviewed = field(readme_clean, "Scope reviewed")
    mode = review_mode(scope_reviewed)
    if mode not in MODES:
        problems.append(f"README.md: Unrecognized Scope reviewed `{scope_reviewed}`.")
    if mode == "repair delta":
        parent_report = field(readme_clean, "Parent report")
        if not REVIEW_ID.fullmatch(parent_report):
            problems.append(
                "README.md: Parent report `{}` is required for post-fix delta reports and must match `tb-YYYYMMDD-<random-id>` or a valid cd/bb or bb+tb parent.".format(
                    parent_report
                )
            )
        if is_placeholder_value(field(readme_clean, "Inherited settlements", prose=True)):
            problems.append(
                "README.md: Inherited settlements is required for post-fix delta reports and cannot be empty or a placeholder."
            )

    completion = field(readme_clean, "Completion")
    if not COMPLETION_RE.match(completion):
        problems.append("README.md: Completion must start with `Complete` or `Incomplete`.")
    incomplete = completion.startswith("Incomplete")

    index = {}
    for headers, raw_rows in parse_tables(readme_clean, section="Findings Index"):
        for raw_cells in raw_rows:
            cells = [plain(c) for c in raw_cells]
            if len(cells) < 2:
                problems.append("README.md: Findings Index row `{}` has fewer than 2 columns.".format(" | ".join(cells)))
                continue
            if len(cells) > len(headers):
                problems.append(
                    "README.md: Findings Index row `{}` has {} columns, expected {} (escape literal `|` as `\\|`).".format(
                        cells[0], len(cells), len(headers)
                    )
                )
                continue
            fid, sev = cells[0], cells[1]
            if not re.fullmatch(r"F\d+", fid):
                problems.append("README.md: Findings Index has malformed finding ID `{}`.".format(fid))
                continue
            link_match = re.search(r"\[[^\]]*\]\(([^)]+)\)", raw_cells[0])
            if link_match:
                target = normalize_link_target(link_match.group(1))
                expected_target = "findings/{}.md".format(fid)
                if target != expected_target:
                    problems.append("README.md: {} links to `{}`, expected `{}`.".format(fid, target, expected_target))
            if sev not in SEVERITIES:
                problems.append("README.md: {} has unknown severity `{}`.".format(fid, sev))
            if fid in index:
                problems.append("README.md: {} is indexed twice.".format(fid))
            else:
                index[fid] = sev

    if index:
        nums = sorted(int(fid[1:]) for fid in index)
        if nums != list(range(1, len(nums) + 1)):
            problems.append(
                "README.md: Findings Index IDs must be consecutive (F1..F{}), got {}.".format(
                    len(nums), ", ".join("F{}".format(n) for n in nums)
                )
            )

    if "remedy / subsumption clusters" in headings:
        for headers, raw_rows in parse_tables(readme_clean, section="Remedy / Subsumption Clusters"):
            if len(headers) < 2:
                problems.append("README.md: Remedy / Subsumption Clusters table must have at least 2 columns.")
                continue
            cols = resolve_columns(headers, CLUSTER_COLUMN_SPECS)
            f_idx = cols["findings"]
            for raw_cells in raw_rows:
                cells = [plain(c) for c in raw_cells]
                if len(cells) <= f_idx:
                    continue
                findings_cell = cells[f_idx]
                for lower_hit in re.finditer(r"\bf\d+\b", findings_cell):
                    problems.append(
                        "README.md: Remedy / Subsumption Clusters has lowercase finding ID `{}` (use `{}`).".format(
                            lower_hit.group(0), lower_hit.group(0).upper()
                        )
                    )
                for f_hit in re.finditer(r"\bF\d+\b", findings_cell):
                    if f_hit.group(0) not in index:
                        problems.append(
                            "README.md: Remedy / Subsumption Clusters references {}, which is not indexed.".format(
                                f_hit.group(0)
                            )
                        )

    must_review = field(readme_clean, "Must-review now")
    if is_placeholder_value(must_review):
        problems.append("README.md: Must-review now is missing or an unfilled placeholder.")
    elif not re.fullmatch(r"none(?:\s*\([^)]*\))?\.?", must_review, re.IGNORECASE):
        parsed_entries = parse_must_review_entries(must_review, MUST_REVIEW_NEXT_ENTRY_RE, _NEXT_DESC_DELIM_RE, "F")
        if not parsed_entries:
            problems.append("README.md: Must-review now must list finding IDs or `None`.")
        for entry, tokens in parsed_entries:
            if not tokens:
                problems.append(
                    "README.md: Must-review now entry `{}` must start with a finding ID (such as `F1`) or be `None`.".format(
                        entry
                    )
                )
                continue
            for token in tokens:
                if not re.fullmatch(r"[Ff]\d+", token):
                    problems.append(
                        "README.md: Must-review now entry `{}` contains non-finding token `{}` (expected finding IDs like `F1` or `None`).".format(
                            entry, token
                        )
                    )
                    continue
                if not token.startswith("F"):
                    problems.append(
                        "README.md: Must-review now has malformed lowercase finding ID `{}` (use `{}`).".format(
                            token, token.upper()
                        )
                    )
                if token.upper() not in index:
                    problems.append("README.md: Must-review now references {}, which is not indexed.".format(token))

    counts = COUNTS_RE.match(field(readme_clean, "Findings count"))
    if not counts:
        problems.append("README.md: Findings count line is missing or malformed.")
    else:
        for severity, stated in zip(SEVERITIES, counts.groups()):
            actual = sum(1 for value in index.values() if value == severity)
            if int(stated) != actual:
                problems.append("README.md: Findings count says {} {}, the index has {}.".format(severity, stated, actual))

    expected = expected_recommendation({s for s in index.values() if s in SEVERITIES}, incomplete)
    rec = field(readme_clean, "Recommendation")
    if rec != expected:
        problems.append("README.md: Recommendation is `{}`, the mapping gives `{}`.".format(rec, expected))

    readme_links = {normalize_link_target(m.group(2)) for m in MD_LINK_RE.finditer(readme_clean)}
    for ledger_name in ("coverage", "files"):
        for part in report.files(ledger_name):
            rel = part.relative_to(report.root).as_posix()
            if rel not in readme_links:
                problems.append(f"README.md: split ledger `{rel}` is not linked from README.md.")

    for token in find_placeholder_matches(readme_clean, README_PLACEHOLDER_PATTERNS):
        problems.append("README.md: contains unfilled template placeholder `{}`.".format(token))

    return index, incomplete, mode


def check_cards(report, index, problems):
    """Validate findings/F<n>.md cards against the README index and card contract."""
    cards = {}
    for path in report.files("findings"):
        raw_card = report.text(path)
        clean_card = strip_fenced_blocks(raw_card)
        heading = next((line.strip() for line in clean_card.splitlines() if line.lstrip().startswith("# ")), "")
        match = CARD_HEADING_RE.match(heading)
        if not match or match.group(1) != path.stem:
            problems.append("findings/{}: heading must start with `# {} <Severity>`.".format(path.name, path.stem))
            severity = None
        else:
            severity = match.group(2) or match.group(3) or match.group(4)
            if severity not in SEVERITIES:
                problems.append("findings/{}: unknown severity `{}`.".format(path.name, severity))
            cards[match.group(1)] = severity

        required = list(COMMON_CARD_FIELDS)
        if severity == "Question":
            required.append("Needed context")
        elif severity in ("Blocker", "Major", "Minor"):
            required.append("Simpler path")

        for label in required:
            if not card_field_has_content(raw_card, label, ANY_CARD_LABEL_RE):
                problems.append("findings/{}: missing or empty `{}` section.".format(path.name, label))
        for token in find_placeholder_matches(clean_card, CARD_PLACEHOLDER_PATTERNS):
            problems.append("findings/{}: contains unfilled template placeholder `{}`.".format(path.name, token))

    for fid, severity in index.items():
        if fid not in cards:
            problems.append("README.md: {} is indexed but findings/{}.md is missing.".format(fid, fid))
        elif cards[fid] != severity:
            problems.append("findings/{}.md: severity `{}` differs from the index (`{}`).".format(fid, cards[fid], severity))
    for fid in cards:
        if fid not in index:
            problems.append("findings/{}.md: card is missing from the README index.".format(fid))


def check_coverage(report, index, incomplete, problems):
    """Validate coverage.md / coverage/*.md rows and reverse finding coverage."""
    coverage_rows, covered_findings = 0, set()
    has_parts = bool(report.ledger_parts("coverage"))

    for name, row in iter_ledger_rows(
        report, "coverage", COVERAGE_COLUMN_SPECS, "coverage ledger", problems, COVERAGE_PLACEHOLDER_PATTERNS
    ):
        coverage_rows += 1
        area, source, status, evidence = row["area"], row["source"], row["status"], row["evidence"]

        for src_match in COV_SOURCE_REF_RE.finditer(source):
            for fid in (f.strip() for f in src_match.group(1).split(",")):
                if fid not in index:
                    problems.append("{}: row `{}` source references {}, which is not indexed.".format(name, area, fid))

        finding_match = COV_FINDING_RE.match(status) or COV_MERGED_RE.match(status)
        if finding_match:
            for fid in (f.strip() for f in finding_match.group(1).split(",")):
                if fid not in index:
                    problems.append("{}: row `{}` points to {}, which is not indexed.".format(name, area, fid))
                else:
                    covered_findings.add(fid)
        elif COV_REVIEWED_RE.match(status):
            if not evidence:
                problems.append("{}: row `{}` is Reviewed - no issue but Evidence / next step is empty.".format(name, area))
        elif COV_INTENTIONAL_RE.match(status):
            if not evidence:
                problems.append(
                    "{}: row `{}` is Intentional exception but Evidence / next step does not name its scope, "
                    "owner, exit trigger, and source.".format(name, area)
                )
        elif COV_NOT_RELEVANT_RE.match(status):
            pass
        elif COV_NOT_COVERED_RE.match(status):
            if not incomplete:
                problems.append("{}: row `{}` is Not covered, so Completion must be Incomplete.".format(name, area))
            if not evidence:
                problems.append("{}: row `{}` is Not covered but Evidence / next step is empty.".format(name, area))
        else:
            problems.append("{}: row `{}` has no recognized status (`{}`).".format(name, area, status))

    if has_parts:
        for fid in index:
            if fid not in covered_findings:
                problems.append("README.md: {} is indexed but not referenced in the coverage ledger.".format(fid))
    return coverage_rows


def check_files(report, index, incomplete, problems):
    """Validate files.md / files/*.md classes, line-count thresholds, and decisions."""
    paths = set()
    for name, row in iter_ledger_rows(
        report, "files", FILES_COLUMN_SPECS, "file inventory", problems, FILES_PLACEHOLDER_PATTERNS
    ):
        file_path, file_class, decision = row["path"], row["cls"], row["decision"]
        baseline_raw, current_raw, threshold_raw = row["baseline"], row["current"], row["threshold"]

        if file_path.lower() == "[path]":
            problems.append("{}: contains unfilled template placeholder `[path]`.".format(name))
        elif not file_path:
            problems.append(f"{name}: missing file path.")
        elif file_path in paths:
            problems.append(f"{name}: file inventory lists `{file_path}` twice.")
        else:
            paths.add(file_path)

        if file_class.lower() not in FILE_CLASSES:
            problems.append("{}: `{}` has unrecognized class `{}`.".format(name, file_path, file_class))

        for col_label, raw_count in (("Baseline lines", baseline_raw), ("Current lines", current_raw)):
            if re.fullmatch(r"\[[^\[\]]+\]", raw_count):
                problems.append("{}: `{}` has unfilled placeholder `{}` in {}.".format(name, file_path, raw_count, col_label))

        threshold_match = THRESHOLD_RE.match(threshold_raw)
        threshold = threshold_match.group(1).lower() if threshold_match else None
        if threshold is None:
            problems.append("{}: `{}` has no recognized threshold (`{}`).".format(name, file_path, threshold_raw))

        if threshold and threshold != "excluded" and re.fullmatch(r"\d+", current_raw):
            current = int(current_raw)
            if re.fullmatch(r"\d+", baseline_raw):
                baseline = int(baseline_raw)
                consistent = (
                    (threshold == "under 350" and current < 350)
                    or (threshold == "crossed 350" and baseline < 350 and current >= 350)
                    or (threshold == "already over 350" and baseline >= 350 and current >= 350)
                )
            else:
                consistent = (
                    (threshold == "under 350" and current < 350)
                    or (threshold in ("crossed 350", "already over 350") and current >= 350)
                )
            if not consistent:
                problems.append(
                    "{}: `{}` has lines {} -> {}, which conflicts with threshold `{}`.".format(
                        name, file_path, baseline_raw, current, threshold
                    )
                )

        for ref_match in FILE_FINDING_ANY_RE.finditer(decision):
            for fid in (f.strip() for f in ref_match.group(1).split(",")):
                if fid not in index:
                    problems.append("{}: `{}` points to {}, which is not indexed.".format(name, file_path, fid))

        segments = [seg.strip() for seg in decision.split(";") if seg.strip()]
        has_finding = any(FILE_FINDING_SEG_RE.match(seg) for seg in segments)
        has_waiver = any(FILE_WAIVED_RE.match(seg) for seg in segments)
        has_excluded = any(FILE_EXCLUDED_RE.match(seg) for seg in segments)
        has_reviewed_ok = any(FILE_REVIEWED_RE.match(seg) for seg in segments)
        has_not_covered = any(FILE_NOT_COVERED_RE.match(seg) for seg in segments)

        if has_not_covered:
            if not incomplete:
                problems.append("{}: `{}` is not covered, so Completion must be Incomplete.".format(name, file_path))
            if not any(FILE_NOT_COVERED_REASON_RE.match(seg) for seg in segments):
                problems.append(
                    "{}: `{}` is not covered and must include a blocker or reason (`not covered - <reason>`).".format(
                        name, file_path
                    )
                )

        if threshold in ("crossed 350", "already over 350") and not (has_finding or has_waiver or has_not_covered):
            problems.append("{}: `{}` is {} but maps to no finding or waiver (or not-covered note).".format(name, file_path, threshold))
        elif threshold == "excluded":
            if has_reviewed_ok:
                problems.append("{}: `{}` is excluded and cannot use `reviewed - no issue`.".format(name, file_path))
            elif not (has_excluded or has_finding or has_not_covered):
                problems.append("{}: `{}` is excluded and needs an `excluded - <reason>`, finding, or not-covered decision.".format(name, file_path))
        elif threshold == "under 350" and not (has_reviewed_ok or has_finding or has_waiver or has_not_covered):
            problems.append("{}: `{}` is under 350 and has no recognized decision.".format(name, file_path))
    return paths


def inspect_report(report):
    problems = []
    index, incomplete, mode = check_readme(report, report.readme, problems)
    check_cards(report, index, problems)
    coverage_rows = check_coverage(report, index, incomplete, problems)
    paths = check_files(report, index, incomplete, problems)
    return Inspection(problems, index, coverage_rows, paths, mode)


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
        print("{} is not a Thermobot report directory: README.md is missing.".format(report))
        return 2
    problems, findings, rows = check(report)
    if problems:
        print("\n".join(problems))
        return 1
    print("OK: {} findings, {} coverage rows.".format(findings, rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
