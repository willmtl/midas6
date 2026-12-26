#!/usr/bin/env bash
# Run a fetch/convert script in the backend container (xlrd installed to /tmp per run). Usage: run_py.sh <script.py> [args]
cd "$(dirname "$0")/../../../.." || exit 1
s="$1"; shift
timeout 900 deck-stack exec backend -- sh -c "pip install -q --target /tmp/pylib xlrd >/dev/null 2>&1; cd /tmp && PYTHONPATH=/app:/tmp/pylib python -W ignore /app/$s $*" 2>&1 | grep -v 'Container deck\|orphan containers'
