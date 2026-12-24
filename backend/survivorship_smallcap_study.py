#!/usr/bin/env python3
"""SURVIVORSHIP-FREE SMALL-CAP RE-RUN (delisted de-bias, step 4) — the amplifier study found select_smallcap
(cheapest-P/B among <$2B names) = 463% but on a PRESENT-DAY-holdings universe (dead small-caps absent -> biased
UP). Now re-run WITH the 2,705 delisted names included as candidates during their ALIVE window (candle span;
they exit when their candles stop = delisting), mapped to sectors by GICS (survivors + delisted both via GICS,
since we can't get historical ETF membership).

Compares, on the SAME GICS-sector engine (accel top-10 -> pick -> div_2x, monthly):
  survivors_only_all   pick cheapest-P/B (any size)     | survivors_only_small  pick cheapest-P/B <$2B
  with_delisted_all    + delisted candidates            | with_delisted_small   + delisted, <$2B pick
The gap between survivors_only_small and with_delisted_small = the survivorship inflation in the 463% claim.
-> BacktestResult[survivorship_smallcap] + JSON.
Run: MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/survivorship_smallcap_study.py
"""
import os, re, json, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django
django.setup()

from pathlib import Path
import config, sector_holdings, price_basis
from flagship_checks import basket_risk, signature
from seq_fundamental_study import load_candles, load_financial_reports
from trend_stock_studies import _pit_monthly_panel, _available_at, _ret_delist, CRYPTO
from backtest_lowpb import _monthly_close, _tstat_from_returns, BENCH
from api.tasks import _eodhd_get
from engine import indicators as _eind

MID_MONTH = bool(os.environ.get("MID_MONTH"))   # semi-monthly test: months labelled on the 15th (bucket = 16th..15th)


def _me(x):
    """Last value per month bucket: calendar month-end, or with MID_MONTH the 15th (index shifted 15 days each way)."""
    if not MID_MONTH:
        return x.resample("ME").last()
    y = x.copy(); y.index = y.index - pd.Timedelta(days=15)
    r = y.resample("ME").last(); r.index = r.index + pd.Timedelta(days=15)
    return r


if MID_MONTH:
    def _monthly_close(daily, min_len=60):
        return pd.DataFrame({t: _me(df["Close"]) for t, df in daily.items() if len(df) > min_len}).sort_index()


def _pit_ttm_panel(reports_map, field, midx):
    """Point-in-time trailing-12-month panel for a FLOW field: rolling sum of the last 4 QUARTERLY values
    (ordered by period_end), forward-filled by avail_date to the monthly index. FinancialReport stores
    per-quarter flows, so a TTM sum is required for standard trailing P/E (=Price/TTM-EPS), P/S, EV/EBIT,
    FCF-yield, ROE — single-quarter figures are ~4x mis-scaled and can't go negative properly."""
    import pandas as pd
    out = {}
    for tk, r in reports_map.items():
        if field not in r.columns:
            continue
        d = r[["period_end", "avail_date", field]].dropna(subset=[field]).copy()
        if len(d) < 4:
            continue
        d = d.sort_values("period_end")
        # FREQUENCY-AWARE TTM (math fix 2026-09-21): rolling(4) assumed QUARTERLY, but ~45 universe names file
        # semi-annually (gap ~183d) or annually (~365d) — summing 4 of those = 2yr/4yr, overstating TTM 2-4x
        # (-> inflated ROE, understated drift-P/B). Use N = reports-per-year by the median period gap.
        _gap = pd.to_datetime(d["period_end"]).diff().dt.days.median()
        _nq = 4 if (pd.isna(_gap) or _gap < 135) else (2 if _gap < 270 else 1)   # quarterly / semi-annual / annual
        d["ttm"] = d[field].rolling(_nq).sum()
        s = pd.Series(d["ttm"].values, index=pd.to_datetime(d["avail_date"])).dropna()
        if s.empty:
            continue
        s = s[~s.index.duplicated(keep="last")].sort_index()
        out[tk] = s.reindex(s.index.union(midx)).ffill().reindex(midx)
    return pd.DataFrame(out)


def _pit_ttm_ni(reports_map, midx):
    """Back-compat alias: TTM net-income panel."""
    return _pit_ttm_panel(reports_map, "net_income", midx)


def _option_panels(midx, cols):
    """Monthly PIT panels of option-derived signals from core.OptionSnapshot (daily; 2022-09->now): ATM IV,
    IV skew (put-call), put/call OI & volume ratios, dealer GEX. Resampled to month-end (last)."""
    from core.models import OptionSnapshot
    metrics = ["atm_iv", "iv_skew", "pc_oi", "pc_vol", "gex"]
    qs = OptionSnapshot.objects.filter(ticker__in=list(cols)).values_list("ticker", "date", *metrics)
    df = pd.DataFrame.from_records(list(qs), columns=["ticker", "date"] + metrics)
    out = {m: pd.DataFrame(index=midx, columns=cols) for m in metrics}
    if df.empty:
        return out
    df["date"] = pd.to_datetime(df["date"])
    for m in metrics:
        piv = df.pivot_table(index="date", columns="ticker", values=m, aggfunc="last")
        mm = piv.pipe(_me)
        mm = mm.reindex(mm.index.union(midx)).sort_index().ffill(limit=2).reindex(midx)
        out[m] = mm.reindex(columns=cols)
    return out


def _short_interest_panel(midx, cols, stale_days=45, pub_lag_bd=10):
    """PIT monthly short-interest (days-to-cover) panel from .data/short_interest_polygon.jsonl (Polygon/FINRA bi-monthly,
    dated by settlement_date). Value = latest days_to_cover as of each month-end, if within `stale_days`.
    LOOK-AHEAD FIX (2026-09-20): FINRA disseminates SI ~10 business days AFTER settlement_date, so a reading is only
    AVAILABLE at settlement_date + pub_lag_bd bdays (was keyed on settlement_date directly = ~2wk look-ahead; matches
    the sibling _si_pct_panel convention)."""
    import json
    from collections import defaultdict
    p = Path("/app/.data/short_interest_polygon.jsonl")
    if not p.exists():
        return pd.DataFrame(index=midx, columns=cols)
    byt = defaultdict(list)
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        if r.get("days_to_cover") is not None and r.get("settlement_date") and r.get("ticker") in cols:
            _av = pd.Timestamp(r["settlement_date"]) + pd.tseries.offsets.BusinessDay(pub_lag_bd)   # dissemination lag
            byt[r["ticker"]].append((_av, float(r["days_to_cover"])))
    out = {}
    midx_ser = pd.Series(midx, index=midx)
    for tk, pts in byt.items():
        s = pd.Series({d: v for d, v in pts}).sort_index()
        s = s[~s.index.duplicated(keep="last")]
        val = s.reindex(s.index.union(midx)).sort_index().ffill().reindex(midx)
        li = s.index
        last_date = pd.Series([li[li <= d][-1] if len(li[li <= d]) else pd.NaT for d in midx], index=midx)
        age = (midx_ser - last_date).dt.days
        out[tk] = val.where(age <= stale_days)
    return pd.DataFrame(out).reindex(index=midx, columns=cols)


def _si_pct_panel(midx, cols, shares_out, stale_days=75, pub_lag_bd=10):
    """PIT short-interest as a FRACTION of shares outstanding, from .data/short_interest_polygon.jsonl (Polygon/FINRA
    bi-monthly). short_interest (shares) is dated by settlement_date but only DISSEMINATED ~10 business days later,
    so a reading is made available at settlement_date + `pub_lag_bd` bdays (no look-ahead), ffill'd to each
    month-end (drop if older than `stale_days`), then / shares_out (=mktcap/price, so quote-currency cancels)."""
    import json
    from collections import defaultdict
    p = Path("/app/.data/short_interest_polygon.jsonl")
    if not p.exists():
        return pd.DataFrame(index=midx, columns=cols)
    colset = set(cols)
    byt = defaultdict(list)
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        if r.get("short_interest") is not None and r.get("settlement_date") and r.get("ticker") in colset:
            avail = pd.Timestamp(r["settlement_date"]) + pd.tseries.offsets.BusinessDay(pub_lag_bd)
            byt[r["ticker"]].append((avail, float(r["short_interest"])))
    out = {}
    midx_ser = pd.Series(midx, index=midx)
    for tk, pts in byt.items():
        s = pd.Series({d: v for d, v in pts}).sort_index()
        s = s[~s.index.duplicated(keep="last")]
        val = s.reindex(s.index.union(midx)).sort_index().ffill().reindex(midx)
        li = s.index
        last_date = pd.Series([li[li <= d][-1] if len(li[li <= d]) else pd.NaT for d in midx], index=midx)
        age = (midx_ser - last_date).dt.days
        out[tk] = val.where(age <= stale_days)
    short_sh = pd.DataFrame(out).reindex(index=midx, columns=cols)
    return short_sh / shares_out.where(shares_out > 0)


def _analyst_upside_panel(midx, px_panel, stale_days=None, consensus=True):
    if stale_days is None:
        stale_days = int(os.environ.get("ANALYST_STALE_DAYS", "180"))   # coverage/staleness dial (ANALYST_LAB)
    """PIT monthly analyst implied-upside panel = (CONSENSUS price target within `stale_days` as of month-end) /
    (month-end close) − 1, per ticker. Source: .data/analyst_ratings.jsonl (Benzinga, 2011+). 2026-08-18 COVERAGE
    FIX (was 19% cells): (1) stale_days 90→180 (a 6-month-old target is still a data point), (2) CONSENSUS = MEDIAN
    of ALL analysts' targets in the trailing window (not just the single latest) — denser AND more robust to one
    stale/outlier analyst. Ratio cancels currency (both quote-ccy)."""
    import json
    from collections import defaultdict
    p = Path("/app/.data/analyst_ratings.jsonl")
    if not p.exists():
        return pd.DataFrame(index=midx, columns=px_panel.columns)
    cols = set(px_panel.columns)
    byt = defaultdict(list)
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        if r.get("price_target") and r.get("date") and r.get("ticker") in cols:
            byt[r["ticker"]].append((pd.Timestamp(r["date"]).value, float(r["price_target"])))
    midx_i = np.array([pd.Timestamp(d).value for d in midx], dtype="int64")
    stale_ns = int(stale_days) * 86400 * 1_000_000_000
    out = {}
    for tk, pts in byt.items():
        arr = np.array(sorted(pts), dtype="float64")           # sorted by date (ns), cols [date, target]
        di, tv = arr[:, 0], arr[:, 1]
        col = np.full(len(midx), np.nan)
        for j, d in enumerate(midx_i):
            a = np.searchsorted(di, d - stale_ns, side="right")   # window (d-stale, d]
            b = np.searchsorted(di, d, side="right")
            if b > a:
                col[j] = np.median(tv[a:b]) if consensus else tv[b - 1]
        out[tk] = col
    tgt_panel = pd.DataFrame(out, index=midx).reindex(columns=px_panel.columns)
    return (tgt_panel / px_panel.where(px_panel > 0)) - 1


def _adj_shares_panel(reports_map, splits, midx):
    """Split-CONSISTENT shares_outstanding (month x ticker), forward-filled by avail_date like _pit_monthly_panel
    BUT each filing's AS-FILED share count is first converted to TODAY'S split basis (× the split factor STRICTLY
    AFTER the filing date). This fixes shares going stale across a split: the as-filed count is otherwise ffilled
    unchanged, so after e.g. NVDA's 2024 10:1 the pre-split 2.46B is carried ~8mo until the next filing and
    mktcap (= price × shares) reads ~1/10th of true -> the name looks 10x too cheap on P/B. Adjusting at the
    FILING (where the future-split factor is known) and ffilling the split-INVARIANT today-basis count is correct.
    Market cap is then adjusted-close × these adjusted shares (both in today's units) = true, split-invariant cap.
    Tickers absent from the splits cache are unchanged (factor 1.0), so non-splitters match the old path exactly."""
    out = {}
    for tk, r in reports_map.items():
        if "shares_outstanding" not in r.columns:
            continue
        s = pd.Series(r["shares_outstanding"].values, index=pd.to_datetime(r["avail_date"])).dropna()
        if s.empty:
            continue
        s = s[~s.index.duplicated(keep="last")].sort_index()
        s = s * price_basis._future_split_factor(splits.get(tk, {}), s.index).values   # -> today's split basis
        out[tk] = s.reindex(s.index.union(midx)).ffill().reindex(midx)
    return pd.DataFrame(out)

# exchange-suffix -> reporting/quote currency. Market cap is computed in the QUOTE currency (price*shares) then
# converted to USD so the <$2B small-cap bucket is apples-to-apples. .L (London) quotes in PENCE -> ×0.01.
SUF_CCY = {"SA": "BRL", "MX": "MXN", "KS": "KRW", "HK": "HKD", "WA": "PLN", "TO": "CAD", "V": "CAD",
           "AX": "AUD", "SW": "CHF", "DE": "EUR", "PA": "EUR", "HE": "EUR", "L": "GBP", "MI": "EUR",
           "AS": "EUR", "BR": "EUR", "MC": "EUR", "ST": "SEK", "OL": "NOK", "CO": "DKK", "T": "JPY",
           "TSE": "JPY", "F": "EUR", "VI": "EUR", "LS": "EUR", "IR": "EUR",
           "TW": "TWD", "TWO": "TWD", "SZ": "CNY", "SS": "CNY", "JO": "ZAR"}   # Taiwan / China A-shares / Johannesburg
# fallback USD-per-1-unit if the live FX endpoint is unavailable (approx; live fetch is primary).
FX_FALLBACK = {"USD": 1.0, "BRL": 0.18, "MXN": 0.055, "KRW": 0.00072, "HKD": 0.128, "PLN": 0.25, "CAD": 0.72,
               "AUD": 0.65, "CHF": 1.12, "EUR": 1.08, "GBP": 1.27, "SEK": 0.095, "NOK": 0.093, "DKK": 0.145,
               "JPY": 0.0067, "TWD": 0.031, "CNY": 0.14, "ZAR": 0.055}


def _fx_monthly(cur, midx, frm):
    """Historical monthly USD-per-1-unit-of-`cur`, reindexed to midx (point-in-time, not a single current rate).
    Pulls daily FX history from EODHD (eod/{PAIR}.FOREX), resamples month-end, ffill/bfill. FX_FALLBACK if no data."""
    if cur == "USD":
        return pd.Series(1.0, index=midx)
    for pair, inv in ((f"{cur}USD", False), (f"USD{cur}", True)):
        r = _eodhd_get(f"eod/{pair}.FOREX", **{"from": frm, "period": "d"})
        if isinstance(r, list) and len(r) > 10:
            s = pd.Series({pd.Timestamp(x["date"]): x.get("adjusted_close", x.get("close")) for x in r}).astype(float)
            s = s[s > 0].sort_index()
            if inv:
                s = 1.0 / s
            return s.pipe(_me).reindex(midx).ffill()   # ffill-only (audit 2026-08-19): bfill leaked a future rate backward into pre-history selection inputs
    v = FX_FALLBACK.get(cur)
    return pd.Series(v, index=midx) if v else pd.Series(np.nan, index=midx)


def _usd_factor_matrix(tickers, midx):
    """(midx x tickers) DataFrame of USD-per-quote-unit, POINT-IN-TIME. US->1.0, .L->×0.01 (pence),
    unknown currency->NaN (name is then not small-cap-classifiable). Returns (matrix, per-currency monthly series)."""
    frm = (midx[0] - pd.Timedelta(days=120)).strftime("%Y-%m-%d")
    ccy_ser = {}
    fac = pd.DataFrame(1.0, index=midx, columns=list(tickers))
    for tk in tickers:
        if "." not in tk:
            continue
        suf = tk.rsplit(".", 1)[1]
        ccy = SUF_CCY.get(suf)
        if not ccy:
            fac[tk] = np.nan; continue
        if ccy not in ccy_ser:
            ccy_ser[ccy] = _fx_monthly(ccy, midx, frm)
        fac[tk] = ccy_ser[ccy].values * (0.01 if suf in ("L", "JO") else 1.0)   # LSE pence, JSE cents
    return fac, ccy_ser


def _is_usca(tk):
    """US (no exchange suffix) or Canada (.TO / .V)."""
    return ("." not in tk) or tk.rsplit(".", 1)[1] in ("TO", "V")

TOP_N = 10; CONV = 4.0; MIN_DVOL = 5e6; SMALL = 2e9   # CONV: A/D-divergence conviction weight. 2026-08-18 2.0->4.0
# (div4x) — DEPLOY_LAB: steepening the *validated* A/D-divergence edge (keep all 10 sectors) lifts return 29472->43554%,
# Sharpe 1.67->1.74, DD -24.9->-23.4% (better on all axes). Sweep is monotonic to 8x (no peak) so 4x = prudent stop,
# not in-sample return-chasing. CONCENTRATING BY FEWER SECTORS (top5/3) instead was a disaster (return+DD both blow up).
MIN_PRICE = 0.0   # NO price floor — a genuine low-priced name is FINE as long as it's on a major exchange
                  # (user policy: keep the penny, gate on LISTING not price). See MAJOR_EXCH below.
MIN_PB = 0.1      # P/B SANITY FLOOR: reject sub-0.1 book multiples. These are ~always corrupt fundamentals
                  # (missing shares/equity -> fake ~0 P/B that auto-wins the cheapest-P/B pick, e.g. RTX shown
                  # at $109M mktcap, BKR/PKX/FOXA at $0). Genuine value bottoms out ~0.1-0.4; nothing real is <0.1.
PHARMA_ETFS = {"XLV", "XBI", "ARKG", "IDNA", "GNOM"}   # healthcare / biotech / genomics (Genomics sleeve is IDNA since 2026-08-17; GNOM via GENO_ETF)
MICRO_PHARMA_MIN = 5e7   # bar sub-$50M pharma/biotech = nano shells only (NLSP $3M-type). Keeps ALL legit small-
                         # pharma ($350-470M winners FATE/TVTX/CDNA untouched); removes just the true garbage.
                         # ($500M and $250M were too aggressive — sweep: 0/50M/250M/500M documented.)
# MAJOR-EXCHANGE gate (replaces the price floor): only NASDAQ / NYSE / AMEX-family. Excludes the ~16k OTC/PINK
# delisted names outright. Survivors come from current ETF membership so are inherently major-exchange.
MAJOR_EXCH = {"NASDAQ", "NYSE", "NYSE MKT", "NYSE ARCA", "AMEX", "BATS"}
# for the ETF-PROXY test (does holding raw commodity / bond sectors when they accelerate in ADD return?)
COMMODITY_ETFS = {"GLD", "SLV", "PPLT", "USO", "UNG", "DBA", "WEAT", "CORN", "DBC", "DBO", "BNO", "UGA",
                  "CPER", "PALL", "DBB", "GSG", "PDBC", "FTGC"}

# ── SECTOR PLAYBOOK (user: "people don't invest in each sector the same way") — map each sector ETF to the
# way that TYPE of company is really valued. Grounded in valuation common-sense, NOT fit to the data. ──
PLAY_MINERS = {"GLD", "SLV", "PPLT", "USO", "UNG", "URA", "LIT", "COPX", "SLX", "REMX", "XLE", "XLB",
               "AMLP", "WOOD"}                              # asset/reserve-heavy -> cheapest P/B, large-cap OK
PLAY_GROWTH = {"XLK", "SMH", "IGV", "SKYY", "FDN", "BOTZ", "CIBR", "SOCL", "HERO", "PRNT", "UFO", "DRIV",
               "IPO", "FINX", "IBUY", "MAGS", "QQQ", "IWC", "TINY", "ICLN", "TAN", "PAVE", "SRVR"}  # -> momentum leader
PLAY_FIN = {"KRE", "XLF", "IAK", "REM"}                     # banks/insurers -> cheapest P/B among profitable
PLAY_CYCLICAL = {"XLY", "XLI", "XRT", "JETS", "IYT", "XHB", "PEJ", "ITA"}   # cyclicals -> cheapest trailing P/E
PLAY_DEFENSIVE = {"XLP", "XLU", "PBJ", "MOO", "PHO"}        # defensives -> cheapest P/E among profitable (stable)
# everything else (healthcare, biotech, genomics, communications, broad, foreign...) -> the analyst-upside blend
BOND_ETFS = {"TLT", "TLH", "AGG", "BND", "HYG", "JNK", "TIP", "VTIP", "GOVT", "BIL", "SHV", "SHY", "IEI",
             "IEF", "LQD", "FLOT", "MUB", "CWB", "EMB", "BWX", "IGOV", "TIPX"}
# Crypto sleeves hold no equity, BUT unlike commodities bitcoin is a TRENDING (not mean-reverting) asset, so
# holding the ETF proxy is a distinct hypothesis from the refuted commodity-proxy (user: "with crypto you can just
# buy IBIT"). proxy_etf={"crypto"} holds BTC-USD/IBIT in months the crypto sleeve accelerates into the pick set.
CRYPTO_ETFS = {"IBIT", "BTC-USD", "GBTC", "FBTC", "BITB", "ETHE", "ETH-USD"}
GIC_FILE = "/app/.data/delisted_gic.json"
OUT = Path(__file__).resolve().parent / ".data" / "studies" / "survivorship_smallcap.json"

# map EODHD GicSector / ETF names -> our sector-ETF buckets (accel is computed on the ETF; GICS just assigns
# which sector's candidate pool a stock joins). Broad GICS -> the core S&P sector ETF.
GIC_TO_ETF = {
    "Technology": "XLK", "Information Technology": "XLK", "Financials": "XLF", "Financial Services": "XLF",
    "Health Care": "XLV", "Healthcare": "XLV", "Energy": "XLE", "Consumer Cyclical": "XLY",
    "Consumer Discretionary": "XLY", "Consumer Defensive": "XLP", "Consumer Staples": "XLP",
    "Industrials": "XLI", "Basic Materials": "XLB", "Materials": "XLB", "Real Estate": "XLRE",
    "Communication Services": "XLC", "Utilities": "XLU",
}


def _f(x):
    """Safe float for the trace dump: NaN/None-tolerant -> Python float or None."""
    try:
        return float(x) if pd.notna(x) else None
    except Exception:
        return None


def _perf(r, spy, ppy=12.0):
    r = np.asarray(r, float); n = len(r)
    tot = float(np.prod(1 + r) - 1) * 100
    sp = float(np.prod(1 + np.asarray(spy)) - 1) * 100
    ann = (float(np.prod(1 + r)) ** (ppy / n) - 1) * 100 if n else 0.0
    sh = float(r.mean() / r.std(ddof=1) * np.sqrt(ppy)) if r.std(ddof=1) > 1e-9 else 0.0   # ddof=1 (audit 2026-08-19): sample std, not population; raw (not excess) Sharpe
    eqc = np.cumprod(1 + r); dd = float(((eqc / np.maximum.accumulate(np.maximum(eqc, 1.0))) - 1).min() * 100)
    t = _tstat_from_returns(list(r))
    return dict(total=round(tot, 1), annual=round(ann, 1), vs_spy=round(tot - sp, 1), sharpe=round(sh, 2),
                dd=round(dd, 1), t_stat=round(t, 2) if t is not None else None, months=n)


def build():
    # db /dev/shm is only 64MB (Docker default) -> parallel scans over the Candle hypertable can DiskFull.
    # Force single-threaded query plans (private work_mem, spills to disk temp) for this heavy read. See memory.
    from django.db import connection
    with connection.cursor() as cur:
        cur.execute("SET max_parallel_workers_per_gather = 0")
    # crypto sleeves are normally excluded from the rotation universe (CRYPTO set); CRYPTO_INCLUDE=1 lets them in so
    # BTC-USD/IBIT can accelerate into the pick set (needed to test the proxy_etf={"crypto"} "just buy IBIT" idea).
    etfs = {n: e for n, e in config.SECTOR_ETFS.items() if e not in CRYPTO or os.environ.get("CRYPTO_INCLUDE")}
    try:                                     # ticker -> company name, for the flagship-history trace (optional)
        NAMEMAP = json.load(open("/app/.data/ticker_names.json"))
    except Exception:
        NAMEMAP = {}
    # RUNTIME universe drop (A/B a sector removal with no config edit, nothing to revert): DROP_ETFS="ARKK,QTUM"
    _drop = {x.strip() for x in os.environ.get("DROP_ETFS", "").split(",") if x.strip()}
    if _drop:
        etfs = {n: e for n, e in etfs.items() if e not in _drop}
        print(f"DROP_ETFS active: removed {sorted(_drop)} -> {len(etfs)} sectors remain", flush=True)
    _geno = os.environ.get("GENO_ETF")           # swap the Genomics sleeve's accel-driving ETF (ARKG/GNOM/IDNA);
    if _geno and "Genomics" in etfs:             # holdings are keyed by the sector NAME, so the candidate pool is unchanged
        etfs["Genomics"] = _geno
        print(f"GENO_ETF: Genomics sleeve accel now driven by {_geno}", flush=True)
    # DEACTIVATED sleeves: accel still COMPUTED (kept in the price/accel panel) but never traded — dropped
    # from the pickable ranking below and shown as "⊘ deactivated". Excluded from the candidate/holdings maps.
    _deact = {n: e for n, e in getattr(config, "DEACTIVATED_ETFS", {}).items()
              if e not in CRYPTO and e not in _drop and e not in etfs.values()}
    DEACT_TK = set(_deact.values())
    if DEACT_TK:
        print(f"DEACTIVATED (calculated, not traded): {sorted(DEACT_TK)}", flush=True)
    etf_name = {e: n for n, e in {**etfs, **_deact}.items()}   # ETF ticker -> sector display name (for the trace)
    # survivor sector map + GICS map for survivors (via sector_holdings membership -> their ETF)
    surv_sector = {}                                  # ticker -> etf (survivor, by current ETF membership)
    all_holds = set()
    for n, e in etfs.items():
        for t in sector_holdings.get_holdings(n):
            if t not in (e, BENCH) and t not in CRYPTO:
                surv_sector.setdefault(t, e); all_holds.add(t)
    # ── ADR CANDIDATES (opt-in, ADD_ADRS=1): merge screened foreign small-cap-value ADRs (ingest_adrs.py) into
    # their GICS sector pools, treated like any live holding. A/B: default (unset) reproduces the flagship exactly. ──
    if os.environ.get("ADD_ADRS"):
        try:
            _adr = json.load(open("/app/.data/adr_candidates.json"))
        except Exception:
            _adr = {}
        _added = 0
        for t, e in _adr.items():
            if e in etf_name and t not in surv_sector:
                surv_sector[t] = e; all_holds.add(t); _added += 1
        print(f"ADD_ADRS: merged {_added} foreign ADRs into sector pools", flush=True)
    # ── ROSTER GAP A/B (opt-in, ROSTER_ADD=<json {ticker: etf}>): merge extra US/CA names into existing sleeve
    # pools (e.g. junior miners -> GLD, small E&Ps -> USO) whose ETF rosters hold only large-caps, so the <$2B
    # gate starves them when they lead. Same mechanics as ADD_ADRS; unset reproduces the flagship exactly. ──
    # ⛔ REFUTED 2026-10-13 (131 Finviz gold/PGM/E&P/energy names, survivor-biased in its FAVOR): FULL 54,226%→31,036%,
    # H1/H2/thin(219%→119%)/last-24m all LOSE — commodity small-caps are weak picks that crowd out the real winners.
    # Large-cap-only commodity rosters are a FEATURE. BacktestResult[flagship_ab_rosteradd]. Keep OFF.
    # ✅ ENERGY-ONLY re-test 2026-12-08 (184 Finviz US/CA Energy names -> XLE, 159 merged; DEPLOYED as the default file,
    # ROSTER_ADD=0 disables): FULL 10,467%→11,816%, Sharpe 1.31→1.38, DD −40.1→−39.4; H1 2016–21.6 1,435%→1,353%
    # (Sh 1.69→1.67), H2 588%→720%, last 24m 470%→601%. Survivor-biased in its favor (today's Finviz names).
    _ra_path = os.environ.get("ROSTER_ADD", "/app/.data/roster_add_energy.json")
    if _ra_path != "0":
        try:
            _ra = json.load(open(_ra_path))
        except Exception:
            _ra = {}
        _added = 0
        for t, e in _ra.items():
            if e in etf_name and t not in surv_sector and t not in CRYPTO:
                surv_sector[t] = e; all_holds.add(t); _added += 1
        print(f"ROSTER_ADD: merged {_added} names into sleeve pools", flush=True)

    # delisted GICS map
    try:
        gic_raw = json.load(open(GIC_FILE))
    except Exception:
        gic_raw = {}
    delisted_sector = {}
    from core.models import FinancialReport, Candle, DelistedCompany
    dl_have = set(FinancialReport.objects.values_list("ticker", flat=True).distinct())
    # exchange gate + NAME (for the SPAC ban). Keep delisted names only if MAJOR exchange (no OTC/pink), penny OK.
    _dc = {d.ticker: ((d.exchange or "").strip(), (d.name or ""))
           for d in DelistedCompany.objects.filter(ticker__in=list(gic_raw))}
    dl_exch = {t: v[0] for t, v in _dc.items()}
    dl_name = {t: v[1] for t, v in _dc.items()}
    def _is_spac(nm):                          # SPAC/blank-check shells (EODHD tags them "Financials"); NOT real value.
        nm = (nm or "").lower()                # ~588 in the delisted pool; kept in the DB, banned from the pool.
        return ("acquisition" in nm) or ("blank check" in nm) or (" spac" in nm)
    n_gic, n_otc, n_spac = 0, 0, 0
    for tk, gic in gic_raw.items():
        e = GIC_TO_ETF.get((gic or "").strip())
        if e and tk in dl_have:
            n_gic += 1
            if dl_exch.get(tk) not in MAJOR_EXCH:
                n_otc += 1; continue          # drop OTC / pink-sheet delisted names
            if _is_spac(dl_name.get(tk)):
                n_spac += 1; continue         # BAN SPACs from the candidate pool (hygiene; inert — 0 were ever picked)
            delisted_sector[tk] = e
    print(f"survivors {len(surv_sector)} | delisted GIC+fund mapped {n_gic} | dropped OTC/pink {n_otc} | "
          f"banned SPACs {n_spac} | kept major-exchange {len(delisted_sector)}", flush=True)
    if not delisted_sector:                    # guard (audit 2026-08-19): a missing GIC_FILE silently degrades
        print("⚠️⚠️ delisted_sector is EMPTY — /app/.data/delisted_gic.json missing/unreadable; any "
              "include_delisted=True run is effectively SURVIVORS-ONLY (headline would be MISLABELED).", flush=True)

    etf_tk = list(etfs.values()) + sorted(DEACT_TK)      # include deactivated so their accel is still computed
    etf_daily = load_candles(etf_tk + [BENCH])
    etf_m = _monthly_close({t: d for t, d in etf_daily.items() if t in etf_tk})
    midx = etf_m.index
    _lastbar = max(d.index.max() for t, d in etf_daily.items() if t in etf_tk and len(d))
    _partial = int(_lastbar + pd.offsets.BDay(1) <= midx[-1])   # newest month still trading: not a full hold month
    accel = etf_m.pct_change(3) - etf_m.pct_change(3).shift(3)
    mom6 = etf_m.pct_change(6)          # 6-month momentum LEVEL (trend), for sector-state scenarios
    mom3 = etf_m.pct_change(3)          # 3-month momentum LEVEL
    spy_m = etf_daily[BENCH]["Close"].pipe(_me).reindex(midx)
    # PIT market-stress regime: SPY drawdown from its trailing-12-month high (past-only). Deep drawdown = stressed
    # -> deep-value/junk names rip on the recovery (raw P/B best, H1/2020); near highs = calm -> quality screen wins.
    spy_dd = (spy_m / spy_m.rolling(12, min_periods=3).max() - 1)
    # SPY 200-DAY MA regime (PIT): bull if month-end SPY >= its trailing 200-trading-day mean, else bear/risk-off.
    _spy_d = etf_daily[BENCH]["Close"]
    _spy200 = _spy_d.rolling(200).mean().pipe(_me).reindex(midx)
    bull_200 = (spy_m >= _spy200)          # True = above 200d MA (bull); the classic trend filter
    bull_50 = (spy_m >= _spy_d.rolling(50).mean().pipe(_me).reindex(midx))   # spy200="pullback": below 50d but above 200d
    # SPY RSI(14) at month-end (PIT, Wilder EMA on daily closes) — gates the tl_support entry tilt: the dip-in-
    # rising-trend pick only pays in HEALTHY/uptrend markets (SPY RSI high), so apply it only when RSI>=45, else
    # take the plain cheapest. Best risk-adjusted + threshold-robust variant (SPY_RSI_LAB: Sh 1.95 vs 1.91).
    def _spy_rsi_series(s, n=14):
        dl = s.diff(); up = dl.clip(lower=0); dn = -dl.clip(upper=0)
        ru = up.ewm(alpha=1.0 / n, adjust=False).mean(); rd = dn.ewm(alpha=1.0 / n, adjust=False).mean()
        return 100 - 100 / (1 + ru / rd.replace(0, np.nan))
    spy_rsi_m = _spy_rsi_series(_spy_d).pipe(_me).reindex(midx)
    TL_RSI_GATE = 45.0                      # SPY RSI floor for firing tl_support (user-chosen; robust across 45-55)
    _qqq_d = load_candles(["QQQ"]).get("QQQ")   # for the risk-off QQQ hedge (short growth when value holds up)
    qqq_close_m = (_qqq_d["Close"].pipe(_me).reindex(midx) if _qqq_d is not None else spy_m)

    # ── REGIME DETECTOR from the rotation system's OWN signal (user: "detect it with the same sector rotation
    # system"): is VALUE / SMALL-CAP leading (favorable — our regime) or is MEGA-CAP GROWTH leading (hostile,
    # like 2017/2018/2023)? Same 6-month momentum the accel engine uses, on the style/size ETFs. PIT. ──
    def _rm(t, w):
        return etf_m[t].pct_change(w) if t in etf_m.columns else pd.Series(np.nan, index=midx)
    # regime-detection SPEED matters: 6mo lags regime turns by months (we eat losses in the wrong regime before
    # it confirms); 1mo reacts fast but whipsaws. Precompute the favorable/hostile signal at several lookbacks.
    regime_fav_by_w, regime_favboth_by_w = {}, {}
    for _w in (1, 2, 3, 6, 12):
        _vg = _rm("VTV", _w) - _rm("VUG", _w)      # value minus growth
        _sl = _rm("IWM", _w) - _rm("IWB", _w)      # small minus large
        regime_fav_by_w[_w] = ((_vg > 0) | (_sl > 0)).reindex(midx)
        regime_favboth_by_w[_w] = ((_vg > 0) & (_sl > 0)).reindex(midx)
    regime_fav = regime_fav_by_w[6]        # default 6mo
    regime_fav_both = regime_favboth_by_w[6]

    # ── EXTRA regime signals for the detection lab ──
    MEGA_GROWTH = {"XLK", "QQQ", "MAGS", "SMH", "IGV", "SKYY", "FDN", "BOTZ", "CIBR", "SOCL", "VUG"}
    # (1) COMMODITY leadership (12mo): avg momentum of miner/commodity ETFs vs SPY -> our miners are ripping
    _commod = [e for e in ["GLD", "COPX", "XLE", "SLX", "URA", "SLV"] if e in etf_m.columns]
    _commod_mom = etf_m[_commod].pct_change(12).mean(axis=1) if _commod else pd.Series(np.nan, index=midx)
    _spy_mom12 = spy_m.pct_change(12)
    commod_fav = (_commod_mom > _spy_mom12).reindex(midx)
    # (2) TOP-10 COMPOSITION: how many of the top-10 accel sectors are mega-cap growth each month (the purest
    # "detect the regime from the rotation system" — read which sector TYPES are accelerating).
    _compo = {}
    for _d in midx:
        try:
            _t10 = accel.loc[_d].dropna().sort_values(ascending=False).head(10).index
            _compo[_d] = (sum(1 for e in _t10 if e in MEGA_GROWTH) <= 3)   # favorable if <=3 mega-growth in top-10
        except Exception:
            _compo[_d] = True
    compo_fav = pd.Series(_compo).reindex(midx)
    # (3) MULTI-SIGNAL: majority of {value>growth, small>large, commodity leading} (12mo)
    _vg12 = (_rm("VTV", 12) - _rm("VUG", 12)) > 0
    _sl12 = (_rm("IWM", 12) - _rm("IWB", 12)) > 0
    multi_fav = ((_vg12.astype(int) + _sl12.astype(int) + commod_fav.astype(int)) >= 2).reindex(midx)

    # (4) MACRO-LIQUIDITY regime (user: "large fundamental element like interest rate, m2 should help with regime").
    # FRED series (MacroSeries): net liquidity (Fed assets − RRP − TGA), M2 money supply, 10y-2y curve slope. These
    # are ORTHOGONAL to the price-leadership signals above (credit/liquidity typically LEADS equity). Each series is
    # month-end sampled then LAGGED 1 month (FRED publication delay) so it is strictly look-ahead-safe. Each leg is a
    # boolean "risk-on favorable"; majority (>=2/3) -> macro_fav. HY credit spread EXCLUDED (MacroSeries only 2023+).
    from core.models import MacroSeries as _MS

    def _macro(series):
        rows = list(_MS.objects.filter(series=series).exclude(value__isnull=True).values_list("date", "value"))
        if not rows:
            return pd.Series(np.nan, index=midx)
        s = pd.Series({pd.Timestamp(d): float(v) for d, v in rows}).sort_index()
        return s.pipe(_me).ffill().reindex(midx).shift(1)   # month-end, ffill gaps, 1-month PIT lag
    _netliq = (_macro("WALCL") - _macro("RRPONTSYD") - _macro("WTREGEN"))   # Fed net liquidity ($bn)
    _m2 = _macro("M2SL")                                                    # M2 money supply
    _curve = _macro("T10Y2Y")                                              # 10y-2y slope (%)
    macro_netliq_ok = (_netliq.pct_change(3) > 0).reindex(midx)            # net liquidity rising over trailing 3mo
    macro_m2_ok = (_m2.pct_change(12) > 0).reindex(midx)                   # M2 expanding YoY (contraction = squeeze)
    macro_curve_ok = (_curve > -0.25).reindex(midx)                       # curve not deeply inverted (>-25bps)
    macro_fav = ((macro_netliq_ok.astype(int) + macro_m2_ok.astype(int)
                  + macro_curve_ok.astype(int)) >= 2).reindex(midx)
    # combined detectors: price-regime (value/small/commodity) stacked with the macro-liquidity regime
    multi_macro_or = (multi_fav.astype(bool) | macro_fav.astype(bool)).reindex(midx)     # aggressive if EITHER
    multi_macro_and = (multi_fav.astype(bool) & macro_fav.astype(bool)).reindex(midx)    # aggressive only if BOTH
    six_fav = ((_vg12.astype(int) + _sl12.astype(int) + commod_fav.astype(int)           # 6-signal majority (>=4/6)
                + macro_netliq_ok.astype(int) + macro_m2_ok.astype(int)
                + macro_curve_ok.astype(int)) >= 4).reindex(midx)

    def _hysteresis(sig, n):
        """Require a signal to hold n consecutive months before flipping (kills whipsaw). n=0 -> passthrough."""
        if n <= 0:
            return sig
        out = {}
        state = True
        run_len = 0
        prev = None
        for d in midx:
            v = bool(sig.get(d, True))
            if v == prev:
                run_len += 1
            else:
                run_len = 1
            prev = v
            if run_len >= n:
                state = v
            out[d] = state
        return pd.Series(out)

    universe = sorted(all_holds | set(delisted_sector))
    stock_daily = load_candles(universe)
    # BANKRUPTCY set (user fix 2026-09-21): a delisted name whose TERMINAL price signature = distress (penny <$1, or
    # collapsed to <15% of its trailing-252d high) is a confirmed FAILURE -> book -100% when it delists mid-hold, instead
    # of _ret_delist's last-traded-price (which under-penalizes a halt-then-zero bankruptcy). Acquisitions delist at a
    # meaningful/deal price (no distress signature) so they KEEP the last-price exit. Conservative on purpose (survivorship
    # ~neutral; over-penalizing was a past bug — [[delisted-survivorship]]). Env BANKRUPTCY_100=0 disables.
    bankrupt_tk = set()
    if os.environ.get("BANKRUPTCY_100", "1") != "0":
        for _tk in delisted_sector:
            _dd = stock_daily.get(_tk)
            if _dd is None or "Close" not in _dd:
                continue
            _c = _dd["Close"].dropna(); _c = _c[_c > 0]
            if len(_c) < 20:
                continue
            _term = float(_c.iloc[-1]); _hi = float(_c.iloc[-252:].max())
            if _term < 1.0 or (_hi > 0 and _term < 0.15 * _hi):
                bankrupt_tk.add(_tk)
        print(f"bankruptcy set: {len(bankrupt_tk)}/{len(delisted_sector)} delisted names flagged distress -> -100% on delist", flush=True)
    stock_m = _monthly_close(stock_daily).reindex(midx)
    # a name that stopped trading mid-month would carry its stale last close to that month-end: it'd stay
    # selectable and its hold "end" would look alive. Blank month-ends > 7 days after its last bar.
    _glast = max((df.index.max() for df in stock_daily.values() if len(df)), default=None)
    for _tk, _df in stock_daily.items():
        if _tk in stock_m.columns and len(_df) and _df.index.max() < _glast - pd.Timedelta(days=7):
            stock_m.loc[stock_m.index > _df.index.max() + pd.Timedelta(days=7), _tk] = np.nan
    smom6 = stock_m.pct_change(6)     # per-stock 6-month price momentum (for the growth-sector 'buy the winner' rule)
    smret_m = stock_m.pct_change()    # per-stock MONTHLY returns (downside-correlation / diversification metric)
    def _rsi10_monthly():
        """RSI(10) sampled at each month-end per stock (Wilder EWM). Entry-timing overlay input (#110): the value
        pick's edge is a DIP on its OWN price (memory entry-signal-value-pick: rsi10<45 = +5.68% lift)."""
        out = {}
        for _tk, _df in stock_daily.items():
            if _df is None or "Close" not in _df:
                continue
            _c = _df["Close"].dropna()
            if len(_c) < 15:
                continue
            _d = _c.diff()
            _up = _d.clip(lower=0.0).ewm(alpha=1 / 10.0, adjust=False).mean()
            _dn = (-_d).clip(lower=0.0).ewm(alpha=1 / 10.0, adjust=False).mean()
            _rsi = 100.0 - 100.0 / (1.0 + _up / _dn.replace(0.0, np.nan))
            out[_tk] = _rsi.pipe(_me)
        return pd.DataFrame(out).reindex(index=midx)
    rsi10_m = _rsi10_monthly().reindex(columns=stock_m.columns)
    # 52-week-LOW proximity (Finviz "New Low" edge; memory: new_52low→6m = +20.4% robust stock alpha): fraction the
    # month-close sits ABOVE its trailing-12mo low. 0.0 = AT the low (max deep-value/oversold), higher = further above.
    near_low_m = (stock_m / stock_m.rolling(12, min_periods=6).min() - 1.0)
    def _upgrade_panel():
        """Net analyst UPGRADES in the trailing 90d as of each month-end (Finviz Upgrades/Downgrades), PIT. From the
        dated .data/analyst_ratings.jsonl archive (rating_action; 2011+). +1 upgrade / −1 downgrade, summed per 90d."""
        import json
        from collections import defaultdict
        p = Path("/app/.data/analyst_ratings.jsonl")
        if not p.exists():
            return pd.DataFrame(index=midx, columns=stock_m.columns)
        ev = defaultdict(list)
        cols = set(stock_m.columns)
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            act = (r.get("rating_action") or "").lower(); tk = r.get("ticker"); d = r.get("date")
            if tk in cols and d and ("upgrad" in act or "downgrad" in act):
                ev[tk].append((pd.Timestamp(d), 1 if "upgrad" in act else -1))
        out = {}
        for tk, pts in ev.items():
            s = pd.Series([v for _, v in pts], index=pd.to_datetime([d for d, _ in pts])).sort_index()
            # rolling 90d net count, sampled at month-ends
            daily = s.groupby(s.index).sum()
            roll = daily.reindex(daily.index.union(midx)).sort_index().rolling("90D").sum().reindex(midx)
            out[tk] = roll
        return pd.DataFrame(out).reindex(index=midx, columns=stock_m.columns)
    net_upg_m = _upgrade_panel()
    def _insider_panel():
        """Trailing-90d insider open-market PURCHASE $ (SEC Form 345, filed_date PIT; 2020+) at each month-end.
        Finviz 'Recent Insider Buying'. Higher = more smart-money accumulation."""
        try:
            from core.models import InsiderBuy
            rows = list(InsiderBuy.objects.filter(ticker__in=list(stock_m.columns))
                        .values_list("ticker", "filed_date", "buy_value"))
        except Exception:
            rows = []
        if not rows:
            return pd.DataFrame(index=midx, columns=stock_m.columns)
        from collections import defaultdict
        ev = defaultdict(list)
        for tk, d, bv in rows:
            ev[tk].append((pd.Timestamp(d), float(bv or 0)))
        out = {}
        for tk, pts in ev.items():
            s = pd.Series([v for _, v in pts], index=pd.to_datetime([d for d, _ in pts])).sort_index()
            daily = s.groupby(s.index).sum()
            out[tk] = daily.reindex(daily.index.union(midx)).sort_index().rolling("90D").sum().reindex(midx)
        return pd.DataFrame(out).reindex(index=midx, columns=stock_m.columns)
    insider_m = _insider_panel()
    # ── EVENT-SIGNAL panels (13D/13G activist, earnings PEAD/proximity, net insider buy-sell, congress) — gated
    # behind EVENT2_LAB so normal/flagship runs aren't slowed; empty by default so entry modes fall back to cheapest.
    _EMPTY = pd.DataFrame(index=midx, columns=stock_m.columns)
    sec13d_m = earn_beat_m = earn_soon_m = insider_net_m = congress_m = _EMPTY
    if os.environ.get("EVENT2_LAB") or os.environ.get("PROPER_DATA"):
        _cols = set(stock_m.columns)
        _midx_i = np.array([pd.Timestamp(d).value for d in midx], dtype="int64")
        def _recent(rows, window_days, agg="sum"):
            """rows = [(ticker, date_ts_ns, value)] -> PIT panel: trailing-window sum/last at each month-end."""
            from collections import defaultdict
            byt = defaultdict(list)
            for tk, dt, v in rows:
                byt[tk].append((dt, v))
            _wns = window_days * 86400 * 1_000_000_000
            out = {}
            for tk, pts in byt.items():
                arr = np.array(sorted(pts), dtype="float64"); di, tv = arr[:, 0], arr[:, 1]
                col = np.full(len(midx), np.nan)
                for j, d in enumerate(_midx_i):
                    a = np.searchsorted(di, d - _wns, "right"); b = np.searchsorted(di, d, "right")
                    if b > a:
                        col[j] = tv[a:b].sum() if agg == "sum" else tv[b - 1]
                out[tk] = col
            return pd.DataFrame(out, index=midx).reindex(columns=stock_m.columns)
        from core.models import SecFiling as _SF, EarningsEvent as _EE, CongressTrade as _CT, InsiderBuy as _IB
        _s13 = [(t, pd.Timestamp(d).value, 1.0) for t, d in _SF.objects.filter(form_group="13D", ticker__in=_cols)
                .values_list("ticker", "filed_date")]
        sec13d_m = _recent(_s13, 180, "sum")                                  # activist 13D count, trailing 180d
        _eb = [(t, pd.Timestamp(d).value, float(s)) for t, d, s in _EE.objects.filter(ticker__in=_cols)
               .exclude(eps_surprise_pct__isnull=True).values_list("ticker", "report_date", "eps_surprise_pct")]
        earn_beat_m = _recent(_eb, 90, "last")                                # latest EPS surprise % in last 90d (PEAD)
        _es = [(t, pd.Timestamp(d).value) for t, d in _EE.objects.filter(ticker__in=_cols)
               .values_list("ticker", "report_date")]
        earn_soon_m = _recent([(t, dt - 30 * 86400 * 1_000_000_000, 1.0) for t, dt in _es], 30, "sum")  # reports in NEXT 30d
        _in = [(t, pd.Timestamp(d).value, float(bv or 0) - float(sv or 0)) for t, d, bv, sv in
               _IB.objects.filter(ticker__in=_cols).values_list("ticker", "filed_date", "buy_value", "sell_value")]
        insider_net_m = _recent(_in, 90, "sum")                               # net insider $ (buy - sell), trailing 90d
        _cg = [(t, pd.Timestamp(d).value, (1.0 if str(tt).lower().startswith("buy") else -1.0)) for t, d, tt in
               _CT.objects.filter(ticker__in=_cols).values_list("ticker", "report_date", "transaction_type")]
        congress_m = _recent(_cg, 120, "sum")                                 # net legislator buys, trailing 120d
        print(f"EVENT2 coverage: 13D {100*sec13d_m.notna().mean().mean():.0f}% | earn_beat {100*earn_beat_m.notna().mean().mean():.0f}%"
              f" | insider_net {100*insider_net_m.notna().mean().mean():.0f}% | congress {100*congress_m.notna().mean().mean():.0f}%", flush=True)
    # OPTIONS panels (per-stock, 2022-09+; OptionSnapshot): IV skew (put-call), put/call OI ratio, dealer GEX.
    opt_skew_m = opt_pc_m = opt_gex_m = _EMPTY
    if os.environ.get("OPT_LAB") or os.environ.get("PROPER_DATA"):
        _op = _option_panels(midx, list(stock_m.columns))
        opt_skew_m, opt_pc_m, opt_gex_m = _op["iv_skew"], _op["pc_oi"], _op["gex"]
        print(f"OPTIONS coverage: iv_skew {100*opt_skew_m.notna().mean().mean():.0f}% | pc_oi {100*opt_pc_m.notna().mean().mean():.0f}%"
              f" | gex {100*opt_gex_m.notna().mean().mean():.0f}%  (2022-09+, liquid names only)", flush=True)
    # ETF FUND-FLOW (sector-level, 2021-08+; ETFFlow): net creation/redemption $ trailing ~21 trading days per sector
    # ETF, sampled at month-end. A SECTOR signal (not a within-sector stock tilt) -> used to gate/tilt sector selection.
    sector_flow_m = _EMPTY
    if os.environ.get("FLOW_LAB") or os.environ.get("PROPER_DATA"):
        from core.models import ETFFlow as _EF
        _fr = list(_EF.objects.exclude(flow_usd__isnull=True).values_list("ticker", "date", "flow_usd"))
        from collections import defaultdict as _dd
        _byt = _dd(list)
        for _tk, _d, _fv in _fr:
            if _fv is not None:
                _byt[_tk].append((pd.Timestamp(_d), float(_fv)))
        _out = {}
        for _tk, _pts in _byt.items():
            _s = pd.Series({_d: _v for _d, _v in _pts}).sort_index()
            _s = _s.groupby(_s.index).sum()
            _out[_tk] = _s.rolling("21D").sum().reindex(_s.index.union(midx)).sort_index().ffill().reindex(midx)
        sector_flow_m = pd.DataFrame(_out).reindex(index=midx)
        print(f"FLOW coverage: {sector_flow_m.notna().any().sum()} ETFs, {100*sector_flow_m.notna().mean().mean():.0f}% cells", flush=True)
    # VOLATILITY SQUEEZE (wedge/triangle proxy — Finviz patterns): trailing-6mo std of monthly returns, LOW = a
    # contracting/coiling range. Lower = tighter squeeze (pattern-breakout setups). Objectively computable (unlike H&S).
    squeeze_m = smret_m.rolling(6, min_periods=3).std()
    # TRENDLINE (Finviz TL Support / TL Resistance): rolling OLS of log-price over trailing 9 months. tl_slope =
    # trend direction; tl_resid = where the latest price sits vs the fitted line (<0 = below/at SUPPORT, >0 =
    # above/breaking RESISTANCE), in log units (~fractional deviation). Objectively computable trendline proxy.
    def _trendline(_L):
        _logp = np.log(stock_m.clip(lower=1e-9)).values
        _x = np.arange(_L, dtype=float); _xm = _x.mean(); _Sxx = ((_x - _xm) ** 2).sum()
        _res = np.full(_logp.shape, np.nan); _slp = np.full(_logp.shape, np.nan)
        for _t in range(_L - 1, _logp.shape[0]):
            _Y = _logp[_t - _L + 1:_t + 1, :]
            _ym = _Y.mean(axis=0)
            _b = ((_x[:, None] - _xm) * (_Y - _ym)).sum(axis=0) / _Sxx
            _res[_t, :] = _Y[-1, :] - (_ym - _b * _xm + _b * (_L - 1))
            _slp[_t, :] = _b
        return (pd.DataFrame(_res, index=stock_m.index, columns=stock_m.columns),
                pd.DataFrame(_slp, index=stock_m.index, columns=stock_m.columns))
    _TL_LS = (4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 18) if os.environ.get("TL_GRID") else (6, 8, 9, 12)
    _TL = {_L: _trendline(_L) for _L in _TL_LS}             # trendline fits at multiple lookbacks (finer under TL_GRID)
    tl_resid_m, tl_slope_m = _TL[9]                          # default trendline = 9-month fit
    # DAILY / WEEKLY trendline (user: "did you try day or weeks?"): fit the trendline on finer BARS instead of
    # monthly closes, then sample resid/slope at month-end (ffill, no look-ahead — bar must end <= month-end).
    _TLTF = {}
    if os.environ.get("TL_TF"):
        _pxd = pd.DataFrame({_tk: (_df["Close"] if _df is not None and "Close" in _df else None)
                             for _tk, _df in stock_daily.items()}).dropna(how="all").sort_index()
        def _tl_bars(rule, L):
            _px = _pxd if rule == "D" else _pxd.resample(rule).last()
            _lp = np.log(_px.clip(lower=1e-9)).values
            _x = np.arange(L, dtype=float); _xm = _x.mean(); _Sxx = ((_x - _xm) ** 2).sum()
            _res = np.full(_lp.shape, np.nan); _slp = np.full(_lp.shape, np.nan)
            for _t in range(L - 1, _lp.shape[0]):
                _Y = _lp[_t - L + 1:_t + 1, :]; _ym = _Y.mean(axis=0)
                _b = ((_x[:, None] - _xm) * (_Y - _ym)).sum(axis=0) / _Sxx
                _res[_t, :] = _Y[-1, :] - (_ym - _b * _xm + _b * (L - 1)); _slp[_t, :] = _b
            _R = pd.DataFrame(_res, index=_px.index, columns=_px.columns)
            _S = pd.DataFrame(_slp, index=_px.index, columns=_px.columns)
            _r = _R.reindex(_R.index.union(midx)).ffill().reindex(midx).reindex(columns=stock_m.columns)
            _s = _S.reindex(_S.index.union(midx)).ffill().reindex(midx).reindex(columns=stock_m.columns)
            return _r, _s
        for _rl, _Ls in (("W", (13, 26, 39)), ("D", (63, 126, 189))):
            for _L in _Ls:
                _TLTF[(_rl, _L)] = _tl_bars(_rl, _L)
    # DOUBLE BOTTOM (Finviz pattern): a 'W' over trailing 12mo — two similar lows (1st-half vs recent) separated by
    # a middle peak, price now bouncing off the 2nd low but not yet broken out. Value = bounce magnitude if the
    # setup holds, else NaN. Objectively proxied (exact shape detection is discretionary/unreliable).
    def _double_bottom():
        _W = 12
        _P = stock_m.values
        _out = np.full(_P.shape, np.nan)
        for _t in range(_W - 1, _P.shape[0]):
            _seg = _P[_t - _W + 1:_t + 1, :]
            _lo1 = np.nanmin(_seg[:6], axis=0); _lo2 = np.nanmin(_seg[6:], axis=0)
            _himid = np.nanmax(_seg[3:9], axis=0); _cur = _seg[-1]
            with np.errstate(invalid="ignore", divide="ignore"):
                _sim = np.abs(_lo2 - _lo1) / np.where(_lo1 > 0, _lo1, np.nan) < 0.12
                _bounce = _cur / np.where(_lo2 > 0, _lo2, np.nan) - 1.0
                _flag = _sim & (_bounce > 0.03) & (_himid > np.maximum(_lo1, _lo2) * 1.05) & (_cur < _himid)
            _out[_t, :] = np.where(_flag, _bounce, np.nan)
        return pd.DataFrame(_out, index=stock_m.index, columns=stock_m.columns)
    dbot_m = _double_bottom()
    # CANDLESTICK reversal (Finviz Candlestick): bullish ENGULFING or HAMMER in the last ~5 trading days before
    # month-end, from daily OHLC. Value = count of bullish-reversal candles in that window (higher = stronger).
    # Horizon-mismatched to a monthly book (1-3 day signals) — tested because the user asked; prior is low.
    def _candle_panel():
        out = {}
        for _tk, _df in stock_daily.items():
            if _df is None or not {"Open", "High", "Low", "Close"}.issubset(_df.columns):
                continue
            o, h, l, c = _df["Open"], _df["High"], _df["Low"], _df["Close"]
            body = (c - o).abs()
            losh = np.minimum(o, c) - l                          # lower shadow
            upsh = h - np.maximum(o, c)                          # upper shadow
            hammer = (losh >= 2 * body) & (upsh <= body) & (body > 0)
            po, pc = o.shift(), c.shift()
            beng = (pc < po) & (c > o) & (c >= po) & (o <= pc)   # bullish engulfing
            bull = (hammer | beng).astype(float)
            out[_tk] = bull.rolling(5, min_periods=1).sum().pipe(_me)
        return pd.DataFrame(out).reindex(index=midx, columns=stock_m.columns)
    _EMPTY_C = pd.DataFrame(index=midx, columns=stock_m.columns)
    candle_bull_m = _candle_panel() if os.environ.get("CANDLE_LAB") else _EMPTY_C
    def _candle_bars(rule):
        """Common bullish/bearish candlestick patterns on RESAMPLED bars (rule='W' weekly / 'ME' monthly), sampled
        at month-end. Returns (bull_score, bear_score) DataFrames. Patterns: engulfing, hammer/shooting-star,
        harami, 3-bar star (morning/evening), marubozu. The signal people quote on daily/weekly/monthly charts."""
        bull_out, bear_out, doji_out = {}, {}, {}
        for _tk, _df in stock_daily.items():
            if _df is None or not {"Open", "High", "Low", "Close"}.issubset(_df.columns):
                continue
            if rule == "D":
                g = _df[["Open", "High", "Low", "Close"]].dropna()
            else:
                g = _df[["Open", "High", "Low", "Close"]].resample(rule).agg(
                    {"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
            if len(g) < 4:
                continue
            o, h, l, c = g["Open"], g["High"], g["Low"], g["Close"]
            rng = (h - l).replace(0, np.nan); body = (c - o); ab = body.abs()
            up = h - np.maximum(o, c); lo = np.minimum(o, c) - l
            po, pc, pab = o.shift(), c.shift(), ab.shift()
            green, red = c > o, c < o
            mid = (po + pc) / 2
            hammer = (lo >= 2 * ab) & (up <= ab) & green                       # bullish hammer
            shoot = (up >= 2 * ab) & (lo <= ab) & red                          # bearish shooting star
            invhammer = (up >= 2 * ab) & (lo <= ab) & green                    # bullish inverted hammer
            hangman = (lo >= 2 * ab) & (up <= ab) & red                        # bearish hanging man
            beng = (pc < po) & green & (c >= po) & (o <= pc)                   # bullish engulfing
            beareng = (pc > po) & red & (c <= po) & (o >= pc)                  # bearish engulfing
            bharami = (pc < po) & green & (c <= po) & (o >= pc) & (ab < pab)   # bullish harami
            bearharami = (pc > po) & red & (c >= po) & (o <= pc) & (ab < pab)  # bearish harami
            marub_b = green & (ab > 0.9 * rng)                                # bullish marubozu
            marub_r = red & (ab > 0.9 * rng)                                  # bearish marubozu
            morning = red.shift(2) & (ab.shift(1) < pab) & green & (c > mid.shift(1))   # morning star
            evening = green.shift(2) & (ab.shift(1) < pab) & red & (c < mid.shift(1))   # evening star
            pierce = (pc < po) & green & (o < l.shift(1)) & (c > mid) & (c < po)         # piercing line (bull)
            darkcloud = (pc > po) & red & (o > h.shift(1)) & (c < mid) & (c > po)        # dark cloud cover (bear)
            soldiers = green & green.shift(1) & green.shift(2) & (c > pc) & (pc > pc.shift(1))   # 3 white soldiers
            crows = red & red.shift(1) & red.shift(2) & (c < pc) & (pc < pc.shift(1))    # 3 black crows
            doji = ab <= 0.1 * rng                                             # doji (tiny body = indecision)
            dragonfly = doji & (lo >= 2 * rng.mul(0.4)) & (up <= 0.1 * rng)    # dragonfly doji (bullish)
            gravestone = doji & (up >= 2 * rng.mul(0.4)) & (lo <= 0.1 * rng)   # gravestone doji (bearish)
            bull = (hammer | invhammer | beng | bharami | marub_b | morning | pierce | soldiers | dragonfly).astype(float)
            bear = (shoot | hangman | beareng | bearharami | marub_r | evening | darkcloud | crows | gravestone).astype(float)
            bull_out[_tk] = bull.reindex(bull.index.union(midx)).ffill().reindex(midx)
            bear_out[_tk] = bear.reindex(bear.index.union(midx)).ffill().reindex(midx)
            doji_out[_tk] = doji.astype(float).reindex(g.index.union(midx)).ffill().reindex(midx)
        R = lambda d: pd.DataFrame(d).reindex(index=midx, columns=stock_m.columns)
        return R(bull_out), R(bear_out), R(doji_out)
    if os.environ.get("CANDLE_LAB"):
        cd_bull, cd_bear, cd_doji = _candle_bars("D")  # DAILY candlestick full-set bull/bear/doji (as of month-end)
        cw_bull, cw_bear, cw_doji = _candle_bars("W")  # WEEKLY
        cm_bull, cm_bear, cm_doji = _candle_bars("ME")  # MONTHLY
    else:
        cd_bull = cd_bear = cd_doji = cw_bull = cw_bear = cw_doji = cm_bull = cm_bear = cm_doji = _EMPTY_C

    def _pick_mae(tk, d0, d1):
        """Max ADVERSE excursion of a holding during its hold month: the worst intra-window drawdown from
        the buy-date close (how deep it sank before the sell date), as a negative fraction. For the trace's
        'how risky was this month' number — a name can end +44% yet have been −30% mid-hold."""
        df = stock_daily.get(tk)
        if df is None or "Close" not in df:
            return None
        try:
            seg = df["Close"].loc[(df.index > d0) & (df.index <= d1)].dropna()
            base = df["Close"].asof(d0)
            if not (len(seg) and pd.notna(base) and base > 0):
                return None
            return float(seg.min() / base - 1.0)
        except Exception:
            return None

    def _wait_entry_ret(tk, d0, d1, spec):
        """ENTRY-TIMING (user): the flagship picks tk at month-end d0, but WAIT for a short-horizon trigger in the
        first N trading days before buying; hold to d1. spec = 'dip:PCT:DAYS' (limit-buy PCT% below d0 close, filled
        on first touch else buy at window end), 'green:DAYS' (buy first up-day), 'low:DAYS' (look-ahead best-case
        floor = ceiling reference), 'none' (buy at d0 close = baseline). Computed on LOCAL daily close (FX≈1 for the
        mostly-US book; same for baseline so the comparison is apples-to-apples)."""
        df = stock_daily.get(tk)
        if df is None or "Close" not in df:
            return None
        c = df["Close"].dropna()
        base = c.asof(d0); end = c.asof(d1)
        if not (pd.notna(base) and base > 0 and pd.notna(end) and end > 0):
            return None
        parts = spec.split(":"); mode = parts[0]
        win = c[c.index > d0]
        if mode == "none" or len(win) == 0:
            return float(end / base - 1.0)
        if mode == "dip":
            pct = float(parts[1]) / 100.0; days = int(parts[2]); win = win.iloc[:days]
            lvl = base * (1 - pct); hit = win[win <= lvl]
            entry = float(lvl) if len(hit) else float(win.iloc[-1])
        elif mode == "green":
            days = int(parts[1]); win = win.iloc[:days]; vals = win.values
            entry = float(win.iloc[-1])
            for _i in range(1, len(vals)):
                if vals[_i] > vals[_i - 1]:
                    entry = float(vals[_i]); break
        elif mode == "low":
            days = int(parts[1]); win = win.iloc[:days]; entry = float(win.min())   # look-ahead ceiling ref
        else:
            entry = float(base)
        return float(end / entry - 1.0) if entry > 0 else None
    reps = load_financial_reports(universe)
    # PIT INTEGRITY: resolve each report's public-availability date. PRIMARY = the authoritative SEC EDGAR filing date
    # (fetch_edgar_filing_dates.py stores, per reportDate, the EARLIEST 10-Q/10-K filed date — user rule 2026-09-21:
    # "use the 10-Q unless a 10-K with a better [earlier] date is available"). EODHD's own avail_date is unreliable:
    # ~14% are impossible (<= period_end = LOOK-AHEAD; min -244d), and missing ones fall back to a flat +45d guess that
    # is too early for the fiscal-year-end 10-K (which files ~60-90d out). Evidence (2026-09-21): where EODHD is VALID
    # it already equals the 10-K to the day — so EDGAR is a surgical REPAIR of the broken rows, not a wholesale shift.
    # Names EDGAR can't serve (foreign ADRs, delisted w/o a CIK match) fall back to max(EODHD, period_end + FREQUENCY-
    # aware floor): quarterly 45d / semi-annual 90d / annual 120d (10-Q vs 10-K vs 20-F deadlines). Fixes every
    # downstream PIT panel (monthly/TTM/shares) at once.
    _edgar = {}
    if os.environ.get("EDGAR_DATES", "1") != "0":
        try:
            _ej = json.load(open("/app/.data/edgar_filing_dates.json"))
            for _t, _m in _ej.items():
                _edgar[_t.upper()] = {pd.Timestamp(_rd): pd.Timestamp(_v["filed"]) for _rd, _v in _m.items()}
        except Exception:
            _edgar = {}
    _AVFLOOR_Q = pd.Timedelta(days=int(os.environ.get("AVFLOOR_DAYS", 45)))
    _AVFLOOR_S = pd.Timedelta(days=int(os.environ.get("AVFLOOR_SEMI_DAYS", 90)))
    _AVFLOOR_A = pd.Timedelta(days=int(os.environ.get("AVFLOOR_ANN_DAYS", 120)))
    _TOL = pd.Timedelta(days=10)     # EDGAR reportDate vs EODHD period_end can drift (52/53-week fiscal calendars)
    # DIGEST ENTRY LAG (DEPLOYED DEFAULT 8bd, 2026-09-21): add N business days to EVERY avail_date so the value pick acts
    # on book the MARKET HAS DIGESTED (~1.5wk after the earnings 8-K), not the instant it's public. Validated look-ahead-
    # SAFE (uses later data) + robust: beats 0bd on Sharpe in ALL 5 disjoint ~2yr rolling-WF folds, both halves, 5-12bd
    # plateau, DD equal-or-better; craters only past ~20bd. See BacktestResult[digest_lag_ab]. Env overrides for tests.
    _EXTRA = int(os.environ.get("AVAIL_EXTRA_LAG_BD", 8))
    _n_edgar = _n_floor = 0
    for _tk, _r in reps.items():
        if "period_end" not in _r.columns or "avail_date" not in _r.columns:
            continue
        _pe = pd.to_datetime(_r["period_end"]); _av = pd.to_datetime(_r["avail_date"])
        _gap = _pe.diff().dt.days.median()
        _floor = _AVFLOOR_Q if (pd.isna(_gap) or _gap < 135) else (_AVFLOOR_S if _gap < 270 else _AVFLOOR_A)
        _new = _av.where(_av >= _pe + _floor, _pe + _floor)          # frequency-aware floor (fallback / non-EDGAR)
        _em = _edgar.get(_tk.upper())
        if _em:
            _rds = pd.Series(sorted(_em.keys()))
            for _i in _pe.index:
                _p = _pe[_i]
                if pd.isna(_p):
                    continue
                _d = (_rds - _p).abs()                                # nearest EDGAR reportDate within tolerance
                _j = _d.idxmin()
                if _d[_j] <= _TOL:
                    _new[_i] = _em[_rds[_j]]; _n_edgar += 1           # authoritative SEC filed date
                else:
                    _n_floor += 1
        else:
            _n_floor += int(_pe.notna().sum())
        if _EXTRA:                                                       # market-digestion lag test (does NOT change source)
            _new = _new + pd.tseries.offsets.BusinessDay(_EXTRA)
        _r["avail_date"] = _new
    if os.environ.get("FLAGSHIP_TRACE") or os.environ.get("LIVE_PICK"):
        print(f"avail_date: {_n_edgar} rows from SEC EDGAR, {_n_floor} from EODHD+freq-floor"
              f"{f' (+{_EXTRA}bd digest lag)' if _EXTRA else ''}", flush=True)
    _splits = price_basis.load_splits()
    sh_adj = _adj_shares_panel(reps, _splits, midx)   # split-consistent shares (today's basis) — see fn docstring
    eq, ni, dt = (_pit_monthly_panel(reps, f, midx) for f in ("total_equity", "net_income", "total_debt"))
    common = stock_m.columns.intersection(sh_adj.columns).intersection(eq.columns)
    R = lambda p: p.reindex(index=midx, columns=common)
    px = stock_m[common]; sh, eq, ni, dt = R(sh_adj), R(eq), R(ni), R(dt)
    # ── CURRENCY-CONSISTENCY FIX: US-listed foreign ADRs report statements in a foreign ccy (GDS/TCOM=CNY, GGAL=ARS)
    # but trade (and so mktcap = px×shares) in USD -> pb=mktcap/eq was fake-cheap by the FX rate and auto-won the
    # cheapest-P/B pick. Convert those ADRs' statement $ (eq/ni/dt, + ttm_ni below) to USD via the reporting-ccy FX.
    # reporting_ccy.json = {ticker: reporting_ccy} for no-dot names whose Balance_Sheet.currency_symbol != USD.
    # Statement-to-statement ratios (ROE, D/E) stay invariant (num+den both scaled); price ratios (P/B, P/E) get fixed.
    _repfx = {}
    try:
        _repccy = json.load(open("/app/.data/reporting_ccy.json"))
    except Exception:
        _repccy = {}
    if _repccy:
        _frm_fx = (midx[0] - pd.Timedelta(days=120)).strftime("%Y-%m-%d")
        _fxc = {}

        def _uspr(_c):                                       # USD per unit of ccy (None => USD, factor 1.0)
            if _c == "USD":
                return None
            if _c not in _fxc:
                _fxc[_c] = _fx_monthly(_c, midx, _frm_fx)
            return _fxc[_c]
        for _tk, _rep in _repccy.items():
            if _tk not in eq.columns:
                continue
            _q = "USD" if "." not in _tk else SUF_CCY.get(_tk.rsplit(".", 1)[1], "USD")
            if _rep == _q:
                continue
            _pr, _pq = _uspr(_rep), _uspr(_q)               # convert statement REPORTING ccy -> QUOTE ccy (mktcap's ccy)
            _fac = (_pr.values if _pr is not None else 1.0) / (_pq.values if _pq is not None else 1.0)  # quote per reporting
            _repfx[_tk] = _fac
            for _p in (eq, ni, dt):
                _p[_tk] = _p[_tk] * _fac
        if _repfx:
            print(f"currency-fix: converted {len(_repfx)} names' statements reporting->quote ccy ({sorted(_repfx)})", flush=True)
    # ── DIVIDEND-ADJUSTMENT LOOK-AHEAD FIX (valuation ratios only) ──────────────────────────────────────────
    # Candle close = EODHD adjusted_close (split+DIV adjusted). Correct for RETURNS (total return), but a LOOK-AHEAD
    # for mktcap/P/B: adjusted_close(D) is deflated by dividends paid AFTER D, so a name's historical P/B is made
    # cheaper by its FUTURE dividends -> the cheapest-P/B ranking favors future-dividend-payers (info not known at D).
    # Recover the split-adjusted NOMINAL price = adjusted / forward-dividend-factor (rebuilt from DividendHistory,
    # px-at-ex proxied by the adjusted month-close) and use it for mktcap/P/B ONLY. Returns keep the adjusted series.
    from core.models import DividendHistory as _DH
    from collections import defaultdict as _dd
    _acc = _dd(lambda: _dd(lambda: 1.0))                 # ex-month -> ticker -> product of (1 - div/px_ex)
    _dmap = _dd(list)
    for _tk, _ex, _amt in _DH.objects.filter(ticker__in=list(common)).exclude(amount=None).values_list("ticker", "ex_date", "amount"):
        _dmap[_tk].append((pd.Timestamp(_ex), float(_amt)))
    for _tk, _divs in _dmap.items():
        for _ex, _amt in _divs:
            _pos = midx.searchsorted(_ex)
            if _pos >= len(midx) or _amt <= 0:
                continue
            _m = midx[_pos]; _pxex = px[_tk].get(_m)
            if pd.notna(_pxex) and _pxex > 0 and _amt < _pxex:
                _acc[_m][_tk] *= (1.0 - _amt / _pxex)
    _mrat = pd.DataFrame(1.0, index=midx, columns=common)
    for _m, _row in _acc.items():
        for _tk, _r in _row.items():
            _mrat.at[_m, _tk] = _r
    _divfac = _mrat[::-1].cumprod()[::-1].shift(-1).fillna(1.0).clip(lower=0.2)   # prod of ratios for ex-months > D
    _nominal_px = px / _divfac                           # split-adjusted NOMINAL price (future-dividend deflation removed)
    _ndp = int((_divfac < 0.999).any().sum())
    print(f"div-lookahead-fix: nominal-price recovered for {_ndp} dividend-paying names (mktcap/P/B only)", flush=True)
    as_traded = price_basis.as_traded_close(_nominal_px, splits=_splits)   # NOMINAL (div-removed) as-traded price
    # -> the $5 min-price / liquidity gates now test the ACTUAL traded price, consistent with mktcap/P/B (no div deflation)
    # market cap = ADJUSTED close × ADJUSTED (today-basis) shares -> both in today's split units, so the product
    # is the true split-INVARIANT market cap. Identical to the old as_traded×nominal-shares for non-splitters and
    # for names with no split between their last filing and the month; only fixes the stale-shares split window.
    mktcap = _nominal_px * sh                     # QUOTE-ccy market cap on the NOMINAL (div-lookahead-removed) price
    pb = mktcap / eq.where(eq != 0)
    de = dt / eq.where(eq != 0)                    # debt-to-equity (PIT) — for the flagship-history trace
    # POINT-IN-TIME FX: we trade in USD, so returns must include FX gain/loss. Convert the price series to USD at
    # each date's historical rate; returns are then computed on the USD series (local_return × fx_return).
    usd_factor_m, ccy_ser = _usd_factor_matrix(list(common), midx)
    # unknown-currency names (whole column NaN): keep unconverted (factor 1.0) rather than drop. But do NOT fill a
    # MAPPED currency's LEADING gap (months before its FX history starts) with 1.0 — that stamps e.g. KRW as USD
    # then jumps to the real ~0.00072 rate, injecting a fake ~-100% return the transition month. Leave those NaN
    # so the name is simply excluded (via the notna gates) until its FX is available.
    ret_factor = usd_factor_m.copy()
    ret_factor[usd_factor_m.columns[usd_factor_m.isna().all()]] = 1.0
    px_usd = px * ret_factor                       # <- USD-translated price series (returns include FX P&L)
    as_traded_usd = as_traded * ret_factor
    mktcap_usd = mktcap * usd_factor_m             # size bucket: unknown ccy stays NaN (not classifiable as 'small')
    unknown = [t for t in common if "." in t and usd_factor_m[t].isna().all()]
    print(f"FX point-in-time USD-per-unit ({len(ccy_ser)} currencies); unmapped-ccy names kept-unconverted: "
          f"{len(unknown)} {unknown[:8]}", flush=True)
    for cur, s in sorted(ccy_ser.items()):
        print(f"  FX {cur}->USD  first={s.iloc[0]:.4g} last={s.iloc[-1]:.4g} min={s.min():.4g} max={s.max():.4g}", flush=True)
    trap = (ni < 0) & (eq < eq.shift(12)) & (ni <= ni.shift(4))
    low = (eq > 0) & ((dt / eq.where(eq > 0)) < 1.0)   # D/E<1 among POSITIVE-equity names (neg equity is NOT "low debt")
    # ROE for the PREMIUM-NORMALIZED value test: justified P/B rises with ROE, so raw-cheapest-P/B avoids
    # quality (mega-caps like GOOG never qualify). P/B÷ROE = cheapness PER UNIT of quality (lower = cheaper).
    roe = ni / eq.where(eq != 0)
    pb_roe = pb / roe.where(roe > 0)              # crude heuristic: only meaningful for positive-ROE names
    # DISPLAY-ONLY standard trailing metrics for the flagship-history doc. ni above is a single QUARTER, so
    # pb_roe is a ~4x-inflated quarterly P/E that is masked to NaN for loss-makers (hence blank, never negative).
    # Here we build the STANDARD signed trailing P/E = MktCap / TTM-net-income (= Price / TTM-EPS), negative when
    # loss-making. This does NOT feed any ranking (usca_small ranks on raw pb; pb_roe is unchanged).
    ttm_ni = R(_pit_ttm_ni(reps, midx))
    for _tk, _fac in _repfx.items():                       # same reporting->quote conversion for TTM-NI (P/E + drift accrual)
        if _tk in ttm_ni.columns:
            ttm_ni[_tk] = ttm_ni[_tk] * _fac
    roe_ttm = ttm_ni / eq.where(eq != 0)                   # trailing-12m ROE (signed)
    droe_ttm = roe_ttm - roe_ttm.shift(12)                  # YoY change in TTM ROE (improving-profitability catalyst)
    pe_ttm = mktcap / ttm_ni.where(ttm_ni != 0)            # signed trailing P/E = Price / TTM-EPS
    # STALE-BOOK DRIFT (user insight): quarterly book is stale between filings — a profitable name's true equity
    # has quietly GROWN since its last 10-Q (cheaper than raw P/B shows), a cash-burner's has SHRUNK (illusory-
    # cheap value trap). Nowcast book by accruing the last-reported TTM earnings run-rate for each month elapsed
    # since the filing (PIT: uses only already-reported figures — no future data). Accrual capped at 6 months
    # (older = genuinely stale); where accrued book goes <=0 (burned through equity) -> NaN (dropped downstream).
    _filed = eq.ne(eq.shift()) & eq.notna()                # month a fresh equity value forward-filled (a filing)
    _msf = pd.DataFrame(0, index=eq.index, columns=eq.columns)
    for _c in eq.columns:
        _gc = _filed[_c].cumsum()
        _msf[_c] = _gc.groupby(_gc).cumcount().clip(upper=6)   # months since last filing (0 at the filing month)
    _accr = (ttm_ni / 12.0).fillna(0.0) * _msf             # earnings accrued since filing (neg for loss-makers)
    _adj_eq = eq + _accr
    pb_drift = mktcap / _adj_eq.where(_adj_eq > 0)         # full nowcast (both directions)
    pb_trap = pb.where(_accr >= 0, pb_drift)              # LOSS-MAKER penalty only (profitable names keep raw pb)
    pb_hidden = pb.where(_accr <= 0, pb_drift)            # PROFITABLE discount only (loss-makers keep raw pb)
    pb_raw = pb                                            # keep the raw quarterly-book P/B for reference/labs
    pb = pb_drift                                          # DEFAULT 2026-08-18 (user): rank the flagship on the
    # earnings-accrued (drift-adjusted) book, not raw quarterly book. DEPLOY_LAB: drift+div4x = 51177%/Sh1.80/
    # DD-23.4% vs raw+div4x 43554%/1.74 — better on all axes. Where TTM earnings unknown -> accrual 0 -> == raw pb
    # (no coverage loss); where accrued book <=0 (burned through equity) -> NaN -> that value-trap name is dropped.
    # TTM flow panels for the flagship VALUE-METRIC bake-off (does raw P/B still win the small-cap pick vs
    # properly-TTM P/E / P/S / EV-EBIT / FCF-yield? — audit finding #4 + "test everything"). All "lower=better".
    ttm_rev = R(_pit_ttm_panel(reps, "revenue", midx))
    ttm_opinc = R(_pit_ttm_panel(reps, "operating_income", midx))
    ttm_fcf = R(_pit_ttm_panel(reps, "free_cash_flow", midx))
    ttm_cash = R(_pit_monthly_panel(reps, "cash_and_equivalents", midx))   # cash = stock (point-in-time)
    _ev = mktcap + dt.fillna(0) - ttm_cash.fillna(0)
    pe_ttm_pos = pe_ttm.where(pe_ttm > 0)                   # cheapest POSITIVE trailing P/E (loss-makers excluded)
    ps_ttm = mktcap / ttm_rev.where(ttm_rev > 0)            # cheapest P/S (TTM sales)
    evebit_ttm = _ev / ttm_opinc.where(ttm_opinc > 0)      # cheapest EV/EBIT (TTM, positive EBIT)
    fcfy_ttm = -(ttm_fcf / _ev.where(_ev > 0))             # highest FCF/EV -> negate so min = best
    pfcf_ttm = mktcap / ttm_fcf.where(ttm_fcf > 0)         # cheapest POSITIVE Price/Free-Cash-Flow (user A/B 2026-09-21)
    # PEG (trailing, PIT — user 2026-09-23): P/E ÷ TTM-earnings growth%. Lynch cheap-vs-growth. Defined ONLY where
    # BOTH current and prior TTM net income are POSITIVE (clean positive->positive growth), P/E>0, and growth>0 ->
    # lower = cheaper per unit of growth. NO analyst forward growth (would be look-ahead / low coverage) -> trailing
    # realized growth only. peg = 1y YoY growth base; peg3 = 3y CAGR base (smoother, less 1-year earnings noise).
    _ni0, _ni12, _ni36 = ttm_ni, ttm_ni.shift(12), ttm_ni.shift(36)
    _g1 = (_ni0 / _ni12 - 1).where((_ni0 > 0) & (_ni12 > 0))
    _g3 = ((_ni0 / _ni36).where((_ni0 > 0) & (_ni36 > 0))) ** (1 / 3) - 1
    peg_ttm = pe_ttm_pos / (100 * _g1.where(_g1 > 0))       # cheapest trailing PEG (1y growth)
    peg3_ttm = pe_ttm_pos / (100 * _g3.where(_g3 > 0))      # cheapest trailing PEG (3y CAGR growth)
    # ANALYST implied-upside panel (PIT): (latest target within 90d) / month-close − 1. For mixing the Benzinga
    # signal into the flagship pick (tie-breaker / gate). Higher = more analyst upside.
    upside_m = _analyst_upside_panel(midx, as_traded).reindex(index=midx, columns=common)  # as_traded (nominal): target/price is split-consistent (px is split-back-adjusted -> future-split look-ahead)
    _up_cov = float(upside_m.notna().mean().mean())
    print(f"analyst implied-upside panel: {upside_m.notna().any().sum()} names ever covered, "
          f"{100*_up_cov:.0f}% cell coverage", flush=True)
    # ── UNTESTED FUNDAMENTAL FACTORS (quality gates for the blend). TTM flows + PIT balance-sheet; all "higher=better". ──
    _ttm_ocf = R(_pit_ttm_panel(reps, "operating_cash_flow", midx))
    _ttm_rd = R(_pit_ttm_panel(reps, "rd_expense", midx))
    _ttm_cogs = R(_pit_ttm_panel(reps, "cost_of_revenue", midx))
    _ca = R(_pit_monthly_panel(reps, "current_assets", midx))
    _cl = R(_pit_monthly_panel(reps, "current_liabilities", midx))
    _inv = R(_pit_monthly_panel(reps, "inventory", midx))
    _cashbs = R(_pit_monthly_panel(reps, "cash_and_equivalents", midx))
    _ta = R(_pit_monthly_panel(reps, "total_assets", midx))
    # trailing realized VOLATILITY of each stock (6-month daily-return std, PIT), for the low/high-vol criterion
    _svol = {}
    for tk in common:
        dd = stock_daily.get(tk)
        if dd is not None and len(dd) > 60:
            _svol[tk] = dd["Close"].pct_change().rolling(126).std().pipe(_me).reindex(midx)
    stock_vol = pd.DataFrame(_svol).reindex(index=midx, columns=common)
    si_days = _short_interest_panel(midx, common)                      # PIT short interest (days-to-cover)
    si_pct_m = _si_pct_panel(midx, common, mktcap / as_traded.where(as_traded > 0))   # as-traded shares: FINRA SI is raw shares at settlement                         # PIT SI as fraction of shares-out (SI_EXCLUDE_LAB)
    print(f"short-interest panel: {si_days.notna().any().sum()} names covered, "
          f"{100*float(si_days.notna().mean().mean()):.0f}% cell coverage", flush=True)
    QFACTORS = {
        "stock_vol": stock_vol,                                        # trailing 6mo realized vol (higher = more volatile)
        "si_days": si_days,                                            # days-to-cover (higher = more shorted)
        "accruals": (_ttm_ocf - ttm_ni) / _ta.where(_ta != 0),          # OCF exceeds earnings = high earnings quality
        "op_margin": ttm_opinc / ttm_rev.where(ttm_rev != 0),
        "asset_turn": ttm_rev / _ta.where(_ta != 0),
        "current_ratio": _ca / _cl.where(_cl != 0),
        "net_cash": (_cashbs - dt) / mktcap.where(mktcap != 0),         # net cash / market cap
        "inv_turn": _ttm_cogs / _inv.where(_inv != 0),
        "fcf_margin": ttm_fcf / ttm_rev.where(ttm_rev != 0),
        "rd_intensity": _ttm_rd / ttm_rev.where(ttm_rev != 0),
    }
    # RIGOROUS #1 — justified P/B from the residual-income / Gordon model: P/B* = (ROE - g)/(r - g).
    # r = assumed cost of equity (fixed 9%); g = sustainable growth proxied by trailing YoY book-equity growth,
    # clamped < r (the model diverges as g->r). Signal = actual P/B / justified P/B  (<1 = cheaper than deserved).
    R_EQ = 0.09
    g_bk = (eq / eq.shift(12) - 1).clip(-0.20, R_EQ - 0.01)
    justified_pb = ((roe - g_bk) / (R_EQ - g_bk)).where(lambda d: d > 0)
    pb_vs_just = pb / justified_pb
    # RIGOROUS #2 — cross-sectional P/B~ROE "fair-value line": each month OLS-fit P/B on ROE across the
    # universe (winsorized 1/99pct), residual = actual - fitted; most-negative residual = cheapest vs the line.
    resid = pd.DataFrame(np.nan, index=midx, columns=common)
    for _date in midx:
        x = roe.loc[_date].astype(float); y = pb.loc[_date].astype(float)
        m = x.notna() & y.notna() & np.isfinite(x) & np.isfinite(y)
        if int(m.sum()) < 20:
            continue
        xv, yv = x[m], y[m]
        xw = xv.clip(xv.quantile(.01), xv.quantile(.99)); yw = yv.clip(yv.quantile(.01), yv.quantile(.99))
        if xw.std() < 1e-9:
            continue
        try:
            b, a = np.polyfit(xw.values, yw.values, 1)
        except Exception:
            continue
        resid.loc[_date] = (y - (a + b * x))

    # ── MORE PREMIUM ALTERNATIVES (2026-08-16, user: "try more alternatives to calculate that premium") ──
    # extra PIT quality panels: gross-profitability (Novy-Marx GP/A), revenue growth
    revp, gpp, tap = (_pit_monthly_panel(reps, f, midx) for f in ("revenue", "gross_profit", "total_assets"))
    revp, gpp, tap = R(revp), R(gpp), R(tap)
    gpa = gpp / tap.where(tap != 0)
    rev_g = revp / revp.shift(12) - 1
    ttm_rev_g = ttm_rev / ttm_rev.shift(12) - 1          # YoY TTM revenue growth (hypergrowth LEVEL, RKLB thesis)
    QFACTORS["rev_g"] = ttm_rev_g                         # quality_gate="rev_g": keep the faster-growing half
    QFACTORS["ni_margin"] = ttm_ni / ttm_rev.where(ttm_rev != 0)
    QFACTORS["sh_g12"] = sh_adj / sh_adj.shift(12) - 1   # 12m share-count growth (split-consistent): max_dil filter
    # 2026-12-14 fundamentals A/B (user "test it all"): asset growth, Piotroski F-score, Altman Z (no retained-earnings term)
    QFACTORS["asset_g"] = _ta / _ta.shift(12) - 1         # quality_gate="-asset_g": keep the slower-growing half
    _roa, _lev, _cr = ttm_ni / _ta.where(_ta != 0), dt / _ta.where(_ta != 0), _ca / _cl.where(_cl != 0)
    _gm, _at = gpp / revp.where(revp != 0), ttm_rev / _ta.where(_ta != 0)
    _y = lambda x: x.shift(12)
    QFACTORS["fscore"] = ((_roa > 0).astype(int) + (_ttm_ocf > 0) + (_roa > _y(_roa)) + (_ttm_ocf > ttm_ni)
                          + (_lev.fillna(0) <= _y(_lev).fillna(0)) + (_cr > _y(_cr)) + (sh_adj <= _y(sh_adj) * 1.001)
                          + (_gm > _y(_gm)) + (_at > _y(_at))).where(_roa.notna() & _y(_roa).notna())
    _tl = (_ta - eq).where(lambda d: d > 0)
    QFACTORS["altman"] = (1.2 * (_ca - _cl) / _ta + 3.3 * ttm_opinc / _ta + 0.6 * mktcap / _tl
                          + 1.0 * ttm_rev / _ta).where(_ta > 0)
    rev_accel = ttm_rev_g - ttm_rev_g.shift(3)           # revenue-growth RE-ACCELERATION (the RKLB tell)
    _REVSEL = {"rev_g": ttm_rev_g, "rev_accel": rev_accel}
    # (A) justified P/B with CAPM cost of equity: r = rf(4%) + beta*ERP(5%), beta = rolling-12mo vs SPY (PIT).
    stk_ret = px_usd.pct_change(); spy_ret = spy_m.pct_change()
    beta = pd.DataFrame(index=midx, columns=common, dtype=float)
    for t in common:
        beta[t] = stk_ret[t].rolling(12).cov(spy_ret) / spy_ret.rolling(12).var()
    beta = beta.clip(0.2, 3.0)
    R_CAPM = 0.04 + beta * 0.05
    g_capm = (eq / eq.shift(12) - 1).clip(-0.20, None)
    g_capm = g_capm.where(g_capm < R_CAPM - 0.01, R_CAPM - 0.01)
    just_capm = ((roe - g_capm) / (R_CAPM - g_capm)).where(lambda d: d > 0)
    pb_vs_capm = pb / just_capm
    # (B) rank-based residual (robust: ranks kill the OLS-outlier fragility that failed the plain residual's H1)
    # (C) multi-factor fair-value line: P/B ~ ROE + GP/A + rev_growth (winsorized OLS), residual = cheap vs quality
    resid_rk = pd.DataFrame(np.nan, index=midx, columns=common)
    resid_mf = pd.DataFrame(np.nan, index=midx, columns=common)
    for _d in midx:
        x = roe.loc[_d].astype(float); y = pb.loc[_d].astype(float)
        m = x.notna() & y.notna() & np.isfinite(x) & np.isfinite(y)
        if int(m.sum()) >= 20:
            xr = x[m].rank(pct=True); yr = y[m].rank(pct=True)
            if xr.std() > 1e-9:
                b, a = np.polyfit(xr.values, yr.values, 1)
                res = pd.Series(np.nan, index=common); res.loc[m[m].index] = (yr - (a + b * xr)).values
                resid_rk.loc[_d] = res.values
        Y = pb.loc[_d].astype(float)
        X = pd.DataFrame({"roe": roe.loc[_d], "gpa": gpa.loc[_d], "rev": rev_g.loc[_d]}).astype(float)
        mm = Y.notna() & np.isfinite(Y) & X.notna().all(axis=1) & np.isfinite(X).all(axis=1)
        if int(mm.sum()) >= 30:
            yv = Y[mm].clip(Y[mm].quantile(.01), Y[mm].quantile(.99))
            Xv = X[mm].copy()
            for c in Xv.columns:
                Xv[c] = Xv[c].clip(Xv[c].quantile(.01), Xv[c].quantile(.99))
            try:
                coef, *_ = np.linalg.lstsq(np.column_stack([np.ones(len(Xv)), Xv.values]), yv.values, rcond=None)
                pred = coef[0] + X[["roe", "gpa", "rev"]].fillna(0).values @ coef[1:]
                res2 = pd.Series(np.nan, index=common); res2[mm] = (Y - pred)[mm]
                resid_mf.loc[_d] = res2.values
            except Exception:
                pass

    # ── TWO-STAGE panels (2026-08-16, user: top-5 cheapest raw P/B per sector, then a SECONDARY signal picks 1) ──
    # stock momentum / acceleration (monthly, USD); A/D divergence already via accumulating(); P/E=pb_roe, ROE, GP/A, resid ready.
    smom6 = px_usd.pct_change(6)
    _s3 = px_usd.pct_change(3)
    saccel = _s3 - _s3.shift(3)

    def _rsi(c, n=10):
        d = c.diff()
        up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
        dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
        return 100 - 100 / (1 + up / dn.replace(0, np.nan))

    rsi_m = pd.DataFrame(np.nan, index=midx, columns=common)
    rsi14_m = pd.DataFrame(np.nan, index=midx, columns=common)   # RSI(14) for the RSI_SKIP band filter
    wha_m = pd.DataFrame(np.nan, index=midx, columns=common)     # weekly Heikin Ashi trend for the wha_skip filter
    rsi_bull_m = pd.DataFrame(False, index=midx, columns=common)
    freshcross_m = pd.DataFrame(False, index=midx, columns=common)
    for t in common:
        d = stock_daily.get(t)
        if d is None or "Close" not in d or len(d) < 40:
            continue
        r = _rsi(d["Close"], 10); s = r.rolling(10).mean()
        bull = r > s
        cross = bull & (~bull.shift(1, fill_value=False))    # RSI crossed above its SMA (dashboard's fresh signal)
        rsi_m[t] = r.pipe(_me).reindex(midx)
        rsi14_m[t] = _rsi(d["Close"], 14).pipe(_me).reindex(midx)
        if {"Open", "High", "Low"} <= set(d.columns):
            wha_m[t] = _eind.weekly_ha(d["Open"], d["High"], d["Low"], d["Close"], 4).pipe(_me).reindex(midx)
        rsi_bull_m[t] = bull.pipe(_me).reindex(midx).fillna(False).astype(bool)
        freshcross_m[t] = (cross.rolling(15).max() > 0).pipe(_me).reindex(midx).fillna(False).astype(bool)
    print("two-stage secondary-signal panels built", flush=True)
    # ── SORTINO-RSI entry panel (user's standalone 'sortinorsitechnique' ported as a flagship ENTRY tilt, 2026-09-23).
    # ADRIDEM Sortino = SMA(own_ret,WIN) / pop-stdev(min(own_ret,0),WIN), SMA-smoothed; Wilder RSI14 of the smoothed
    # Sortino. A fresh UP-cross of that RSI14 through its SMA14 while <GATE(50) ARMS the entry (persists until RSI14
    # hits 50 or crosses back below its SMA); fires GREEN when RSI(color) on CLOSE > GREEN(51) = "buy the dip in an
    # uptrend." Monthly panels at each rebalance date: sort_sig_m (armed & green now) + sort_depth_m (RSI14 at the
    # arming cross; lower = deeper dip, for the deepest-dip tiebreak). All rolling/backward -> PIT-safe.
    _SWIN = int(os.environ.get("SORT_WIN", 14)); _SSMO = int(os.environ.get("SORT_SMOOTH", 14))
    _SGATE = float(os.environ.get("SORT_GATE", 50)); _SGRN = float(os.environ.get("SORT_GREEN", 51))
    _SCLEN = int(os.environ.get("SORT_COLOR", 14))
    sort_sig_m = pd.DataFrame(False, index=midx, columns=common)
    sort_depth_m = pd.DataFrame(np.nan, index=midx, columns=common)
    for t in common:
        d = stock_daily.get(t)
        if d is None or "Close" not in d or len(d) < 60:
            continue
        c = d["Close"]; c = c[c > 0]
        if len(c) < 60:
            continue
        r = c.pct_change()
        srt = r.rolling(_SWIN).mean() / r.clip(upper=0.0).rolling(_SWIN).std(ddof=0).replace(0.0, np.nan)
        srt_s = srt.rolling(_SSMO, min_periods=_SSMO).mean().ffill().fillna(0.0)
        r14 = _rsi(srt_s, 14); sm = r14.rolling(14).mean()
        up = (r14.shift(1) <= sm.shift(1)) & (r14 > sm) & (r14 < _SGATE)      # fresh arming cross (<gate)
        disarm = (r14 >= _SGATE) | (r14 <= sm)
        idxn = pd.Series(np.arange(len(r14), dtype=float), index=r14.index)
        lc = idxn.where(up, -1.0).cummax(); ld = idxn.where(disarm, -1.0).cummax()   # last-arm vs last-disarm index (-1 = none yet)
        armed = (lc > ld) & (lc >= 0)
        sig = (armed & (_rsi(c, _SCLEN) > _SGRN)).fillna(False)
        depth = r14.where(up).ffill()                                         # RSI14 at the most-recent arming cross
        sort_sig_m[t] = sig.pipe(_me).reindex(midx).fillna(False).astype(bool)
        sort_depth_m[t] = depth.pipe(_me).reindex(midx)
    print(f"sortino-RSI entry panel: {int(sort_sig_m.any().sum())} names ever armed+green, "
          f"{100*float(sort_sig_m.to_numpy().mean()):.1f}% cell-firing", flush=True)
    # WEEKLY RS-30-cross recency (user 2026-09-21): weekly bars since the stock/sector-ETF RS RSI(14) last crossed UP
    # through 30 (from below). Lower = fresher entry. Feeds the 'rswk30' within-sector value entry-timing selector.
    rswk30_m = {}
    for t in common:
        _e2 = surv_sector.get(t) or delisted_sector.get(t)
        _ed2 = etf_daily.get(_e2); _sd2 = stock_daily.get(t)
        if _ed2 is None or _sd2 is None or "Close" not in _sd2:
            continue
        _sc2 = _sd2["Close"].dropna(); _sc2 = _sc2[_sc2 > 0]
        _ws = _sc2.resample("W-FRI").last(); _we = _ed2["Close"].resample("W-FRI").last()
        _ix2 = _ws.index.intersection(_we.index)
        _r2 = (_ws.reindex(_ix2) / _we.reindex(_ix2)).replace([np.inf, -np.inf], np.nan).dropna()
        if len(_r2) < 40:
            continue
        _rw = _rsi(_r2, 14); _cx = (_rw.shift(1) < 30) & (_rw >= 30)
        _num = pd.Series(range(len(_r2)), index=_r2.index, dtype=float)
        _since = _num - _num.where(_cx).ffill()          # weekly bars since last cross-up-30 (NaN before first)
        rswk30_m[t] = _since.reindex(midx, method="ffill")
    rswk30_m = pd.DataFrame(rswk30_m).reindex(index=midx, columns=common)
    print(f"weekly RS-30-cross recency panel: {int(rswk30_m.notna().any().sum())} names", flush=True)
    dvol, adl_m, dvol100, vol63_m, obv_m = {}, {}, {}, {}, {}
    for t in common:
        d = stock_daily.get(t)
        if d is None or "Volume" not in d or len(d) < 60:
            continue
        v = d["Volume"]
        _ddv = d["Close"] * v
        dvol[t] = _ddv.rolling(20).mean().pipe(_me).reindex(midx)
        dvol100[t] = _ddv.rolling(100).mean().pipe(_me).reindex(midx)   # longer baseline for vol-trend
        if {"High", "Low", "Close"}.issubset(d.columns):
            rng = (d["High"] - d["Low"]).replace(0, np.nan)
            mfm = ((d["Close"] - d["Low"]) - (d["High"] - d["Close"])) / rng
            adl_m[t] = (mfm.fillna(0) * v).cumsum().pipe(_me).reindex(midx)
        vol63_m[t] = v.rolling(63, min_periods=40).mean().pipe(_me).reindex(midx)
        obv_m[t] = (np.sign(d["Close"].diff()).fillna(0) * v).cumsum().pipe(_me).reindex(midx)
    dvol = pd.DataFrame(dvol).reindex(index=midx, columns=common)
    dvol_usd = dvol * ret_factor                   # $5M liquidity floor must be in USD (KRW 5M is ~$3.6k, not $5M)
    # VOLUME-TREND panel (PIT): 20d dollar-vol / 100d dollar-vol. >1 = volume BUILDING (accumulation/interest),
    # <1 = volume DRYING UP (neglect). Tested as an entry tilt among the cheapest cohort (VOL_LAB). Currency
    # cancels (ratio of two dollar-vols), so no FX needed. Both windows end at `date` -> no look-ahead.
    dvol100_df = pd.DataFrame(dvol100).reindex(index=midx, columns=common)
    vol_trend_m = (dvol / dvol100_df).replace([np.inf, -np.inf], np.nan)
    adl = pd.DataFrame(adl_m).reindex(index=midx, columns=common)
    ad_slope3 = adl - adl.shift(3); px_ret3 = px.pct_change(3)
    # ad_skip panels: line change scaled by 63d avg share volume x sessions (-1..1), PIT at month-end
    _v63 = pd.DataFrame(vol63_m).reindex(index=midx, columns=common)
    _obv = pd.DataFrame(obv_m).reindex(index=midx, columns=common)
    AD_SKIP = {"ad3": ad_slope3 / (_v63 * 63), "ad1": (adl - adl.shift(1)) / (_v63 * 21),
               "obv3": (_obv - _obv.shift(3)) / (_v63 * 63)}
    rsi_slope3 = rsi10_m - rsi10_m.shift(3)   # 3mo change in monthly RSI(10) -> RSI divergence (rsi up while price down)

    # sector -> candidate tickers (survivors always; delisted optionally)
    # SLEEVE_ADD=<json {etf: [tickers]}> A/B: extra candidates for stock-less sleeves (UNG, INDA); a name may sit in two sleeves
    _sleeve_add = json.load(open(os.environ["SLEEVE_ADD"])) if os.environ.get("SLEEVE_ADD") else {}

    def sector_cands(etf, include_delisted):
        out = [t for t, e in surv_sector.items() if e == etf and t in common]
        out += [t for t in _sleeve_add.get(etf, []) if t in common and t not in out]
        if include_delisted:
            out += [t for t, e in delisted_sector.items() if e == etf and t in common]
        return out

    def accumulating(name, date):
        a, p = ad_slope3.loc[date].get(name), px_ret3.loc[date].get(name)
        return pd.notna(a) and pd.notna(p) and a > 0 and p < 0

    from collections import Counter

    def pick5(pool5, date, method):
        """STAGE 2: given the 5 cheapest raw-P/B names in a sector (pool5, cheapest first), pick ONE by a
        secondary signal. Every method falls back to pool5[0] (=the flagship cheapest-P/B pick) when its signal
        is unavailable, so the control 'cheapest_pb' reproduces the flagship exactly."""
        if not pool5:
            return None
        if method == "cheapest_pb" or len(pool5) == 1:
            return pool5[0]
        def _min(panel):
            q = [(h, panel.loc[date, h]) for h in pool5 if pd.notna(panel.loc[date, h])]
            return min(q, key=lambda x: x[1])[0] if q else pool5[0]
        def _max(panel):
            q = [(h, panel.loc[date, h]) for h in pool5 if pd.notna(panel.loc[date, h])]
            return max(q, key=lambda x: x[1])[0] if q else pool5[0]
        if method == "pe":         return _min(pb_roe)      # cheapest P/E (=P/B÷ROE) among the 5
        if method == "roe":        return _max(roe)         # highest quality
        if method == "gpa":        return _max(gpa)         # highest gross-profitability
        if method == "resid":      return _min(resid)       # furthest below P/B~ROE line
        if method == "rsi_os":     return _min(rsi_m)       # most oversold (buy the dip — memory: helps)
        if method == "accel_fade": return _min(saccel)      # buy the fading laggard (stock accel: FADE it)
        if method == "accel_ride": return _max(saccel)      # buy the accelerating one (expect: hurts)
        if method == "mom6_hi":    return _max(smom6)        # buy strength (expect: hurts)
        if method == "mom6_lo":    return _min(smom6)        # buy the most-beaten (deep weakness)
        if method == "rsi_cross":                            # first (cheapest) with a fresh RSI>SMA cross
            q = [h for h in pool5 if bool(freshcross_m.loc[date, h])]
            return q[0] if q else pool5[0]
        if method == "rsi_bull":                             # first (cheapest) in RSI>SMA uptrend
            q = [h for h in pool5 if bool(rsi_bull_m.loc[date, h])]
            return q[0] if q else pool5[0]
        if method == "ad_div":                               # first (cheapest) accumulating into weakness
            q = [h for h in pool5 if accumulating(h, date)]
            return q[0] if q else pool5[0]
        if method == "upside":       # highest analyst implied-upside among the 5 cheapest-P/B (covered names)
            return _max(upside_m)
        if method == "upside_lo":    # control: LOWEST analyst upside (should underperform if signal is real)
            return _min(upside_m)
        if method == "upside_gate":  # first (cheapest-P/B) name with >20% analyst upside; else cheapest-P/B
            q = [h for h in pool5 if pd.notna(upside_m.loc[date, h]) and upside_m.loc[date, h] > 0.20]
            return q[0] if q else pool5[0]
        return pool5[0]

    def run(include_delisted, small_only, min_price=MIN_PRICE, country_ok=None, proxy_etf=False, value_key="pb",
            top5=None, capaware=None, trace=None, ban_first_loss=False, pb_ceiling=None, drop_sectors=None,
            exclude_tickers=None, start_date=None, end_date=None, warmup=9, sector_rule=None, quality_gate=None, qg_cut=None, qsize=None, placebo_seed=None,
            include_months=None, spy200=None, bear_gate=None, hedge=None, growth_etfs=None, adaptive_growth=False,
            growth_fallback=False, top_n=None, size_mode="conv", cost_bps=0.0, lev=1.0, largecap_mode=None,
            defensive_riskoff=None, largecap_keep=None, sector_playbook=False, regime_switch=None,
            regime_lookback=6, regime_signal="vs", regime_hyst=0, no_cash=False, book="value",
            conv=None, conc_regime=None, entry=None, entry_k=5, flow_gate=False, live=False, conv_signal="ad",
            wait_entry=None, small_max=None, lev_regime=None, small_min=0.0, min_dvol=None, rebal=1,
            exclude_si_pct=None, sel_regime=None, rank_panel=None, lc_fill_below=None, thin_fill=None, max_dil=None, profitable=False, rsi_band=None, wha_skip=False, ad_skip=None):
        rets, spies, dl_picks, mrets = [], [], 0, []
        _step = int(rebal) if rebal else 1                 # rebalance cadence in months (1=monthly, 3=quarterly)
        _min_dvol = float(min_dvol) if min_dvol is not None else MIN_DVOL   # $/day liquidity floor (executability)
        _rng = np.random.default_rng(placebo_seed)
        _conv = float(conv) if conv is not None else CONV   # A/D-divergence conviction weight (default div_2x)
        _small_max = float(small_max) if small_max is not None else SMALL   # small-cap size ceiling
        _small_min = float(small_min)                                       # size FLOOR (drop the tiniest names)
        _si_cols = set(si_pct_m.columns) if exclude_si_pct is not None else set()   # SI-EXCLUSION overlay universe
        def _entry_pick(cands):
            """Flagship default pick = cheapest (drift-)P/B, with optional ENTRY-TIMING on the stock's own RSI(10).
            entry=None reproduces the flagship exactly. Modes gate/reorder the `entry_k` cheapest names."""
            if not cands:
                return None
            # POOL RANKING: default cheapest-drift-P/B (flagship). rank_panel (e.g. PEG3) swaps the value metric
            # that ORDERS the pool the entry tilt then times among; names missing that metric fall back to P/B
            # ordering so exposure is never lost (PEG-gate + tl_rsi entry = fair A/B vs the deployed flagship).
            if rank_panel is None:
                _K = sorted(cands, key=lambda h: pb.loc[date, h])
            else:
                _rv = [h for h in cands if pd.notna(rank_panel.loc[date, h])]
                _K = (sorted(_rv, key=lambda h: float(rank_panel.loc[date, h])) if _rv
                      else sorted(cands, key=lambda h: pb.loc[date, h]))
            # ── ADDITIVE analyst overlays (ANALYST_OVERLAY_LAB): layered ON TOP of the deployed pick, they
            # only reshape the candidate pool, never replace the drift-P/B + entry logic. PIT-safe. ──
            _ov = os.environ.get("ANALYST_OVERLAY")
            if _ov:
                if "vetoabove" in _ov:     # drop names trading AT/ABOVE analyst target (upside<=0) — the robust
                    _f = [h for h in _K if not (h in upside_m.columns and pd.notna(upside_m.loc[date, h])  # short-side
                                                and float(upside_m.loc[date, h]) <= 0.0)]                  # signal
                    if _f:
                        _K = _f
                elif "veto" in _ov:        # drop names that were NET-DOWNGRADED in the trailing 90d
                    _f = [h for h in _K if not (h in net_upg_m.columns and pd.notna(net_upg_m.loc[date, h])
                                                and float(net_upg_m.loc[date, h]) < 0)]
                    if _f:
                        _K = _f
                if "tiebreak" in _ov and _K:   # among ~tied-cheapest P/B (within 10% of the min), prefer higher upside
                    _pbmin = pb.loc[date, _K[0]]
                    if pd.notna(_pbmin) and _pbmin > 0:
                        _tied = [h for h in _K if pd.notna(pb.loc[date, h]) and pb.loc[date, h] <= _pbmin * 1.10]
                        _tied.sort(key=lambda h: (float(upside_m.loc[date, h]) if h in upside_m.columns
                                                  and pd.notna(upside_m.loc[date, h]) else -9.0), reverse=True)
                        _K = _tied + [h for h in _K if h not in _tied]
            if entry is None:
                return _K[0]
            _K = _K[:entry_k]                                    # time the entry among the K cheapest
            def _r(h):
                v = rsi10_m.loc[date, h] if h in rsi10_m.columns else np.nan
                return float(v) if pd.notna(v) else np.nan
            if entry == "oversold_pref":                         # most oversold among the K cheapest
                q = [h for h in _K if not np.isnan(_r(h))]
                return min(q, key=_r) if q else _K[0]
            if entry == "oversold_gate":                         # cheapest with RSI<45 (else cheapest)
                q = [h for h in _K if not np.isnan(_r(h)) and _r(h) < 45]
                return q[0] if q else _K[0]
            if entry == "dip":                                   # pulled-back-not-crashed (40<=RSI<=55)
                q = [h for h in _K if not np.isnan(_r(h)) and 40 <= _r(h) <= 55]
                return q[0] if q else _K[0]
            if entry == "strength":                              # ANTI-signal control: prefer HIGH RSI (buy strength)
                q = [h for h in _K if not np.isnan(_r(h))]
                return max(q, key=_r) if q else _K[0]
            if entry == "second":  return _K[1] if len(_K) > 1 else _K[0]   # 2nd-cheapest (for the top-2 breadth blend)
            if entry == "third":   return _K[2] if len(_K) > 2 else _K[-1]  # 3rd-cheapest (top-3 breadth)
            def _pick_by(panel, hi=True, gate=None):
                q = [h for h in _K if h in panel.columns and pd.notna(panel.loc[date, h])]
                if gate is not None:
                    q = [h for h in q if gate(float(panel.loc[date, h]))]
                if not q:
                    return _K[0]
                return (max if hi else min)(q, key=lambda h: float(panel.loc[date, h]))
            if entry == "vol_up":       return _pick_by(vol_trend_m, hi=True)   # BUILDING volume among the cheapest (20d/100d $vol highest)
            if entry == "vol_down":     return _pick_by(vol_trend_m, hi=False)  # contrarian control: driest volume
            if entry == "hivol":        return _pick_by(stock_vol, hi=True)     # VOL TILT: most VOLATILE among the K cheapest (torque; high trailing rvol -> higher fwd return, beta-clean)
            if entry == "lovol":        return _pick_by(stock_vol, hi=False)    # control: least volatile of the K cheapest
            if entry == "vol_dry_avoid":                                        # cheapest, but skip DRYING-volume names (<0.9)
                q = [h for h in _K if h in vol_trend_m.columns and pd.notna(vol_trend_m.loc[date, h])
                     and float(vol_trend_m.loc[date, h]) >= 0.9]
                return q[0] if q else _K[0]
            if entry == "vol_surge":                                            # cheapest among clear volume SURGES (>1.3)
                q = [h for h in _K if h in vol_trend_m.columns and pd.notna(vol_trend_m.loc[date, h])
                     and float(vol_trend_m.loc[date, h]) >= 1.3]
                return q[0] if q else _K[0]
            if entry == "upgraded":     return _pick_by(net_upg_m, hi=True)     # most net analyst upgrades (90d)
            if entry == "no_downgrade": return _pick_by(net_upg_m, hi=True, gate=lambda v: v >= 0)  # avoid net-downgraded
            if entry == "insider":      return _pick_by(insider_m, hi=True)     # most insider open-market buying (90d)
            if entry == "sec13d":       return _pick_by(sec13d_m, hi=True)      # activist 13D stake filed (catalyst)
            if entry == "opt_pc":       return _pick_by(opt_pc_m, hi=False)     # low put/call OI ratio (bullish posn)
            if entry == "opt_gex":      return _pick_by(opt_gex_m, hi=True)     # high dealer GEX (long gamma = stable)
            if entry == "opt_skew_lo":  return _pick_by(opt_skew_m, hi=False)   # low put-call IV skew (less downside fear)
            if entry == "opt_skew_hi":  return _pick_by(opt_skew_m, hi=True)    # high skew (contrarian: fear = opportunity)
            if entry == "earn_beat":    return _pick_by(earn_beat_m, hi=True)   # PEAD: recent positive EPS surprise
            if entry == "congress":     return _pick_by(congress_m, hi=True)    # net legislator buying
            if entry == "insider_net":  return _pick_by(insider_net_m, hi=True) # net insider $ (buy - sell)
            if entry == "avoid_insider_sell":                                   # skip names with NET insider selling
                q = [h for h in _K if h in insider_net_m.columns and pd.notna(insider_net_m.loc[date, h])
                     and float(insider_net_m.loc[date, h]) < 0]
                _ok = [h for h in _K if h not in q]
                return _ok[0] if _ok else _K[0]
            if entry == "earn_avoid":                                          # skip names reporting within next 30d
                q = [h for h in _K if h in earn_soon_m.columns and pd.notna(earn_soon_m.loc[date, h])
                     and float(earn_soon_m.loc[date, h]) > 0]
                _ok = [h for h in _K if h not in q]
                return _ok[0] if _ok else _K[0]
            if entry == "sortino_rsi":   # SortinoRSI dip-in-uptrend among the K cheapest: prefer armed+green names,
                # DEEPEST Sortino-RSI dip (lowest RSI14-at-cross) first; else fall back to cheapest-P/B (flagship).
                q = [h for h in _K if h in sort_sig_m.columns and bool(sort_sig_m.loc[date, h])]
                if q:
                    return min(q, key=lambda h: (float(sort_depth_m.loc[date, h])
                                                 if pd.notna(sort_depth_m.loc[date, h]) else 99.0))
                return _K[0]
            if entry == "sortino_gate":  # CHEAPEST-P/B name that is armed+green (else cheapest) — value-first, dip-timed
                q = [h for h in _K if h in sort_sig_m.columns and bool(sort_sig_m.loc[date, h])]
                return q[0] if q else _K[0]
            if entry == "nearlow":      return _pick_by(near_low_m, hi=False)   # closest to 52-week low (deep value)
            if entry == "newhigh":      return _pick_by(near_low_m, hi=True)    # breakout: furthest above 52w low
            if entry == "squeeze":      return _pick_by(squeeze_m, hi=False)    # tightest coil (wedge/triangle proxy)
            if entry == "tl_support" or (isinstance(entry, str) and entry.startswith("tl_support_")):
                # UPTREND (slope>0) pulled back BELOW its trendline (buy the support test). Suffix = fit lookback.
                _rm, _sm = _TL[int(entry.rsplit("_", 1)[1])] if entry.startswith("tl_support_") else (tl_resid_m, tl_slope_m)
                q = [h for h in _K if h in _sm.columns and pd.notna(_sm.loc[date, h])
                     and float(_sm.loc[date, h]) > 0 and pd.notna(_rm.loc[date, h])]
                return min(q, key=lambda h: float(_rm.loc[date, h])) if q else _K[0]
            if entry == "tl_rsi":   # FLAGSHIP TILT: tl_support (L9) ONLY when SPY RSI>=gate (healthy/uptrend market),
                _rv = spy_rsi_m.get(date)                       # else plain cheapest. Best Sharpe + threshold-robust.
                if pd.isna(_rv) or float(_rv) < TL_RSI_GATE:
                    return _K[0]
                q = [h for h in _K if h in tl_slope_m.columns and pd.notna(tl_slope_m.loc[date, h])
                     and float(tl_slope_m.loc[date, h]) > 0 and pd.notna(tl_resid_m.loc[date, h])]
                return min(q, key=lambda h: float(tl_resid_m.loc[date, h])) if q else _K[0]
            def _tlpick(pool):   # tl_support applied to an arbitrary candidate subset
                q = [h for h in pool if h in tl_slope_m.columns and pd.notna(tl_slope_m.loc[date, h])
                     and float(tl_slope_m.loc[date, h]) > 0 and pd.notna(tl_resid_m.loc[date, h])]
                return min(q, key=lambda h: float(tl_resid_m.loc[date, h])) if q else pool[0]
            if entry == "tl_nodown":     # COMBINED: tl_support, but only among names NOT recently net-downgraded
                pool = [h for h in _K if h not in net_upg_m.columns or pd.isna(net_upg_m.loc[date, h])
                        or float(net_upg_m.loc[date, h]) >= 0] or _K
                return _tlpick(pool)
            if entry == "rsi_div":       # RSI bullish divergence: RSI rising (3mo) while price falling -> strongest
                q = [h for h in _K if h in rsi_slope3.columns and pd.notna(rsi_slope3.loc[date, h])
                     and float(rsi_slope3.loc[date, h]) > 0 and pd.notna(px_ret3.loc[date, h]) and float(px_ret3.loc[date, h]) < 0]
                return max(q, key=lambda h: float(rsi_slope3.loc[date, h])) if q else _K[0]
            if entry == "tl_rsidiv":     # tl_support among RSI-divergence names (stack)
                pool = [h for h in _K if h in rsi_slope3.columns and pd.notna(rsi_slope3.loc[date, h])
                        and float(rsi_slope3.loc[date, h]) > 0 and pd.notna(px_ret3.loc[date, h]) and float(px_ret3.loc[date, h]) < 0] or _K
                return _tlpick(pool)
            if entry == "improving":     # cheapest among IMPROVING-ROE names (droe_ttm>0), else cheapest
                q = [h for h in _K if h in droe_ttm.columns and pd.notna(droe_ttm.loc[date, h])
                     and float(droe_ttm.loc[date, h]) > 0]
                return q[0] if q else _K[0]
            if entry == "tl_improving":  # tl_support among improving-ROE names
                pool = [h for h in _K if h in droe_ttm.columns and pd.notna(droe_ttm.loc[date, h])
                        and float(droe_ttm.loc[date, h]) > 0] or _K
                return _tlpick(pool)
            if entry == "tl_break":     # pushing ABOVE the (resistance) trendline in an uptrend (breakout)
                q = [h for h in _K if h in tl_slope_m.columns and pd.notna(tl_slope_m.loc[date, h])
                     and float(tl_slope_m.loc[date, h]) > 0 and pd.notna(tl_resid_m.loc[date, h])]
                return max(q, key=lambda h: float(tl_resid_m.loc[date, h])) if q else _K[0]
            if entry == "dbot":         # double-bottom setup among the cheapest (strongest confirmed bounce)
                return _pick_by(dbot_m, hi=True)
            if entry == "pick2":  return _K[1] if len(_K) > 1 else _K[0]        # PLACEBO: 2nd cheapest (no signal)
            if entry == "pick3":  return _K[2] if len(_K) > 2 else _K[-1]       # PLACEBO: 3rd cheapest (no signal)
            if entry == "pick_rot":                                            # PLACEBO: deterministic rotation thru top-5
                return _K[(date.year * 12 + date.month) % len(_K)]
            if isinstance(entry, str) and entry.startswith("tl_crash"):   # tl_support ONLY in a SPY drawdown regime
                _parts = entry.split("_")                                  # (crash-rebound specialist); else cheapest
                _thr = -(float(_parts[2]) / 100) if len(_parts) >= 3 else -0.15
                _dd = spy_dd.loc[date] if date in spy_dd.index else np.nan
                if pd.notna(_dd) and float(_dd) < _thr:
                    q = [h for h in _K if h in tl_slope_m.columns and pd.notna(tl_slope_m.loc[date, h])
                         and float(tl_slope_m.loc[date, h]) > 0 and pd.notna(tl_resid_m.loc[date, h])]
                    return min(q, key=lambda h: float(tl_resid_m.loc[date, h])) if q else _K[0]
                return _K[0]
            if isinstance(entry, str) and entry.startswith("tl_recov"):   # tl_support through a post-drawdown RECOVERY
                _parts = entry.split("_")                                  # window (SPY dipped < -N% within trailing M mo)
                _thr = -(float(_parts[2]) / 100) if len(_parts) >= 3 else -0.15
                _M = int(_parts[3]) if len(_parts) >= 4 else 6
                _win = spy_dd.loc[:date].iloc[-_M:]
                if len(_win) and float(_win.min()) < _thr:
                    q = [h for h in _K if h in tl_slope_m.columns and pd.notna(tl_slope_m.loc[date, h])
                         and float(tl_slope_m.loc[date, h]) > 0 and pd.notna(tl_resid_m.loc[date, h])]
                    return min(q, key=lambda h: float(tl_resid_m.loc[date, h])) if q else _K[0]
                return _K[0]
            if isinstance(entry, str) and entry.startswith("tltf:"):   # daily/weekly trendline support (tltf:W:26)
                _, _rl, _Ls = entry.split(":"); _rm, _sm = _TLTF[(_rl, int(_Ls))]
                q = [h for h in _K if h in _sm.columns and pd.notna(_sm.loc[date, h])
                     and float(_sm.loc[date, h]) > 0 and pd.notna(_rm.loc[date, h])]
                return min(q, key=lambda h: float(_rm.loc[date, h])) if q else _K[0]
            if entry == "tl_mtf":   # MULTI-TF: monthly trendline UP (higher-TF direction) + deepest WEEKLY-39 dip (lower-TF entry)
                _wr, _ws = _TLTF.get(("W", 39), (None, None))
                q = [h for h in _K if h in tl_slope_m.columns and pd.notna(tl_slope_m.loc[date, h])
                     and float(tl_slope_m.loc[date, h]) > 0]                     # monthly uptrend confirmed
                if _wr is not None:
                    qq = [h for h in q if h in _wr.columns and pd.notna(_wr.loc[date, h])]
                    if qq:
                        return min(qq, key=lambda h: float(_wr.loc[date, h]))    # most below its weekly trendline
                return q[0] if q else _K[0]
            if entry == "tl_mtf_agree":   # MULTI-TF: monthly AND weekly-39 slope>0 (both TFs agree), then monthly dip
                _wr, _ws = _TLTF.get(("W", 39), (None, None))
                q = [h for h in _K if h in tl_slope_m.columns and pd.notna(tl_slope_m.loc[date, h])
                     and float(tl_slope_m.loc[date, h]) > 0 and pd.notna(tl_resid_m.loc[date, h])]
                if _ws is not None:
                    q = [h for h in q if h in _ws.columns and pd.notna(_ws.loc[date, h]) and float(_ws.loc[date, h]) > 0]
                return min(q, key=lambda h: float(tl_resid_m.loc[date, h])) if q else _K[0]
            if entry == "candle_d":     return _pick_by(candle_bull_m, hi=True)   # daily bullish (old: hammer+engulf, 5d)
            _CANDLE = {"cd": (cd_bull, cd_bear, cd_doji), "cw": (cw_bull, cw_bear, cw_doji), "cm": (cm_bull, cm_bear, cm_doji)}
            if isinstance(entry, str) and ("_" in entry) and (entry[:2] in _CANDLE):
                _bp, _br, _dj = _CANDLE[entry[:2]]; _kind = entry.split("_", 1)[1]
                if _kind == "bull":     return _pick_by(_bp, hi=True)            # prefer bullish full-set candle
                if _kind == "doji":     return _pick_by(_dj, hi=True)            # prefer doji (indecision/reversal)
                if _kind == "avoidbear":                                        # skip bearish full-set candle
                    q = [h for h in _K if h in _br.columns and pd.notna(_br.loc[date, h]) and _br.loc[date, h] == 0]
                    return q[0] if q else _K[0]
            return _K[0]
        prev_held = set()          # last month's basket, for turnover-based transaction costs
        _base_lcm = largecap_mode  # base large-cap policy; regime_switch overrides it per-month
        _base_vk = value_key       # base value metric; sel_regime may swap it per-month (regime-conditional SELECTION)
        _base_conv = _conv         # base A/D conviction weight; sel_regime may crank it per-month
        # resolve the regime signal ONCE (which detector + hysteresis) for this run
        if regime_switch:
            _fw = regime_lookback if regime_lookback in regime_fav_by_w else 6
            if regime_signal == "multi":
                _rsig = multi_fav
            elif regime_signal == "macro":           # net-liquidity + M2 + yield-curve majority
                _rsig = macro_fav
            elif regime_signal == "multi+macro":     # aggressive if EITHER price- OR liquidity-regime is risk-on
                _rsig = multi_macro_or
            elif regime_signal == "multi&macro":     # aggressive only when BOTH price- AND liquidity-regime agree
                _rsig = multi_macro_and
            elif regime_signal == "six":             # 6-signal majority (value/small/commodity + netliq/M2/curve)
                _rsig = six_fav
            elif regime_signal == "compo":
                _rsig = compo_fav
            elif regime_signal == "compo+vs":       # favorable only if BOTH composition and value/small agree
                _rsig = (compo_fav.astype(bool) & regime_fav_by_w[_fw].astype(bool))
            elif regime_signal == "both":
                _rsig = regime_favboth_by_w[_fw]
            else:                                    # "vs" — value OR small leads (default)
                _rsig = regime_fav_by_w[_fw]
            _rsig = _hysteresis(_rsig, regime_hyst)
        proxy_hold = Counter()          # etf -> # months held as a no-value-stock proxy (the live fallback)
        proxy_contrib = 0.0             # sum of proxy monthly contributions to the basket (weighted)
        mega_picks = 0                  # picks with >$50B USD mktcap (does premium-normalization let mega-caps in?)
        traded = set(); banned = set()  # ban_first_loss: names whose FIRST-ever trade lost -> never buy again
        _sd = pd.Timestamp(start_date) if start_date else None
        _ed = pd.Timestamp(end_date) if end_date else None
        _i0 = max(6, warmup)
        for i in range(_i0, len(midx) - (0 if live else _step + _partial)):
            if ((i - _i0) % _step) != 0:
                continue                # REBAL cadence: only re-select on rebalance-boundary months (hold between)
            date = midx[i]; ndate = midx[i + _step] if (i + _step) < len(midx) else None   # ndate None = LIVE pick month
            if (_sd is not None and date < _sd) or (_ed is not None and date > _ed):
                continue                # window restriction (apples-to-apples sub-period walk-forward)
            if include_months is not None and date not in include_months:
                continue                # regime-conditional: only accumulate months in this regime
            if ndate is not None:
                sp = spy_m.iloc[i + _step] / spy_m.iloc[i] - 1
                if not np.isfinite(sp):
                    continue
            else:
                sp = np.nan             # LIVE: no forward month yet -> select only, no return
            a = accel.loc[date]; m6 = mom6.loc[date]; m3 = mom3.loc[date]
            if drop_sectors:
                for e in drop_sectors:
                    if e in a.index:
                        a = a.drop(e); m6 = m6.drop(e, errors="ignore"); m3 = m3.drop(e, errors="ignore")
            # DEACTIVATED sleeves: note any that would have ranked in the top-N (for the blotter), then drop
            # them from the pickable ranking so they never take a slot (results identical to fully-removed).
            _deact_show = []
            if DEACT_TK:
                _aa = a.dropna().sort_values(ascending=False)
                for e in DEACT_TK:
                    if e in _aa.index:
                        rk = _aa.index.get_loc(e) + 1
                        if rk <= TOP_N:                 # would have been in the pickable top-N -> surface it
                            _deact_show.append((e, float(a[e]), int(rk)))
                _dcols = [e for e in DEACT_TK if e in a.index]
                a = a.drop(_dcols, errors="ignore")
                m6 = m6.drop([e for e in _dcols if e in m6.index], errors="ignore")
                m3 = m3.drop([e for e in _dcols if e in m3.index], errors="ignore")
            # SECTOR-STATE scenarios (2-D: momentum LEVEL × ACCELERATION). Default 'accel' = current flagship.
            _sr = sector_rule
            _tn = top_n or TOP_N                       # concentration: override the number of sectors held
            if conc_regime is not None and regime_switch:   # REGIME-SCALED concentration: concentrate harder
                _ron = bool(_rsig.get(date, True))          # (fewer sectors) when our own factor leads, wider else
                _tn = conc_regime[0] if _ron else conc_regime[1]
            if _sr == "accel" or _sr is None:          # top-N by acceleration (CURRENT)
                top = a.dropna().sort_values(ascending=False).head(_tn).index
            elif _sr == "weak":                        # BOTTOM-N by acceleration (WEAKEST sectors) — short-leg selector
                top = a.dropna().sort_values(ascending=True).head(_tn).index
            elif _sr == "mom6":                        # top-N by 6mo momentum LEVEL (trend-following)
                top = m6.dropna().sort_values(ascending=False).head(_tn).index
            elif _sr == "up_and_accel":                # up AND accelerating (mom>0 & accel>0), by accel
                top = a[(m6 > 0) & (a > 0)].dropna().sort_values(ascending=False).head(_tn).index
            elif _sr == "up_decel":                    # UP but DECELERATING (mom>0 & accel<0), by momentum
                top = m6[(m6 > 0) & (a < 0)].dropna().sort_values(ascending=False).head(_tn).index
            elif _sr == "up_any":                      # anything still UP (mom>0), by momentum (ignore accel)
                top = m6[m6 > 0].dropna().sort_values(ascending=False).head(_tn).index
            elif _sr == "down_turning":                # DOWN but turning up (mom<0 & accel>0), by accel — early reversal
                top = a[(m6 < 0) & (a > 0)].dropna().sort_values(ascending=False).head(_tn).index
            elif _sr == "accel_pos":                   # accel>0 filter then by accel (drops decel Q even if top-N)
                top = a[a > 0].dropna().sort_values(ascending=False).head(_tn).index
            elif _sr == "mom_x_accel":                 # rank blend: momentum-rank + accel-rank
                mr = m6.rank(pct=True); ar = a.rank(pct=True)
                top = (mr + ar).dropna().sort_values(ascending=False).head(_tn).index
            elif _sr == "accel_inflect":               # CAPTURE SOONER: rank by CHANGE in accel (accel rising =
                da = (accel.loc[date] - accel.iloc[i - 1]) if i >= 1 else a   # sector just STARTING to accelerate)
                top = da.reindex(a.dropna().index).dropna().sort_values(ascending=False).head(_tn).index
            elif _sr == "early":                       # CAPTURE SOONER: accelerating (accel>0) but price hasn't run
                _c = a[(a > 0)].dropna()               # yet (mom6 below median) — catch the turn, not the top
                if len(_c):
                    _med = m6.reindex(_c.index).median()
                    _e = _c[m6.reindex(_c.index) <= _med]
                    top = (_e if len(_e) >= _tn else _c).sort_values(ascending=False).head(_tn).index
                else:
                    top = a.dropna().sort_values(ascending=False).head(_tn).index
            elif _sr == "accel_cap":                   # CAPTURE SOONER: accel>0 but DROP the extreme blow-offs
                _c = a[a > 0].dropna().sort_values(ascending=False)          # (top over-extended already ran)
                _c = _c.iloc[2:] if len(_c) > _tn + 2 else _c              # skip the 2 most-extended sleeves
                top = _c.head(_tn).index
            elif _sr == "lookahead":                   # ⚠️ LOOK-AHEAD UPPER BOUND (backtest-only kill-switch): pick
                _na = accel.iloc[i + 1] if i + 1 < len(accel) else a        # NEXT month's top-accel sectors (perfect
                top = _na.reindex(a.dropna().index).dropna().sort_values(ascending=False).head(_tn).index  # foresight)
            else:
                top = a.dropna().sort_values(ascending=False).head(_tn).index
            if flow_gate and not sector_flow_m.empty:      # ETF FUND-FLOW confirm: from the accel ranking, keep only
                _pos = [e for e in a.dropna().sort_values(ascending=False).index   # sectors with money flowing IN
                        if e in sector_flow_m.columns and pd.notna(sector_flow_m.loc[date, e])
                        and float(sector_flow_m.loc[date, e]) > 0]
                if len(_pos) >= _tn:
                    top = pd.Index(_pos[:_tn])

            # REGIME SWITCH (user): use the rotation system's own value/small-cap-leadership signal to pick the
            # config — AGGRESSIVE (skip large-cap-only, pure small-cap) when our regime is favorable; CORE (keep
            # large-cap) when mega-cap growth leads (2017/2018/2023). largecap_mode is set per-month here.
            largecap_mode = _base_lcm
            if regime_switch:
                largecap_mode = "skip" if bool(_rsig.get(date, True)) else None

            # REGIME-CONDITIONAL SELECTION (user alpha #3): switch the SELECTION rule itself — not just exposure —
            # on the same PIT leadership signal. When OUR factor leads (_ron), press the edge (deep value / higher
            # A/D conviction); when mega-cap growth leads (hostile), tilt to QUALITY (cheapest PROFITABLE P/B) to
            # dodge value traps. _rsig is prior-price + 1mo-lagged-FRED (no look-ahead). Off (None) = flagship exact.
            value_key = _base_vk; _conv = _base_conv
            if sel_regime is not None and regime_switch:
                _ron = bool(_rsig.get(date, True))
                if sel_regime == "quality_off":            # hostile regime -> cheapest PROFITABLE P/B
                    value_key = _base_vk if _ron else "pb_prof"
                elif sel_regime == "quality_on":           # inverse A/B: quality when WE lead
                    value_key = "pb_prof" if _ron else _base_vk
                elif sel_regime == "conv_on":              # lead -> crank div-conviction 4->6
                    _conv = (_base_conv * 1.5) if _ron else _base_conv
                elif sel_regime == "conv_off":             # inverse A/B
                    _conv = (_base_conv * 1.5) if not _ron else _base_conv

            # DEFENSIVE ROTATION in risk-off (user): when SPY < 200d MA, don't de-risk to cash — ROTATE into
            # defensive sleeves (Gold miners / Consumer Staples / Utilities / Healthcare) and buy the cheap value
            # name in each. Stays invested, flees to safety, captures flight-to-quality. Only replaces `top`.
            if defensive_riskoff and not bool(bull_200.get(date, True)):
                _def = defensive_riskoff if isinstance(defensive_riskoff, (list, set, tuple)) else \
                    ["GLD", "XLP", "XLU", "XLV", "SCHD"]
                _dtop = [e for e in _def if e in accel.columns]
                if _dtop:
                    top = pd.Index(_dtop)

            def pbceil_ok(h):
                """P/B ceiling gate. pb_ceiling may be None (off), a flat float, or a cap-tiered dict with keys
                'micro' (<$500M), 'small' (<$2B), 'large' (>=$2B) and optional 'default'."""
                if pb_ceiling is None:
                    return True
                v = pb.loc[date, h]
                if not pd.notna(v):
                    return True
                if isinstance(pb_ceiling, dict):
                    mc = mktcap_usd.loc[date, h]
                    key = ("large" if (pd.notna(mc) and mc >= 2e9) else
                           "micro" if (pd.notna(mc) and mc < 5e8) else "small")
                    cap = pb_ceiling.get(key, pb_ceiling.get("default"))
                    return cap is None or v <= cap
                return v <= pb_ceiling

            held = set(); wsum = rr = 0.0
            _lc_deferred = []      # (etf, cheap-large-cap candidates) from skipped large-cap-only sectors, for conditional fill
            tr = None
            if trace is not None:
                def _fwd(e):     # the sleeve ETF's OWN return over the hold month (buy date -> sell date)
                    try:
                        return _f(etf_m[e].iloc[i + _step] / etf_m[e].iloc[i] - 1)
                    except Exception:
                        return None
                # FULL ranking (every sleeve, not just top-10) with its accel + own month return, for the blotter
                _all_rank = a.dropna().sort_values(ascending=False)
                _topset = set(top)
                all_sectors = [{"rank": rk, "sector": etf_name.get(e, e), "etf": e,
                                "accel": _f(a[e]), "etf_ret": _fwd(e), "in_top": (e in _topset)}
                               for rk, e in enumerate(_all_rank.index, 1)]
                tr = {"date": str(pd.Timestamp(date).date()), "ndate": (str(pd.Timestamp(ndate).date()) if ndate is not None else None),
                      "top_sectors": [{"sector": etf_name.get(e, e), "etf": e, "accel": _f(accel.loc[date, e]),
                                       "etf_ret": _fwd(e)} for e in top],
                      "all_sectors": all_sectors,
                      "deactivated": [{"sector": etf_name.get(e, e), "etf": e, "accel": _f(v), "rank": rk,
                                       "etf_ret": _fwd(e)} for e, v, rk in _deact_show],
                      "picks": [], "skipped": []}
            _mom_book = (book == "momentum")   # MOMENTUM SLEEVE: relax the VALUE gates (positive P/B, value-trap,
            #   P/B-ceiling) so RKLB-style loss-making / richly-valued high-momentum names qualify. Keep the risk
            #   gates (price, $-liquidity, country, micro-pharma) — those aren't value opinions.
            # THIN-BOOK FILL A/B (user 2026-10-29), opt-in: "next" walks past the top-N so each large-cap-only skip
            # hands its slot to the next-ranked sleeve; "etf" buys the skipped sleeve's own ETF (below). None = deployed.
            # ⛔ REFUTED 2026-10-29 (same snapshot, base 73,024%): etf 24,581%, next 38,278% — lose FULL, both halves,
            # thin period and last 24m (BacktestResult[flagship_ab_tfetf|tfnext]). Keep OFF.
            _slots = 0
            for etf in (a.dropna().sort_values(ascending=False).index if thin_fill == "next" else top):
                if thin_fill == "next":
                    if _slots >= _tn:
                        break
                    _slots += 1
                pharma = etf in PHARMA_ETFS
                cands = [h for h in sector_cands(etf, include_delisted) if h not in held
                         and (not ban_first_loss or h not in banned)
                         and (exclude_tickers is None or h not in exclude_tickers)
                         and (exclude_si_pct is None or h not in _si_cols or pd.isna(si_pct_m.at[date, h])
                              or si_pct_m.at[date, h] <= exclude_si_pct)
                         and (_mom_book or pbceil_ok(h))
                         and (country_ok is None or country_ok(h))
                         and _available_at(px_usd[h], date)
                         and (_mom_book or (pd.notna(pb.loc[date, h]) and pb.loc[date, h] > MIN_PB))
                         and pd.notna(as_traded_usd.loc[date, h]) and as_traded_usd.loc[date, h] >= min_price
                         and (_mom_book or not bool(trap.loc[date, h]))
                         and pd.notna(dvol_usd.loc[date, h]) and dvol_usd.loc[date, h] >= _min_dvol
                         and not (pharma and (pd.isna(mktcap_usd.loc[date, h]) or mktcap_usd.loc[date, h] < MICRO_PHARMA_MIN))]
                g0 = [x for x in cands if bool(low.loc[date, x])] or cands
                sm = [x for x in g0 if pd.notna(mktcap_usd.loc[date, x])
                      and _small_min <= mktcap_usd.loc[date, x] < _small_max]
                _lc_only = (not sm) and bool(g0)       # sector offers ONLY large-caps -> the loss-prone fallback
                _lc_mom = False
                # commodity/miner exemption (user): a large-cap PRODUCER (ALB/SQM/MP) is a real cheap producer,
                # not the disrupted-tech value-trap (VSAT/MU) that made skip-large-cap a win. Keep the large-cap
                # in these sectors instead of skipping.
                # sector playbook keeps the large-cap in MINER sectors (real producers) automatically
                _lc_exempt = bool(largecap_keep and etf in largecap_keep) or (sector_playbook and etf in PLAY_MINERS)
                if largecap_mode and _lc_only and not _lc_exempt:
                    # LARGE-CAP FALLBACK FIX (loser analysis: 58% of big losses were cheap-large-cap fallbacks).
                    if largecap_mode == "skip":
                        if lc_fill_below is not None or thin_fill == "etf":   # save for a conditional thin-month fill
                            _lc_deferred.append((etf, list(g0)))
                        if thin_fill == "next":
                            _slots -= 1                # slot goes to the next-ranked sleeve
                        sm = []; g0 = []               # skip large-cap-only sectors (concentrate elsewhere)
                    elif largecap_mode == "quality":   # require ROE>0 among the large-caps (drop value traps)
                        _q = [x for x in g0 if pd.notna(roe.loc[date, x]) and roe.loc[date, x] > 0]
                        g0 = _q or g0
                    elif largecap_mode == "momentum":  # buy the large-cap WINNER, not the cheapest (VSAT/MU trap)
                        _lc_mom = True
                g = (sm or g0) if (small_only or capaware is not None) else g0
                # active quality gate: bear_gate ONLY when SPY<200d MA (switch selection factor in risk-off); else quality_gate
                if max_dil is not None and g:   # drop serial issuers: share count up > max_dil over 12m (no data = keep)
                    g = [x for x in g if not QFACTORS["sh_g12"].loc[date, x] > max_dil]
                if profitable and g:            # loss-maker filter (no data = keep): True = profitable only; "improving" = or
                    _ni = ttm_ni.loc[date]      # TTM loss shrinking YoY; "runway" = or cash >= 1y of TTM FCF burn
                    _ok = _ni > 0
                    if profitable == "improving":
                        _ok = _ok | (_ni > ttm_ni.shift(12).loc[date])
                    elif profitable == "runway":
                        _ok = _ok | (ttm_cash.loc[date] >= -ttm_fcf.loc[date])
                    g = [x for x in g if _ok.get(x, True) or pd.isna(_ni.get(x))]
                if rsi_band and g:              # skip RSI(14) extremes at formation (no data = keep): oversold falls further, overbought fades
                    _r = rsi14_m.loc[date]
                    g = [x for x in g if not (_r.get(x, np.nan) < rsi_band[0] or _r.get(x, np.nan) > rsi_band[1])]
                if wha_skip and g:              # skip picks whose weekly Heikin Ashi is red at formation (no data = keep)
                    _w = wha_m.loc[date]
                    g = [x for x in g if not _w.get(x, np.nan) < 0]
                if ad_skip and g:               # ("ad3"|"ad1"|"obv3", q): skip names in the universe's bottom q on volume flow (no data = keep)
                    _ap = AD_SKIP[ad_skip[0]].loc[date].rank(pct=True)
                    g = [x for x in g if not _ap.get(x, np.nan) < ad_skip[1]]
                _ag = quality_gate
                if bear_gate is not None:
                    _ag = bear_gate if not bool(bull_200.get(date, True)) else None
                if _ag is not None and g:               # keep only the top-half by the factor, then pick within
                    _neg = _ag.startswith("-")
                    _qf = QFACTORS.get(_ag.lstrip("-"))
                    if _qf is not None:
                        vals = [(x, _qf.loc[date, x]) for x in g if pd.notna(_qf.loc[date, x])]
                        if len(vals) >= 4 and qg_cut:   # soft cut: drop only the worst qg_cut share, keep no-data names
                            _bad = float(np.quantile([v for _, v in vals], 1 - qg_cut if _neg else qg_cut))
                            _drop = {x for x, v in vals if (v > _bad if _neg else v < _bad)}
                            g = [x for x in g if x not in _drop] or g
                        elif len(vals) >= 4:
                            med = float(np.median([v for _, v in vals]))
                            keep = [x for x, v in vals if (v <= med if _neg else v >= med)]
                            if keep:
                                g = keep
                if not g and growth_fallback:
                    # HYPERGROWTH FALLBACK (user): sector would skip (no qualifying value name) -> instead of
                    # skipping, buy the highest-revenue-growth US/CA name in the sleeve (relax cheap/small-cap/
                    # trap; keep price+liquidity). If no growth name either, still skip. Fills EQUITY skips only.
                    _raw = sector_cands(etf, include_delisted)
                    _rel = [h for h in _raw if (country_ok is None or country_ok(h)) and h not in held
                            and _available_at(px_usd[h], date)
                            and pd.notna(as_traded_usd.loc[date, h]) and as_traded_usd.loc[date, h] >= min_price
                            and pd.notna(dvol_usd.loc[date, h]) and dvol_usd.loc[date, h] >= MIN_DVOL
                            and pd.notna(ttm_rev_g.loc[date, h]) and ttm_rev_g.loc[date, h] > 0.20]  # >20% growth
                    if _rel:
                        g = [max(_rel, key=lambda h: ttm_rev_g.loc[date, h])]   # single hypergrowth pick
                if not g:
                    # no qualifying value stock. usca_small SKIPS the slot; proxy_etf HOLDS the ETF itself
                    # (the live is_etf_proxy fallback: raw commodities, bonds, foreign/index markets).
                    if tr is not None:
                        raw = sector_cands(etf, include_delisted)
                        n_country = sum(1 for h in raw if country_ok is None or country_ok(h))
                        if not raw:
                            reason = "ETF sleeve has no mapped equity holdings (raw commodity / bond / index)"
                        elif n_country == 0:
                            reason = "no US/Canada-listed holding — foreign / commodity / bond sleeve"
                        elif not cands:
                            reason = "holdings exist but none cleared the filters (P/B>0, price, $5M liquidity, value-trap)"
                        elif small_only and not sm:
                            reason = "only large-caps qualified — no small-cap (<$2B) value name in the sleeve"
                        else:
                            reason = "no qualifying value stock"
                        tr["skipped"].append({"sector": etf_name.get(etf, etf), "etf": etf, "reason": reason,
                                              "n_holdings": len(raw), "n_usca": n_country,
                                              "accel": _f(accel.loc[date, etf]) if etf in accel.columns else None})
                    if proxy_etf:
                        # proxy_etf True = hold ANY skipped ETF; or a set of types {"commodity","bond","foreign"}
                        _typ = ("commodity" if etf in COMMODITY_ETFS else "bond" if etf in BOND_ETFS
                                else "crypto" if etf in CRYPTO_ETFS else "foreign")
                        if (proxy_etf is True) or (_typ in proxy_etf):
                            re = (0.0 if ndate is None else etf_m[etf].iloc[i + _step] / etf_m[etf].iloc[i] - 1) if etf in etf_m.columns else np.nan
                            if np.isfinite(re):
                                proxy_hold[etf] += 1; proxy_contrib += float(re)
                                wsum += 1.0; rr += 1.0 * float(re)
                    continue
                # PRINCIPLED value-vs-momentum switch, decided PER SECTOR PER MONTH (point-in-time, no
                # hand-picked sector list): look at the 5 cheapest small-caps in the sleeve. If their cohort is
                # UNPROFITABLE (median trailing ROE < profit_thr) the 'cheap' is a value TRAP (dying disrupted
                # names like VSAT/DDD) -> buy the MOMENTUM leader instead; if the cheap cohort is cash-generative,
                # keep the VALUE pick. growth_etfs = the old hand-picked override (for the A/B); adaptive_growth
                # = the principled version we walk-forward.
                _use_mom = bool(growth_etfs and etf in growth_etfs) or _lc_mom
                if adaptive_growth and g and not _use_mom:
                    _pool5 = sorted(sm, key=lambda h: pb.loc[date, h])[:5] if sm else g[:5]
                    _r = [roe.loc[date, x] for x in _pool5 if pd.notna(roe.loc[date, x])]
                    _thr = 0.0 if adaptive_growth is True else float(adaptive_growth)
                    _use_mom = (len(_r) >= 2 and float(np.median(_r)) < _thr)
                if _mom_book:
                    # MOMENTUM SLEEVE pick: highest trailing 6-month price momentum in the (value-gate-relaxed)
                    # candidate pool. No cheapness input at all — the deliberately-different factor to the value
                    # book. A name with no 6mo history has no momentum reading -> that sector is skipped.
                    q = [x for x in g if pd.notna(smom6.loc[date, x])]
                    if not q:
                        if tr is not None:
                            tr["skipped"].append({"sector": etf_name.get(etf, etf), "etf": etf,
                                                  "reason": "no 6-month momentum reading (too new) for the momentum book",
                                                  "n_holdings": len(sector_cands(etf, include_delisted)), "n_usca": None,
                                                  "accel": _f(accel.loc[date, etf]) if etf in accel.columns else None})
                        continue
                    p = max(q, key=lambda h: smom6.loc[date, h])
                elif sector_playbook and g:
                    # SECTOR PLAYBOOK: value the pick the way that TYPE of company is really valued.
                    if etf in PLAY_GROWTH:                 # growth/tech -> momentum leader (cheap P/B = trap)
                        q = [x for x in g if pd.notna(smom6.loc[date, x])]
                        p = max(q, key=lambda h: smom6.loc[date, h]) if q else min(g, key=lambda h: pb.loc[date, h])
                    elif etf in PLAY_MINERS:               # miners/commodity -> cheapest P/B (book = reserves)
                        p = min(g, key=lambda h: pb.loc[date, h])
                    elif etf in PLAY_FIN:                  # banks/insurers -> cheapest P/B among PROFITABLE
                        q = [x for x in g if pd.notna(roe.loc[date, x]) and roe.loc[date, x] > 0]
                        p = min(q or g, key=lambda h: pb.loc[date, h])
                    elif etf in PLAY_CYCLICAL:             # cyclicals -> cheapest trailing P/E (earnings through cycle)
                        q = [x for x in g if pd.notna(pe_ttm_pos.loc[date, x])]
                        p = min(q, key=lambda h: pe_ttm_pos.loc[date, h]) if q else min(g, key=lambda h: pb.loc[date, h])
                    elif etf in PLAY_DEFENSIVE:            # defensives -> cheapest P/E among profitable (stable earners)
                        q = [x for x in g if pd.notna(pe_ttm_pos.loc[date, x]) and pd.notna(roe.loc[date, x]) and roe.loc[date, x] > 0]
                        p = min(q, key=lambda h: pe_ttm_pos.loc[date, h]) if q else min(g, key=lambda h: pb.loc[date, h])
                    else:                                  # default (healthcare/biotech/broad/foreign) -> analyst blend
                        _q = [x for x in g if pd.notna(upside_m.loc[date, x])]
                        if len(_q) >= 3:
                            pr = pd.Series({h: pb.loc[date, h] for h in _q}).rank(pct=True)
                            ur = pd.Series({h: upside_m.loc[date, h] for h in _q}).rank(pct=True, ascending=False)
                            p = (0.6 * ur + 0.4 * pr).idxmin()
                        else:
                            p = min(g, key=lambda h: pb.loc[date, h])
                elif _use_mom and g:
                    q = [x for x in g if pd.notna(smom6.loc[date, x])]
                    p = max(q, key=lambda h: smom6.loc[date, h]) if q else min(g, key=lambda h: pb.loc[date, h])
                elif capaware is not None:        # LIVE cap-aware rule + configurable no-profitable-small-cap fallback
                    if sm:                       # small-cap tier: top-5 cheapest P/B -> cheapest P/E among profitable
                        pool5 = sorted(sm, key=lambda h: pb.loc[date, h])[:5]
                        prof = [x for x in pool5 if pd.notna(roe.loc[date, x]) and roe.loc[date, x] > 0]
                        if prof:
                            # ADAPT: rank profitable small-caps by TTM P/E (corrected); else the OLD quarterly pb_roe.
                            _pe = pe_ttm_pos if capaware == "adapt" else pb_roe
                            p = min(prof, key=lambda h: (_pe.loc[date, h] if pd.notna(_pe.loc[date, h]) else 9e18))
                        elif capaware == "prof_any":   # NO profitable small -> prefer cheapest-P/B PROFITABLE large-cap
                            profL = [x for x in g0 if pd.notna(roe.loc[date, x]) and roe.loc[date, x] > 0]
                            p = min(profL, key=lambda h: pb.loc[date, h]) if profL else pool5[0]
                        elif capaware == "skip":       # NO profitable small -> skip the sector entirely
                            continue
                        else:                          # "loss_small"/"adapt" -> cheapest-P/B loss-making small (keep exposure)
                            p = pool5[0]
                    else:                        # no small-cap in sector -> the large-cap fallback
                        if capaware == "adapt":  # ADAPT: raw P/B is a BAD large-cap selector -> use cheapest TTM P/E
                            profL = [x for x in g0 if pd.notna(pe_ttm_pos.loc[date, x])]
                            p = min(profL, key=lambda h: pe_ttm_pos.loc[date, h]) if profL else min(g0, key=lambda h: pb.loc[date, h])
                        else:                    # current live rule: cheapest raw P/B large-cap
                            p = min(g0, key=lambda h: pb.loc[date, h])
                elif top5 is not None:          # TWO-STAGE: 5 cheapest raw P/B, then a secondary signal picks 1
                    pool5 = sorted(g, key=lambda h: pb.loc[date, h])[:5]
                    p = pick5(pool5, date, top5)
                elif value_key.startswith("revsel:"):   # REVENUE-GROWTH selector (hypergrowth / re-acceleration)
                    _rp = _REVSEL[value_key.split(":")[1]]
                    q = [x for x in g if pd.notna(_rp.loc[date, x])]
                    p = max(q, key=lambda h: _rp.loc[date, h]) if q else min(g, key=lambda h: pb.loc[date, h])
                elif value_key == "upside":     # PRIMARY selector: HIGHEST analyst implied-upside % (target/price−1)
                    q = [x for x in g if pd.notna(upside_m.loc[date, x])]
                    p = max(q, key=lambda h: upside_m.loc[date, h]) if q else min(g, key=lambda h: pb.loc[date, h])
                elif value_key.startswith("upside_pb"):  # rank blend: w·upside + (1−w)·pb; w from suffix (_60=0.6), default 0.5
                    _w = (float(value_key.split("_")[2]) / 100) if value_key.count("_") >= 2 else 0.5
                    q = [x for x in g if pd.notna(upside_m.loc[date, x])]
                    if len(q) >= 3:
                        pr = pd.Series({h: pb.loc[date, h] for h in q}).rank(pct=True)          # low P/B = low rank = good
                        ur = pd.Series({h: upside_m.loc[date, h] for h in q}).rank(pct=True, ascending=False)  # high upside = low rank
                        p = (_w * ur + (1 - _w) * pr).idxmin()
                    else:
                        p = min(g, key=lambda h: pb.loc[date, h])
                elif value_key == "pb_roe":     # crude heuristic
                    q = [x for x in g if pd.notna(pb_roe.loc[date, x])]
                    p = min(q, key=lambda h: pb_roe.loc[date, h]) if q else min(g, key=lambda h: pb.loc[date, h])
                elif value_key in ("pe_ttm", "ps_ttm", "evebit_ttm", "fcfy_ttm", "pfcf", "peg", "peg3"):  # TTM value-metric bake-off
                    _M = {"pe_ttm": pe_ttm_pos, "ps_ttm": ps_ttm, "evebit_ttm": evebit_ttm,
                          "fcfy_ttm": fcfy_ttm, "pfcf": pfcf_ttm, "peg": peg_ttm, "peg3": peg3_ttm}[value_key]
                    q = [x for x in g if pd.notna(_M.loc[date, x])]
                    p = min(q, key=lambda h: _M.loc[date, h]) if q else min(g, key=lambda h: pb.loc[date, h])
                elif value_key == "justified":  # rigorous #1: P/B vs (ROE-g)/(r-g)
                    q = [x for x in g if pd.notna(pb_vs_just.loc[date, x])]
                    p = min(q, key=lambda h: pb_vs_just.loc[date, h]) if q else min(g, key=lambda h: pb.loc[date, h])
                elif value_key == "residual":   # rigorous #2: furthest below the P/B~ROE line
                    q = [x for x in g if pd.notna(resid.loc[date, x])]
                    p = min(q, key=lambda h: resid.loc[date, h]) if q else min(g, key=lambda h: pb.loc[date, h])
                elif value_key == "justified_capm":     # alt A: justified P/B with CAPM cost of equity
                    q = [x for x in g if pd.notna(pb_vs_capm.loc[date, x])]
                    p = min(q, key=lambda h: pb_vs_capm.loc[date, h]) if q else min(g, key=lambda h: pb.loc[date, h])
                elif value_key == "resid_rk":           # alt B: rank-based (robust) residual
                    q = [x for x in g if pd.notna(resid_rk.loc[date, x])]
                    p = min(q, key=lambda h: resid_rk.loc[date, h]) if q else min(g, key=lambda h: pb.loc[date, h])
                elif value_key == "resid_mf":           # alt C: multi-factor fair-value residual
                    q = [x for x in g if pd.notna(resid_mf.loc[date, x])]
                    p = min(q, key=lambda h: resid_mf.loc[date, h]) if q else min(g, key=lambda h: pb.loc[date, h])
                elif value_key == "peg3_pool_pb":   # CONFOUND: same positive-earnings-now+3y-ago pool PEG3 selects
                    # from, but ranked by RAW P/B (not PEG). Isolates the growth-adjustment from the
                    # "3yr profitable history" restriction. If this matches peg3, the edge is the RESTRICTION.
                    q = [x for x in g if pd.notna(peg3_ttm.loc[date, x])]
                    p = min(q, key=lambda h: pb.loc[date, h]) if q else min(g, key=lambda h: pb.loc[date, h])
                elif value_key == "pb_prof":   # CONFOUND CHECK: cheapest RAW P/B among PROFITABLE (ROE>0) names.
                    # crude P/B÷ROE == P/E, ranked among ni>0. This isolates whether the win is the P/E RANKING
                    # or just the profitable-only restriction (same restriction, but rank by P/B not P/E).
                    q = [x for x in g if pd.notna(roe.loc[date, x]) and roe.loc[date, x] > 0]
                    p = min(q, key=lambda h: pb.loc[date, h]) if q else min(g, key=lambda h: pb.loc[date, h])
                elif value_key in ("roe_gate", "gpa_gate"):   # alt D/E: quality GATE (top-half) then cheapest RAW P/B
                    qp = roe if value_key == "roe_gate" else gpa
                    vals = [(x, qp.loc[date, x]) for x in g if pd.notna(qp.loc[date, x])]
                    if vals:
                        med = float(np.median([v for _, v in vals]))
                        keep = [x for x, v in vals if v >= med] or [x for x, _ in vals]
                        p = min(keep, key=lambda h: pb.loc[date, h])
                    else:
                        p = min(g, key=lambda h: pb.loc[date, h])
                elif value_key.startswith("regime"):   # MARKET-CONDITION SWITCH (PIT): stressed -> raw cheapest-P/B
                    # (deep-value/junk rips off the bottom); calm -> cheapest-P/B among PROFITABLE (quality). Threshold
                    # after underscore, e.g. "regime_10" = -10% SPY drawdown from trailing-12m high. Default -10%.
                    _thr = -(float(value_key.split("_")[1]) / 100) if "_" in value_key else -0.10
                    _dd = spy_dd.loc[date]
                    if pd.notna(_dd) and _dd < _thr:          # STRESSED regime -> raw cheapest P/B
                        p = min(g, key=lambda h: pb.loc[date, h])
                    else:                                      # CALM regime -> cheapest P/B among profitable
                        q = [x for x in g if pd.notna(roe_ttm.loc[date, x]) and roe_ttm.loc[date, x] > 0]
                        p = min(q, key=lambda h: pb.loc[date, h]) if q else min(g, key=lambda h: pb.loc[date, h])
                elif value_key == "rswk30":       # VALUE + weekly RS-30 entry timing (user 2026-09-21): among the 5
                    # cheapest-P/B names, prefer the freshest WEEKLY (stock/sector) RS-RSI(14) cross-up through 30 within
                    # the last quarter (<=12 wk); else fall back to cheapest-P/B (= flagship). A within-sector entry tilt.
                    _pool = sorted(g, key=lambda h: pb.loc[date, h])[:5]
                    _cx = [(h, rswk30_m.loc[date, h]) for h in _pool
                           if pd.notna(rswk30_m.loc[date, h]) and rswk30_m.loc[date, h] <= 12]
                    p = min(_cx, key=lambda x: x[1])[0] if _cx else _pool[0]
                elif value_key == "expensive":   # SHORT-LEG selector: MOST expensive (highest P/B) name in the sector
                    p = max(g, key=lambda h: pb.loc[date, h])
                else:
                    p = _entry_pick(g)          # FLAGSHIP DEFAULT: cheapest (drift-)P/B, optional entry-timing overlay
                if placebo_seed is not None and g:   # placebo: random eligible name instead of the ranker's pick
                    p = str(_rng.choice(sorted(set(g) - held) or sorted(g)))
                held.add(p)
                if pd.notna(mktcap_usd.loc[date, p]) and mktcap_usd.loc[date, p] > 5e10:
                    mega_picks += 1
                _dly = (stock_daily[p]["Close"] if (p in stock_daily and "Close" in stock_daily[p]) else None)
                if ndate is None:
                    r = 0.0                                                             # LIVE: no forward return yet
                elif wait_entry:                                                        # ENTRY-TIMING overlay (lab only)
                    _lr = _wait_entry_ret(p, date, ndate, wait_entry)                   # local (FX-less) entry-timed return
                    if _lr is None:                                                     # can't time entry -> DON'T drop the
                        r = _ret_delist(px_usd[p], date, ndate, daily=_dly)            # pick (drop shrinks rr/wsum =
                    else:                                                               # survivorship inflation); fall back
                        _fe = ret_factor.loc[date, p] if p in ret_factor.columns else np.nan   # to the plain USD hold return.
                        _fx = (ret_factor.loc[ndate, p] / _fe) if (pd.notna(_fe) and _fe != 0   # translate the local entry-
                               and ndate in ret_factor.index and pd.notna(ret_factor.loc[ndate, p])) else 1.0   # timed return
                        r = (1.0 + _lr) * float(_fx) - 1.0                              # to USD (monthly FX over the hold)
                else:
                    r = _ret_delist(px_usd[p], date, ndate, daily=_dly)                # FLAGSHIP: USD hold; delisting realized on daily
                if (r is not None and np.isfinite(r) and p in bankrupt_tk and ndate is not None):
                    _pn = px_usd[p]                                                     # BANKRUPTCY -100%: delisted mid-hold
                    _has_end = (ndate in _pn.index) and pd.notna(_pn.loc[ndate]) and _pn.loc[ndate] > 0
                    if not _has_end:                                                    # no valid price at hold-end = it died here
                        r = -1.0                                                       # confirmed-distress delisting -> total loss
                if r is None or not np.isfinite(r):
                    if tr is not None:
                        tr["picks"].append({"sector": etf_name.get(etf, etf), "etf": etf, "ticker": p,
                                            "company": NAMEMAP.get(p), "pb": _f(pb.loc[date, p]),
                                            "pe": _f(pe_ttm.loc[date, p]), "roe": _f(roe_ttm.loc[date, p]),
                                            "de": _f(de.loc[date, p]), "gpa": _f(gpa.loc[date, p]),
                                            "rev_g": _f(rev_g.loc[date, p]), "ni": _f(ttm_ni.loc[date, p]),
                                            "revenue": _f(revp.loc[date, p]), "mktcap_usd": _f(mktcap_usd.loc[date, p]),
                                            "weight": None, "ret": None, "delisted": p in delisted_sector,
                                            "conviction": bool(accumulating(p, date))})
                    continue
                if p in delisted_sector:
                    dl_picks += 1
                if conv_signal == "rsi" or conv_signal == "both":   # RSI-divergence as the conviction weight signal
                    _rs = rsi_slope3.loc[date].get(p); _pr = px_ret3.loc[date].get(p)
                    _rsi_cv = pd.notna(_rs) and pd.notna(_pr) and _rs > 0 and _pr < 0
                    _cv = _rsi_cv if conv_signal == "rsi" else (accumulating(p, date) and _rsi_cv)
                elif conv_signal in ("loss", "ad_or_loss"):      # winner profile A/B: loss-making (TTM NI < 0), alone or OR A/D
                    _cv = bool(ttm_ni.loc[date].get(p, np.nan) < 0) or (conv_signal == "ad_or_loss" and accumulating(p, date))
                else:
                    _cv = accumulating(p, date)                      # default: A/D-divergence (the wired signal)
                w = _conv if _cv else 1.0
                if qsize:                           # half size when the pick is below the universe median on a factor ("-x" = lower is better)
                    _qv = QFACTORS[qsize.lstrip("-")].loc[date]
                    _pv = _qv.get(p, np.nan)
                    if pd.notna(_pv) and ((_pv > _qv.median()) if qsize.startswith("-") else (_pv < _qv.median())):
                        w *= 0.5
                if size_mode == "accel":            # bigger bet on the hotter sector (weight ∝ 1+accel)
                    _ac = accel.loc[date, etf] if etf in accel.columns else np.nan
                    if pd.notna(_ac):
                        w *= max(0.3, min(3.0, 1.0 + 1.5 * float(_ac)))
                elif size_mode in ("upside", "upside_steep", "upside_accel"):   # bigger bet on higher analyst upside
                    _up = upside_m.loc[date, p] if p in upside_m.columns else np.nan
                    if pd.notna(_up):
                        _cap = 5.0 if size_mode == "upside_steep" else 3.0
                        _mult = (1.0 + float(_up)) ** (1.5 if size_mode == "upside_steep" else 1.0)
                        w *= max(0.3, min(_cap, _mult))
                    if size_mode == "upside_accel":      # ALSO tilt by sector accel (stack both sizing signals)
                        _ac = accel.loc[date, etf] if etf in accel.columns else np.nan
                        if pd.notna(_ac):
                            w *= max(0.5, min(2.0, 1.0 + float(_ac)))
                elif size_mode in ("drift", "drift_steep"):   # bet MORE on names whose stale book most UNDERSTATES
                    _pr = pb_raw.loc[date, p]; _pd = pb.loc[date, p]   # value (accrued earnings -> hidden-cheap);
                    if pd.notna(_pr) and pd.notna(_pd) and _pr > 0:    # LESS on value-traps (book shrank since filing)
                        _du = (float(_pr) - float(_pd)) / float(_pr)   # >0 hidden-cheap, <0 trap
                        _k = 4.0 if size_mode == "drift_steep" else 2.0
                        w *= max(0.4, min(3.0, 1.0 + _k * _du))
                wsum += w; rr += w * float(r)
                if ban_first_loss and p not in traded:   # record FIRST-ever trade; ban if it was a loss
                    traded.add(p)
                    if float(r) < 0:
                        banned.add(p)
                if tr is not None:
                    tr["picks"].append({"sector": etf_name.get(etf, etf), "etf": etf, "ticker": p,
                                        "company": NAMEMAP.get(p), "pb": _f(pb.loc[date, p]),
                                        "pe": _f(pe_ttm.loc[date, p]), "roe": _f(roe_ttm.loc[date, p]),
                                        "de": _f(de.loc[date, p]), "gpa": _f(gpa.loc[date, p]),
                                        "rev_g": _f(rev_g.loc[date, p]), "ni": _f(ttm_ni.loc[date, p]),
                                        "revenue": _f(revp.loc[date, p]), "mktcap_usd": _f(mktcap_usd.loc[date, p]),
                                        "dvol_usd": _f(dvol_usd.loc[date, p]),   # trailing-20d $ vol for cost/capacity modeling
                                        "weight": float(w), "ret": (float(r) if ndate is not None else None), "delisted": p in delisted_sector,
                                        "mae": (_pick_mae(p, date, ndate) if ndate is not None else None),
                                        "conviction": bool(accumulating(p, date))})
            # CONDITIONAL LARGE-CAP FILL (user test 2026-09-30): if the small-cap book is too THIN this month
            # (< lc_fill_below names), allow the cheapest-value LARGE-CAP from the highest-accel skipped sectors to
            # fill up to lc_fill_below. Off by default (deployed unchanged); only bites in commodity-led months.
            # ⛔ REFUTED 2026-10-13 (lcf3, same snapshot): FULL 54,226%→34,592%, both halves + thin period LOSE, DD worse —
            # large-cap fills dilute the small-cap tail (BacktestResult[flagship_lcfill_ab_3], _lcfill_compare.py). Keep OFF.
            # where the small-cap pool collapses to 0-1 names (avoids single-name concentration like the MUX month).
            if lc_fill_below is not None and len(held) < lc_fill_below and _lc_deferred:
                for _etf, _g0 in _lc_deferred:
                    if len(held) >= lc_fill_below:
                        break
                    _cand = [x for x in _g0 if x not in held]
                    if not _cand:
                        continue
                    p = _entry_pick(_cand)
                    held.add(p)
                    _dly = (stock_daily[p]["Close"] if (p in stock_daily and "Close" in stock_daily[p]) else None)
                    r = 0.0 if ndate is None else _ret_delist(px_usd[p], date, ndate, daily=_dly)
                    if ndate is not None and p in bankrupt_tk:
                        _pn = px_usd[p]
                        if not ((ndate in _pn.index) and pd.notna(_pn.loc[ndate]) and _pn.loc[ndate] > 0):
                            r = -1.0
                    if r is None or not np.isfinite(r):
                        held.discard(p); continue
                    _cv = accumulating(p, date); w = _conv if _cv else 1.0
                    if ndate is not None:
                        wsum += w; rr += w * float(r)
                    if tr is not None:
                        tr["picks"].append({"sector": etf_name.get(_etf, _etf) + " (lc-fill)", "etf": _etf, "ticker": p,
                                            "company": NAMEMAP.get(p), "pb": _f(pb.loc[date, p]),
                                            "pe": _f(pe_ttm.loc[date, p]), "roe": _f(roe_ttm.loc[date, p]),
                                            "de": _f(de.loc[date, p]), "gpa": _f(gpa.loc[date, p]),
                                            "rev_g": _f(rev_g.loc[date, p]), "ni": _f(ttm_ni.loc[date, p]),
                                            "revenue": _f(revp.loc[date, p]), "mktcap_usd": _f(mktcap_usd.loc[date, p]),
                                            "dvol_usd": _f(dvol_usd.loc[date, p]),
                                            "weight": float(w), "ret": (float(r) if ndate is not None else None),
                                            "delisted": p in delisted_sector,
                                            "mae": (_pick_mae(p, date, ndate) if ndate is not None else None),
                                            "conviction": bool(_cv)})
            if thin_fill == "etf":                  # buy each skipped large-cap-only sleeve's ETF (weight 1)
                for _etf, _ in _lc_deferred:
                    if _etf not in etf_m.columns:
                        continue
                    _er = 0.0 if ndate is None else _f(etf_m[_etf].iloc[i + _step] / etf_m[_etf].iloc[i] - 1)
                    if _er is None:
                        continue
                    if ndate is not None:
                        wsum += 1.0; rr += _er
                    if tr is not None:
                        tr["picks"].append({"sector": etf_name.get(_etf, _etf) + " (etf-fill)", "etf": _etf, "ticker": _etf,
                                            "company": "sleeve ETF", "pb": None, "pe": None, "roe": None,
                                            "de": None, "gpa": None, "rev_g": None, "ni": None, "revenue": None,
                                            "mktcap_usd": None, "weight": 1.0, "ret": (_er if ndate is not None else None),
                                            "delisted": False, "mae": None, "conviction": False})
            if wsum <= 0 and no_cash:
                # NEVER sit in full cash (user): when the whole month would be cash (every top sector skipped =
                # deep risk-off), park in the top-accelerating BOND ETF. GAUNTLET 2026-09-14: BONDS-ONLY beats the
                # old large-cap-fallback cascade (+14% / -4pp DD full-window; survives H2) — those 0-pick months
                # are flight-to-quality, so the accel-ranked bond rallies. Large-cap-value step DISABLED (the
                # cascade lost -29%); kept as dead code below for reference.
                _lc = []   # bonds-only park (validated) — skip the large-cap-value fallback
                for etf in ([] if True else top):          # DISABLED (bonds-only): was the large-cap fallback loop
                    for h in sector_cands(etf, include_delisted):
                        if (country_ok is None or country_ok(h)) and _available_at(px_usd[h], date) \
                           and pd.notna(pb.loc[date, h]) and pb.loc[date, h] > MIN_PB \
                           and pd.notna(as_traded_usd.loc[date, h]) and as_traded_usd.loc[date, h] >= min_price \
                           and pd.notna(dvol_usd.loc[date, h]) and dvol_usd.loc[date, h] >= MIN_DVOL:
                            _lc.append(h)
                if _lc:                                   # take the cheapest-P/B name regardless of size
                    p = min(_lc, key=lambda h: pb.loc[date, h])
                    r = _ret_delist(px_usd[p], date, ndate,
                                    daily=(stock_daily[p]["Close"] if (p in stock_daily and "Close" in stock_daily[p]) else None))
                    if r is not None and np.isfinite(r):
                        wsum = 1.0; rr = float(r)
                        if tr is not None:
                            tr["picks"].append({"sector": "large-cap fallback (no-cash)", "etf": "", "ticker": p,
                                                "company": NAMEMAP.get(p), "pb": _f(pb.loc[date, p]),
                                                "pe": _f(pe_ttm.loc[date, p]), "roe": _f(roe_ttm.loc[date, p]),
                                                "de": None, "gpa": None, "rev_g": None, "ni": None, "revenue": None,
                                                "mktcap_usd": _f(mktcap_usd.loc[date, p]), "weight": 1.0,
                                                "ret": float(r), "delisted": p in delisted_sector,
                                                "mae": _pick_mae(p, date, ndate), "conviction": False})
                if wsum <= 0:                             # still nothing -> park in the top bond ETF
                    _bond = None
                    for e in accel.loc[date].dropna().sort_values(ascending=False).index:
                        if e in BOND_ETFS and e in etf_m.columns:
                            _bond = e; break
                    if _bond is not None:
                        _br = 0.0 if ndate is None else etf_m[_bond].iloc[i + _step] / etf_m[_bond].iloc[i] - 1   # LIVE: no forward month (was IndexError)
                        if np.isfinite(_br):
                            wsum = 1.0; rr = float(_br)
                            if tr is not None:
                                tr["picks"].append({"sector": f"bond parking ({_bond})", "etf": _bond, "ticker": _bond,
                                                    "company": "cash-alternative", "pb": None, "pe": None, "roe": None,
                                                    "de": None, "gpa": None, "rev_g": None, "ni": None, "revenue": None,
                                                    "mktcap_usd": None, "weight": 1.0, "ret": float(_br),
                                                    "delisted": False, "mae": None, "conviction": False})
            if wsum <= 0:
                continue
            _pull = (spy200 in ("pullback", "pullback_cash", "pullback_half") and bool(bull_200.get(date, True))
                     and not bool(bull_50.get(date, True)))
            if tr is not None and spy200 == "pullback":
                tr["exposure"] = 0.5 if _pull else 1.0
            if ndate is None:              # LIVE pick month: picks recorded in tr, no forward return -> emit & stop
                if tr is not None:
                    trace.append(tr)
                continue
            _mret = rr / wsum
            if _pull:                      # pullback in an uptrend -> half (below 200d = rebound months, stay full)
                _mret *= 0.5
            if spy200 == "sma50_cash" and not bool(bull_50.get(date, True)):   # any SPY < 50d -> cash
                _mret = 0.0
            if not bool(bull_200.get(date, True)):       # SPY below 200d MA -> risk-off overlays
                if spy200 in ("cash", "pullback_cash"):
                    _mret = 0.0                          # sit in cash this month
                elif spy200 in ("half", "pullback_half"):
                    _mret *= 0.5                         # de-risk to half exposure
                if hedge is not None:                    # short `hedge` fraction of QQQ (long value / short growth)
                    _qr = qqq_close_m.iloc[i + _step] / qqq_close_m.iloc[i] - 1
                    if np.isfinite(_qr):
                        _mret -= hedge * float(_qr)
            if cost_bps > 0:            # transaction-cost drag: charge cost_bps on the fraction of the basket
                turnover = len(held ^ prev_held) / max(1, len(held))   # that turned over (symmetric diff ≈ two-way)
                _mret -= (cost_bps / 10000.0) * turnover
            prev_held = set(held)
            _lev = lev
            if lev_regime is not None:   # REGIME-CONDITIONAL leverage: lever UP only when our own factor leads
                _lev = lev_regime[0] if (regime_switch and bool(_rsig.get(date, True))) else lev_regime[1]
            if _lev != 1.0:              # leverage: scale the monthly return (return-additive; -100% floor = ruin month)
                _mret = max(-0.99, _lev * _mret)
            rets.append(_mret); spies.append(float(sp)); mrets.append((str(pd.Timestamp(date).date()), float(_mret)))
            if tr is not None:
                tr["basket_mae"], tr["basket_drawdown"] = basket_risk(
                    tr, stock_daily, etf_daily, _spy_d.index, date, ndate)
                tr["basket_ret"] = float(rr / wsum); tr["spy_ret"] = float(sp)
                try:                                   # QQQ (Nasdaq-100 / mega-cap growth) benchmark for the same month
                    _qr = qqq_close_m.iloc[i + _step] / qqq_close_m.iloc[i] - 1
                    tr["qqq_ret"] = float(_qr) if np.isfinite(_qr) else None
                except Exception:
                    tr["qqq_ret"] = None
                trace.append(tr)
        perf = _perf(rets, spies, ppy=12.0 / _step); perf["delisted_picks"] = dl_picks; perf["mega_picks"] = mega_picks
        perf["monthly"] = mrets
        if proxy_etf:
            comm = {e: n for e, n in proxy_hold.items() if e in COMMODITY_ETFS}
            bond = {e: n for e, n in proxy_hold.items() if e in BOND_ETFS}
            other = {e: n for e, n in proxy_hold.items() if e not in COMMODITY_ETFS and e not in BOND_ETFS}
            perf["proxy_months_total"] = int(sum(proxy_hold.values()))
            perf["proxy_commodity"] = {"months": int(sum(comm.values())), "etfs": dict(sorted(comm.items(), key=lambda x: -x[1]))}
            perf["proxy_bond"] = {"months": int(sum(bond.values())), "etfs": dict(sorted(bond.items(), key=lambda x: -x[1]))}
            perf["proxy_other"] = {"months": int(sum(other.values())), "etfs": dict(sorted(other.items(), key=lambda x: -x[1])[:12])}
        return perf

    # ── FLAGSHIP HISTORY TRACE (opt-in): run ONLY the usca_small arm, recording every sector/stock pick per
    # month, dump to flagship_history.json, and EXIT before the full sweep so the stored BacktestResult is
    # untouched. Trigger: FLAGSHIP_TRACE=1 docker exec ... python /app/survivorship_smallcap_study.py ──
    if os.environ.get("WEEKLY_ACCEL"):
        # ── WEEKLY-BAR SECTOR RANKING test (no save): the live engine ranks sectors by ACCELERATION on
        # MONTHLY bars (accel = pct_change(3) − shift(3), a 6mo two-sided window). Here we recompute the
        # ranking on WEEKLY (W-FRI) bars at several lookbacks — both acceleration and pure momentum —
        # reindexed to the SAME month-end rebalance dates (ffill = most recent weekly value as of the buy,
        # so it stays point-in-time). Everything downstream (pick, weight, monthly hold) is IDENTICAL, so
        # this isolates ONLY 'does measuring sector momentum on weekly bars change the picks / the return'.
        import sys
        etf_w = pd.DataFrame({t: etf_daily[t]["Close"].resample("W-FRI").last()
                              for t in etf_tk if t in etf_daily})
        variants = {"monthly_base 3-3 (6mo)": accel}          # the LIVE ranking (run same-universe for A/B)
        for win, lab in [(4, "~2mo"), (8, "~4mo"), (13, "~6mo"), (26, "~12mo")]:
            wa = etf_w.pct_change(win) - etf_w.pct_change(win).shift(win)   # two-sided accel on weekly bars
            variants[f"wk_accel {win}w ({lab})"] = wa.reindex(midx, method="ffill")
        for win, lab in [(13, "3mo"), (26, "6mo")]:
            wm = etf_w.pct_change(win)                                       # pure momentum (no acceleration)
            variants[f"wk_mom {win}w ({lab})"] = wm.reindex(midx, method="ffill")
        base = {"usca_small": 790.4, "usca_small_norm": 1024.0, "usca_small_pbprof": 911.5}
        arms = [("usca_small", dict(country_ok=_is_usca)),
                ("usca_small_norm", dict(country_ok=_is_usca, value_key="pb_roe")),
                ("usca_small_pbprof", dict(country_ok=_is_usca, value_key="pb_prof"))]
        print("\n=== WEEKLY_ACCEL (no save): sector ranking on WEEKLY bars vs the live monthly accel ===", flush=True)
        print(f"  stored monthly baselines -> small {base['usca_small']} / norm {base['usca_small_norm']} "
              f"/ pbprof {base['usca_small_pbprof']}", flush=True)
        for vname, acc in variants.items():
            accel = acc                          # reassign enclosing var -> run()'s closure uses the weekly ranking
            cells = []
            for aname, kw in arms:
                r = run(True, True, **kw)
                tag = aname.split("_")[-1]
                cells.append(f"{tag} {r['total']:7.1f}% (b{base[aname]:6.1f} {r['total']-base[aname]:+6.1f}) "
                             f"Sh{r['sharpe']:.2f} DD{r['dd']:.0f}% t{r['t_stat']}")
            print(f"  {vname:24} | " + "  ||  ".join(cells), flush=True)
        sys.exit(0)

    if os.environ.get("VERIFY_SMALL"):
        # ── VERIFY with_delisted_small (no save): does it survive 50bps costs, a robust (non-3mo) accel window and
        # out-of-sample 2021+? SPY Sharpe/DD over the SAME months as the reference. ──
        def _spy(m):
            d = [pd.Timestamp(x) for x, _ in m]
            return _perf([spy_m.shift(-1)[x] / spy_m[x] - 1 for x in d], [0.0] * len(d))
        _acc = lambda w: etf_m.pct_change(w) - etf_m.pct_change(w).shift(w)
        variants = {"accel_3mo (live)": accel, "accel_2mo": _acc(2), "accel_4mo": _acc(4),
                    "blend 2/3/4 (rank)": sum(_acc(w).rank(axis=1, pct=True) for w in (2, 3, 4)) / 3}
        print("\n=== VERIFY_SMALL: with_delisted_small x cost x accel window x period ===", flush=True)
        for vname, acc in variants.items():
            accel = acc                          # reassign enclosing var -> run()'s closure uses this ranking
            for plab, kw in [("full", {}), ("2021+", {"start_date": "2021-01-01"})]:
                for c in (0, 50):
                    r = run(True, True, cost_bps=c, **kw); s = _spy(r["monthly"])
                    print(f"  {vname:20} {plab:6} {c:>3}bps  {r['total']:>9.1f}%  ann {r['annual']:>5.1f}%  "
                          f"Sh {r['sharpe']:.2f}  DD {r['dd']:.0f}%  | SPY {s['total']:.0f}% Sh {s['sharpe']:.2f} "
                          f"DD {s['dd']:.0f}%  n{r['months']}", flush=True)
        raise SystemExit(0)   # not sys.exit: a later local `import sys` in build() shadows it

    if os.environ.get("VERIFY_FLAGSHIP"):
        # ── VERIFY the deployed flagship (no save): (a) does the sector step add anything vs all sectors / random
        # sectors, (b) walk-forward: pick the tunables on <=2020 only, then score that pick on 2021+. ──
        fk = dict(country_ok=_is_usca, entry="tl_support", max_dil=0.30, rsi_band=(0, 70))
        _ln = lambda lab, r: print(f"  {lab:34} {r['total']:>10.1f}%  ann {r['annual']:>5.1f}%  Sh {r['sharpe']:.2f}  "
                                   f"DD {r['dd']:.0f}%  n{r['months']}", flush=True)
        print("\n=== VERIFY_FLAGSHIP (a): sector step ===", flush=True)
        f = run(True, True, **fk); _ln("flagship (top-10 accel sectors)", f)
        _ln("all sectors (one pick each)", run(True, True, top_n=999, **fk))
        _ln("bottom-10 accel sectors", run(True, True, sector_rule="weak", **fk))
        live = accel; rng = np.random.default_rng(0); rs = []
        for k in range(int(os.environ.get("N_RAND", 30))):
            accel = pd.DataFrame(rng.random(live.shape), index=live.index, columns=live.columns).where(live.notna())
            rs.append(run(True, True, **fk))
        accel = live
        sh = np.array([r["sharpe"] for r in rs]); tot = np.array([r["total"] for r in rs])
        print(f"  random 10 sectors x{len(rs)}: Sharpe median {np.median(sh):.2f} (p10 {np.percentile(sh, 10):.2f}, "
              f"p90 {np.percentile(sh, 90):.2f}), total median {np.median(tot):.0f}%; flagship beats "
              f"{(sh < f['sharpe']).mean() * 100:.0f}% of draws", flush=True)
        print("\n=== VERIFY_FLAGSHIP (b): walk-forward, tunables chosen on <=2020 ===", flush=True)
        grid = [dict(rsi_band=rb, max_dil=md, conv=cv) for rb in (None, (0, 65), (0, 70), (0, 75))
                for md in (None, 0.2, 0.3) for cv in (1.0, 2.0, 4.0)]
        ins = []
        for g in grid:
            r = run(True, True, **{**fk, **g}, end_date="2020-12-31"); ins.append((r["sharpe"], g))
            print(f"  IS<=2020 {str(g):60} Sh {r['sharpe']:.2f} total {r['total']:.0f}%", flush=True)
        best = max(ins, key=lambda x: x[0])[1]
        _ln(f"OOS 2021+ IS-best {best}", run(True, True, **{**fk, **best}, start_date="2021-01-01"))
        _ln("OOS 2021+ deployed flagship", run(True, True, **fk, start_date="2021-01-01"))
        _ln("OOS 2021+ plain (no filters, conv 1)", run(True, True, country_ok=_is_usca, start_date="2021-01-01"))
        raise SystemExit(0)

    if os.environ.get("OPTION_TEST"):
        # ── OPTION-DERIVED signals as pick criteria on the blend (data 2022-09+): ATM IV, IV skew, put/call OI &
        # volume, dealer GEX. Each tested HIGH (top-half) and LOW (bottom-half). Split the covered window. ──
        import sys
        QFACTORS.update(_option_panels(midx, common))
        cov = float(QFACTORS["atm_iv"].notna().mean().mean())
        print(f"\n=== OPTION_TEST (no save): option signals as gates on the blend | IV coverage {100*cov:.0f}% ===", flush=True)
        wins = [("2022-09→now", "2022-09-30", None), ("22-24", "2022-09-30", "2024-06-30"), ("24-26", "2024-07-31", None)]
        sigs = [("blend (no gate)", None), ("LOW IV", "-atm_iv"), ("HIGH IV", "atm_iv"),
                ("LOW skew", "-iv_skew"), ("HIGH skew", "iv_skew"), ("LOW pc_oi", "-pc_oi"), ("HIGH pc_oi", "pc_oi"),
                ("LOW pc_vol", "-pc_vol"), ("HIGH pc_vol", "pc_vol"), ("LOW gex", "-gex"), ("HIGH gex", "gex")]
        print(f"  {'gate':18}" + "".join(f"{w[0]:>16}" for w in wins), flush=True)
        base = {}
        for lab, qg in sigs:
            cells = []
            for wl, s, e in wins:
                r = run(True, True, country_ok=_is_usca, value_key="upside_pb_60", quality_gate=qg, start_date=s, end_date=e)
                if qg is None:
                    base[wl] = r["total"]
                dtag = f"({r['total']-base[wl]:+.0f})" if qg is not None else ""
                cells.append(f"{r['total']:>5.0f}%{dtag}")
            print(f"  {lab:18}" + "".join(f"{c:>16}" for c in cells), flush=True)
        sys.exit(0)

    if os.environ.get("HEDGE_TEST"):
        # ── QQQ HEDGE in risk-off months (SPY<200d MA): short `hedge` fraction of QQQ. In a downturn cheap value
        # holds up while growth/QQQ craters, so long-flagship/short-QQQ may capture the spread. Walk-forward. ──
        import sys
        wins = [("FULL", None, None), ("ex-2020", "2021-01-31", None),
                ("H1 19-22", None, "2022-12-31"), ("H2 23-26", "2023-01-31", None)]
        arms = [("no hedge", None), ("short 50% QQQ", 0.5), ("short 100% QQQ", 1.0),
                ("short 50% QQQ + bear-fcf", 0.5)]
        print("\n=== HEDGE_TEST (no save): short QQQ in risk-off months (SPY<200d MA) ===", flush=True)
        print(f"  {'policy':26}" + "".join(f"{w[0]:>16}" for w in wins), flush=True)
        for lab, hf in arms:
            bg = "fcf_margin" if "bear-fcf" in lab else None
            cells = []
            for _, sd, ed in wins:
                r = run(True, True, country_ok=_is_usca, value_key="upside_pb_60", hedge=hf, bear_gate=bg, start_date=sd, end_date=ed)
                cells.append(f"{r['total']:>7.0f}% {r['sharpe']:.2f} {r['dd']:.0f}%")
            print(f"  {lab:26}" + "".join(f"{c:>16}" for c in cells), flush=True)
        sys.exit(0)

    if os.environ.get("VOL_TEST"):
        # ── the bought STOCK's own realized volatility (trailing 6mo) as a criterion: does LOW-vol or HIGH-vol
        # predict better picks? Gate the blend; also a bear-only low-vol switch. Walk-forward. ──
        import sys
        wins = [("FULL", None, None), ("ex-2020", "2021-01-31", None),
                ("H1 19-22", None, "2022-12-31"), ("H2 23-26", "2023-01-31", None)]
        arms = [("blend (no vol gate)", dict()), ("LOW vol (keep calm)", dict(quality_gate="-stock_vol")),
                ("HIGH vol (keep wild)", dict(quality_gate="stock_vol")),
                ("bear->LOW vol switch", dict(bear_gate="-stock_vol"))]
        print("\n=== VOL_TEST (no save): stock's own trailing volatility as a pick criterion ===", flush=True)
        print(f"  {'policy':24}" + "".join(f"{w[0]:>15}" for w in wins), flush=True)
        for lab, kw in arms:
            cells = []
            for _, sd, ed in wins:
                r = run(True, True, country_ok=_is_usca, value_key="upside_pb_60", start_date=sd, end_date=ed, **kw)
                cells.append(f"{r['total']:>7.0f}% {r['sharpe']:.2f}")
            print(f"  {lab:24}" + "".join(f"{c:>15}" for c in cells), flush=True)
        sys.exit(0)

    if os.environ.get("REGIME_SWITCH"):
        # ── switch the STOCK-SELECTION factor when SPY < 200d MA (risk-off): apply a quality gate ONLY in bear
        # months, keep the pure blend in bull. Tests the flight-to-quality switch WITHOUT going to cash. WF. ──
        import sys
        wins = [("FULL", None, None), ("ex-2020", "2021-01-31", None),
                ("H1 19-22", None, "2022-12-31"), ("H2 23-26", "2023-01-31", None)]
        arms = [("blend (no switch)", None), ("bear->fcf_margin", "fcf_margin"), ("bear->op_margin", "op_margin"),
                ("bear->current_ratio", "current_ratio"), ("bear->net_cash", "net_cash"),
                ("bear->accruals", "accruals"), ("bear->rd_intensity", "rd_intensity")]
        n_below = int((~bull_200.reindex(midx).fillna(True)).sum())
        print(f"\n=== REGIME_SWITCH (no save): switch selection factor when SPY<200d MA ({n_below} bear mo) ===", flush=True)
        print(f"  {'policy':24}" + "".join(f"{w[0]:>15}" for w in wins), flush=True)
        base = {}
        for lab, bg in arms:
            cells = []
            for wl, sd, ed in wins:
                r = run(True, True, country_ok=_is_usca, value_key="upside_pb_60", bear_gate=bg, start_date=sd, end_date=ed)
                if bg is None:
                    base[wl] = r["total"]
                dtag = f"({r['total']-base[wl]:+.0f})" if bg is not None else ""
                cells.append(f"{r['total']:>6.0f}%{dtag}")
            print(f"  {lab:24}" + "".join(f"{c:>15}" for c in cells), flush=True)
        sys.exit(0)

    if os.environ.get("SPY200_TEST"):
        # ── SPY 200-day MA regime switch: go to CASH (or HALF exposure) in months where SPY is below its 200d MA.
        # The classic trend filter. But the flagship earns its HIGHEST Sharpe in bear months (buys cheap) — does
        # de-risking help or forfeit that? Walk-forward. ──
        import sys
        n_below = int((~bull_200.reindex(midx).fillna(True)).sum())
        print(f"\n=== SPY200_TEST (no save): de-risk when SPY < 200d MA ({n_below}/{len(midx)} months below) ===", flush=True)
        wins = [("FULL", None, None), ("ex-2020", "2021-01-31", None),
                ("H1 19-22", None, "2022-12-31"), ("H2 23-26", "2023-01-31", None)]
        arms = [("always invested", None), ("CASH when SPY<200MA", "cash"), ("HALF when SPY<200MA", "half")]
        print(f"  {'policy':24}" + "".join(f"{w[0]:>16}" for w in wins), flush=True)
        for lab, sw in arms:
            cells = []
            for _, sd, ed in wins:
                r = run(True, True, country_ok=_is_usca, value_key="upside_pb_60", spy200=sw, start_date=sd, end_date=ed)
                cells.append(f"{r['total']:>7.0f}% {r['sharpe']:.2f} {r['dd']:.0f}%")
            print(f"  {lab:24}" + "".join(f"{c:>16}" for c in cells), flush=True)
        sys.exit(0)

    if os.environ.get("REGIME_FACTOR"):
        # ── does a fundamental factor that's bad ON AVERAGE become GOOD in a specific market regime? Test each
        # quality gate WITHIN bull (SPY>10mo MA = risk-on) vs bear (SPY<10mo MA = risk-off) months. ──
        import sys
        spy_ma = spy_m.rolling(10, min_periods=3).mean()
        bull = set(midx[(spy_m >= spy_ma) & spy_ma.notna()])
        bear = set(midx[(spy_m < spy_ma) & spy_ma.notna()])
        gates = [("no gate", None), ("accruals", "accruals"), ("op_margin", "op_margin"), ("asset_turn", "asset_turn"),
                 ("current_ratio", "current_ratio"), ("net_cash", "net_cash"), ("inv_turn", "inv_turn"),
                 ("fcf_margin", "fcf_margin"), ("rd_intensity hi", "rd_intensity"), ("si LOW", "-si_days"), ("si HIGH", "si_days")]
        print(f"\n=== REGIME_FACTOR (no save): quality gates WITHIN market regimes ===", flush=True)
        print(f"regime months: BULL {len(bull)} | BEAR {len(bear)}", flush=True)
        for rlab, rset in [("BULL / risk-on", bull), ("BEAR / risk-off", bear)]:
            print(f"\n  --- {rlab} (n={len(rset)} months; total% compounded over regime months, Δ vs no-gate) ---", flush=True)
            base = None
            for glab, qg in gates:
                r = run(True, True, country_ok=_is_usca, value_key="upside_pb_60", quality_gate=qg, include_months=rset)
                if qg is None:
                    base = r["total"]
                tag = f"({r['total']-base:>+6.0f})" if (base is not None and qg is not None) else ""
                print(f"    {glab:18}{r['total']:>8.0f}%  Sh{r['sharpe']:>5.2f}  {tag}", flush=True)
        sys.exit(0)

    if os.environ.get("CAPTURE_SOONER"):
        # ── "capture the move SOONER" (user): high accel = the move already happened (Oil +62% -> pick fell).
        # Test entry rules that catch the sector EARLIER — inflection (accel rising), not-yet-extended (accel>0
        # but low momentum), cap the blow-offs (drop the 2 most-extended). On the ADAPTIVE flagship. WF. ──
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        arms = [("accel LEVEL (current)", dict()),
                ("accel INFLECTION (rising)", dict(sector_rule="accel_inflect")),
                ("EARLY (accel>0, not yet run)", dict(sector_rule="early")),
                ("CAP blow-offs (drop top-2 extended)", dict(sector_rule="accel_cap")),
                ("up_and_accel", dict(sector_rule="up_and_accel")),
                ("mom_x_accel blend", dict(sector_rule="mom_x_accel"))]
        print("\n=== CAPTURE_SOONER (honest 2016-2026): earlier sector-entry rules on the adaptive flagship ===", flush=True)
        print(f"  {'sector rule':38}{'FULL':>12}{'DD':>8}{'pre-2020':>10}{'Sharpe':>8}", flush=True)
        for lab, kw in arms:
            r = run(True, True, **base, **kw)
            rp = run(True, True, end_date="2019-12-31", **base, **kw)
            print(f"  {lab:38}{r['total']:>11.0f}%{r['dd']:>7.1f}%{rp['total']:>9.0f}%{r['sharpe']:>8.2f}", flush=True)
        sys.exit(0)

    if os.environ.get("NOCASH_TEST"):
        # ── "never sit in full cash" (user): full-cash month -> take large-cap; if all non-equity -> park in
        # the top bond ETF. Only fires the ~2 full-cash months. On the ADAPTIVE flagship. Honest 2016-2026. ──
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        for lab, kw in [("adaptive (cash months as-is)", dict()), ("adaptive + NO-CASH (bonds/large-cap)", dict(no_cash=True))]:
            r = run(True, True, **base, **kw)
            print(f"  {lab:38} FULL {r['total']:.0f}%  Sh{r['sharpe']}  DD{r['dd']}%  months {r['months']}", flush=True)
        sys.exit(0)

    if os.environ.get("REGIME_LAB"):
        # ── REGIME-DETECTION LAB (user's 4 frontiers): multi-signal, top-10 composition, hysteresis, vs the
        # current 12mo value/small switch. Honest 2016-2026 + the hostile years. Which detects the regime best? ──
        import sys
        from collections import defaultdict
        arms = [
            ("current: value/small 12mo", dict(regime_switch="either", regime_signal="multi")),
            ("value/small 12mo + 2mo hysteresis", dict(regime_switch="either", regime_lookback=12, regime_hyst=2)),
            ("MULTI (value+small+commodity)", dict(regime_switch="either", regime_signal="multi")),
            ("COMPOSITION (top-10 mega-growth share)", dict(regime_switch="either", regime_signal="compo")),
            ("COMPOSITION + hysteresis 2", dict(regime_switch="either", regime_signal="compo", regime_hyst=2)),
            ("COMPOSITION ∩ value/small", dict(regime_switch="either", regime_signal="compo+vs", regime_lookback=12)),
            ("MULTI + hysteresis 3", dict(regime_switch="either", regime_signal="multi", regime_hyst=3)),
        ]
        print("\n=== REGIME_LAB (honest 2016-2026): detection methods — FULL / DD / pre-2020 / 2018 / 2023 / Sharpe ===", flush=True)
        print(f"  {'detector':40}{'FULL':>11}{'DD':>8}{'pre20':>8}{'2018':>7}{'2023':>7}{'Shrp':>7}", flush=True)
        for lab, kw in arms:
            r = run(True, True, country_ok=_is_usca, **kw)
            rp = run(True, True, country_ok=_is_usca, end_date="2019-12-31", **kw)
            yr = defaultdict(lambda: 1.0)
            for d, rr in r.get("monthly", []):
                yr[d[:4]] *= (1 + rr)
            print(f"  {lab:40}{r['total']:>10.0f}%{r['dd']:>7.1f}%{rp['total']:>7.0f}%"
                  f"{(yr['2018']-1)*100:>6.0f}%{(yr['2023']-1)*100:>6.0f}%{r['sharpe']:>7.2f}", flush=True)
        sys.exit(0)

    if os.environ.get("MACRO_LAB"):
        # ── MACRO-LIQUIDITY REGIME LAB (user: "large fundamental element like interest rate, m2 should help us
        # with regime"). FRED net-liquidity + M2 + 10y-2y curve — ORTHOGONAL to the price-leadership detector.
        # Does credit/liquidity, which leads equity, dodge the hostile years (2018 −36%, 2023 −7%) the current
        # value/small/commodity detector eats? Honest 2016-2026 + year breakdown. ──
        import sys
        from collections import defaultdict
        arms = [
            ("BASELINE: multi (current default)", dict(regime_switch="either", regime_signal="multi")),
            ("MACRO alone (netliq+M2+curve)", dict(regime_switch="either", regime_signal="macro")),
            ("MACRO + 2mo hysteresis", dict(regime_switch="either", regime_signal="macro", regime_hyst=2)),
            ("multi + macro (OR: either risk-on)", dict(regime_switch="either", regime_signal="multi+macro")),
            ("multi & macro (AND: both agree)", dict(regime_switch="either", regime_signal="multi&macro")),
            ("SIX-signal majority (>=4/6)", dict(regime_switch="either", regime_signal="six")),
        ]
        print("\n=== MACRO_LAB (honest 2016-2026): macro-liquidity regime — FULL / DD / pre-2020 / 2018 / 2023 / Sharpe ===", flush=True)
        print(f"  {'detector':40}{'FULL':>11}{'DD':>8}{'pre20':>8}{'2018':>7}{'2023':>7}{'Shrp':>7}", flush=True)
        for lab, kw in arms:
            r = run(True, True, country_ok=_is_usca, **kw)
            rp = run(True, True, country_ok=_is_usca, end_date="2019-12-31", **kw)
            yr = defaultdict(lambda: 1.0)
            for d, rr in r.get("monthly", []):
                yr[d[:4]] *= (1 + rr)
            print(f"  {lab:40}{r['total']:>10.0f}%{r['dd']:>7.1f}%{rp['total']:>7.0f}%"
                  f"{(yr['2018']-1)*100:>6.0f}%{(yr['2023']-1)*100:>6.0f}%{r['sharpe']:>7.2f}", flush=True)
        # references: pure static core (never aggressive) and pure aggressive (always skip large-cap)
        for lab, kw in [("static CORE", dict()), ("static AGGRESSIVE", dict(largecap_mode="skip"))]:
            r = run(True, True, country_ok=_is_usca, **kw)
            rp = run(True, True, country_ok=_is_usca, end_date="2019-12-31", **kw)
            yr = defaultdict(lambda: 1.0)
            for d, rr in r.get("monthly", []):
                yr[d[:4]] *= (1 + rr)
            print(f"  {lab:40}{r['total']:>10.0f}%{r['dd']:>7.1f}%{rp['total']:>7.0f}%"
                  f"{(yr['2018']-1)*100:>6.0f}%{(yr['2023']-1)*100:>6.0f}%{r['sharpe']:>7.2f}", flush=True)
        sys.exit(0)

    if os.environ.get("MOMENTUM_BLEND"):
        # ── SECOND SLEEVE (user): a monthly MOMENTUM book (highest 6mo momentum, value-gates relaxed -> RKLB-style
        # names) run ALONGSIDE the value flagship and blended at the portfolio level. Value+momentum = the classic
        # uncorrelated pair. Two questions: (1) does any blend beat value-alone on return/Sharpe/DD? (2) does the
        # momentum book fill the scary <=2-name months (breadth insurance the user asked for)? Honest 2016-2026. ──
        import sys
        from collections import Counter
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        vtr, mtr = [], []
        val = run(True, True, trace=vtr, **base)
        mom = run(True, True, book="momentum", trace=mtr, **base)

        def bstats(series):
            s = np.asarray(series, dtype=float)
            eq = np.cumprod(1 + s); total = (eq[-1] - 1) * 100
            peak = np.maximum.accumulate(np.maximum(eq, 1.0)); dd = float((eq / peak - 1).min()) * 100
            sharpe = float(np.mean(s) / np.std(s) * np.sqrt(12)) if np.std(s) > 0 else 0.0
            return total, dd, sharpe

        def yrprod(pairs, yr):
            xs = [r for d, r in pairs if d[:4] == yr]
            return (float(np.prod([1 + r for r in xs]) - 1) * 100) if xs else 0.0

        vd = dict(val["monthly"]); md = dict(mom["monthly"])
        dates = sorted(set(vd) & set(md))
        vr = np.array([vd[d] for d in dates]); mr = np.array([md[d] for d in dates])
        corr = float(np.corrcoef(vr, mr)[0, 1])
        vt, vdd, vsh = bstats(vr); mt, mdd, msh = bstats(mr)
        print("\n=== MOMENTUM_BLEND (honest 2016-2026): value flagship + monthly momentum sleeve ===", flush=True)
        print(f"  value book    : {vt:>9.0f}%  DD{vdd:>6.1f}%  Sharpe {vsh:.2f}", flush=True)
        print(f"  momentum book : {mt:>9.0f}%  DD{mdd:>6.1f}%  Sharpe {msh:.2f}   (monthly corr value~mom = {corr:+.2f})", flush=True)
        print(f"  {'weight v/m':16}{'FULL':>11}{'DD':>8}{'pre20':>8}{'2018':>7}{'2023':>7}{'Shrp':>7}", flush=True)
        for w in (1.0, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.0):
            bl = w * vr + (1 - w) * mr
            bt, bdd, bsh = bstats(bl)
            pairs = list(zip(dates, bl))
            pre = float(np.prod([1 + r for d, r in pairs if d < "2020"]) - 1) * 100
            print(f"  {f'{w:.0%}/{1-w:.0%}':16}{bt:>10.0f}%{bdd:>7.1f}%{pre:>7.0f}%"
                  f"{yrprod(pairs, '2018'):>6.0f}%{yrprod(pairs, '2023'):>6.0f}%{bsh:>7.2f}", flush=True)

        # BREADTH: combined distinct holdings/month (value names ∪ momentum names) vs value-alone — the user's fear
        vpick = {t["date"]: [p["ticker"] for p in t["picks"] if p.get("ret") is not None] for t in vtr}
        mpick = {t["date"]: [p["ticker"] for p in t["picks"] if p.get("ret") is not None] for t in mtr}
        cv = Counter(); cb = Counter()
        for d in sorted(set(vpick) | set(mpick)):
            if d in vpick:
                cv[min(len(vpick[d]), 10)] += 1
            cb[min(len(set(vpick.get(d, [])) | set(mpick.get(d, []))), 10)] += 1
        thin_v = sum(c for k, c in cv.items() if k <= 2); thin_b = sum(c for k, c in cb.items() if k <= 2)
        one_v = cv.get(1, 0); one_b = cb.get(1, 0)
        print(f"\n  BREADTH (concentration fear): <=2-holding months  value-alone {thin_v} (single-name {one_v})  ->  "
              f"value+momentum {thin_b} (single-name {one_b})   of {sum(cv.values())} months", flush=True)
        sys.exit(0)

    if os.environ.get("CONC_LEV_LAB"):
        # ── RETURN-ADDITIVE knobs (user 'do it', tasks #112/#113/#114): re-test on the HONEST 2016-2026 base
        # (concentration.md's top5_div4x=+221pp was on the STALE 269% pre-multi config; must re-measure vs 29473%).
        #   (1) CONCENTRATION: fewer sectors (top_n) x steeper conviction (conv)
        #   (2) LEVERAGE: scale the whole book (lev); prior sweep 1.5x~doubles, 2x=ruin
        #   (3) REGIME-SCALED concentration: top-N tight when our factor leads, wide when it doesn't (conc_regime)
        # Snapshot the baseline first (HARD RULE). Columns FULL / DD / pre-2020 / 2018 / 2023 / Sharpe. ──
        import sys
        from collections import defaultdict
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _yr(pairs, yr):
            xs = [r for d, r in pairs if d[:4] == yr]
            return (float(np.prod([1 + r for r in xs]) - 1) * 100) if xs else 0.0
        def _pre(pairs):
            return float(np.prod([1 + r for d, r in pairs if d < "2020"]) - 1) * 100
        def _row(lab, kw):
            r = run(True, True, **base, **kw)
            pr = r.get("monthly", [])
            print(f"  {lab:34}{r['total']:>10.0f}%{r['dd']:>8.1f}%{_pre(pr):>8.0f}%"
                  f"{_yr(pr,'2018'):>7.0f}%{_yr(pr,'2023'):>7.0f}%{r['sharpe']:>7.2f}", flush=True)
            return r
        hdr = f"  {'arm':34}{'FULL':>11}{'DD':>8}{'pre20':>8}{'2018':>7}{'2023':>7}{'Shrp':>7}"
        print("\n=== CONC_LEV_LAB (honest 2016-2026): concentration + leverage + regime-scaled concentration ===", flush=True)
        print("\n--- (1) CONCENTRATION: sectors (top_n) x conviction weight (conv) ---", flush=True)
        print(hdr, flush=True)
        _row("BASELINE top10 div2x (default)", dict())
        _row("top7  div2x", dict(top_n=7))
        _row("top5  div2x", dict(top_n=5))
        _row("top5  div4x", dict(top_n=5, conv=4.0))
        _row("top3  div2x", dict(top_n=3))
        _row("top3  div4x", dict(top_n=3, conv=4.0))
        _row("top10 div4x (conviction only)", dict(conv=4.0))
        print("\n--- (2) LEVERAGE: scale the whole book (honest DD; 2x historically = ruin) ---", flush=True)
        print(hdr, flush=True)
        for L in (1.0, 1.25, 1.5, 1.75, 2.0):
            _row(f"lev {L:.2f}x (top10 div2x)", dict(lev=L))
        print("\n--- (3) REGIME-SCALED concentration (conc_regime = (tight_riskon, wide_riskoff)) ---", flush=True)
        print(hdr, flush=True)
        _row("regime 3/8 (tight-on / wide-off)", dict(conc_regime=(3, 8)))
        _row("regime 3/10", dict(conc_regime=(3, 10)))
        _row("regime 5/10", dict(conc_regime=(5, 10)))
        _row("regime 5/10 + div4x", dict(conc_regime=(5, 10), conv=4.0))
        print("\n--- (4) STACKS: best concentration + leverage together ---", flush=True)
        print(hdr, flush=True)
        _row("top5 div4x + lev1.5x", dict(top_n=5, conv=4.0, lev=1.5))
        _row("top5 div4x + lev1.25x", dict(top_n=5, conv=4.0, lev=1.25))
        _row("regime 3/8 + div4x + lev1.5x", dict(conc_regime=(3, 8), conv=4.0, lev=1.5))
        sys.exit(0)

    if os.environ.get("DEPLOY_LAB"):
        # ── FOLLOW-UP (user 'do it'): CONC_LEV_LAB showed fewer-sectors DESTROYS return but STEEPER A/D-divergence
        # CONVICTION (top10 div4x) beat baseline on return AND Sharpe AND DD. (a) find the conviction optimum (is it
        # monotonic = overfit-suspect, or does it peak?), (b) stack the best conviction with mild leverage, (c) the
        # STALE-BOOK DRIFT study (user's own insight): rank on earnings-accrued book instead of raw quarterly book.
        # Honest 2016-2026. Columns FULL / DD / pre-2020 / 2018 / 2023 / Sharpe. ──
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _yr(pairs, yr):
            xs = [r for d, r in pairs if d[:4] == yr]
            return (float(np.prod([1 + r for r in xs]) - 1) * 100) if xs else 0.0
        def _pre(pairs):
            return float(np.prod([1 + r for d, r in pairs if d < "2020"]) - 1) * 100
        def _row(lab, kw):
            r = run(True, True, **base, **kw)
            pr = r.get("monthly", [])
            print(f"  {lab:34}{r['total']:>11.0f}%{r['dd']:>8.1f}%{_pre(pr):>8.0f}%"
                  f"{_yr(pr,'2018'):>7.0f}%{_yr(pr,'2023'):>7.0f}%{r['sharpe']:>7.2f}", flush=True)
            return r
        hdr = f"  {'arm':34}{'FULL':>11}{'DD':>8}{'pre20':>8}{'2018':>7}{'2023':>7}{'Shrp':>7}"
        print("\n=== DEPLOY_LAB (honest 2016-2026): conviction optimum + leverage stack + stale-book drift ===", flush=True)
        print("\n--- (a) CONVICTION SWEEP (top10, A/D-divergence weight) — peak or monotonic? ---", flush=True)
        print(hdr, flush=True)
        for C in (2.0, 3.0, 4.0, 5.0, 6.0, 8.0):
            _row(f"div{C:.0f}x", dict(conv=C))
        print("\n--- (b) best conviction + leverage dial (Sharpe-invariant under lev) ---", flush=True)
        print(hdr, flush=True)
        _row("div4x + lev1.25x", dict(conv=4.0, lev=1.25))
        _row("div4x + lev1.5x", dict(conv=4.0, lev=1.5))
        print("\n--- (c) STALE-BOOK DRIFT (rank on earnings-accrued book vs raw quarterly book) ---", flush=True)
        print(hdr, flush=True)
        pb = pb_raw;    _row("BASELINE raw P/B (div2x)", dict(conv=2.0))
        pb = pb_drift;  _row("drift-adjusted (full)", dict(conv=2.0))
        pb = pb_trap;   _row("drift: loss-maker penalty only", dict(conv=2.0))
        pb = pb_hidden; _row("drift: profitable discount only", dict(conv=2.0))
        print("  (stale-book drift on the div4x base:)", flush=True)
        pb = pb_raw;    _row("BASELINE div4x (raw P/B)", dict(conv=4.0))
        pb = pb_drift;  _row("drift-adjusted + div4x", dict(conv=4.0))
        pb = pb_drift   # restore the new default (drift)
        sys.exit(0)

    if os.environ.get("ANALYST_OVERLAY_LAB"):
        # Does analyst data add value as an ADDITIVE OVERLAY on the REAL deployed flagship (drift + tl_rsi +
        # div4x + regime), rather than as a substitute value-key/entry (which loses, see ANALYST_LAB)? Tests
        # no_downgrade as a VETO and analyst-upside as a cheapest-P/B TIE-BREAK, at the current 95% coverage.
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", conv=4.0, entry="tl_rsi")
        print("\n===== ANALYST_OVERLAY_LAB (additive on deployed flagship) =====", flush=True)
        for lab, ov in [("deployed (no overlay)", ""), ("+ VETO at/above-target", "vetoabove"),
                        ("+ no_downgrade VETO", "veto"), ("+ upside TIE-BREAK", "tiebreak"),
                        ("+ veto + tiebreak", "veto_tiebreak")]:
            if ov:
                os.environ["ANALYST_OVERLAY"] = ov
            else:
                os.environ.pop("ANALYST_OVERLAY", None)
            r = run(True, True, **base)
            print(f"  {lab:24} TOTAL {r['total']:+,.0f}%  Sharpe {r['sharpe']:.2f}  DD {r['dd']:.1f}%", flush=True)
        os.environ.pop("ANALYST_OVERLAY", None)
        sys.exit(0)

    if os.environ.get("ANALYST_LAB"):
        # Coverage/staleness dial for the analyst implied-upside signal. Coverage is source-capped ~70%
        # (Benzinga tracks only ~70% of our small-cap picks; EODHD adds ~nothing). Widening the freshness
        # window is the only PIT-safe lever: 180d→365d lifts pick-month fill 53%→60% (measured). This tests
        # whether wider = better return or just stale noise. Run at ANALYST_STALE_DAYS=180/365/730.
        import sys
        sd = os.environ.get("ANALYST_STALE_DAYS", "180")
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", conv=4.0, entry="tl_rsi")
        print(f"\n===== ANALYST_LAB  stale_days={sd} =====", flush=True)
        for lab, kw in [("drift (deploy default)", dict()),
                        ("upside PURE (target/price gap)", dict(value_key="upside")),
                        ("upside_pb_60 (analyst blend)", dict(value_key="upside_pb_60")),
                        ("no_downgrade (rating-action)", dict(entry="no_downgrade"))]:
            r = run(True, True, **{**base, **kw})   # kw overrides base (e.g. entry=no_downgrade)
            print(f"  {lab:30} TOTAL {r['total']:+,.0f}%  Sharpe {r['sharpe']:.2f}  DD {r['dd']:.1f}%", flush=True)
        sys.exit(0)

    if os.environ.get("VERIFY_DD"):
        # ── VERIFY (user: 'you likely did it wrong or did not have all the data' + 'when is the 60% drawdown').
        # Run the DEPLOYED flagship configs on the CURRENT candle depth and dump: window span, total/CAGR/Sharpe,
        # and the MONTH-END-marked max drawdown with its PEAK->TROUGH dates + the worst months around the trough,
        # plus per-year returns. If the trough lands on a known crash (2020-03 COVID / 2022 bear) the -60% is real
        # market P&L, not a bug. Compares FULL (2016-2026, trades through 2020) vs POST-2020-only (starts at the
        # bottom) to show the -23% vs -60% gap is the WINDOW, not the code. ──
        import sys
        def _curve(pr):
            ds = [d for d, _ in pr]; xs = [x for _, x in pr]
            eq = np.cumprod([1.0 + x for x in xs]); pk = np.maximum.accumulate(eq)
            dd = eq / pk - 1.0
            itr = int(np.argmin(dd)); ipk = int(np.argmax(eq[:itr + 1])) if itr > 0 else 0
            return ds, xs, eq, dd, ipk, itr
        def _peryear(pr):
            yr = {}
            for d, x in pr:
                yr[d[:4]] = yr.get(d[:4], 1.0) * (1.0 + x)
            return {y: (v - 1.0) * 100 for y, v in sorted(yr.items())}
        base = dict(country_ok=_is_usca)
        configs = [
            ("drift + div4x + regime (DEPLOY default)", dict(regime_switch="either", regime_signal="multi", conv=4.0)),
            ("drift + div4x (no regime)",               dict(conv=4.0)),
            ("drift + div4x + tl_rsi entry",            dict(regime_switch="either", regime_signal="multi", conv=4.0, entry="tl_rsi")),
        ]
        for lab, kw in configs:
            r = run(True, True, **base, **kw)
            pr = r["monthly"]
            ds, xs, eq, dd, ipk, itr = _curve(pr)
            yrs = (pd.Timestamp(ds[-1]) - pd.Timestamp(ds[0])).days / 365.25
            cagr = (eq[-1] ** (1 / yrs) - 1) * 100 if yrs > 0 else float("nan")
            print(f"\n===== {lab} =====", flush=True)
            print(f"  window {ds[0]} .. {ds[-1]}  ({len(ds)} months, {yrs:.1f} yrs)", flush=True)
            print(f"  TOTAL {r['total']:+,.0f}%   CAGR {cagr:+.1f}%/yr   Sharpe {r['sharpe']:.2f}   "
                  f"run().dd(month-end) {r['dd']:.1f}%", flush=True)
            print(f"  >>> MAX MONTH-END DRAWDOWN {dd[itr]*100:+.1f}%   PEAK {ds[ipk]} -> TROUGH {ds[itr]}", flush=True)
            print("  worst 8 single months:", flush=True)
            order = sorted(range(len(xs)), key=lambda k: xs[k])[:8]
            for k in sorted(order):
                print(f"     {ds[k]}  {xs[k]*100:+7.1f}%   (running DD {dd[k]*100:+6.1f}%)", flush=True)
            print("  per-year returns:", flush=True)
            print("     " + "  ".join(f"{y}:{v:+.0f}%" for y, v in _peryear(pr).items()), flush=True)
        sys.exit(0)

    if os.environ.get("ENTRY_DIV_LAB"):
        # ── (A) ENTRY-TIMING (#110): time the value pick on the stock's OWN RSI(10) — oversold gate/pref, dip-in-
        # uptrend, and a BUY-STRENGTH anti-control (memory entry-signal-value-pick says confirmation SUBTRACTS).
        # (B) DOWNSIDE DIVERSIFICATION diagnostic (user idea): the Sortino-analog for diversification — DDR =
        # avg(downside-dev) / basket-downside-dev, and downside Effective-N (participation ratio of the down-month
        # correlation eigenvalues), on the flagship's held basket each month. Honest 2016-2026, div4x+drift base. ──
        import sys
        import numpy as _np
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _yr(pairs, yr):
            xs = [r for d, r in pairs if d[:4] == yr]
            return (float(_np.prod([1 + r for r in xs]) - 1) * 100) if xs else 0.0
        def _pre(pairs):
            return float(_np.prod([1 + r for d, r in pairs if d < "2020"]) - 1) * 100
        def _row(lab, kw):
            r = run(True, True, **base, **kw)
            pr = r.get("monthly", [])
            print(f"  {lab:34}{r['total']:>11.0f}%{r['dd']:>8.1f}%{_pre(pr):>8.0f}%"
                  f"{_yr(pr,'2018'):>7.0f}%{_yr(pr,'2023'):>7.0f}%{r['sharpe']:>7.2f}", flush=True)
            return r
        hdr = f"  {'arm':34}{'FULL':>11}{'DD':>8}{'pre20':>8}{'2018':>7}{'2023':>7}{'Shrp':>7}"
        print("\n=== ENTRY_DIV_LAB (honest 2016-2026, div4x+drift base) ===", flush=True)
        print("\n--- (A) ENTRY-TIMING: RSI(10) of the value pick's own price (among the 5 cheapest) ---", flush=True)
        print(hdr, flush=True)
        _row("BASELINE (cheapest, no timing)", dict())
        for _e in ("oversold_gate", "oversold_pref", "dip", "strength"):
            _row(f"entry={_e}", dict(entry=_e))

        print("\n--- (B) DOWNSIDE DIVERSIFICATION of the flagship basket (Sortino-analog) ---", flush=True)
        tr = []
        run(True, True, trace=tr, **base)
        def _basket_div(held, date):
            win = smret_m.loc[:date]
            win = win.iloc[-24:] if len(win) > 24 else win
            cols = [h for h in held if h in win.columns]
            sub = win[cols].dropna(how="all")
            if sub.shape[1] < 2 or sub.shape[0] < 6:
                return (1.0, float(max(1, sub.shape[1])))
            R = sub.fillna(0.0).values
            sd = _np.array([_np.std(R[:, j][R[:, j] < 0]) if (R[:, j] < 0).sum() > 1 else _np.std(R[:, j])
                            for j in range(R.shape[1])])
            b = R.mean(axis=1); down = b < 0
            sdb = _np.std(b[down]) if down.sum() > 1 else _np.std(b)
            ddr = float(_np.mean(sd) / sdb) if sdb > 0 else 1.0
            Rd = R[down] if down.sum() >= 4 else R
            try:
                C = _np.nan_to_num(_np.corrcoef(Rd, rowvar=False), nan=0.0)
                ev = _np.linalg.eigvalsh(C); ev = ev[ev > 0]
                enb = float((ev.sum() ** 2) / (ev ** 2).sum()) if ev.size else 1.0
            except Exception:
                enb = 1.0
            return (ddr, enb)
        rows = []
        for t in tr:
            held = [p["ticker"] for p in t["picks"] if p.get("ret") is not None]
            ddr, enb = _basket_div(held, pd.Timestamp(t["date"]))
            rows.append((t["date"], len(held), ddr, enb, t.get("basket_ret")))
        ddrs = _np.array([r[2] for r in rows]); enbs = _np.array([r[3] for r in rows])
        ns = _np.array([r[1] for r in rows]); brets = _np.array([(r[4] if r[4] is not None else _np.nan) for r in rows])
        thin = ns <= 2
        print(f"  months traced        : {len(rows)}", flush=True)
        print(f"  avg holdings/month   : {ns.mean():.1f}   (median {int(_np.median(ns))})", flush=True)
        print(f"  DDR  avg / min / p25 : {ddrs.mean():.2f} / {ddrs.min():.2f} / {_np.percentile(ddrs,25):.2f}   (1.0 = no downside diversification)", flush=True)
        print(f"  down-ENB avg / min   : {enbs.mean():.2f} / {enbs.min():.2f}   (effective independent bets in a crash; nominal = {ns.mean():.1f})", flush=True)
        print(f"  thin months (<=2)    : {int(thin.sum())}   their DDR avg {ddrs[thin].mean() if thin.any() else float('nan'):.2f}  vs non-thin {ddrs[~thin].mean():.2f}", flush=True)
        # does LOW downside-diversification predict a WORSE month? (corr of DDR with same-month basket return)
        _m = ~_np.isnan(brets)
        if _m.sum() > 5:
            print(f"  corr(DDR, basket_ret): {float(_np.corrcoef(ddrs[_m], brets[_m])[0,1]):+.2f}   (>0 => more-diversified months returned more)", flush=True)
        # worst 6 DDR months (the fake-diversification / all-sink-together months)
        worst = sorted(rows, key=lambda r: r[2])[:6]
        print("  lowest-DDR months (all-sink-together risk):", flush=True)
        for d, n, ddr, enb, br in worst:
            print(f"    {d}  n={n:>2}  DDR={ddr:.2f}  down-ENB={enb:.2f}  ret={('%+.1f%%'%(br*100)) if br is not None else 'NA'}", flush=True)
        sys.exit(0)

    if os.environ.get("DRIFT_SIZE_LAB"):
        # ── NEW IDEA (return-additive): SIZE by drift magnitude — bet harder on names whose stale quarterly book
        # most UNDERSTATES value (earnings accrued since filing => hidden-cheap), lighter on drift-flagged traps.
        # Extends the proven stale-book-drift SELECTION win to POSITION SIZING. div4x+drift base. Honest 2016-2026. ──
        import sys
        import numpy as _np
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _yr(pairs, yr):
            xs = [r for d, r in pairs if d[:4] == yr]
            return (float(_np.prod([1 + r for r in xs]) - 1) * 100) if xs else 0.0
        def _pre(pairs):
            return float(_np.prod([1 + r for d, r in pairs if d < "2020"]) - 1) * 100
        def _row(lab, kw):
            r = run(True, True, **base, **kw)
            pr = r.get("monthly", [])
            print(f"  {lab:34}{r['total']:>11.0f}%{r['dd']:>8.1f}%{_pre(pr):>8.0f}%"
                  f"{_yr(pr,'2018'):>7.0f}%{_yr(pr,'2023'):>7.0f}%{r['sharpe']:>7.2f}", flush=True)
            return r
        print("\n=== DRIFT_SIZE_LAB (honest 2016-2026, div4x+drift base): size by book-drift magnitude ===", flush=True)
        print(f"  {'arm':34}{'FULL':>11}{'DD':>8}{'pre20':>8}{'2018':>7}{'2023':>7}{'Shrp':>7}", flush=True)
        _row("BASELINE (conviction sizing)", dict())
        _row("size=drift (k2)", dict(size_mode="drift"))
        _row("size=drift_steep (k4)", dict(size_mode="drift_steep"))
        sys.exit(0)

    if os.environ.get("FACTOR_BAKEOFF"):
        # ── Finviz factor zoo (user): bake off every FUNDAMENTAL selector we have PIT data for, each as the
        # within-cohort pick on the honest div4x+drift base. Value ratios, quality (ROE/ROA/GPA), improving-quality,
        # growth (revenue), premium-normalized fair value. The TA zoo (RSI/MA/pattern/ATR/beta) is skipped — already
        # refuted (indicator-bakeoff). Objective = ABSOLUTE return per return-priority. ──
        import sys
        import numpy as _np
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _yr(pairs, yr):
            xs = [r for d, r in pairs if d[:4] == yr]
            return (float(_np.prod([1 + r for r in xs]) - 1) * 100) if xs else 0.0
        def _pre(pairs):
            return float(_np.prod([1 + r for d, r in pairs if d < "2020"]) - 1) * 100
        def _row(lab, kw):
            try:
                r = run(True, True, **base, **kw)
            except Exception as e:
                print(f"  {lab:30}  ERROR {type(e).__name__}: {e}", flush=True); return None
            pr = r.get("monthly", [])
            print(f"  {lab:30}{r['total']:>11.0f}%{r['dd']:>8.1f}%{_pre(pr):>8.0f}%"
                  f"{_yr(pr,'2018'):>7.0f}%{_yr(pr,'2023'):>7.0f}%{r['sharpe']:>7.2f}", flush=True)
            return r
        print("\n=== FACTOR_BAKEOFF (honest 2016-2026, div4x+drift base): fundamental selectors ===", flush=True)
        print(f"  {'selector (value_key)':30}{'FULL':>11}{'DD':>8}{'pre20':>8}{'2018':>7}{'2023':>7}{'Shrp':>7}", flush=True)
        for lab, vk in [
            ("pb  (FLAGSHIP, drift)", "pb"), ("pe_ttm", "pe_ttm"), ("ps_ttm", "ps_ttm"),
            ("evebit_ttm", "evebit_ttm"), ("fcfy_ttm", "fcfy_ttm"), ("pb_roe (=P/E proxy)", "pb_roe"),
            ("peg (P/E / 1y growth)", "peg"), ("peg3 (P/E / 3y CAGR)", "peg3"),
            ("roe_gate (quality gate)", "roe_gate"), ("gpa_gate (gross-prof gate)", "gpa_gate"),
            ("pb_prof (cheap among profitable)", "pb_prof"), ("justified (P/B vs ROE-g)", "justified"),
            ("residual (below P/B~ROE line)", "residual"), ("resid_rk (robust)", "resid_rk"),
            ("upside (analyst target)", "upside"), ("upside_pb_60 (blend)", "upside_pb_60")]:
            _row(lab, dict(value_key=vk))
        sys.exit(0)

    if os.environ.get("PEG_LAB"):
        # ── PEG gauntlet (user 2026-09-23 "try the peg ratio"). A/B on the REAL DEPLOYED flagship base
        # (div4x conv=4.0 + drift + regime + tl_rsi entry tilt, ~215k), NOT the de-tuned no-entry base. Because a
        # `value_key` branch BYPASSES the entry tilt, PEG is tested the CORRECT way: as the pool-RANKING gate
        # (rank_panel=) that the tl_rsi entry then times among — so it stacks with, not replaces, the deployed
        # entry logic. Controls: pure peg3 value_key (no entry) + peg3-pool ranked by raw P/B (isolate the
        # profitable-3yr restriction from the growth-adjustment). FULL / OOS2020+ / cost / per-year. ──
        import sys
        import numpy as _np
        FLAG = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", conv=4.0, entry="tl_rsi")
        peg3_pool_pb_panel = pb.where(peg3_ttm.notna())   # raw P/B, masked to the PEG3-eligible (profitable-3yr) pool
        def _yr(pairs, yr):
            xs = [r for d, r in pairs if d[:4] == yr]
            return (float(_np.prod([1 + r for r in xs]) - 1) * 100) if xs else 0.0
        # (label, kwargs) on the deployed flagship base
        ROWS = [
            ("FLAGSHIP pb+tl_rsi", dict()),                                  # the real deployed flagship
            ("peg3-gate + tl_rsi", dict(rank_panel=peg3_ttm)),              # PEG3 ranks pool, tl_rsi times it
            ("peg1-gate + tl_rsi", dict(rank_panel=peg_ttm)),
            ("peg3pool-pb + tl_rsi", dict(rank_panel=peg3_pool_pb_panel)),   # same pool, ranked by raw P/B
            ("peg3 value_key (no entry)", dict(value_key="peg3", entry=None)),  # pure selector, tilt off
        ]
        def _R(kw):
            return run(True, True, **{**FLAG, **kw})
        print("\n=== PEG_LAB (honest 2016-2026): PEG on the DEPLOYED flagship (conv4+drift+regime+tl_rsi) ===", flush=True)
        res = {lab: _R(kw) for lab, kw in ROWS}
        print(f"\n  {'variant':26}{'FULL':>11}{'OOS20+':>10}{'+25bps':>9}{'+50bps':>9}{'DD':>8}{'Shrp':>7}", flush=True)
        for lab, kw in ROWS:
            r = res[lab]
            oos = _R({**kw, "start_date": "2020-01-01"})
            c25 = _R({**kw, "cost_bps": 25}); c50 = _R({**kw, "cost_bps": 50})
            print(f"  {lab:26}{r['total']:>11.0f}%{oos['total']:>9.0f}%{c25['total']:>8.0f}%"
                  f"{c50['total']:>8.0f}%{r['dd']:>7.1f}%{r['sharpe']:>7.2f}", flush=True)
        yrs = sorted({d[:4] for d, _ in res["FLAGSHIP pb+tl_rsi"]["monthly"]})
        print(f"\n  per-yr %  " + "".join(f"{y[2:]:>6}" for y in yrs), flush=True)
        for lab, kw in ROWS:
            pr = res[lab]["monthly"]
            print(f"  {lab[:20]:20}" + "".join(f"{_yr(pr,y):>6.0f}" for y in yrs), flush=True)
        sys.exit(0)

    if os.environ.get("SORTINO_LAB"):
        # ── SortinoRSI ([[sortinorsitechnique]]) ported to the flagship as an ENTRY tilt (user 2026-09-23 "try
        # applying it to the flagship"). The standalone is a breadth-driven dip-in-uptrend timer; here it TIMES the
        # entry among the top-5 cheapest-P/B value names instead of tl_rsi. A/B on the REAL DEPLOYED base
        # (conv=4.0 + drift + regime), varying only the entry rule, so it's measured against the deployed flagship
        # (pb + tl_rsi) — same discipline as PEG_LAB. sortino_rsi = deepest-dip among armed+green; sortino_gate =
        # cheapest armed+green. FULL / OOS2020+ / cost / DD / Sharpe / per-year. ──
        import sys
        import numpy as _np
        FLAG = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", conv=4.0)
        def _yr(pairs, yr):
            xs = [r for d, r in pairs if d[:4] == yr]
            return (float(_np.prod([1 + r for r in xs]) - 1) * 100) if xs else 0.0
        ROWS = [
            ("FLAGSHIP pb+tl_rsi", dict(entry="tl_rsi")),
            ("cheapest (no entry)", dict(entry=None)),
            ("sortino_rsi (deep dip)", dict(entry="sortino_rsi")),
            ("sortino_gate (cheap a+g)", dict(entry="sortino_gate")),
        ]
        def _R(kw):
            return run(True, True, **{**FLAG, **kw})
        print("\n=== SORTINO_LAB (honest 2016-2026): SortinoRSI as flagship entry (conv4+drift+regime) ===", flush=True)
        res = {lab: _R(kw) for lab, kw in ROWS}
        print(f"\n  {'variant':26}{'FULL':>11}{'OOS20+':>10}{'+25bps':>9}{'+50bps':>9}{'DD':>8}{'Shrp':>7}", flush=True)
        for lab, kw in ROWS:
            r = res[lab]
            oos = _R({**kw, "start_date": "2020-01-01"})
            c25 = _R({**kw, "cost_bps": 25}); c50 = _R({**kw, "cost_bps": 50})
            print(f"  {lab:26}{r['total']:>11.0f}%{oos['total']:>9.0f}%{c25['total']:>8.0f}%"
                  f"{c50['total']:>8.0f}%{r['dd']:>7.1f}%{r['sharpe']:>7.2f}", flush=True)
        yrs = sorted({d[:4] for d, _ in res["FLAGSHIP pb+tl_rsi"]["monthly"]})
        print(f"\n  per-yr %  " + "".join(f"{y[2:]:>6}" for y in yrs), flush=True)
        for lab, kw in ROWS:
            pr = res[lab]["monthly"]
            print(f"  {lab[:20]:20}" + "".join(f"{_yr(pr,y):>6.0f}" for y in yrs), flush=True)
        sys.exit(0)

    if os.environ.get("EVENT_LAB"):
        # ── Finviz EVENT & PATTERN signals (user) as tilts on the value pick (among the 5 cheapest): analyst
        # Upgrades/Downgrades (dated 2011+), Insider open-market buying (SEC Form345, 2020+), 52w-Low/New-High
        # (Finviz New Low/High), volatility SQUEEZE (wedge/triangle proxy). Discretionary shapes (H&S) can't be
        # detected reliably -> proxied. Prior is low (short-horizon signals on a monthly value book) but test it. ──
        import sys
        import numpy as _np
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _yr(pairs, yr):
            xs = [r for d, r in pairs if d[:4] == yr]
            return (float(_np.prod([1 + r for r in xs]) - 1) * 100) if xs else 0.0
        def _pre(pairs):
            return float(_np.prod([1 + r for d, r in pairs if d < "2020"]) - 1) * 100
        def _row(lab, kw):
            try:
                r = run(True, True, **base, **kw)
            except Exception as e:
                print(f"  {lab:30}  ERROR {type(e).__name__}: {e}", flush=True); return None
            pr = r.get("monthly", [])
            print(f"  {lab:30}{r['total']:>11.0f}%{r['dd']:>8.1f}%{_pre(pr):>8.0f}%"
                  f"{_yr(pr,'2018'):>7.0f}%{_yr(pr,'2023'):>7.0f}%{r['sharpe']:>7.2f}", flush=True)
            return r
        # coverage report so we know how much of the window each event signal actually informs
        print("\n=== EVENT_LAB (honest 2016-2026, div4x+drift base): Finviz event & pattern tilts ===", flush=True)
        print(f"  coverage: upgrades {100*net_upg_m.notna().mean().mean():.0f}% | insider {100*insider_m.notna().mean().mean():.0f}%"
              f" | 52w-low {100*near_low_m.notna().mean().mean():.0f}% | squeeze {100*squeeze_m.notna().mean().mean():.0f}%", flush=True)
        print(f"  {'tilt':30}{'FULL':>11}{'DD':>8}{'pre20':>8}{'2018':>7}{'2023':>7}{'Shrp':>7}", flush=True)
        _row("BASELINE (cheapest, no tilt)", dict())
        for _e in ("upgraded", "no_downgrade", "insider", "nearlow", "newhigh", "squeeze"):
            _row(f"tilt={_e}", dict(entry=_e))
        sys.exit(0)

    if os.environ.get("TREND_LAB"):
        # ── Finviz TRENDLINE + DOUBLE-BOTTOM patterns (user) as tilts on the value pick, + re-confirm no_downgrade
        # (the one event tilt that added return) with a sub-period read. div4x+drift base. Honest 2016-2026. ──
        import sys
        import numpy as _np
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _yr(pairs, yr):
            xs = [r for d, r in pairs if d[:4] == yr]
            return (float(_np.prod([1 + r for r in xs]) - 1) * 100) if xs else 0.0
        def _pre(pairs):
            return float(_np.prod([1 + r for d, r in pairs if d < "2020"]) - 1) * 100
        def _post(pairs):
            return float(_np.prod([1 + r for d, r in pairs if d >= "2022"]) - 1) * 100
        def _row(lab, kw):
            try:
                r = run(True, True, **base, **kw)
            except Exception as e:
                print(f"  {lab:26}  ERROR {type(e).__name__}: {e}", flush=True); return None
            pr = r.get("monthly", [])
            print(f"  {lab:26}{r['total']:>11.0f}%{r['dd']:>8.1f}%{_pre(pr):>8.0f}%{_post(pr):>9.0f}%"
                  f"{_yr(pr,'2018'):>7.0f}%{_yr(pr,'2023'):>7.0f}%{r['sharpe']:>7.2f}", flush=True)
            return r
        print("\n=== TREND_LAB (honest 2016-2026, div4x+drift base): trendline + double-bottom + no_downgrade ===", flush=True)
        print(f"  coverage: tl_resid {100*tl_resid_m.notna().mean().mean():.0f}% | dbot {100*dbot_m.notna().mean().mean():.0f}%", flush=True)
        print(f"  {'tilt':26}{'FULL':>11}{'DD':>8}{'pre20':>8}{'post22':>9}{'2018':>7}{'2023':>7}{'Shrp':>7}", flush=True)
        _row("BASELINE (no tilt)", dict())
        _row("tilt=tl_support", dict(entry="tl_support"))
        _row("tilt=tl_break", dict(entry="tl_break"))
        _row("tilt=dbot (double bottom)", dict(entry="dbot"))
        _row("tilt=no_downgrade", dict(entry="no_downgrade"))
        sys.exit(0)

    if os.environ.get("TL_VERIFY"):
        # ── tl_support looked spectacular (112950%/Sh1.93) but pre-2020-loaded. VERIFY robustness: per-year
        # baseline vs tl_support, and a true OUT-OF-SAMPLE 2020-start run (trade only 2020-2026). If the edge is
        # only pre-2020 it's dead; if it holds trading forward from 2020 it's real. ──
        import sys
        import numpy as _np
        from collections import defaultdict
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _peryear(r):
            yr = defaultdict(lambda: 1.0)
            for d, rr in r.get("monthly", []):
                yr[d[:4]] *= (1 + rr)
            return {y: (v - 1) * 100 for y, v in yr.items()}
        b = run(True, True, **base); s = run(True, True, **base, entry="tl_support")
        yb, ys = _peryear(b), _peryear(s)
        print("\n=== TL_VERIFY: per-year baseline vs tl_support (which years drive it?) ===", flush=True)
        print(f"  {'year':6}{'baseline':>12}{'tl_support':>14}{'diff':>10}", flush=True)
        for y in sorted(set(yb) | set(ys)):
            d = ys.get(y, 0) - yb.get(y, 0)
            print(f"  {y:6}{yb.get(y,0):>11.0f}%{ys.get(y,0):>13.0f}%{d:>+9.0f}%", flush=True)
        print("\n  OUT-OF-SAMPLE (trade only 2020-01+ forward):", flush=True)
        for lab, kw in [("baseline 2020+", dict()), ("tl_support 2020+", dict(entry="tl_support"))]:
            r = run(True, True, **base, start_date="2020-01-01", **kw)
            print(f"    {lab:20}{r['total']:>11.0f}%  DD{r['dd']:>6.1f}%  Sharpe {r['sharpe']:.2f}", flush=True)
        sys.exit(0)

    if os.environ.get("TL_ROBUST"):
        # ── FINAL GATE before wiring tl_support: is it robust to the trendline LOOKBACK (6/9/12mo) and the cheap-
        # cohort size K (3/5/8)? If it wins across all, it's structural; if only at 9mo/K5 it's overfit. Also the
        # OUT-OF-SAMPLE 2020+ for each. div4x+drift base, honest 2016-2026. ──
        import sys
        import numpy as _np
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _row(lab, kw):
            r = run(True, True, **base, **kw)
            ro = run(True, True, **base, start_date="2020-01-01", **kw)
            print(f"  {lab:22}{r['total']:>11.0f}%  DD{r['dd']:>6.1f}%  Sh{r['sharpe']:>5.2f}   |  2020+: "
                  f"{ro['total']:>9.0f}%  Sh{ro['sharpe']:>5.2f}", flush=True)
        print("\n=== TL_ROBUST: tl_support sensitivity to trendline lookback (L) and cohort size (K) ===", flush=True)
        print(f"  {'arm':22}{'FULL':>11}{'':>10}{'':>8}      {'OOS 2020+':>9}", flush=True)
        _row("BASELINE (no tilt)", dict())
        _row("tl_support L9  K5", dict(entry="tl_support"))
        _row("tl_support L6  K5", dict(entry="tl_support_6"))
        _row("tl_support L12 K5", dict(entry="tl_support_12"))
        _row("tl_support L9  K3", dict(entry="tl_support", entry_k=3))
        _row("tl_support L9  K8", dict(entry="tl_support", entry_k=8))
        sys.exit(0)

    if os.environ.get("TL_GRID"):
        # ── "WHY 9 MONTHS?" (user): map the FULL trendline-lookback curve (4..18mo) — full-period AND out-of-sample
        # 2020+ — to see if 9 is a smooth PLATEAU (trustworthy) or a lone SPIKE (overfit). K5 throughout. ──
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        b = run(True, True, **base); bo = run(True, True, **base, start_date="2020-01-01")
        print("\n=== TL_GRID: tl_support edge vs trendline lookback L (K5) ===", flush=True)
        print(f"  {'L (months)':12}{'FULL':>11}{'Sharpe':>8}{'vs base':>9}   |{'OOS 2020+':>11}{'Sharpe':>8}{'vs base':>9}", flush=True)
        print(f"  {'BASELINE':12}{b['total']:>10.0f}%{b['sharpe']:>8.2f}{'—':>9}   |{bo['total']:>10.0f}%{bo['sharpe']:>8.2f}{'—':>9}", flush=True)
        for _L in (4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 18):
            r = run(True, True, **base, entry=f"tl_support_{_L}")
            ro = run(True, True, **base, start_date="2020-01-01", entry=f"tl_support_{_L}")
            _wv = "WIN " if r['total'] > b['total'] else "lose"
            _wo = "WIN " if ro['total'] > bo['total'] else "lose"
            print(f"  {('L='+str(_L)):12}{r['total']:>10.0f}%{r['sharpe']:>8.2f}{_wv:>9}   |{ro['total']:>10.0f}%{ro['sharpe']:>8.2f}{_wo:>9}", flush=True)
        sys.exit(0)

    if os.environ.get("SURVIVOR_LAB"):
        # ── SURVIVORSHIP test (user) on the tl_support flagship: with-delisted (the honest de-biased book — trades
        # names that later delisted, exiting at last/deal price) vs SURVIVORS-ONLY (optimistic — only names alive
        # today). Gap = survivorship inflation. Run for baseline AND tl_support to see if the 112950% edge leans on
        # survivors. div4x+drift base, honest 2016-2026. ──
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _row(lab, incl_del, kw):
            r = run(incl_del, True, **base, **kw)
            print(f"  {lab:34}{r['total']:>11.0f}%  DD{r['dd']:>6.1f}%  Sh{r['sharpe']:>5.2f}  delisted-picks {r.get('delisted_picks', '?')}", flush=True)
            return r
        print("\n=== SURVIVOR_LAB (honest 2016-2026): survivorship bias on the tl_support flagship ===", flush=True)
        bd = _row("BASELINE  with-delisted (honest)", True, dict())
        bs = _row("BASELINE  survivors-only", False, dict())
        td = _row("tl_support with-delisted (honest)", True, dict(entry="tl_support"))
        ts = _row("tl_support survivors-only", False, dict(entry="tl_support"))
        print(f"\n  survivorship gap (survivors/ delisted): baseline {bs['total']/max(1,bd['total']):.2f}x | "
              f"tl_support {ts['total']/max(1,td['total']):.2f}x   (>1 = survivors-only inflated)", flush=True)
        print(f"  tl_support edge WITH delisted: {td['total']/max(1,bd['total']):.2f}x baseline "
              f"({td['total']:.0f}% vs {bd['total']:.0f}%)", flush=True)
        sys.exit(0)

    if os.environ.get("CANDLE_LAB"):
        # ── CANDLESTICK patterns (user) as entry tilts on the value pick, across DAILY/WEEKLY/MONTHLY bars: prefer
        # bullish (hammer/engulfing/harami/marubozu/morning-star) or avoid bearish (shooting-star/engulfing/evening).
        # Monthly is the relevant timeframe for a monthly hold; daily/weekly are shorter/noisier. Prior LOW. base=
        # tl_support flagship reference too, but tilts replace the entry so tested vs cheapest baseline. ──
        import sys
        import numpy as _np
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _yr(pairs, yr):
            xs = [r for d, r in pairs if d[:4] == yr]
            return (float(_np.prod([1 + r for r in xs]) - 1) * 100) if xs else 0.0
        def _row(lab, kw):
            r = run(True, True, **base, **kw)
            pr = r.get("monthly", [])
            print(f"  {lab:26}{r['total']:>11.0f}%  DD{r['dd']:>6.1f}%  Sh{r['sharpe']:>5.2f}  2023 {_yr(pr,'2023'):>5.0f}%", flush=True)
            return r
        print("\n=== CANDLE_LAB (honest 2016-2026, div4x+drift base): candlestick tilts (daily/weekly/monthly) ===", flush=True)
        print(f"  coverage: cd_bull {100*cd_bull.notna().mean().mean():.0f}% | cw_bull {100*cw_bull.notna().mean().mean():.0f}%"
              f" | cm_bull {100*cm_bull.notna().mean().mean():.0f}% | doji(mo) {100*cm_doji.notna().mean().mean():.0f}%", flush=True)
        print("  full set: hammer/inv-hammer/engulf/harami/marubozu/star/piercing/3-soldiers/dragonfly (+bear mirror) + doji", flush=True)
        _row("BASELINE (cheapest, no tilt)", dict())
        _row("tl_support (current flagship)", dict(entry="tl_support"))
        print("  -- DAILY / WEEKLY / MONTHLY bars, full pattern set --", flush=True)
        for _e in ("cd_bull", "cw_bull", "cm_bull",           # prefer bullish full-set
                   "cd_doji", "cw_doji", "cm_doji",           # prefer doji (indecision/reversal)
                   "cd_avoidbear", "cw_avoidbear", "cm_avoidbear"):   # avoid bearish full-set
            _row(f"tilt={_e}", dict(entry=_e))
        sys.exit(0)

    if os.environ.get("CRASH_LAB"):
        # ── tl_support as a REGIME-CONDITIONAL CRASH overlay (user: "keep it anyway in case of a crash"): apply the
        # trendline-dip pick ONLY when SPY is in a drawdown (< -N% from its trailing-12mo high), else the normal
        # cheapest pick. Goal: capture the crash-rebound boost (2020) WITHOUT dragging normal years. Test thresholds
        # + per-year (is the lift crash-timed?) + 2021+ (does it stay neutral in the calm recent stretch?). ──
        import sys
        from collections import defaultdict
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _peryear(r):
            yr = defaultdict(lambda: 1.0)
            for d, rr in r.get("monthly", []):
                yr[d[:4]] *= (1 + rr)
            return {y: (v - 1) * 100 for y, v in yr.items()}
        def _row(lab, kw, sd=None):
            r = run(True, True, **base, start_date=sd, **kw)
            print(f"  {lab:28}{r['total']:>11.0f}%  DD{r['dd']:>6.1f}%  Sh{r['sharpe']:>5.2f}", flush=True)
            return r
        _nmonths = int((spy_dd < -0.10).sum()), int((spy_dd < -0.15).sum()), int((spy_dd < -0.20).sum())
        print("\n=== CRASH_LAB (honest 2016-2026, div4x+drift base): tl_support as a SPY-drawdown crash overlay ===", flush=True)
        print(f"  crash-active months: <-10%: {_nmonths[0]} | <-15%: {_nmonths[1]} | <-20%: {_nmonths[2]}  (of {len(spy_dd.dropna())})", flush=True)
        b = _row("BASELINE (always cheapest)", dict())
        _row("tl_support (ALWAYS on)", dict(entry="tl_support"))
        c10 = _row("tl_crash <-10%", dict(entry="tl_crash_10"))
        c15 = _row("tl_crash <-15%", dict(entry="tl_crash_15"))
        c20 = _row("tl_crash <-20%", dict(entry="tl_crash_20"))
        print("\n  2021+ forward (must stay ~neutral vs baseline in the calm stretch):", flush=True)
        _row("baseline 2021+", dict(), sd="2021-01-01")
        _row("tl_crash<-15% 2021+", dict(entry="tl_crash_15"), sd="2021-01-01")
        print("\n  per-year baseline vs tl_crash<-15% (lift should be crash-timed only):", flush=True)
        yb, yc = _peryear(b), _peryear(c15)
        for y in sorted(set(yb) | set(yc)):
            d = yc.get(y, 0) - yb.get(y, 0)
            _mk = "  <-- crash lift" if abs(d) > 3 else ""
            print(f"    {y}  base {yb.get(y,0):>7.0f}%   crash15 {yc.get(y,0):>7.0f}%   diff {d:>+7.0f}%{_mk}", flush=True)

        print("\n  RECOVERY-persistent gate (tl_support for M months AFTER a < -N% drawdown):", flush=True)
        for _e in ("tl_recov_15_6", "tl_recov_15_12", "tl_recov_10_6", "tl_recov_10_12", "tl_recov_20_12"):
            _row(_e, dict(entry=_e))
        rc = run(True, True, **base, entry="tl_recov_15_12")
        yr2 = _peryear(rc)
        print("\n  per-year baseline vs tl_recov_15_12 (should lift 2020-2021 recovery, neutral else):", flush=True)
        for y in sorted(set(yb) | set(yr2)):
            d = yr2.get(y, 0) - yb.get(y, 0)
            _mk = "  <-- recovery lift" if abs(d) > 3 else ""
            print(f"    {y}  base {yb.get(y,0):>7.0f}%   recov {yr2.get(y,0):>7.0f}%   diff {d:>+7.0f}%{_mk}", flush=True)
        _row("tl_recov_15_12  2021+", dict(entry="tl_recov_15_12"), sd="2021-01-01")
        sys.exit(0)

    if os.environ.get("TL_VALIDATE"):
        # ── HARDER VALIDATION of tl_support before trusting it as flagship (user: "validate more"):
        #   (1) PLACEBO — does a NON-signal pick from the same top-5 (2nd/3rd cheapest, rotating) do as well? If so
        #       the "edge" is just variance from not-always-buying-the-cheapest, NOT the trendline signal.
        #   (2) COST — tl_support changes picks (more turnover); does the edge survive 25/50 bps transaction cost?
        #   (3) EXCLUDE-2020 — is the edge just the 2020 COVID rebound (+137pp year)? Test 2021-01+ forward.
        #   (4) SIGN — buying ABOVE the trendline (tl_break) should be WORSE if the signal is real (monotonic). ──
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _row(lab, kw, sd=None):
            r = run(True, True, **base, start_date=sd, **kw)
            print(f"  {lab:30}{r['total']:>11.0f}%  DD{r['dd']:>6.1f}%  Sh{r['sharpe']:>5.2f}", flush=True)
            return r
        print("\n=== TL_VALIDATE (honest 2016-2026, div4x+drift base): is tl_support a real signal? ===", flush=True)
        print("\n  (1) PLACEBO — signal vs non-signal picks from the SAME top-5 cheapest:", flush=True)
        _row("BASELINE (cheapest)", dict())
        _row("tl_support (the signal)", dict(entry="tl_support"))
        _row("PLACEBO 2nd cheapest", dict(entry="pick2"))
        _row("PLACEBO 3rd cheapest", dict(entry="pick3"))
        _row("PLACEBO rotating top-5", dict(entry="pick_rot"))
        _row("SIGN-FLIP: above trendline", dict(entry="tl_break"))
        print("\n  (2) COST sensitivity (turnover drag):", flush=True)
        _row("baseline + 25bps", dict(cost_bps=25))
        _row("tl_support + 25bps", dict(entry="tl_support", cost_bps=25))
        _row("tl_support + 50bps", dict(entry="tl_support", cost_bps=50))
        print("\n  (3) EXCLUDE-2020 (trade 2021-01+ forward — is the edge just the COVID rebound?):", flush=True)
        _row("baseline 2021+", dict(), sd="2021-01-01")
        _row("tl_support 2021+", dict(entry="tl_support"), sd="2021-01-01")
        sys.exit(0)

    if os.environ.get("MORE_TESTS"):
        # ── the untested/queued ideas (user 'continue with the other tests'), on the tl_support flagship base:
        #   leverage stack (return-priority), COMBINED tl_support+no_downgrade gate, IMPROVING-ROE catalyst. ──
        import sys
        import numpy as _np
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _yr(pairs, yr):
            xs = [r for d, r in pairs if d[:4] == yr]
            return (float(_np.prod([1 + r for r in xs]) - 1) * 100) if xs else 0.0
        def _pre(pairs):
            return float(_np.prod([1 + r for d, r in pairs if d < "2020"]) - 1) * 100
        def _row(lab, kw):
            r = run(True, True, **base, **kw)
            pr = r.get("monthly", [])
            print(f"  {lab:30}{r['total']:>11.0f}%  DD{r['dd']:>6.1f}%  Sh{r['sharpe']:>5.2f}  pre20{_pre(pr):>7.0f}%  2023{_yr(pr,'2023'):>6.0f}%", flush=True)
            return r
        print("\n=== MORE_TESTS (honest 2016-2026, div4x+drift base): leverage / combined-gate / improving-ROE ===", flush=True)
        _row("BASELINE (cheapest, no entry)", dict())
        _row("tl_support (flagship)", dict(entry="tl_support"))
        print("  -- leverage on tl_support (return-priority; DD honest ~-60.8% real base) --", flush=True)
        _row("tl_support + lev1.25x", dict(entry="tl_support", lev=1.25))
        _row("tl_support + lev1.5x", dict(entry="tl_support", lev=1.5))
        print("  -- combined gate + improving-ROE catalyst --", flush=True)
        _row("tl_nodown (tl + avoid-downgrade)", dict(entry="tl_nodown"))
        _row("improving (cheapest+ROE rising)", dict(entry="improving"))
        _row("tl_improving (tl among improving)", dict(entry="tl_improving"))
        _row("no_downgrade (ref)", dict(entry="no_downgrade"))
        sys.exit(0)

    if os.environ.get("EVENT2_LAB"):
        # ── the last untested event signals (user 'do the untested'): 13D activist, earnings PEAD/proximity, net
        # insider buy-sell, congress trades — each as the entry pick vs baseline (cheapest) and tl_support flagship. ──
        import sys
        import numpy as _np
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _yr(pairs, yr):
            xs = [r for d, r in pairs if d[:4] == yr]
            return (float(_np.prod([1 + r for r in xs]) - 1) * 100) if xs else 0.0
        def _row(lab, kw):
            r = run(True, True, **base, **kw)
            pr = r.get("monthly", [])
            print(f"  {lab:28}{r['total']:>11.0f}%  DD{r['dd']:>6.1f}%  Sh{r['sharpe']:>5.2f}  2023{_yr(pr,'2023'):>6.0f}%", flush=True)
            return r
        print("\n=== EVENT2_LAB (honest 2016-2026, div4x+drift base): activist / earnings / insider-net / congress ===", flush=True)
        _row("BASELINE (cheapest)", dict())
        _row("tl_support (flagship ref)", dict(entry="tl_support"))
        for _e in ("sec13d", "earn_beat", "earn_avoid", "insider_net", "avoid_insider_sell", "congress"):
            _row(f"entry={_e}", dict(entry=_e))
        sys.exit(0)

    if os.environ.get("INTL_LAB"):
        # ── INTERNATIONAL small-cap universe (user, ALPHA): the flagship gates to US+CA (_is_usca). The universe
        # already carries foreign-listed names (16 FX currencies) — dropping the gate adds global small-cap value.
        # Test on the tl_rsi flagship: US+CA (current) vs ALL-countries vs EX-US/CA (foreign only). FULL + OOS. ──
        import sys
        _base = dict(regime_switch="either", regime_signal="multi", entry="tl_rsi")
        def _row(lab, cok):
            r = run(True, True, country_ok=cok, **_base); ro = run(True, True, country_ok=cok, start_date="2020-01-01", **_base)
            print(f"  {lab:28}{r['total']:>12.0f}%  Sh{r['sharpe']:>5.2f}  DD{r['dd']:>6.1f}%   |  2020+ {ro['total']:>9.0f}%  Sh{ro['sharpe']:>5.2f}", flush=True)
        print("\n=== INTL_LAB (honest 2016-2026): international small-cap universe on tl_rsi flagship ===", flush=True)
        _row("US+CA (current flagship)", _is_usca)
        _row("ALL countries (global)", None)
        _row("EX-US/CA (foreign only)", lambda t: not _is_usca(t))
        sys.exit(0)

    if os.environ.get("LONGSHORT_LAB"):
        # ── LONG-SHORT (user): keep the long value book (tl_rsi flagship) + SHORT the most EXPENSIVE (highest P/B)
        # names in the WEAKEST-accel sectors. Short leg = run(sector_rule="weak", value_key="expensive"); shorting
        # it earns -(its return) - borrow (~3%/yr). Nets down beta -> should cut DD; adds alpha IFF expensive-weak
        # names underperform. Caveat: shorting small-caps is costly/hard-to-borrow — this is an upper-bound estimate. ──
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        lng = run(True, True, **base, entry="tl_rsi")
        sht = run(True, True, **base, sector_rule="weak", value_key="expensive")
        lm, _smd = dict(lng["monthly"]), dict(sht["monthly"]); dates = [d for d, _ in lng["monthly"]]
        sm = {d: _smd.get(d, 0.0) for d in dates}   # months the short leg didn't trade (no expensive name) -> 0 short
        borrow = 0.03 / 12.0
        def _metrics(rets):
            r = np.asarray(rets, float); tot = (np.prod(1 + r) - 1) * 100
            sh = r.mean() / r.std(ddof=1) * np.sqrt(12) if r.std(ddof=1) > 1e-9 else 0.0
            eq = np.cumprod(1 + r); dd = ((eq / np.maximum.accumulate(np.maximum(eq, 1.0))) - 1).min() * 100
            return tot, sh, dd
        sc = np.mean([sm[d] for d in dates]) * 100; lc = np.mean([lm[d] for d in dates]) * 100
        print("\n=== LONGSHORT_LAB (honest 2016-2026): long tl_rsi value + short expensive-weak-sector names ===", flush=True)
        print(f"  short-CANDIDATE (expensive names, weak sectors) mean {sc:+.2f}%/mo vs long {lc:+.2f}%/mo "
              f"(spread {lc-sc:+.2f}pp — shorting profits iff short-cand << long)", flush=True)
        def _line(lab, rets):
            t, s, dd = _metrics(rets); print(f"  {lab:30}{t:>12.0f}%  Sh{s:>5.2f}  DD(mo){dd:>6.1f}%", flush=True)
        _line("LONG ONLY (flagship)", [lm[d] for d in dates])
        for sw in (0.3, 0.5, 1.0):
            _line(f"long - {sw:g}x short (net {1-sw:g}x)", [lm[d] - sw * (sm[d] + borrow) for d in dates])
        sys.exit(0)

    if os.environ.get("BREADTH_LAB"):
        # ── TOP-2/3-PER-SECTOR breadth (user, DD goal): the -13/-17% single-day gaps come from ~5-10 concentrated
        # names. Holding MORE names/sector cuts idiosyncratic gap risk. Approximated by an equal post-hoc blend of
        # the cheapest / 2nd / 3rd picks per sector (a faithful proxy for 2 or 3 equal-weight names per sector).
        # Tested on the cheapest base AND on the tl_rsi flagship. Monthly-marked DD (relative). ──
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        r1 = run(True, True, **base); r2 = run(True, True, **base, entry="second")
        r3 = run(True, True, **base, entry="third"); rf = run(True, True, **base, entry="tl_rsi")
        m1, m2, m3, mf = dict(r1["monthly"]), dict(r2["monthly"]), dict(r3["monthly"]), dict(rf["monthly"])
        dates = [d for d, _ in r1["monthly"]]
        def _metrics(rets):
            r = np.asarray(rets, float); tot = (np.prod(1 + r) - 1) * 100
            sh = r.mean() / r.std(ddof=1) * np.sqrt(12) if r.std(ddof=1) > 1e-9 else 0.0
            eq = np.cumprod(1 + r); dd = ((eq / np.maximum.accumulate(np.maximum(eq, 1.0))) - 1).min() * 100
            return tot, sh, dd
        def _line(lab, maps):
            rets = [np.mean([m[d] for m in maps]) for d in dates]
            t, s, dd = _metrics(rets)
            print(f"  {lab:34}{t:>12.0f}%  Sh{s:>5.2f}  DD(mo){dd:>6.1f}%", flush=True)
        print("\n=== BREADTH_LAB (honest 2016-2026): top-2/3 names per sector (idiosyncratic-risk reduction) ===", flush=True)
        _line("cheapest only (1/sector)", [m1])
        _line("top-2 cheapest (1+2/sector)", [m1, m2])
        _line("top-3 cheapest (1+2+3/sector)", [m1, m2, m3])
        _line("FLAGSHIP tl_rsi (1/sector)", [mf])
        _line("flagship + 2nd-cheapest", [mf, m2])
        _line("flagship + 2nd + 3rd", [mf, m2, m3])
        sys.exit(0)

    if os.environ.get("COST_LAB"):
        # ── TRANSACTION-COST + CAPACITY model on the exact tl_rsi flagship. Every headline number is GROSS,
        # no-cost, infinite-capacity, month-end fills. This book trades illiquid small-caps monthly, so the
        # realistic net return and the AUM ceiling are the numbers a real deployment hinges on. ──
        # Model (per traded name, per rebalance): notional traded = |Δweight_frac| * AUM (names held at the same
        # weight trade nothing -> persistence is free). Cost = effective half-spread (dvol-tiered) + square-root
        # market impact (sigma_daily * sqrt(order / (dvol * exec_days))). Buys and sells fall out of the month-to-
        # month weight deltas, so a full round-trip is only charged when a name actually enters and later exits.
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_rsi")
        if os.environ["COST_LAB"] == "flagship":   # the deployed flagship (CONFIG=flagship) instead of the old tl_rsi book
            base = dict(country_ok=_is_usca, entry="tl_support", max_dil=0.30, rsi_band=(0, 70))
        if os.environ.get("COST_MINDVOL"):                    # stricter liquidity floor ($/day)
            base["min_dvol"] = float(os.environ["COST_MINDVOL"])
        NB = int(os.environ.get("COST_BREADTH", "1"))         # 2/3: blend in the 2nd/3rd-cheapest picks (BREADTH_LAB proxy)
        CAP = float(os.environ.get("COST_CAP", "0"))          # position <= CAP x day's $vol; excess parked in the sector ETF
        tr = []
        f = run(True, True, trace=tr, **base)
        dates = [d for d, _ in f["monthly"]]; gm = dict(f["monthly"]); trs = [tr]
        for e in ("second", "third")[:NB - 1]:
            trs.append([]); m2 = dict(run(True, True, trace=trs[-1], **{**base, "entry": e})["monthly"])
            gm = {d: gm[d] + m2[d] for d in dates}
        gm = {d: v / NB for d, v in gm.items()}

        def _etf_r(m, etf):
            try:
                return float(etf_m.at[pd.Timestamp(m["ndate"]), etf] / etf_m.at[pd.Timestamp(m["date"]), etf] - 1)
            except (KeyError, TypeError):
                return float("nan")
        # per-month held book: ticker -> (weight_fraction, dvol_usd, stock ret, sector-ETF ret)
        books = []
        for ms in zip(*trs):
            bk = {}
            for m in ms:
                ps = [p for p in m.get("picks", []) if p.get("weight") and p.get("ret") is not None and p.get("dvol_usd")]
                W = sum(p["weight"] for p in ps) or 1.0
                for p in ps:
                    bk[p["ticker"]] = (bk.get(p["ticker"], (0.0,))[0] + p["weight"] / W / NB, float(p["dvol_usd"]),
                                       float(p["ret"]), _etf_r(m, p.get("etf")))
            books.append(bk)

        SIG_D = float(os.environ.get("COST_SIG", "0.03"))     # small-cap daily vol assumption (impact scale)
        EXEC_D = float(os.environ.get("COST_EXEC", "1.0"))    # trading days to work each order (1 = aggressive)

        def hspread_bps(dvol):                                # effective half-spread: wider for thinner names
            return min(90.0, max(8.0, 8.0 * (2.0e7 / max(dvol, 1e5)) ** 0.5))

        def net_series(aum):
            """Apply per-name spread+impact to each rebalance; return (net monthly rets, avg 1-way turnover,
            median participation, worst single-name participation)."""
            rets = []; turns = []; parts = []; worst_p = 0.0; prev = {}
            for k, d in enumerate(dates):
                cur = books[k] if k < len(books) else {}
                adj = 0.0
                if CAP:   # overflow into the sector ETF: swaps stock ret for ETF ret; ETF trading cost ignored (~1bp)
                    for t, (w, dv, r, er) in list(cur.items()):
                        wc = min(w, CAP * dv / aum)
                        if wc < w and np.isfinite(er):
                            adj += (w - wc) * (er - r); cur = {**cur, t: (wc, dv, r, er)}
                cost_usd = 0.0; traded_usd = 0.0
                for t in set(cur) | set(prev):
                    fw_c = cur.get(t, (0.0, 0.0))[0]; fw_p = prev.get(t, (0.0, 0.0))[0]
                    dv = cur.get(t, prev.get(t, (0.0, 1e6)))[1]
                    dfw = abs(fw_c - fw_p)
                    if dfw <= 1e-9:
                        continue
                    order = dfw * aum; traded_usd += order
                    part = order / (max(dv, 1e5) * EXEC_D)
                    worst_p = max(worst_p, part)
                    if t in cur and fw_c > fw_p:
                        parts.append(part)
                    cost_bps = hspread_bps(dv) + SIG_D * 1e4 * (part ** 0.5)   # spread + sqrt-impact
                    cost_usd += order * cost_bps / 1e4
                drag = cost_usd / aum
                rets.append(gm[d] + adj - drag)
                turns.append(traded_usd / (2.0 * aum))        # one-way turnover fraction
                prev = cur
            return np.asarray(rets, float), float(np.mean(turns)), (float(np.median(parts)) if parts else 0.0), worst_p

        def _stats(r):
            tot = (np.prod(1 + r) - 1) * 100
            sh = r.mean() / r.std(ddof=1) * np.sqrt(12) if r.std(ddof=1) > 1e-9 else 0.0
            eq = np.cumprod(1 + r); dd = ((eq / np.maximum.accumulate(np.maximum(eq, 1.0))) - 1).min() * 100
            n = len(r); cagr = ((1 + tot / 100) ** (12.0 / n) - 1) * 100 if n else 0.0
            return tot, cagr, sh, dd

        gr = np.asarray([gm[d] for d in dates], float)
        gt, gc, gs, gd = _stats(gr)
        _sw = lambda i: np.asarray([sum(v[0] * v[i] for v in bk.values()) for bk in books[:len(dates)]], float)
        _er = np.nan_to_num(_sw(3))
        print(f"  book check: engine total {gt:.0f}% | trace sum(w*ret) {_stats(_sw(2))[0]:.0f}% | "
              f"same weights in sector ETFs {_stats(_er)[0]:.0f}% (ETF nan months {np.isnan(_sw(3)).sum()})", flush=True)
        print(f"\n=== COST_LAB ({os.environ["COST_LAB"]}): transaction-cost + capacity  [sigma_d={SIG_D:.0%}, exec={EXEC_D:g}d, cap={CAP:g}xADV, picks/sector={NB}, min_dvol={base.get('min_dvol', MIN_DVOL):.0e}] ===", flush=True)
        print(f"  months={len(dates)}  median pick $vol=${np.median([v[1] for bk in books for v in bk.values()])/1e6:.0f}M", flush=True)
        print(f"  {'AUM':>8}{'net total%':>14}{'net CAGR%':>11}{'Sharpe':>8}{'DD%':>8}{'turn/mo':>9}{'med part':>10}{'worst part':>12}", flush=True)
        print(f"  {'GROSS':>8}{gt:>14.0f}{gc:>11.1f}{gs:>8.2f}{gd:>8.1f}{'—':>9}{'—':>10}{'—':>12}", flush=True)
        for aum in (1e5, 1e6, 5e6, 1e7, 5e7, 1e8, 2.5e8, 5e8):
            r, turn, medp, wp = net_series(aum)
            t, c, s, dd = _stats(r)
            tag = f"${aum/1e6:.2g}M" if aum < 1e9 else f"${aum/1e9:.2g}B"
            print(f"  {tag:>8}{t:>14.0f}{c:>11.1f}{s:>8.2f}{dd:>8.1f}{turn:>8.0%}{medp:>10.1%}{wp:>11.0%}", flush=True)
        print("  NOTE: gross halves / edge degrades where median participation exceeds ~10-15% of a day's volume;", flush=True)
        print("        worst-participation column flags names you cannot fill at that AUM without moving the tape.", flush=True)
        sys.exit(0)

    if os.environ.get("ADR_AB"):
        # ── A/B: does adding the 79 screened foreign small-cap-value ADRs to the sector pools lift the flagship?
        # Run this WITHOUT ADD_ADRS (baseline, must = 104,939%) and WITH ADD_ADRS=1 (ADRs merged). Reports total/
        # Sharpe/DD + how many picks were ADRs and their contribution. ──
        import sys
        _adr = set(json.load(open("/app/.data/adr_candidates.json")))
        tr = []
        r = run(True, True, country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_rsi", trace=tr)
        ctr = 0.0; adr_mo = 0; adr_names = set()
        for m in tr:
            ps = [p for p in m.get("picks", []) if p.get("ret") is not None and p.get("weight")]
            W = sum(p["weight"] for p in ps) or 1
            for p in ps:
                if p.get("ticker") in _adr:
                    ctr += p["weight"] / W * p["ret"]; adr_mo += 1; adr_names.add(p["ticker"])
        on = bool(os.environ.get("ADD_ADRS"))
        ro = run(True, True, country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_rsi", start_date="2020-01-01")
        print(f"\n=== ADR_AB [{'WITH ADRs' if on else 'BASELINE (no ADRs)'}]: {r['total']:.0f}% Sh{r['sharpe']} DD{r['dd']}%  "
              f"|  OOS-2020+ {ro['total']:.0f}% Sh{ro['sharpe']} ===", flush=True)
        if on:
            print(f"  ADRs picked: {len(adr_names)} unique names, {adr_mo} pick-months, contribution {ctr*100:+.1f}pp", flush=True)
            print(f"  names: {sorted(adr_names)}", flush=True)
        sys.exit(0)

    if os.environ.get("MACRO_SCALE_LAB"):
        # ── EXPOSURE MANAGEMENT (user, DD/Sharpe goal) on the tl_rsi flagship, post-hoc on monthly returns:
        # (a) macro-liquidity scaling — de-risk (halve/quarter/cash) when Fed net-liquidity is FALLING (PIT); and
        # (b) a fixed GOLD diversifier sleeve. Cash/de-risked portion earns 0 (conservative). DD is monthly-marked
        # (relative comparison only; the real daily DD is ~1.5x deeper per flagship_daily_dd.py). ──
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_rsi")
        f = run(True, True, **base); fm = dict(f["monthly"]); dates = [d for d, _ in f["monthly"]]
        gld = etf_m["GLD"].pct_change() if "GLD" in etf_m.columns else None
        def _metrics(rets):
            r = np.asarray(rets, float); tot = (np.prod(1 + r) - 1) * 100
            sh = r.mean() / r.std(ddof=1) * np.sqrt(12) if r.std(ddof=1) > 1e-9 else 0.0
            eq = np.cumprod(1 + r); dd = ((eq / np.maximum.accumulate(np.maximum(eq, 1.0))) - 1).min() * 100
            return tot, sh, dd
        def _line(lab, rets, n=None):
            t, s, dd = _metrics(rets); nt = f"  ({n})" if n else ""
            print(f"  {lab:34}{t:>12.0f}%  Sh{s:>5.2f}  DD(mo){dd:>6.1f}%{nt}", flush=True)
        print("\n=== MACRO_SCALE_LAB (tl_rsi flagship): net-liquidity exposure scaling + gold sleeve ===", flush=True)
        _line("BASELINE (full exposure)", [fm[d] for d in dates])
        print("  -- macro-liquidity scaling (de-risk when net-liquidity FALLING, PIT) --", flush=True)
        for lab, sig, expo in [("halve on netliq falling", macro_netliq_ok, 0.5),
                               ("quarter on netliq falling", macro_netliq_ok, 0.25),
                               ("cash on netliq falling", macro_netliq_ok, 0.0),
                               ("halve on macro_fav off", macro_fav, 0.5)]:
            n = 0; rets = []
            for d in dates:
                ok = bool(sig.get(pd.Timestamp(d))); rets.append(fm[d] if ok else fm[d] * expo); n += (0 if ok else 1)
            _line(lab, rets, f"{n}/{len(dates)} derisked")
        if gld is not None:
            print("  -- gold diversifier sleeve (fixed % GLD, monthly rebalanced) --", flush=True)
            for w in (0.10, 0.20):
                rets = [(1 - w) * fm[d] + w * (float(gld.get(pd.Timestamp(d))) if pd.notna(gld.get(pd.Timestamp(d))) else 0.0) for d in dates]
                _line(f"{int(w*100)}% gold / {int((1-w)*100)}% flagship", rets)
            rets = []
            for d in dates:
                gv = gld.get(pd.Timestamp(d)); gv = float(gv) if pd.notna(gv) else 0.0
                ok = bool(macro_netliq_ok.get(pd.Timestamp(d)))
                rets.append(fm[d] if ok else 0.5 * fm[d] + 0.5 * gv)
            _line("half-to-gold when netliq falling", rets)
        sys.exit(0)

    if os.environ.get("SPY_RSI_LAB"):
        # ── USER: "tl_support sounds useful only when SPY RSI is low." Gate the tl_support pick ON only in months
        # where SPY's RSI(14) is below a threshold at the rebalance date (market oversold/stress), else plain
        # cheapest. PIT: SPY RSI at `date` decides which pick to use for [date,ndate]. Post-hoc combine of the two
        # runs' monthly series (valid — both pick at `date`). Also inverse (RSI high) + anchors. div4x+drift base. ──
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _rsi(s, n=14):
            dl = s.diff(); up = dl.clip(lower=0); dn = -dl.clip(upper=0)
            ru = up.ewm(alpha=1.0 / n, adjust=False).mean(); rd = dn.ewm(alpha=1.0 / n, adjust=False).mean()
            return 100 - 100 / (1 + ru / rd.replace(0, np.nan))
        spy_rsi = _rsi(_spy_d).pipe(_me).reindex(midx)
        b = run(True, True, **base); s = run(True, True, **base, entry="tl_support")
        bm = dict(b["monthly"]); sm = dict(s["monthly"])
        dates = [d for d, _ in b["monthly"]]
        def _metrics(rets):
            r = np.asarray(rets, float); tot = (np.prod(1 + r) - 1) * 100
            sh = r.mean() / r.std(ddof=1) * np.sqrt(12) if r.std(ddof=1) > 1e-9 else 0
            eq = np.cumprod(1 + r); dd = ((eq / np.maximum.accumulate(np.maximum(eq, 1.0))) - 1).min() * 100
            return tot, sh, dd
        def _gate(thr, low=True):
            rets = []; nsel = 0
            for d in dates:
                rv = spy_rsi.get(pd.Timestamp(d))
                use_tl = pd.notna(rv) and ((rv < thr) if low else (rv >= thr))
                rets.append(sm[d] if use_tl else bm[d]); nsel += int(use_tl)
            return _metrics(rets) + (nsel,)
        # L8 anchor (the other OOS-surviving lookback) so RSI-gate is compared apples-to-apples vs L8 AND L9
        s8 = run(True, True, **base, entry="tl_support_8"); s8m = dict(s8["monthly"])
        OOS = [d for d in dates if d >= "2020-01-01"]
        def _mo(series, ds): return _metrics([series[d] for d in ds])
        def _gate2(pick_map, thr, low, ds):
            r = []
            for d in ds:
                rv = spy_rsi.get(pd.Timestamp(d))
                use = pd.notna(rv) and ((rv < thr) if low else (rv >= thr))
                r.append(pick_map[d] if use else bm[d])
            return _metrics(r)
        def _line(lab, full, oos, n=None):
            nt = f"  (tl {n}/120)" if n is not None else ""
            print(f"  {lab:30}{full[0]:>11.0f}%  Sh{full[1]:>5.2f}   |  2020+ {oos[0]:>9.0f}%  Sh{oos[1]:>5.2f}{nt}", flush=True)
        print("\n=== SPY_RSI_LAB (honest 2016-2026): RSI-gated tl_support vs L8/L9 always — FULL + OOS 2020+ ===", flush=True)
        _line("ANCHOR baseline (no tl)", _mo(bm, dates), _mo(bm, OOS))
        _line("ANCHOR tl_support L8 always", _mo(s8m, dates), _mo(s8m, OOS))
        _line("ANCHOR tl_support L9 always", _mo(sm, dates), _mo(sm, OOS))
        print("  -- RSI gate on L9 (tl if SPY RSI>=thr; threshold robustness) --", flush=True)
        for thr in (45, 50, 55):
            nsel = sum(1 for d in dates if pd.notna(spy_rsi.get(pd.Timestamp(d))) and spy_rsi.get(pd.Timestamp(d)) >= thr)
            _line(f"L9, tl if RSI>={thr}", _gate2(sm, thr, False, dates), _gate2(sm, thr, False, OOS), nsel)
        print("  -- low-RSI gate (user's original hypothesis, for the record) --", flush=True)
        for thr in (45, 50):
            nsel = sum(1 for d in dates if pd.notna(spy_rsi.get(pd.Timestamp(d))) and spy_rsi.get(pd.Timestamp(d)) < thr)
            _line(f"L9, tl if RSI<{thr}", _gate2(sm, thr, True, dates), _gate2(sm, thr, True, OOS), nsel)
        sys.exit(0)

    if os.environ.get("REGIME_GATE_LAB"):
        # ── REGIME-LEADERSHIP gate (menu #1): the data says tl_support wins when small-cap VALUE leads (2025) and
        # loses in narrow mega-cap growth (2023). Gate tl_support ON only when the engine's OWN value/small-cap
        # leadership signal (multi_fav) is favorable — and separately when SPY is above its 200d MA (bull). Post-hoc
        # combine of baseline + tl_support monthly series (PIT: gate known at each rebalance date). FULL + OOS. ──
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        b = run(True, True, **base); s = run(True, True, **base, entry="tl_support")
        bm = dict(b["monthly"]); sm = dict(s["monthly"]); dates = [d for d, _ in b["monthly"]]
        OOS = [d for d in dates if d >= "2020-01-01"]
        def _metrics(rets):
            r = np.asarray(rets, float); tot = (np.prod(1 + r) - 1) * 100
            sh = r.mean() / r.std(ddof=1) * np.sqrt(12) if r.std(ddof=1) > 1e-9 else 0
            return tot, sh
        def _gate_sig(sig, invert=False):
            def _combo(ds):
                r = []
                for d in ds:
                    v = sig.get(pd.Timestamp(d)) if hasattr(sig, "get") else None
                    on = bool(v) if not invert else (not bool(v))
                    r.append(sm[d] if on else bm[d])
                return _metrics(r)
            n = sum(1 for d in dates if bool(sig.get(pd.Timestamp(d))) != invert)
            return _combo(dates), _combo(OOS), n
        def _line(lab, full, oos, n=None):
            nt = f"  (tl {n}/120)" if n is not None else ""
            print(f"  {lab:34}{full[0]:>11.0f}%  Sh{full[1]:>5.2f}   |  2020+ {oos[0]:>9.0f}%  Sh{oos[1]:>5.2f}{nt}", flush=True)
        print("\n=== REGIME_GATE_LAB (honest 2016-2026): gate tl_support on VALUE-LEADERSHIP / SPY-bull — FULL + OOS ===", flush=True)
        _line("ANCHOR baseline (no tl)", _metrics([bm[d] for d in dates]), _metrics([bm[d] for d in OOS]))
        _line("ANCHOR tl_support always", _metrics([sm[d] for d in dates]), _metrics([sm[d] for d in OOS]))
        f, o, n = _gate_sig(multi_fav);            _line("tl if VALUE/SMALL leads (multi_fav)", f, o, n)
        f, o, n = _gate_sig(multi_fav, invert=True); _line("tl if GROWTH leads (inverse ctrl)", f, o, n)
        f, o, n = _gate_sig(regime_fav);           _line("tl if value OR small leads (regime_fav)", f, o, n)
        f, o, n = _gate_sig(bull_200);             _line("tl if SPY > 200d MA (bull)", f, o, n)
        f, o, n = _gate_sig(bull_200, invert=True); _line("tl if SPY < 200d MA (bear ctrl)", f, o, n)
        sys.exit(0)

    if os.environ.get("MTF_LAB"):
        # ── MULTI-TIMEFRAME (user): combine timeframes rather than pick one. tl_mtf = monthly trendline UP
        # (higher-TF direction) + deepest WEEKLY-39 dip (lower-TF entry). tl_mtf_agree = both monthly & weekly-39
        # slopes >0 (agreement) then monthly dip. Needs the weekly-39 trendline panel (built here). FULL + OOS. ──
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        # build the weekly-39 trendline panel into _TLTF (same math as TL_TF's _tl_bars, W/39 only)
        _pxd = pd.DataFrame({_tk: (_df["Close"] if _df is not None and "Close" in _df else None)
                             for _tk, _df in stock_daily.items()}).dropna(how="all").sort_index()
        _pw = _pxd.resample("W").last(); _lp = np.log(_pw.clip(lower=1e-9)).values
        _L = 39; _x = np.arange(_L, dtype=float); _xm = _x.mean(); _Sxx = ((_x - _xm) ** 2).sum()
        _res = np.full(_lp.shape, np.nan); _slp = np.full(_lp.shape, np.nan)
        for _t in range(_L - 1, _lp.shape[0]):
            _Y = _lp[_t - _L + 1:_t + 1, :]; _ym = _Y.mean(axis=0)
            _b = ((_x[:, None] - _xm) * (_Y - _ym)).sum(axis=0) / _Sxx
            _res[_t, :] = _Y[-1, :] - (_ym - _b * _xm + _b * (_L - 1)); _slp[_t, :] = _b
        _R = pd.DataFrame(_res, index=_pw.index, columns=_pw.columns)
        _S = pd.DataFrame(_slp, index=_pw.index, columns=_pw.columns)
        _TLTF[("W", 39)] = (_R.reindex(_R.index.union(midx)).ffill().reindex(midx).reindex(columns=stock_m.columns),
                            _S.reindex(_S.index.union(midx)).ffill().reindex(midx).reindex(columns=stock_m.columns))
        def _row(lab, kw):
            r = run(True, True, **base, **kw); ro = run(True, True, **base, start_date="2020-01-01", **kw)
            print(f"  {lab:30}{r['total']:>11.0f}%  Sh{r['sharpe']:>5.2f}   |  2020+ {ro['total']:>9.0f}%  Sh{ro['sharpe']:>5.2f}", flush=True)
        print("\n=== MTF_LAB (honest 2016-2026): multi-timeframe trendline confluence — FULL + OOS ===", flush=True)
        _row("BASELINE (cheapest)", dict())
        _row("MONTHLY-9 (flagship tl)", dict(entry="tl_support"))
        _row("WEEKLY-39 alone", dict(entry="tltf:W:39"))
        _row("tl_mtf (mo dir + wk dip)", dict(entry="tl_mtf"))
        _row("tl_mtf_agree (mo&wk up)", dict(entry="tl_mtf_agree"))
        sys.exit(0)

    if os.environ.get("VOL_LAB"):
        # ── VOLUME-TREND entry tilt (user): among the 5 cheapest drift-P/B names, does preferring BUILDING volume
        # (vol_up) / avoiding DRYING volume (vol_dry_avoid) / requiring a SURGE (vol_surge) beat the cheapest pick?
        # Delisted-name diagnostic showed winners lean to building volume (median 1.20 vs losers 0.95) but weak/
        # non-monotonic. This is the honest flagship-wide test. FULL + true OOS 2020+. div4x+drift base, K5. ──
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _row(lab, kw):
            r = run(True, True, **base, **kw)
            ro = run(True, True, **base, start_date="2020-01-01", **kw)
            print(f"  {lab:26}{r['total']:>11.0f}%  DD{r['dd']:>6.1f}%  Sh{r['sharpe']:>5.2f}   |  2020+: "
                  f"{ro['total']:>9.0f}%  Sh{ro['sharpe']:>5.2f}", flush=True)
            return r
        cov = float(vol_trend_m.notna().mean().mean())
        print(f"\n=== VOL_LAB (honest 2016-2026, div4x+drift base): volume-trend entry tilt | coverage {100*cov:.0f}% ===", flush=True)
        _row("BASELINE (cheapest, no tilt)", dict())
        _row("vol_up (build vol)", dict(entry="vol_up"))
        _row("vol_dry_avoid (skip <0.9)", dict(entry="vol_dry_avoid"))
        _row("vol_surge (require >1.3)", dict(entry="vol_surge"))
        _row("vol_down (control: driest)", dict(entry="vol_down"))
        print("  -- cohort-size K sensitivity for vol_up --", flush=True)
        _row("vol_up K3", dict(entry="vol_up", entry_k=3))
        _row("vol_up K8", dict(entry="vol_up", entry_k=8))
        sys.exit(0)

    if os.environ.get("PRICE_LAB"):
        # ── MIN ENTRY-PRICE floor sweep (user): the engine has NO price floor (MIN_PRICE=0) so it buys genuine
        # penny names (MVST $0.76, PLUG $0.88, CGC ~$1.2). Sub-$1 names carry delisting risk (NYSE/Nasdaq bounce
        # a stock under $1 for 30 days). Does excluding low-priced names cost return or improve it? On the honest
        # base (drift+div4x, no tl_support tilt) + also with tl_support for reference. ──
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _row(lab, mp, kw):
            tr = []
            r = run(True, True, **base, min_price=mp, trace=tr, **kw)
            npk = sum(1 for m in tr for p in m.get("picks", []) if p.get("ticker"))
            print(f"  {lab:26}{r['total']:>11.0f}%  DD{r['dd']:>6.1f}%  Sh{r['sharpe']:>5.2f}  picks {npk:>4}", flush=True)
            return r
        print("\n=== PRICE_LAB (honest 2016-2026): minimum ENTRY-price floor (drop delisting-risk penny names) ===", flush=True)
        print("  -- drift+div4x base (the honest flagship going forward) --", flush=True)
        for mp in (0.0, 1.0, 3.0, 5.0, 10.0):
            _row(f"min_price ${mp:g}", mp, dict())
        print("  -- with tl_support tilt (reference) --", flush=True)
        for mp in (0.0, 1.0, 5.0):
            _row(f"tl_support min ${mp:g}", mp, dict(entry="tl_support"))
        sys.exit(0)

    if os.environ.get("LIQ_LAB"):
        # ── LIQUIDITY FLOOR sweep (user): raise the $/day dollar-volume floor for real-money executability. Higher
        # floor = bigger, more tradeable names but drops the illiquid nano-cap tail (where some winners live). ──
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_support")
        def _row(lab, mv):
            tr = []
            r = run(True, True, **base, min_dvol=mv, trace=tr)
            mc = sorted(p["mktcap_usd"] for t in tr for p in t.get("picks", []) if p.get("mktcap_usd"))
            med = (mc[len(mc) // 2] / 1e6) if mc else 0
            npk = len(mc)
            print(f"  {lab:22}{r['total']:>11.0f}%  DD{r['dd']:>6.1f}%  Sh{r['sharpe']:>5.2f}  picks {npk:>4}  median-mcap ${med:,.0f}M", flush=True)
            return r
        print("\n=== LIQ_LAB (honest 2016-2026, full universe): daily-$-volume liquidity floor ===", flush=True)
        _row("$2M/day", 2e6)
        _row("$5M/day (current)", 5e6)
        _row("$10M/day", 1e7)
        _row("$25M/day", 2.5e7)
        _row("$50M/day", 5e7)
        _row("$100M/day", 1e8)
        sys.exit(0)

    if os.environ.get("REBAL_LAB"):
        # ── REBALANCE CADENCE sweep (user): hold the SAME selection logic but rotate every N months instead of
        # monthly. Quarterly (3) / semi-annual (6) / annual (12) hold the book longer -> fewer trades, lower cost,
        # but staler picks. Sharpe annualized per-cadence (ppy=12/N) so it's apples-to-apples with monthly. ──
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_support")
        def _row(lab, nm):
            tr = []
            r = run(True, True, **base, rebal=nm, trace=tr)
            print(f"  {lab:22}{r['total']:>12.0f}%  ann {r['annual']:>6.1f}%  periodDD*{r['dd']:>6.1f}%  "
                  f"Sh{r['sharpe']:>5.2f}  rebalances {r['months']:>4}", flush=True)
            return r
        print("\n=== REBAL_LAB (honest 2016-2026, full universe): rebalance cadence (hold longer, rotate less) ===", flush=True)
        print("  *periodDD is sampled at the REBALANCE frequency (not monthly), so it is NOT comparable across "
              "cadences — a coarser cadence hides intra-period drawdown (12mo ~0% is this artifact). Judge on "
              "return + Sharpe; DD here is directional only.", flush=True)
        _row("1mo (current)", 1)
        _row("2mo", 2)
        _row("3mo (quarterly)", 3)
        _row("4mo", 4)
        _row("6mo (semi-annual)", 6)
        _row("12mo (annual)", 12)
        sys.exit(0)

    if os.environ.get("STRUCT_LAB"):
        # ── STRUCTURAL directions (user "fix all") on the div4x+drift+tl_support flagship, full 1973-name universe:
        #   (1) MICRO-CAP depth — lower the small-cap size ceiling (small_max) below the $2B default.
        #   (2) REGIME-CONDITIONAL leverage — lever UP only when our own factor leads (lev_regime=(on, off)). ──
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_support")
        def _row(lab, kw):
            r = run(True, True, **base, **kw)
            print(f"  {lab:34}{r['total']:>12.0f}%  DD{r['dd']:>6.1f}%  Sh{r['sharpe']:>5.2f}", flush=True)
            return r
        print("\n=== STRUCT_LAB (honest 2016-2026, full universe): micro-cap depth + regime-conditional leverage ===", flush=True)
        _row("BASELINE (<$2B small-cap)", dict())
        print("  -- (1) MICRO-CAP depth (small-cap size ceiling) --", flush=True)
        _row("<$1B", dict(small_max=1e9))
        _row("<$500M (micro)", dict(small_max=5e8))
        _row("<$300M (nano)", dict(small_max=3e8))
        print("  -- (2) REGIME-CONDITIONAL leverage (lever up only when factor leads) --", flush=True)
        _row("lev 1.5x always (ref)", dict(lev=1.5))
        _row("regime 1.5x-on / 1x-off", dict(lev_regime=(1.5, 1.0)))
        _row("regime 2.0x-on / 1x-off", dict(lev_regime=(2.0, 1.0)))
        _row("regime 1.5x-on / 0.5x-off", dict(lev_regime=(1.5, 0.5)))
        print("  -- (3) SIZE FLOOR (drop the tiniest; keep <$2B ceiling) --", flush=True)
        _row(">$500M ($0.5-2B)", dict(small_min=5e8))
        _row(">$1B ($1-2B band)", dict(small_min=1e9))
        _row(">$1.5B ($1.5-2B)", dict(small_min=1.5e9))
        print("  -- (4) SIZE GRADIENT up to mega-cap (does the edge survive in bigger names?) --", flush=True)
        _row("$1B-5T (all >=$1B, user)", dict(small_min=1e9, small_max=5e12))
        _row("$2B-10B (mid-cap)", dict(small_min=2e9, small_max=1e10))
        _row("$10B-100B (large-cap)", dict(small_min=1e10, small_max=1e11))
        _row(">$100B (mega-cap)", dict(small_min=1e11, small_max=5e12))
        sys.exit(0)

    if os.environ.get("WAIT_LAB"):
        # ── ENTRY-TIMING (user): after the flagship picks a name, WAIT up to 1/2/3 weeks for a short-horizon
        # trigger before buying (dip limit-buy, or first up-day), then hold to next month-end. Does a better entry
        # PRICE beat buying at month-end? 'low' = look-ahead best-case (buy the window low) as the ceiling. All on
        # the tl_support flagship; baseline = 'none' (buy at month-end), same LOCAL-ccy basis so it's apples-to-apples.
        import sys
        import numpy as _np
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_support")
        def _row(lab, we):
            r = run(True, True, **base, wait_entry=we)
            print(f"  {lab:34}{r['total']:>11.0f}%  DD{r['dd']:>6.1f}%  Sh{r['sharpe']:>5.2f}", flush=True)
            return r
        print("\n=== WAIT_LAB (div4x+drift+tl_support): wait 1/2/3 weeks for an entry trigger vs buy-at-month-end ===", flush=True)
        _row("BASELINE buy month-end (none)", "none")
        print("  -- DIP limit-buy (fill X% below month-end close within N days, else buy at window end) --", flush=True)
        _row("dip 2% / 1wk (5d)", "dip:2:5")
        _row("dip 2% / 2wk (10d)", "dip:2:10")
        _row("dip 2% / 3wk (15d)", "dip:2:15")
        _row("dip 3% / 2wk (10d)", "dip:3:10")
        _row("dip 5% / 3wk (15d)", "dip:5:15")
        print("  -- buy first UP-day within window (confirm strength) --", flush=True)
        _row("green / 1wk (5d)", "green:5")
        _row("green / 2wk (10d)", "green:10")
        print("  -- look-ahead ceiling (buy the window LOW; not tradeable, upper bound) --", flush=True)
        _row("low / 2wk (10d)", "low:10")
        sys.exit(0)

    if os.environ.get("RSI_DIV_LAB"):
        # ── RSI DIVERGENCE (user: "did we test that") — RSI(10) rising over 3mo while price falls (bullish
        # momentum divergence), the RSI analog of the A/D-divergence conviction. Test BOTH ways: as an ENTRY
        # selector (prefer divergence names / stack on tl_support) AND as the CONVICTION WEIGHT (vs A/D). ──
        import sys
        import numpy as _np
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _yr(pairs, yr):
            xs = [r for d, r in pairs if d[:4] == yr]
            return (float(_np.prod([1 + r for r in xs]) - 1) * 100) if xs else 0.0
        def _row(lab, kw):
            r = run(True, True, **base, **kw)
            pr = r.get("monthly", [])
            print(f"  {lab:30}{r['total']:>11.0f}%  DD{r['dd']:>6.1f}%  Sh{r['sharpe']:>5.2f}  2023{_yr(pr,'2023'):>6.0f}%", flush=True)
            return r
        print("\n=== RSI_DIV_LAB (honest 2016-2026, div4x+drift base): RSI divergence as selector & conviction ===", flush=True)
        _row("BASELINE (cheapest)", dict())
        _row("tl_support (flagship)", dict(entry="tl_support"))
        print("  -- RSI divergence as ENTRY selector --", flush=True)
        _row("rsi_div (prefer divergence)", dict(entry="rsi_div"))
        _row("tl_rsidiv (tl among divergence)", dict(entry="tl_rsidiv"))
        print("  -- RSI divergence as CONVICTION WEIGHT (vs A/D default) --", flush=True)
        _row("conv=ad (default, A/D)", dict(conv_signal="ad"))
        _row("conv=rsi (RSI divergence)", dict(conv_signal="rsi"))
        _row("conv=both (A/D & RSI)", dict(conv_signal="both"))
        _row("tl_support + conv=rsi", dict(entry="tl_support", conv_signal="rsi"))
        sys.exit(0)

    if os.environ.get("PROPER_DATA"):
        # ── FAIR test of every PARTIAL-DATA signal on the window where its data is VALID (user: "we need proper
        # data") — options 2022-09+, ETF-flows 2021-08+, insider/events/analyst 2020+ — each vs BASELINE on the
        # SAME window, so the empty pre-data years don't dilute the signal to noise. ──
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        def _blk(title, sd, arms):
            r0 = run(True, True, **base, start_date=sd)
            print(f"\n  {title} (from {sd}) — baseline {r0['total']:.0f}%/Sh{r0['sharpe']:.2f}:", flush=True)
            for lab, kw in arms:
                r = run(True, True, **base, start_date=sd, **kw)
                _v = "WIN " if r['total'] > r0['total'] else "lose"
                print(f"    {lab:26}{r['total']:>10.0f}%  DD{r['dd']:>6.1f}%  Sh{r['sharpe']:>5.2f}  {_v} vs base", flush=True)
        print("\n=== PROPER_DATA (each signal on its VALID window vs baseline same-window; tl_support ref) ===", flush=True)
        _blk("OPTIONS 2022-09+ (IV/skew/pc/GEX)", "2022-09-01",
             [("tl_support (ref)", dict(entry="tl_support")), ("opt_pc (low P/C)", dict(entry="opt_pc")),
              ("opt_gex (high GEX)", dict(entry="opt_gex")), ("opt_skew_lo", dict(entry="opt_skew_lo")),
              ("opt_skew_hi (contrarian)", dict(entry="opt_skew_hi"))])
        _blk("ETF FLOWS 2021-08+ (sector gate)", "2021-08-01",
             [("tl_support (ref)", dict(entry="tl_support")), ("flow_gate (sector inflow)", dict(flow_gate=True)),
              ("flow_gate + tl_support", dict(flow_gate=True, entry="tl_support"))])
        _blk("INSIDER 2020+", "2020-01-01",
             [("insider_net", dict(entry="insider_net")), ("avoid_insider_sell", dict(entry="avoid_insider_sell"))])
        _blk("EVENTS/ANALYST 2020+", "2020-01-01",
             [("no_downgrade", dict(entry="no_downgrade")), ("sec13d", dict(entry="sec13d")),
              ("earn_beat (PEAD)", dict(entry="earn_beat")), ("congress", dict(entry="congress")),
              ("upside_pb_60", dict(value_key="upside_pb_60"))])
        sys.exit(0)

    if os.environ.get("TL_TF"):
        # ── tl_support trendline on DAILY vs WEEKLY vs MONTHLY bars (user: "did you try day or weeks?"). The current
        # flagship fits 9 MONTHLY bars. Test weekly (13/26/39wk) and daily (63/126/189d) fits — full + OOS 2020+. ──
        import sys
        base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi")
        b = run(True, True, **base); bo = run(True, True, **base, start_date="2020-01-01")
        print("\n=== TL_TF: tl_support trendline on daily/weekly bars vs the monthly-9 flagship ===", flush=True)
        print(f"  {'trendline fit':22}{'FULL':>11}{'Sharpe':>8}   |{'OOS 2020+':>11}{'Sharpe':>8}", flush=True)
        print(f"  {'BASELINE (no tilt)':22}{b['total']:>10.0f}%{b['sharpe']:>8.2f}   |{bo['total']:>10.0f}%{bo['sharpe']:>8.2f}", flush=True)
        _r = run(True, True, **base, entry="tl_support"); _ro = run(True, True, **base, start_date="2020-01-01", entry="tl_support")
        print(f"  {'MONTHLY 9 (flagship)':22}{_r['total']:>10.0f}%{_r['sharpe']:>8.2f}   |{_ro['total']:>10.0f}%{_ro['sharpe']:>8.2f}", flush=True)
        for _rl, _Ls in (("W", (13, 26, 39)), ("D", (63, 126, 189))):
            for _L in _Ls:
                _e = f"tltf:{_rl}:{_L}"
                r = run(True, True, **base, entry=_e); ro = run(True, True, **base, start_date="2020-01-01", entry=_e)
                _nm = f"{'WEEKLY' if _rl=='W' else 'DAILY'} {_L}"
                print(f"  {_nm:22}{r['total']:>10.0f}%{r['sharpe']:>8.2f}   |{ro['total']:>10.0f}%{ro['sharpe']:>8.2f}", flush=True)
        sys.exit(0)

    if os.environ.get("REGIME_SPEED_TEST"):
        # ── does the regime switch lag? (user: "bad results because we're not catching the regime quickly
        # enough"). Test detection SPEED: 1/2/3/6/12-month lookback on the value/small leadership signal. Fast
        # = less lag but more whipsaw. Honest 2016-2026, focus on the hostile years (2017/2018/2023). ──
        import sys
        from collections import defaultdict
        print("\n=== REGIME_SPEED_TEST (honest 2016-2026): regime-detection lookback speed ===", flush=True)
        print(f"  {'lookback':16}{'FULL':>12}{'DD':>8}{'pre-2020':>10}{'2017':>8}{'2018':>8}{'2023':>8}{'Sharpe':>8}", flush=True)
        for w in (1, 2, 3, 6, 12):
            r = run(True, True, country_ok=_is_usca, regime_switch="either", regime_lookback=w)
            rp = run(True, True, country_ok=_is_usca, regime_switch="either", regime_lookback=w, end_date="2019-12-31")
            mo = dict(r.get("monthly", []))
            yr = defaultdict(lambda: 1.0)
            for d, rr in r.get("monthly", []):
                yr[d[:4]] *= (1 + rr)
            print(f"  {str(w)+'-month':16}{r['total']:>11.0f}%{r['dd']:>7.1f}%{rp['total']:>9.0f}%"
                  f"{(yr['2017']-1)*100:>7.0f}%{(yr['2018']-1)*100:>7.0f}%{(yr['2023']-1)*100:>7.0f}%{r['sharpe']:>8.2f}", flush=True)
        # reference: static core and aggressive on the same year breakdown
        for lab, kw in [("static CORE", dict()), ("static AGGRESSIVE", dict(largecap_mode="skip"))]:
            r = run(True, True, country_ok=_is_usca, **kw)
            yr = defaultdict(lambda: 1.0)
            for d, rr in r.get("monthly", []):
                yr[d[:4]] *= (1 + rr)
            print(f"  {lab:16}{r['total']:>11.0f}%{r['dd']:>7.1f}%{'':>10}{(yr['2017']-1)*100:>7.0f}%{(yr['2018']-1)*100:>7.0f}%{(yr['2023']-1)*100:>7.0f}%{r['sharpe']:>8.2f}", flush=True)
        sys.exit(0)

    if os.environ.get("REGIME_SWITCH_TEST"):
        # ── REGIME SWITCH (user): detect the regime with the rotation system's OWN value/small-cap leadership
        # signal, run AGGRESSIVE (skip large-cap) when favorable, CORE when mega-cap growth leads. Does it
        # capture the aggressive upside AND dodge the 2017/2018/2023 drawdown? Honest 2016-2026, WF. ──
        import sys
        arms = [("static CORE", dict()),
                ("static AGGRESSIVE (skip all)", dict(largecap_mode="skip")),
                ("REGIME-SWITCH (value OR small leads)", dict(regime_switch="either")),
                ("REGIME-SWITCH (value AND small lead)", dict(regime_switch="both"))]
        print("\n=== REGIME_SWITCH_TEST (honest 2016-2026): detect regime from the rotation system, switch config ===", flush=True)
        print(f"  {'config':40}{'FULL':>13}{'DD':>8}{'pre-2020':>11}{'2020-26':>11}{'Sharpe':>8}", flush=True)
        for lab, kw in arms:
            r = run(True, True, country_ok=_is_usca, **kw)
            rp = run(True, True, country_ok=_is_usca, end_date="2019-12-31", **kw)
            rq = run(True, True, country_ok=_is_usca, start_date="2020-01-31", **kw)
            print(f"  {lab:40}{r['total']:>12.0f}%{r['dd']:>7.1f}%{rp['total']:>10.0f}%{rq['total']:>10.0f}%{r['sharpe']:>8.2f}", flush=True)
        sys.exit(0)

    if os.environ.get("CONFIGS_COMPARE"):
        # ── compute the 3 regime-bet configs (agnostic core / middle / aggressive) + save for the doc. ──
        import sys, json as _j
        MINER = {"GLD", "SLV", "PPLT", "USO", "UNG", "URA", "LIT", "COPX", "SLX", "REMX", "XLE", "XLB"}
        cfgs = [
            ("core", "Regime-agnostic core", "Cheapest-P/B small-cap value, top-10, equal-weight. Works in both worlds.",
             dict()),
            ("middle", "Middle — commodity exemption", "Skip large-cap-only sectors EXCEPT commodity/miners (keep the real producer). Robust + lower DD.",
             dict(largecap_mode="skip", largecap_keep=MINER)),
            ("adaptive", "Adaptive — regime switch (12mo)", "Detects value/small-cap leadership from the rotation system's own 12-month momentum (regimes are multi-year, so a slow signal avoids whipsaw); aggressive in our regime, core when mega-cap growth leads. Best risk-adjusted config.",
             dict(regime_switch="either", regime_signal="multi", quality_gate="si_days", small_min=1e8, no_cash=True)),  # match FLAGSHIP_TRACE deployed stack
            ("aggressive", "Aggressive — regime bet", "Skip ALL large-cap-only sectors (pure small-cap). Levered long the post-2020 small-cap/commodity regime.",
             dict(largecap_mode="skip")),
        ]
        # shared SPY equity curve (same benchmark for every config)
        _spycurve = []
        _e = 1.0
        for i in range(max(6, 9), len(midx) - 1):
            _sr = spy_m.iloc[i + 1] / spy_m.iloc[i] - 1
            if np.isfinite(_sr):
                _e *= (1 + float(_sr)); _spycurve.append(round(_e * 100000))
        out = []
        for key, name, desc, kw in cfgs:
            # tl_support (ungated) is the wired flagship tilt (all configs) — must match FLAGSHIP_TRACE so the ladder
            # totals equal the per-config pages / masthead. REGAUNTLET 2026-09-14 flipped tl_rsi->tl_support (+27% net).
            rF = run(True, True, country_ok=_is_usca, entry="tl_support", **kw)
            rp = run(True, True, country_ok=_is_usca, entry="tl_support", end_date="2019-12-31", **kw)
            rq = run(True, True, country_ok=_is_usca, entry="tl_support", start_date="2020-01-31", **kw)
            n_yr = rF["months"] / 12.0
            cagr = ((1 + rF["total"] / 100) ** (1 / n_yr) - 1) * 100 if rF["total"] > -100 else None
            # equity curve + calendar from the monthly returns
            mo = rF.get("monthly", [])
            eq = 1.0; curve = []
            cal = {}
            for d, r in mo:
                eq *= (1 + r); curve.append({"d": d, "f": round(eq * 100000)})
                y = d[:4]; cal[y] = (cal.get(y, 1.0)) * (1 + r)
            calendar = [{"year": y, "ret": round((v - 1) * 100, 1)} for y, v in sorted(cal.items())]
            out.append({"key": key, "name": name, "desc": desc, "total": rF["total"], "sharpe": rF["sharpe"],
                        "dd": rF["dd"], "cagr": round(cagr, 1) if cagr else None, "t_stat": rF.get("t_stat"),
                        "pre2020": rp["total"], "post2020": rq["total"], "months": rF["months"],
                        "curve": curve, "calendar": calendar,
                        "final_100k": round(100000 * (1 + rF["total"] / 100))})
            print(f"  {name}: FULL {rF['total']:.0f}% Sh{rF['sharpe']} DD{rF['dd']}% pre{rp['total']:.0f} post{rq['total']:.0f}", flush=True)
        _dst = Path("/app/.data/studies/configs_compare.json")
        _tmp = _dst.with_name(_dst.name + ".tmp")
        _tmp.write_text(_j.dumps(
            {"configs": out, "spy_curve": _spycurve}, default=str))
        os.replace(_tmp, _dst)
        print("saved configs_compare.json", flush=True)
        sys.exit(0)

    if os.environ.get("PLAYBOOK_TEST"):
        # ── SECTOR PLAYBOOK (user: "common-sense rule per sector — people don't invest the same way"):
        # miners->cheap P/B(+large-cap OK), growth->momentum, banks->P/B-if-profitable, cyclicals->P/E,
        # defensives->P/E-if-profitable, else->analyst blend. vs the uniform flagship. Honest 2016-2026, WF. ──
        import sys
        arms = [("uniform blend + skip-largecap (config)", dict(value_key="upside_pb_60", growth_fallback=True, largecap_mode="skip")),
                ("SECTOR PLAYBOOK", dict(sector_playbook=True, growth_fallback=True)),
                ("SECTOR PLAYBOOK + skip-largecap non-miner", dict(sector_playbook=True, growth_fallback=True, largecap_mode="skip"))]
        print("\n=== PLAYBOOK_TEST (honest 2016-2026): per-sector valuation rules vs uniform ===", flush=True)
        print(f"  {'config':44}{'FULL':>13}{'DD':>8}{'pre-2020':>11}{'2020-26':>11}{'Sharpe':>8}", flush=True)
        for lab, kw in arms:
            r = run(True, True, country_ok=_is_usca, **kw)
            rp = run(True, True, country_ok=_is_usca, end_date="2019-12-31", **kw)
            rq = run(True, True, country_ok=_is_usca, start_date="2020-01-31", **kw)
            print(f"  {lab:44}{r['total']:>12.0f}%{r['dd']:>7.1f}%{rp['total']:>10.0f}%{rq['total']:>10.0f}%{r['sharpe']:>8.2f}", flush=True)
        sys.exit(0)

    if os.environ.get("COMMODITY_LC_TEST"):
        # ── COMMODITY/MINER large-cap exemption (user, from Rare-Earth skip): skip large-cap-only sectors
        # EVERYWHERE except commodity/miner sectors, where the large-cap is a real producer (ALB/SQM/MP), not
        # a tech value-trap. Does keeping their large-cap help? Honest 2016-2026. ──
        import sys
        MINER = {"GLD", "SLV", "PPLT", "USO", "UNG", "URA", "LIT", "COPX", "SLX", "REMX", "XLE", "XLB"}
        base = dict(country_ok=_is_usca, largecap_mode="skip")     # config 2
        arms = [("config2 (skip ALL large-cap-only)", dict()),
                ("keep large-cap in commodity/miner", dict(largecap_keep=MINER))]
        print("\n=== COMMODITY_LC_TEST (honest 2016-2026): keep large-cap producers in miner sectors ===", flush=True)
        print(f"  {'policy':38}{'FULL':>13}{'DD':>8}{'pre-2020':>11}{'2020-26':>11}{'Sharpe':>8}", flush=True)
        for lab, kw in arms:
            r = run(True, True, **base, **kw)
            rp = run(True, True, end_date="2019-12-31", **base, **kw)
            rq = run(True, True, start_date="2020-01-31", **base, **kw)
            print(f"  {lab:38}{r['total']:>12.0f}%{r['dd']:>7.1f}%{rp['total']:>10.0f}%{rq['total']:>10.0f}%{r['sharpe']:>8.2f}", flush=True)
        sys.exit(0)

    if os.environ.get("DEFENSIVE_TEST"):
        # ── DEFENSIVE ROTATION in risk-off (user): when SPY<200MA, rotate into Gold/Staples/Utilities/Healthcare
        # instead of de-risking to cash. Test on config 2 (core + skip-large-cap, DD-42%). Does it cut the DD
        # while keeping return? Honest 2016-2026. ──
        import sys
        base = dict(country_ok=_is_usca, largecap_mode="skip")
        arms = [("config2 (baseline)", dict()),
                ("Gold+Staples+Utilities+HC+Div", dict(defensive_riskoff=True)),
                ("Gold + Staples only", dict(defensive_riskoff=["GLD", "XLP"])),
                ("Gold + Utilities + Staples", dict(defensive_riskoff=["GLD", "XLU", "XLP"])),
                ("Gold only (pure haven)", dict(defensive_riskoff=["GLD"]))]
        print("\n=== DEFENSIVE_TEST (honest 2016-2026): rotate to defensives when SPY<200MA (config 2) ===", flush=True)
        print(f"  {'risk-off policy':34}{'FULL':>13}{'DD':>8}{'pre-2020':>11}{'2020-26':>11}{'Sharpe':>8}", flush=True)
        for lab, kw in arms:
            r = run(True, True, **base, **kw)
            rp = run(True, True, end_date="2019-12-31", **base, **kw)
            rq = run(True, True, start_date="2020-01-31", **base, **kw)
            print(f"  {lab:34}{r['total']:>12.0f}%{r['dd']:>7.1f}%{rp['total']:>10.0f}%{rq['total']:>10.0f}%{r['sharpe']:>8.2f}", flush=True)
        sys.exit(0)

    if os.environ.get("DD_TEST"):
        # ── LOWER THE DRAWDOWN on config 2 (core + skip-large-cap = 38294% but DD-42%), user wants to keep the
        # return + cut the DD. Test regime/trend de-riskers that dodge the 2018/2020 crashes. Honest 2016-2026. ──
        import sys
        wins = [("FULL 16-26", None, None), ("pre-2020", None, "2019-12-31"), ("2020-26", "2020-01-31", None)]
        base = dict(country_ok=_is_usca, largecap_mode="skip")     # config 2
        arms = [("config2 (baseline)", dict()),
                ("+ SPY<200MA -> half exposure", dict(spy200="half")),
                ("+ SPY<200MA -> cash", dict(spy200="cash")),
                ("+ SPY<200MA -> FCF-quality gate", dict(bear_gate="fcf_margin")),
                ("+ only accelerating sectors (accel>0)", dict(sector_rule="accel_pos")),
                ("+ up AND accel sectors", dict(sector_rule="up_and_accel")),
                ("+ SPY<200MA short 50% QQQ", dict(hedge=0.5))]
        print("\n=== DD_TEST (honest 2016-2026): lower config-2's -42% DD, keep the return ===", flush=True)
        print(f"  {'overlay':40}{'FULL':>15}{'DD':>8}{'pre-2020':>11}{'2020-26':>11}", flush=True)
        for lab, kw in arms:
            r = run(True, True, start_date=None, end_date=None, **base, **kw)
            rp = run(True, True, end_date="2019-12-31", **base, **kw)
            rq = run(True, True, start_date="2020-01-31", **base, **kw)
            print(f"  {lab:40}{r['total']:>13.0f}% {r['dd']:>6.1f}% {rp['total']:>9.0f}% {rq['total']:>9.0f}%"
                  f"  Sh{r['sharpe']:.2f}", flush=True)
        sys.exit(0)

    if os.environ.get("LEVER_ABLATION"):
        # ── ABLATE every lever on the HONEST 2016-2026 history (user 'test them all'). Cumulative stack:
        # core -> +skip-largecap -> +blend -> +hypergrowth-fill -> +top7 -> +upside-size. Report total/Sharpe/DD
        # + pre-2020 (most OOS-like) vs post-2020, so we see which levers earn their drawdown. ──
        import sys
        wins = [("FULL 16-26", None, None), ("pre-2020", None, "2019-12-31"), ("2020-26", "2020-01-31", None)]
        configs = [
            ("1. core (raw P/B, top10, eq-wt)", dict()),
            ("2. + skip large-cap-only", dict(largecap_mode="skip")),
            ("3. + analyst-upside blend", dict(largecap_mode="skip", value_key="upside_pb_60")),
            ("4. + hypergrowth-fill", dict(largecap_mode="skip", value_key="upside_pb_60", growth_fallback=True)),
            ("5. + top-7 concentration", dict(largecap_mode="skip", value_key="upside_pb_60", growth_fallback=True, top_n=7)),
            ("6. + upside-sizing (FULL)", dict(largecap_mode="skip", value_key="upside_pb_60", growth_fallback=True, top_n=7, size_mode="upside")),
        ]
        print("\n=== LEVER_ABLATION (honest 2016-2026): cumulative stack — total / Sharpe / DD ===", flush=True)
        print(f"  {'config':34}{'FULL':>16}{'pre-2020':>16}{'2020-26':>16}{'DD':>8}", flush=True)
        for lab, kw in configs:
            cells = []; dd = None
            for _, sd, ed in wins:
                r = run(True, True, country_ok=_is_usca, start_date=sd, end_date=ed, **kw)
                cells.append(f"{r['total']:>8.0f}% {r['sharpe']:.2f}")
                if sd is None and ed is None:
                    dd = r.get("dd")
            print(f"  {lab:34}" + "".join(f"{c:>16}" for c in cells) + f"{dd:>7.1f}%", flush=True)
        sys.exit(0)

    if os.environ.get("LARGECAP_TEST"):
        # ── LARGE-CAP FALLBACK FIX (loser analysis: 58% of big losses were cheap-large-cap fallbacks like
        # MU/VSAT/RIO). When a sector offers ONLY large-caps, test: skip it, quality-gate (ROE>0), or buy the
        # momentum leader instead of the cheapest. On the full flagship. Walk-forward. ──
        import sys
        wins = [("FULL", None, None), ("ex-2020", "2021-01-31", None),
                ("H1 19-22", None, "2022-12-31"), ("H2 23-26", "2023-01-31", None)]
        base = dict(country_ok=_is_usca, value_key="upside_pb_60", growth_fallback=True, top_n=7, size_mode="upside")
        arms = [("flagship (cheap large-cap)", None), ("SKIP large-cap-only sectors", "skip"),
                ("quality-gate large-caps (ROE>0)", "quality"), ("momentum on large-caps", "momentum")]
        print("\n=== LARGECAP_TEST (no save): fix the loss-prone large-cap fallback ===", flush=True)
        print(f"  {'variant':34}" + "".join(f"{w[0]:>13}" for w in wins) + f"{'DD':>8}", flush=True)
        for lab, lm in arms:
            cells = []; dd = None
            for _, sd, ed in wins:
                r = run(True, True, start_date=sd, end_date=ed, largecap_mode=lm, **base)
                cells.append(f"{r['total']:>6.0f}% {r['sharpe']:.2f}")
                if sd is None and ed is None:
                    dd = r.get("dd")
            print(f"  {lab:34}" + "".join(f"{c:>13}" for c in cells) + f"{dd:>7.1f}%", flush=True)
        sys.exit(0)

    if os.environ.get("ROUND2_TEST"):
        # ── ROUND 2 (user): push the winning conviction-amplification further — steeper/stacked sizing + leverage,
        # on the new flagship (top-7 + upside-size + hypergrowth-fill). Walk-forward + DD. Costs ignored. ──
        import sys
        wins = [("FULL", None, None), ("ex-2020", "2021-01-31", None),
                ("H1 19-22", None, "2022-12-31"), ("H2 23-26", "2023-01-31", None)]
        base = dict(country_ok=_is_usca, value_key="upside_pb_60", growth_fallback=True, top_n=7)
        arms = [("flagship (size-upside)", dict(size_mode="upside")),
                ("steeper upside (^1.5, cap5)", dict(size_mode="upside_steep")),
                ("upside × accel (stack sizing)", dict(size_mode="upside_accel")),
                ("size-upside + 1.3× lev", dict(size_mode="upside", lev=1.3)),
                ("size-upside + 1.5× lev", dict(size_mode="upside", lev=1.5)),
                ("steeper + 1.3× lev", dict(size_mode="upside_steep", lev=1.3)),
                ("pure upside select (w100)", dict(size_mode="upside", value_key="upside"))]
        print("\n=== ROUND2_TEST (no save): steeper/stacked sizing + leverage on the flagship ===", flush=True)
        print(f"  {'variant':32}" + "".join(f"{w[0]:>13}" for w in wins) + f"{'DD':>8}", flush=True)
        for lab, kw in arms:
            cells = []; dd = None
            merged = {**base, **kw}
            for _, sd, ed in wins:
                r = run(True, True, start_date=sd, end_date=ed, **merged)
                cells.append(f"{r['total']:>6.0f}% {r['sharpe']:.2f}")
                if sd is None and ed is None:
                    dd = r.get("dd")
            print(f"  {lab:32}" + "".join(f"{c:>13}" for c in cells) + f"{dd:>7.1f}%", flush=True)
        sys.exit(0)

    if os.environ.get("STACK_TEST"):
        # ── stack the two IMPROVE winners (top-7 concentration + size-by-analyst-upside), gross AND net of a
        # realistic 25bps round-trip cost. Walk-forward. ──
        import sys
        wins = [("FULL", None, None), ("ex-2020", "2021-01-31", None),
                ("H1 19-22", None, "2022-12-31"), ("H2 23-26", "2023-01-31", None)]
        base = dict(country_ok=_is_usca, value_key="upside_pb_60", growth_fallback=True)
        arms = [("flagship (top-10)", dict()),
                ("top-7", dict(top_n=7)),
                ("size-upside", dict(size_mode="upside")),
                ("top-7 + size-upside", dict(top_n=7, size_mode="upside")),
                ("top-7 + size-upside + 25bps", dict(top_n=7, size_mode="upside", cost_bps=25)),
                ("flagship + 25bps (net baseline)", dict(cost_bps=25))]
        print("\n=== STACK_TEST (no save): stack the winners, gross + net of 25bps ===", flush=True)
        print(f"  {'variant':34}" + "".join(f"{w[0]:>13}" for w in wins) + f"{'DD':>8}", flush=True)
        for lab, kw in arms:
            cells = []; dd = None
            for _, sd, ed in wins:
                r = run(True, True, start_date=sd, end_date=ed, **base, **kw)
                cells.append(f"{r['total']:>6.0f}% {r['sharpe']:.2f}")
                if sd is None and ed is None:
                    dd = r.get("dd")
            print(f"  {lab:34}" + "".join(f"{c:>13}" for c in cells) + f"{dd:>7.1f}%", flush=True)
        sys.exit(0)

    if os.environ.get("IMPROVE_TEST"):
        # ── BRAINSTORM batch (user 'try all'): concentration, conviction-sizing, transaction costs. All on the
        # current flagship (blend + hypergrowth-fill). Walk-forward. ──
        import sys
        wins = [("FULL", None, None), ("ex-2020", "2021-01-31", None),
                ("H1 19-22", None, "2022-12-31"), ("H2 23-26", "2023-01-31", None)]
        base = dict(country_ok=_is_usca, value_key="upside_pb_60", growth_fallback=True)
        arms = [("flagship (top-10, conv2x)", dict()),
                ("CONCENTRATION top-5", dict(top_n=5)),
                ("CONCENTRATION top-3", dict(top_n=3)),
                ("CONCENTRATION top-7", dict(top_n=7)),
                ("SIZE by accel (top-10)", dict(size_mode="accel")),
                ("SIZE by upside (top-10)", dict(size_mode="upside")),
                ("top-5 + size by accel", dict(top_n=5, size_mode="accel")),
                ("COST 10bps round-trip", dict(cost_bps=10)),
                ("COST 25bps round-trip", dict(cost_bps=25)),
                ("COST 50bps round-trip", dict(cost_bps=50)),
                ("top-5 + COST 25bps", dict(top_n=5, cost_bps=25))]
        print("\n=== IMPROVE_TEST (no save): concentration / sizing / costs on the flagship ===", flush=True)
        print(f"  {'variant':30}" + "".join(f"{w[0]:>13}" for w in wins) + f"{'DD':>8}", flush=True)
        for lab, kw in arms:
            cells = []; dd = None
            for _, sd, ed in wins:
                r = run(True, True, start_date=sd, end_date=ed, **base, **kw)
                cells.append(f"{r['total']:>6.0f}% {r['sharpe']:.2f}")
                if sd is None and ed is None:
                    dd = r.get("dd")
            print(f"  {lab:30}" + "".join(f"{c:>13}" for c in cells) + f"{dd:>7.1f}%", flush=True)
        sys.exit(0)

    if os.environ.get("GROWTH_FB"):
        # ── HYPERGROWTH FALLBACK (user): when a sector would SKIP, buy its highest-rev-growth name instead of
        # skipping (else still skip). Fills equity skips with growth rather than concentrating in value. ──
        import sys
        wins = [("FULL", None, None), ("ex-2020", "2021-01-31", None),
                ("H1 19-22", None, "2022-12-31"), ("H2 23-26", "2023-01-31", None)]
        arms = [("SKIP (current)", False), ("hypergrowth-fill on skip", True)]
        print("\n=== GROWTH_FB (no save): hypergrowth fallback on would-be-skipped sectors (blend) ===", flush=True)
        print(f"  {'policy':30}" + "".join(f"{w[0]:>14}" for w in wins), flush=True)
        for lab, gf in arms:
            cells = []
            for _, sd, ed in wins:
                r = run(True, True, country_ok=_is_usca, value_key="upside_pb_60", growth_fallback=gf,
                        start_date=sd, end_date=ed)
                cells.append(f"{r['total']:>7.0f}% {r['sharpe']:.2f}")
            print(f"  {lab:30}" + "".join(f"{c:>14}" for c in cells), flush=True)
        sys.exit(0)

    if os.environ.get("REVGROWTH_HORIZON"):
        # ── Revenue hypergrowth at the RIGHT HORIZON (buy-and-HOLD, not monthly flip). Rank ALL small-caps by
        # TTM revenue growth / re-acceleration; measure fwd 1/3/6/12-month returns of the top quintile vs
        # bottom vs universe. Tests the pure growth FACTOR the way RKLB actually pays (hold the compounder). ──
        import sys
        ttm_rev_g = ttm_rev / ttm_rev.shift(12) - 1
        rev_accel = ttm_rev_g - ttm_rev_g.shift(3)
        smret = stock_m.pct_change()
        def horizon(sig, H):
            fwd = stock_m.pct_change(H).shift(-H)          # forward H-month return
            topq, botq, uni = [], [], []
            for i in range(12, len(midx) - H):
                d = midx[i]
                s = sig.loc[d].dropna()
                # restrict to small-cap, liquid, priced names (the tradeable set)
                s = s[[t for t in s.index if pd.notna(mktcap_usd.loc[d, t]) and mktcap_usd.loc[d, t] < SMALL
                       and pd.notna(dvol_usd.loc[d, t]) and dvol_usd.loc[d, t] >= MIN_DVOL]]
                if len(s) < 20:
                    continue
                n = max(3, len(s) // 5)
                hi = s.sort_values(ascending=False).head(n).index
                lo = s.sort_values(ascending=True).head(n).index
                fv = fwd.loc[d]
                topq.append(fv[hi].dropna().mean()); botq.append(fv[lo].dropna().mean()); uni.append(fv.dropna().mean())
            ann = 12.0 / H
            def cagr(x):
                m = np.nanmean(x)
                return ((1 + m) ** ann - 1) * 100 if pd.notna(m) else float("nan")
            return cagr(topq), cagr(botq), cagr(uni)
        print("\n=== REVGROWTH_HORIZON (no save): fwd-return by hold length, top-quintile revenue growth ===", flush=True)
        print(f"  {'signal / hold':26}{'top-Q ann%':>12}{'bot-Q ann%':>12}{'universe':>10}{'top-bot':>9}", flush=True)
        for lab, sig in [("rev-growth", ttm_rev_g), ("rev-reaccel", rev_accel)]:
            for H in (1, 3, 6, 12):
                t, b, u = horizon(sig, H)
                print(f"  {lab+' '+str(H)+'mo':26}{t:>11.1f}%{b:>11.1f}%{u:>9.1f}%{t-b:>+8.1f}%", flush=True)
        sys.exit(0)

    if os.environ.get("REVGROWTH_TEST"):
        # ── REVENUE HYPERGROWTH as the selector (user, from the RKLB finding): instead of cheapest value,
        # buy the fastest-growing / re-accelerating REVENUE name in each accelerating sector. RKLB thesis =
        # market pays for the revenue trajectory, not earnings. Test level vs acceleration, walk-forward. ──
        import sys
        wins = [("FULL", None, None), ("ex-2020", "2021-01-31", None),
                ("H1 19-22", None, "2022-12-31"), ("H2 23-26", "2023-01-31", None)]
        arms = [("value blend (baseline)", None), ("hypergrowth: max rev-growth", "rev_g"),
                ("re-accel: max rev-accel", "rev_accel")]
        print("\n=== REVGROWTH_TEST (no save): revenue-growth selector inside accel sectors ===", flush=True)
        print(f"  {'selector':34}" + "".join(f"{w[0]:>14}" for w in wins), flush=True)
        for lab, key in arms:
            cells = []
            for _, sd, ed in wins:
                r = run(True, True, country_ok=_is_usca,
                        value_key="upside_pb_60" if key is None else ("revsel:" + key),
                        start_date=sd, end_date=ed)
                cells.append(f"{r['total']:>7.0f}% {r['sharpe']:.2f}")
            print(f"  {lab:34}" + "".join(f"{c:>14}" for c in cells), flush=True)
        sys.exit(0)

    if os.environ.get("FOREIGN_VALUE"):
        # ── buy the cheap VALUE STOCK inside foreign sleeves (not the ETF): relax the US/CA filter. Do foreign
        # value small-caps bounce like US ones, or does FX/quality drag ruin it? Walk-forward vs US/CA-only. ──
        import sys
        wins = [("FULL", None, None), ("ex-2020", "2021-01-31", None),
                ("H1 19-22", None, "2022-12-31"), ("H2 23-26", "2023-01-31", None)]
        _ca = lambda t: _is_usca(t)
        _all = lambda t: True                                    # allow ALL countries' stocks
        arms = [("US/CA only (CURRENT)", _ca), ("ALL countries (foreign value too)", _all)]
        print("\n=== FOREIGN_VALUE (no save): allow foreign value stocks in the pick (blend) ===", flush=True)
        print(f"  {'universe':36}" + "".join(f"{w[0]:>14}" for w in wins), flush=True)
        for lab, ck in arms:
            cells = []
            for _, sd, ed in wins:
                r = run(True, True, country_ok=ck, value_key="upside_pb_60", start_date=sd, end_date=ed)
                cells.append(f"{r['total']:>7.0f}% {r['sharpe']:.2f}")
            print(f"  {lab:36}" + "".join(f"{c:>14}" for c in cells), flush=True)
        sys.exit(0)

    if os.environ.get("COUNTRY_TIMING"):
        # ── 'get into the country ETF BEFORE it pops' (user): for FOREIGN country ETFs (no US/CA stock to buy),
        # test ANTICIPATORY signals vs the trailing accel. Accel arrives AFTER the pop; oversold/reversal aim to
        # catch the bottom. Measure the avg NEXT-month return of the top-K countries under each signal. ──
        import sys
        FOREIGN = {"EWC","EWQ","EWI","EWP","EWL","EWN","EWD","EWK","EWO","EIRL","NORW","EDEN","EWH","EWS","EIS",
                   "ENZL","EZU","EWT","EWM","THD","EIDO","EPHE","VNM","EZA","TUR","KSA","EPOL","ECH","EPU","GXG",
                   "ARGT","GREK","QAT","UAE","PAK","EEM","EFA","MCHI","INDA","EWJ","EWY","ILF","EWZ","EWW","VGK",
                   "EWG","EWU","EWA","AFK","ACWI","VEU","AAXJ","EPP","EMXC","FM"}
        fcols = [e for e in etf_m.columns if e in FOREIGN]
        fm = etf_m[fcols]
        r1 = fm.pct_change(1); r3 = fm.pct_change(3); r6 = fm.pct_change(6)
        facc = fm.pct_change(3) - fm.pct_change(3).shift(3)
        fwd = fm.pct_change().shift(-1)
        # 12-month rolling z-score of price (how far below its own recent range) for a mean-reversion signal
        zpx = (fm - fm.rolling(12, min_periods=6).mean()) / fm.rolling(12, min_periods=6).std()
        def topk_fwd(sig, k=5, ascending=False):
            out = []
            for i in range(9, len(fm.index) - 1):
                d = fm.index[i]
                s = sig.loc[d].dropna()
                if len(s) < k:
                    continue
                picks = s.sort_values(ascending=ascending).head(k).index
                fv = fwd.loc[d, picks].dropna()
                if len(fv):
                    out.append(float(fv.mean()))
            return np.mean(out) * 100, len(out)
        sigs = [("accel (trailing, CURRENT)", facc, False), ("6mo-momentum level", r6, False),
                ("OVERSOLD: worst 6mo (rev)", r6, True), ("OVERSOLD: worst 3mo", r3, True),
                ("REVERSAL: down6 & up1 (rank up1)", r1.where(r6 < 0), False),
                ("price z-score LOW (cheap vs range)", zpx, True),
                ("1mo momentum (fast)", r1, False)]
        print("\n=== COUNTRY_TIMING (no save): avg NEXT-month return of top-5 FOREIGN ETFs by signal ===", flush=True)
        print(f"  {'signal':38}{'next-mo avg':>12}{'n':>6}", flush=True)
        for lab, sig, asc in sigs:
            av, n = topk_fwd(sig, 5, asc)
            print(f"  {lab:38}{av:>11.2f}%{n:>6}", flush=True)
        print(f"  {'(all foreign ETFs, equal-weight)':38}{fwd.mean(axis=1).mean()*100:>11.2f}%", flush=True)
        sys.exit(0)

    if os.environ.get("ADAPTIVE_TEST"):
        # ── PRINCIPLED adaptive rule (user): per sector/month, if the cheap cohort is UNPROFITABLE (value trap)
        # buy the MOMENTUM leader, else the VALUE pick. Sector-agnostic + point-in-time. Walk-forward: it must
        # beat pure-value in BOTH halves to be real, not just full-sample (overfit guard). ──
        import sys
        wins = [("FULL", None, None), ("ex-2020", "2021-01-31", None),
                ("H1 19-22", None, "2022-12-31"), ("H2 23-26", "2023-01-31", None)]
        arms = [("pure value (baseline)", False),
                ("adaptive: momentum if cheap-cohort ROE<0", True),
                ("adaptive: momentum if cheap-cohort ROE<-5%", -0.05),
                ("adaptive: momentum if cheap-cohort ROE<+5%", 0.05)]
        print("\n=== ADAPTIVE_TEST (no save): principled per-sector value/momentum switch (blend) ===", flush=True)
        print(f"  {'rule':44}" + "".join(f"{w[0]:>13}" for w in wins), flush=True)
        for lab, ag in arms:
            cells = []
            for _, sd, ed in wins:
                r = run(True, True, country_ok=_is_usca, value_key="upside_pb_60", adaptive_growth=ag,
                        start_date=sd, end_date=ed)
                cells.append(f"{r['total']:>6.0f}% {r['sharpe']:.2f}")
            print(f"  {lab:44}" + "".join(f"{c:>13}" for c in cells), flush=True)
        sys.exit(0)

    if os.environ.get("SECTOR_RULE"):
        # ── PER-SECTOR value-vs-momentum analysis (user: 'the rule may depend on the sector'). For every
        # month a sector is in the top-10, compute what the VALUE pick (blend) vs the MOMENTUM leader
        # (highest 6mo return) would have returned. Aggregate per sector -> which sectors want which rule. ──
        import sys
        from collections import defaultdict
        agg = defaultdict(lambda: {"n": 0, "val": [], "mom": []})
        for i in range(9, len(midx) - 1):
            date, ndate = midx[i], midx[i + 1]
            a = accel.loc[date]
            top = a.dropna().sort_values(ascending=False).head(TOP_N).index
            for etf in top:
                pharma = etf in PHARMA_ETFS
                cands = [h for h in sector_cands(etf, True)
                         if _is_usca(h) and _available_at(px_usd[h], date)
                         and pd.notna(pb.loc[date, h]) and pb.loc[date, h] > MIN_PB
                         and pd.notna(as_traded_usd.loc[date, h]) and as_traded_usd.loc[date, h] >= MIN_PRICE
                         and not bool(trap.loc[date, h]) and pd.notna(dvol_usd.loc[date, h]) and dvol_usd.loc[date, h] >= MIN_DVOL]
                g0 = [x for x in cands if bool(low.loc[date, x])] or cands
                sm = [x for x in g0 if pd.notna(mktcap_usd.loc[date, x]) and mktcap_usd.loc[date, x] < SMALL] or g0
                if not sm:
                    continue
                # VALUE pick = blend (60% upside + 40% cheap P/B), same as flagship
                q = [x for x in sm if pd.notna(upside_m.loc[date, x])]
                if len(q) >= 3:
                    pr = pd.Series({h: pb.loc[date, h] for h in q}).rank(pct=True)
                    ur = pd.Series({h: upside_m.loc[date, h] for h in q}).rank(pct=True, ascending=False)
                    vp = (0.6 * ur + 0.4 * pr).idxmin()
                else:
                    vp = min(sm, key=lambda h: pb.loc[date, h])
                # MOMENTUM pick = highest trailing 6-month return
                qm = [x for x in sm if pd.notna(smom6.loc[date, x])]
                mp = max(qm, key=lambda h: smom6.loc[date, h]) if qm else vp
                vr = _ret_delist(px_usd[vp], date, ndate, daily=stock_daily[vp]["Close"] if vp in stock_daily else None)
                mr = _ret_delist(px_usd[mp], date, ndate, daily=stock_daily[mp]["Close"] if mp in stock_daily else None)
                nm = etf_name.get(etf, etf)
                if vr is not None and np.isfinite(vr):
                    agg[nm]["val"].append(float(vr))
                if mr is not None and np.isfinite(mr):
                    agg[nm]["mom"].append(float(mr)); agg[nm]["n"] += 1
        rows = []
        for nm, d in agg.items():
            if len(d["val"]) >= 4:
                va = float(np.mean(d["val"])) * 100; ma = float(np.mean(d["mom"])) * 100
                rows.append((nm, len(d["val"]), va, ma, ma - va))
        rows.sort(key=lambda x: -x[4])
        print("\n=== PER-SECTOR: value-pick vs momentum-pick avg monthly return (n>=4 picks) ===", flush=True)
        print(f"  {'sector':30}{'n':>4}{'VALUE':>9}{'MOMENTUM':>10}{'mom-val':>9}  wants", flush=True)
        for nm, n, va, ma, diff in rows:
            want = "MOMENTUM" if diff > 1.0 else ("value" if diff < -1.0 else "~tie")
            print(f"  {nm:30}{n:>4}{va:>8.1f}%{ma:>9.1f}%{diff:>+8.1f}%  {want}", flush=True)
        sys.exit(0)

    if os.environ.get("GROWTH_TEST"):
        # ── GROWTH-SECTOR RULE (user, from the RKLB finding): in growth/tech/space sleeves, cheapest-P/B buys
        # dying value traps (VSAT/DDD) while the winner (RKLB) is 'expensive'. Buy the MOMENTUM LEADER there
        # instead. Test which growth-sector set helps, walk-forward. ──
        import sys
        GROWTH_ALL = {"UFO", "PRNT", "DRIV", "SMH", "XLK", "IGV", "SKYY", "BOTZ", "FDN", "CIBR",
                      "SOCL", "HERO", "IDNA", "XBI", "FINX", "IBUY", "SRVR"}
        GROWTH_NEG = {"UFO", "PRNT", "DRIV", "XLK", "SMH"}       # only the sleeves that CONTRIBUTED NEGATIVE
        wins = [("FULL", None, None), ("ex-2020", "2021-01-31", None),
                ("H1 19-22", None, "2022-12-31"), ("H2 23-26", "2023-01-31", None)]
        arms = [("baseline (value everywhere)", None),
                ("momentum in NEG growth sleeves", GROWTH_NEG),
                ("momentum in ALL growth sleeves", GROWTH_ALL)]
        print("\n=== GROWTH_TEST (no save): momentum-leader instead of cheapest-P/B in growth sleeves (blend) ===", flush=True)
        print(f"  {'rule':34}" + "".join(f"{w[0]:>14}" for w in wins), flush=True)
        for lab, ge in arms:
            cells = []
            for _, sd, ed in wins:
                r = run(True, True, country_ok=_is_usca, value_key="upside_pb_60", growth_etfs=ge,
                        start_date=sd, end_date=ed)
                cells.append(f"{r['total']:>7.0f}% {r['sharpe']:.2f}")
            print(f"  {lab:34}" + "".join(f"{c:>14}" for c in cells), flush=True)
        sys.exit(0)

    if os.environ.get("SI_TEST"):
        # ── SHORT INTEREST at purchase (Polygon/FINRA days-to-cover, PIT): does LOW or HIGH short interest
        # among the sector's value candidates predict better picks? Gate the blend, walk-forward. ──
        import sys
        wins = [("FULL", None, None), ("ex-2020", "2021-01-31", None),
                ("H1 19-22", None, "2022-12-31"), ("H2 23-26", "2023-01-31", None)]
        gates = [("blend (no gate)", None), ("LOW short interest", "-si_days"), ("HIGH short interest", "si_days")]
        print("\n=== SI_TEST (no save): short interest at purchase, gate on the blend flagship ===", flush=True)
        print(f"  {'gate':22}" + "".join(f"{w[0]:>16}" for w in wins), flush=True)
        for lab, qg in gates:
            cells = []
            for _, sd, ed in wins:
                r = run(True, True, country_ok=_is_usca, value_key="upside_pb_60", quality_gate=qg, start_date=sd, end_date=ed)
                cells.append(f"{r['total']:>7.0f}% {r['sharpe']:.2f}")
            print(f"  {lab:22}" + "".join(f"{c:>16}" for c in cells), flush=True)
        sys.exit(0)

    if os.environ.get("FACTOR_TEST"):
        # ── untested fundamental factors as a QUALITY GATE (keep top-half by the factor) on the blend flagship,
        # walk-forward. accruals/op_margin/asset_turn/current_ratio/net_cash/inv_turn/fcf_margin/rd_intensity. ──
        import sys
        wins = [("FULL", None, None), ("ex-2020", "2021-01-31", None),
                ("H1 19-22", None, "2022-12-31"), ("H2 23-26", "2023-01-31", None)]
        gates = [("blend (no gate)", None), ("accruals (earnings qual)", "accruals"), ("op_margin", "op_margin"),
                 ("asset_turn", "asset_turn"), ("current_ratio", "current_ratio"), ("net_cash", "net_cash"),
                 ("inv_turn", "inv_turn"), ("fcf_margin", "fcf_margin"), ("rd_intensity hi", "rd_intensity"),
                 ("rd_intensity lo", "-rd_intensity")]
        base = None
        print("\n=== FACTOR_TEST (no save): fundamental quality GATE on the blend flagship (total% / vs base) ===", flush=True)
        print(f"  {'gate (keep top-half)':26}" + "".join(f"{w[0]:>16}" for w in wins), flush=True)
        for lab, qg in gates:
            cells = []
            for _, sd, ed in wins:
                r = run(True, True, country_ok=_is_usca, value_key="upside_pb_60", quality_gate=qg, start_date=sd, end_date=ed)
                cells.append(f"{r['total']:>7.0f}% {r['sharpe']:.2f}")
                if qg is None and sd is None:
                    base = r["total"]
            print(f"  {lab:26}" + "".join(f"{c:>16}" for c in cells), flush=True)
        sys.exit(0)

    if os.environ.get("PROXY_TEST"):
        # ── instead of SKIPPING a commodity/bond/country sleeve that accelerated into the top-10, HOLD its ETF
        # (Nat-Gas futures ETF, Treasury ETF, country ETF). Test each type separately on the blend flagship. ──
        import sys
        wins = [("FULL", None, None), ("ex-2020", "2021-01-31", None),
                ("H1 19-22", None, "2022-12-31"), ("H2 23-26", "2023-01-31", None)]
        arms = [("SKIP (current)", False), ("proxy COMMODITY", {"commodity"}), ("proxy BOND", {"bond"}),
                ("proxy COUNTRY/foreign", {"foreign"}), ("proxy ALL", True)]
        print("\n=== PROXY_TEST (no save): hold the ETF for skipped commodity/bond/country sleeves (blend flagship) ===", flush=True)
        print(f"  {'policy':24}" + "".join(f"{w[0]:>14}" for w in wins) + f"{'proxy-mo':>10}", flush=True)
        for lab, pe in arms:
            cells = []
            pm = None
            for _, sd, ed in wins:
                r = run(True, True, country_ok=_is_usca, value_key="upside_pb_60", proxy_etf=pe, start_date=sd, end_date=ed)
                cells.append(f"{r['total']:>7.0f}% {r['sharpe']:.2f}")
                if sd is None and ed is None:
                    pm = r.get("proxy_months_total")
            print(f"  {lab:24}" + "".join(f"{c:>14}" for c in cells) + f"{(pm if pm is not None else ''):>10}", flush=True)
        sys.exit(0)

    if os.environ.get("GENO_TEST"):
        # ── run the flagship BLEND under the current GENO_ETF (Genomics accel driven by ARKG/GNOM/IDNA), across
        # windows. Run the process 3× with GENO_ETF=ARKG/GNOM/IDNA to A/B the genomics-sleeve replacement. ──
        import sys
        wins = [("FULL", None, None), ("ex-2020", "2021-01-31", None),
                ("H1 19-22", None, "2022-12-31"), ("H2 23-26", "2023-01-31", None)]
        print(f"\n=== GENO_TEST: flagship blend with Genomics accel = {_geno or 'ARKG (default)'} ===", flush=True)
        cells = []
        for lab, sd, ed in wins:
            r = run(True, True, country_ok=_is_usca, value_key="upside_pb_60", start_date=sd, end_date=ed)
            cells.append(f"{lab} {r['total']:.0f}% Sh{r['sharpe']:.2f}")
        print("  " + "  |  ".join(cells), flush=True)
        sys.exit(0)

    if os.environ.get("SECTOR_TEST"):
        # ── SECTOR-STATE scenarios: rank/filter sectors by momentum LEVEL × ACCELERATION, not just top-accel.
        # "what if it's not accelerating anymore but still up?" etc. Flagship blend pick within each. Walk-forward. ──
        import sys
        wins = [("FULL", None, None), ("ex-2020", "2021-01-31", None),
                ("H1 19-22", None, "2022-12-31"), ("H2 23-26", "2023-01-31", None)]
        rules = [("accel (CURRENT)", "accel"), ("mom6 level (trend)", "mom6"),
                 ("up_and_accel", "up_and_accel"), ("up_decel (up,not accel)", "up_decel"),
                 ("up_any (still up)", "up_any"), ("down_turning (early rev)", "down_turning"),
                 ("accel_pos (accel>0)", "accel_pos"), ("mom_x_accel blend", "mom_x_accel")]
        print("\n=== SECTOR_TEST (no save): sector-selection scenarios × flagship blend (total% / Sharpe) ===", flush=True)
        print(f"  {'rule':26}" + "".join(f"{w[0]:>14}" for w in wins), flush=True)
        for lab, sr in rules:
            cells = []
            for _, sd, ed in wins:
                r = run(True, True, country_ok=_is_usca, value_key="upside_pb_60", sector_rule=sr,
                        start_date=sd, end_date=ed)
                cells.append(f"{r['total']:>7.0f}% {r['sharpe']:.2f}")
            print(f"  {lab:26}" + "".join(f"{c:>14}" for c in cells), flush=True)
        sys.exit(0)

    if os.environ.get("UPSIDE_WF"):
        # ── (a) blend-WEIGHT sensitivity + (b) per-YEAR walk-forward for the cheap-P/B × analyst-upside blend. ──
        import sys
        # (a) weight sweep across windows
        wins = [("FULL", None, None), ("ex-2020", "2021-01-31", None),
                ("H1 19-22", None, "2022-12-31"), ("H2 23-26", "2023-01-31", None)]
        weights = [("pb (w0)", "pb"), ("w30", "upside_pb_30"), ("w40", "upside_pb_40"),
                   ("w50", "upside_pb_50"), ("w60", "upside_pb_60"), ("w70", "upside_pb_70"), ("upside(w100)", "upside")]
        print("\n=== (a) UPSIDE×P/B BLEND-WEIGHT sensitivity (total% vs-SPY-agnostic, higher=better) ===", flush=True)
        print(f"  {'window':10}" + "".join(f"{w[0]:>14}" for w in weights), flush=True)
        for lab, sd, ed in wins:
            cells = []
            for _, vk in weights:
                r = run(True, True, country_ok=_is_usca, value_key=vk, start_date=sd, end_date=ed)
                cells.append(f"{r['total']:>10.0f}%")
            print(f"  {lab:10}" + "".join(f"{c:>14}" for c in cells), flush=True)
        # (b) per-calendar-year walk-forward: does w50 beat raw pb each year? (2020 = bottom-entry, flag it)
        print("\n=== (b) PER-YEAR walk-forward: pb vs upside_pb_50 (total% within year) ===", flush=True)
        print(f"  {'year':8}{'pb':>12}{'upside_pb_50':>16}{'edge(pp)':>10}", flush=True)
        yrs = [("2020*", "2020-01-01", "2020-12-31"), ("2021", "2021-01-01", "2021-12-31"),
               ("2022", "2022-01-01", "2022-12-31"), ("2023", "2023-01-01", "2023-12-31"),
               ("2024", "2024-01-01", "2024-12-31"), ("2025", "2025-01-01", "2025-12-31"),
               ("2026", "2026-01-01", "2026-12-31")]
        wins_yr = 0; tot_yr = 0
        for y, sd, ed in yrs:
            a = run(True, True, country_ok=_is_usca, value_key="pb", start_date=sd, end_date=ed)
            b = run(True, True, country_ok=_is_usca, value_key="upside_pb_50", start_date=sd, end_date=ed)
            edge = b["total"] - a["total"]
            if "*" not in y:
                tot_yr += 1; wins_yr += 1 if edge > 0 else 0
            print(f"  {y:8}{a['total']:>11.1f}%{b['total']:>15.1f}%{edge:>+10.1f}", flush=True)
        print(f"\n  blend beats raw-P/B in {wins_yr}/{tot_yr} clean years (2020 excluded = bottom-entry artifact)", flush=True)
        sys.exit(0)

    if os.environ.get("UPSIDE_PRIMARY"):
        # ── analyst implied-upside % (target/price−1) as the PRIMARY selection criterion (pick highest-upside
        # name in each sector, ignoring P/B) vs the flagship (cheapest-P/B) vs a 50/50 rank blend. Walk-forward. ──
        import sys
        wins = [("FULL 2019→now", None, None), ("ex-2020 (2021→now)", "2021-01-31", None),
                ("H1 2019→2022", None, "2022-12-31"), ("H2 2023→2026", "2023-01-31", None)]
        arms = [("pb (flagship)", "pb"), ("upside (primary)", "upside"), ("upside_pb (50/50 blend)", "upside_pb")]
        print("\n=== UPSIDE_PRIMARY (no save): analyst-upside % as the SELECTOR, walk-forward (total% / Sh / t) ===", flush=True)
        print(f"  {'window':22}" + "".join(f"{a[0]:>26}" for a in arms), flush=True)
        for lab, sd, ed in wins:
            cells = []
            for _, vk in arms:
                r = run(True, True, country_ok=_is_usca, value_key=vk, start_date=sd, end_date=ed)
                cells.append(f"{r['total']:>9.0f}% Sh{r['sharpe']:.2f} t{r['t_stat']}")
            print(f"  {lab:22}" + "".join(f"{c:>26}" for c in cells), flush=True)
        sys.exit(0)

    if os.environ.get("ANALYST_MIX"):
        # ── mix the Benzinga analyst implied-upside into the flagship pick: among the 5 cheapest-P/B small-caps,
        # pick highest analyst-upside (tie-breaker) / lowest (control) / gate >20%. Walk-forward vs the flagship
        # (cheapest_pb) — only real if it beats baseline AND the upside_lo control underperforms, across windows. ──
        import sys
        wins = [("FULL 2019→now", None, None), ("ex-2020 (2021→now)", "2021-01-31", None),
                ("H1 2019→2022", None, "2022-12-31"), ("H2 2023→2026", "2023-01-31", None)]
        arms = [("cheapest_pb (flagship)", "cheapest_pb"), ("+upside (tie-break)", "upside"),
                ("+upside_gate>20%", "upside_gate"), ("upside_lo (control)", "upside_lo")]
        print("\n=== ANALYST_MIX (no save): implied-upside as tie-breaker on the 5 cheapest-P/B, walk-forward ===", flush=True)
        print(f"  {'window':22}" + "".join(f"{a[0]:>24}" for a in arms), flush=True)
        for lab, sd, ed in wins:
            cells = []
            for _, mth in arms:
                r = run(True, True, country_ok=_is_usca, top5=mth, start_date=sd, end_date=ed)
                cells.append(f"{r['total']:>10.0f}% t{r['t_stat']}")
            print(f"  {lab:22}" + "".join(f"{c:>24}" for c in cells), flush=True)
        sys.exit(0)

    if os.environ.get("REGIME_TEST"):
        # ── MARKET-CONDITION SWITCH walk-forward: does "raw-P/B when SPY is in a drawdown, profitability-screen
        # when calm" beat BOTH static selectors across windows? Only adopt if it wins ex-2020 AND in both halves
        # (else it's just re-fitting the H1 crash). ──
        import sys
        wins = [("FULL 2019→now", None, None), ("ex-2020 (2021→now)", "2021-01-31", None),
                ("H1 2019→2022", None, "2022-12-31"), ("H2 2023→2026", "2023-01-31", None)]
        arms = [("pb", dict(value_key="pb")), ("pb_prof", dict(value_key="pb_prof")),
                ("regime_5", dict(value_key="regime_5")), ("regime_10", dict(value_key="regime_10")),
                ("regime_15", dict(value_key="regime_15"))]
        print("\n=== REGIME_TEST (no save): SPY-drawdown selector switch, walk-forward (total% / t) ===", flush=True)
        print(f"  {'window':22}" + "".join(f"{a[0]:>16}" for a in arms), flush=True)
        for lab, sd, ed in wins:
            cells = []
            for _, kw in arms:
                r = run(True, True, country_ok=_is_usca, start_date=sd, end_date=ed, **kw)
                cells.append(f"{r['total']:>8.0f}% t{r['t_stat']}")
            print(f"  {lab:22}" + "".join(f"{c:>16}" for c in cells), flush=True)
        sys.exit(0)

    if os.environ.get("CRASH_TEST"):
        # ── how does the flagship do THROUGH the Feb->Mar 2020 crash? warmup=9 (default) enters end-March = the
        # bottom (captures only recovery); warmup=6 starts trading 2019-12 so we HOLD a position INTO the crash
        # (the 2020-02-29 row = return end-Feb->end-Mar = the crash month). ──
        import sys
        for wu in (9, 6):
            tr = []
            r = run(True, True, country_ok=_is_usca, warmup=wu, trace=tr)
            print(f"\n=== CRASH_TEST warmup={wu}: first trade {tr[0]['date']} | full-window total {r['total']}% | DD {r['dd']}% ===", flush=True)
            print(f"  {'month(buy)':12}{'basket→next':>13}{'SPY→next':>11}", flush=True)
            for t in tr:
                if t["date"][:7] in ("2019-12", "2020-01", "2020-02", "2020-03", "2020-04", "2020-05"):
                    mark = "  <-- CRASH (end-Feb→end-Mar)" if t["date"][:7] == "2020-02" else ""
                    print(f"  {t['date']:12}{t['basket_ret']*100:>+12.1f}%{t['spy_ret']*100:>+10.1f}%{mark}", flush=True)
        sys.exit(0)

    if os.environ.get("ADAPT_TEST"):
        # ── "adapt accordingly": cap-aware EARNINGS selector (small: cheapest TTM P/E among profitable in the
        # top-5 cheapest-P/B; large fallback: cheapest TTM P/E, NOT raw P/B which loses all-cap). Walk-forward
        # vs current flagship (raw pb) + pb_prof across windows — only believe it if it holds ex-2020 AND both halves. ──
        import sys
        wins = [("FULL 2019→now", None, None), ("ex-2020 (2021→now)", "2021-01-31", None),
                ("H1 2019→2022", None, "2022-12-31"), ("H2 2023→2026", "2023-01-31", None)]
        arms = [("pb (flagship)", dict(value_key="pb")), ("pb_prof", dict(value_key="pb_prof")),
                ("ADAPT (cap-aware P/E)", dict(capaware="adapt"))]
        print("\n=== ADAPT_TEST (no save): cap-aware earnings selector, walk-forward (total% / Sharpe) ===", flush=True)
        print(f"  {'window':22}" + "".join(f"{a[0]:>24}" for a in arms), flush=True)
        for lab, sd, ed in wins:
            cells = []
            for _, kw in arms:
                r = run(True, True, country_ok=_is_usca, start_date=sd, end_date=ed, **kw)
                cells.append(f"{r['total']:>10.0f}% Sh{r['sharpe']:.2f} t{r['t_stat']}")
            print(f"  {lab:22}" + "".join(f"{c:>24}" for c in cells), flush=True)
        sys.exit(0)

    if os.environ.get("WINDOW_WF"):
        # ── APPLES-TO-APPLES + WALK-FORWARD: raw pb vs pb_prof across sub-windows. The full window now spans
        # 2019-06->2026-08 (candle backfill extended history); the OLD "790%" flagship started ~2021. Does the
        # pb_prof edge hold on the SAME 2021-start window as before, and on each half — or only with 2020 in? ──
        import sys
        wins = [("FULL 2019-06→2026-08", None, None),
                ("OLD window 2021-07→now", "2021-07-31", None),
                ("H1 2019→2022-12", None, "2022-12-31"),
                ("H2 2023→2026", "2023-01-31", None),
                ("ex-2020 (2021→now)", "2021-01-31", None)]
        print("\n=== WINDOW_WF (no save): raw pb vs pb_prof across sub-windows (apples-to-apples) ===", flush=True)
        print(f"  {'window':26}{'pb':>12}{'pb_prof':>12}{'edge(pp)':>10}{'pb Sh':>7}{'prof Sh':>8}", flush=True)
        for lab, sd, ed in wins:
            a = run(True, True, country_ok=_is_usca, value_key="pb", start_date=sd, end_date=ed)
            b = run(True, True, country_ok=_is_usca, value_key="pb_prof", start_date=sd, end_date=ed)
            print(f"  {lab:26}{a['total']:>11.1f}%{b['total']:>11.1f}%{b['total']-a['total']:>+10.1f}"
                  f"{a['sharpe']:>7.2f}{b['sharpe']:>8.2f}", flush=True)
        sys.exit(0)

    if os.environ.get("FLAGSHIP_VALUE_TEST"):
        # ── does raw cheapest-P/B still win the SMALL-CAP FLAGSHIP pick vs properly-TTM P/E / P/S / EV-EBIT /
        # FCF-yield? (the all-cap value_ranking_lab now says P/B LOSES; re-test inside usca_small on current
        # data with TTM-correct flows). Same usca_small harness, only value_key varies. No save. ──
        import sys
        B = 790.4
        arms = [("pb (raw, FLAGSHIP)", "pb"), ("pe_ttm (cheapest +P/E)", "pe_ttm"),
                ("pb_prof (P/B, profitable)", "pb_prof"), ("ps_ttm (P/S)", "ps_ttm"),
                ("evebit_ttm (EV/EBIT)", "evebit_ttm"), ("fcfy_ttm (FCF yield)", "fcfy_ttm"),
                ("pb_roe (OLD quarterly P/E)", "pb_roe")]
        print("\n=== FLAGSHIP_VALUE_TEST (no save): value metric inside usca_small small-cap (baseline pb=790.4) ===", flush=True)
        rows = []
        for lab, vk in arms:
            r = run(True, True, country_ok=_is_usca, value_key=vk)
            rows.append((lab, r))
            print(f"  {lab:28} {r['total']:8.1f}% ({r['total']-B:+7.1f} vs pb)  Sh{r['sharpe']:.2f}  DD{r['dd']:.0f}%  t{r['t_stat']}", flush=True)
        best = max(rows, key=lambda x: x[1]['total'])
        print(f"\n  BEST small-cap value metric = {best[0]} ({best[1]['total']:.1f}%). "
              f"{'raw P/B still wins.' if best[1]=='pb' or 'pb (raw' in best[0] else 'raw P/B does NOT win the small-cap pick either.'}", flush=True)
        sys.exit(0)

    if os.environ.get("MISCAT_TEST"):
        # ── does excluding the audited MISCATEGORIZED picks (RIO=iron in Lithium&Battery, etc.) help? A first
        # proxy for a GICS-sector-consistency gate: exclude the tickers the audit flagged as sitting in a sleeve
        # whose theme they don't match, and A/B vs baseline. Hindsight (like ARK removal), but it measures the
        # cost of the mismatches and whether a real gate is worth building. ──
        import sys
        B = 790.4
        # (ticker, why) from the miscategorization audit; RIO is the worst (iron-ore miner, 9 months held)
        MISCAT = ["RIO", "PENN", "SIRI", "P", "HASI", "LRN", "TME", "FFIV", "TRIP"]
        CLEAREST = ["RIO", "PENN", "SIRI", "P", "HASI"]  # the 5 most clearly wrong

        def R1(label, **kw):
            r = run(True, True, country_ok=_is_usca, **kw)
            print(f"  {label:34} {r['total']:8.1f}% ({r['total']-B:+7.1f})  Sh{r['sharpe']:.2f}  DD{r['dd']:.0f}%  t{r['t_stat']}", flush=True)

        print("\n=== MISCAT_TEST (no save): exclude audit-flagged miscategorized picks (baseline 790.4) ===", flush=True)
        R1("baseline")
        R1("exclude RIO only (worst, 9mo)", exclude_tickers={"RIO"})
        R1("exclude 5 clearest mismatches", exclude_tickers=set(CLEAREST))
        R1("exclude all 9 flagged", exclude_tickers=set(MISCAT))
        sys.exit(0)

    if os.environ.get("CEILING_TEST"):
        # ── cap-tiered P/B ceiling sweep (no save). User: big-caps like GOOG legitimately trade at P/B>5, so
        # the ceiling must be LOOSER for large-caps and TIGHTER for micro/small (where high P/B = junk/traps).
        # dict keys micro(<$500M)/small(<$2B)/large(>=$2B); large=None means NO cap on big-caps. Paired with
        # remove-ALL-ARK (the user's chosen combo). ──
        import sys
        B = 790.4
        ARK = {"ARKK", "ARKG"}

        def R1(label, **kw):
            r = run(True, True, country_ok=_is_usca, **kw)
            print(f"  {label:42} {r['total']:8.1f}% ({r['total']-B:+7.1f})  Sh{r['sharpe']:.2f}  DD{r['dd']:.0f}%  t{r['t_stat']}", flush=True)

        tiers = [("3/5/6", {"micro": 3, "small": 5, "large": 6}),
                 ("3/5/8", {"micro": 3, "small": 5, "large": 8}),
                 ("3/5/10", {"micro": 3, "small": 5, "large": 10}),
                 ("3/5/15", {"micro": 3, "small": 5, "large": 15}),
                 ("3/5/none (no cap on big-caps)", {"micro": 3, "small": 5, "large": None}),
                 ("4/6/10", {"micro": 4, "small": 6, "large": 10}),
                 ("5/5/none", {"micro": 5, "small": 5, "large": None})]
        print("\n=== CEILING_TEST (no save): cap-tiered P/B ceiling, big-caps loosened (baseline 790.4) ===", flush=True)
        R1("reference baseline")
        R1("reference remove ALL ARK", drop_sectors=ARK)
        R1("reference flat pb<=5", pb_ceiling=5.0)
        print("  -- cap-tiered (micro/small tight, large loose) --", flush=True)
        for lab, cd in tiers:
            R1(f"tiered {lab}", pb_ceiling=cd)
        print("  -- same tiers + remove ALL ARK (your chosen combo) --", flush=True)
        for lab, cd in tiers:
            R1(f"ARKout + tiered {lab}", drop_sectors=ARK, pb_ceiling=cd)
        sys.exit(0)

    if os.environ.get("SELECTION_TEST"):
        # ── user selection rules A/B (no save, no ranking change): ban names whose FIRST trade lost, remove
        # ARK sleeves, and a P/B ceiling (flat + cap-tiered micro/small/large). All are candidate FILTERS on the
        # usca_small flagship — picks/returns of the base arm unchanged; each rule only removes eligible names. ──
        import sys
        B = 790.4

        def R1(label, **kw):
            r = run(True, True, country_ok=_is_usca, **kw)
            print(f"  {label:36} {r['total']:8.1f}% ({r['total']-B:+7.1f} vs base)  Sh{r['sharpe']:.2f}  "
                  f"DD{r['dd']:.0f}%  t{r['t_stat']}  dl{r['delisted_picks']}", flush=True)

        print("\n=== SELECTION_TEST (no save): user rules on the usca_small flagship (baseline 790.4) ===", flush=True)
        R1("baseline (sanity=790.4)")
        R1("ban_first_loss (loss on 1st trade -> banned)", ban_first_loss=True)
        R1("remove ARKK (Ark Innovation)", drop_sectors={"ARKK"})
        R1("remove ALL ARK (ARKK+ARKG)", drop_sectors={"ARKK", "ARKG"})
        print("  -- P/B ceiling, flat --", flush=True)
        for c in (3, 5, 8, 10):
            R1(f"pb <= {c}", pb_ceiling=float(c))
        print("  -- P/B ceiling, cap-tiered (micro<$500M / small<$2B / large>=$2B) --", flush=True)
        R1("tiered hi-micro 8/5/3", pb_ceiling={"micro": 8, "small": 5, "large": 3})
        R1("tiered lo-micro 3/5/8", pb_ceiling={"micro": 3, "small": 5, "large": 8})
        R1("tiered 10/6/4", pb_ceiling={"micro": 10, "small": 6, "large": 4})
        print("  -- stacked (the two winners, NO ban) --", flush=True)
        R1("remove ALL ARK + pb<=5", drop_sectors={"ARKK", "ARKG"}, pb_ceiling=5.0)
        R1("remove ALL ARK + pb<=10", drop_sectors={"ARKK", "ARKG"}, pb_ceiling=10.0)
        R1("remove ALL ARK + tiered lo-micro 3/5/8", drop_sectors={"ARKK", "ARKG"},
           pb_ceiling={"micro": 3, "small": 5, "large": 8})
        R1("remove ALL ARK + pb<=5 + lo-micro floor {micro:3,small:5,large:5}",
           drop_sectors={"ARKK", "ARKG"}, pb_ceiling={"micro": 3, "small": 5, "large": 5})
        print("  -- with ban (ban is the poison) --", flush=True)
        R1("ban + remove ARKK + pb<=5", ban_first_loss=True, drop_sectors={"ARKK"}, pb_ceiling=5.0)
        sys.exit(0)

    if os.environ.get("THEME_TEST"):
        # Quick A/B: run the 4 headline small-cap arms, print, EXIT (no DB save). Pair with DROP_ETFS=... to
        # measure a universe change vs the stored baseline (usca_small 790.4 / norm 1024.0 / pbprof 911.5 / all 723.0).
        import sys
        arms = [("usca_small", dict(country_ok=_is_usca)),
                ("usca_small_norm", dict(country_ok=_is_usca, value_key="pb_roe")),
                ("usca_small_pbprof", dict(country_ok=_is_usca, value_key="pb_prof")),
                ("usca_all", dict(country_ok=_is_usca, _all=True))]
        print(f"\n=== THEME_TEST (no save) DROP_ETFS={sorted(_drop) or 'none'} ===", flush=True)
        base = {"usca_small": 790.4, "usca_small_norm": 1024.0, "usca_small_pbprof": 911.5, "usca_all": 723.0}
        for name, kw in arms:
            small = not kw.pop("_all", False)
            r = run(True, small, **kw)
            b = base[name]
            print(f"  {name:20} {r['total']:8.1f}%  (baseline {b:7.1f}%  {r['total']-b:+7.1f}pp)  "
                  f"Sharpe {r['sharpe']:.2f}  DD {r['dd']:.1f}%  t {r['t_stat']}", flush=True)
        sys.exit(0)

    if os.environ.get("ANALYST_ACTION_LAB"):
        import sys
        # ── ANALYST ACTION/REVISION signals on the FULL-COVERAGE flagship (post-backfill: 5,099 tk, net_upg_m now
        # dense). LEVEL-based upside failed; test whether the CHANGE signals help — esp. `veto` = drop cheapest-P/B
        # names NET-DOWNGRADED in trailing 90d = the value-trap filter the loss-attribution + conviction-knife
        # studies wanted (can analyst downgrades separate cheap-and-sinking from cheap-and-reversing?). ──
        _fk = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_rsi")
        _cov_up = float(upside_m.notna().values.mean()); _cov_ng = float(net_upg_m.notna().values.mean())
        base = run(True, True, **_fk)
        print(f"\n=== ANALYST_ACTION_LAB (upside cov {_cov_up*100:.0f}%, net-upg cov {_cov_ng*100:.0f}%; baseline {base['total']:.1f}%) ===", flush=True)
        print(f"{'overlay':>22s} {'total':>10s} {'vs base':>9s} {'Sharpe':>7s} {'DD':>8s}", flush=True)
        rows = {"baseline": {k: base[k] for k in ('total', 'annual', 'vs_spy', 'sharpe', 'dd', 't_stat', 'months')}}
        for ov in ["veto", "vetoabove", "tiebreak", "veto,tiebreak", "vetoabove,tiebreak"]:
            os.environ["ANALYST_OVERLAY"] = ov
            r = run(True, True, **_fk)
            os.environ.pop("ANALYST_OVERLAY", None)
            print(f"  {ov:>20s} {r['total']:>9.1f}% {r['total']-base['total']:>+8.1f} {r['sharpe']:>7.2f} {r['dd']:>7.1f}%", flush=True)
            rows[ov] = {k: r[k] for k in ('total', 'annual', 'vs_spy', 'sharpe', 'dd', 't_stat', 'months')}
        try:
            from core.models import BacktestResult
            from django.utils import timezone
            BacktestResult.objects.update_or_create(kind="analyst_action_overlays",
                defaults={"payload": {"computed_at": pd.Timestamp.now("UTC").isoformat(), "baseline_total": base["total"],
                                      "upside_cov": _cov_up, "netupg_cov": _cov_ng, "arms": rows,
                                      "note": "analyst action/revision overlays (veto downgrades, vetoabove, tiebreak) on full-coverage adaptive flagship"},
                          "computed_at": timezone.now()})
            print("Saved BacktestResult[analyst_action_overlays]", flush=True)
        except Exception as e:
            print("save skipped:", e, flush=True)
        sys.exit(0)

    if os.environ.get("ANALYST_COV_LAB"):
        import sys
        # ── ANALYST-COVERAGE UNLOCK (user alpha #1): the analyst implied-upside signal is coverage-throttled
        # (~29% universe / ~67% of small-cap picks, PIT-dated Benzinga). Does WIDENING coverage (stale_days dial:
        # a 6mo-old target is still a data point -> push to 12/24mo) make it clear the bar as (a) a tiebreak OVERLAY
        # on the drift-P/B flagship or (b) the upside_pb_60 blend value metric? Rebuilds the upside panel per
        # stale_days (closure rebind seen by run()). If it never beats baseline even at max coverage, coverage is
        # NOT the binding constraint — the signal is just weak on this engine. ──
        _fk = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_rsi")
        base = run(True, True, **_fk)
        print(f"\n=== ANALYST_COV_LAB: does widening analyst coverage make it additive? (baseline {base['total']:.1f}%) ===", flush=True)
        print(f"{'arm':>24s} {'cov%':>6s} {'total':>10s} {'vs base':>9s} {'Sharpe':>7s} {'DD':>8s}", flush=True)
        rows = {"baseline": {k: base[k] for k in ('total', 'annual', 'vs_spy', 'sharpe', 'dd', 't_stat', 'months')}}
        for sd in [180, 365, 730]:
            up = _analyst_upside_panel(midx, as_traded, stale_days=sd).reindex(index=midx, columns=common)  # as_traded: split-consistent (see :892)
            upside_m = up                                   # rebind the closure var run()'s picker reads
            cov = float(up.notna().values.mean())
            os.environ["ANALYST_OVERLAY"] = "tiebreak"       # (a) analyst tiebreak layered ON drift-P/B
            r_tb = run(True, True, **_fk)
            os.environ.pop("ANALYST_OVERLAY", None)
            r_bl = run(True, True, value_key="upside_pb_60", growth_fallback=True, **_fk)   # (b) blend value metric
            for lab, r in [(f"tiebreak sd{sd}", r_tb), (f"upside_pb_60 sd{sd}", r_bl)]:
                print(f"  {lab:>22s} {cov*100:>5.1f}% {r['total']:>9.1f}% {r['total']-base['total']:>+8.1f} {r['sharpe']:>7.2f} {r['dd']:>7.1f}%", flush=True)
                rows[lab] = {**{k: r[k] for k in ('total', 'annual', 'vs_spy', 'sharpe', 'dd', 't_stat', 'months')}, "coverage": cov}
        try:
            from core.models import BacktestResult
            from django.utils import timezone
            BacktestResult.objects.update_or_create(kind="analyst_coverage_unlock",
                defaults={"payload": {"computed_at": pd.Timestamp.now("UTC").isoformat(), "baseline_total": base["total"],
                                      "arms": rows, "note": "analyst overlay/blend vs drift-P/B flagship across stale_days coverage dial"},
                          "computed_at": timezone.now()})
            print("Saved BacktestResult[analyst_coverage_unlock]", flush=True)
        except Exception as e:
            print("save skipped:", e, flush=True)
        sys.exit(0)

    if os.environ.get("UNIV_EXPAND_LAB"):
        import sys
        # ── OPPORTUNITY-SET EXPANSION (user alpha #4): the flagship gates picks to US+CA (_is_usca). 176 foreign
        # names are already IN the survivor pool with 11y candles + PIT financials + FX — relaxing the gate is a
        # one-line A/B. CAVEAT: survivorship-BIASED (no delisted foreign names exist in the DB), so a positive read
        # is an UPPER BOUND, not deployable alpha. ADD_ADRS=1 (screened 79 value ADRs) tested in a separate run. ──
        _fk = dict(regime_switch="either", regime_signal="multi", entry="tl_rsi")
        base = run(True, True, country_ok=_is_usca, **_fk)
        glob = run(True, True, country_ok=None, **_fk)               # all in-pool countries pickable
        print(f"\n=== UNIV_EXPAND_LAB: foreign-gate relaxation (ADD_ADRS={os.environ.get('ADD_ADRS','0')}) ===", flush=True)
        print(f"{'arm':>18s} {'total':>10s} {'vs base':>9s} {'Sharpe':>7s} {'DD':>8s} {'t':>6s} {'delisted':>9s}", flush=True)
        rows = {}
        for lab, r in [("usca (flagship)", base), ("global (no country gate)", glob)]:
            print(f"  {lab:>16s} {r['total']:>9.1f}% {r['total']-base['total']:>+8.1f} {r['sharpe']:>7.2f} {r['dd']:>7.1f}% {str(r['t_stat']):>6s} {r.get('delisted_picks'):>9}", flush=True)
            rows[lab] = {k: r[k] for k in ('total', 'annual', 'vs_spy', 'sharpe', 'dd', 't_stat', 'months', 'delisted_picks')}
        try:
            from core.models import BacktestResult
            from django.utils import timezone
            BacktestResult.objects.update_or_create(kind=f"universe_expand_adr{os.environ.get('ADD_ADRS','0')}",
                defaults={"payload": {"computed_at": pd.Timestamp.now("UTC").isoformat(), "baseline_total": base["total"],
                                      "arms": rows, "add_adrs": os.environ.get("ADD_ADRS", "0"),
                                      "note": "foreign-gate relaxation on adaptive flagship; survivorship-biased upper bound"},
                          "computed_at": timezone.now()})
            print("Saved BacktestResult[universe_expand]", flush=True)
        except Exception as e:
            print("save skipped:", e, flush=True)
        sys.exit(0)

    if os.environ.get("REG_SEL_LAB"):
        import sys
        # ── REGIME-CONDITIONAL SELECTION on the adaptive flagship: switch the value metric / conviction by the PIT
        # leadership regime (walk-forward — regime read from prior price + lagged FRED, NOT hand-picked). Both
        # directions tested so a spurious in-sample fit shows up as its inverse ALSO "winning". ──
        _fk = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_rsi")
        base = run(True, True, **_fk)
        print(f"\n=== REG_SEL_LAB: regime-conditional selection (baseline {base['total']:.1f}%) ===", flush=True)
        print(f"{'arm':>16s} {'total':>10s} {'vs base':>9s} {'Sharpe':>7s} {'DD':>8s} {'t':>6s}", flush=True)
        rows = {"baseline": {k: base[k] for k in ('total', 'annual', 'vs_spy', 'sharpe', 'dd', 't_stat', 'months')}}
        for mode in ["quality_off", "quality_on", "conv_on", "conv_off"]:
            r = run(True, True, sel_regime=mode, **_fk)
            print(f"  {mode:>16s} {r['total']:>9.1f}% {r['total']-base['total']:>+8.1f} {r['sharpe']:>7.2f} {r['dd']:>7.1f}% {str(r['t_stat']):>6s}", flush=True)
            rows[mode] = {k: r[k] for k in ('total', 'annual', 'vs_spy', 'sharpe', 'dd', 't_stat', 'months')}
        # CONTROLS: constant conviction (no regime timing). If const_conv_6 ~= conv_off, the "regime" framing is
        # spurious — it's just more conviction (already known to add survivorship-inflated return), NOT regime alpha.
        for cc in [5.0, 6.0]:
            r = run(True, True, conv=cc, **_fk)
            print(f"  {'const_conv_'+str(cc):>16s} {r['total']:>9.1f}% {r['total']-base['total']:>+8.1f} {r['sharpe']:>7.2f} {r['dd']:>7.1f}% {str(r['t_stat']):>6s}", flush=True)
            rows[f"const_conv_{cc}"] = {k: r[k] for k in ('total', 'annual', 'vs_spy', 'sharpe', 'dd', 't_stat', 'months')}
        try:
            from core.models import BacktestResult
            from django.utils import timezone
            BacktestResult.objects.update_or_create(kind="regime_conditional_selection",
                defaults={"payload": {"computed_at": pd.Timestamp.now("UTC").isoformat(), "baseline_total": base["total"],
                                      "arms": rows, "note": "regime-conditional value-metric/conviction switch on adaptive flagship (_rsig PIT leadership)"},
                          "computed_at": timezone.now()})
            print("Saved BacktestResult[regime_conditional_selection]", flush=True)
        except Exception as e:
            print("save skipped:", e, flush=True)
        sys.exit(0)

    if os.environ.get("SI_EXCLUDE_LAB"):
        import sys
        # ── SHORT-INTEREST EXCLUSION on the DEPLOYED flagship (adaptive). Drop names whose PIT short-interest
        # (% shares-out; settlement + 10-bday FINRA dissemination lag; /shares from reports) exceeds a threshold,
        # at selection time. This is the SI anomaly's only return-priority fit — the long-only high-SI leg LAGS SPY,
        # but as a DEFENSIVE, non-pro-cyclical EXCLUSION it can add return. Reports total/DD + monthly-return
        # CORRELATION vs baseline (the diversification check that motivated combining it with the value engine). ──
        _fk = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_rsi")
        base = run(True, True, **_fk)
        b_m = {d: r for d, r in base["monthly"]}
        print(f"\n=== SI_EXCLUDE_LAB: high-short-interest exclusion on adaptive flagship (baseline {base['total']:.1f}%) ===", flush=True)
        print(f"{'arm':>16s} {'total':>10s} {'vs base':>9s} {'Sharpe':>7s} {'DD':>8s} {'t':>6s} {'corr':>6s}", flush=True)
        rows = {"baseline": {k: base[k] for k in ('total', 'annual', 'vs_spy', 'sharpe', 'dd', 't_stat', 'months')}}
        for thr in [0.30, 0.25, 0.20, 0.15, 0.10]:
            r = run(True, True, exclude_si_pct=thr, **_fk)
            r_m = {d: v for d, v in r["monthly"]}
            cm = sorted(set(b_m) & set(r_m))
            corr = float(np.corrcoef([b_m[d] for d in cm], [r_m[d] for d in cm])[0, 1]) if len(cm) > 2 else float("nan")
            print(f"  SI>{thr*100:>4.0f}% exclude {r['total']:>9.1f}% {r['total']-base['total']:>+8.1f} {r['sharpe']:>7.2f} {r['dd']:>7.1f}% {str(r['t_stat']):>6s} {corr:>6.2f}", flush=True)
            k = f"exclude_si_gt_{int(thr*100)}"
            rows[k] = {kk: r[kk] for kk in ('total', 'annual', 'vs_spy', 'sharpe', 'dd', 't_stat', 'months')}
            rows[k]["corr_vs_base"] = corr
        try:
            from core.models import BacktestResult
            from django.utils import timezone
            BacktestResult.objects.update_or_create(kind="si_exclusion_flagship",
                defaults={"payload": {"computed_at": pd.Timestamp.now("UTC").isoformat(),
                                      "baseline_total": base["total"], "arms": rows,
                                      "note": "PIT SI %shares-out exclusion (settlement+10bday) on adaptive flagship"},
                          "computed_at": timezone.now()})
            print("Saved BacktestResult[si_exclusion_flagship]", flush=True)
        except Exception as e:
            print("save skipped:", e, flush=True)
        sys.exit(0)

    if os.environ.get("LIVE_PICK"):
        # ── LIVE-SCANNER PORT (user): emit the CURRENT-month flagship picks using the EXACT validated engine
        # (div4x + stale-book drift + tl_support), via live=True (loop runs one extra month for selection only,
        # no forward return). Single-source => live picks match the backtest BY CONSTRUCTION. Built-in RECONCILE:
        # a non-live run must produce identical picks on the last COMMON month (proves the live guards didn't
        # alter the normal path). Writes .data/studies/live_flagship_picks.json for the dashboard/scanner. ──
        import sys   # NOTE: use module-level json (a local `import json` here shadows it and breaks the delisted map)
        # GAUNTLET-VALIDATED contrarian stack (2026-09-14, survives split-half + net-cost): SI-gate (buy the most-
        # shorted = the value-reversal tail), drop sub-$100M junk, bonds-only park in 0-pick months. tl_support
        # (ungated; 2026-09-14 REGAUNTLET reversed the earlier "failed H2" call — +27% net-of-cost, equal Sharpe,
        # ties/wins 4/5 sub-periods; the SPY-RSI gate needlessly blocked the best entries in weak markets).
        # conv6x DROPPED (tail-leverage, user 2026-09-14) -> default conv4x. See [[additive-lever-sprint]].
        # FLAGSHIP since 2026-12-13 = core minus serial issuers (max_dil=0.30): +13,320%, Sharpe 1.55, DD -25.6% vs
        # adaptive +8,860% / 1.26 once its si_days gate saw real short interest. Keep in sync with _cfgkw["flagship"].
        # + skip RSI(14) > 70 at formation (2026-12-13, user): +20,507%, Sharpe 1.68, both halves better; fragile below 70.
        # + half size when SPY < 50d but >= 200d at formation (2026-12-14, user): +18,890%, Sharpe 1.76, DD -18% vs -25%.
        # + skip short interest > 20% of shares and mktcap < $100M (2026-12-14): +26,994%, Sharpe 1.92, halves 1.96 / 1.86;
        #   SI 15-25% and floor $50-150M all beat the base. Pre-rule book = CONFIG=flagship_nosi.
        _base = dict(country_ok=_is_usca, entry="tl_support", max_dil=0.30, rsi_band=(0, 70), spy200="pullback",
                     exclude_si_pct=0.2, small_min=1e8)
        tr = []; run(True, True, live=True, trace=tr, **_base)               # includes the current (ndate=None) month
        tr2 = []; run(True, True, trace=tr2, **_base)                        # non-live backtest (stops one month short)
        live_month = tr[-1]
        _lv = {t["date"]: signature(t) for t in tr}
        _bt = {t["date"]: signature(t) for t in tr2}
        _common = sorted(set(_lv) & set(_bt))[-1]
        _ok = _lv[_common] == _bt[_common]
        print(f"\n=== LIVE FLAGSHIP PICKS for {live_month['date']} (div4x + drift + tl_support; SAME engine as backtest) ===  exposure {live_month.get('exposure', 1.0)}", flush=True)
        for p in live_month["picks"]:
            if not p.get("ticker"):
                continue
            _mc = p.get("mktcap_usd"); _mc = f"${_mc/1e6:.0f}M" if _mc else "?"
            print(f"  {str(p.get('sector'))[:24]:24} {p['ticker']:8} P/B {p.get('pb')}  {_mc}  conv={p.get('conviction')}", flush=True)
        print(f"\nRECONCILE last common month {_common}: live {'== backtest ✓' if _ok else 'DIFFERS ✗ ' + str((_lv[_common], _bt[_common]))}", flush=True)
        _out = dict(live_month)                          # full trace month: date, top_sectors, all_sectors,
        _out["reconciled"] = _ok                          # deactivated, picks — everything the live scanner needs
        _out["reconcile_month"] = _common                 # to build the /rotation table from this single source
        _dst = Path("/app/.data/studies/live_flagship_picks.json")
        _tmp = _dst.with_name(_dst.name + ".tmp")
        _tmp.write_text(
            json.dumps(_out, indent=2, default=str))
        os.replace(_tmp, _dst)
        print("wrote /app/.data/studies/live_flagship_picks.json", flush=True)
        # forward test: freeze each month's book once its formation date has passed (append-only, first write wins),
        # so picks are on record before their returns exist; forward_score.py scores them from raw closes
        _led = Path("/app/.data/studies/forward_ledger.jsonl")
        _done = {json.loads(l)["date"] for l in _led.read_text().splitlines() if l.strip()} if _led.exists() else set()
        # once the new month has a bar, tr[-1] is that (future) month-end: freeze the latest formation date already passed
        _today = pd.Timestamp.now(tz="America/New_York").strftime("%Y-%m-%d")   # NY date: the UTC clock is a day ahead after 20:00 ET
        _frz = next((t for t in reversed(tr) if str(t["date"])[:10] <= _today), None)
        if _frz is not None and str(_frz["date"])[:10] not in _done:
            key = _frz["date"]
            if key not in _bt or _lv[key] != _bt[key]:
                raise RuntimeError(f"Cannot freeze unreconciled flagship book {key}")
            with _led.open("a") as fh:
                fh.write(json.dumps({"date": str(_frz["date"])[:10], "recorded_at": pd.Timestamp.now("UTC").isoformat(),
                                     "reconciled": True, "exposure": _frz.get("exposure", 1.0), "params": {k: v for k, v in _base.items() if k != "country_ok"},
                                     "picks": [{k: p.get(k) for k in ("ticker", "weight", "sector", "etf", "conviction")}
                                               for p in _frz["picks"] if p.get("ticker")]}, default=str) + "\n")
            print(f"forward ledger: froze {str(_frz['date'])[:10]}", flush=True)
        sys.exit(0)

    if os.environ.get("FLAGSHIP_TRACE"):
        import sys
        # FLAGSHIP is now the CHEAP-P/B × ANALYST-UPSIDE blend (w60) — the one additive lever that beat raw-P/B
        # in both halves + across weights + 4/6 years (2026-08-17, user). Raw-P/B remains as usca_small reference.
        tr = []
        # CONFIG-parameterized trace so each setup gets its own full doc (subtabs -> per-config trades).
        # FLAGSHIP default = ADAPTIVE: raw-value core + 12-month regime switch. Best risk-adjusted (28447%).
        _cfgkw = {
            "flagship": dict(max_dil=0.30, rsi_band=(0, 70), spy200="pullback", exclude_si_pct=0.2, small_min=1e8),   # core minus serial issuers, skip RSI(14) > 70, SI > 20%, mktcap < $100M; half in SPY pullbacks: the deployed flagship
            "flagship_nosi": dict(max_dil=0.30, rsi_band=(0, 70), spy200="pullback"),   # flagship before the SI / $100M floor (2026-12-14)
            "flagship_nopull": dict(max_dil=0.30, rsi_band=(0, 70)),   # flagship before the pullback half-size rule (2026-12-14)
            "flagship_nrsi": dict(max_dil=0.30),   # flagship before the RSI skip (2026-12-13)
            "adaptive": dict(regime_switch="either", regime_signal="multi",
                             quality_gate="si_days", small_min=1e8, no_cash=True),   # gauntlet-validated stack
            "core": dict(),
            "middle": dict(largecap_mode="skip", largecap_keep={"GLD", "SLV", "PPLT", "USO", "UNG", "URA", "LIT",
                                                                 "COPX", "SLX", "REMX", "XLE", "XLB"}),
            "aggressive": dict(largecap_mode="skip"),
            "plain": dict(entry=None, conv=1.0),     # no entry filter, equal weight: the bare sector-accel + cheapest-P/B idea
        }
        _ck = os.environ.get("CONFIG", "flagship")
        _kw = _cfgkw.get(_ck, _cfgkw["flagship"])
        _vk = os.environ.get("VALUE_KEY")
        if _vk:
            _kw = dict(_kw, value_key=_vk)          # override the within-sector selector (e.g. rswk30) for a trace dump
        _lcf = os.environ.get("LC_FILL_BELOW")
        if _lcf:
            _kw = dict(_kw, lc_fill_below=int(_lcf))    # conditional large-cap thin-month fill A/B
        _tf = os.environ.get("THIN_FILL")
        if _tf:
            _kw = dict(_kw, thin_fill=_tf)              # thin-book fill A/B: "etf" | "next"
        if os.environ.get("COST_BPS"):
            _kw = dict(_kw, cost_bps=float(os.environ["COST_BPS"]))   # round-trip cost A/B
        if os.environ.get("QG"):
            _kw = dict(_kw, quality_gate=os.environ["QG"])            # quality-gate A/B (e.g. rev_g, ni_margin)
        if os.environ.get("MAX_DIL"):
            _kw = dict(_kw, max_dil=float(os.environ["MAX_DIL"]))     # serial-issuer exclusion A/B
        if os.environ.get("CONV_SIG"):
            _kw = dict(_kw, conv_signal=os.environ["CONV_SIG"])      # conviction-signal A/B: ad | rsi | both | loss | ad_or_loss
        if os.environ.get("CONV_W"):
            _kw = dict(_kw, conv=float(os.environ["CONV_W"]))        # conviction weight A/B
        if os.environ.get("RSI_SKIP"):
            _kw = dict(_kw, rsi_band=tuple(float(v) for v in os.environ["RSI_SKIP"].split(",")))   # RSI(14) skip band A/B: "lo,hi"
        if os.environ.get("SPY200"):
            _kw = dict(_kw, spy200=os.environ["SPY200"])             # SPY regime exposure A/B: half | cash | pullback
        if os.environ.get("LEV"):
            _kw = dict(_kw, lev=float(os.environ["LEV"]))            # whole-book leverage A/B (no margin cost in-engine)
        if os.environ.get("KW"):
            _kw = dict(_kw, **json.loads(os.environ["KW"]))           # any run() kwarg A/B, e.g. KW='{"rebal": 2}'
        if os.environ.get("TOP5"):
            _kw = dict(_kw, top5=os.environ["TOP5"])                 # two-stage pick A/B: 5 cheapest P/B, then pick5 method (e.g. mom6_hi)
        if os.environ.get("PROFIT"):
            _kw = dict(_kw, profitable=os.environ["PROFIT"] if os.environ["PROFIT"] != "1" else True)   # loss-maker filter A/B: 1 | improving | runway
        perf = run(True, True, country_ok=_is_usca, trace=tr, **{"entry": "tl_support", **_kw})  # tl_support ungated (REGAUNTLET 2026-09-14: +27% net, ties/wins 4/5 periods)
        out = {"computed_at": pd.Timestamp.now("UTC").isoformat(), "arm": f"usca_small_{_ck}", "config": _ck,
               "perf": {k: perf.get(k) for k in ("total", "annual", "vs_spy", "sharpe", "dd", "t_stat", "months",
                                                 "delisted_picks")},
               "params": {"top_n": TOP_N, "small_cap_max": SMALL, "min_dvol": MIN_DVOL, "conv_weight": CONV,
                          "config": _ck, "selector": "cheapest-P/B value in accelerating sectors; " + _ck + " overlay"},
               "monthly_net": perf.get("monthly"),   # (date, NET monthly return) — deployed series for blend studies
               "months": tr}
        suffix = "" if _ck == "flagship" else f"_{_ck}"
        if _vk:
            suffix += f"_{_vk}"                      # keep the deployed flagship_history.json untouched
        if os.environ.get("COST_BPS"):
            suffix += f"_cost{os.environ['COST_BPS']}"   # cost A/B -> own file
        if os.environ.get("QG"):
            suffix += f"_qg{os.environ['QG']}"
        if os.environ.get("MAX_DIL"):
            suffix += f"_dil{os.environ['MAX_DIL']}"
        if os.environ.get("CONV_SIG"):
            suffix += f"_conv{os.environ['CONV_SIG']}"
        if os.environ.get("CONV_W"):
            suffix += f"_w{os.environ['CONV_W']}"
        if os.environ.get("RSI_SKIP"):
            suffix += "_rsi" + os.environ["RSI_SKIP"].replace(",", "-")
        if os.environ.get("SPY200"):
            suffix += "_spy" + os.environ["SPY200"]
        if os.environ.get("LEV"):
            suffix += "_lev" + os.environ["LEV"]
        if os.environ.get("KW"):
            suffix += "_kw" + re.sub(r"[^A-Za-z0-9.]+", "", os.environ["KW"])
        if os.environ.get("TOP5"):
            suffix += "_top5" + os.environ["TOP5"]
        if os.environ.get("PROFIT"):
            suffix += "_prof" + ("" if os.environ["PROFIT"] == "1" else os.environ["PROFIT"])
        if MID_MONTH:
            suffix += "_mid"
        if _lcf:
            suffix += f"_lcf{_lcf}"                  # conditional large-cap-fill A/B -> own file
        if os.environ.get("SLEEVE_ADD"):
            suffix += "_sleeveadd" + Path(os.environ["SLEEVE_ADD"]).stem
        if os.environ.get("ROSTER_ADD"):
            suffix += "_rosteradd"                   # roster-gap A/B -> own file (deployed history untouched)
        if _tf:
            suffix += f"_tf{_tf}"                    # thin-book fill A/B -> own file
        fp = Path(f"/app/.data/studies/flagship_history{suffix}.json")
        fp.parent.mkdir(parents=True, exist_ok=True)
        _tmp = fp.with_name(fp.name + ".tmp")
        _tmp.write_text(json.dumps(out, indent=2, default=str))
        os.replace(_tmp, fp)
        print(f"FLAGSHIP_TRACE[{_ck}] written: {fp}  months={len(tr)}  total={perf.get('total')}%", flush=True)
        sys.exit(0)

    if os.environ.get("SYNTH_ALPHA"):
        # SURVIVORSHIP-FREE RS-ratio alpha test (user 2026-09-21): re-run the synthetic-stock signals on the flagship's
        # WITH-DELISTED universe, with DELISTING-AWARE forward returns (a name that dies mid-window realizes at its last
        # price, or -100% if in bankrupt_tk) — so we can tell if rsi14_ob80 ("RS leader pullback") is real alpha or just
        # survivors. stock/sector-ETF AND stock/SPY; RSI(14) on the ratio close; 63d fwd; both halves (2016-21/2021-26).
        import sys
        from collections import defaultdict as _ddict
        _H = 63; _SP = pd.Timestamp("2021-05-31")
        _spyc = etf_daily[BENCH]["Close"] if BENCH in etf_daily else None   # ETFs/SPY live in etf_daily, NOT stock_daily

        def _tstat(a):
            a = np.asarray(a, float); a = a[np.isfinite(a)]
            return float("nan") if (len(a) < 3 or a.std(ddof=1) == 0) else float(a.mean() / (a.std(ddof=1) / np.sqrt(len(a))))

        def _rsi(c, n):
            d = c.diff(); up = d.clip(lower=0.0); dn = (-d).clip(lower=0.0)
            ru = up.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
            rd = dn.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
            return (100.0 - 100.0 / (1.0 + ru / rd.replace(0.0, np.nan))).fillna(50.0)
        _eof = {}
        for _e in list(accel.columns):
            for _c in sector_cands(_e, True):
                _eof.setdefault(_c, _e)
        _acc = _ddict(lambda: {"stk": [], "ratio": []}); _base = _ddict(list)
        _ndel = sum(1 for _s in _eof if _s in delisted_sector)
        for _stk, _e in _eof.items():
            _sd = stock_daily.get(_stk); _ed = etf_daily.get(_e)          # stock from stock_daily, sector ETF from etf_daily
            if _sd is None or _ed is None or "Close" not in _sd or "Close" not in _ed:
                continue
            _sc = _sd["Close"].dropna(); _sc = _sc[_sc > 0]
            if len(_sc) < 300:
                continue
            _isdel = _stk in delisted_sector
            _lastp = 0.0 if _stk in bankrupt_tk else float(_sc.iloc[-1])
            _sf = _sc.shift(-_H)
            if _isdel:
                _sf = _sf.fillna(_lastp)                        # delisting-aware: realize at death/last (or 0 if bankrupt)
            _sret = _sf / _sc - 1.0
            for _pair, _bc in [("sector", _ed["Close"]), ("spy", _spyc)]:
                if _bc is None:
                    continue
                _idx = _sc.index.intersection(_bc.index)
                if len(_idx) < 300:
                    continue
                _r = (_sc.reindex(_idx) / _bc.reindex(_idx)).replace([np.inf, -np.inf], np.nan).dropna()
                if len(_r) < 300:
                    continue
                _r14 = _rsi(_r, 14)
                _sig = {"rsi14_os30": (_r14.shift(1) < 30) & (_r14 >= 30),
                        "rsi14_os20": (_r14.shift(1) < 20) & (_r14 >= 20),
                        "rsi14_ob80": (_r14.shift(1) > 80) & (_r14 <= 80)}
                _rret = _r.shift(-_H) / _r - 1.0
                _sr = _sret.reindex(_r.index)
                for _half, _mm in [("full", pd.Series(True, index=_r.index)),
                                   ("H1", pd.Series(_r.index <= _SP, index=_r.index)),
                                   ("H2", pd.Series(_r.index > _SP, index=_r.index))]:
                    _bm = _mm & _sr.notna()
                    _base[(_pair, _half)].extend(_sr[_bm].tolist())
                    for _ind, _sg in _sig.items():
                        _m = _sg.fillna(False) & _bm
                        _acc[(_pair, _ind, _half)]["stk"].extend(_sr[_m].tolist())
                        _acc[(_pair, _ind, _half)]["ratio"].extend(_rret.reindex(_r.index)[_m].tolist())

        def _ag(a):
            a = np.asarray(a, float); a = a[np.isfinite(a)]
            return (len(a), round(float(a.mean()) * 100, 3), round(_tstat(a), 2), round(float((a > 0).mean()) * 100, 1)) if len(a) else (0, None, None, None)
        _bm2 = {k: (np.nanmean(v) * 100 if v else 0) for k, v in _base.items()}
        print(f"\n=== SURVIVORSHIP-FREE RS-ratio (with-delisted; {_ndel} delisted in {len(_eof)} names) — edge + H1/H2 ===", flush=True)
        _out = {"note": "survivorship-free, delisting-aware fwd 63d", "signals": {}}
        for _pair in ("sector", "spy"):
            for _ind in ("rsi14_os30", "rsi14_os20", "rsi14_ob80"):
                _line = []
                for _half in ("full", "H1", "H2"):
                    n, m, t, w = _ag(_acc[(_pair, _ind, _half)]["stk"])
                    _edge = round((m - _bm2.get((_pair, _half), 0)), 3) if m is not None else None
                    _line.append((_half, n, _edge, t, w))
                    _out["signals"][f"{_pair}|{_ind}|{_half}"] = dict(n=n, edge=_edge, stk_mean=m, t=t, win=w)
                f = {h: (e, t, w) for h, n, e, t, w in _line}
                _fm = lambda x: (f"{x:+.3f}" if isinstance(x, (int, float)) else "NA")
                ok = "OK " if (isinstance(f["H1"][0], (int, float)) and isinstance(f["H2"][0], (int, float)) and f["H1"][0] > 0 and f["H2"][0] > 0) else "   "
                print(f"  {ok}{_pair:6}|{_ind:11}  full edge={_fm(f['full'][0])} (t{f['full'][1]} win{f['full'][2]})  "
                      f"H1={_fm(f['H1'][0])} H2={_fm(f['H2'][0])}", flush=True)
        try:
            from core.models import BacktestResult as _BR
            from django.utils import timezone as _tz
            _BR.objects.update_or_create(kind="synth_alpha_survfree", defaults=dict(payload=_out, computed_at=_tz.now()))
            print("saved BacktestResult[synth_alpha_survfree]", flush=True)
        except Exception as _e:
            print("save skipped:", _e, flush=True)
        sys.exit(0)

    if os.environ.get("SYNTH_CONFL"):
        # CONFLUENCE (user 2026-09-21): buy a stock only when the SECTOR is oversold-and-turning vs SPY (sector/SPY RSI14
        # crossed up through THR within the last 10d = "primed") AND the STOCK is oversold-and-turning vs that sector
        # (stock/sector RSI14 crosses up through the SAME THR). Survivorship-free (with-delisted, delisting-aware fwd 63d),
        # robust metrics MEDIAN/win/t (means are outlier-garbage on delisted microcaps), both halves. THR in {20,30}.
        import sys
        from collections import defaultdict as _ddict
        _H = 63; _SP = pd.Timestamp("2021-05-31"); _PRIME = 10
        _bspy = etf_daily[BENCH]["Close"] if BENCH in etf_daily else None

        def _rsi(c, n):
            d = c.diff(); up = d.clip(lower=0.0); dn = (-d).clip(lower=0.0)
            ru = up.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
            rd = dn.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
            return (100.0 - 100.0 / (1.0 + ru / rd.replace(0.0, np.nan))).fillna(50.0)

        def _tstat(a):
            a = np.asarray(a, float); a = a[np.isfinite(a)]
            return float("nan") if (len(a) < 3 or a.std(ddof=1) == 0) else float(a.mean() / (a.std(ddof=1) / np.sqrt(len(a))))
        # sector "primed" per (ETF, THR): sector/SPY RSI14 crossed up through THR within the last _PRIME days
        _primed = {}
        for _e in list(accel.columns):
            _ed = etf_daily.get(_e)
            if _ed is None or _bspy is None:
                continue
            _ix = _ed["Close"].index.intersection(_bspy.index)
            _sr = (_ed["Close"].reindex(_ix) / _bspy.reindex(_ix)).replace([np.inf, -np.inf], np.nan).dropna()
            if len(_sr) < 300:
                continue
            _sR = _rsi(_sr, 14)
            for _thr in (20, 30):
                _x = (_sR.shift(1) < _thr) & (_sR >= _thr)
                _primed[(_e, _thr)] = _x.rolling(_PRIME, min_periods=1).max().fillna(0).astype(bool)
        _eof = {}
        for _e in list(accel.columns):
            for _c in sector_cands(_e, True):
                _eof.setdefault(_c, _e)
        # gated: _base[(gate,half)] = gate-only universe; _acc[(thr,gate,half)] = gate AND double-oversold confluence.
        # gates add the flagship VALUE (P/E, P/B) selection + a MIN-VOLUME liquidity floor on top of the confluence.
        _acc = _ddict(list); _base = _ddict(list)
        _GATES = ["raw", "pePos", "peC20", "peC15", "vol5", "peC15_vol5", "pbC15"]
        for _stk, _e in _eof.items():
            _sd = stock_daily.get(_stk); _ed = etf_daily.get(_e)
            if _sd is None or _ed is None or "Close" not in _sd:
                continue
            _sc = _sd["Close"].dropna(); _sc = _sc[_sc > 0]
            if len(_sc) < 300:
                continue
            _isdel = _stk in delisted_sector; _lastp = 0.0 if _stk in bankrupt_tk else float(_sc.iloc[-1])
            _sf = _sc.shift(-_H)
            if _isdel:
                _sf = _sf.fillna(_lastp)
            _sret = _sf / _sc - 1.0
            _ix = _sc.index.intersection(_ed["Close"].index)
            _rs = (_sc.reindex(_ix) / _ed["Close"].reindex(_ix)).replace([np.inf, -np.inf], np.nan).dropna()
            if len(_rs) < 300:
                continue
            _sR = _rsi(_rs, 14); _sr2 = _sret.reindex(_rs.index)
            # PIT value (monthly panels ffilled to daily) + trailing avg $volume as-of each day
            _peL = pe_ttm[_stk].reindex(_rs.index, method="ffill") if _stk in pe_ttm.columns else pd.Series(np.nan, index=_rs.index)
            _pbL = pb[_stk].reindex(_rs.index, method="ffill") if _stk in pb.columns else pd.Series(np.nan, index=_rs.index)
            _dv = ((_sc * _sd["Volume"]).rolling(63, min_periods=20).mean().reindex(_rs.index)
                   if "Volume" in _sd else pd.Series(np.nan, index=_rs.index))
            _gate = {"raw": pd.Series(True, index=_rs.index),
                     "pePos": _peL > 0, "peC20": (_peL > 0) & (_peL < 20), "peC15": (_peL > 0) & (_peL < 15),
                     "vol5": _dv >= 5e6, "peC15_vol5": (_peL > 0) & (_peL < 15) & (_dv >= 5e6),
                     "pbC15": (_pbL > 0) & (_pbL < 1.5)}
            _ent = {}
            for _thr in (20, 30):
                _pr = _primed.get((_e, _thr))
                _stkx = (_sR.shift(1) < _thr) & (_sR >= _thr)
                _ent[_thr] = _stkx.fillna(False) & (_pr.reindex(_rs.index).fillna(False) if _pr is not None else False)
            for _half, _m in [("full", pd.Series(True, index=_rs.index)),
                              ("H1", pd.Series(_rs.index <= _SP, index=_rs.index)),
                              ("H2", pd.Series(_rs.index > _SP, index=_rs.index))]:
                _bm = _m & _sr2.notna()
                for _g in _GATES:
                    _gm = _gate[_g].fillna(False) & _bm
                    _base[(_g, _half)].extend(_sr2[_gm].tolist())
                    for _thr in (20, 30):
                        _acc[(_thr, _g, _half)].extend(_sr2[_ent[_thr] & _gm].tolist())

        def _rob(a):
            a = np.asarray(a, float); a = a[np.isfinite(a)]
            if len(a) < 8:
                return None
            return dict(n=len(a), med=round(float(np.median(a)) * 100, 2), win=round(float((a > 0).mean()) * 100, 1),
                        t=round(_tstat(a), 2))
        print("\n=== CONFLUENCE + VALUE(P/E,P/B)/LIQUIDITY gates — survivorship-free, MEDIAN fwd 63d (edge vs SAME-gate base) ===", flush=True)
        _out = {}
        for _thr in (20, 30):
            for _g in _GATES:
                for _half in ("full", "H1", "H2"):
                    _out[f"thr{_thr}|{_g}|{_half}"] = {"sig": _rob(_acc[(_thr, _g, _half)]), "base": _rob(_base[(_g, _half)])}
                sf = _rob(_acc[(_thr, _g, "full")]); bf = _rob(_base[(_g, "full")])
                if not (sf and bf):
                    continue

                def _edg(h):
                    _s = _rob(_acc[(_thr, _g, h)]); _b = _rob(_base[(_g, h)])
                    return round(_s["med"] - _b["med"], 2) if (_s and _b) else None
                e1 = _edg("H1"); e2 = _edg("H2")
                _fm = lambda x: (f"{x:+.2f}" if isinstance(x, (int, float)) else "NA")
                ok = "OK " if (isinstance(e1, float) and isinstance(e2, float) and e1 > 0 and e2 > 0) else "   "
                print(f"  {ok}THR{_thr} {_g:12} n={sf['n']:>5} MEDedge={round(sf['med'] - bf['med'], 2):+.2f} "
                      f"(H1 {_fm(e1)} H2 {_fm(e2)}) win={sf['win']}(b{bf['win']}) t={sf['t']}", flush=True)
        try:
            from core.models import BacktestResult as _BR
            from django.utils import timezone as _tz
            _BR.objects.update_or_create(kind="synth_confluence_gated", defaults=dict(payload=_out, computed_at=_tz.now()))
            print("saved BacktestResult[synth_confluence_gated]", flush=True)
        except Exception as _e:
            print("save skipped:", _e, flush=True)
        sys.exit(0)

    if os.environ.get("EXPORT_PANELS"):
        # GENERIC research-data export (NOT strategy logic): pickle the expensive PIT panels + universe / sector maps
        # so standalone research scripts can reuse them without re-deriving EDGAR-PIT fundamentals. Env EXPORT_PANELS=<path>.
        import sys, pickle
        _path = os.environ["EXPORT_PANELS"]
        _bundle = dict(pb=pb, pe_ttm=pe_ttm, mktcap_usd=mktcap_usd, midx=midx, common=list(common),
                       surv_sector=dict(surv_sector), delisted_sector=dict(delisted_sector),
                       bankrupt_tk=set(bankrupt_tk), bench=BENCH)
        _aw_tmp = str(_path) + ".tmp"
        with open(_aw_tmp, "wb") as _fh:
            pickle.dump(_bundle, _fh, protocol=4)
        os.replace(_aw_tmp, _path)
        print(f"EXPORT_PANELS: wrote {_path} (pb{pb.shape} pe{pe_ttm.shape} mcap{mktcap_usd.shape} "
              f"universe={len(common)} sectors={len(set(surv_sector.values()))})", flush=True)
        sys.exit(0)


    if os.environ.get("RSWK30_AB"):
        # DEPLOYED A/B: does the weekly RS-30 entry tilt lift the flagship's actual TOTAL return? Same adaptive stack,
        # within-sector pick = cheapest-P/B (baseline) vs rswk30 (freshest weekly RS-30 cross among top-5 cheap). (user)
        import sys, numpy as _np
        _base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_support",
                     quality_gate="si_days", small_min=1e8, no_cash=True)

        def _half(p):
            m = p.get("monthly") or []
            if not m:
                return (None, None)
            r = [x[1] for x in m]; h = len(r) // 2
            return (round((_np.prod([1 + x for x in r[:h]]) - 1) * 100, 1),
                    round((_np.prod([1 + x for x in r[h:]]) - 1) * 100, 1))
        for _lab, _vk in [("flagship (cheapest-P/B)", None), ("+ weekly RS-30 entry tilt", "rswk30")]:
            kw = dict(_base)
            if _vk:
                kw["value_key"] = _vk
            p = run(True, True, **kw); h1, h2 = _half(p)
            print(f"[{_lab:26}] total={p.get('total'):>12,.0f}%  CAGR={p.get('annual'):.1f}  Sharpe={p.get('sharpe'):.2f}  "
                  f"DD={p.get('dd'):.1f}%  vsSPY={p.get('vs_spy')}  half1={h1}% half2={h2}%", flush=True)
        sys.exit(0)

    if os.environ.get("SYNTH_ADAPT"):
        # REGIME-ADAPTIVE value entry tilt (user 2026-09-21): among cheap-value names, time the within-sector entry by RS,
        # FLIPPING with the flagship's own regime signal (multi_fav): value-favorable regime -> oversold-vs-sector (mean-
        # reversion); momentum regime -> RS breakout. Compare adaptive vs oversold-only vs breakout-only. Survivorship-
        # free, MEDIAN edge vs same-gate-fold baseline, 5 folds. If adaptive is + in ALL folds it's a wireable tilt.
        import sys
        from collections import defaultdict as _ddict
        _WK = bool(os.environ.get("WEEKLY"))            # timeframe: daily (default) or weekly bars for the RS ratio
        _H = 13 if _WK else 63                          # ~3mo forward: 13 weekly bars or 63 trading days
        _THR = 30; _MINLEN = 60 if _WK else 300; _PW = 3 if _WK else 10; _BW = 26 if _WK else 126
        _res = (lambda s: s.resample("W-FRI").last().dropna()) if _WK else (lambda s: s)
        FOLDS = [("F1_16-18", "2016-05-01", "2018-04-30"), ("F2_18-20", "2018-05-01", "2020-04-30"),
                 ("F3_20-22", "2020-05-01", "2022-04-30"), ("F4_22-24", "2022-05-01", "2024-04-30"),
                 ("F5_24-26", "2024-05-01", "2100-01-01")]
        _bspy = etf_daily[BENCH]["Close"] if BENCH in etf_daily else None
        _reg = multi_fav.reindex(midx).astype(bool)     # flagship value/small/commodity regime (True=value-favorable)

        def _rsi(c, n):
            d = c.diff(); up = d.clip(lower=0.0); dn = (-d).clip(lower=0.0)
            ru = up.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
            rd = dn.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
            return (100.0 - 100.0 / (1.0 + ru / rd.replace(0.0, np.nan))).fillna(50.0)

        def _tstat(a):
            a = np.asarray(a, float); a = a[np.isfinite(a)]
            return float("nan") if (len(a) < 3 or a.std(ddof=1) == 0) else float(a.mean() / (a.std(ddof=1) / np.sqrt(len(a))))
        _primed = {}
        for _e in list(accel.columns):
            _ed = etf_daily.get(_e)
            if _ed is None or _bspy is None:
                continue
            _ix = _ed["Close"].index.intersection(_bspy.index)
            _sr = _res((_ed["Close"].reindex(_ix) / _bspy.reindex(_ix)).replace([np.inf, -np.inf], np.nan).dropna())
            if len(_sr) < _MINLEN:
                continue
            _sR = _rsi(_sr, 14); _x = (_sR.shift(1) < _THR) & (_sR >= _THR)
            _primed[_e] = _x.rolling(_PW, min_periods=1).max().fillna(0).astype(bool)
        _eof = {}
        for _e in list(accel.columns):
            for _c in sector_cands(_e, True):
                _eof.setdefault(_c, _e)
        VARIS = ["oversold", "breakout", "adaptive"]
        _acc = _ddict(list); _base = _ddict(list)
        for _stk, _e in _eof.items():
            _sd = stock_daily.get(_stk); _ed = etf_daily.get(_e)
            if _sd is None or _ed is None or "Close" not in _sd:
                continue
            _sc = _sd["Close"].dropna(); _sc = _sc[_sc > 0]; _sc = _res(_sc)
            if len(_sc) < _MINLEN:
                continue
            _isdel = _stk in delisted_sector; _lastp = 0.0 if _stk in bankrupt_tk else float(_sc.iloc[-1])
            _sf = _sc.shift(-_H)
            if _isdel:
                _sf = _sf.fillna(_lastp)
            _sret = _sf / _sc - 1.0
            _ec = _res(_ed["Close"])
            _ix = _sc.index.intersection(_ec.index)
            _rs = (_sc.reindex(_ix) / _ec.reindex(_ix)).replace([np.inf, -np.inf], np.nan).dropna()
            if len(_rs) < _MINLEN:
                continue
            _sR = _rsi(_rs, 14); _sr2 = _sret.reindex(_rs.index)
            _pr = _primed.get(_e)
            _oversold = ((_sR.shift(1) < _THR) & (_sR >= _THR)).fillna(False) & (_pr.reindex(_rs.index).fillna(False) if _pr is not None else False)
            _pm = _rs.shift(1).rolling(_BW, min_periods=max(20, _BW // 2)).max()
            _breakout = (_rs > _pm) & (_rs.shift(1) <= _pm)
            _regd = _reg.reindex(_rs.index, method="ffill").fillna(True).astype(bool)
            _adaptive = (_regd & _oversold.fillna(False)) | ((~_regd) & _breakout.fillna(False))
            _ent = {"oversold": _oversold.fillna(False), "breakout": _breakout.fillna(False), "adaptive": _adaptive.fillna(False)}
            _pbL = pb[_stk].reindex(_rs.index, method="ffill") if _stk in pb.columns else pd.Series(np.nan, index=_rs.index)
            _gate = (_pbL > 0) & (_pbL < 1.5)                              # cheap P/B (best value gate for both timers)
            for _fn, _s0, _s1 in FOLDS:
                _fm = pd.Series((_rs.index >= pd.Timestamp(_s0)) & (_rs.index <= pd.Timestamp(_s1)), index=_rs.index) & _sr2.notna() & _gate.fillna(False)
                _base[_fn].extend(_sr2[_fm].tolist())
                for _v in VARIS:
                    _acc[(_v, _fn)].extend(_sr2[_ent[_v] & _fm].tolist())

        def _med(a):
            a = np.asarray(a, float); a = a[np.isfinite(a)]
            return (len(a), round(float(np.median(a)) * 100, 2), round(float((a > 0).mean()) * 100, 1)) if len(a) >= 8 else (len(a), None, None)
        print(f"\n=== REGIME-ADAPTIVE value entry [{'WEEKLY' if _WK else 'DAILY'}] (cheap P/B; oversold in value-regime, breakout in momentum) — 5-fold MEDIAN edge ===", flush=True)
        _out = {}
        for _v in VARIS:
            cells = []; pos = 0
            for _fn, _, _ in FOLDS:
                n, m, w = _med(_acc[(_v, _fn)]); bn, bm, bw = _med(_base[_fn])
                e = round(m - bm, 2) if (m is not None and bm is not None) else None
                cells.append((_fn, n, e)); _out[f"{_v}|{_fn}"] = dict(n=n, edge=e, win=w)
                if isinstance(e, float) and e > 0:
                    pos += 1
            print(f"  [{_v:9}] folds+={pos}/5  " + "  ".join(
                f"{fn.split('_')[0]}:{'NA' if e is None else f'{e:+.2f}'}(n{n})" for fn, n, e in cells), flush=True)
        try:
            from core.models import BacktestResult as _BR
            from django.utils import timezone as _tz
            _kind = "synth_adaptive_wk" if _WK else "synth_adaptive"
            _BR.objects.update_or_create(kind=_kind, defaults=dict(payload=_out, computed_at=_tz.now()))
            print(f"saved BacktestResult[{_kind}]", flush=True)
        except Exception as _e:
            print("save skipped:", _e, flush=True)
        sys.exit(0)

    if os.environ.get("TREND_SYNTH"):
        # TREND indicators on the synthetic stock/sector ratio (user 2026-09-21): Heikin-Ashi flip + MA golden-cross +
        # reclaim-100 + new-126d-high, value-gated (cheap P/E+$5M vol, cheap P/B), survivorship-free, 5 folds. Hypothesis:
        # trend/momentum is the COMPLEMENT to oversold — works in the momentum-bull regime (F3 2020-22) where oversold fails.
        import sys
        from collections import defaultdict as _ddict
        _H = 63
        FOLDS = [("F1_16-18", "2016-05-01", "2018-04-30"), ("F2_18-20", "2018-05-01", "2020-04-30"),
                 ("F3_20-22", "2020-05-01", "2022-04-30"), ("F4_22-24", "2022-05-01", "2024-04-30"),
                 ("F5_24-26", "2024-05-01", "2100-01-01")]

        def _tstat(a):
            a = np.asarray(a, float); a = a[np.isfinite(a)]
            return float("nan") if (len(a) < 3 or a.std(ddof=1) == 0) else float(a.mean() / (a.std(ddof=1) / np.sqrt(len(a))))

        def _ha_open(o, h, l, c):
            hc = (o + h + l + c) / 4.0; ho = hc.to_numpy(dtype=float, copy=True)
            ho[0] = (float(o.iloc[0]) + float(c.iloc[0])) / 2.0; cv = hc.to_numpy(dtype=float)
            for i in range(1, len(ho)):
                ho[i] = (ho[i - 1] + cv[i - 1]) / 2.0
            return pd.Series(ho, index=c.index), hc
        _eof = {}
        for _e in list(accel.columns):
            for _c in sector_cands(_e, True):
                _eof.setdefault(_c, _e)
        GATES = ["raw", "peC15_vol5", "pbC15"]
        INDS = ["ha_flip", "ma_gx", "reclaim100", "newhi126"]
        _acc = _ddict(list); _base = _ddict(list)
        for _stk, _e in _eof.items():
            _sd = stock_daily.get(_stk); _ed = etf_daily.get(_e)
            if _sd is None or _ed is None or "Close" not in _sd or "Open" not in _sd or "Open" not in _ed:
                continue
            _sc = _sd["Close"].dropna(); _sc = _sc[_sc > 0]
            if len(_sc) < 300:
                continue
            _isdel = _stk in delisted_sector; _lastp = 0.0 if _stk in bankrupt_tk else float(_sc.iloc[-1])
            _sf = _sc.shift(-_H)
            if _isdel:
                _sf = _sf.fillna(_lastp)
            _sret = _sf / _sc - 1.0
            _ix = _sc.index.intersection(_ed["Close"].index)
            if len(_ix) < 300:
                continue
            # ratio OHLC (approx): high = stock_high/etf_low, low = stock_low/etf_high
            _ro = (_sd["Open"].reindex(_ix) / _ed["Open"].reindex(_ix))
            _rh = (_sd["High"].reindex(_ix) / _ed["Low"].reindex(_ix))
            _rl = (_sd["Low"].reindex(_ix) / _ed["High"].reindex(_ix))
            _rc = (_sc.reindex(_ix) / _ed["Close"].reindex(_ix))
            _df = pd.DataFrame({"o": _ro, "h": _rh, "l": _rl, "c": _rc}).replace([np.inf, -np.inf], np.nan).dropna()
            if len(_df) < 300:
                continue
            _rc = _df["c"]
            _ho, _hc = _ha_open(_df["o"], _df["h"], _df["l"], _rc)
            _green = _hc > _ho
            _s20 = _rc.rolling(20, min_periods=20).mean(); _s50 = _rc.rolling(50, min_periods=50).mean()
            _s100 = _rc.rolling(100, min_periods=100).mean(); _pm = _rc.shift(1).rolling(126, min_periods=100).max()
            _sig = {"ha_flip": _green & (~_green.shift(1, fill_value=False)),
                    "ma_gx": (_s20 > _s50) & (_s20.shift(1) <= _s50.shift(1)),
                    "reclaim100": (_rc > _s100) & (_rc.shift(1) <= _s100.shift(1)),
                    "newhi126": (_rc > _pm) & (_rc.shift(1) <= _pm)}
            _peL = pe_ttm[_stk].reindex(_df.index, method="ffill") if _stk in pe_ttm.columns else pd.Series(np.nan, index=_df.index)
            _pbL = pb[_stk].reindex(_df.index, method="ffill") if _stk in pb.columns else pd.Series(np.nan, index=_df.index)
            _dv = ((_sc * _sd["Volume"]).rolling(63, min_periods=20).mean().reindex(_df.index)
                   if "Volume" in _sd else pd.Series(np.nan, index=_df.index))
            _gate = {"raw": pd.Series(True, index=_df.index),
                     "peC15_vol5": (_peL > 0) & (_peL < 15) & (_dv >= 5e6), "pbC15": (_pbL > 0) & (_pbL < 1.5)}
            _sr2 = _sret.reindex(_df.index)
            for _fn, _s0, _s1 in FOLDS:
                _fm = pd.Series((_df.index >= pd.Timestamp(_s0)) & (_df.index <= pd.Timestamp(_s1)), index=_df.index) & _sr2.notna()
                for _g in GATES:
                    _gm = _gate[_g].fillna(False) & _fm
                    _base[(_g, _fn)].extend(_sr2[_gm].tolist())
                    for _in in INDS:
                        _acc[(_in, _g, _fn)].extend(_sr2[_sig[_in].fillna(False) & _gm].tolist())

        def _med(a):
            a = np.asarray(a, float); a = a[np.isfinite(a)]
            return (len(a), round(float(np.median(a)) * 100, 2)) if len(a) >= 8 else (len(a), None)
        print("\n=== TREND indicators on synthetic stock/sector — value-gated, survivorship-free, MEDIAN edge vs same-gate-fold base, 5 folds ===", flush=True)
        _out = {}
        for _in in INDS:
            for _g in ("peC15_vol5", "pbC15"):
                cells = []; pos = 0
                for _fn, _, _ in FOLDS:
                    n, m = _med(_acc[(_in, _g, _fn)]); bn, bm = _med(_base[(_g, _fn)])
                    e = round(m - bm, 2) if (m is not None and bm is not None) else None
                    cells.append((_fn, n, e)); _out[f"{_in}|{_g}|{_fn}"] = dict(n=n, edge=e)
                    if isinstance(e, float) and e > 0:
                        pos += 1
                print(f"  [{_in:10} {_g:11}] folds+={pos}/5  " + "  ".join(
                    f"{fn.split('_')[0]}:{'NA' if e is None else f'{e:+.2f}'}(n{n})" for fn, n, e in cells), flush=True)
        try:
            from core.models import BacktestResult as _BR
            from django.utils import timezone as _tz
            _BR.objects.update_or_create(kind="trend_synth", defaults=dict(payload=_out, computed_at=_tz.now()))
            print("saved BacktestResult[trend_synth]", flush=True)
        except Exception as _e:
            print("save skipped:", _e, flush=True)
        sys.exit(0)

    if os.environ.get("ROLL_CONFL"):
        # ROLLING walk-forward of the VALUE-GATED double-oversold confluence (the wireable signal). 5 disjoint ~2yr folds,
        # THR30, gates {raw, cheapP/E<15+$5M vol, cheapP/B<1.5}, survivorship-free, MEDIAN edge vs same-gate-same-fold
        # baseline. Robust if edge > 0 in MOST folds. Env for wiring decision.
        import sys
        from collections import defaultdict as _ddict
        _H = 63; _THR = 30
        FOLDS = [("F1_16-18", "2016-05-01", "2018-04-30"), ("F2_18-20", "2018-05-01", "2020-04-30"),
                 ("F3_20-22", "2020-05-01", "2022-04-30"), ("F4_22-24", "2022-05-01", "2024-04-30"),
                 ("F5_24-26", "2024-05-01", "2100-01-01")]
        _bspy = etf_daily[BENCH]["Close"] if BENCH in etf_daily else None

        def _rsi(c, n):
            d = c.diff(); up = d.clip(lower=0.0); dn = (-d).clip(lower=0.0)
            ru = up.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
            rd = dn.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
            return (100.0 - 100.0 / (1.0 + ru / rd.replace(0.0, np.nan))).fillna(50.0)

        def _tstat(a):
            a = np.asarray(a, float); a = a[np.isfinite(a)]
            return float("nan") if (len(a) < 3 or a.std(ddof=1) == 0) else float(a.mean() / (a.std(ddof=1) / np.sqrt(len(a))))
        _primed = {}
        for _e in list(accel.columns):
            _ed = etf_daily.get(_e)
            if _ed is None or _bspy is None:
                continue
            _ix = _ed["Close"].index.intersection(_bspy.index)
            _sr = (_ed["Close"].reindex(_ix) / _bspy.reindex(_ix)).replace([np.inf, -np.inf], np.nan).dropna()
            if len(_sr) < 300:
                continue
            _sR = _rsi(_sr, 14); _x = (_sR.shift(1) < _THR) & (_sR >= _THR)
            _primed[_e] = _x.rolling(10, min_periods=1).max().fillna(0).astype(bool)
        _eof = {}
        for _e in list(accel.columns):
            for _c in sector_cands(_e, True):
                _eof.setdefault(_c, _e)
        GATES = ["raw", "peC15_vol5", "pbC15"]
        _acc = _ddict(list); _base = _ddict(list)
        for _stk, _e in _eof.items():
            _sd = stock_daily.get(_stk); _ed = etf_daily.get(_e)
            if _sd is None or _ed is None or "Close" not in _sd:
                continue
            _sc = _sd["Close"].dropna(); _sc = _sc[_sc > 0]
            if len(_sc) < 300:
                continue
            _isdel = _stk in delisted_sector; _lastp = 0.0 if _stk in bankrupt_tk else float(_sc.iloc[-1])
            _sf = _sc.shift(-_H)
            if _isdel:
                _sf = _sf.fillna(_lastp)
            _sret = _sf / _sc - 1.0
            _ix = _sc.index.intersection(_ed["Close"].index)
            _rs = (_sc.reindex(_ix) / _ed["Close"].reindex(_ix)).replace([np.inf, -np.inf], np.nan).dropna()
            if len(_rs) < 300:
                continue
            _sR = _rsi(_rs, 14); _sr2 = _sret.reindex(_rs.index)
            _pr = _primed.get(_e)
            _stkx = (_sR.shift(1) < _THR) & (_sR >= _THR)
            _entry = _stkx.fillna(False) & (_pr.reindex(_rs.index).fillna(False) if _pr is not None else False)
            _peL = pe_ttm[_stk].reindex(_rs.index, method="ffill") if _stk in pe_ttm.columns else pd.Series(np.nan, index=_rs.index)
            _pbL = pb[_stk].reindex(_rs.index, method="ffill") if _stk in pb.columns else pd.Series(np.nan, index=_rs.index)
            _dv = ((_sc * _sd["Volume"]).rolling(63, min_periods=20).mean().reindex(_rs.index)
                   if "Volume" in _sd else pd.Series(np.nan, index=_rs.index))
            _gate = {"raw": pd.Series(True, index=_rs.index),
                     "peC15_vol5": (_peL > 0) & (_peL < 15) & (_dv >= 5e6),
                     "pbC15": (_pbL > 0) & (_pbL < 1.5)}
            for _fn, _s0, _s1 in FOLDS:
                _fm = pd.Series((_rs.index >= pd.Timestamp(_s0)) & (_rs.index <= pd.Timestamp(_s1)), index=_rs.index) & _sr2.notna()
                for _g in GATES:
                    _gm = _gate[_g].fillna(False) & _fm
                    _base[(_g, _fn)].extend(_sr2[_gm].tolist())
                    _acc[(_g, _fn)].extend(_sr2[_entry & _gm].tolist())

        def _med(a):
            a = np.asarray(a, float); a = a[np.isfinite(a)]
            return (len(a), round(float(np.median(a)) * 100, 2), round(float((a > 0).mean()) * 100, 1), round(_tstat(a), 2)) if len(a) >= 8 else (len(a), None, None, None)
        print("\n=== ROLLING WF: value-gated double-oversold confluence (THR30) — MEDIAN edge vs same-gate-same-fold base ===", flush=True)
        _out = {}
        for _g in GATES:
            _pos = 0; _cells = []
            for _fn, _, _ in FOLDS:
                n, m, w, t = _med(_acc[(_g, _fn)]); bn, bm, bw, bt = _med(_base[(_g, _fn)])
                edge = round(m - bm, 2) if (m is not None and bm is not None) else None
                _cells.append((_fn, n, edge, w, t)); _out[f"{_g}|{_fn}"] = dict(n=n, edge=edge, sig_med=m, base_med=bm, win=w, t=t)
                if isinstance(edge, float) and edge > 0:
                    _pos += 1
            print(f"  [{_g:11}] folds+={_pos}/5  " + "  ".join(
                f"{fn.split('_')[0]}:{'NA' if e is None else f'{e:+.2f}'}(n{n})" for fn, n, e, w, t in _cells), flush=True)
        try:
            from core.models import BacktestResult as _BR
            from django.utils import timezone as _tz
            _BR.objects.update_or_create(kind="confl_rolling_wf", defaults=dict(payload=_out, computed_at=_tz.now()))
            print("saved BacktestResult[confl_rolling_wf]", flush=True)
        except Exception as _e:
            print("save skipped:", _e, flush=True)
        sys.exit(0)

    if os.environ.get("PFCF_AB"):
        # A/B: swap the flagship VALUE SELECTOR to Price/Free-Cash-Flow (cheapest POSITIVE P/FCF) vs the deployed
        # drift-P/B, on the identical adaptive stack (user test 2026-09-21). EDGAR_DATES honored as set in env.
        import sys, numpy as _np
        _base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_support",
                     quality_gate="si_days", small_min=1e8, no_cash=True)

        def _half(perf):
            m = perf.get("monthly") or []
            if not m:
                return (None, None)
            r = [x[1] for x in m]; h = len(r) // 2
            return (round((_np.prod([1 + x for x in r[:h]]) - 1) * 100, 1),
                    round((_np.prod([1 + x for x in r[h:]]) - 1) * 100, 1))
        for _lab, _vk in [("drift-P/B (deployed)", None), ("P/FCF (cheapest +ve)", "pfcf")]:
            kw = dict(_base)
            if _vk:
                kw["value_key"] = _vk
            p = run(True, True, **kw)
            h1, h2 = _half(p)
            print(f"[{_lab:22}] total={p.get('total'):>12,.0f}%  CAGR={p.get('annual'):.1f}  "
                  f"Sharpe={p.get('sharpe'):.2f}  DD={p.get('dd'):.1f}%  vsSPY={p.get('vs_spy')}  "
                  f"half1={h1}% half2={h2}%", flush=True)
        sys.exit(0)

    if os.environ.get("DIGEST_AB"):
        # SECONDARY-HYPOTHESIS test (user 2026-09-21): does the value/P-B pick improve when book has had time to be
        # DIGESTED by the market? Add N business days to EVERY (8-K-based) avail_date and sweep. SHARPE rising with the
        # lag = a real, usable effect (book the market has repriced selects better); only the TOTAL moving = tail-noise.
        import sys, numpy as _np
        _base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_support",
                     quality_gate="si_days", small_min=1e8, no_cash=True)

        def _half(perf):
            m = perf.get("monthly") or []
            if not m:
                return (None, None)
            r = [x[1] for x in m]; h = len(r) // 2
            return (round((_np.prod([1 + x for x in r[:h]]) - 1) * 100, 1),
                    round((_np.prod([1 + x for x in r[h:]]) - 1) * 100, 1))
        # SINGLE run honoring the ambient AVAIL_EXTRA_LAG_BD (applied when panels were built) — the lag must be set as a
        # PROCESS env (docker -e), because build() constructs the avail panels ONCE; loop-in-process can't rebuild them.
        p = run(True, True, **_base)
        h1, h2 = _half(p)
        print(f"[digest +{os.environ.get('AVAIL_EXTRA_LAG_BD', '0')}bd] total={p.get('total'):>12,.0f}%  "
              f"CAGR={p.get('annual'):.1f}  Sharpe={p.get('sharpe'):.3f}  DD={p.get('dd'):.1f}%  "
              f"half1={h1}% half2={h2}%", flush=True)
        sys.exit(0)

    if os.environ.get("ROLL_DIGEST"):
        # ROLLING walk-forward of the digest lag (user 2026-09-21): for the ambient AVAIL_EXTRA_LAG_BD, evaluate the
        # adaptive stack over 5 DISJOINT ~2-year folds. Run one process per lag (detached). A robust effect = a positive
        # lag beats lag 0 on Sharpe in MOST folds; a fragile one flips fold-to-fold.
        import sys
        _base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_support",
                     quality_gate="si_days", small_min=1e8, no_cash=True)
        _lag = os.environ.get("AVAIL_EXTRA_LAG_BD", "0")
        FOLDS = [("F1_16-18", "2016-05-01", "2018-04-30"), ("F2_18-20", "2018-05-01", "2020-04-30"),
                 ("F3_20-22", "2020-05-01", "2022-04-30"), ("F4_22-24", "2022-05-01", "2024-04-30"),
                 ("F5_24-26", "2024-05-01", None)]
        for _pn, _sd, _ed in FOLDS:
            kw = dict(_base, start_date=_sd)
            if _ed:
                kw["end_date"] = _ed
            p = run(True, True, **kw)
            print(f"[lag +{_lag:>2}bd | {_pn:9}] Sharpe={p.get('sharpe'):.3f}  CAGR={p.get('annual'):.1f}  "
                  f"DD={p.get('dd'):.1f}%  total={p.get('total'):>10,.0f}%", flush=True)
        sys.exit(0)

    if os.environ.get("WF_DIGEST"):
        # WALK-FORWARD validation of the digest lag (user 2026-09-21): for the ambient AVAIL_EXTRA_LAG_BD (applied at
        # panel-build), evaluate the adaptive stack over FULL + two disjoint sub-periods. Run one process per lag. If the
        # Sharpe-optimal lag is STABLE (~same) across BOTH halves -> real, usable; if it jumps around -> overfit, drop.
        import sys
        _base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_support",
                     quality_gate="si_days", small_min=1e8, no_cash=True)
        _lag = os.environ.get("AVAIL_EXTRA_LAG_BD", "0")
        for _pn, _sd, _ed in [("FULL", None, None), ("H1_16-21", None, "2021-05-31"), ("H2_21-26", "2021-06-01", None)]:
            kw = dict(_base)
            if _sd:
                kw["start_date"] = _sd
            if _ed:
                kw["end_date"] = _ed
            p = run(True, True, **kw)
            print(f"[lag +{_lag:>2}bd | {_pn:9}] total={p.get('total'):>12,.0f}%  CAGR={p.get('annual'):.1f}  "
                  f"Sharpe={p.get('sharpe'):.3f}  DD={p.get('dd'):.1f}%", flush=True)
        sys.exit(0)

    if os.environ.get("GATE_AB"):
        # A/B REMOVING the small-cap gate on the DEPLOYED adaptive flagship (user: mega sleeves like Mag7/QQQ never
        # pick because their AAPL/MSFT/NVDA constituents fail the small-cap cap — let them in). small_only True (base)
        # vs False (all-cap). Reports total/CAGR/Sharpe + halves + how many picks are large-cap (>=$2B) + whether any
        # mega/index sleeve fielded a pick. Same adaptive stack otherwise.
        import sys, numpy as _np
        _base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_support",
                     quality_gate="si_days", small_min=1e8, no_cash=True)
        MEGA = {"Mag 7", "Nasdaq 100", "S&P 500", "Dow Jones", "Total Market", "Russell 1000 / Large Cap",
                "Equal-Weight S&P", "Growth", "Value", "Momentum", "Dividend", "Mid Cap"}

        def _halves(monthly):
            s = pd.Series({pd.Timestamp(d): float(v) for d, v in (monthly or [])}).sort_index()

            def _st(x):
                if len(x) < 12:
                    return (float("nan"),) * 3
                eq = (1 + x).prod(); cagr = eq ** (12 / len(x)) - 1 if eq > 0 else -1
                return (round((eq - 1) * 100), round(cagr * 100, 1), round(x.mean() / x.std() * _np.sqrt(12), 2) if x.std() > 0 else 0)
            mid = len(s) // 2
            return _st(s), _st(s.iloc[:mid]), _st(s.iloc[mid:])

        print("\n=== GATE_AB: small-cap gate ON (flagship) vs OFF (all-cap) — deployed adaptive ===", flush=True)
        print(f"{'arm':>18} {'total%':>11} {'CAGR':>6} {'Sh':>5}   {'H1':>20} {'H2':>20}  {'%largecap':>9} {'megaSleevePicks':>15}", flush=True)
        _res = {}
        for lab, so in [("gate ON (small)", True), ("gate OFF (all-cap)", False)]:
            tr = []
            perf = run(True, so, trace=tr, **_base)
            full, h1, h2 = _halves(perf.get("monthly"))
            allp = [p for m in tr for p in m.get("picks", []) if p.get("ticker")]
            nlarge = sum(1 for p in allp if (p.get("mktcap_usd") or 0) >= 2e9)
            mega = sorted({p["sector"] for p in allp if p.get("sector") in MEGA})
            _res[lab] = {"total": full[0], "cagr": full[1], "sharpe": full[2], "h1": h1, "h2": h2,
                         "pct_largecap": round(100 * nlarge / max(1, len(allp)), 1), "mega_sleeve_picks": mega}
            print(f"{lab:>18} {perf.get('total'):>11.0f} {full[1]:>5.1f}% {full[2]:>5.2f}   {str(h1):>20} {str(h2):>20}  "
                  f"{100*nlarge/max(1,len(allp)):>8.1f}% {(','.join(mega) if mega else 'none'):>15}", flush=True)
        try:
            from core.models import BacktestResult
            from django.utils import timezone
            BacktestResult.objects.update_or_create(kind="smallcap_gate_ab", defaults={"payload": _res, "computed_at": timezone.now()})
            print("Saved BacktestResult[smallcap_gate_ab]", flush=True)
        except Exception as _e:
            print("save skipped:", _e, flush=True)
        sys.exit(0)

    if os.environ.get("PROXY_AB"):
        # A/B (user): when an accelerating sector fields NO qualifying small-cap value stock — its roster is large-cap
        # majors (Oil/Energy XOM/CVX/EOG, Gold NEM/Barrick/AEM) or a raw commodity ETF (USO/GLD/PPLT) — the deployed
        # flagship SKIPS the slot. Test HOLDING the ETF proxy instead: proxy_etf=False (deployed skip) vs True (hold any
        # skipped ETF) vs {"commodity"} (hold only commodity ETFs, still skip foreign/bond). Same deployed adaptive
        # stack. Reports total/CAGR/Sharpe/DD + both halves + per-year. Relitigates [[etf-proxy-and-skips-refuted]] on
        # the CURRENT engine. Saves BacktestResult[proxy_etf_ab].
        import sys, numpy as _np
        _base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_support",
                     quality_gate="si_days", small_min=1e8, no_cash=True)

        def _summ(monthly):
            s = pd.Series({pd.Timestamp(d): float(v) for d, v in (monthly or [])}).sort_index()

            def _st(x):
                if len(x) < 12:
                    return (float("nan"),) * 4
                eq = (1 + x).prod(); cagr = eq ** (12 / len(x)) - 1 if eq > 0 else -1
                dd = ((1 + x).cumprod() / (1 + x).cumprod().cummax().clip(lower=1) - 1).min()
                return (round((eq - 1) * 100), round(cagr * 100, 1),
                        round(x.mean() / x.std() * _np.sqrt(12), 2) if x.std() > 0 else 0, round(dd * 100, 1))
            mid = len(s) // 2
            py = {int(y): round(((1 + s[s.index.year == y]).prod() - 1) * 100, 1) for y in sorted(set(s.index.year))}
            return _st(s), _st(s.iloc[:mid]), _st(s.iloc[mid:]), py

        print("\n=== PROXY_AB: SKIP (deployed) vs HOLD-ETF-PROXY in no-value-name sectors — deployed adaptive ===", flush=True)
        print(f"{'arm':>22} {'total%':>13} {'CAGR':>6} {'Sh':>5} {'DD':>7}  {'H1 t/CAGR/Sh':>18} {'H2 t/CAGR/Sh':>18}", flush=True)
        _res = {}
        for lab, pe in [("skip (DEPLOYED)", False), ("proxy ALL", True), ("proxy COMMODITY", {"commodity"})]:
            perf = run(True, True, proxy_etf=pe, **_base)
            full, h1, h2, py = _summ(perf.get("monthly"))
            _res[lab] = {"total": full[0], "cagr": full[1], "sharpe": full[2], "dd": full[3],
                         "h1": h1, "h2": h2, "yearly": py}
            print(f"{lab:>22} {full[0]:>13,} {full[1]:>5.1f}% {full[2]:>5.2f} {full[3]:>6.1f}%  "
                  f"{str(h1[:3]):>18} {str(h2[:3]):>18}", flush=True)
        print(f"\n  per-year %:  {'year':>6} {'skip':>10} {'proxyALL':>10} {'proxyCOMMOD':>12}", flush=True)
        for y in sorted(_res["skip (DEPLOYED)"]["yearly"]):
            print(f"           {y:>6} {_res['skip (DEPLOYED)']['yearly'].get(y,0):>+9.1f}% "
                  f"{_res['proxy ALL']['yearly'].get(y,0):>+9.1f}% {_res['proxy COMMODITY']['yearly'].get(y,0):>+11.1f}%", flush=True)
        try:
            from core.models import BacktestResult
            from django.utils import timezone
            BacktestResult.objects.update_or_create(kind="proxy_etf_ab", defaults={"payload": _res, "computed_at": timezone.now()})
            print("Saved BacktestResult[proxy_etf_ab]", flush=True)
        except Exception as _e:
            print("save skipped:", _e, flush=True)
        sys.exit(0)

    if os.environ.get("VOL_AB"):
        # A/B (user: "use IV/vol as a selection mechanism"): tilt the pick toward high trailing realized-vol (torque)
        # vs the deployed tl_support entry. hivol/lovol pick the most/least volatile among the entry_k cheapest.
        # Confirmed signal: high-rvol picks +10.6%/mo vs low +1.2% (beta-clean). Does TILTING there add TOTAL return,
        # or is it redundant with the existing cheap-P/B + div4x + small-cap torque? Deployed adaptive stack; both halves.
        # Saves BacktestResult[vol_tilt_ab].
        import sys, numpy as _np
        _base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi",
                     quality_gate="si_days", small_min=1e8, no_cash=True)

        def _summ(monthly):
            s = pd.Series({pd.Timestamp(d): float(v) for d, v in (monthly or [])}).sort_index()

            def _st(x):
                if len(x) < 12:
                    return (float("nan"),) * 3
                eq = (1 + x).prod(); cagr = eq ** (12 / len(x)) - 1 if eq > 0 else -1
                return (round((eq - 1) * 100), round(cagr * 100, 1), round(x.mean() / x.std() * _np.sqrt(12), 2) if x.std() > 0 else 0)
            mid = len(s) // 2
            return _st(s), _st(s.iloc[:mid]), _st(s.iloc[mid:])

        print("\n=== VOL_AB: vol-tilt entry vs deployed tl_support — deployed adaptive ===", flush=True)
        print(f"{'entry':>22} {'total%':>13} {'CAGR':>6} {'Sh':>5}  {'H1 t/CAGR/Sh':>16} {'H2 t/CAGR/Sh':>16}", flush=True)
        _res = {}
        for lab, ek, en in [("tl_support (BASELINE)", 5, "tl_support"), ("hivol k5", 5, "hivol"),
                            ("lovol k3 (top3->lowvol)", 3, "lovol"), ("lovol k5", 5, "lovol"),
                            ("hivol k3", 3, "hivol")]:
            perf = run(True, True, entry=en, entry_k=ek, **_base)
            full, h1, h2 = _summ(perf.get("monthly"))
            _res[lab] = {"total": full[0], "cagr": full[1], "sharpe": full[2], "h1": h1, "h2": h2}
            print(f"{lab:>22} {full[0]:>13,} {full[1]:>5.1f}% {full[2]:>5.2f}  {str(h1):>16} {str(h2):>16}", flush=True)
        base = _res["tl_support (BASELINE)"]["total"]
        best = max(_res, key=lambda k: _res[k]["total"])
        print(f"\nbaseline {base:,}%; best={best} {_res[best]['total']:,}% "
              f"({'+' if _res[best]['total']>base else ''}{_res[best]['total']-base:,} pp)", flush=True)
        try:
            from core.models import BacktestResult
            from django.utils import timezone
            BacktestResult.objects.update_or_create(kind="vol_tilt_ab", defaults={"payload": _res, "computed_at": timezone.now()})
            print("Saved BacktestResult[vol_tilt_ab]", flush=True)
        except Exception as _e:
            print("save skipped:", _e, flush=True)
        sys.exit(0)

    if os.environ.get("COMPOSITE_AB"):
        # #1 (user): better pick WITHIN the cheap pool via 2-factor STACKS on tl_support (composite entry). A/B the
        # existing stacks vs plain tl_support: tl_nodown (+not-net-downgraded), tl_improving (+improving-ROE),
        # tl_rsidiv (+RSI bullish divergence), tl_rsi (SPY-RSI-gated). Deployed adaptive; both halves. BacktestResult[composite_entry_ab].
        import sys, numpy as _np
        _base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi",
                     quality_gate="si_days", small_min=1e8, no_cash=True)

        def _summ(m):
            s = pd.Series({pd.Timestamp(d): float(v) for d, v in (m or [])}).sort_index()

            def _st(x):
                if len(x) < 12:
                    return (float("nan"),) * 4
                eq = (1 + x).prod(); c = eq ** (12 / len(x)) - 1 if eq > 0 else -1
                dd = ((1 + x).cumprod() / (1 + x).cumprod().cummax().clip(lower=1) - 1).min()
                return (round((eq - 1) * 100), round(c * 100, 1), round(x.mean() / x.std() * _np.sqrt(12), 2) if x.std() > 0 else 0, round(dd * 100, 1))
            mid = len(s) // 2
            return _st(s), _st(s.iloc[:mid]), _st(s.iloc[mid:])
        print("\n=== COMPOSITE_AB: 2-factor entry stacks vs plain tl_support ===", flush=True)
        print(f"{'entry':>16} {'total%':>13} {'CAGR':>6} {'Sh':>5} {'DD':>7}  {'H1':>18} {'H2':>18}", flush=True)
        _res = {}
        for lab, en in [("tl_support", "tl_support"), ("tl_nodown", "tl_nodown"), ("tl_improving", "tl_improving"),
                        ("tl_rsidiv", "tl_rsidiv"), ("tl_rsi", "tl_rsi")]:
            perf = run(True, True, entry=en, **_base); full, h1, h2 = _summ(perf.get("monthly"))
            _res[lab] = {"total": full[0], "cagr": full[1], "sharpe": full[2], "dd": full[3], "h1": h1, "h2": h2}
            print(f"{lab:>16} {full[0]:>13,} {full[1]:>5.1f}% {full[2]:>5.2f} {full[3]:>6.1f}%  {str(h1):>18} {str(h2):>18}", flush=True)
        b = _res["tl_support"]["total"]; best = max(_res, key=lambda k: _res[k]["total"])
        print(f"\nbaseline tl_support {b:,}%; best={best} {_res[best]['total']:,}% ({_res[best]['total']-b:+,} pp)", flush=True)
        try:
            from core.models import BacktestResult
            from django.utils import timezone
            BacktestResult.objects.update_or_create(kind="composite_entry_ab", defaults={"payload": _res, "computed_at": timezone.now()})
        except Exception as _e:
            print("save skipped:", _e, flush=True)
        sys.exit(0)

    if os.environ.get("CONC_AB"):
        # #2 (user): regime-scaled CONCENTRATION — hold fewer sectors when our own value/small-cap regime is favorable,
        # wider when not. conc_regime=(n_favorable, n_unfavorable). A/B vs fixed TOP_N baseline. Deployed adaptive; both
        # halves + DD. BacktestResult[conc_regime_ab].
        import sys, numpy as _np
        _base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_support",
                     quality_gate="si_days", small_min=1e8, no_cash=True)

        def _summ(m):
            s = pd.Series({pd.Timestamp(d): float(v) for d, v in (m or [])}).sort_index()

            def _st(x):
                if len(x) < 12:
                    return (float("nan"),) * 4
                eq = (1 + x).prod(); c = eq ** (12 / len(x)) - 1 if eq > 0 else -1
                dd = ((1 + x).cumprod() / (1 + x).cumprod().cummax().clip(lower=1) - 1).min()
                return (round((eq - 1) * 100), round(c * 100, 1), round(x.mean() / x.std() * _np.sqrt(12), 2) if x.std() > 0 else 0, round(dd * 100, 1))
            mid = len(s) // 2
            return _st(s), _st(s.iloc[:mid]), _st(s.iloc[mid:])
        print("\n=== CONC_AB: regime-scaled concentration vs fixed TOP_N ===", flush=True)
        print(f"{'arm':>22} {'total%':>13} {'CAGR':>6} {'Sh':>5} {'DD':>7}  {'H1':>18} {'H2':>18}", flush=True)
        _res = {}
        for lab, cr in [("fixed TOP_N (BASE)", None), ("conc (6 fav/12 unfav)", (6, 12)), ("conc (5/12)", (5, 12)),
                        ("conc (4/15)", (4, 15)), ("conc (8/8 flat-ish)", (8, 8))]:
            perf = run(True, True, conc_regime=cr, **_base); full, h1, h2 = _summ(perf.get("monthly"))
            _res[lab] = {"total": full[0], "cagr": full[1], "sharpe": full[2], "dd": full[3], "h1": h1, "h2": h2}
            print(f"{lab:>22} {full[0]:>13,} {full[1]:>5.1f}% {full[2]:>5.2f} {full[3]:>6.1f}%  {str(h1):>18} {str(h2):>18}", flush=True)
        b = _res["fixed TOP_N (BASE)"]["total"]; best = max(_res, key=lambda k: _res[k]["total"])
        print(f"\nbaseline {b:,}%; best={best} {_res[best]['total']:,}% ({_res[best]['total']-b:+,} pp)", flush=True)
        try:
            from core.models import BacktestResult
            from django.utils import timezone
            BacktestResult.objects.update_or_create(kind="conc_regime_ab", defaults={"payload": _res, "computed_at": timezone.now()})
        except Exception as _e:
            print("save skipped:", _e, flush=True)
        sys.exit(0)

    if os.environ.get("HOLD_AB"):
        # A/B (user: "hold 1-2 more months for a total of 3?"): rebalance cadence 1 vs 2 vs 3 months (hold each pick
        # longer). Tests return AND drawdown (does slower churn cut the -22% DD?). Deployed adaptive stack; both halves.
        # Saves BacktestResult[hold_cadence_ab]. (Memory: churn IS the edge — re-verify on current engine.)
        import sys, numpy as _np
        _base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_support",
                     quality_gate="si_days", small_min=1e8, no_cash=True)

        def _summ(monthly):
            s = pd.Series({pd.Timestamp(d): float(v) for d, v in (monthly or [])}).sort_index()

            def _st(x):
                if len(x) < 6:
                    return (float("nan"),) * 4
                eq = (1 + x).prod(); cagr = eq ** (12 / len(x)) - 1 if eq > 0 else -1
                dd = ((1 + x).cumprod() / (1 + x).cumprod().cummax().clip(lower=1) - 1).min()
                return (round((eq - 1) * 100), round(cagr * 100, 1),
                        round(x.mean() / x.std() * _np.sqrt(12), 2) if x.std() > 0 else 0, round(dd * 100, 1))
            mid = len(s) // 2
            return _st(s), _st(s.iloc[:mid]), _st(s.iloc[mid:])

        print("\n=== HOLD_AB: rebalance cadence (hold length) — deployed adaptive ===", flush=True)
        print(f"{'cadence':>16} {'total%':>13} {'CAGR':>6} {'Sh':>5} {'DD':>7}  {'H1 t/C/Sh/DD':>18} {'H2':>18}", flush=True)
        _res = {}
        for lab, rb in [("1mo (BASELINE)", 1), ("2mo hold", 2), ("3mo hold", 3)]:
            perf = run(True, True, rebal=rb, **_base)
            full, h1, h2 = _summ(perf.get("monthly"))
            _res[lab] = {"total": full[0], "cagr": full[1], "sharpe": full[2], "dd": full[3], "h1": h1, "h2": h2}
            print(f"{lab:>16} {full[0]:>13,} {full[1]:>5.1f}% {full[2]:>5.2f} {full[3]:>6.1f}%  {str(h1):>18} {str(h2):>18}", flush=True)
        b = _res["1mo (BASELINE)"]
        print(f"\nbaseline 1mo {b['total']:,}% (CAGR {b['cagr']} DD {b['dd']}); "
              f"2mo {_res['2mo hold']['total']:,}% (DD {_res['2mo hold']['dd']}); 3mo {_res['3mo hold']['total']:,}% (DD {_res['3mo hold']['dd']})", flush=True)
        try:
            from core.models import BacktestResult
            from django.utils import timezone
            BacktestResult.objects.update_or_create(kind="hold_cadence_ab", defaults={"payload": _res, "computed_at": timezone.now()})
            print("Saved BacktestResult[hold_cadence_ab]", flush=True)
        except Exception as _e:
            print("save skipped:", _e, flush=True)
        sys.exit(0)

    if os.environ.get("VOLUME_AB"):
        # A/B (user: "test volume"): does a $-VOLUME (accumulation/liquidity) entry tilt beat deployed tl_support?
        # Existing modes on vol_trend_m (20d/100d $vol): vol_up (building), vol_surge (>1.3x), vol_dry_avoid (skip
        # drying <0.9), vol_down (driest, control). Deployed adaptive stack; both halves. Saves BacktestResult[volume_tilt_ab].
        import sys, numpy as _np
        _base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi",
                     quality_gate="si_days", small_min=1e8, no_cash=True)

        def _summ(monthly):
            s = pd.Series({pd.Timestamp(d): float(v) for d, v in (monthly or [])}).sort_index()

            def _st(x):
                if len(x) < 12:
                    return (float("nan"),) * 3
                eq = (1 + x).prod(); cagr = eq ** (12 / len(x)) - 1 if eq > 0 else -1
                return (round((eq - 1) * 100), round(cagr * 100, 1), round(x.mean() / x.std() * _np.sqrt(12), 2) if x.std() > 0 else 0)
            mid = len(s) // 2
            return _st(s), _st(s.iloc[:mid]), _st(s.iloc[mid:])

        print("\n=== VOLUME_AB: $-volume entry tilts vs deployed tl_support — deployed adaptive ===", flush=True)
        print(f"{'entry':>22} {'total%':>13} {'CAGR':>6} {'Sh':>5}  {'H1 t/CAGR/Sh':>16} {'H2 t/CAGR/Sh':>16}", flush=True)
        _res = {}
        for lab, en in [("tl_support (BASELINE)", "tl_support"), ("vol_up (building)", "vol_up"),
                        ("vol_surge (>1.3x)", "vol_surge"), ("vol_dry_avoid", "vol_dry_avoid"),
                        ("vol_down (control)", "vol_down")]:
            perf = run(True, True, entry=en, entry_k=5, **_base)
            full, h1, h2 = _summ(perf.get("monthly"))
            _res[lab] = {"total": full[0], "cagr": full[1], "sharpe": full[2], "h1": h1, "h2": h2}
            print(f"{lab:>22} {full[0]:>13,} {full[1]:>5.1f}% {full[2]:>5.2f}  {str(h1):>16} {str(h2):>16}", flush=True)
        base = _res["tl_support (BASELINE)"]["total"]; best = max(_res, key=lambda k: _res[k]["total"])
        print(f"\nbaseline {base:,}%; best={best} {_res[best]['total']:,}% "
              f"({'+' if _res[best]['total']>base else ''}{_res[best]['total']-base:,} pp)", flush=True)
        try:
            from core.models import BacktestResult
            from django.utils import timezone
            BacktestResult.objects.update_or_create(kind="volume_tilt_ab", defaults={"payload": _res, "computed_at": timezone.now()})
            print("Saved BacktestResult[volume_tilt_ab]", flush=True)
        except Exception as _e:
            print("save skipped:", _e, flush=True)
        sys.exit(0)

    if os.environ.get("PREEMPT_AB"):
        # A/B (user: "could we buy the monthly PRE-EMPTIVELY?"): does anticipating next-month's rotation beat entering
        # on current acceleration? Kill-switch FIRST: 'lookahead' = perfect foresight of next-month top sectors (upper
        # bound; if even cheating doesn't beat baseline, pre-emption is dead). Then PIT pre-emptive rules: accel_inflect
        # (rising accel = just-starting), early (accel>0 but price hasn't run), accel_cap (skip blow-offs). Deployed
        # adaptive stack; total/CAGR/Sharpe/both-halves/per-year. Saves BacktestResult[preempt_ab].
        import sys, numpy as _np
        _base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_support",
                     quality_gate="si_days", small_min=1e8, no_cash=True)

        def _summ(monthly):
            s = pd.Series({pd.Timestamp(d): float(v) for d, v in (monthly or [])}).sort_index()

            def _st(x):
                if len(x) < 12:
                    return (float("nan"),) * 3
                eq = (1 + x).prod(); cagr = eq ** (12 / len(x)) - 1 if eq > 0 else -1
                return (round((eq - 1) * 100), round(cagr * 100, 1), round(x.mean() / x.std() * _np.sqrt(12), 2) if x.std() > 0 else 0)
            mid = len(s) // 2
            py = {int(y): round(((1 + s[s.index.year == y]).prod() - 1) * 100, 1) for y in sorted(set(s.index.year))}
            return _st(s), _st(s.iloc[:mid]), _st(s.iloc[mid:]), py

        print("\n=== PREEMPT_AB: current accel vs pre-emptive/anticipatory sector selection — deployed adaptive ===", flush=True)
        print(f"{'rule':>16} {'total%':>13} {'CAGR':>6} {'Sh':>5}  {'H1 t/CAGR/Sh':>16} {'H2 t/CAGR/Sh':>16}", flush=True)
        _res = {}
        for lab, sr in [("accel (BASELINE)", None), ("lookahead (CHEAT)", "lookahead"),
                        ("accel_inflect", "accel_inflect"), ("early", "early"), ("accel_cap", "accel_cap")]:
            perf = run(True, True, sector_rule=sr, **_base)
            full, h1, h2, py = _summ(perf.get("monthly"))
            _res[lab] = {"total": full[0], "cagr": full[1], "sharpe": full[2], "h1": h1, "h2": h2, "yearly": py}
            print(f"{lab:>16} {full[0]:>13,} {full[1]:>5.1f}% {full[2]:>5.2f}  {str(h1):>16} {str(h2):>16}", flush=True)
        base_t = _res["accel (BASELINE)"]["total"]
        print(f"\nbaseline {base_t:,}%; lookahead(cheat) {_res['lookahead (CHEAT)']['total']:,}% "
              f"({'+' if _res['lookahead (CHEAT)']['total']>base_t else ''}{_res['lookahead (CHEAT)']['total']-base_t:,} pp)", flush=True)
        try:
            from core.models import BacktestResult
            from django.utils import timezone
            BacktestResult.objects.update_or_create(kind="preempt_ab", defaults={"payload": _res, "computed_at": timezone.now()})
            print("Saved BacktestResult[preempt_ab]", flush=True)
        except Exception as _e:
            print("save skipped:", _e, flush=True)
        sys.exit(0)

    if os.environ.get("CRYPTO_AB"):
        # A/B (user: "with crypto you can just buy IBIT"): hold the crypto ETF (BTC-USD/IBIT) when the crypto sleeve
        # accelerates into the pick set, vs deployed SKIP. Distinct from the refuted commodity-proxy because bitcoin
        # TRENDS (doesn't mean-revert). proxy_etf={"crypto"} only. Reports total/CAGR/Sharpe/DD + halves + per-year +
        # how many months crypto was actually held. Saves BacktestResult[crypto_proxy_ab].
        import sys, numpy as _np
        _base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_support",
                     quality_gate="si_days", small_min=1e8, no_cash=True)

        def _summ(monthly):
            s = pd.Series({pd.Timestamp(d): float(v) for d, v in (monthly or [])}).sort_index()

            def _st(x):
                if len(x) < 12:
                    return (float("nan"),) * 4
                eq = (1 + x).prod(); cagr = eq ** (12 / len(x)) - 1 if eq > 0 else -1
                dd = ((1 + x).cumprod() / (1 + x).cumprod().cummax().clip(lower=1) - 1).min()
                return (round((eq - 1) * 100), round(cagr * 100, 1),
                        round(x.mean() / x.std() * _np.sqrt(12), 2) if x.std() > 0 else 0, round(dd * 100, 1))
            mid = len(s) // 2
            py = {int(y): round(((1 + s[s.index.year == y]).prod() - 1) * 100, 1) for y in sorted(set(s.index.year))}
            return _st(s), _st(s.iloc[:mid]), _st(s.iloc[mid:]), py

        print("\n=== CRYPTO_AB: SKIP (deployed) vs HOLD crypto ETF (BTC/IBIT) when crypto sleeve accelerates ===", flush=True)
        print(f"{'arm':>22} {'total%':>13} {'CAGR':>6} {'Sh':>5} {'DD':>7} {'cryptoMo':>8}  {'H1 t/CAGR/Sh':>18} {'H2 t/CAGR/Sh':>18}", flush=True)
        _res = {}
        for lab, pe in [("skip (DEPLOYED)", False), ("proxy CRYPTO", {"crypto"})]:
            tr = []
            perf = run(True, True, proxy_etf=pe, trace=tr, **_base)
            full, h1, h2, py = _summ(perf.get("monthly"))
            cm = sum(1 for m in tr for p in m.get("picks", []) if p.get("ticker") in CRYPTO_ETFS or p.get("sector") in ("Bitcoin", "Ethereum"))
            _res[lab] = {"total": full[0], "cagr": full[1], "sharpe": full[2], "dd": full[3],
                         "h1": h1, "h2": h2, "yearly": py, "crypto_months": cm}
            print(f"{lab:>22} {full[0]:>13,} {full[1]:>5.1f}% {full[2]:>5.2f} {full[3]:>6.1f}% {cm:>8}  "
                  f"{str(h1[:3]):>18} {str(h2[:3]):>18}", flush=True)
        print(f"\n  per-year %:  {'year':>6} {'skip':>10} {'proxyCRYPTO':>12}", flush=True)
        for y in sorted(_res["skip (DEPLOYED)"]["yearly"]):
            print(f"           {y:>6} {_res['skip (DEPLOYED)']['yearly'].get(y,0):>+9.1f}% "
                  f"{_res['proxy CRYPTO']['yearly'].get(y,0):>+11.1f}%", flush=True)
        try:
            from core.models import BacktestResult
            from django.utils import timezone
            BacktestResult.objects.update_or_create(kind="crypto_proxy_ab", defaults={"payload": _res, "computed_at": timezone.now()})
            print("Saved BacktestResult[crypto_proxy_ab]", flush=True)
        except Exception as _e:
            print("save skipped:", _e, flush=True)
        sys.exit(0)

    if os.environ.get("CEIL_AB"):
        # A/B an absolute P/B CEILING on the DEPLOYED adaptive flagship (drop fake-value high-P/B growth picks like
        # TWLO@27 / SPOT@16 that the value gate is forced into when a growth sleeve accelerates). Same adaptive stack
        # as LIVE_PICK; only pb_ceiling varies. Reports total/CAGR/Sharpe + both halves (from perf['monthly']).
        import sys, numpy as _np
        _base = dict(country_ok=_is_usca, regime_switch="either", regime_signal="multi", entry="tl_support",
                     quality_gate="si_days", small_min=1e8, no_cash=True)

        def _halves(monthly):
            s = pd.Series({pd.Timestamp(d): float(v) for d, v in (monthly or [])}).sort_index()

            def _st(x):
                if len(x) < 12:
                    return (float("nan"),) * 3
                eq = (1 + x).prod(); cagr = eq ** (12 / len(x)) - 1 if eq > 0 else -1
                sh = x.mean() / x.std() * _np.sqrt(12) if x.std() > 0 else 0
                return (round((eq - 1) * 100), round(cagr * 100, 1), round(sh, 2))
            mid = len(s) // 2
            return _st(s), _st(s.iloc[:mid]), _st(s.iloc[mid:])

        arms = [("baseline (no ceiling)", None), ("flat pb<=10", 10.0), ("flat pb<=8", 8.0), ("flat pb<=5", 5.0),
                ("tiered 5/8/12", {"micro": 5, "small": 8, "large": 12}),
                ("tiered 4/6/10", {"micro": 4, "small": 6, "large": 10}),
                ("tiered 3/5/8", {"micro": 3, "small": 5, "large": 8})]
        print("\n=== CEIL_AB: P/B ceiling on the DEPLOYED adaptive flagship ===", flush=True)
        print(f"{'arm':>24} {'total%':>11} {'CAGR':>6} {'Sh':>5}   {'H1 (t/cagr/sh)':>22} {'H2 (t/cagr/sh)':>22}", flush=True)
        _res = {}
        for lab, ceil in arms:
            perf = run(True, True, pb_ceiling=ceil, **_base)
            full, h1, h2 = _halves(perf.get("monthly"))
            _res[lab] = {"perf_total": perf.get("total"), "full": full, "h1": h1, "h2": h2, "sharpe": perf.get("sharpe"), "dd": perf.get("dd")}
            print(f"{lab:>24} {perf.get('total'):>11.0f} {full[1]:>5.1f}% {full[2]:>5.2f}   {str(h1):>22} {str(h2):>22}", flush=True)
        try:
            from core.models import BacktestResult
            from django.utils import timezone
            BacktestResult.objects.update_or_create(kind="pb_ceiling_ab", defaults={"payload": _res, "computed_at": timezone.now()})
            print("Saved BacktestResult[pb_ceiling_ab]", flush=True)
        except Exception as _e:
            print("save skipped:", _e, flush=True)
        sys.exit(0)

    results = {
        "survivors_only_all": run(False, False),
        "survivors_only_small": run(False, True),
        "with_delisted_all": run(True, False),
        "with_delisted_small": run(True, True),
        "usca_all": run(True, False, country_ok=_is_usca),      # US + Canada only, all-cap
        "usca_small": run(True, True, country_ok=_is_usca),     # US + Canada only, small-cap (FLAGSHIP; skips non-equity sectors)
        # USER-REQUESTED value-trap ceiling arms (2026-08-17): cap-tiered P/B ceiling (micro<=4 / small<=6 /
        # large<=10 so big-caps like GOOG aren't wrongly capped) + remove both ARK sleeves. 4/6/10 tested best
        # of the ceiling shapes; ARKout+4/6/10 = ~1044% in the no-save sweep (treat the +254pp as optimistic —
        # the ARK+ceiling stack is non-monotonic/data-snoopy). Persisted so both the arm and its caveat are visible.
        "usca_small_ceil": run(True, True, country_ok=_is_usca,
                               pb_ceiling={"micro": 4, "small": 6, "large": 10}),
        "usca_small_ceil_noark": run(True, True, country_ok=_is_usca, drop_sectors={"ARKK", "ARKG"},
                                     pb_ceiling={"micro": 4, "small": 6, "large": 10}),
        # ⭐ CHEAP-P/B × ANALYST-UPSIDE rank blend (60% analyst implied-upside + 40% cheap-P/B). The one additive
        # lever that beat raw P/B in BOTH halves + across weights 30-70% + 4/6 clean years (2026-08-17). Uses the
        # Benzinga implied-upside panel (67% coverage; falls back to cheapest-P/B when no recent target). Caveats:
        # 2 down years (2021/2024), partial coverage, survivorship/window-inflated absolutes, needs true OOS.
        # ⭐⭐ FLAGSHIP (2026-08-18): ADAPTIVE — raw-value core + 12-month REGIME SWITCH (aggressive skip-large-cap
        # when value/small-cap leads, core when mega-cap growth leads). Best risk-adjusted config: 28447% Sh1.61
        # DD−24.9% (core-level DD, 2.4× the core return), +72% pre-2020. Detects regime from the rotation
        # system's own 12mo value/small leadership signal (slow = matches the multi-year regime, no whipsaw).
        "usca_small_adaptive": run(True, True, country_ok=_is_usca, regime_switch="either", regime_signal="multi",
                                   entry="tl_support", quality_gate="si_days", small_min=1e8, no_cash=True),
        # FLAGSHIP: tl_support (ungated) dip + GAUNTLET-validated contrarian stack (SI-gate + drop<$100M + bonds-park; conv4x default)
        # the demoted aggressive stack (kept for reference; overfit the 2020 recovery, DD−42%)
        "usca_small_upside_pb": run(True, True, country_ok=_is_usca, value_key="upside_pb_60", growth_fallback=True,
                                    top_n=7, size_mode="upside", largecap_mode="skip"),
        # references to keep the levers' lift visible
        "usca_small_blend_top10": run(True, True, country_ok=_is_usca, value_key="upside_pb_60", growth_fallback=True),
        "usca_small_blend_nofill": run(True, True, country_ok=_is_usca, value_key="upside_pb_60"),
        # ⭐ REGIME SWITCH (2026-08-17, user): the blend, but when SPY < its 200-day MA (risk-off) tilt the pick
        # toward cash-generative names (FCF-margin quality gate); pure blend when SPY above 200d MA. +287pp full,
        # positive in ALL windows (only applies the gate where flight-to-quality helps). Modest, owes OOS.
        "usca_small_bear_fcf": run(True, True, country_ok=_is_usca, value_key="upside_pb_60", bear_gate="fcf_margin"),
        # ETF-PROXY TEST: same flagship, but when a top-accel sector has NO qualifying value stock (raw
        # commodities like USO/UNG, bonds like TLT/IEF, foreign/index markets) HOLD THE ETF itself — the
        # live is_etf_proxy fallback. Does buying straight commodities/bonds when they accelerate ADD return?
        "usca_small_proxy": run(True, True, country_ok=_is_usca, proxy_etf=True),
        # PREMIUM-NORMALIZED VALUE: rank by P/B÷ROE (cheapness per unit of quality) instead of raw P/B, so
        # high-ROE names (incl. mega-caps like GOOG) can qualify when cheap RELATIVE to the premium they justify.
        "usca_all_norm": run(True, False, country_ok=_is_usca, value_key="pb_roe"),
        "usca_small_norm": run(True, True, country_ok=_is_usca, value_key="pb_roe"),
        # RIGOROUS validation of the crude +233pp: justified P/B and regression-residual, both cap tiers.
        "usca_small_just": run(True, True, country_ok=_is_usca, value_key="justified"),
        "usca_all_just": run(True, False, country_ok=_is_usca, value_key="justified"),
        "usca_small_resid": run(True, True, country_ok=_is_usca, value_key="residual"),
        "usca_all_resid": run(True, False, country_ok=_is_usca, value_key="residual"),
        # MORE premium alternatives
        "usca_small_capm": run(True, True, country_ok=_is_usca, value_key="justified_capm"),
        "usca_all_capm": run(True, False, country_ok=_is_usca, value_key="justified_capm"),
        "usca_small_residrk": run(True, True, country_ok=_is_usca, value_key="resid_rk"),
        "usca_all_residrk": run(True, False, country_ok=_is_usca, value_key="resid_rk"),
        "usca_small_residmf": run(True, True, country_ok=_is_usca, value_key="resid_mf"),
        "usca_all_residmf": run(True, False, country_ok=_is_usca, value_key="resid_mf"),
        "usca_small_roegate": run(True, True, country_ok=_is_usca, value_key="roe_gate"),
        "usca_all_roegate": run(True, False, country_ok=_is_usca, value_key="roe_gate"),
        "usca_small_gpagate": run(True, True, country_ok=_is_usca, value_key="gpa_gate"),
        "usca_all_gpagate": run(True, False, country_ok=_is_usca, value_key="gpa_gate"),
        # CONFOUND: is the P/B÷ROE(=P/E) win the P/E RANKING or just the PROFITABLE-only screen?
        "usca_small_pbprof": run(True, True, country_ok=_is_usca, value_key="pb_prof"),
        # ── P/E-vs-P/B RECONCILIATION MATRIX (why P/E>P/B here but value_ranking_lab found P/B>P/E?) ──
        # 3 metrics x 4 universe cells (survivors-only / +delisted  x  small / all), US+CA. Isolates whether the
        # P/E win needs (a) small-cap, (b) delisted names, or (c) is just the profitable-only screen.
        "usca_all_pbprof": run(True, False, country_ok=_is_usca, value_key="pb_prof"),
        "recon_surv_small_pb": run(False, True, country_ok=_is_usca, value_key="pb"),
        "recon_surv_small_pe": run(False, True, country_ok=_is_usca, value_key="pb_roe"),
        "recon_surv_small_pbp": run(False, True, country_ok=_is_usca, value_key="pb_prof"),
        "recon_surv_all_pb": run(False, False, country_ok=_is_usca, value_key="pb"),
        "recon_surv_all_pe": run(False, False, country_ok=_is_usca, value_key="pb_roe"),
        "recon_surv_all_pbp": run(False, False, country_ok=_is_usca, value_key="pb_prof"),
    }
    # ── TWO-STAGE: top-5 cheapest raw P/B per sector, then a secondary signal picks 1 (small-cap flagship tier) ──
    T5_METHODS = ["cheapest_pb", "pe", "roe", "gpa", "resid", "rsi_os", "rsi_cross", "rsi_bull",
                  "accel_fade", "accel_ride", "mom6_hi", "mom6_lo", "ad_div"]
    for _m in T5_METHODS:
        results[f"t5_{_m}"] = run(True, True, country_ok=_is_usca, top5=_m)
    # CAP-AWARE fallback ordering: when a sector has NO profitable small-cap, take loss-making small (current live
    # rule) vs profitable large-cap vs skip? (loss-makers hurt, so prof-large or skip may beat the loss-small default)
    for _fb in ("loss_small", "prof_any", "skip"):
        results[f"capaware_{_fb}"] = run(True, True, country_ok=_is_usca, capaware=_fb)
    # INFORMATIONAL: what would a price floor COST? (policy is major-exchange gate, NO price floor -> floor_$0 is live)
    price_sweep = {f"floor_${p:g}": run(True, True, min_price=p) for p in (0.0, 1.0, 3.0, 5.0)}
    print(f"\n=== SURVIVORSHIP-FREE SMALL-CAP (GICS engine; USD returns incl. FX P&L; point-in-time FX) ===", flush=True)
    print(f"  {'variant':<22}{'total':>9}{'annual':>8}{'Sharpe':>8}{'DD':>8}{'t':>6}{'dlPicks':>8}", flush=True)
    for k in ("survivors_only_all", "with_delisted_all", "survivors_only_small", "with_delisted_small",
              "usca_all", "usca_small"):
        r = results[k]
        print(f"  {k:<22}{r['total']:>8}%{r['annual']:>7}%{r['sharpe']:>8}{r['dd']:>7}%{str(r['t_stat']):>6}{r['delisted_picks']:>8}", flush=True)

    so = results["survivors_only_small"]["total"]; wd = results["with_delisted_small"]["total"]
    infl = so - wd
    verdict = (
        f"Small-cap pick: survivors-only {so}% vs with-delisted {wd}% -> survivorship inflation "
        f"{infl:+.0f}pp ({results['with_delisted_small']['delisted_picks']} delisted picks taken). "
        + (f"The 463%-class small-cap edge is REAL but inflated by ~{infl:.0f}pp; honest figure ~{wd}%."
           if infl > 20 else
           f"Survivorship inflation is modest (~{infl:.0f}pp) — the small-cap edge largely holds at ~{wd}%.")
        + " (GICS-mapped universe differs from the live ETF-membership universe, so compare within this study.)"
    )
    print("\n" + verdict, flush=True)
    print("\n=== INFO: cost of a price floor (policy = NO floor, keep penny if major-exchange -> floor_$0 is live) ===", flush=True)
    for k, r in price_sweep.items():
        print(f"  {k:<12}{r['total']:>8}%{r['annual']:>7}%{r['sharpe']:>8}{r['dd']:>7}%{str(r['t_stat']):>6}{r['delisted_picks']:>8}", flush=True)

    # ── ETF-PROXY TEST: does holding raw commodity/bond/index sectors (when they accelerate in) ADD return? ──
    base = results["usca_small"]; prox = results["usca_small_proxy"]
    print("\n=== ETF-PROXY TEST: buy the ETF when a top sector has no value stock (commodities/bonds/indices) ===", flush=True)
    print(f"  usca_small        (SKIP non-equity sectors)  total {base['total']:>7}%  Sharpe {base['sharpe']:>5}  DD {base['dd']:>6}%  t {base['t_stat']}", flush=True)
    print(f"  usca_small_proxy  (HOLD the ETF instead)      total {prox['total']:>7}%  Sharpe {prox['sharpe']:>5}  DD {prox['dd']:>6}%  t {prox['t_stat']}", flush=True)
    print(f"  --> proxy delta: {prox['total']-base['total']:+.1f}pp total, {prox['sharpe']-base['sharpe']:+.2f} Sharpe, {prox['dd']-base['dd']:+.1f}pp DD", flush=True)
    print(f"  proxy months held: {prox.get('proxy_months_total')} total  |  commodity {prox['proxy_commodity']['months']} {prox['proxy_commodity']['etfs']}", flush=True)
    print(f"    bond {prox['proxy_bond']['months']} {prox['proxy_bond']['etfs']}", flush=True)
    print(f"    other(index/foreign) {prox['proxy_other']['months']} {prox['proxy_other']['etfs']}", flush=True)
    # ── PREMIUM-NORMALIZED VALUE TEST: does P/B÷ROE (quality-adjusted cheapness) beat raw P/B? ──
    print("\n=== PREMIUM-NORMALIZED VALUE (rank by P/B÷ROE, not raw P/B — lets quality/mega-caps in when cheap-per-quality) ===", flush=True)
    print(f"  {'variant':<20}{'total':>9}{'annual':>8}{'Sharpe':>8}{'DD':>8}{'t':>6}{'mega>50B':>9}", flush=True)
    for k in ("usca_all", "usca_all_norm", "usca_small", "usca_small_norm"):
        r = results[k]
        print(f"  {k:<20}{r['total']:>8}%{r['annual']:>7}%{r['sharpe']:>8}{r['dd']:>7}%{str(r['t_stat']):>6}{r.get('mega_picks',0):>9}", flush=True)
    d_all = results["usca_all_norm"]["total"] - results["usca_all"]["total"]
    d_sm = results["usca_small_norm"]["total"] - results["usca_small"]["total"]
    norm_verdict = (
        f"Premium-normalized P/B÷ROE vs raw P/B: all-cap {d_all:+.1f}pp ({results['usca_all']['total']}%->{results['usca_all_norm']['total']}%, "
        f"mega-cap picks {results['usca_all']['mega_picks']}->{results['usca_all_norm']['mega_picks']}), "
        f"small-cap {d_sm:+.1f}pp ({results['usca_small']['total']}%->{results['usca_small_norm']['total']}%). "
        + ("Quality-adjusting the book multiple HELPS — normalization is return-additive."
           if max(d_all, d_sm) > 0 else
           "Quality-adjusting HURTS — raw cheapest-P/B stays best (the premium is NOT worth paying for; "
           "buying the genuinely-cheapest name beats buying the cheap-relative-to-quality name).")
    )
    print("\n" + norm_verdict, flush=True)

    # ── RIGOROUS validation: do PRINCIPLED premium metrics reproduce the crude +233pp, AND hold in both halves? ──
    def half_split(key):
        mo = results[key].get("monthly") or []
        if not mo:
            return None, None
        mid = len(mo) // 2
        h1 = float(np.prod([1 + v for _, v in mo[:mid]]) - 1) * 100
        h2 = float(np.prod([1 + v for _, v in mo[mid:]]) - 1) * 100
        return round(h1, 1), round(h2, 1)

    METHODS = [("raw P/B", "pb", "usca_small", "usca_all"),
               ("P/B÷ROE (crude)", "pb_roe", "usca_small_norm", "usca_all_norm"),
               ("justified (ROE-g)/(r-g)", "justified", "usca_small_just", "usca_all_just"),
               ("residual P/B~ROE line", "residual", "usca_small_resid", "usca_all_resid")]
    print("\n=== RIGOROUS PREMIUM-NORMALIZATION — principled metrics + split-half robustness (r=9%) ===", flush=True)
    print(f"  {'metric':<26}{'SMALL tot':>10}{'H1':>8}{'H2':>8}{'mega':>6}   {'ALL tot':>9}{'mega':>6}", flush=True)
    sm_raw_h1, sm_raw_h2 = half_split("usca_small")
    for label, _k, sm, al in METHODS:
        h1, h2 = half_split(sm)
        r_sm, r_al = results[sm], results[al]
        print(f"  {label:<26}{r_sm['total']:>9}%{h1:>8}{h2:>8}{r_sm['mega_picks']:>6}   {r_al['total']:>8}%{r_al['mega_picks']:>6}", flush=True)

    def robust(sm_key):
        h1, h2 = half_split(sm_key)
        return (results[sm_key]["total"] > results["usca_small"]["total"]
                and h1 is not None and h1 > sm_raw_h1 and h2 > sm_raw_h2)
    just_ok, resid_ok, crude_ok = robust("usca_small_just"), robust("usca_small_resid"), robust("usca_small_norm")
    robust_verdict = (
        f"SMALL-CAP raw halves: H1 {sm_raw_h1}% / H2 {sm_raw_h2}%. Beats-raw-in-BOTH-halves? "
        f"crude P/B÷ROE={crude_ok}, justified={just_ok}, residual={resid_ok}. "
        + ("A PRINCIPLED metric reproduces the edge in both halves -> the premium-normalization is REAL, not an "
           "artifact of the crude ratio. Candidate to wire (still fee/live-universe caveated)."
           if (just_ok or resid_ok) else
           "NEITHER principled metric beats raw in both halves -> the crude +233pp is likely an ARTIFACT "
           "(ratio noise / a few high-ROE small-cap winners), NOT a robust premium effect. Do NOT wire; "
           "raw cheapest-P/B stays the flagship selector.")
        + " ALL-CAP: every normalization HURTS (waves mega-caps in) -> normalization is small-cap-only at best."
    )
    print("\n" + robust_verdict, flush=True)

    # ── MORE PREMIUM ALTERNATIVES: report + robustness (beat raw in BOTH halves) ──
    ALT = [("justified CAPM (r=rf+βERP)", "usca_small_capm", "usca_all_capm"),
           ("residual RANK (robust)", "usca_small_residrk", "usca_all_residrk"),
           ("residual MULTI (ROE+GP/A+g)", "usca_small_residmf", "usca_all_residmf"),
           ("ROE-gate -> raw P/B", "usca_small_roegate", "usca_all_roegate"),
           ("GP/A-gate -> raw P/B", "usca_small_gpagate", "usca_all_gpagate")]
    print(f"\n=== MORE PREMIUM ALTERNATIVES (raw P/B small {results['usca_small']['total']}% H1 {sm_raw_h1}/H2 {sm_raw_h2}) ===", flush=True)
    print(f"  {'metric':<28}{'SMALL tot':>10}{'H1':>8}{'H2':>8}{'mega':>6}   {'ALL tot':>9}{'robust?':>9}", flush=True)
    alt_winners = []
    for label, sm, al in ALT:
        h1, h2 = half_split(sm); r_sm, r_al = results[sm], results[al]
        ok = (r_sm['total'] > results['usca_small']['total'] and h1 is not None and h1 > sm_raw_h1 and h2 > sm_raw_h2)
        if ok:
            alt_winners.append(label)
        print(f"  {label:<28}{r_sm['total']:>9}%{h1:>8}{h2:>8}{r_sm['mega_picks']:>6}   {r_al['total']:>8}%{('ROBUST' if ok else '-'):>9}", flush=True)
    alt_verdict = (
        f"More premium alternatives vs raw P/B (790.4%, H1 {sm_raw_h1}/H2 {sm_raw_h2}): "
        + (f"ROBUST (beat raw in BOTH halves): {alt_winners}. Best candidate to walk-forward + consider wiring."
           if alt_winners else
           "NONE beats raw cheapest-P/B in both halves. Every principled premium calc (justified/CAPM/residual/"
           "multi-factor) and every quality-gate variant fails to robustly improve the flagship selector. "
           "CONCLUSION: the quality-premium normalization does not add robust return — raw cheapest-P/B is the "
           "selector. The crude P/B÷ROE 1024% remains an ROE-tilt artifact, not reproducible by principled means.")
    )
    print("\n" + alt_verdict, flush=True)

    # ── P/E CONFOUND: crude P/B÷ROE == P/E. Is the win the P/E RANKING or just the PROFITABLE-only screen? ──
    pe_h1, pe_h2 = half_split("usca_small_norm"); pbp_h1, pbp_h2 = half_split("usca_small_pbprof")
    print("\n=== P/E DECOMPOSITION (P/B÷ROE == P/E; isolate ranking vs profitable-only screen) ===", flush=True)
    print(f"  {'variant':<34}{'total':>9}{'DD':>8}{'Shp':>7}{'H1':>8}{'H2':>8}", flush=True)
    print(f"  {'raw P/B (all names)':<34}{results['usca_small']['total']:>8}%{results['usca_small']['dd']:>7}%{results['usca_small']['sharpe']:>7}{sm_raw_h1:>8}{sm_raw_h2:>8}", flush=True)
    print(f"  {'cheapest P/E among profitable':<34}{results['usca_small_norm']['total']:>8}%{results['usca_small_norm']['dd']:>7}%{results['usca_small_norm']['sharpe']:>7}{pe_h1:>8}{pe_h2:>8}", flush=True)
    print(f"  {'cheapest P/B among profitable':<34}{results['usca_small_pbprof']['total']:>8}%{results['usca_small_pbprof']['dd']:>7}%{results['usca_small_pbprof']['sharpe']:>7}{pbp_h1:>8}{pbp_h2:>8}", flush=True)
    pe_verdict = (
        f"P/B÷ROE == P/E (algebraic). cheapest-P/E-among-profitable {results['usca_small_norm']['total']}% vs "
        f"cheapest-P/B-among-profitable {results['usca_small_pbprof']['total']}% vs raw-P/B {results['usca_small']['total']}%. "
        + ("The win is the PROFITABLE-ONLY screen, NOT P/E ranking (pb_prof ~= P/E)."
           if abs(results['usca_small_pbprof']['total'] - results['usca_small_norm']['total']) < 80
           else "The win is P/E RANKING specifically (pb_prof != P/E) — cheapest earnings-multiple genuinely beats "
                "cheapest book-multiple in this small-cap engine, CONTRADICTING the ETF-universe value_ranking (P/B>P/E). "
                "Needs reconciliation before wiring.")
    )
    print("\n" + pe_verdict, flush=True)

    # ── P/E-vs-P/B RECONCILIATION MATRIX ──
    CELLS = [("survivors  small", "recon_surv_small_pb", "recon_surv_small_pe", "recon_surv_small_pbp"),
             ("survivors  all", "recon_surv_all_pb", "recon_surv_all_pe", "recon_surv_all_pbp"),
             ("+delisted  small", "usca_small", "usca_small_norm", "usca_small_pbprof"),
             ("+delisted  all", "usca_all", "usca_all_norm", "usca_all_pbprof")]
    print("\n=== P/E vs P/B RECONCILIATION (why P/E>P/B here but value_ranking_lab found P/B>P/E?) ===", flush=True)
    print(f"  {'universe cell':<18}{'cheapP/B':>10}{'cheapP/E':>10}{'P/B|prof':>10}   {'P/E - P/B':>10}", flush=True)
    recon = {}
    for lab, kpb, kpe, kpbp in CELLS:
        pbt, pet, pbpt = results[kpb]['total'], results[kpe]['total'], results[kpbp]['total']
        recon[lab] = {"pb": pbt, "pe": pet, "pb_prof": pbpt, "pe_minus_pb": round(pet - pbt, 1)}
        print(f"  {lab:<18}{pbt:>9}%{pet:>9}%{pbpt:>9}%   {pet-pbt:>+9.1f}", flush=True)
    sm_surv = recon["survivors  small"]["pe_minus_pb"]; sm_del = recon["+delisted  small"]["pe_minus_pb"]
    al_del = recon["+delisted  all"]["pe_minus_pb"]
    recon_verdict = (
        f"P/E−P/B by cell: surv-small {sm_surv:+.0f}pp, +delisted-small {sm_del:+.0f}pp, +delisted-ALL {al_del:+.0f}pp. "
        + ("P/E beats P/B ONLY in small-cap (all-cap P/E LOSES big) -> the value_ranking_lab contradiction "
           "DISSOLVES (that test was all-cap/ETF, where P/B wins here too). " if al_del < 0 else "")
        + ("P/E's small-cap edge SURVIVES survivors-only (not a delisted artifact). "
           if sm_surv > 20 else
           "P/E's small-cap edge NEEDS the delisted names (survivors-only gap is small) -> it's largely "
           "P/E dodging delisted bankruptcy value-traps that raw-P/B walks into. ")
        + f"Profitable-screen alone (P/B|prof) explains {recon['+delisted  small']['pb_prof']-recon['+delisted  small']['pb']:+.0f}pp "
        f"of the small-cap gap; P/E ranking adds the rest."
    )
    print("\n" + recon_verdict, flush=True)

    # ── TWO-STAGE: top-5 cheapest raw P/B, then a secondary signal picks 1 ──
    ctrl = results["t5_cheapest_pb"]; c_h1, c_h2 = half_split("t5_cheapest_pb")
    print(f"\n=== TWO-STAGE: top-5 cheapest raw P/B per sector -> secondary signal picks 1 (control=cheapest_pb={ctrl['total']}%) ===", flush=True)
    print(f"  {'stage-2 method':<16}{'total':>9}{'DD':>8}{'Shp':>7}{'t':>6}{'H1':>8}{'H2':>8}{'robust?':>9}", flush=True)
    t5_winners = []
    for _m in T5_METHODS:
        r = results[f"t5_{_m}"]; h1, h2 = half_split(f"t5_{_m}")
        ok = (_m != "cheapest_pb" and r['total'] > ctrl['total'] and h1 is not None and h1 > c_h1 and h2 > c_h2)
        if ok:
            t5_winners.append(_m)
        print(f"  {_m:<16}{r['total']:>8}%{r['dd']:>7}%{r['sharpe']:>7}{str(r['t_stat']):>6}{h1:>8}{h2:>8}{('ROBUST' if ok else ('-' if _m!='cheapest_pb' else 'ctrl')):>9}", flush=True)
    t5_verdict = (
        f"Two-stage (top-5 raw P/B -> secondary pick). Control cheapest_pb={ctrl['total']}% (== flagship, sanity check). "
        + (f"Beats control in BOTH halves: {t5_winners}. Best secondary signal to walk-forward + wire."
           if t5_winners else
           "NO secondary signal beats just taking the cheapest of the 5 in both halves -> the cheapest raw P/B IS "
           "the right pick within the value-5; RSI/momentum/quality tie-breakers don't robustly add. Confirms "
           "[[entry-signal-value-pick]]/[[tail-not-average]]: the deepest-value name is the pick, don't second-guess it.")
    )
    print("\n" + t5_verdict, flush=True)

    # ── CAP-AWARE no-profitable-small-cap FALLBACK ordering ──
    print("\n=== CAP-AWARE fallback when a sector has NO profitable small-cap (loss_small=current live rule) ===", flush=True)
    print(f"  {'fallback':<14}{'total':>9}{'DD':>8}{'Shp':>7}{'t':>6}{'H1':>8}{'H2':>8}", flush=True)
    for _fb in ("loss_small", "prof_any", "skip"):
        r = results[f"capaware_{_fb}"]; h1, h2 = half_split(f"capaware_{_fb}")
        print(f"  {_fb:<14}{r['total']:>8}%{r['dd']:>7}%{r['sharpe']:>7}{str(r['t_stat']):>6}{h1:>8}{h2:>8}", flush=True)
    ls, pa, sk = (results[f"capaware_{f}"]['total'] for f in ("loss_small", "prof_any", "skip"))
    best_fb = max((("loss_small", ls), ("prof_any", pa), ("skip", sk)), key=lambda x: x[1])
    capaware_verdict = (
        f"No-profitable-small fallback: loss_small(current live)={ls}%, prof_any(profitable large-cap)={pa}%, "
        f"skip(drop sector)={sk}%. Best = {best_fb[0]} ({best_fb[1]}%). "
        + ("Preferring a PROFITABLE LARGE-CAP over a loss-making small-cap ADDS return -> switch the live fallback."
           if best_fb[0] == "prof_any" else
           "SKIPPING the sector when no profitable small-cap ADDS return -> hold fewer names those months."
           if best_fb[0] == "skip" else
           "The current loss-making-small-cap fallback is already best -> no change; a beaten-down cheap small-cap "
           "in a hot sector still carries the value edge even when unprofitable.")
    )
    print("\n" + capaware_verdict, flush=True)

    proxy_verdict = (
        f"Holding raw commodity/bond/index sectors as ETF proxies {'ADDS' if prox['total']>base['total'] else 'SUBTRACTS'} "
        f"{prox['total']-base['total']:+.1f}pp total return vs the flagship's skip-them rule "
        f"(commodity {prox['proxy_commodity']['months']}mo, bond {prox['proxy_bond']['months']}mo, "
        f"index/foreign {prox['proxy_other']['months']}mo held). "
        + ("Confirms the flagship is right to SKIP them — the live is_etf_proxy fallback should be disabled for these."
           if prox['total'] <= base['total'] else
           "The proxy fallback HELPS — worth keeping/enabling live.")
    )
    print("\n" + proxy_verdict, flush=True)
    return {"computed_at": pd.Timestamp.now("UTC").isoformat(),
            "params": {"top_n": TOP_N, "small_cap_max": SMALL, "min_dvol": MIN_DVOL, "min_price": MIN_PRICE,
                       "months": int(results['survivors_only_all']['months']),
                       "n_survivors": len(surv_sector), "n_delisted_mapped": len(delisted_sector),
                       "objective": "MAX TOTAL RETURN, survivorship-free, no-penny"},
            "results": results, "price_sweep": price_sweep, "survivorship_inflation_pp": round(infl, 1), "verdict": verdict,
            "proxy_verdict": proxy_verdict, "norm_verdict": norm_verdict, "robust_verdict": robust_verdict,
            "alt_verdict": alt_verdict, "pe_verdict": pe_verdict, "t5_verdict": t5_verdict,
            "recon_verdict": recon_verdict, "recon_matrix": recon, "capaware_verdict": capaware_verdict,
            "cost_of_equity_r": R_EQ,
            "caveat": "GICS-sector universe (survivors by current ETF membership, delisted by GicSector) -> NOT the "
                      "live ETF-membership universe, so numbers differ from the 463% amplifier run; the SURVIVORS-vs-"
                      "WITH-DELISTED GAP within this study is the survivorship estimate. Delisted names exit when "
                      "candles stop (=delisting, _ret_delist-aware). Only 2705 major-exchange delisted w/ EODHD data "
                      "included (still misses pre-2020 deaths & OTC). PIT, no fees."}


def main():
    p = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    _tmp = OUT.with_name(OUT.name + ".tmp")
    _tmp.write_text(json.dumps(p, indent=2, default=str))
    os.replace(_tmp, OUT)
    try:
        from core.models import BacktestResult
        from django.utils import timezone
        BacktestResult.objects.update_or_create(
            kind="survivorship_smallcap", defaults={"payload": json.loads(json.dumps(p, default=str)), "computed_at": timezone.now()})
        print("Saved BacktestResult[survivorship_smallcap]", flush=True)
    except Exception as e:
        print("DB save failed:", e, flush=True)
        raise   # non-zero exit so the recompute task reports it


if __name__ == "__main__":
    main()
