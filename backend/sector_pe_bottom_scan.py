#!/usr/bin/env python3
"""SECTOR VALUATION BOTTOM SCAN (user: sector rotation on P/E, forward P/E and P/B "to detect bottom of sectors").
Per sector, per month-end, cap-weighted aggregate multiples of its constituents (PIT by avail_date, as fair_value_scan.py):
  P/E = sum mcap / sum TTM net income; P/B = sum mcap / sum equity;
  fwd P/E (implied, no estimates feed) = P/E / (1 + g), g = same-name YoY growth of TTM net income, clipped to [-50%, +100%].
Each log multiple gets an expanding z-score vs the sector's OWN past (>= MIN_HIST months, no lookahead); comp_z = mean of those available (n_z).
cheap = comp_z <= -1; bottom = cheap AND comp_z up >= TURN off its 6-month low (re-rating has started, not still falling)
AND not a selloff: px_sh = share of the 12m P/E fall from price (vs earnings) must be < 0.5 or blank (P/E rose / P/B only).
Backtest: sector ETF forward 3/6/12m return minus the equal-weight average of all sector ETFs, by comp_z bucket and signal.
Sectors = every config.SECTOR_ETFS sleeve (GICS + themes: cannabis, solar, gambling, nanotech, cybersecurity...), members =
sector_holdings.get_holdings (US listings only; a name can sit in several). A sector-month needs >= MIN_N priced members.
Survivorship: today's rosters (union-only overlay keeps past adds), names that fell out earlier are missing.
Run: deck-stack exec backend -- python -u sector_pe_bottom_scan.py   (FREQ=W-FRI: weekly rows, *_weekly.csv/html)"""
import os, json, datetime as dt
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from core.models import Candle, FinancialReport
import config, price_basis, sector_holdings

# scan-only themes missing from config (adding there changes the live rotation universe); BJK has no candles yet -> no backtest
EXTRA = {"Gambling": ("BJK", ["DKNG", "MGM", "LVS", "WYNN", "PENN", "LNW", "IGT", "EVRI", "GDEN"]),
         # BOTZ mixes both and is ~NVDA cap-weighted, so split (AIQ / ROBO have no candles yet -> no backtest)
         "AI": ("AIQ", ["NVDA", "AMD", "AVGO", "MRVL", "ARM", "SMCI", "PLTR", "PATH", "UPST", "SNOW", "NOW", "MSFT", "GOOGL",
                        "META", "ORCL", "TEM"]),
         "Robotics": ("ROBO", ["ISRG", "ROK", "TER", "ZBRA", "CGNX", "IRBT", "PRCT", "NNDM", "BRKS", "OUST", "SERV", "NOVT",
                               "EMR", "RR"]),
         # narrow sub-themes, hand-picked from names with candles + reports ("-" = no ETF -> no backtest)
         "AI Chips": ("-", ["NVDA", "AMD", "AVGO", "MRVL", "ARM", "QCOM", "INTC", "MU", "ALAB"]),
         "AI Infrastructure": ("-", ["SMCI", "VRT", "ANET", "DELL", "HPE", "CRWV", "NBIS", "COHR", "CIEN", "CLS"]),
         "AI Software": ("-", ["PLTR", "PATH", "SNOW", "NOW", "CRM", "ADBE", "DDOG", "MDB", "TEM", "UPST", "AI", "SOUN", "BBAI"]),
         "Surgical Robotics": ("-", ["ISRG", "PRCT", "SYK", "MDT", "GMED", "ZBH"]),
         "Industrial Automation": ("-", ["ROK", "TER", "ZBRA", "CGNX", "EMR", "NOVT", "BRKS", "FTV", "HON", "SYM"]),
         # DRNZ / JEDI: US-listed holdings only (Shield AI private, Tel Aviv / ASX / Tokyo names skipped); ETFs launched 2025-09/10
         "Drones": ("DRNZ", ["AVAV", "ONDS", "AVEX", "UMAC", "RCAT", "KTOS", "EH", "SWMR", "DPRO", "AIRO"]),
         "Drones & Modern Warfare": ("JEDI", ["ONDS", "RDW", "LUNR", "RKLB", "UMAC", "BKSY", "FEIM", "ASTS", "PL", "JOBY", "ACHR",
                                             "AVAV", "AI", "IRDM", "RCAT", "SPIR", "PDYN", "MRCY", "PSN", "KTOS", "TLS", "PLTR",
                                             "SAIC", "CACI", "LDOS", "LHX", "AIRO", "GD", "ESLT", "RTX", "SWMR"]),
         # pure-play subscription software incl. mid/small caps (IGV / SKYY are mega-cap-weighted)
         "SaaS": ("WCLD", ["CRM", "NOW", "WDAY", "TEAM", "HUBS", "DDOG", "SNOW", "MDB", "ZS", "OKTA", "TWLO", "DOCU", "ZM",
                           "BOX", "DBX", "ASAN", "MNDY", "FRSH", "BILL", "PCTY", "PAYC", "VEEV", "TOST", "SHOP", "CWAN",
                           "GTLB", "S", "BL", "APPF", "BRZE", "ESTC", "FIVN", "NCNO", "SPT", "PD", "QLYS", "WK", "RNG"]),
         "Gene Editing": ("-",["CRSP", "NTLA", "BEAM", "PRME", "EDIT", "CRBU", "VERV"]),
         "Sequencing & Genomic Tools": ("-", ["ILMN", "PACB", "TWST", "TXG", "NTRA", "GH", "EXAS", "QGEN", "BRKR"]),
         "Cell & Gene Therapy": ("-", ["KRYS", "FATE", "BLUE", "SRPT", "RGNX", "RCKT", "ALLO", "SANA"]),
         "Big Pharma": ("-", ["LLY", "JNJ", "MRK", "PFE", "ABBV", "BMY", "AMGN", "GILD"]),
         "Managed Care": ("-", ["UNH", "ELV", "CI", "HUM", "CNC", "CVS", "MOH"]),
         "Life-Science Tools & Diagnostics": ("-", ["TMO", "DHR", "A", "IQV", "MTD", "WAT", "RVTY", "TECH", "WST", "BIO"]),
         "Obesity / GLP-1": ("-", ["LLY", "VKTX", "TERN", "AMGN", "ALT", "GPCR", "MTSR"])}
