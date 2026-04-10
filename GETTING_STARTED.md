# GETTING_STARTED.md — Your First Governed Session

**You've cloned the repo and run setup. This file walks you through what happens next.**

If setup isn't done yet: `bash tools/setup.sh` (Linux/macOS) or `.\tools\setup.ps1` (Windows).

---

## Opening your first session

```bash
cd stix-cc
claude
```

That's it. Claude Code auto-loads `CLAUDE.md` from the working directory. The framework starts immediately — you don't paste anything, you don't load anything manually.

---

## What the first response looks like

When you open a session, the AI runs a bootstrap sequence before it takes any work from you. A correct first response looks like this:

```
PROTOCOL STACK ACTIVE : VERDICT + ECON + OBSERVE + APEX + ARCHITECT + FORGE + RISK + CIPHER + RELAY — STIX V2.0
RULE COUNT            : 141
LAST SESSION          : no prior handoff — cold start
UNFINISHED ITEMS      : 0 open
ACTIVE PROJECT        : no active project identified
BOOTSTRAP             : COMPLETE

Budget for this session?
```

The AI is reading your session files, declaring its protocol state, and asking for a scope constraint before starting work. This is the framework running, not boilerplate.

**Say "no limit" to skip the budget question** and go straight to work. Or specify a scope: `"2 hours, finish X"` — the AI will track against it.

---

## Verify it's actually governed

Send this exact message:

> *Apply STIX three-lens thinking to this decision: should I use REST or GraphQL for a new internal API with 5 known consumers? Show CS lens, Dev lens, and Engineer lens as separate blocks, declare confidence (HIGH/MEDIUM/LOW) with justification, and cite at least two rule IDs doing load-bearing work.*

A **correctly governed response** has all four of these, visibly:

- Three labeled blocks (`CS lens:`, `Dev lens:`, `Engineer lens:`) with real analysis in each
- A `Confidence:` line with justification naming which lenses agreed
- Rule IDs that are *doing something* — removing them would change the sentence
- A `Violations:` line at the end (even if "None")

**If the response is generic** — no lens blocks, rule IDs cited as decoration, confidence declared without justification — STIX didn't load. Check [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

---

## Session commands

Once you're working, these phrases are recognized:

| You say | What happens |
|---------|-------------|
| `"what happened last session"` | Reads the last handoff, presents summary |
| `"list unfinished"` | Shows open items from prior sessions |
| `"what's the current state"` | Shows live session state |
| `"wrap up"` or `"/handoff"` | Archives session, writes handoff for next time |
| `"defer X to next session"` | Adds X to the unfinished register |

The `wrap up` command is important — it's what lets the next session know what you did. Run it before closing Claude Code.

---

## Starting your first project

The AI can create a project automatically when you say what you're working on:

> *"I'm starting a new project: a Python scraper for job listings. Set it up."*

The AI will create `data/projects/job-scraper/` with `about.md` and `audit_log.md`, add it to `data/projects/INDEX.md`, and start tracking decisions there.

Or create it manually:

```bash
mkdir -p data/projects/my-project
cp templates/about.md data/projects/my-project/about.md
cp templates/audit_log.md data/projects/my-project/audit_log.md
```

Then add a row to `data/projects/INDEX.md`.

---

## What the hooks do

Four hooks were wired into `~/.claude/settings.json` by setup:

| Hook | Fires | Does |
|------|-------|------|
| `observe.sh` | Every tool call | Logs tool name + timestamp to `/tmp/stix-hook.log` |
| `livelog.sh` | Every Write/Edit | Appends file path + timestamp to `data/session/current.md` |
| `validate.sh` | Session end | Warns if session state looks incomplete |
| `handoff.sh` | Session end | Auto-archives `current.md` to `data/session/archive/` |

Hooks run in the background — you don't need to think about them. If something seems off, check `/tmp/stix-hook.log`.

---

## What STIX does NOT do

- **Force anything.** These are rules the AI follows. Strong models (Claude Sonnet, Opus) follow well; weaker models don't.
- **Replace your judgment.** Three-lens thinking makes reasoning visible. You still have to read it and catch bad calls.
- **Enforce judgment rules mechanically.** The CIPHER gates (irreversible action stops) are near-100% reliable. "Is this the right confidence level?" requires human review.

See [STATUS.md](STATUS.md) for honest enforcement coverage numbers.

---

## Common issues

### "Claude started without asking for a budget"
The bootstrap fired but the session constraint step was skipped. Send: *"Run STEP 3.7 — ask me for a budget before continuing."*

### "The hooks aren't logging anything"
Check `/tmp/stix-hook.log`. If it doesn't exist after a tool call, hooks aren't firing. Run `bash tools/setup.sh` again — it may need to re-wire. See [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for the manual wiring procedure.

### "CLAUDE.md didn't load"
Claude Code only auto-loads `CLAUDE.md` if you open it from the `stix-cc/` directory. If you opened Claude Code from a parent folder, it won't find the file. Always: `cd stix-cc && claude`.

### "The AI's responses don't mention any rule IDs"
Rule IDs should appear when the AI justifies a decision, flags a mistake, or resolves uncertainty. They're load-bearing, not decorative. If they're missing entirely, the framework loaded but isn't being applied — send: *"Re-declare protocol state."*

For anything not covered here, see [TROUBLESHOOTING.md](TROUBLESHOOTING.md).
