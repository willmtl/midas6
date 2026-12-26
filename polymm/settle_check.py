"""How close our price sources get to Chainlink's settlement price (gamma eventMetadata priceToBeat / finalPrice,
both 60 s TWAPs), and how often each calls the winner 30 / 10 s before the end.

    python3 settle_check.py data/2026-12-26.jsonl.gz [asset=btc]
Sources: Binance spot mid, median of Coinbase/Kraken/Bitstamp mids, median of all four.
shortcut: TWAP = mean of per-second last mids; Chainlink's exact sampling is not public.
"""
import collections
import statistics
import sys

from backtest import rows
from feeds import DURS, GAMMA
from wallets import _get

SRC = {"binance": ("binance",), "median3": ("coinbase", "kraken", "bitstamp"),
       "median4": ("binance", "coinbase", "kraken", "bitstamp")}


def per_second(path, asset):
    """sec -> {source name: mid}, carried forward."""
    cur, out = {}, {}
    for t, src, p in rows([path]):
        if src == "bn" and p[0] == asset + "usdt":
            cur["binance"] = (p[1] + p[2]) / 2
        elif src == "ex" and p[1] == asset:
            cur[p[0]] = (p[2] + p[3]) / 2
        else:
            continue
        out[t // 1000] = dict(cur)
    secs, filled, last = sorted(out), {}, None
    for s in range(secs[0], secs[-1] + 1):
        last = out.get(s, last)
        filled[s] = last
    return filled


def price(snap, names):
    v = [snap[n] for n in names if n in snap]
    return statistics.median(v) if len(v) == len(names) else None


def main(path, asset="btc"):
    ps = per_second(path, asset)
    lo, hi = min(ps) + 120, max(ps)
    err, calls = collections.defaultdict(list), collections.defaultdict(lambda: collections.Counter())
    n = 0
    for dur, d in DURS.items():
        for start in range(lo // d * d + d, hi - d + 1, d):
            ev = _get(f"{GAMMA}{asset}-updown-{dur}-{start}")
            md = ev and ev[0].get("eventMetadata") or {}
            if "finalPrice" not in md:
                continue
            n += 1
            end, ptb, fin = start + d, md["priceToBeat"], md["finalPrice"]
            up = fin >= ptb
            for name, names in SRC.items():
                tw = [price(ps[s], names) for s in range(end - 60, end)]
                tw0 = [price(ps[s], names) for s in range(start - 60, start)]
                if None in tw or None in tw0:
                    continue
                err[name, "end"].append((statistics.mean(tw) - fin) / fin * 1e4)
                err[name, "start"].append((statistics.mean(tw0) - ptb) / ptb * 1e4)
                off = statistics.mean(tw0) - ptb  # basis vs Chainlink, known from the window start
                for tau in (30, 10):  # known part of the TWAP + current price for the rest, against the real strike
                    est = (sum(tw[:60 - tau]) + tw[59 - tau] * tau) / 60
                    calls[name, tau][(est >= ptb) == up] += 1
                    calls[name + " minus start basis", tau][(est - off >= ptb) == up] += 1
    print(f"# {asset}: {n} windows with Chainlink prices, {path}\n")
    print("| source | TWAP error at end, bp (median, p90 abs) | at start | right 30 s before | right 10 s before |")
    print("|---|---|---|---|---|")
    q = lambda x: f"{statistics.median(x):+.2f} / {sorted(abs(v) for v in x)[int(.9 * len(x))]:.2f}" if x else "-"
    for name in [n + b for n in SRC for b in ("", " minus start basis")]:
        e, s = err[name, "end"], err[name, "start"]
        if not calls[name, 30]:
            continue
        c = lambda tau: f"{calls[name, tau][True]}/{sum(calls[name, tau].values())}"
        print(f"| {name} | {q(e)} | {q(s)} | {c(30)} | {c(10)} |")


if __name__ == "__main__":
    main(*sys.argv[1:])
