#!/bin/sh
# Share engine/.cache fetch data between worktrees through hard links: one copy on disk, no refetch.
# Run from this container (not deck-stack exec: it only sees the worktree), at the worktree root:
#   engine/cache_share.sh seed      link every cached fetch the store has into this worktree's engine/.cache
#   engine/cache_share.sh publish   link this worktree's new fetches into the store, for the next worktree
#   engine/cache_share.sh dedupe    publish every worktree, then hard-link identical files across all caches (slow, frees disk)
# The store sits beside the worktrees (hard links need one filesystem); deleting it or a worktree loses nothing that
# another copy still links. See DATA.md.
STORE=${ENGINE_STORE:-/workspace/C--workspace-rotation/.claude-deck/vwt/.rotation-cache}
CACHE=$(cd "$(dirname "$0")" && pwd)/.cache
# write-once dirs only (engine.data._cached writes tmp+replace, the others skip an existing file): top-level files,
# studies/, paper/, tv/ ... are rewritten in place, and a hard link would leak one worktree's rewrite into all others
DIRS="spx_box ndx_hist bars bars1m bars5m bars5m_q chain1m chain5m chain_1550 chain_eod chain_eod_m chain_evt chain_win diary_grouped iv_eod dividends
 earnings finra fred gdelt grouped iborrowdesk leaps m15 open_interest openbar q1s splits backend expirations edgar regsho sec_ftd crypto1h deribit kalshi ib1m opt_tq bars5m_ext crypto econ treasury eia ici ports dow lobbying sec_xbrl jgb polymarket_hist kalshi_hist binance_listings
 studies/squeeze_sent studies/squeeze_retail studies/squeeze_oi onchain_btc studies/squeeze_cik vol_idx5m eod5m eod_daily cboe_vx wiki cboe_skew bars1m_m"
# shortcut: backend/ (old backend/_*/ panels) is shared too, but its alt/ and bb/ files are rewritten in place on refetch,
# so a refetch shows up in every worktree; make those writers tmp+replace if that ever bites
mkdir -p "$STORE" "$CACHE"
link() { for d in $DIRS; do [ -d "$1/$d" ] && mkdir -p "$2/$(dirname "$d")" && cp -al --update=none --no-preserve=mode "$1/$d" "$2/$(dirname "$d")/"; done; return 0; }
case "$1" in
  seed) link "$STORE" "$CACHE" ;;
  publish) link "$CACHE" "$STORE" ;;
  dedupe)
    for w in "$STORE"/../rotation-*/engine/.cache; do link "$w" "$STORE" 2>/dev/null; done   # read-only dirs (chmod a-w job stops): skipped
    # -t: mtimes differ between copies; hardlink still requires equal content, owner and mode
    for d in $DIRS; do ls -d "$STORE/$d" "$STORE"/../rotation-*/engine/.cache/"$d" 2>/dev/null; done | xargs -d '\n' hardlink -t -q ;;
  *) echo "usage: $0 seed|publish|dedupe" >&2; exit 2 ;;
esac
