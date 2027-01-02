"""Markdown parsing shared by the two review evidence formats."""

import re
from pathlib import PurePosixPath

FENCE_OPEN = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
SEPARATOR = re.compile(r"^\|(\s*:?-+:?\s*\|)+$")
COMPLETION_RE = re.compile(r"^(Complete|Incomplete)(?:\b|$)")
COV_NOT_COVERED_RE = re.compile(r"^Not covered$", re.IGNORECASE)
MD_LINK_RE = re.compile(r"\[((?:[^\[\]]|\[[^\[\]]*\])*)\]\(([^)]+)\)")
CLUSTER_COLUMN_SPECS = (
    ("cluster", ("cluster", "id"), 0),
    ("findings", ("findings", "ids"), 1),
    ("mechanism", ("mechanism", "root"), 2),
    ("remedy", ("remedy", "action", "decision"), 3),
)


def card_label_re(labels_pattern, capture_rest=False):
    tail = r"(?:\s+(.*)|\s*)$" if capture_rest else r"(?:\s|$)"
    return re.compile(
        r"^\s*(?:(?:#{2,6}\s+)(?:\*\*)?(?:" + labels_pattern + r")(?:\*\*)?:?"
        r"|(?:[-*]\s+)?(?:\*\*)?(?:" + labels_pattern + r")(?:\*\*)?:(?:\*\*)?)" + tail,
        re.IGNORECASE,
    )


def plain(text):
    """Strip Markdown links, backticks, and emphasis so cells compare as plain tokens."""
    text = MD_LINK_RE.sub(r"\1", text)
    return text.replace("`", "").replace("*", "").strip()


def iter_fence_lines(text):
    """Yield `(line, in_fence)` for each line, skipping fence delimiter lines themselves."""
    fence_char, fence_len = None, 0
    for line in text.splitlines():
        if fence_char is None:
            match = FENCE_OPEN.match(line)
            if match and not (match.group(1)[0] == "`" and "`" in match.group(2)):
                fence_char, fence_len = match.group(1)[0], len(match.group(1))
                continue
            yield line, False
        elif re.match(r"^\s*" + re.escape(fence_char) + "{" + str(fence_len) + r",}\s*$", line):
            fence_char, fence_len = None, 0
        else:
            yield line, True


def strip_fenced_blocks(text):
    """Remove fenced code blocks (backtick or tilde) from Markdown text."""
    if "```" not in text and "~~~" not in text:
        return text
    return "\n".join(line for line, in_fence in iter_fence_lines(text) if not in_fence)


def extract_section(clean_text, section_name):
    """Return lines belonging to a `## <section_name>` section up to the next level 1-2 heading."""
    target, out, in_section = section_name.strip().lower(), [], False
    for line in clean_text.splitlines():
        heading = re.match(r"^(#{1,2})\s+(.+?)\s*$", line)
        if heading:
            if in_section:
                break
            if len(heading.group(1)) == 2 and heading.group(2).rstrip("#").strip().lower() == target:
                in_section = True
            continue
        if in_section:
            out.append(line)
    return "\n".join(out)


def split_table_line(line):
    """Split a Markdown pipe row while preserving empty trailing cells and escaped pipes."""
    s = line.strip().replace("\\|", "\0")
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [cell.replace("\0", "|").strip() for cell in s.split("|")]


def parse_tables(text, section=None):
    """Return [(headers, raw_rows), ...] for Markdown tables, ignoring fenced code blocks."""
    clean = strip_fenced_blocks(text)
    body = extract_section(clean, section) if section is not None else clean
    tables, lines, i = [], body.splitlines(), 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("|") and i + 1 < len(lines) and SEPARATOR.match(lines[i + 1].strip()):
            headers = [plain(c) for c in split_table_line(line)]
            rows = []
            i += 2
            while i < len(lines):
                row_line = lines[i].strip()
                if not row_line.startswith("|") or SEPARATOR.match(row_line):
                    break
                rows.append(split_table_line(row_line))
                i += 1
            tables.append((headers, rows))
        else:
            i += 1
    return tables


