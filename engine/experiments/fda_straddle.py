"""Long straddles over FDA approvals of small/mid-cap biotechs: the binary-event follow-up to earnings_straddle_cheap (151).
Events: openFDA drugsfda, original NDA (class TYPE 1, new molecular entity) and BLA approvals 2020+, sponsor mapped to its
US ticker (SPONSORS; big pharma left out, an approval barely moves them). ThetaData closing quotes (DTE <= 30) of the
sessions around each approval date d, one call per event (cache chain_evt/<TK>/fda_<d>, same fetcher as underdog_superstar).
Trade: ATM straddle (strike nearest the parity spot), nearest expiry after the exit, bought at the closing ask of the last
session before d, sold at the closing bid of d ("d") or of the first session after d ("d+1": approvals often land after
the close). Shortcuts: approvals only (openFDA has no rejection letters; a rejection moves the stock more, so this
understates the long side), and the entry assumes the decision date is known (the PDUFA date; early approvals flatter it).
Signals: all; implied move (straddle / spot) below the median of earlier events (expanding, 20 warm-up); entry premium
under 15% of spot. Book: equal premium in each trade of a week, cash otherwise; Sharpe = weekly mean / sd * sqrt(52).
Halves 2020..2022 | 2023+; pass = Sharpe >= 3 in both. Tails per trade (q10 / q50 / q90, mean without the top 5%).
  cd backend && deck-stack exec backend -- env PYTHONPATH=/app timeout 3h python -m engine.experiments.fda_straddle"""
import os
import numpy as np
import pandas as pd
import requests
from engine import data

SPONSORS = {"ACADIA": "ACAD", "ADC THERAPEUTICS": "ADCT", "AGIOS": "AGIO", "AKEBIA": "AKBA", "ALNYLAM": "ALNY", "AMYLYX": "AMLX",
    "APELLIS": "APLS", "ARGENX": "ARGX", "ARROWHEAD": "ARWR", "ASCENDIS": "ASND", "AURINIA": "AUPH", "BIOCRYST": "BCRX",
    "BIOMARIN": "BMRN", "BLUEPRINT": "BPMC", "BRIDGEBIO": "BBIO", "CATALYST PHARMS": "CPRX", "CELCUITY": "CELC",
    "CHECKPOINT": "CKPT", "CHEMOCENTRYX": "CCXI", "CHIMERIX": "CMRX", "CITIUS": "CTXR", "COGENT": "COGT", "COHERUS": "CHRS",
    "CORCEPT": "CORT", "CORMEDIX": "CRMD", "CRINETICS": "CRNX", "CYTOKINETICS": "CYTK", "DAY ONE": "DAWN", "DECIPHERA": "DCPH",
    "DENALI": "DNLI", "EPIZYME": "EPZM", "ESPERION": "ESPR", "GERON": "GERN", "HALOZYME": "HALO", "IMMUNOCORE": "IMCR",
    "IMMUNOGEN": "IMGN", "IMMUNOMEDICS": "IMMU", "INCYTE": "INCY", "INSMED": "INSM", "INTERCEPT": "ICPT", "IONIS": "IONS",
    "ITERUM": "ITRM", "JAZZ": "JAZZ", "KALVISTA": "KALV", "KURA": "KURA", "LENZ": "LENZ", "LEXICON": "LXRX", "MADRIGAL": "MDGL",
    "MERUS": "MRUS", "MILESTONE": "MIST", "MIRUM": "MIRM", "NEUROCRINE": "NBIX", "NUVALENT": "NUVL", "NUVATION": "NUVB",
    "OMEROS": "OMER", "OUTLOOK": "OTLK", "PHATHOM": "PHAT", "PROVENTION": "PRVB", "PTC THERAP": "PTCT", "REVANCE": "RVNC",
    "REVOLUTION": "RVMD", "RHYTHM": "RYTM", "RIGEL": "RIGL", "SAREPTA": "SRPT", "SCHOLAR ROCK": "SRRK", "SEAGEN": "SGEN",
    "SPECTRUM": "SPPI", "SPRINGWORKS": "SWTX", "SUPERNUS": "SUPN", "SYNDAX": "SNDX", "TARSUS": "TARS", "TG THERAP": "TGTX",
    "TRAVERE": "TVTX", "TREVENA": "TRVN", "ULTRAGENYX": "RARE", "VANDA": "VNDA", "VERA THERAP": "VERA", "VERASTEM": "VSTM",
    "VIRIDIAN": "VRDN", "X4 PHARMS": "XFOR", "ZEVRA": "ZVRA", "ALKERMES": "ALKS", "AMICUS": "FOLD", "CERVEAU LANTHEUS": "LNTH",
    "MORPHOSYS": "MOR", "AVEO": "AVEO", "BEIGENE": "BGNE", "BEONE": "ONC", "PHARMAESSENTIA": None}

def approvals():
    ev = set()
    for p, n in (("NDA", 3), ("BLA", 1)):
        for skip in range(0, 1000 * n, 1000):
            r = requests.get("https://api.fda.gov/drug/drugsfda.json", timeout=60, params={"limit": 1000, "skip": skip, "search":
                f'application_number:{p}* AND submissions.submission_type:"ORIG" AND submissions.submission_status_date:[20200101 TO 20261231]'})
            for a in r.json().get("results", []) if r.ok else []:
                tk = next((t for k, t in SPONSORS.items() if a["sponsor_name"].upper().startswith(k)), None)
                for s in a.get("submissions", []):
                    if (tk and s.get("submission_type") == "ORIG" and s.get("submission_status") == "AP"
                            and s.get("submission_status_date", "") >= "20200101"
                            and (p == "BLA" or s.get("submission_class_code") in ("TYPE 1", "TYPE 1/4"))):
                        ev.add((tk, pd.Timestamp(s["submission_status_date"])))
    return sorted(ev, key=lambda x: x[1])

