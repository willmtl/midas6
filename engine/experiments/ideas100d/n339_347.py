"""Ideas 339-347 (engine/reports/new_ideas_2026-12-27.md), 2026-12-27: confirmation of the shares-leg 4% day signal from other data on
disk, inside the main strategy (sh.py harness: main weights, rerun stack, VIX/VIX3M gate, no leverage, 20 first-come slots).
  339 insider open-market purchase (Form 4 code P, edgar/f345s/*_no4a) in the 90 days before the signal -> 1.5x slot
  340 buyback authorization >= 5% of market cap (buyback_authsize_rows.csv) in the 90 days before the signal -> 1.5x slot
  341 FINRA off-exchange short-volume ratio over the pullback days below the name's 60-day median -> arm, else skip
  342 call open interest +20% (sig -> sig+1) in 0.25-0.50 delta, 30-60 DTE calls -> 1.25x (open_interest + chain_eod, delta from BS IV)
  343 0.50-delta IV term structure on the arm day: 30-day IV > 90-day IV -> skip (chain_eod 16:15 EOD mids)
  344 GDELT GKG coverage / tone of the company name on the signal day (split; blocked if < 30 matched trades a year)
  345 8-K filed within 1 session of the signal (edgar/8k) -> split, better IS cohort 1.25x
  346 sector ETF rose >= 75% as much as the name on the signal day -> skip
  347 total option volume on the signal day >= 3 x its 20-day average -> 1.25x
  deck-stack exec backend -- timeout 3000 env PYTHONPATH=/app python -W ignore engine/experiments/ideas100d/n339_347.py"""
import glob
exec(open('engine/experiments/ideas100d/sh.py').read())


class norm:                       # normal CDF without scipy (Abramowitz-Stegun 7.1.26, error < 1.5e-7)
    @staticmethod
    def cdf(x):
        x = np.asarray(x, float) / 2 ** .5; s = np.sign(x); a = np.abs(x); t = 1 / (1 + .3275911 * a)
        y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - .284496736) * t + .254829592) * t * np.exp(-a * a)
        return .5 * (1 + s * y)


pb = PB.copy(); post = (pb.d_in >= '2020-01-01').to_numpy(); IS_ = post & (pb.d_in < '2024-01-01').to_numpy(); OOS_ = (pb.d_in >= '2024-01-01').to_numpy()
taken = lambda m: int(((m != 1) & post).sum())
SS = pd.DatetimeIndex(sess)
sidx = lambda d: int(SS.searchsorted(pd.Timestamp(d)))
print(tstats(pb.r[post], "live shares-leg trades 2020+"))


def filt(lbl, keep, ctrl=True, known=None):
    keep = np.asarray(keep, bool); n = taken(np.where(keep, 1, 0))
    print(f"\n {lbl}: removes {n} of {post.sum()} trades 2020+" + (f" (known for {int((known & post).sum())})" if known is not None else "") + "; "
          + tstats(pb.r[post & ~keep], "removed") + " | " + tstats(pb.r[post & keep], "kept"))
    O_, A_, _, _ = build(pb, keep.astype(float)); e, a = sh_eval(lbl, O_, A_, ref=EB0, rl='rebuilt base')
    if ctrl and n:
        rand_ctrl(lbl, pb, None, n, 'drop', pool=post if known is None else post & known)
    return e


def size(lbl, m, ctrl_x=None, pool=None):
    m = np.asarray(m, float)
    print(f"\n {lbl}: resizes {taken(m)} of {post.sum()} trades 2020+ (" + ", ".join(f"x{v:g}: {int(((m == v) & post).sum())}" for v in sorted(set(m))) + ")")
    for v in sorted(set(m)):
        print("   " + tstats(pb.r[IS_ & (m == v)], f"x{v:g} IS") + " | " + tstats(pb.r[OOS_ & (m == v)], f"OOS"))
    O_, A_, _, _ = build(pb, m); e, a = sh_eval(lbl, O_, A_, ref=EB0, rl='rebuilt base')
    if ctrl_x:
        rand_ctrl(lbl, pb, None, int(((m == ctrl_x) & post).sum()), ctrl_x, pool=post if pool is None else post & pool)
    return e


