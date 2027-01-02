"""One literal repository-relative scope for Git, filesystem walks and saved rounds."""

import posixpath
from pathlib import PurePosixPath, PureWindowsPath

DEFAULT_EXCLUDES = ("tmp/reviews",)


def _prefix(raw):
    # Resolve dot segments lexically. Resolving symlinks would probe the excluded path.
    if not isinstance(raw, str) or raw != raw.strip() or "\\" in raw or "\0" in raw or PureWindowsPath(raw).drive:
        raise ValueError(f"Expected an unambiguous --exclude path with '/' separators, got {raw!r}.")
    path = posixpath.normpath(raw)
    if path in (".", "..") or path.startswith(("/", "../")) or path != path.strip() or PureWindowsPath(path).drive:
        raise ValueError(f"Expected a repository-relative --exclude path below the root, got {raw!r}.")
    return path


def exclude_prefixes(extra, omit_defaults=False):
    """Return the canonical scope persisted by begin and compared across rounds."""
    if extra is not None and not isinstance(extra, (list, tuple)):
        raise ValueError("Expected a list of --exclude paths.")
    paths = {_prefix(raw) for raw in extra or ()}
    if not omit_defaults:
        paths.update(DEFAULT_EXCLUDES)
    # A descendant already covered by a directory does not change the scope.
    return sorted(p for p in paths if not any(str(parent) in paths for parent in PurePosixPath(p).parents))


class ReviewPaths:
    """Share the same literal pathspec between capture, both comparisons and status."""

    def __init__(self, extra=None, omit_defaults=False):
        self.prefixes = exclude_prefixes(extra, omit_defaults)
        self.git = ["--", ".", *(f":(top,literal,exclude){path}" for path in self.prefixes)]