def chain(tk, d):
    def build():
        df = data._theta_call(lambda c: data._chain_frame(c.option_history_eod(symbol=tk, expiration="*", max_dte=30,
            start_date=(d - pd.Timedelta(days=6)).date(), end_date=(d + pd.Timedelta(days=6)).date())), f"chain_evt {tk} fda {d.date()}")
        if df is None:
            return pd.DataFrame(columns=["date", "expiration", "strike", "right", "bid", "ask"])
        df["date"] = pd.to_datetime(df["created" if "created" in df else "timestamp"]).dt.tz_localize(None).dt.normalize()
        return df[["date", "expiration", "strike", "right", "bid", "ask"]]
    return data._cached(f"chain_evt/{tk}/fda_{d:%Y%m%d}", build).astype(
        {"date": "datetime64[ns]", "expiration": "datetime64[ns]", "strike": float, "bid": float, "ask": float})

def spot(g):   # parity spot from the nearest expiry
    x = g[g.expiration == g.expiration.min()].pivot_table(index="strike", columns="right", values="mid").dropna()
    if not {"C", "P"} <= set(x.columns) or x.empty:
        return np.nan
    k = (x.C - x.P).abs().idxmin()
    return k + x.C[k] - x.P[k]

EV = approvals()
print(f"{len(EV)} approvals, {len({t for t, _ in EV})} tickers", flush=True)
rows = []
for tk, d in EV:
    try:
        c = chain(tk, d)
    except Exception as e:   # delisted / unknown root: skip the event
        print(f"{tk} {d.date()} fetch failed: {e}", flush=True)
        continue
    c = c[(c.bid > 0) & (c.ask >= c.bid)].assign(mid=lambda x: (x.bid + x.ask) / 2)
    pre, post = c.date[c.date < d], c.date[c.date > d]
    if pre.empty or post.empty:
        continue
    d0 = pre.max()
    g0, s0 = c[c.date == d0], spot(c[c.date == d0])
    for leg, d1 in (("d", d), ("d+1", post.min())):
        g1 = c[c.date == d1]
        if g1.empty or np.isnan(s0):
            continue
        a = g0[g0.expiration > d1]
        if a.empty:
            continue
        a = a[a.expiration == a.expiration.min()]
        k = a.strike.iloc[(a.strike - s0).abs().argmin()]
        a = a[a.strike == k].set_index("right")
        b = g1[(g1.expiration == a.expiration.iloc[0]) & (g1.strike == k)].set_index("right")
        if not {"C", "P"} <= set(a.index) or not {"C", "P"} <= set(b.index):
            continue
        cost = a.ask["C"] + a.ask["P"]
        rows.append((tk, d, leg, cost / s0, abs(spot(g1) / s0 - 1), (b.bid["C"] + b.bid["P"]) / cost - 1))
E = pd.DataFrame(rows, columns=["tk", "d", "leg", "im", "move", "ret"]).sort_values("d")
weeks = pd.date_range(E.d.min(), E.d.max() + pd.Timedelta(days=7), freq="W-FRI").normalize()
out = [f"{E[E.leg == 'd+1'].shape[0]} approvals traded ({E.tk.nunique()} tickers), {E.d.min().date()}..{E.d.max().date()}; "
       f"d+1: move > implied in {(E[E.leg == 'd+1'].move > E[E.leg == 'd+1'].im).mean():.0%}, median implied "
       f"{E[E.leg == 'd+1'].im.median():.3f} vs move {E[E.leg == 'd+1'].move.median():.3f}",
       f"{'exit':5s} {'signal':28s} {'sh1':>6s} {'n1':>4s} {'sh2':>6s} {'n2':>4s} {'sh':>6s} {'n':>4s} {'q10':>7s} {'q50':>7s} {'q90':>7s} {'mean':>7s} {'trim':>7s}"]
for leg, t0 in E.groupby("leg"):
    t0 = t0.reset_index(drop=True)
    med = t0.im.expanding(20).median().shift(1)
    for sn, s in {"all": t0.ret.notna(), "implied < past median": t0.im < med, "premium < 15% of spot": t0.im < 0.15}.items():
        t = t0[s.fillna(False).astype(bool)]
        wk = t.groupby(t.d.dt.to_period("W-FRI").dt.end_time.dt.normalize()).ret.mean().reindex(weeks, fill_value=0.0)
        row = f"{leg:5s} {sn:28s}"
        for a, b in (("2020", "2022-12-31"), ("2023", "2026-12-31"), ("2020", "2026-12-31")):
            w = wk[a:b]
            row += f" {w.mean() / w.std() * np.sqrt(52) if w.std() > 0 else np.nan:6.2f} {len(t[(t.d >= a) & (t.d <= b)]):4d}"
        x = t.ret
        row += f" {x.quantile(.1):+7.3f} {x.median():+7.3f} {x.quantile(.9):+7.3f} {x.mean():+7.3f} {x[x < x.quantile(.95)].mean():+7.3f}"
        out.append(row)
print("\n".join(out))
p = "/app/engine/reports/fda_straddle.md"
open(p + ".tmp", "w").write(__doc__ + "\n```\n" + "\n".join(out) + "\n```\n")
os.replace(p + ".tmp", p)
