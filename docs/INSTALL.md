# Installing JUNERDD Skills For Agent Runtimes

Expose every skill from this repository as a direct child of the shared agent
skill directory:

```text
~/.agents/skills/<skill-name> -> <repo>/skills/<skill-name>
```

This flat link farm works with runtimes that only inspect
`~/.agents/skills/*/SKILL.md`. Each link still points at the checkout, so edits
inside an existing skill are visible immediately. A managed reconciliation step
adds, removes, or renames top-level links when the collection structure changes.

Do not install the collection through this older nested layout:

```text
~/.agents/skills/junerdd-skill -> <repo>/skills
```

Some runtimes do not recurse through that extra collection directory.

## Installing Code Doctor

The full collection already includes both Code Doctor and `debug`. If the user
requests Code Doctor without the rest of the collection, install the pair in
the requested scope and skip the collection setup below.

```bash
npx skills@latest add JUNERDD/skills --skill code-doctor --skill debug
```

If the user explicitly requests just one of these skills, keep only its
`--skill` flag. Add `--copy` for runtimes that reject directory symlinks.

## Path Rules

- Keep the source skills in the `JUNERDD/skills` checkout.
- Choose one or more discovery directories for the runtimes you use.
  The first install defaults to `~/.agents/skills`.
- The installer stores its manifest and managed hook snapshot under
  `~/.local/state/junerdd-skills/` by default.

The installer creates one symlink per direct child containing `SKILL.md`. It
does not replace the skill discovery directory itself and does not modify other
skills already installed there. Keep the installation state outside the entire
repository checkout, the selected source tree, and all discovery directories.

## Install Location Policy

Before cloning or linking anything, decide where the local checkout should
live.

- If the user already gave an install path or asked to use the current local
  checkout, use that path.
- If the user did not specify an install location, stop and ask them where they
  want the repository installed.
- If the user explicitly says the agent can choose the install location, use
  `~/.junerdd/JUNERDD-skills` as the default checkout path.

## Discovery Directory Policy

The installer links into `~/.agents/skills` by default. Not every runtime reads
that path. Claude Code discovers only `~/.claude/skills/<skill-name>/SKILL.md`
and project-level `.claude/skills/<skill-name>/SKILL.md`, and exposes no setting
that adds another discovery root. Point the installer at the directory the
runtime actually reads:

```bash
node scripts/sync-skill-links.mjs install --target ~/.claude/skills
```

The installer creates that directory when it is missing, leaves unrelated
entries inside it untouched, and records ownership exactly as it does for the
default target.

### Serving several runtimes

Repeat `--target` to link the same skills into every directory you need. This
serves both `~/.agents/skills` and Claude Code from one installation:

```bash
node scripts/sync-skill-links.mjs install \
  --target ~/.agents/skills \
  --target ~/.claude/skills
```

The managed Git hooks, `sync`, `doctor`, and `uninstall` cover every
installed target. Install and sync check all directories for name collisions
before changing links. If a link change or manifest write fails, the installer
rolls back link changes across directories.

- Use separate real directories. Keep them outside the skill source tree and
  avoid nesting them inside one another.
- The targets you pass replace the installed set. To add one, pass the existing
  targets as well; to drop one, pass only those you want to keep, and its
  managed links are removed.
- `install` without `--target` keeps the installed set, so rerunning it to
  refresh the hooks changes no target.
- `sync`, `doctor`, and `uninstall` need no `--target`. If you pass any, they
  must name the full installed set.
- The installer adopts existing links to the same skills. It points indirect
  links directly at the checkout so removing another target keeps them working.

Only this repository's skills are linked. To expose everything in
`~/.agents/skills` to another runtime, including skills from other sources, and
when that runtime's directory does not exist yet, use one directory symlink
instead of a second target:

```bash
ln -s ~/.agents/skills ~/.claude/skills
```

## Installation

1. Determine the absolute path of this repository.
   - If the agent is already working inside a local checkout of
     `JUNERDD/skills`, use that checkout.
   - Otherwise, follow the install location policy above before cloning
     anything.
   - If the user lets the agent choose the install location, clone
     `https://github.com/JUNERDD/skills.git` to
     `~/.junerdd/JUNERDD-skills` and use that checkout.

2. Confirm that `node` is available. The link manager uses only Node.js
   built-in modules and installs no packages.