def split(lbl, flag):
    for nm, f in (("yes", flag == 1), ("no", flag == 0), ("unknown", np.isnan(flag))):
        print(f"   {lbl} {nm}: " + tstats(pb.r[IS_ & f], "IS") + " | " + tstats(pb.r[OOS_ & f], "OOS"))


# ---------------------------------------------------------------- 339
print("\n=== 339: insider open-market purchase in the 90 days before the signal -> 1.5x ===")
f4 = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob('engine/.cache/edgar/f345s/*_no4a.parquet'))], ignore_index=True)
f4 = f4[f4.value > 0]; f4['ticker'] = f4.ticker.str.replace('.', '-', regex=False)
g4 = {t: g.filed.sort_values().to_numpy() for t, g in f4.groupby('ticker')}
alias = {'META': ['FB'], 'FB_old': ['FB'], 'GOOGL': ['GOOG'], 'GOOG': ['GOOGL']}
def ins(r, days=90, minv=0):
    out = 0
    for tk in [r.t.replace('.', '-')] + alias.get(r.t, []):
        g = f4[(f4.ticker == tk) & (f4.value >= minv)].filed if minv else pd.Series(g4.get(tk, []))
        if len(g) and ((g > r.sig - pd.Timedelta(days=days)) & (g <= r.sig)).any():
            out = 1
    return out
print(f"  Form 4 purchases on disk: {len(f4)} filings {f4.filed.min().date()} .. {f4.filed.max().date()}")
pb['ins'] = [ins(r) for r in pb.itertuples()]
size("339 insider buy <= 90d 1.5x", np.where(pb.ins == 1, 1.5, 1.), 1.5)
pb['ins100k'] = [ins(r, 90, 1e5) for r in pb.itertuples()]
size("339b insider buy >= $100k <= 90d 1.5x", np.where(pb.ins100k == 1, 1.5, 1.), 1.5)
pb['ins30'] = [ins(r, 30) for r in pb.itertuples()]
size("339c insider buy <= 30d 1.5x", np.where(pb.ins30 == 1, 1.5, 1.))

# ---------------------------------------------------------------- 340
print("\n=== 340: buyback authorization >= 5% of market cap in the 90 days before the signal -> 1.5x ===")
BR = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed'])
BR['ticker'] = BR.ticker.str.replace('.', '-', regex=False)
def bbk(r, days=90, smin=.05):
    g = BR[(BR.sz >= smin) & BR.ticker.isin([r.t.replace('.', '-')] + alias.get(r.t, []))].filed
    return int(((g > r.sig - pd.Timedelta(days=days)) & (g <= r.sig)).any())
pb['bb'] = [bbk(r) for r in pb.itertuples()]
print(f"  authorization rows {len(BR)} ({BR.filed.min().date()} .. {BR.filed.max().date()}), sz >= 5%: {(BR.sz >= .05).sum()}")
size("340 buyback auth >= 5% <= 90d 1.5x", np.where(pb.bb == 1, 1.5, 1.), 1.5)
pb['bb2'] = [bbk(r, 90, .02) for r in pb.itertuples()]
size("340b buyback auth >= 2% <= 90d 1.5x", np.where(pb.bb2 == 1, 1.5, 1.), 1.5)

# ---------------------------------------------------------------- 341
print("\n=== 341: FINRA short-volume ratio on the pullback days below the name's 60-day median ===")
FN = pd.read_parquet('engine/.cache/finra_shvol_202612.parquet', columns=['Date', 'Symbol', 'ShortVolume', 'TotalVolume'])
FN['Date'] = pd.to_datetime(FN.Date.astype(str)); FN = FN[FN.Symbol.isin(set(pb.t.str.replace('-', '.')) | set(pb.t) | {'FB'})]
FN['sr'] = FN.ShortVolume / FN.TotalVolume.where(FN.TotalVolume > 0)
fg = {t: g.set_index('Date').sr.sort_index() for t, g in FN.groupby('Symbol')}
def svr(r):
    s = fg.get(r.t) if r.t in fg else fg.get(r.t.replace('-', '.'), fg.get('FB') if r.t in ('META', 'FB_old') else None)
    if s is None or pd.isna(r.arm):
        return np.nan
    pre = s[(s.index < r.sig) & (s.index >= r.sig - pd.Timedelta(days=90))].tail(60); pbk = s[(s.index > r.sig) & (s.index <= r.arm)]
    if len(pre) < 40 or len(pbk) == 0:
        return np.nan
    return pbk.mean() - pre.median()
