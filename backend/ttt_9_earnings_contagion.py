"""Item 9, earnings contagion in semiconductors. Reporters (major chipmakers): NVDA AMD INTC AVGO QCOM TXN MU TSM. EODHD
Earnings::History with a BeforeMarket/AfterMarket stamp; reaction window = BeforeMarket close(r-1) -> close(r), AfterMarket
close(r) -> close(r+1). Peer groups are fixed lists written before the test (current and acquired names, so delisted
peers count while they traded): EQUIP = equipment / materials suppliers, CHIPS = other chipmakers. Control = non-semi
large tech (sector-matched control). At each event a peer or control name counts only if it has a DB close on the
window start and is not within its own earnings window: own report in [a-1, b+6] (immediate, 5d) or [a-1, b+22] (21d).
Measures per event (equal-weight across group names, excess vs the EW PIT top-500 universe):
  immediate = window return; drift = close(b+1) -> close(b+1+h), h = 5 / 21 (entry the session after the reaction is known).
  Signed by the reporter's own excess reaction: >0 = moves with the reporter (contagion / continuation), <0 = reversal.
  Tested quantity = signed (peer - control). One observation per event, clustered by month (C.halves).
Subsets: all events and big reporter moves (|excess reaction| >= 5%). IS 2020-23, OOS 2024+, last full month Nov 2026."""
import numpy as np, pandas as pd, ttt_common as C, ttt_earn_common as EC

REP = ["NVDA", "AMD", "INTC", "AVGO", "QCOM", "TXN", "MU", "TSM"]
EQUIP = ["AMAT", "LRCX", "KLAC", "ASML", "TER", "ENTG", "MKSI", "ONTO", "FORM", "ACLS", "COHU", "UCTT", "ICHR", "AMKR", "KLIC",
         "CAMT", "NVMI", "VECO", "AEIS", "PLAB"]
CHIPS = ["NVDA", "AMD", "INTC", "AVGO", "QCOM", "TXN", "MU", "TSM", "ADI", "MRVL", "NXPI", "MCHP", "ON", "SWKS", "QRVO", "MPWR",
         "XLNX", "MXIM", "LSCC", "SLAB", "CRUS", "SYNA", "WOLF", "CREE", "GFS", "ARM", "DIOD", "POWI", "SMTC", "RMBS", "SITM",
         "ALGM", "MTSI", "CY", "IPHI", "MLNX", "STM", "UMC", "ASX"]
CTRL = ["AAPL", "MSFT", "ORCL", "CRM", "ADBE", "CSCO", "IBM", "INTU", "NOW", "ACN", "HPQ", "HPE", "ANET", "PANW", "FTNT", "CTSH",
        "WDAY", "ADSK", "DELL", "JNPR"]
END = "2026-11-30"

P = C.panel()
idx = P["cf"].index
ew = P["ewi"]
names = sorted(set(REP + EQUIP + CHIPS + CTRL))
import django, os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings"); django.setup()
from core.models import Candle
rows = list(Candle.objects.filter(ticker__in=names, interval="1d", date__gte="2016-01-01").values_list("ticker", "date", "close"))
D = pd.DataFrame(rows, columns=["t", "d", "c"]); D["d"] = pd.to_datetime(D.d)
px = D.pivot(index="d", columns="t", values="c").astype(float).reindex(idx)          # P's session grid; NaN = not trading
have = [t for t in names if t in px.columns and px[t].notna().sum() > 100]
print("names with DB closes:", len(have), "of", len(names), "| missing:", sorted(set(names) - set(have)))
px = px[have]
A = px.values; W = ew.values; col = {t: k for k, t in enumerate(have)}

# reporter events: own EODHD history (not only live names; TSM may sit outside the top-500 panel)
raw = EC.raw()
from engine import data
def earn(t):
    e = raw[raw.t == t]
    if len(e):
        return e
    try:
        return data.earnings(t).assign(t=t, report_date=lambda x: pd.to_datetime(x.report_date, errors="coerce"))
    except Exception as ex:
        print("no earnings for", t, ex); return pd.DataFrame(columns=raw.columns)
E_all = pd.concat([earn(t) for t in have], ignore_index=True)
E_all = E_all.dropna(subset=["report_date"])
E_all["ri"] = idx.searchsorted(E_all.report_date.values)
own = {t: np.sort(g.ri.values) for t, g in E_all.groupby("t")}        # every own report (any stamp) for exclusion

ev = E_all[E_all.t.isin(REP) & E_all.when.isin(["BeforeMarket", "AfterMarket"])].copy()
ev["a"] = np.where(ev.when == "BeforeMarket", ev.ri - 1, ev.ri); ev["b"] = ev.a + 1
ev = ev[(ev.a > 0) & (ev.b + 23 < len(idx))]
ev["d"] = idx[ev.b.values]
ev = ev[(ev.d >= C.IS[0]) & (ev.d <= END)]
ev = ev[ev.t.isin(col)]
def wret(k, a, b):
    x = A[b, k] / A[a, k] - 1
    return 100 * (x - (W[b] / W[a] - 1))
