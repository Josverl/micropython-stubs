---
name: beads
description: Use for Beads (bd) task tracking, machine or repository setup, fresh-clone bootstrap, missing Dolt remotes, sync failures, and multi-machine collaboration. Also use to find ready work, claim or close tasks, inspect blockers, recover project context, or manage shared work memory.
---

# Beads

Use Beads as the shared project task system. Local plans, scratch files, and personal memories are useful, but they are not the durable source of truth for project work.

## Session Startup

On an existing checkout, run these commands in order, stopping on failure:

```bash
bd prime
bd hooks install
bd hooks list
bd dolt pull
```

If that prints nothing, check whether the repository has an active Beads workspace:

```bash
bd where
```

Hook installation is idempotent and preserves unrelated hook content. Do not
assume hooks are active just because their files exist in a clone.

## Machine Setup and Fresh Clones

Use compatible Beads versions across machines; check `bd version` when
troubleshooting differences. The setup described here was checked with Beads
1.3.1. Embedded Dolt runs in-process: a separate Dolt CLI, SQL server, or
third-party hosting service is not required for this repository.

On a fresh source Git clone, before normal session startup:

```bash
bd bootstrap --dry-run
bd bootstrap --yes
```

Inspect the dry-run plan before proceeding. Bootstrap should clone the existing
Beads history, not initialize an independent issue database. Then run the
session startup commands and confirm:

```bash
bd dolt remote list
```

The local database is machine-local. Source Git clones and branch operations do
not copy it or synchronize issues. Do not copy a live database between machines.

## Diagnose and Repair a Missing Dolt Remote

For this error:

```text
Error: fetch from origin/main: Error 1105: no remote
```

Stop issue mutations and sync attempts. Read-only diagnosis is allowed:

```bash
bd version
bd where
bd dolt show
bd dolt remote list
git remote -v
git ls-remote origin refs/dolt/data
```

Git remotes and Dolt remotes are separate. A working Git `origin` and a
`sync.remote` entry in `.beads/config.yaml` do not prove that the local Dolt
database has a registered remote.

If `bd dolt remote list` reports no remotes, and `git ls-remote` succeeds and
returns `refs/dolt/data` from this repository's origin, register the missing
local remote:

```bash
bd dolt remote add origin \
  git+https://github.com/Josverl/micropython-stubs \
  --allow-git-origin
bd dolt remote list
bd dolt pull
```

Run each command only after the previous one succeeds. The explicit
`--allow-git-origin` acknowledges the intended use of the source repository as
the Beads remote; Dolt data remains separate from source branches.

This narrowly scoped repair is allowed by the repository's Beads sync policy.
It is the exception to stopping on sync failure: diagnose the missing remote,
repair only that confirmed configuration problem, and verify a successful pull
before resuming issue work. Do not remove or replace an existing remote
automatically.

If the ref is absent, authentication fails, or pull reports a different error
or a merge conflict, stop and report the exact error. Do not guess which
machine's database is authoritative, initialize new history, or push local
history over the remote.

Never use `bd init --force`, force-push, delete the local database, or import a
JSONL export as routine sync recovery. Preserve existing local and remote data.

## Preferred Route

Use the `bd` CLI when shell access is available. It is the most compact and direct Beads interface.

## Repository Sync Policy

This repository authorizes agents to synchronize Beads-only Dolt history. It
does not authorize source Git commits, pulls, or pushes.

1. Run `bd dolt pull` before relying on issue status or mutating Beads.
2. Search for an existing issue before creating a replacement. Continue the
	original issue where possible; use `bd supersede <old> --with <new>` for a
	duplicate that already exists.
3. After any successful Beads mutation, run `bd dolt push` before handoff.
4. Never force a Dolt push. Stop and report any pull, merge, or push conflict.

Git branch merges and rebases do not synchronize Beads. Cross-machine Beads
state is carried by the Dolt remote under `refs/dolt/data`.

On every machine, pull before inspecting or changing shared issue state, then
push after successful mutations and before handoff. Claiming an issue is also a
mutation. A successful local write is not evidence that another machine can
see it; confirm that `bd dolt push` succeeds.

If sync is blocked, report that issue tracking could not be updated rather than
creating substitute tasks in Markdown or claiming the state is synchronized.

For architecture and recovery background, see the upstream
[sync concepts](https://github.com/gastownhall/beads/blob/main/docs/core-concepts/sync-concepts.md).

## Core CLI Workflow

1. Find work:

```bash
bd ready
bd list --status=open
bd list --status=in_progress
```

2. Inspect before editing:

```bash
bd show <id>
```

3. Claim work atomically:

```bash
bd update <id> --claim
```

4. Create durable follow-up work when implementation reveals new tasks:

```bash
bd create "Short title" --description="Why this exists and what needs to be done" --type=task --priority=2
```

5. Close completed work:

```bash
bd close <id> --reason="Completed"
```

## What Belongs In Beads

Use Beads for:

- shared project tasks
- blockers and dependencies
- discovered follow-up work
- work that must survive thread reset, compaction, or handoff
- status that another person or agent should be able to resume

Use agent-local planning tools only for the current turn's execution checklist. Do not treat them as shared project state.

## Rules

- Create or find the durable task before implementation and claim it before
  starting, once synchronization is working.
- Do not create markdown TODO files as the source of truth when Beads is available.
- Keep durable project knowledge in Beads with `bd remember`, not ad hoc
  `MEMORY.md` files.
- Do not use `bd edit`; it opens an interactive editor. Use `bd update` flags instead.
- Prefer `--json` when parsing `bd` output programmatically.
- If hooks are installed, `bd prime` may already be injected. Run it manually when context is missing.
- Do not auto-close or mutate tasks unless the work is actually complete.

## Session Handoff

1. Run the quality checks appropriate to the changed code or documentation.
2. Update the existing task with the outcome; close it only when complete.
   Record follow-up work in Beads, searching for an existing issue first.
3. Run `bd dolt push` after successful mutations. Stop and report the exact error
   if it fails; do not force-push or claim synchronization succeeded.
4. Check `git status` and report changed files, validation, task status, and
   remaining blockers. Do not commit, pull, or push source Git history without
   explicit authorization.

Repository authorization for Beads-only sync is the exception to Beads'
conservative default profile. It does not authorize releases or publishing.
