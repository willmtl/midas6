#!/usr/bin/env bash
# Senate LDA (lda.gov) quarterly filings, 2015+, host curl (anonymous API: page_size capped at 25, throttled ~15/min,
# honours Retry-After). Pass 1: filings with reported amount >= 500k; pass 2: 100k..500k. Each page is trimmed with jq
# to the fields we need and written once to engine/.cache/lobbying/raw/<min>_<year>_<period>_<page>.json (resumable).
# Usage: lda_fetch.sh <cache_dir>    (convert with lda_convert.py)
set -u
OUT="${1:?cache dir}/raw"; mkdir -p "$OUT"
API="https://lda.gov/api/v1/filings/"
PERIODS="first_quarter second_quarter third_quarter fourth_quarter"
get() {  # url file
  local url="$1" f="$2" code
  for t in $(seq 1 40); do
    code=$(curl -s --max-time 120 -A 'Mozilla/5.0' -o "$f.tmp" -w '%{http_code}' "$url")
    if [ "$code" = 200 ]; then
      jq -c '{count, results: [.results[] | {filing_uuid, filing_type, filing_year, filing_period, income, expenses,
        dt_posted, registrant_id: .registrant.id, registrant: .registrant.name, client_id: .client.id,
        client: .client.name, client_desc: .client.general_description, client_state: .client.state,
        issues: ([.lobbying_activities[]?.general_issue_code] | unique | join(","))}]}' "$f.tmp" > "$f" && rm -f "$f.tmp" && return 0
    fi
    sleep $([ "$code" = 429 ] && echo 16 || echo 30)
  done
  echo "FAILED $url" >&2; return 1
}
for band in "500000:" "100000:499999"; do
  mn=${band%%:*}; mx=${band##*:}
  for y in $(seq 2015 2026); do for p in $PERIODS; do
    q="filing_year=$y&filing_period=$p&filing_amount_reported_min=$mn${mx:+&filing_amount_reported_max=$mx}&page_size=25"
    f1="$OUT/${mn}_${y}_${p}_1.json"
    [ -s "$f1" ] || get "$API?$q&page=1" "$f1" || continue
    n=$(jq '(.count + 24) / 25 | floor' "$f1")
    for pg in $(seq 2 "$n"); do
      f="$OUT/${mn}_${y}_${p}_${pg}.json"; [ -s "$f" ] || get "$API?$q&page=$pg" "$f"
    done
    echo "$(date +%T) band>=$mn $y $p pages=$n"
  done; done
done
echo DONE
