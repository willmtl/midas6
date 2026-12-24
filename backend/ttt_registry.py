"""Item 8 (searchable research registry) + engineering lines "shared experiment runner" and "track variants per hypothesis,
multiple-testing, untouched period". Minimal: one JSONL file, one record per study run.

  store      engine/registry/studies.jsonl (one JSON object per line; id unique, re-registering replaces)
  register() validate + upsert a record; missing() lists empty required fields (recorded, not refused)
  search()   case-insensitive text search over hypothesis/tags/limitations/verdict + exact field filters
  family()   all variants of one hypothesis; family_bh() = BH q over their p-values (variant count is the family size)
  run()      shared runner: refuses windows that touch the untouched period, calls fn(params) -> dict(metrics, p, verdict),
             stamps commit / data version / timestamps, counts variants, registers, returns the record

Untouched period: every existing study used data through 2026-11-30, so nothing historical is untouched. HOLDOUT_START
= 2026-12-01 is reserved: a run whose end date is on/after it is refused unless holdout=True (meant to be used once per
hypothesis, recorded in the entry).
`python ttt_registry.py` seeds the first ten studies (incl. rejected ones and the put-sale studies) and writes
engine/reports/ttt_8_registry.md (index + missing metadata + a put-sale search)."""
import datetime as dt, hashlib, json, os
import numpy as np

STORE = os.environ.get("REGISTRY", "/app/engine/registry/studies.jsonl")
HOLDOUT_START = "2026-12-01"
REQUIRED = ["id", "hypothesis", "params", "data_version", "start", "end", "commit", "benchmark", "metrics", "held_out",
            "n_variants", "limitations", "verdict", "code", "report"]


def load(store=None):
    store = store or STORE
    if not os.path.exists(store):
        return []
    return [json.loads(l) for l in open(store) if l.strip()]


def missing(e):
    return [k for k in REQUIRED if e.get(k) in (None, "", [], {}, "unknown")]


def register(e, store=None):
    store = store or STORE
    if not e.get("id") or not e.get("hypothesis"):
        raise ValueError("id and hypothesis are required")
    e = dict(e); e.setdefault("registered", dt.datetime.now().isoformat(timespec="seconds")); e["missing"] = missing(e)
    rows = [r for r in load(store) if r["id"] != e["id"]] + [e]
    os.makedirs(os.path.dirname(store), exist_ok=True)
    tmp = store + ".tmp"
    with open(tmp, "w") as f:
        f.writelines(json.dumps(r, sort_keys=True, default=str) + "\n" for r in rows)
    os.replace(tmp, store)
    return e


def search(text=None, store=None, **eq):
    out = []
    for r in load(store):
        blob = " ".join(str(r.get(k, "")) for k in ("id", "hypothesis", "tags", "limitations", "verdict", "params")).lower()
        if text and not all(w.lower() in blob for w in text.split()):
            continue
        if any(r.get(k) != v for k, v in eq.items()):
            continue
        out.append(r)
    return out


def family(hypothesis, store=None):
    return [r for r in load(store) if r.get("hypothesis") == hypothesis]


def bh(p):
    p = np.asarray(p, float); n = len(p)
    if not n:
        return p
    o = np.argsort(p); q = p[o] * n / np.arange(1, n + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]
    out = np.empty(n); out[o] = np.minimum(q, 1); return out


def family_bh(hypothesis, store=None):
    """{id: q} over the variants of one hypothesis that recorded a p-value."""
    rs = [r for r in family(hypothesis, store) if r.get("p") is not None]
    return dict(zip([r["id"] for r in rs], bh([r["p"] for r in rs])))


def data_version(paths):
    """hash of (path, size, mtime) of the input files: changes when any cached input changes."""
    h = hashlib.sha1()
    for p in sorted(paths):
        st = os.stat(p) if os.path.exists(p) else None
        h.update(f"{p}:{st.st_size if st else -1}:{int(st.st_mtime) if st else -1};".encode())
    return h.hexdigest()[:12]


def commit():
    return os.environ.get("GIT_COMMIT", "unknown")      # .git is not mounted in the container: pass it in from the host