ETF = config.SECTOR_ETFS | {k: e for k, (e, _) in EXTRA.items()}
MIN_HIST, TURN, MIN_N, START = 36, 0.25, 3, pd.Timestamp("2003-01-01")
CHAIN = os.environ.get("CHAIN", "1") != "0"  # chain-linked sector multiples (see the aggregate loop)
FREQ = os.environ.get("FREQ", "ME")  # "W-FRI" = weekly; windows stay in months, P() converts them to periods
PER, PY = {"ME": "M"}.get(FREQ, FREQ), (12 if FREQ == "ME" else 52)
P = lambda months: round(months * PY / 12)
today = dt.date.today()
DATA = os.environ.get("DATA_DIR", "/app/.data")  # worktree runs: its .data mount can be root-owned/empty
DATA_IN = os.environ.get("DATA_IN", "/app/.data")  # inputs (delisted_gic.json); exec runs: the project .data is not mounted

members = {sec: [t for t in (EXTRA[sec][1] if sec in EXTRA else sector_holdings.get_holdings(sec))
                 if t not in ETF.values() and "." not in t] for sec in ETF}
# survivorship: no historical ETF rosters exist, so delisted names (major exchange, not SPACs, same gates as
# survivorship_smallcap_study) join their GICS sector; they drop out of the aggregates when their candles stop.
# shortcut: GICS sectors only (themes have no delisted map); DELISTED=0 = today's rosters only
# 2026-12-12 (+1,420 delisted): all-sector backtest barely moves (+8.7%/yr t 2.22 -> +8.6% t 2.28), but on the 11 GICS
# sectors alone the signal is ~0 either way (+4.8% t 0.26 -> +0.7% t 0.09): the edge comes from THEMES, which stay survivor-only.
if os.environ.get("DELISTED", "1") != "0":
    from core.models import DelistedCompany
    # copied from survivorship_smallcap_study (importing it writes to .data and runs its setup)
    GIC_TO_ETF = {"Technology": "XLK", "Information Technology": "XLK", "Financials": "XLF", "Financial Services": "XLF",
                  "Health Care": "XLV", "Healthcare": "XLV", "Energy": "XLE", "Consumer Cyclical": "XLY",
                  "Consumer Discretionary": "XLY", "Consumer Defensive": "XLP", "Consumer Staples": "XLP",
                  "Industrials": "XLI", "Basic Materials": "XLB", "Materials": "XLB", "Real Estate": "XLRE",
                  "Communication Services": "XLC", "Utilities": "XLU"}
    MAJOR_EXCH = {"NASDAQ", "NYSE", "NYSE MKT", "NYSE ARCA", "AMEX", "BATS"}
    gic = json.load(open(f"{DATA_IN}/delisted_gic.json"))
    sec_of = {e: s for s, e in config.SECTOR_ETFS.items()}
    dlc = {d.ticker: d for d in DelistedCompany.objects.filter(ticker__in=list(gic))}
    n_dl = 0
    for tk, g in gic.items():
        d, sec = dlc.get(tk), sec_of.get(GIC_TO_ETF.get((g or "").strip()))
        nm = (d.name or "").lower() if d else ""
        if sec and d and (d.exchange or "").strip() in MAJOR_EXCH and not any(w in nm for w in ("acquisition", "blank check", " spac")) \
                and tk not in members[sec]:
            members[sec].append(tk); n_dl += 1
    print(f"delisted names added to GICS sectors: {n_dl}", flush=True)
    # themes too: EODHD industry of each dead name (fetch_delisted_industry.py) -> theme by keyword
    IND_THEME = {"Biotech": ("biotechnology",), "Regional Banks": ("banks - regional",), "Software": ("software",),
                 "SaaS": ("software - application",), "Semiconductors": ("semiconductor",), "Medtech": ("medical device",
                 "health care equipment", "healthcare equipment"), "Insurance": ("insurance",), "Airlines": ("airlines",),
                 "Aerospace & Defense": ("aerospace",), "Homebuilders": ("residential construction", "household durables"),
                 "Retail": ("specialty retail", "apparel retail", "department stores"), "Solar": ("solar",),
                 "Mortgage REITs": ("reit - mortgage", "mortgage real estate"), "MLPs & Pipelines": ("midstream",),
                 "Internet": ("internet content", "internet & direct marketing"), "Gambling": ("gambling", "casinos"),
                 "Leisure & Entertainment": ("entertainment", "restaurants", "leisure"), "Cybersecurity": ("security & protection software",),
                 "Uranium": ("uranium",), "Steel": ("steel",), "Copper Miners": ("copper",), "Transports": ("trucking", "railroads",
                 "freight"), "Food & Bev": ("packaged foods", "beverages", "food products"), "Agriculture": ("farm products", "agricultural")}
    ind_p = f"{DATA_IN}/delisted_industry.json"
    ind = json.load(open(ind_p)) if os.path.exists(ind_p) else {}
    n_th = 0
    for tk, v in ind.items():
        d, txt = dlc.get(tk), " ".join(filter(None, v.values())).lower()
        nm = (d.name or "").lower() if d else ""
        if not (d and (d.exchange or "").strip() in MAJOR_EXCH) or any(w in nm for w in ("acquisition", "blank check", " spac")):
            continue
        for sec, kws in IND_THEME.items():
            if sec in members and any(k in txt for k in kws) and tk not in members[sec]:
                members[sec].append(tk); n_th += 1
    print(f"delisted names added to themes by industry: {n_th}", flush=True)

