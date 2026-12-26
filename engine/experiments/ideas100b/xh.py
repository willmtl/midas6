"""Shared helpers for new ideas 32-52 (cross-asset and crypto, engine/reports/new_ideas_2026-12-26.md), 2026-12-26.
exec() after mixh.py (needs ix, IS, bill, B, O0, A0, G0, w0, row, ev, fitw, setG, pv, f). Adds:
  qq, px_r(tk)            QQQ / any ticker daily returns on ix (adjusted closes)
  onoff(lbl, flag, r, h)  next-h-day P&L of a stream with the flag on vs off, IS and OOS (median / mean / p5 / hit)
  episodes(flag)          start..end dates of the flag's runs
  hold(flag, n)           a 0/1 event flag extended to n sessions (flag known the day before already, i.e. after pv)
  btc                     BTC/USDT daily close (Binance spot, UTC day), btc_r = daily return; btc_fwd(h) = next-h-day return
                          from today's UTC close (signal known at that close, so no overlap)
  btcgate(lbl, g, cols)   scale the BTC sleeve legs of the main strategy (saved sleeve with and without the QQQ gate) by g
                          (US-session series in [0, 1], already known the day before), 30 bp per unit change of position,
                          activity A = g x position; prints the BTC legs alone, main weights with gated legs, refit mix.
Timing of the BTC legs (btc_mix58.py): the return booked on US session t is BTC from the UTC close before the prior session to
the UTC close of t (19:00/20:00 ET), so a gate built from data known at the US close of t-1, or at the UTC close of t-1, and
applied with pv() (one more session) never overlaps the return it trades."""
import glob as _g
import puts as P
qq = P.px('QQQ').pct_change().reindex(ix).fillna(0)


def px_r(tk):
    return P.px(tk).pct_change().reindex(ix).fillna(0)


def onoff(lbl, flag, r=None, h=5):
    r = G0 if r is None else r; y = r[::-1].rolling(h, min_periods=h).sum()[::-1]
    print(f"  {lbl}: next-{h}d P&L, flag on vs off (bp)")
    for nm, m in (('IS', IS), ('OOS', ~IS)):
        z = pd.DataFrame({'t': flag[m].astype(bool), 'y': y[m]}).dropna()
        print(f"    {nm:3s} " + " | ".join(f"{'on ' if k else 'off'} n {len(g):4d} med {g.y.median() * 1e4:7.1f} mean {g.y.mean() * 1e4:7.1f} "
                                          f"p5 {g.y.quantile(.05) * 1e4:7.1f} hit {(g.y > 0).mean():.0%}" for k, g in z.groupby('t')))


def episodes(flag):
    on = flag.astype(bool); idx = flag.index
    st = idx[(on & ~on.shift(1, fill_value=False)).to_numpy()]; en = idx[(on & ~on.shift(-1, fill_value=False)).to_numpy()]
    return [f"{a.date()}..{b.date()}" for a, b in zip(st, en)]


def hold(flag, n):
    return (flag.astype(float).rolling(n, min_periods=1).max() > 0).astype(float)


btc = pd.read_parquet('engine/.cache/crypto/kl_spot_BTCUSDT.parquet').c.astype(float); btc.index = pd.to_datetime(btc.index)
btc_r = btc.pct_change()
btc_fwd = lambda h: btc.shift(-h) / btc - 1
SLV = ('btc sleeve gated', 'btc sleeve')


def btcgate(lbl, g, cols=SLV, c=3e-3, refit=True):
    global O, A, Ov, Av
    O, A = O0.copy(), A0.copy(); g = g.reindex(ix).fillna(1.).clip(0, 1)
    for k in cols:
        p = B['pos ' + k]; gp = g * p
        O[k] = g * B[k] - gp * bill - (g.diff().abs().fillna(0) * p) * c; A[k] = gp
    Ov, Av = O.to_numpy(), A.to_numpy(); setG(G0)
    print(f"\n== {lbl}: BTC sleeve legs scaled to {g[(B['pos btc sleeve'] > 0) & (ix >= '2020-04')].mean():.0%} on average on their "
          f"active days, cut on {((g < 1) & (B['pos btc sleeve'] > 0)).sum()} active days ({((g < 1) & (B['pos btc sleeve'] > 0) & ~IS).sum()} OOS)")
    for k in cols: row(f"  leg alone: {k} (base)", O0[k]); row(f"  leg alone: {k} (gated)", O[k])
    row("  main weights, gated BTC legs", pd.Series(ev(w0), ix))
    out = None
    if refit:
        w, nt = fitw([w0]); out = pd.Series(ev(w), ix); row("  refit mix, gated BTC legs" + nt, out)
        print("    overlays: " + ", ".join(f"{k} {v:.0%}" for k, v in zip(O.columns, w) if v > .005))
    O, A = O0.copy(), A0.copy(); Ov, Av = O.to_numpy(), A.to_numpy()
    return out
