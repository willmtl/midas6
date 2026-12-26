"""Ideas 355-365 (engine/reports/new_ideas_2026-12-27.md, "buyback day trade"), 2026-12-27.
Each rule: first on the day-trade sample (buyback_authsize_rows.csv, size >= 5%, mcap >= $1B, open -> close vs SPY net 10 bp;
IS 2016-2020 / OOS 2021+ as in buyback_authsize.md), then inside the main strategy (buyback column per-event multiplier,
bb_eval vs the baseline; random control of the same count, 20 seeds).
  355 5-session run-up to the filing close >= +8% -> skip
  356 next open gap > +4% -> skip; gap <= 0 -> 1.5x
  357 first program in 3 years (no earlier row of the same ticker in the full parse 30 days .. 3 years before) -> 1.5x
  358 authorization <= cash (CashAndCashEquivalentsAtCarryingValue, last quarter-end >= 45 days before filing) -> 1.5x
  359 dividend raise around the filing (next ex-dividend within 75 days > previous by 0.5%) -> 1.5x
  360 63-session return <= -20% vs > 0: 1.5x the stronger cohort if IS and OOS agree
  361 size >= 10% -> 1.5x
  362 QQQ opens < -1% vs prior close -> skip
  363 20-day FINRA short-volume ratio in the top tercile of the name's history -> 1.5x
  364 acceptance time: after close (16:00-17:30) vs pre-market; IS-chosen better half 1.5x / worse half skipped
  365 sector ETF open gap same sign and >= 50% of the stock's -> skip
Run: deck-stack exec backend -- timeout 3500 env PYTHONPATH=/app python -u -W ignore engine/experiments/ideas100d/n355_365.py"""
exec(open('engine/experiments/ideas100d/sh.py').read())
import glob
_s = open('engine/experiments/ideas100d/n339_347.py').read()
CIK = json.load(open("engine/.cache/backend/bb/sec_ticker_cik.json"))
exec(_s[_s.index("SIC = json.load"):_s.index("pb['etf'] = ")])          # sec_etf(t): SIC -> sector ETF

EA = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed'])      # full parse (any size), for 357
EA['ticker'] = EA.ticker.astype(str)
S = EA[(EA.sz >= .05) & (EA.mcap >= 1e9)].dropna(subset=['oc']).reset_index(drop=True)
S['x'] = S.oc - .001
S['oos'] = S.filed >= '2021-01-01'
print(f"\nday-trade sample: {len(S)} events ({S.filed.min().date()} .. {S.filed.max().date()}), IS {int((~S.oos).sum())}, OOS {int(S.oos.sum())}; "
      f"main-frame events (2020+): {len(E)}")

PXB = {}
def bars(t):
    if t not in PXB:
        b = None
        for tt in (t, t.replace('.', '-'), t.replace('-', '.')):
            try:
                b = data.bars(tt)
                if b is not None and len(b):
                    break
            except Exception:
                b = None
        if b is not None and len(b):
            b = b.copy(); b.index = pd.to_datetime(b.index).normalize()
        PXB[t] = b
    return PXB[t]

def feat(r):
    b = bars(r.ticker)
    out = dict(ru5=np.nan, r63=np.nan, o_td=np.nan, c_f=np.nan, td=pd.NaT)
    if b is None or len(b) < 70:
        return out
    c = b.close.values; i = int(b.index.searchsorted(r.filed, 'right')) - 1
    if i < 64 or i + 1 >= len(b):
        return out
    out.update(ru5=c[i] / c[i - 5] - 1, r63=c[i] / c[i - 63] - 1, td=b.index[i + 1])
    return out
S = pd.concat([S, pd.DataFrame([feat(r) for r in S.itertuples()], index=S.index)], axis=1)
print(f"  bars found for {int(S.ru5.notna().sum())} of {len(S)}")

key = lambda df: df.ticker.astype(str) + '|' + pd.to_datetime(df.filed).dt.strftime('%Y-%m-%d')
S['k'] = key(S); E['k'] = key(E)
miss = (~E.k.isin(S.k)).sum()
print(f"  main-frame events not in the sample frame: {miss}")


def tst(v):
    v = np.asarray(v, float); v = v[~np.isnan(v)]
    if len(v) < 2:
        return f"n {len(v)}" + (f", mean {100 * v.mean():+.2f}%" if len(v) else "")
    return (f"n {len(v)}, mean {100 * v.mean():+.2f}%, med {100 * np.median(v):+.2f}%, t {v.mean() / (v.std(ddof=1) / np.sqrt(len(v))):.1f}, "
            f"w/o best 5 {100 * np.sort(v)[:-5].mean() if len(v) > 5 else np.nan:+.2f}%")


