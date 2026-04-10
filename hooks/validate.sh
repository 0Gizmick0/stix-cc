#!/usr/bin/env bash
# validate.sh — Output structure validator (warn-only mode)
# Wired as Stop hook by setup.sh
# Returns 0 always (warn-only). Logs to /tmp/stix-gate.log
LOG="/tmp/stix-gate.log"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')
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

echo "${TIMESTAMP} | VALIDATE | stop_reason=${STOP_REASON}" >> "$LOG"
exit 0