pb['svr'] = [svr(r) for r in pb.itertuples()]
kn = pb.svr.notna().to_numpy()
print(f"  short-volume ratio known for {int((kn & post).sum())} of {post.sum()} trades 2020+; below median {int(((pb.svr < 0) & post).sum())}")
filt("341 pullback short-volume ratio < 60d median", ~(pb.svr >= 0).to_numpy(), known=kn)
filt("341b ... < 60d median - 2 pts", ~(pb.svr >= -.02).to_numpy(), ctrl=False)
size("341c below median 1.25x", np.where(pb.svr < 0, 1.25, 1.), 1.25, pool=kn)

# ---------------------------------------------------------------- chains (342, 343, 347)
def bs_iv(mid, S, K, T, cp, r=.03):
    lo, hi = np.full(len(mid), 1e-3), np.full(len(mid), 5.)
    for _ in range(60):
        v = (lo + hi) / 2; d1 = (np.log(S / K) + (r + v * v / 2) * T) / (v * np.sqrt(T)); d2 = d1 - v * np.sqrt(T)
        px = np.where(cp, S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2), K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1))
        hi = np.where(px > mid, v, hi); lo = np.where(px > mid, lo, v)
    return (lo + hi) / 2

def bs_delta(S, K, T, v, r=.03):
    return norm.cdf((np.log(S / K) + (r + v * v / 2) * T) / (v * np.sqrt(T)))

PX = {}
def px(t):
    if t not in PX:
        b = data.bars(t.replace('_old', '')); b.index = pd.to_datetime(b.index).normalize(); PX[t] = b
    return PX[t]

CH = {}
def chain(t, d):
    y = pd.Timestamp(d).year; k = (t, y)
    if k not in CH:
        f = f'engine/.cache/chain_eod/{t}/{y}.parquet'
        CH[k] = pd.read_parquet(f) if os.path.exists(f) else None
    c = CH[k]
    return None if c is None else c[c.date == pd.Timestamp(d)]

def calls_delta(t, d):
    c = chain(t, d)
    if c is None or not len(c):
        return None
    try:
        S = float(px(t).close.asof(pd.Timestamp(d)))
    except Exception:
        return None
    c = c[(c.bid > 0) & (c.ask > c.bid)].copy(); c['T'] = (c.expiration - c.date).dt.days / 365
    c = c[c['T'] > 2 / 365]
    c['mid'] = (c.bid + c.ask) / 2; cp = (c.right == 'C').to_numpy()
    c['iv'] = bs_iv(c.mid.to_numpy(), S, c.strike.to_numpy(), c['T'].to_numpy(), cp)
    c['delta'] = np.where(cp, bs_delta(S, c.strike.to_numpy(), c['T'].to_numpy(), c.iv.to_numpy()), bs_delta(S, c.strike.to_numpy(), c['T'].to_numpy(), c.iv.to_numpy()) - 1)
    return c[(c.iv > .02) & (c.iv < 4.9)]

print("\n=== 342: call open interest +20% (signal day -> next day) in 0.25-0.50 delta, 30-60 DTE calls -> 1.25x ===")
OIT = set(os.listdir('engine/.cache/open_interest'))
def oi_chg(r):
    if r.t not in OIT or r.sig < pd.Timestamp('2020-01-01'):
        return np.nan
    c = calls_delta(r.t, r.sig)
    if c is None or not len(c):
        return np.nan
    c = c[(c.right == 'C') & c.delta.between(.25, .5) & ((c.expiration - c.date).dt.days.between(30, 60))]
    d1 = SS[min(sidx(r.sig) + 1, len(SS) - 1)]
    oi = []
    for d in (r.sig, d1):
        f = f'engine/.cache/open_interest/{r.t}/{pd.Timestamp(d).year}.parquet'
        if not os.path.exists(f):
            return np.nan
        o = pd.read_parquet(f); o = o[(o.date == d) & (o.right == 'C')]
        oi.append(o.merge(c[['expiration', 'strike']], on=['expiration', 'strike']).open_interest.sum())
    return oi[1] / oi[0] - 1 if oi[0] > 0 else np.nan