3. From the repository checkout, install the flat link farm:

   ```bash
   node scripts/sync-skill-links.mjs install
   ```

   Add `--target <path>` when the runtime reads a different discovery
   directory, or repeat it to serve several, as described in the discovery
   directory policy above.

   The command:

   - validates every `skills/<skill-name>/SKILL.md` and its frontmatter name
   - refuses to overwrite a real directory, file, or unowned symlink
   - creates one top-level directory symlink per skill
   - records ownership in
     `~/.local/state/junerdd-skills/link-install.json`, or below
     `$XDG_STATE_HOME` when set
   - records a checkout-specific identifier and the selected state path in the
     repository's local Git configuration, so another clone cannot uninstall
     this checkout's links
   - removes the old `junerdd-skill` collection symlink only when it points to
     this checkout and the direct links have been verified
   - writes a pinned synchronizer and four managed hooks beside the state file,
     outside the checked-out worktree, then enables that directory through the
     local `core.hooksPath` setting

   Keeping the active hooks and synchronizer outside the checkout means a
   destination branch cannot replace executable hook code during checkout. The
   wrappers also record the current Node executable so they work in Git clients
   with a reduced `PATH`.

4. Verify the installation:

   ```bash
   node scripts/sync-skill-links.mjs doctor
   ```

   A healthy result reports the number of direct skill links and confirms that
   automatic Git synchronization is enabled.

## Existing Git Hooks

The installer reads the effective `core.hooksPath` across system, global, local,
and worktree scopes. It refuses to replace a custom value or hide active hooks
already stored in `.git/hooks`, including hooks reached through a symlinked
directory. If this repository already uses either form, keep it intact and
install the links with:

```bash
node scripts/sync-skill-links.mjs install --no-hooks
```

This leaves automatic synchronization disabled. Run reconciliation manually
after structural changes:

```bash
node scripts/sync-skill-links.mjs sync
```

If you integrate synchronization into an existing hook system, do not execute a
script from the checked-out worktree during checkout. Install a reviewed copy of
the synchronizer at a trusted path outside the checkout and invoke that copy
with `JUNERDD_SKILL_LINKS_REPO_ROOT` set to the current Git top level. Do not
overwrite an existing hook merely to add synchronization.

## Updating

Changes to files inside an existing skill pass through its directory symlink
immediately. The installed Git hooks reconcile structural changes after pulls,
merges, rebases, branch checkouts, and local commits:

- a new skill gets a new top-level link
- a deleted skill loses only its previously managed link
- a renamed skill is treated as one managed removal plus one creation

The hooks run the pinned synchronizer beside the state file. After upgrading
from the single-target installer, run `install` once from your main checkout
to refresh the hooks and migrate the manifest to version 2. Keep any custom
`--state` and `--source` arguments. Omit `--target` to keep your installed
directories. If you manage your own hooks, keep using `--no-hooks` and update
your external synchronizer before migrating. Older synchronizers cannot read
version 2. Running `sync` alone keeps a version 1 manifest compatible with its
existing hooks.

When skill directories are added, removed, or renamed without a following Git
operation, reconcile them explicitly:

```bash
node scripts/sync-skill-links.mjs sync
```

Run the doctor command at any time to detect missing links, ownership drift, a
reintroduced legacy collection link, disabled hooks, or changed/missing managed
hook assets.

With the default source, linked Git worktrees share the main checkout's hooks.
Creating a linked worktree, checking out a branch there or committing there
leaves the main checkout's links alone. Run `sync` and `doctor` in the
installed checkout. To serve a worktree's skills on purpose, run `install`
inside it. The next sync or managed hook in the main checkout moves the links
back.

After the checkout directory is moved, the next sync, install, or managed Git
hook remaps the default repository-relative source. A custom `--source` remains
absolute. Rerunning `install` with a new `--state` path migrates the manifest and
managed hook assets rather than leaving two owners for the same links.

## Uninstalling

From the installed checkout, run:

```bash
node scripts/sync-skill-links.mjs uninstall
```

The command removes only manifest-owned symlinks, in every installed target,
that still point to their recorded source directories. Changed paths and
unrelated skills are preserved. If removing a link fails, earlier link
removals are rolled back before the installer touches the Git configuration.
It also restores the previous local Git hooks configuration when the installer
enabled it, removes its local ownership metadata, and deletes unchanged managed
hook assets before removing the installation state file.

## Runtimes That Reject Directory Symlinks

If a runtime cannot follow top-level directory symlinks, add `--copy` to the
install command for the selected skills. For example, to install Code Doctor
with runtime capture, run

```bash
npx skills@latest add JUNERDD/skills --skill code-doctor --skill debug --copy
```

Copied installs require an explicit reinstall to receive source updates and do
not provide the checkout-backed live synchronization of the link farm.
