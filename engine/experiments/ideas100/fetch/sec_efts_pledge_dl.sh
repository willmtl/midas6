#!/bin/bash
# EDGAR full-text search: DEF 14A hits for pledging phrases, per year, paginated 100/page
OUT=engine/.cache/sec_xbrl/raw_efts
UA="rotation research william2@webisoft.com"
for qn in shares_pledged pledged_as_collateral; do
  q=$( [ $qn = shares_pledged ] && echo '%22shares%20pledged%22' || echo '%22pledged%20as%20collateral%22' )
  for y in $(seq 2010 2026); do
    from=0
    while :; do
      f="$OUT/${qn}_${y}_${from}.json"
      if [ ! -s "$f" ]; then
        for a in 1 2 3 4 5 6; do
          code=$(curl -s -o "$f.tmp" -w "%{http_code}" -A "$UA" "https://efts.sec.gov/LATEST/search-index?q=$q&forms=DEF%2014A&dateRange=custom&startdt=$y-01-01&enddt=$y-12-31&from=$from")
          sleep 0.2
          [ "$code" = 200 ] && { mv "$f.tmp" "$f"; break; }
          echo "retry $code $qn $y $from" >&2; rm -f "$f.tmp"; sleep $((a*a*2))
        done
      fi
      [ -s "$f" ] || { echo "FAIL $qn $y $from" >> "$OUT/_failed.txt"; break; }
      tot=$(grep -o '"total":{"value":[0-9]*' "$f" | grep -o '[0-9]*$')
      n=$(grep -o '"_id"' "$f" | wc -l)
      echo "$qn $y from=$from n=$n total=$tot"
      from=$((from+100))
      [ "$n" -lt 100 ] && break
      [ "$from" -ge "$tot" ] && break
      [ "$from" -ge 10000 ] && break
    done
  done
done
echo DONE