# point-in-time rosters: quarterly SEC N-PORT holdings (fetch_nport_rosters.py) from 2019-Q3; before an ETF's first
# filing the members above stand in. A name counts in a month only if it sat in the latest roster on or before it.
# ❌ 2026-12-13 the edge mostly survivorship: deployed rule, hold 6m, 2019-26, all 70 ETFs: today's rosters + delisted (GICS
# and themes by industry, PIT=0) +6.7%/yr t 1.82 -> PIT rosters +3.5%/yr t 0.71, ex-DD -10 -> -30%, grid 15% -> 0% of combos t>2;
# themes +6.9% t 1.78 -> +4.5% t 0.91; GICS ~0 either way. Hold 3m +8.3% t 1.65 -> +6.9% t 0.89. Not significant: info only.
# ❌ 2026-12-13 HIST (monthly_px.json, 2003.., split-only mcap): backtest 2010-26 deployed -0.9%/yr t -0.21, placebo p 0.29;
#    2019-26 +3.7% t 0.60. Not a tradeable edge. Kept on: longer, less biased history is the better measurement.
# ✅ 2026-12-13 CHAIN=1 (chain-linked multiples, no roster-change jumps): all +4.3% t 0.81 -> +6.3% t 1.12, excess DD -31 -> -23%;
# themes +5.4% t 1.01 -> +7.1% t 1.30 (2019-22 +9.7%, 2023-26 +4.5%); hold 3m worse (+2.6%); grid still 0 of 54 t>2. Still info only.
np_p = f"{DATA_IN}/nport_rosters.json"
pit = {} if os.environ.get("PIT", "1") == "0" or not os.path.exists(np_p) else json.load(open(np_p))
fallback = {sec: set(v) for sec, v in members.items()}  # pre-N-PORT members (roster names added next are not in it)
for sec in members:
    for tks in pit.get(ETF[sec], {}).values():
        members[sec] += [t for t in tks if t not in members[sec] and t not in ETF.values() and "." not in t]
