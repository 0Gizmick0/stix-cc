#!/usr/bin/env bash
# STIX Setup — One command, everything ready.
# Usage: bash tools/setup.sh
#
# Creates data/ directory tree, copies templates, wires Claude Code hooks.
# NEVER overwrites existing files. Backs up settings.json before touching it.
# Safe to run multiple times.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CLAUDE_DIR="${HOME}/.claude"
SETTINGS="${CLAUDE_DIR}/settings.json"
CHANGED=0

echo "STIX Setup"
echo "=========="
echo ""

# --- 1. Create data/ tree ---
for dir in data/projects data/session/archive data/extracted; do
  mkdir -p "$REPO_ROOT/$dir"
done

# --- 2. Copy templates (never overwrite) ---
copy_if_missing() {
  local src="$1" dst="$2" label="$3"
  if [ ! -f "$dst" ]; then
    cp "$src" "$dst"
    sed -i.bak "s/\[YYYY-MM-DD\]/$(date +%Y-%m-%d)/g" "$dst" 2>/dev/null || true
    rm -f "$dst.bak"
    echo "  Created: $label"
    CHANGED=1
  else
    echo "  Exists:  $label (skipped)"
  fi
}

copy_if_missing "$REPO_ROOT/templates/project_index.md" "$REPO_ROOT/data/projects/INDEX.md" "data/projects/INDEX.md"

if [ ! -f "$REPO_ROOT/data/session/unfinished.md" ]; then
  echo "# Unfinished Work — Cross-Session Register" > "$REPO_ROOT/data/session/unfinished.md"
  echo "" >> "$REPO_ROOT/data/session/unfinished.md"
  echo "  Created: data/session/unfinished.md"
  CHANGED=1
else
  echo "  Exists:  data/session/unfinished.md (skipped)"
fi

if [ ! -f "$REPO_ROOT/data/session/current.md" ]; then
  cat > "$REPO_ROOT/data/session/current.md" << EOF
# Session State — Current
Initialized: $(date +%Y-%m-%d)
EOF
  echo "  Created: data/session/current.md"
  CHANGED=1
else
  echo "  Exists:  data/session/current.md (skipped)"
fi

# --- 3. Wire hooks into Claude Code settings.json ---
echo ""
echo "Hooks:"

# Ensure .claude dir exists
mkdir -p "$CLAUDE_DIR"

# Build the hooks JSON we want to merge
OBSERVE_PATH="$REPO_ROOT/hooks/observe.sh"
LIVELOG_PATH="$REPO_ROOT/hooks/livelog.sh"
VALIDATE_PATH="$REPO_ROOT/hooks/validate.sh"
HANDOFF_PATH="$REPO_ROOT/hooks/handoff.sh"

# Check if our hooks are already wired
if [ -f "$SETTINGS" ] && grep -q "$OBSERVE_PATH" "$SETTINGS" 2>/dev/null; then
  echo "  Hooks already wired in $SETTINGS (skipped)"
else
  # Back up existing settings
  if [ -f "$SETTINGS" ]; then
    cp "$SETTINGS" "${SETTINGS}.backup.$(date +%Y%m%d_%H%M%S)"
    echo "  Backed up: $SETTINGS"
  fi

  # Merge hooks using Python (handles existing hooks gracefully)
  python3 -c "
import json, os, sys

settings_path = '$SETTINGS'
try:
    with open(settings_path) as f:
        settings = json.load(f)
except (FileNotFoundError, json.JSONDecodeError):
    settings = {}

hooks = settings.setdefault('hooks', {})

# PreToolUse — observe
pre = hooks.setdefault('PreToolUse', [])
obs_entry = {'matcher': '', 'hooks': [{'type': 'command', 'command': '$OBSERVE_PATH'}]}
if not any('$OBSERVE_PATH' in json.dumps(e) for e in pre):
    pre.append(obs_entry)

# PostToolUse — livelog (Write|Edit only)
post = hooks.setdefault('PostToolUse', [])
log_entry = {'matcher': 'Write|Edit', 'hooks': [{'type': 'command', 'command': '$LIVELOG_PATH'}]}
if not any('$LIVELOG_PATH' in json.dumps(e) for e in post):
    post.append(log_entry)

# Stop — validate + handoff
stop = hooks.setdefault('Stop', [])
val_entry = {'matcher': '', 'hooks': [{'type': 'command', 'command': '$VALIDATE_PATH'}]}
hoff_entry = {'matcher': '', 'hooks': [{'type': 'command', 'command': '$HANDOFF_PATH'}]}
if not any('$VALIDATE_PATH' in json.dumps(e) for e in stop):
    stop.append(val_entry)
if not any('$HANDOFF_PATH' in json.dumps(e) for e in stop):
    stop.append(hoff_entry)

with open(settings_path, 'w') as f:
    json.dump(settings, f, indent=2)
print('  Wired 4 hooks into $SETTINGS')
" || echo "  WARNING: Could not wire hooks (Python 3 required). Wire manually."
  CHANGED=1
fi

# --- 4. Summary ---
echo ""
if [ "$CHANGED" -eq 1 ]; then
  echo "Setup complete."
else
  echo "Everything already set up. No changes made."
fi
echo ""
echo "  Repo:     $REPO_ROOT"
echo "  Data:     $REPO_ROOT/data/"
echo "  Hooks:    $SETTINGS"
echo ""
echo "Next: open this directory in Claude Code."
echo "  cd $REPO_ROOT && claude"