def run(id, fn, hypothesis, params, start, end, benchmark, code, report=None, inputs=(), limitations="", holdout=False,
        tags=(), store=None):
    if end >= HOLDOUT_START and not holdout:
        raise ValueError(f"{id}: window ends {end}, inside the untouched period (>= {HOLDOUT_START}); pass holdout=True")
    t0 = dt.datetime.now()
    res = fn(params) or {}
    prior = [r for r in family(hypothesis, store) if r["id"] != id]
    e = dict(id=id, hypothesis=hypothesis, params=params, data_version=data_version(inputs) if inputs else "unknown",
             start=start, end=end, commit=commit(), benchmark=benchmark, metrics=res.get("metrics", {}),
             held_out=res.get("held_out", "holdout run" if holdout else "none"), n_variants=len(prior) + 1,
             limitations=limitations, verdict=res.get("verdict", ""), p=res.get("p"), code=code, report=report,
             tags=list(tags), started=t0.isoformat(timespec="seconds"), seconds=(dt.datetime.now() - t0).total_seconds())
    e = register(e, store)
    if e["p"] is not None:
        e["family_q"] = family_bh(hypothesis, store).get(id)
        e = register(e, store)
    return e


# ---------------------------------------------------------------- seed: first ten studies (incl. rejected + put-sale)
PASS = "same sign, |t|>2 in IS 2020-23 and OOS 2024+, BH q<0.10"
SEED = [
    dict(id="ttt_3_market_similarity", hypothesis="historical market analogs forecast SPY 5/20/60d returns", tags=["market", "regime", "rejected"],
         params=dict(K=30, gap=20, features=11, step=5), data_version="data.bars SPY/QQQ 1999-03-10 cache + FRED csv 2026-12",
         start="2020-01-01", end="2026-11-30", commit="unknown", benchmark="unconditional pool mean; VIX x trend bucket",
         metrics=dict(passes="0/12", tilt_h20_sharpe_is_oos=[0.15, -0.45], omega=[1.11, 0.73], spy_sharpe=[0.63, 1.01]),
         held_out="OOS 2024+", n_variants=24, limitations="SPY only; strategy outcomes need chains", verdict="refuted",
         code="backend/ttt_3_market_similarity.py", report="engine/reports/ttt_3_market_similarity.md"),
    dict(id="ttt_6_counterfactual", hypothesis="flagship result robust to entry delay / extra hold / ETF or SPY substitute", tags=["rotation", "flagship"],
         params=dict(delays=[1, 5]), data_version="flagship_history.json + DB closes", start="2020-01-01", end="2026-11-30", commit="unknown",
         benchmark="base flagship book", metrics=dict(base_sharpe=[1.10, 1.78], delay1_sharpe=[1.11, 1.51], spy_sub_minus_base_pp=[-3.24, -5.76]),
         held_out="OOS 2024+", n_variants=5, limitations="price only; options wheel collateral not modeled", verdict="picks beat substitutes; timing not significant",
         code="backend/ttt_6_counterfactual.py", report="engine/reports/ttt_6_counterfactual.md"),
    dict(id="ttt_9_earnings_contagion", hypothesis="semis peers drift after major chipmaker earnings", tags=["earnings", "semis", "rejected"],
         params=dict(big_move=5, horizons=[5, 21]), data_version="EODHD earnings cache 2026-12 + DB closes", start="2020-01-01", end="2026-11-30",
         commit="unknown", benchmark="non-semi large tech control", metrics=dict(passes="4/12 (immediate only)", d21_equip_oos=-1.53),
         held_out="OOS 2024+", n_variants=12, limitations="22 of 79 names lack DB closes", verdict="same-window co-movement only; no drift",
         code="backend/ttt_9_earnings_contagion.py", report="engine/reports/ttt_9_earnings_contagion.md"),
    dict(id="ttt_59_corporate_actions", hypothesis="research conclusions invariant to share/price representation", tags=["data", "audit"],
         params=dict(signals=["mom", "rev", "high"]), data_version="DB closes + Polygon grouped raw + splits cache 20261222", start="2020-01-01",
         end="2026-11-30", commit="unknown", benchmark="DB adjusted representation", metrics=dict(unadjusted_split_dates_db=0),
         held_out="OOS 2024+", n_variants=4, limitations="splits only, no dividends/spin-offs", verdict="adjusted views agree; raw breaks; $5 filter must use raw",
         code="backend/ttt_59_corporate_actions.py", report="engine/reports/ttt_59_corporate_actions.md"),
    dict(id="ttt_17_former_leader", hypothesis="former leaders rebound after a drawdown", tags=["stocks", "rejected"], params={},
         data_version="PIT top-500 panel", start="2020-01-01", end="2026-11-30", commit="unknown", benchmark="EW universe",
         metrics=dict(x63=[-0.5, -7.9]), held_out="OOS 2024+", n_variants=None, limitations="", verdict="refuted",
         code="backend/ttt_17_former_leader.py", report="engine/reports/ttt_17_former_leader.md"),
    dict(id="ttt_23_staggered_rotation", hypothesis="staggered tranches beat single-anchor rotation", tags=["rotation"], params=dict(anchors=[1, 8, 15, 22]),
         data_version="DB closes + PIT panel", start="2020-01-01", end="2026-11-30", commit="unknown", benchmark="mean single-anchor book",
         metrics={}, held_out="OOS 2024+", n_variants=6, limitations="stand-in books, not the live engine", verdict="no return gain; removes anchor luck",
         code="backend/ttt_23_staggered_rotation.py", report="engine/reports/ttt_23_staggered_rotation.md"),
    dict(id="ttt_35_earnings_quality", hypothesis="low accruals / earnings quality predicts returns", tags=["fundamentals", "rejected"], params={},
         data_version="FinancialReport avail_date = period_end+45d", start="2020-01-01", end="2026-11-30", commit="unknown", benchmark="EW universe",
         metrics=dict(x63_t=[-3.3, -2.5]), held_out="OOS 2024+", n_variants=None, limitations="fails non-overlapping subsamples", verdict="weak",
         code="backend/ttt_35_earnings_quality.py", report="engine/reports/ttt_35_earnings_quality.md"),
    # put-sale studies: found through RESEARCH_LOG / reports; metadata left empty where the source does not record it
    dict(id="earnputs", hypothesis="sell puts across earnings reports", tags=["put-sale", "earnings", "options"], params={},
         data_version="", start="2020-03-02", end="2026-12-09", commit="", benchmark="", metrics={}, held_out="", n_variants=None,
         limitations="16:15 EOD chains", verdict="see report", code="engine/experiments (branch engine/earnings-puts)",
         report="engine/reports/earnputs/REPORT.md (RESEARCH_LOG line ~268)"),
    dict(id="wheel_ideas_earnings_exclusion", hypothesis="skip new puts when mega-cap earnings fall inside the option life",
         tags=["put-sale", "earnings", "wheel", "options"], params=dict(delta=0.20, dte=7), data_version="", start="2020-03-01", end="2026-12-13",
         commit="", benchmark="best wheel 'down+intra +roll'", metrics=dict(cagr=31.31, sharpe=1.83, maxdd=-9.56), held_out="", n_variants=None,
         limitations="16:15 EOD chains, not 15:50", verdict="see log", code="engine/experiments/wheel_ideas.py", report="engine/RESEARCH_LOG.md line ~1556"),
    dict(id="wheel_iv_z_gate", hypothesis="sell puts only when the 25-delta 30-DTE put IV z-score is high", tags=["put-sale", "iv", "options"],
         params=dict(variants="H-J, AB (IV z>0 vs >1.5)"), data_version="", start="", end="", commit="", benchmark="", metrics={}, held_out="",
         n_variants=None, limitations="", verdict="", code="", report="engine/RESEARCH_LOG.md lines ~32, ~116"),
    dict(id="xs_overnight_jumps", hypothesis="overnight gap / jump filter for put entries", tags=["put-sale", "gap", "overnight"], params={},
         data_version="", start="", end="", commit="", benchmark="", metrics={}, held_out="", n_variants=None, limitations="", verdict="",
         code="engine/experiments/xs_overnight_jumps.py", report="engine/RESEARCH_LOG.md line ~111 (gap up > 0.5%)"),
]