print(f"ETFs with N-PORT rosters: {sum(ETF[s] in pit for s in members)}", flush=True)
tickers = sorted({t for v in members.values() for t in v})
_dst = f"{DATA}/sector_pe_bottom_members.json"
_tmp = str(_dst) + ".tmp"
json.dump(members, open(_tmp, "w"))  # sector rosters (incl. delisted) for earnings_drift_study
os.replace(_tmp, _dst)
snap_path = f"{DATA_IN}/fundamentals/all_fundamentals.json"
snap = json.load(open(snap_path))["tickers"] if os.path.exists(snap_path) else {}

fr = pd.DataFrame(list(FinancialReport.objects.filter(ticker__in=tickers, avail_date__lte=today, shares_outstanding__gt=0).values(
    "ticker", "period_end", "avail_date", "shares_outstanding", "total_equity", "net_income", "revenue",
    "operating_income", "total_debt", "cash_and_equivalents", "free_cash_flow", "operating_cash_flow")))
fr["period_end"], fr["avail_date"] = pd.to_datetime(fr.period_end), pd.to_datetime(fr.avail_date)
fr = fr[fr.period_end >= START - pd.DateOffset(years=2)].sort_values(["ticker", "period_end"]).drop_duplicates(["ticker", "period_end"], keep="last")
from pit_fundamentals import repaired_avail_dates   # raw avail_date can be <= period_end (look-ahead)
fr["avail_date"] = pd.concat([repaired_avail_dates(g.period_end, g.avail_date) for _, g in fr.groupby("ticker")]) if len(fr) else fr.avail_date
fr = fr[fr.avail_date <= pd.Timestamp(today)]

px_p = f"{DATA_IN}/monthly_px.json"  # fetch_monthly_history.py: EODHD monthly from 2003; Candle only starts 2015-11
hist = json.load(open(px_p)) if os.path.exists(px_p) and FREQ == "ME" and os.environ.get("HIST", "1") != "0" else {}

def monthly_close(tks, col=0):  # col 0 = split-only close (market cap), 1 = total return (ETF returns)
    out = {t: pd.Series({pd.Timestamp(d): v[col] for d, v in hist[t].items()}).sort_index() for t in tks if hist.get(t)}
    tks = [t for t in tks if t not in out]
    for i in range(0, len(tks), 200):
        df = pd.DataFrame(list(Candle.objects.filter(ticker__in=tks[i:i + 200], interval="1d", date__gte=START)
                               .values_list("ticker", "date", "close")), columns=["ticker", "date", "close"])
        df["date"], df["close"] = pd.to_datetime(df.date), df.close.astype(float)
        for tk, g in df.groupby("ticker", sort=False):
            out[tk] = g.set_index("date")["close"].sort_index().resample(FREQ).last()
    return pd.DataFrame(out)