def split(lbl, flag, name_yes='yes', name_no='no'):
    """flag: bool/NaN Series on S. Prints IS / OOS cohort stats."""
    f = pd.Series(flag, index=S.index)
    for nm, m in ((name_yes, f == True), (name_no, f == False)):
        print(f"   {lbl} {nm:4s} IS: {tst(S.x[m & ~S.oos])} | OOS: {tst(S.x[m & S.oos])}")
    u = f.isna().sum()
    if u:
        print(f"   {lbl} unknown: {u}")


def to_main(col):
    """per-E values of a sample column (by ticker|filed)."""
    return E.k.map(S.set_index('k')[col].to_dict() if S.k.is_unique else S.drop_duplicates('k').set_index('k')[col].to_dict())


def bb_ctrl(lbl, m, seeds=20):
    m = np.asarray(m, float); ch = m != 1; n = int(ch.sum())
    if n == 0:
        return
    vals = np.unique(m[ch]); res = []
    for sd_ in range(seeds):
        rng = np.random.default_rng(sd_); mm = np.ones(len(E))
        mm[rng.choice(len(E), n, replace=False)] = rng.choice(vals, n) if len(vals) > 1 else vals[0]
        ob, ab = bbmod(mm); res.append(stats(quiet(None, None, ob, ab)))
    d = lambda k: np.median([r[k] - SB[k] for r in res])
    print(f"  CONTROL {lbl:50s} 20-seed median vs base IS {100 * d('ci'):+.1f}/{d('si'):+.2f}, OOS {100 * d('co'):+.1f}/{d('so'):+.2f}, "
          f"ex-top10 {100 * d('ct'):+.1f}/{d('st'):+.2f} | seeds passing {sum(passes(r) for r in res)}/{seeds}")


def main(lbl, m, ctrl=True):
    m = np.asarray(m, float)
    print(f"  {lbl}: changes {int((m != 1).sum())} of {len(E)} main-frame events "
          f"(IS {int(((m != 1) & (E.td < '2024-01-01').values).sum())}, OOS {int(((m != 1) & (E.td >= '2024-01-01').values).sum())})")
    bb_eval(lbl, m)
    if ctrl:
        bb_ctrl(lbl, m)


# ---------------------------------------------------------------- 355
print("\n=== 355: 5-session run-up to the filing close >= +8% -> skip ===")
split("run-up >= 8%", (S.ru5 >= .08).where(S.ru5.notna()))
split("run-up >= 5%", (S.ru5 >= .05).where(S.ru5.notna()))
split("run-up <= 0", (S.ru5 <= 0).where(S.ru5.notna()))
v = to_main('ru5')
main("355 skip run-up >= 8%", np.where(v >= .08, 0., 1.))
main("355b skip run-up >= 5%", np.where(v >= .05, 0., 1.), ctrl=False)

# ---------------------------------------------------------------- 356
print("\n=== 356: next open gap > +4% -> skip; gap <= 0 -> 1.5x (buyback_authsize.md already splits big vs small by gap) ===")
split("gap > 4%", (S.gap > .04).where(S.gap.notna()))
split("gap <= 0", (S.gap <= 0).where(S.gap.notna()))
v = to_main('gap')
main("356 skip gap > 4%", np.where(v > .04, 0., 1.))
main("356b gap <= 0 1.5x", np.where(v <= 0, 1.5, 1.))
main("356c both", np.where(v > .04, 0., np.where(v <= 0, 1.5, 1.)), ctrl=False)

# ---------------------------------------------------------------- 357
print("\n=== 357: first program in 3 years (no earlier parsed authorization 30 days .. 3 years before) -> 1.5x ===")
def first(r):
    if r.filed < pd.Timestamp('2019-10-04'):
        return np.nan                                              # parse starts 2016-10: 3-year look-back not complete
    g = EA[(EA.ticker == r.ticker) & (EA.filed < r.filed - pd.Timedelta(days=30)) & (EA.filed >= r.filed - pd.Timedelta(days=3 * 365))]
    return float(len(g) == 0)
S['first'] = [first(r) for r in S.itertuples()]
split("first in 3y", S['first'].map({1.: True, 0.: False}))
v = to_main('first')
main("357 first program 1.5x", np.where(v == 1, 1.5, 1.))
main("357b renewal skip", np.where(v == 0, 0., 1.), ctrl=False)

