# Session Lifecycle — How Continuity Works

> **Goal:** Every session can answer "what happened last session?" and "what's unfinished?" with full context.

---

## Files in this directory

| File | Purpose | Lifecycle |
|------|---------|-----------|
| `current.md` | Live state of the *current* session | Created at session open, updated continuously, finalized at close |
| `handoff_latest.md` | Most recent completed handoff (read at next session open) | Symlink to newest in `archive/` |
| `unfinished.md` | Append-only register of all unfinished work across all sessions | Persistent — items added when deferred, marked done when completed |
| `SESSION_LIFECYCLE.md` | This file — how the system works | Static |
| `archive/` | Historical handoffs, one per session | Append-only — never deleted |

---

## Session State Machine

```
   ┌──────────────────────────────────────────────────────────────┐
   │                                                              │
   │  SESSION OPEN                                                │
   │  ──────────                                                  │
   │  STEP 0  Read handoff_latest.md → present "last session"     │
   │  STEP 0a Read unfinished.md → present open items             │
   │  STEP 1+ Run normal bootstrap (existing CLAUDE.md steps)     │
   │  STEP 1b Create new current.md (overwrites prior)            │
   │                                                              │
   │  ──── work happens ────                                      │
   │  Continuous: append to current.md as work progresses         │
   │             (decisions, files touched, blockers, GO points)  │
   │                                                              │
   │  SESSION CLOSE (triggered by user "wrap up", /handoff,       │
   │                 or token budget exhaustion EC6)              │
   │  ────────────                                                │
   │  STEP 6a Finalize current.md with summary section            │
   │  STEP 6b Move current.md → archive/handoff_YYYY-MM-DD_*.md  │
   │  STEP 6c Update handoff_latest.md symlink                    │
   │  STEP 6d Append any deferred items to unfinished.md          │
   │  STEP 6e Append session trace to active project audit_log    │
   │                                                              │
   └──────────────────────────────────────────────────────────────┘
```

---

## What current.md contains (live, updated as work happens)

```markdown
# Current Session — YYYY-MM-DD HH:MM

## Open
- Date: YYYY-MM-DD
- Active project: [name]
- Token budget: [user-specified]
- Scope: [user-specified]

## Decisions
- [decision 1] — [rationale]
- [decision 2] — [rationale]

## Work in flight
- [task] — [status]
- [task] — [status]

## Files touched
- /path/to/file — [created | modified | moved | deleted]

## Blockers / open questions for user
- [question]

## Violations (OB2)
- [rule ID] — [recovery action] — or "none"

## Token spend (EC2)
- Budget: [X]
- Spent so far: [Y]
- Remaining: [Z]
```

---

## What handoff files contain (finalized at close)

Same as current.md PLUS:

```markdown
## Session Summary
- Goal: [what this session was for]
- Outcome: [completed / partial / blocked]
- Key wins: [bullet list]
- Key blockers: [bullet list]

## Unfinished (added to unfinished.md too)
- [item] — [why deferred] — [next action]

## Recommended next session focus
- [suggestion]
```

---

## What unfinished.md contains

Append-only register. New items get `[ ]`, completed items get `[x]` (never deleted, just marked).

```markdown
# Unfinished Work — Cross-Session Register

## STIX v2 cleanup
- [x] 2026-04-08 — Wire OBSERVE/RISK/ECON/RELAY into CLAUDE.md
- [ ] 2026-04-08 — Test v2 compliance block ceremony on a real project
- [ ] 2026-04-08 — Decide whether to delete _archive/ contents

## Project: stix-setup
- [ ] 2026-04-08 — Wake-word for PENTEST layer (user to set, not stored)
```

---

## User commands the system responds to

These phrases trigger session-state actions:

| User says... | System does |
|--------------|-------------|
| "what happened last session" | Reads `handoff_latest.md`, presents summary |
| "list unfinished" or "what's unfinished" | Reads `unfinished.md`, presents `[ ]` items |
| "wrap up" or "/handoff" or "close session" | Runs SESSION CLOSE sequence |
| "what's the current state" | Reads `current.md`, presents live state |
| "defer X to next session" | Appends X to `unfinished.md` |
| "mark X done" | Marks X `[x]` in `unfinished.md` |

---

## Why this works

- **`current.md` is live and continuous** — even if a session crashes, the file is current up to the last write (V5: document during work, not after)
- **`handoff_latest.md` is the "last save state"** — guaranteed to exist after every clean close
- **`unfinished.md` is the cross-session memory** — items survive across handoffs (OB7: cross-session continuity)
- **`archive/` is provenance** — every session leaves a trace (F11)
- **Symlink trick** — `handoff_latest.md` always points to newest file, no need to update CLAUDE.md