def field(text, name, *, prose=False):
    """Read a bullet value. Keep inline Markdown and operators intact in free text."""
    key = re.escape(name)
    pattern = rf"^[^\S\n]*-[^\S\n]*(?:\*\*{key}:\*\*|\*\*{key}\*\*:|{key}:)[^\S\n]*(.+)$"
    match = re.search(pattern, strip_fenced_blocks(text), re.MULTILINE)
    if not match:
        return ""
    value = match.group(1).strip()
    whole_ticked = re.fullmatch(r"`([^`]+)`", value)
    if whole_ticked:
        return whole_ticked.group(1).strip()
    return value if prose else plain(value)


def inventory_path(raw, repo):
    """A link label may show only a filename. Resolve local targets against the recorded root only."""
    value = raw
    link = MD_LINK_RE.fullmatch(raw)
    if link:
        target = normalize_link_target(link[2])
        value = target if target and "://" not in target else link[1]
    ticked = re.fullmatch(r"`([^`]+)`", value)
    if ticked:
        value = ticked[1]
    if not value:
        return ""
    path = PurePosixPath(value)
    if repo and path.is_absolute() and path.is_relative_to(repo):
        path = path.relative_to(repo)
    return str(path)


def normalize_link_target(target):
    cleaned = target.strip().split("#", 1)[0].strip()
    return cleaned[2:] if cleaned.startswith("./") else cleaned


def resolve_columns(headers, specs):
    """Resolve logical column indices from header names, falling back to positional indices."""
    lowered = [h.lower() for h in headers]
    resolved, used = {}, set()
    for name, keywords, _ in specs:
        idx = next((i for i, h in enumerate(lowered) if i not in used and any(kw in h for kw in keywords)), None)
        if idx is not None:
            resolved[name] = idx
            used.add(idx)
    for name, _, default_idx in specs:
        if name not in resolved:
            idx = default_idx if default_idx not in used else next((i for i in range(len(headers)) if i not in used), default_idx)
            resolved[name] = idx
            used.add(idx)
    return resolved


def _closes_angle_group(value, start, next_entry):
    """Return True if `<` at `start` starts a balanced generic/tag closed by `>` before an entry boundary."""
    n = len(value)
    if start + 1 >= n or not re.match(r"[A-Za-z_$\[({]", value[start + 1]):
        return False
    angle, paren, bracket, brace = 1, 0, 0, 0
    for j in range(start + 1, n):
        ch = value[j]
        if ch == "(":
            paren += 1
        elif ch == ")":
            paren -= 1
        elif ch == "[":
            bracket += 1
        elif ch == "]":
            bracket -= 1
        elif ch == "{":
            brace += 1
        elif ch == "}":
            brace -= 1
        if paren < 0 or bracket < 0 or brace < 0:
            return False

        if paren == 0 and bracket == 0 and brace == 0:
            if ch == ";" or ch == "\u2014":
                return False
            if ch == "," and next_entry.match(value[j + 1 :]):
                return False
            if ch in ("-", "\u2013") and value[j - 1].isspace():
                k = j
                while k < n and value[k] in ("-", "\u2013", "\u2014"):
                    k += 1
                if k == n or value[k].isspace():
                    return False

        if ch == "<" and j + 1 < n and re.match(r"[A-Za-z_$\[({]", value[j + 1]):
            angle += 1
        elif ch == ">" and value[j - 1] not in ("=", "-") and not (j + 1 < n and value[j + 1] == "="):
            angle -= 1
            if angle == 0:
                return paren == 0 and bracket == 0 and brace == 0
    return False