# ---------------------------------------------------------------- 358
print("\n=== 358: authorization <= cash and equivalents (last quarter-end >= 45 days before) -> 1.5x ===")
CK = json.load(open('engine/.cache/backend/bb/sec_ticker_cik.json'))
CS = pd.read_parquet('engine/.cache/sec_xbrl/frames/CashAndCashEquivalentsAtCarryingValue.parquet', columns=['cik', 'end', 'val'])
cg = {c: g.sort_values('end') for c, g in CS.groupby('cik')}
def cash(r):
    c = CK.get(r.ticker) or CK.get(r.ticker.replace('.', '-')) or CK.get(r.ticker.replace('-', '.'))
    if not c:
        return np.nan
    g = cg.get(int(c))
    if g is None:
        return np.nan
    g = g[(g.end <= r.filed - pd.Timedelta(days=45)) & (g.end >= r.filed - pd.Timedelta(days=200))]
    return float(g.val.iloc[-1]) if len(g) else np.nan
S['cash'] = [cash(r) for r in S.itertuples()]
S['cov'] = (S.auth <= S.cash).where(S.cash.notna())
print(f"  cash known for {int(S.cash.notna().sum())} of {len(S)}; covered {int((S['cov'] == True).sum())} "
      "(cash only, no short-term investments tag on disk; frames = latest filed value per period, not point-in-time)")
split("auth <= cash", S['cov'])
v = to_main('cov')
main("358 auth <= cash 1.5x", np.where(v == True, 1.5, 1.))

# ---------------------------------------------------------------- 359
print("\n=== 359: dividend raise around the filing -> 1.5x ===")
DV = {}
def divs(t):
    if t not in DV:
        fs = [f for tt in {t, t.replace('.', '-'), t.replace('-', '.')} for f in glob.glob(f'engine/.cache/dividends/{tt}.parquet') + glob.glob(f'engine/.cache/dividends/{tt}_2*.parquet')]
        d = pd.concat([pd.read_parquet(f) for f in fs]) if fs else None
        if d is not None and len(d):
            d = d.assign(ex=pd.to_datetime(d.ex_dividend_date)).drop_duplicates('ex').sort_values('ex')
        DV[t] = d
    return DV[t]
def raise_(r):
    d = divs(r.ticker)
    if d is None or not len(d):
        return np.nan
    prev = d[(d.ex <= r.filed) & (d.ex >= r.filed - pd.Timedelta(days=200))]; nxt = d[(d.ex > r.filed) & (d.ex <= r.filed + pd.Timedelta(days=75))]
    if not len(prev) or not len(nxt):
        return 0.                                                 # no regular dividend around the filing = no raise
    return float(nxt.cash_amount.iloc[0] > 1.005 * prev.cash_amount.iloc[-1])
S['draise'] = [raise_(r) for r in S.itertuples()]
print(f"  dividend files for {sum(divs(t) is not None for t in S.ticker.unique())} of {S.ticker.nunique()} tickers; "
      f"raise events {int((S.draise == 1).sum())} (IS {int(((S.draise == 1) & ~S.oos).sum())}, OOS {int(((S.draise == 1) & S.oos).sum())})")
split("dividend raise", S.draise.map({1.: True, 0.: False}))
v = to_main('draise')
if (S.draise == 1).sum() >= 30:
    main("359 dividend raise 1.5x", np.where(v == 1, 1.5, 1.))
else:
    print("  -> fewer than 30 events: blocked by the idea's own sample rule")

# ---------------------------------------------------------------- 360
print("\n=== 360: 63-session return <= -20% vs > 0 ===")
S['dd20'] = np.where(S.r63 <= -.20, 'down', np.where(S.r63 > 0, 'up', np.where(S.r63.notna(), 'mid', 'na')))
for c_ in ('down', 'up', 'mid'):
    m_ = S.dd20 == c_
    print(f"   63d {c_:4s} IS: {tst(S.x[m_ & ~S.oos])} | OOS: {tst(S.x[m_ & S.oos])}")
v = E.k.map(S.drop_duplicates('k').set_index('k').dd20.to_dict())
main("360 63d <= -20% 1.5x", np.where(v == 'down', 1.5, 1.))
main("360b 63d > 0 1.5x", np.where(v == 'up', 1.5, 1.))

# ---------------------------------------------------------------- 361
print("\n=== 361: size >= 10% -> 1.5x ===")
split("size >= 10%", S.sz >= .10)
v = to_main('sz')
main("361 size >= 10% 1.5x", np.where(v >= .10, 1.5, 1.))
main("361b size 5-10% skip (>= 10% only)", np.where(v < .10, 0., 1.), ctrl=False)

