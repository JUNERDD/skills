"""Read a review once and keep its evidence and validated scope together."""

import hashlib
import re
import stat
from dataclasses import dataclass, replace
from functools import cached_property
from pathlib import Path

from report_markdown import field, strip_fenced_blocks


@dataclass(frozen=True)
class ReportPages:
    """A lens sees a subtree of the exact Markdown bytes used for the decision digest."""

    root: Path
    pages: dict[Path, bytes]
    directories: set[Path]

    @classmethod
    def capture(cls, root):
        pages, directories = {}, set()
        pending = [root]
        while pending:
            path = pending.pop()
            mode = path.lstat().st_mode
            if stat.S_ISLNK(mode):
                raise ValueError(f"Symbolic links are not allowed in review evidence: {path}")
            if stat.S_ISDIR(mode):
                directories.add(path)
                pending.extend(path.iterdir())
            elif path.name.endswith(".md"):
                if not stat.S_ISREG(mode):
                    raise ValueError(f"Expected a regular report file: {path}")
                pages[path] = path.read_bytes()
        return cls(root, pages, directories)

    def child(self, name):
        return replace(self, root=self.root / name)

    def text(self, path):
        if path not in self.pages:
            raise ValueError(f"Missing review evidence: {path}")
        return self.pages[path].decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")

    @cached_property
    def readme(self):
        return strip_fenced_blocks(self.text(self.root / "README.md"))

    @cached_property
    def repo(self):
        return field(self.readme, "Repository root", prose=True)

    def files(self, folder):
        return sorted(path for path in self.pages if path.parent == self.root / folder)

    def ledger_parts(self, name):
        """A ledger is <name>.md, <name>/*.md, or both."""
        single = self.root / (name + ".md")
        return ([single] if single in self.pages else []) + self.files(name)


def digest_reports(*reports):
    """Preserve the original order and byte-level digest, including supplemental Markdown."""
    digest = hashlib.sha256()
    # A decision persists absolute paths, even when begin received one relative argument.
    for report in sorted(reports, key=lambda item: item.root.resolve()):
        for path, contents in sorted(report.pages.items()):
            digest.update(path.relative_to(report.root).as_posix().encode() + b"\0")
            digest.update(hashlib.sha256(contents).digest())
    return "sha256-" + digest.hexdigest()


@dataclass
class Inspection:
    problems: list[str]
    findings: dict[str, str]
    coverage_rows: int
    paths: set[str]
    mode: str


ID_SUFFIX = r"-\d{8}-[a-z0-9]{4,}"
REVIEW_ID = re.compile(rf"(?:(?:cd|tb){ID_SUFFIX}|bb{ID_SUFFIX}(?:\+tb{ID_SUFFIX})?)")
DIFF_MODES = ("branch changes", "commit range", "uncommitted changes", "staged diff", "repair delta")
MODES = (*DIFF_MODES, "file set", "pasted code")
ALIASES = {"working tree": "uncommitted changes", "branch diff": "branch changes", "post-fix delta": "repair delta"}
MODE_PREFIX = re.compile(r"^(" + "|".join((*MODES, *ALIASES)) + r")\b")


def review_mode(value, target=""):
    """Legacy reports can append a description or identify the staged scope in Reviewed target."""
    match = MODE_PREFIX.match(" ".join(value.lower().split()))
    if not match:
        return ""
    mode = ALIASES.get(match[1], match[1])
    if mode == "uncommitted changes" and re.match(r"staged\b", target, re.IGNORECASE):
        return "staged diff"
    return mode