ev["rx"] = [wret(col[t], a, b) for t, a, b in zip(ev.t, ev.a, ev.b)]
ev = ev[np.isfinite(ev.rx)]
print("reporter events:", len(ev), ev.t.value_counts().to_dict())

def busy(t, a, b, hi):
    r = own.get(t, np.array([]))
    return ((r >= a - 1) & (r <= b + hi)).any()

def group_measures(group, rep, a, b):
    out = {}
    for lab, hi, x0, x1 in (("imm", 6, a, b), ("d5", 6, b + 1, b + 6), ("d21", 22, b + 1, b + 22)):
        vals = []
        for t in group:
            if t == rep or t not in col or busy(t, a, b, hi):
                continue
            k = col[t]
            if not (np.isfinite(A[a, k]) and np.isfinite(A[x0, k]) and np.isfinite(A[x1, k])):
                continue
            vals.append(wret(k, x0, x1))
        out[lab] = np.mean(vals) if vals else np.nan
        out[lab + "_n"] = len(vals)
    return out

recs = []
for e in ev.itertuples():
    r = dict(t=e.t, d=e.d, rx=e.rx, s=np.sign(e.rx))
    for gname, g in (("equip", EQUIP), ("chips", CHIPS), ("ctrl", CTRL)):
        for k, v in group_measures(g, e.t, e.a, e.b).items():
            r[f"{gname}_{k}"] = v
    recs.append(r)
R = pd.DataFrame(recs)
for g in ("equip", "chips"):
    for m in ("imm", "d5", "d21"):
        R[f"{g}_{m}_sig"] = R.s * (R[f"{g}_{m}"] - R[f"ctrl_{m}"])          # signed peer minus control
        R[f"{g}_{m}_raw"] = R.s * R[f"{g}_{m}"]                                # signed peer excess vs EW
R["ctrl_imm_raw"] = R.s * R.ctrl_imm

tests = []
for sub, F in (("all", R), ("big |rx|>=5", R[R.rx.abs() >= 5])):
    for g in ("equip", "chips"):
        for m in ("imm", "d5", "d21"):
            tests += C.level_rows(9, f"{sub} {g} signed {m} minus ctrl", F, [f"{g}_{m}_sig"])
T = C.judge(tests)

# slope of peer immediate reaction on reporter reaction (descriptive), per half
sl = []
for lab, (a, b) in {"IS": C.IS, "OOS": C.OOS}.items():
    x = R[(R.d >= a) & (R.d <= b)]
    for g in ("equip", "chips", "ctrl"):
        y = x[f"{g}_imm"]; ok = y.notna()
        beta = np.polyfit(x.rx[ok], y[ok], 1)[0] if ok.sum() > 5 else np.nan
        sl.append(dict(period=lab, group=g, events=int(ok.sum()), beta_on_reporter=beta, corr=np.corrcoef(x.rx[ok], y[ok])[0, 1],
                       mean_names=x[f"{g}_imm_n"].mean()))
SL = pd.DataFrame(sl).round(3)

def tl(col_):
    rows_ = []
    for lab, (a, b) in {"IS": C.IS, "OOS": C.OOS}.items():
        x = R[(R.d >= a) & (R.d <= b)]
        t = C.tails(x[col_]); t["group"] = f"{col_} {lab}"; rows_.append(t)
    return rows_
TL = pd.DataFrame(sum([tl(c) for c in ("equip_d5_sig", "equip_d21_sig", "chips_d5_sig", "chips_d21_sig")], [])).set_index("group").round(2)

# event book: long the group that moved with the reporter's sign, short control, 21 sessions, Sharpe/Omega on event units
def so(x):
    x = pd.Series(x).dropna() / 100
    return f"mean {x.mean() * 100:+.2f}%, Sharpe/event {x.mean() / x.std():.2f}, Omega {x[x > 0].sum() / -x[x < 0].sum():.2f}, n {len(x)}"
book = "\n".join(f"- {g} signed d21 minus ctrl {lab}: " + so(R[(R.d >= a) & (R.d <= b)][f"{g}_d21_sig"])
                 for g in ("equip", "chips") for lab, (a, b) in {"IS": C.IS, "OOS": C.OOS}.items())
top = R.reindex(R.equip_d21_sig.abs().sort_values(ascending=False).index).head(8)[["t", "d", "rx", "equip_imm", "equip_d21", "ctrl_d21", "equip_d21_sig"]]
body = (f"Reporter events {len(R)} ({R.t.value_counts().to_dict()}); big moves {int((R.rx.abs() >= 5).sum())}. Names with DB closes {len(have)} "
        f"of {len(names)}.\n\n## Tests (signed peer minus control, % per event; >0 = moves with the reporter)\n\n```\n" + T.round(3).to_string() +
        "\n```\n\n## Immediate co-movement (same window, excess vs EW; descriptive, not tradable)\n\n```\n" + SL.to_string() +
        "\n```\n\n## Tails (signed peer minus control)\n\n```\n" + TL.to_string() + "\n```\n\n## Per-event long/short units (21 sessions)\n\n" + book +
        "\n\n## Largest equipment 21-session signed moves\n\n```\n" + top.round(2).to_string() + "\n```\n")
C.write("ttt_9_earnings_contagion", __doc__, body)