close_m = monthly_close(tickers)
# a just-backfilled name can be a month ahead of the rest: drop trailing months most names have not reached yet
close_m = close_m[close_m.notna().sum(axis=1) >= 0.5 * close_m.notna().sum(axis=1).max()]
midx = close_m.index
mcap, earn, book, sales = {}, {}, {}, {}
ev, ebit, fcf, ocf = {}, {}, {}, {}  # sector-specific metrics (sector_value_rotation.py); no D&A field: EBIT for EBITDA, OCF for FFO
SPLITS = price_basis.load_splits()
for tk, q in fr[fr.ticker.isin(close_m.columns)].groupby("ticker"):
    q = q.set_index("period_end")
    # shares are as-filed: put them on the candles' split-adjusted basis at filing; an M&A share jump is real for summed mcap and earnings, so no jump filter
    sh = q.shares_outstanding.astype(float) * price_basis._future_split_factor(SPLITS.get(tk), pd.DatetimeIndex(q.avail_date)).values
    ttm = q.net_income.astype(float).rolling(4).sum()
    # 4 rows must span ~one year, else a missing quarter makes a fake TTM
    span = (q.index.to_series() - q.index.to_series().shift(3)).dt.days <= 300
    ttm = ttm.where(span)
    s_ttm = q.revenue.astype(float).rolling(4).sum().where(span)
    f = pd.DataFrame(dict(sh=sh, e=ttm, b=q.total_equity.astype(float), s=s_ttm)).set_index(q.avail_date.dt.to_period(PER).dt.end_time.dt.normalize())
    f = f.groupby(level=0).last().reindex(midx, method="ffill")
    m = close_m[tk] * f.sh
    ok = m.notna() & f.e.notna() & f.b.notna()  # a name enters every aggregate together or not at all
    mcap[tk], earn[tk], book[tk], sales[tk] = m.where(ok), f.e.where(ok), f.b.where(ok), f.s.where(ok & (f.s > 0))
    x = pd.DataFrame({k: q[c].astype(float).rolling(4).sum().where(span) for k, c in
                      (("ebit", "operating_income"), ("fcf", "free_cash_flow"), ("ocf", "operating_cash_flow"))})
    x["nd"] = q.total_debt.astype(float).fillna(0) - q.cash_and_equivalents.astype(float).fillna(0)
    x = x.set_index(q.avail_date.dt.to_period(PER).dt.end_time.dt.normalize()).groupby(level=0).last().reindex(midx, method="ffill")
    ev[tk], ebit[tk], fcf[tk], ocf[tk] = (m + x.nd).where(ok), x.ebit.where(ok), x.fcf.where(ok), x.ocf.where(ok)
mcap, earn, book, sales = pd.DataFrame(mcap), pd.DataFrame(earn), pd.DataFrame(book), pd.DataFrame(sales)
# drop names whose mcap or P/E on the snapshot month is >2x off yfinance: foreign-currency reports, unadjusted shares
# shortcut: only the ~565 snapshot names are checked; small caps outside it pass unchecked
bad = []
if snap:
    sm = pd.Timestamp(next(iter(snap.values()))["date"]).to_period(PER).end_time.normalize()
    ref = pd.DataFrame({t: dict(mc=(snap.get(t) or {}).get("market_cap"), pe=(snap.get(t) or {}).get("pe_ratio"))
                        for t in mcap.columns}).T.astype(float)
    r_mc, r_pe = mcap.loc[sm] / ref.mc, (mcap.loc[sm] / earn.loc[sm]).where(earn.loc[sm] > 0) / ref.pe
    bad = list(r_mc.index[(r_mc.notna() & ~r_mc.between(0.5, 2)) | (r_pe.notna() & ~r_pe.between(0.5, 2))])
# P/B < 0.15 on the latest month = book in local currency (CNY, BRL, MXN... ADRs), mcap in USD
pb_last = (mcap.ffill().iloc[-1] / book.ffill().iloc[-1]).where(book.ffill().iloc[-1] > 0)
bad = sorted(set(bad) | set(pb_last.index[pb_last < 0.15]))
mcap, earn, book, sales = mcap.drop(columns=bad), earn.drop(columns=bad), book.drop(columns=bad), sales.drop(columns=bad)
ev, ebit, fcf, ocf = (pd.DataFrame(d).reindex(columns=mcap.columns) for d in (ev, ebit, fcf, ocf))
print(f"names {mcap.shape[1]} of {len(tickers)}  dropped vs yfinance {len(bad)}: {' '.join(bad)}  months {len(midx)}  newest {midx[-1].date()}", flush=True)

