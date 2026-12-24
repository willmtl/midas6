#!/bin/sh
# Run a list12_exec study in the backend image against the session worktree's seeded engine/.cache (this fork's worktree
# sits on another device and deck-stack exec does not mount it): copy the scripts beside the cache, run, print.
set -e
W=/workspace/C--workspace-rotation/.claude-deck/vwt/rotation-ujd-7e3c
cp "$(dirname "$0")"/*.py $W/engine/.cache/forkA/
cd $W
deck-stack exec backend -- timeout 3000 python -W ignore engine/.cache/forkA/"$1" 2>&1 | grep -v Container