pb['oic'] = [oi_chg(r) for r in pb.itertuples()]
kn = pb.oic.notna().to_numpy()
print(f"  call OI change known for {int((kn & post).sum())} of {post.sum()} trades 2020+ (open_interest covers {len(OIT)} tickers); "
      f">= +20%: {int(((pb.oic >= .2) & post).sum())}")
split("call OI +20%", np.where(pb.oic.isna(), np.nan, (pb.oic >= .2).astype(float)))
size("342 call OI +20% 1.25x", np.where(pb.oic >= .2, 1.25, 1.), 1.25, pool=kn)

print("\n=== 343: 0.50-delta IV term structure on the arm day: 30-day IV > 90-day IV -> skip ===")
def term(r):
    if pd.isna(r.arm) or r.arm < pd.Timestamp('2020-01-01'):
        return np.nan
    c = calls_delta(r.t, r.arm)
    if c is None or not len(c):
        return np.nan
    c = c[c.right == 'C']; c['dte'] = (c.expiration - c.date).dt.days
    iv = {}
    for tgt in (30, 90):
        ex = c.loc[(c.dte - tgt).abs().idxmin()] if len(c) else None
        if ex is None or abs(ex.dte - tgt) > tgt * .5:
            return np.nan
        e_ = c[c.expiration == ex.expiration]
        iv[tgt] = e_.loc[(e_.delta - .5).abs().idxmin()].iv
    return iv[30] - iv[90]
pb['term'] = [term(r) for r in pb.itertuples()]
kn = pb.term.notna().to_numpy()
print(f"  term structure known for {int((kn & post).sum())} of {post.sum()} trades 2020+; inverted {int(((pb.term > 0) & post).sum())}")
split("inverted", np.where(pb.term.isna(), np.nan, (pb.term > 0).astype(float)))
filt("343 skip inverted 30d > 90d IV", ~(pb.term > 0).to_numpy(), known=kn)
filt("343b skip strongly inverted (30d > 90d + 5 pts)", ~(pb.term > .05).to_numpy(), ctrl=False)

print("\n=== 347: total option volume on the signal day >= 3 x 20-day average -> 1.25x ===")
def ovol(r):
    if r.sig < pd.Timestamp('2020-02-01'):
        return np.nan
    fs = [f'engine/.cache/chain_eod/{r.t}/{y}.parquet' for y in (r.sig.year - 1, r.sig.year)]
    fs = [f for f in fs if os.path.exists(f)]
    if not fs:
        return np.nan
    v = pd.concat([pd.read_parquet(f, columns=['date', 'volume']) for f in fs]).groupby('date').volume.sum().sort_index()
    if r.sig not in v.index:
        return np.nan
    pre = v[v.index < r.sig].tail(20)
    return v[r.sig] / pre.mean() if len(pre) >= 15 and pre.mean() > 0 else np.nan
pb['ovr'] = [ovol(r) for r in pb.itertuples()]
kn = pb.ovr.notna().to_numpy()
print(f"  option volume ratio known for {int((kn & post).sum())} of {post.sum()} trades 2020+; >= 3x: {int(((pb.ovr >= 3) & post).sum())}; median {pb.ovr.median():.2f}")
split("option volume >= 3x", np.where(pb.ovr.isna(), np.nan, (pb.ovr >= 3).astype(float)))
size("347 option volume >= 3x 1.25x", np.where(pb.ovr >= 3, 1.25, 1.), 1.25, pool=kn)
size("347b option volume >= 2x 1.25x", np.where(pb.ovr >= 2, 1.25, 1.))