rows = []
for sec in ETF:
    cols = [t for t in members[sec] if t in mcap.columns]
    ros = {pd.Timestamp(d): set(v) for d, v in pit.get(ETF[sec], {}).items()}
    cur = {m: next((ros[d] for d in sorted(ros, reverse=True) if d <= m), fallback[sec]) for m in midx}
    on = pd.DataFrame({m: [t in cur[m] for t in cols] for m in midx}, index=cols).T
    mc, ea, bo = mcap[cols].where(on), earn[cols].where(on), book[cols].where(on)
    M, E, B = mc.sum(axis=1, min_count=1), ea.sum(axis=1, min_count=1), bo.sum(axis=1, min_count=1)
    e_lag = ea.shift(P(12))
    both = ea.notna() & e_lag.notna()
    e_now, e_was = ea.where(both).sum(axis=1), e_lag.where(both).sum(axis=1)
    g = (e_now / e_was - 1).where(e_was > 0)
    # what moved P/E over 12m, same names: log P/E change = log mcap change - log earnings change
    m_lag = mc.shift(P(12)).where(both)
    lpx = np.log(mc.where(both).sum(axis=1) / m_lag.sum(axis=1))
    dlpe = lpx - np.log(e_now / e_was).where((e_was > 0) & (e_now > 0))
    # px_sh = share of a P/E fall that came from price (1 = selloff, 0 = earnings arrived); loss-to-profit = all earnings
    px_sh = (lpx / dlpe).where(dlpe < 0).clip(0, 1).mask((e_was <= 0) & (e_now > 0), 0.0)
    g = g.clip(-0.5, 1.0)
    n = mc.notna().sum(axis=1)
    pe = (M / E).where((E > 0) & (n >= MIN_N))
    pb = (M / B).where((B > 0) & (n >= MIN_N))
    ms, sa = mcap[cols].where(sales[cols].notna()), sales[cols]  # P/S over names reporting revenue (banks often don't)
    S = sa.where(on).sum(axis=1, min_count=1)
    ps = (ms.where(on).sum(axis=1) / S).where((S > 0) & (sa.where(on).notna().sum(axis=1) >= MIN_N))
    # roster changes make the aggregate jump: chain each month's change over names held at both ends
    same = on & mcap[cols].notna() & mcap[cols].shift(1).notna()
    def chain(num, den, raw):
        ratio = lambda k: num.shift(k).where(same).sum(axis=1) / den.shift(k).where(same).sum(axis=1)
        r = np.log(ratio(0) / ratio(1)).where((ratio(0) > 0) & (ratio(1) > 0) & raw.notna() & raw.shift(1).notna())
        c = np.exp(r.fillna(0).cumsum()).where(raw.notna())
        return c * (raw / c).dropna().iloc[-1] if raw.notna().any() else raw  # level = today's real multiple
    if CHAIN:
        pe, pb, ps = chain(mcap[cols], earn[cols], pe), chain(mcap[cols], book[cols], pb), chain(ms, sa, ps)
    def mult(num, den):  # cap-weighted multiple over the names reporting den, as P/S
        nm, d = num[cols].where(den[cols].notna()), den[cols]
        D = d.where(on).sum(axis=1, min_count=1)
        raw = (nm.where(on).sum(axis=1) / D).where((D > 0) & (d.where(on).notna().sum(axis=1) >= MIN_N))
        return chain(nm, d, raw) if CHAIN else raw
    rows.append(pd.DataFrame(dict(sector=sec, etf=ETF[sec], n=n, pe=pe, fpe=pe / (1 + g), pb=pb, ps=ps, ev_ebit=mult(ev, ebit),
                                  p_fcf=mult(mcap, fcf), p_ocf=mult(mcap, ocf), eps_g=100 * g,
                                  px12=100 * np.expm1(lpx), px_sh=px_sh), index=midx))
df = pd.concat(rows).rename_axis("month").reset_index()

def ez(s):  # expanding z of the log multiple vs the sector's own past only
    ls = np.log(s)
    mu, sd = ls.shift().expanding(P(MIN_HIST)).mean(), ls.shift().expanding(P(MIN_HIST)).std()
    return (ls - mu) / sd

for k in ("pe", "fpe", "pb", "ps", "ev_ebit", "p_fcf", "p_ocf"):
    df[f"z_{k}"] = df.groupby("sector")[k].transform(ez)