# ---------------------------------------------------------------- 362
print("\n=== 362: QQQ opens < -1% vs prior close -> skip ===")
q = bars('QQQ'); qg = (q.open / q.close.shift(1) - 1)
S['qgap'] = S.td.map(qg)
split("QQQ open < -1%", (S.qgap < -.01).where(S.qgap.notna()))
split("QQQ open < -0.5%", (S.qgap < -.005).where(S.qgap.notna()))
v = to_main('qgap')
main("362 skip QQQ open < -1%", np.where(v < -.01, 0., 1.))
main("362b skip QQQ open < -0.5%", np.where(v < -.005, 0., 1.), ctrl=False)

# ---------------------------------------------------------------- 363
print("\n=== 363: 20-day FINRA short-volume ratio in the top tercile of the name's history -> 1.5x ===")
FN = pd.read_parquet('engine/.cache/finra_shvol_202612.parquet', columns=['Date', 'Symbol', 'ShortVolume', 'TotalVolume'])
FN['Date'] = pd.to_datetime(FN.Date.astype(str))
print(f"  FINRA short volume on disk {FN.Date.min().date()} .. {FN.Date.max().date()}")
FN = FN[FN.Symbol.isin(set(S.ticker) | set(S.ticker.str.replace('-', '.')) | set(S.ticker.str.replace('.', '-')))]
FN['sr'] = FN.ShortVolume / FN.TotalVolume.where(FN.TotalVolume > 0)
fg = {t: g.set_index('Date').sr.sort_index() for t, g in FN.groupby('Symbol')}
def svr(r):
    s = fg.get(r.ticker, fg.get(r.ticker.replace('-', '.'), fg.get(r.ticker.replace('.', '-'))))
    if s is None:
        return np.nan
    s = s[s.index <= r.filed]
    if len(s) < 270:
        return np.nan
    r20 = s.rolling(20).mean().dropna()
    return float((r20.iloc[:-1] < r20.iloc[-1]).mean())            # percentile of today's 20d ratio in the name's history
S['svp'] = [svr(r) for r in S.itertuples()]
print(f"  percentile known for {int(S.svp.notna().sum())} of {len(S)}")
split("short-vol top tercile", (S.svp >= 2 / 3).where(S.svp.notna()))
v = to_main('svp')
main("363 short-volume top tercile 1.5x", np.where(v >= 2 / 3, 1.5, 1.))

# ---------------------------------------------------------------- 364
print("\n=== 364: acceptance time: after close (16:00-17:30) vs pre-market ===")
XR = pd.read_csv('engine/reports/buyback_authsize_ext_rows.csv', parse_dates=['filed'])
XR['k'] = key(XR)
S['win'] = S.k.map(XR.drop_duplicates('k').set_index('k').win.to_dict())
print(f"  acceptance known for {int(S.win.notna().sum())} of {len(S)}: {S.win.value_counts().to_dict()}")
for c_ in ('post', 'pre', 'regular', 'late'):
    m_ = S.win == c_
    print(f"   accepted {c_:7s} IS: {tst(S.x[m_ & ~S.oos])} | OOS: {tst(S.x[m_ & S.oos])}")
isp, ispr = S.x[(S.win == 'post') & ~S.oos].mean(), S.x[(S.win == 'pre') & ~S.oos].mean()
better, worse = ('post', 'pre') if isp > ispr else ('pre', 'post')
print(f"  IS-chosen better half: {better} (IS mean post {100 * isp:+.2f}% vs pre {100 * ispr:+.2f}%)")
v = E.k.map(S.drop_duplicates('k').set_index('k').win.to_dict())
main(f"364 {better} 1.5x", np.where(v == better, 1.5, 1.))
main(f"364b skip {worse}", np.where(v == worse, 0., 1.))

# ---------------------------------------------------------------- 365
print("\n=== 365: sector ETF open gap same sign and >= 50% of the stock's -> skip ===")
S['etf'] = S.ticker.map(sec_etf)
def egap(r):
    if not isinstance(r.etf, str) or pd.isna(r.td):
        return np.nan
    b = bars(r.etf)
    try:
        return float(b.open.loc[r.td] / b.close[b.index < r.td].iloc[-1] - 1)
    except Exception:
        return np.nan
S['eg'] = [egap(r) for r in S.itertuples()]
S['mkt'] = ((np.sign(S.eg) == np.sign(S.gap)) & (S.eg.abs() >= .5 * S.gap.abs())).where(S.eg.notna() & S.gap.notna())
print(f"  sector ETF gap known for {int(S.eg.notna().sum())} of {len(S)}; ETF explains the gap: {int((S.mkt == True).sum())}")
split("sector gap >= 50%", S.mkt)
v = to_main('mkt')
main("365 skip sector-driven gap", np.where(v == True, 0., 1.))

S.drop(columns=['k']).to_csv('/tmp/n355_feat.csv', index=False)