def parse_must_review_entries(value, next_entry, delimiter, prefix):
    """Split a Must-review now value into `(entry, head_tokens)` pairs, preserving nested/prose commas."""
    entries, buf = [], []
    paren = angle = bracket = brace = 0
    in_desc = False
    n = len(value)
    for i, ch in enumerate(value):
        if ch == "(":
            paren += 1
        elif ch == ")":
            paren = max(0, paren - 1)
        elif ch == "[":
            bracket += 1
        elif ch == "]":
            bracket = max(0, bracket - 1)
        elif ch == "{":
            brace += 1
        elif ch == "}":
            brace = max(0, brace - 1)
        elif ch == "<" and _closes_angle_group(value, i, next_entry):
            angle += 1
        elif ch == ">" and angle > 0 and not (i > 0 and value[i - 1] in ("=", "-")) and not (i + 1 < n and value[i + 1] == "="):
            angle -= 1

        top_level = paren == 0 and angle == 0 and bracket == 0 and brace == 0
        if top_level and ch == ";":
            chunk = "".join(buf).strip()
            if chunk:
                entries.append(chunk)
            buf, in_desc = [], False
            continue
        if top_level and ch == "," and (not in_desc or next_entry.match(value[i + 1 :])):
            chunk = "".join(buf).strip()
            if chunk:
                entries.append(chunk)
            buf, in_desc = [], False
            continue
        if top_level and (
            ch == ":"
            or (ch in ("-", "\u2013", "\u2014") and i > 0 and value[i - 1].isspace())
            or (ch == "\u2014" and not re.match(r"\s*(?i:" + prefix + r")\d+\b", value[i + 1 :]))
        ):
            in_desc = True
        buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        entries.append(tail)

    parsed = []
    for raw_entry in entries:
        cleaned = re.sub(r"^(?:and|or)\s+", "", raw_entry, flags=re.IGNORECASE).strip()
        head = re.split(delimiter, cleaned, maxsplit=1)[0].strip()
        tokens = [t for t in re.split(r"(?:\s*(?:/|&|\band\b|\bor\b)\s*|\s+)", head, flags=re.IGNORECASE) if t]
        parsed.append((cleaned, tokens))
    return parsed


def find_placeholder_matches(clean_text, patterns):
    found = []
    for pattern in patterns:
        for match in pattern.finditer(clean_text):
            if match.group(0) not in found:
                found.append(match.group(0))
    return found


def checked_rows(tables, specs, name, label, problems, *, require_rows=False, repo=""):
    """Validate row widths and map both evidence formats using the same column resolution."""
    count = 0
    for headers, rows in tables:
        if len(headers) < len(specs):
            problems.append(f"{name}: {label} must have at least {len(specs)} columns.")
            continue
        columns = resolve_columns(headers, specs)
        minimum = max(columns.values()) + 1
        for raw in rows:
            count += 1
            if len(raw) < minimum:
                problems.append(f"{name}: row `{plain(raw[0])}` has fewer than {minimum} columns.")
                continue
            if len(raw) > len(headers):
                problems.append(
                    f"{name}: row `{plain(raw[0])}` has {len(raw)} columns, expected {len(headers)} "
                    "(escape literal `|` as `\\|`)."
                )
                continue
            yield raw, {
                key: inventory_path(raw[idx], repo) if key == "path" else plain(raw[idx])
                for key, idx in columns.items()
            }
    if require_rows and count == 0:
        problems.append(f"{name}: {label} has no rows.")


def iter_ledger_rows(report, ledger_name, specs, label, problems, placeholder_patterns=()):
    """Yield validated rows from the single ledger and all split parts."""
    parts = report.ledger_parts(ledger_name)
    if not parts:
        problems.append(f"{ledger_name}.md (or {ledger_name}/*.md) is missing.")
    for path in parts:
        name = path.relative_to(report.root).as_posix()
        clean = strip_fenced_blocks(report.text(path))
        for token in find_placeholder_matches(clean, placeholder_patterns):
            problems.append(f"{name}: contains unfilled template placeholder `{token}`.")
        for _, mapped in checked_rows(
            parse_tables(clean), specs, name, label, problems, require_rows=True, repo=report.repo
        ):
            yield name, mapped


def card_field_has_content(raw_card, label, any_label):
    """Return True if a finding file defines `label` with non-empty content."""
    label_re = card_label_re(re.escape(label), capture_rest=True)
    collecting = False
    for line, in_fence in iter_fence_lines(raw_card):
        if in_fence:
            if collecting and line.strip():
                return True
            continue
        if collecting:
            if re.match(r"^\s*#{1,6}\s+", line) or any_label.match(line):
                return False
            stripped = re.sub(r"^\s*[-*]\s*", "", line).strip()
            if stripped and stripped != "``":
                return True
            continue
        match = label_re.match(line)
        if match:
            inline = (match.group(1) or "").strip()
            if inline and inline != "``":
                return True
            collecting = True
    return False