# ---------------------------------------------------------------- 344
print("\n=== 344: GDELT GKG coverage / tone of the company name on the signal day ===")
CT = pd.read_parquet('engine/.cache/edgar/company_tickers.parquet')
tcol = 'ticker' if 'ticker' in CT.columns else CT.columns[CT.columns.str.contains('tick')][0]
ncol = 'title' if 'title' in CT.columns else CT.columns[CT.columns.str.contains('title|name')][0]
nm = dict(zip(CT[tcol].str.upper(), CT[ncol]))
import re
SUF = r'\b(inc|incorporated|corp|corporation|co|company|ltd|plc|holdings?|group|class [abc]|the|n\.?v|s\.?a|lp|llc|/de|/md|/new)\b'
norm_ = lambda s: re.sub(r'\s+', ' ', re.sub(SUF, ' ', re.sub(r'[^a-z0-9/ ]', ' ', str(s).lower()))).strip()
GK = {}
def gkg(d):
    k = pd.Timestamp(d).strftime('%Y%m%d')
    if k not in GK:
        f = f'engine/.cache/gdelt/gkg/{k}.parquet'
        GK[k] = None
        if os.path.exists(f):
            g = pd.read_parquet(f); g['n'] = g.org.map(norm_); GK[k] = g.groupby('n').agg(arts=('arts', 'sum'), tone=('tone', 'mean'))
    return GK[k]
def news(r):
    n_ = norm_(nm.get(r.t.replace('_old', ''), nm.get(r.t.replace('-', '.'), '')))
    g = gkg(r.sig)
    if not n_ or g is None:
        return (np.nan, np.nan, n_)
    return (g.arts.get(n_, 0), g.tone.get(n_, np.nan), n_)
NW = [news(r) for r in pb.itertuples()]
pb['arts'] = [x[0] for x in NW]; pb['tone'] = [x[1] for x in NW]
mt = (pb.arts > 0).to_numpy()
yrs = pb[post].groupby(pb.d_in[post].dt.year).apply(lambda g: int((g.arts > 0).sum()))
print(f"  matched (>= 1 article on the signal day) {int((mt & post).sum())} of {post.sum()} trades 2020+; per year " + ", ".join(f"{y}: {v}" for y, v in yrs.items()))
print("  unmatched names: " + ", ".join(sorted({x[2] for x, m_ in zip(NW, mt) if not m_})[:40]))
split("covered", np.where(pb.arts.isna(), np.nan, mt.astype(float)))
split("tone > 0 (covered)", np.where(~mt, np.nan, (pb.tone > 0).astype(float)))
if (yrs < 30).any():
    print("  -> fewer than 30 matched trades a year: blocked by the idea's own sample rule (the live leg has ~23 trades a year in total)")
filt("344 (info) skip uncovered", mt | pb.arts.isna().to_numpy(), ctrl=False)
filt("344 (info) skip covered with tone <= 0", ~(mt & (pb.tone <= 0).to_numpy()), ctrl=False)

# ---------------------------------------------------------------- 345
print("\n=== 345: 8-K filed within 1 session of the signal day ===")
CIK = json.load(open('engine/.cache/backend/bb/sec_ticker_cik.json'))
K8 = {}
def k8(r):
    c = CIK.get(r.t) or CIK.get(r.t.replace('.', '-')) or CIK.get(r.t.replace('-', '.')) or (CIK.get('META') if r.t == 'FB_old' else None)
    if not c:
        return np.nan
    c = str(int(c))
    if c not in K8:
        f = f'engine/.cache/edgar/8k/{c}.parquet'
        K8[c] = None
        if os.path.exists(f):
            k = pd.read_parquet(f); k = k[k.form.astype(str).str.startswith('8-K')]; K8[c] = pd.to_datetime(k.filingDate).sort_values().to_numpy()
    if K8[c] is None:
        return np.nan
    i = sidx(r.sig); lo, hi = SS[max(i - 1, 0)], SS[min(i + 1, len(SS) - 1)]
    fd = pd.DatetimeIndex(K8[c])
    if len(fd) == 0 or fd.min() > r.sig:
        return np.nan
    return int(((fd >= lo) & (fd <= hi)).any())
