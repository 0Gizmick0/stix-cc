# STIX for Claude Code

**Clone. Setup. Governed AI sessions from the first message.**

STIX is a 141-rule governance framework that makes Claude Code think before it acts — three-lens analysis on every decision, hard gates on irreversible actions, session continuity across conversations, and audit trails for everything.

This repo is the Claude Code edition. It ships with hooks that wire into the Claude Code harness, a session state machine that survives between conversations, and an installer that sets everything up in one command.

> **Want STIX for browser chats (Claude.ai, ChatGPT, Gemini)?** See [stix-v1](https://github.com/0Gizmick0/stix-v1) — the paste-and-go version.

---

## Install

### Linux / macOS

```bash
git clone https://github.com/0Gizmick0/stix-cc.git
cd stix-cc
bash tools/setup.sh
```

### Windows (PowerShell)

```powershell
git clone https://github.com/0Gizmick0/stix-cc.git
cd stix-cc
.\tools\setup.ps1
```

### What setup does

1. Creates `data/` — your projects, session state, and extracted PDFs (gitignored)
2. Wires 4 hooks into `~/.claude/settings.json` — observability, file logging, validation, auto-handoff
3. Backs up your existing `settings.json` first (never overwrites)
4. Safe to run again — idempotent

### Then

Open the repo in Claude Code. STIX loads automatically.

```bash
cd stix-cc
claude
```

The AI will ask for your session budget. Say **"no limit"** to skip and start working. Say **"10K tokens, 1 hour"** if you want scope tracking. Either way, you're governed from the first response.

> **You don't need to read anything in `rules/`.** Those files are for the AI, not for you. The AI reads them during bootstrap. You just work normally — the framework runs in the background.

---

## What you get

| Feature | What it does |
|---------|-------------|
| **Three-lens thinking** | Every decision runs through CS + Developer + Engineer lenses simultaneously |
| **Confidence gates (E13)** | AI declares HIGH / MEDIUM / LOW with justification before committing |
| **CIPHER hard gates (G1-G11)** | AI stops and asks before anything irreversible (delete, push, send) |
| **Session continuity** | Handoff files let the next session pick up where the last one left off |
| **Project management** | Per-project about.md + audit_log.md track decisions and changes |
| **ARCHITECT phase (A1-A20)** | Formal decomposition before building anything non-trivial |
| **Hook enforcement** | 4 Claude Code hooks that log, validate, and archive automatically |
| **CHAMP (PDF extraction)** | 95% token savings on PDF reads — extract to text before processing |
| **Audit log compression** | claudejunk compresses old audit entries while preserving provenance |

## What it does NOT do

- **Force anything.** STIX is instructions the AI follows. Strong models follow well; weak ones don't.
- **Replace human review.** STIX makes reasoning visible. You still have to read it.
- **Enforce judgment calls mechanically.** Rules about "is this the right confidence level" require a human to check. Only CIPHER (irreversible action gates) is near 100% reliable.

See [STATUS.md](STATUS.md) for honest, measured enforcement numbers.

---

## Verify it works

After setup, send this to Claude Code:

> *Apply STIX three-lens thinking to this decision: should I use REST or GraphQL for a new internal API? Show CS lens, Dev lens, Engineer lens, declare confidence, cite rule IDs.*

A governed response has:
- Three labeled lens blocks with real analysis
- `Confidence: HIGH/MEDIUM/LOW` with justification
- Rule IDs doing load-bearing work
- `Violations:` line at the end

If you get a generic answer with none of that, STIX didn't load. See [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

---

## Repo layout

```
stix-cc/
├── CLAUDE.md              ← system prompt (auto-loaded by Claude Code)
├── README.md              ← you are here
├── STATUS.md              ← honest enforcement coverage
├── TROUBLESHOOTING.md     ← common issues
├── CURRENT_VERSION.md     ← 141 rules, 12 protocols
│
├── rules/                 ← protocol files (read-only, don't edit)
│   ├── MASTER.md          ← full rulebook
│   ├── VERDICT.md ... BOUNDARIES.md
│   ├── LIFECYCLE.md       ← session state machine docs
│   └── detail/            ← per-rule deep dives (E13, G8-G11, OB1-OB8, etc.)
│
├── hooks/                 ← Claude Code hooks (wired by setup)
│   ├── observe.sh         ← logs every tool call
│   ├── livelog.sh         ← logs Write/Edit to session state
│   ├── validate.sh        ← warns on missing structure
│   └── handoff.sh         ← auto-archives session on end
│
├── tools/
│   ├── setup.sh           ← Linux/macOS installer
│   ├── setup.ps1          ← Windows installer
│   ├── champ.py           ← PDF-to-text extractor
│   └── claudejunk.py      ← audit log compressor
│
├── templates/             ← copied to data/ by setup
│   ├── about.md           ← project metadata template
│   ├── audit_log.md       ← audit trail template
│   ├── decomposition.md   ← ARCHITECT A1-A20 template
│   └── project_index.md   ← project index template
│
├── reference/             ← historical (optional reading)
│
└── data/                  ← YOUR DATA (gitignored, created by setup)
    ├── projects/          ← your projects live here
    ├── session/           ← session state + handoff archives
    └── extracted/         ← CHAMP output cache
```

---

## Session commands

| You say | AI does |
|---------|---------|
| "what happened last session" | Reads last handoff, presents summary |
| "list unfinished" | Shows open items from prior sessions |
| "wrap up" or "/handoff" | Archives session, updates handoff, logs unfinished |
| "defer X to next session" | Adds X to unfinished register |
| "what's the current state" | Shows live session state |

---

## Creating a new project

```bash
# The AI creates projects automatically when you start one.
# Or create manually:
mkdir -p data/projects/my-project
cp templates/about.md data/projects/my-project/about.md
cp templates/audit_log.md data/projects/my-project/audit_log.md
```

Edit `data/projects/INDEX.md` to add it to the project list.

---

## License

AGPL-3.0. Free for personal, internal, commercial, educational use. If you modify and distribute (including as a network service), you must share your source under AGPL-3.0. Alternative commercial licensing available — open a GitHub issue tagged `commercial-license`.

---

**Built for judgment, precision, alignment, and integrity.**
