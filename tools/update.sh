#!/usr/bin/env bash
# Check if your STIX version is current
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CURRENT_VERSION=$(grep -o 'V[0-9]*\.[0-9]*' "$REPO_ROOT/CLAUDE.md" | head -1)
echo "Local version: ${CURRENT_VERSION:-unknown}"
echo "Check https://github.com/0Gizmick0/stix-cc/releases for updates."