# loss-making themes (cannabis, biotech, solar...) have no P/E: average whichever multiples exist, n_z says how many
# ❌ REFUTED 2026-12-13 P/S z in comp_z (PS=1; z_ps still in the csv): all +6.3%/yr t 1.12 -> +0.6% t 0.09, themes +7.1% t 1.30
# -> +1.1% t 0.17, hold 3m negative. Untested guess: P/S drifts with margins, so a low P/S z is not "cheap".
ZS = ["z_pe", "z_fpe", "z_pb"] + (["z_ps"] if os.environ.get("PS", "0") == "1" else [])  # PS=1: P/S joins comp_z
df["n_z"] = df[ZS].notna().sum(axis=1)
df["comp_z"] = df[ZS].mean(axis=1)
df["cheap"] = df.comp_z <= -1
df["bottom"] = df.cheap & (df.comp_z - df.groupby("sector").comp_z.transform(lambda s: s.rolling(P(6), min_periods=1).min()) >= TURN)
# ❌ REFUTED 2026-12-08: requiring px_sh >= 0.5 (P/E fall mostly from price): rel6 1.2->0.7%, the 87 earnings-driven bottoms it
# removed were the best (rel6 +2.3%, hit6 61%); keeping ONLY those flips to -1.5% in 2023-26.
# ✅ 2026-12-08: drop price-driven bottoms (px_sh >= 0.5, a selloff = falling knife, rel6 -3.5%): 265->227, rel6 1.2->2.0%,
# hit6 53->55%; better in both halves (2019-22 0.0->0.7, 2023-26 2.4->3.0) and at 0.3 / 0.7 cut-offs. NaN (P/B only) passes.
df["bottom"] &= ~(df.px_sh >= 0.5)

# forward relative return of the sector ETF vs the equal-weight sector basket
etf_m = monthly_close(list(ETF.values()), col=1)
etf_m = etf_m[etf_m.index <= pd.Timestamp(today)]  # the in-progress period is partial: no forward return may end on it
ret ={h: etf_m.shift(-P(h)) / etf_m - 1 for h in (3, 6, 12)}
for h, r in ret.items():
    rel = r.sub(r.mean(axis=1), axis=0)
    df[f"rel{h}"] = 100 * pd.Series(rel.stack(), dtype=float).reindex(pd.MultiIndex.from_arrays([df.month, df.etf])).values

pd.set_option("display.width", 220)
bt = df.dropna(subset=["comp_z", "rel3"])
print(f"\n== backtest {bt.month.min().date()}..{bt.month.max().date()}  sector-months {len(bt)}: forward ETF return minus equal-weight sectors, %")
bt = bt.assign(bucket=pd.cut(bt.comp_z, [-np.inf, -1.5, -1, -0.5, 0.5, 1, 1.5, np.inf]))
agg = dict(n=("rel3", "size"), rel3=("rel3", "mean"), rel6=("rel6", "mean"), rel12=("rel12", "mean"),
           hit6=("rel6", lambda x: 100 * (x.dropna() > 0).mean()))
print(bt.groupby("bucket", observed=True).agg(**agg).round(1).to_string())
print("\nby signal (bottom = cheap and turning up):")
sig = pd.concat({"all": bt, "cheap": bt[bt.cheap], "bottom": bt[bt.bottom]}, names=["signal"]).reset_index(level=0)
print(sig.groupby("signal", sort=False).agg(**agg).round(1).to_string())
print("\nbottom signals fired (first month of each run):")
first = bt[bt.bottom & ~bt.groupby("sector").bottom.shift(fill_value=False)]
print(first[["month", "sector", "comp_z", "pe", "fpe", "pb", "rel6", "rel12"]].round(2).to_string(index=False))

now = df[df.month == midx[-1]].sort_values("comp_z")
print(f"\n== today ({midx[-1].date()}): cheapest sector vs its own history first")
print(now[["sector", "etf", "n", "pe", "fpe", "pb", "eps_g", "px12", "px_sh", "z_pe", "z_fpe", "z_pb", "n_z", "comp_z", "cheap", "bottom"]][now.n >= MIN_N].round(2).to_string(index=False))
out = f"{DATA}/sector_pe_bottom_scan{"" if FREQ == "ME" else "_weekly"}.csv"
_tmp = str(out) + ".tmp"
df.to_csv(_tmp, index=False)
os.replace(_tmp, out)
rec = df[df.bottom & (df.month > midx[-4])]
print("\nbottoms, last 3 months:\n" + rec[["month", "sector", "etf", "n", "pe", "pb", "eps_g", "px12", "px_sh", "comp_z"]].round(2).to_string(index=False))
print(f"\nall sector-months -> {out}")

# full sector list with tickers as a sortable page: used = priced and in the aggregate, excluded = no data or dropped
now = now.assign(used=[" ".join(t for t in members[s] if t in mcap.columns) for s in now.sector],
                 excluded=[" ".join(t for t in members[s] if t not in mcap.columns) for s in now.sector])
