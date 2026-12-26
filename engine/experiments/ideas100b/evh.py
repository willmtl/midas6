"""Event-study helpers for new ideas 69-100 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26. exec() after mixh.py + xh.py
(needs P, ix, IS). Adds:
  pxc(tk)                    cached adjusted daily close (P.px), DatetimeIndex, or None
  evret(tk, d, hs, bm, lag)  return of tk from the close `lag` sessions after event date d (the first close the event is known
                             at) over each horizon h in hs, raw and minus the benchmark's return over the same window
  evtable(lbl, E, cols)      per half (event year < 2024 vs 2024+): n, median / p10 / p90 / hit for each column of E
  ann(lbl, s)                one-line stats of a series of event returns"""
import numpy as np, pandas as pd
_PX = {}


def _rd(f):
    s = pd.read_parquet(f)['adj_close'].astype(float).dropna(); s.index = pd.to_datetime(s.index)
    return s[~s.index.duplicated(keep='last')].sort_index()


USE_EOD = False   # set True to prefer engine/.cache/eod_daily/<TK>.parquet (EODHD adjusted daily, 2005 ->; fetch_eoddaily.py)


def pxc(tk):
    """P.px's file (latest end), spliced backwards with the earliest-starting cached file, rescaled at the overlap.
    With USE_EOD, the EODHD daily file wins when it exists."""
    import os as _os
    if USE_EOD and tk not in _PX and _os.path.exists(f'engine/.cache/eod_daily/{tk}.parquet'):
        e = pd.read_parquet(f'engine/.cache/eod_daily/{tk}.parquet')['adjusted_close'].astype(float).dropna()
        e.index = pd.to_datetime(e.index); _PX[tk] = e.sort_index()
    if tk not in _PX:
        s = P.px(tk)
        if s is not None:
            s = s.dropna(); s.index = pd.to_datetime(s.index); s = s[~s.index.duplicated(keep='last')].sort_index()
            import glob as _gg, re as _re
            fs = [(m.group(1), f) for f in _gg.glob(f'engine/.cache/bars/{tk}_*.parquet')
                  if (m := _re.search(rf'/{_re.escape(tk)}_(\d{{4}}-\d\d-\d\d)_\d{{4}}-\d\d-\d\d\.parquet$', f))]
            if fs:
                o = _rd(min(fs)[1])
                if len(o) and o.index[0] < s.index[0]:
                    ov = o.index.intersection(s.index)
                    if len(ov) > 5:
                        k = (s.reindex(ov) / o.reindex(ov)).median()
                        s = pd.concat([o[o.index < s.index[0]] * k, s])
        _PX[tk] = s
    return _PX[tk]


def evret(tk, d, hs=(1, 5, 20, 60), bm='SPY', lag=1):
    s, b = pxc(tk), pxc(bm) if bm else None
    if s is None or len(s) == 0:
        return None
    if pd.Timestamp(d) < s.index[0] - pd.Timedelta(days=5):      # event before the ticker's history starts
        return None
    i = s.index.searchsorted(pd.Timestamp(d)) + lag - 1          # lag=1: close of the first session on/after d
    if i < 0 or i >= len(s):
        return None
    t0 = s.index[i]; out = {'tk': tk, 'd': pd.Timestamp(d), 't0': t0}
    for h in hs:
        if i + h >= len(s):
            out[f'r{h}'] = out[f'x{h}'] = np.nan; continue
        r = s.iloc[i + h] / s.iloc[i] - 1; out[f'r{h}'] = r
        if b is not None:
            bb = b.reindex(s.index[[i, i + h]]).to_numpy()
            out[f'x{h}'] = r - (bb[1] / bb[0] - 1) if np.isfinite(bb).all() else np.nan
    return out


def ann(lbl, s):
    s = pd.Series(s).dropna()
    if len(s) == 0:
        return f"{lbl}: n 0"
    return (f"{lbl}: n {len(s):3d} med {s.median():+7.2%} p10 {s.quantile(.1):+7.2%} p90 {s.quantile(.9):+7.2%} "
            f"mean {s.mean():+7.2%} hit {(s > 0).mean():.0%}")


def evtable(lbl, E, cols, split='2024-01-01', key='d'):
    print(f"  {lbl}")
    for c in cols:
        for nm, m in (('IS <2024', E[key] < split), ('OOS 2024+', E[key] >= split), ('all', E[key].notna())):
            print("    " + ann(f"{c:5s} {nm:9s}", E.loc[m, c]))