if __name__ == "__main__":
    for e in SEED:
        register(e)
    rows = load()
    lines = ["| id | hypothesis | verdict | n variants | missing metadata |", "|---|---|---|---|---|"]
    lines += [f"| {r['id']} | {r['hypothesis']} | {r.get('verdict', '')} | {r.get('n_variants')} | {', '.join(r['missing']) or '-'} |" for r in rows]
    hits = {q: [r["id"] for r in search(q)] for q in ("put-sale gap", "put-sale iv", "put-sale earnings", "put earnings")}
    body = (f"Store: `engine/registry/studies.jsonl`, {len(rows)} records. Pass rule recorded for ttt studies: {PASS}. "
            f"Untouched period reserved from {HOLDOUT_START} (all history through 2026-11-30 has been used).\n\n" + "\n".join(lines) +
            "\n\n## Put-sale search\n\n" + "\n".join(f"- `search('{q}')` -> {v}" for q, v in hits.items()) +
            "\n\nThe put-sale studies are findable, but none records a commit, data version, variant count or held-out result. "
            "Those fields are listed as missing in the store and have to be filled in before registration is automated.\n")
    _tmp = str("/app/engine/reports/ttt_8_registry.md") + ".tmp"
    open(_tmp, "w").write("# ttt_8_registry\n\n" + __doc__.strip() + "\n\n" + body)
    os.replace(_tmp, "/app/engine/reports/ttt_8_registry.md")
    print(body)