cols = ["sector", "etf", "n", "pe", "fpe", "pb", "eps_g", "px12", "px_sh", "z_pe", "z_fpe", "z_pb", "n_z", "comp_z", "cheap", "bottom", "used", "excluded"]
# commodity / bond / currency sleeves hold no stocks, so no P/E or P/B: listed below the table instead of as rows
thin = now[now.n < MIN_N]
skipped = ", ".join(f"{r.sector} ({r.etf}{': ' + r.used if r.used else ''})" for r in thin.itertuples())
table = now[now.n >= MIN_N][cols].round(2).to_html(index=False, na_rep="-", table_id="t", escape=True)
html = f"""<!doctype html><meta charset="utf-8"><title>Sector P/E bottom scan {midx[-1].date()}</title>
<style>body{{font:13px system-ui;margin:16px}}table{{border-collapse:collapse}}th{{position:sticky;top:0;background:#eee;cursor:pointer}}
td,th{{border:1px solid #ccc;padding:3px 6px}}td:nth-child(17),td:nth-child(18){{font:11px monospace;min-width:300px;max-width:420px}}
td:nth-child(18){{color:#999}}tr.cheap{{background:#e6f4e6}}tr.bottom{{background:#b9e4b9}}tr.thin{{color:#aaa}}</style>
<h2>Sector P/E, implied forward P/E, P/B vs own history ({midx[-1].date()})</h2>
<p>z = log multiple vs the sector's own past (≥{MIN_HIST} months). comp_z = mean of available z's (n_z). cheap: comp_z ≤ -1 (green);
bottom: cheap, comp_z ≥ 6-month min + {TURN}, and not a selloff (px_sh &lt; 0.5 or blank) (dark green).
px12 = 12-month same-name mcap change %; px_sh = share of the 12-month P/E fall from price (1 = selloff, 0 = earnings grew into it). Cap-weighted. etf "-" = hand-picked list, no backtest. Click a header to sort.</p>
<input id="q" placeholder="filter sector / ticker" oninput="for(r of document.querySelectorAll('#t tbody tr'))r.hidden=!r.innerText.toLowerCase().includes(this.value.toLowerCase())">
{table}
<p><b>Not scored ({len(thin)}): fewer than {MIN_N} priced stocks</b>, mostly commodity, bond and currency ETFs that hold futures or bonds, no stocks: {skipped}</p>
<script>
for(const r of document.querySelectorAll('#t tbody tr')){{const c=r.cells;if(c[15].innerText=='True')r.className='bottom';else if(c[14].innerText=='True')r.className='cheap'}}
document.querySelectorAll('#t th').forEach((h,i)=>h.onclick=()=>{{const b=document.querySelector('#t tbody'),d=h.dataset.d=h.dataset.d=='1'?'-1':'1',
v=x=>{{const s=x.cells[i].innerText,n=parseFloat(s);return isNaN(n)?s:n}};
[...b.rows].sort((x,y)=>{{const p=v(x),q=v(y);return (typeof p==typeof q?(p>q)-(p<q):typeof p=='number'?-1:1)*d}}).forEach(r=>b.append(r))}});
</script>"""
_aw_dst = f"{DATA}/sector_pe_bottom_scan{"" if FREQ == "ME" else "_weekly"}.html"
_aw_tmp = str(_aw_dst) + ".tmp"
open(_aw_tmp, "w").write(html)
os.replace(_aw_tmp, _aw_dst)
print(f"page -> {DATA}/sector_pe_bottom_scan{"" if FREQ == "ME" else "_weekly"}.html")

# paper trade (forward test): each run appends the bottoms of the latest COMPLETED month if not yet logged; history stays untouched,
# so only months logged at the time count as out-of-sample.
# shortcut: only the latest completed month is logged (celery beat is off), so run the scan at least monthly. Evaluate later: ETF return after logged month vs sector basket.
PAPER = os.environ.get("PAPER_LOG", "/app/sector_bottom_paper.csv")
if FREQ == "ME":
    done = midx[midx <= pd.Timestamp(today)]
    log = pd.read_csv(PAPER, parse_dates=["month"]) if os.path.exists(PAPER) else None
    new = df[df.bottom & (df.month == done[-1])] if len(done) and (log is None or done[-1] > log.month.max()) else df[:0]
    if len(new):
        new = new.assign(logged_at=today.isoformat())[["month", "sector", "etf", "comp_z", "px_sh", "pe", "pb", "logged_at"]]
        new.to_csv(PAPER, mode="a", header=log is None, index=False, float_format="%.3f")
    print(f"paper log {PAPER}: +{len(new)} ({done[-1].date() if len(done) else '-'})", flush=True)
