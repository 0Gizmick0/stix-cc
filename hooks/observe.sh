#!/usr/bin/env bash
# observe.sh — STIX OB1 observability hook
# Logs every tool call for transparency auditing.
# Wired as PreToolUse hook by setup.sh
LOG="/tmp/stix-hook.log"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')
INPUT=$(cat)
TOOL_NAME=$(echo "$INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('tool_name','unknown'))" 2>/dev/null || echo "unknown")
echo "${TIMESTAMP} | PreToolUse | ${TOOL_NAME}" >> "$LOG"
exit 0