pb['k8'] = [k8(r) for r in pb.itertuples()]
kn = pb.k8.notna().to_numpy()
print(f"  8-K history known for {int((kn & post).sum())} of {post.sum()} trades 2020+; with an 8-K within 1 session {int(((pb.k8 == 1) & post).sum())}")
split("8-K", pb.k8.to_numpy(float))
isy, isn = pb.r[IS_ & (pb.k8 == 1).to_numpy()].mean(), pb.r[IS_ & (pb.k8 == 0).to_numpy()].mean()
better = 1 if isy > isn else 0
print(f"  IS-chosen better cohort: {'with 8-K' if better else 'without 8-K'} (IS mean {isy:+.2%} vs {isn:+.2%})")
size(f"345 {'8-K' if better else 'no 8-K'} cohort 1.25x", np.where(pb.k8 == better, 1.25, 1.), 1.25, pool=kn)

# ---------------------------------------------------------------- 346
print("\n=== 346: sector ETF rose >= 75% as much as the name on the signal day -> skip ===")
SIC = json.load(open('engine/.cache/backend/bb/sic.json'))
XLC_ = {'GOOGL', 'GOOG', 'META', 'FB_old', 'NFLX', 'DIS', 'CMCSA', 'T', 'VZ', 'TMUS', 'CHTR', 'EA', 'TTWO', 'WBD', 'SPOT'}
def sec_etf(t):
    if t in XLC_:
        return 'XLC'
    c = CIK.get(t) or CIK.get(t.replace('.', '-'))
    s = int(SIC.get(str(int(c)), 0)) if c else 0
    if s == 3674: return 'SMH'
    if 3570 <= s <= 3579 or 3660 <= s <= 3679 or 7370 <= s <= 7379 or 3820 <= s <= 3829: return 'XLK'
    if 2830 <= s <= 2836 or 3840 <= s <= 3851 or 8000 <= s <= 8099 or s == 6324: return 'XLV'
    if 6000 <= s <= 6799: return 'XLF'
    if 1300 <= s <= 1399 or s == 2911 or 4610 <= s <= 4619: return 'XLE'
    if 5200 <= s <= 5999 or 3710 <= s <= 3716 or s in (7011, 5812, 4700) or 2300 <= s <= 2399 or s == 3021: return 'XLY'
    if 4800 <= s <= 4899 or 7810 <= s <= 7829: return 'XLC'
    if 2000 <= s <= 2111 or 2840 <= s <= 2844: return 'XLP'
    if 3400 <= s <= 3569 or 3580 <= s <= 3599 or 3720 <= s <= 3729 or 4000 <= s <= 4599 or 3530 <= s <= 3537: return 'XLI'
    if 4900 <= s <= 4999: return 'XLU'
    if 2800 <= s <= 2829 or 1000 <= s <= 1499: return 'XLB'
    return None
pb['etf'] = pb.t.map(sec_etf)
def etf_ret(r):
    if not isinstance(r.etf, str):
        return np.nan
    c = px(r.etf).close
    try:
        return float(c.loc[r.sig] / c[c.index < r.sig].iloc[-1] - 1)
    except Exception:
        return np.nan
pb['er'] = [etf_ret(r) for r in pb.itertuples()]
kn = pb.er.notna().to_numpy()
print(f"  sector ETF known for {int((kn & post).sum())} of {post.sum()} trades 2020+: " + ", ".join(f"{k} {v}" for k, v in pb[post].etf.value_counts().items()))
sb = (pb.er >= .75 * pb.ret).to_numpy()
print(f"  sector-beta days (ETF >= 0.75 x name): {int((sb & post).sum())}; ETF >= 0.5 x name: {int(((pb.er >= .5 * pb.ret) & post).sum())}")
filt("346 skip when sector ETF >= 0.75 x name", ~sb, known=kn)
filt("346b skip when sector ETF >= 0.5 x name", ~(pb.er >= .5 * pb.ret).to_numpy(), known=kn)
filt("346c skip when sector ETF >= 3% up", ~(pb.er >= .03).to_numpy(), ctrl=False)

pb.drop(columns=['path']).to_csv('/tmp/n339_feat.csv', index=False)
