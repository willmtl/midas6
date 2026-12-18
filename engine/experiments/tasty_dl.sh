#!/usr/bin/env bash
# Slow, resumable caption download for tastylive / Tom Sosnoff (YouTube 429s the caption endpoint fast).
# usage: engine/experiments/tasty_dl.sh <ids file>   (run from anywhere; state lives in engine/.cache/tasty)
# yt-dlp + curl_cffi are scanned copies in engine/.cache/tools (src, cc), not installed.
set -u
sleep "${START_DELAY:-0}"  # e.g. START_DELAY=86400 to let a 429 block clear first
IDS=$(realpath -e "$1") || exit 1
cd "$(dirname "$0")/../.cache/tasty"
export PYTHONPATH=../tools/cc:../tools/src
while :; do
  rm -f subs/*.part; ls subs | sed 's/\..*//' | sort -u > done.txt
  touch nosubs.txt
  grep -vxFf done.txt "$IDS" | grep -vxFf nosubs.txt | head -20 > batch.txt
  [ -s batch.txt ] || { echo "$(date +%T) all done"; break; }
  python3 -m yt_dlp --skip-download --write-auto-subs --write-subs --sub-langs en --sub-format json3/vtt \
    --impersonate chrome --sleep-requests 5 --sleep-subtitles 50 --ignore-errors \
    -o "subs/%(id)s.%(ext)s" -a batch.txt > batch.log 2>&1
  # videos with no English captions (or private/removed) are never retried
  grep -oP "^\[info\] \K[\w-]{11}(?=: There are no subtitles)|ERROR: \[youtube\] \K[\w-]{11}(?=:)" batch.log >> nosubs.txt
  if grep -q "429" batch.log; then
    echo "$(date +%T) 429, sleeping 2 h ($(wc -l < done.txt) done)"  # short pauses kept the IP block alive
    sleep 7200
  elif ! grep -q "Writing video subtitles" batch.log; then
    cat batch.txt >> nosubs.txt  # nothing fetched and no 429: skip these ids for good
  fi
done
