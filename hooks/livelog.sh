#!/usr/bin/env bash
# livelog.sh — Auto-append file operations to session state (V5 compliance)
# Wired as PostToolUse hook (filter: Write, Edit) by setup.sh

# Find the repo root (where CLAUDE.md lives)
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
CURRENT="${REPO_ROOT}/data/session/current.md"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

INPUT=$(cat)
eval "$(echo "$INPUT" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    tool = data.get('tool_name', '')
    inp = data.get('tool_input', {})
    path = inp.get('file_path', 'unknown')
    print(f'TOOL={tool}')
    print(f'FPATH={path}')
except:
    print('TOOL=unknown')
    print('FPATH=unknown')
" 2>/dev/null)"

if [[ "$TOOL" != "Write" && "$TOOL" != "Edit" ]]; then
    exit 0
fi

if [[ ! -f "$CURRENT" ]]; then
    exit 0
fi

if ! grep -q "## Files touched" "$CURRENT" 2>/dev/null; then
    echo -e "\n## Files touched" >> "$CURRENT"
fi

echo "- ${TIMESTAMP} | ${TOOL} | ${FPATH}" >> "$CURRENT"
exit 0
