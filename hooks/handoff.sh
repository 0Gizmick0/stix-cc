#!/usr/bin/env bash
# handoff.sh — Auto-archive session state on session end
# Wired as Stop hook by setup.sh

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
STATE_DIR="${REPO_ROOT}/data/session"
CURRENT="${STATE_DIR}/current.md"
ARCHIVE_DIR="${STATE_DIR}/archive"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')
DATESTAMP=$(date '+%Y-%m-%d_%H%M')

INPUT=$(cat)
STOP_REASON=$(echo "$INPUT" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    print(data.get('stop_reason', 'unknown'))
except:
    print('unknown')
" 2>/dev/null || echo "unknown")

if [[ "$STOP_REASON" != "end_turn" ]]; then
    exit 0
fi

if [[ ! -f "$CURRENT" ]]; then
    exit 0
fi

LINES=$(wc -l < "$CURRENT")
if [[ "$LINES" -lt 5 ]]; then
    exit 0
fi

mkdir -p "$ARCHIVE_DIR"

ARCHIVE_FILE="${ARCHIVE_DIR}/handoff_${DATESTAMP}.md"

if ! grep -q "## Session Summary" "$CURRENT" 2>/dev/null; then
    cat >> "$CURRENT" <<EOF

## Session Summary (auto-generated)
- Auto-archived: ${TIMESTAMP}
- Note: Session ended without manual /handoff. Review and add details.
EOF
fi

cp "$CURRENT" "$ARCHIVE_FILE"
ln -sf "archive/handoff_${DATESTAMP}.md" "${STATE_DIR}/handoff_latest.md"
echo "${TIMESTAMP} | HANDOFF | archived → ${ARCHIVE_FILE}" >> /tmp/stix-hook.log
exit 0
