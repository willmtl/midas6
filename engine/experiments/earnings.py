"""Module 27 experiments: earnings handling on one base policy (G without the addendum phases), only the
earnings rule varies. A ignore, B block options across reports, C exit stock+options before, D sell 50% of
stock before, E risk-budget sizing, F trade only 1-3 sessions after a report, H full adaptive J + E.
Event metrics use the report session (first close trading on the news) vs the close before it, per name.
  deck-stack exec backend -- python -m engine.experiments.earnings --start 2020-03-02"""
import argparse
import dataclasses
import pandas as pd
from engine.backtest import Backtest, VARIANTS
from engine.config import Config
from engine.run import report, md_table, OUT

BASE = dataclasses.replace(VARIANTS["G"], earnings=False)
RULES = {
    "A": dataclasses.replace(BASE, name="A ignore earnings"),
    "B": dataclasses.replace(BASE, name="B block options across reports", earn_mode="block"),
    "C": dataclasses.replace(BASE, name="C exit before report", earn_mode="exit"),
    "D": dataclasses.replace(BASE, name="D sell 50% stock before", earn_mode="half"),
    "E": dataclasses.replace(BASE, name="E risk budget", earn_mode="budget"),
    "F": dataclasses.replace(BASE, name="F only 1-3 sessions after", earn_mode="after"),
    "G": dataclasses.replace(BASE, name="G addendum phases", earnings=True),
    "H": dataclasses.replace(VARIANTS["J"], name="H J + risk budget", earn_mode="budget"),
}


def event_metrics(bt, res):
    """Per-name P&L on report sessions: total, option part (IV crush), stock part; worst event in % equity."""
    led, marks, eq = res["ledger"], res["marks"], res["equity"]
    led = led.dropna(subset=["tk"])
    cf = led.groupby(["day", "tk"]).amount.sum()
    ocf = led[led.kind.str.match(r"sell_[PC]|buyback")].groupby(["day", "tk"]).amount.sum()
    ev = []
    for tk, t in bt.t.items():
        for s0 in (t.events.idx if t.events else []):
            if s0 == 0:
                continue
            d, p = t.bars.index[s0], t.bars.index[s0 - 1]
            a, b = marks.get(p, {}).get(tk), marks.get(d, {}).get(tk)
            if p not in marks or d not in marks or (a is None and b is None):
                continue
            a, b = a or (0.0, 0.0), b or (0.0, 0.0)
            total = b[0] + b[1] - a[0] - a[1] + cf.get((d, tk), 0.0)
            opt = b[1] - a[1] + ocf.get((d, tk), 0.0)
            ev.append((total, opt, total / eq[p]))
    e = pd.DataFrame(ev, columns=["total", "opt", "pct"])
    st = res["event_stress"]
    return dict(events_held=len(e), event_pnl=e.total.sum(), event_losses=e.total.clip(upper=0).sum(),
                stock_gains=(e.total - e.opt).clip(lower=0).sum(), iv_crush=e.opt.sum(),
                worst_event_pct=e.pct.min() if len(e) else 0.0,
                max_stress20_pct=st.s20.max() if len(st) else 0.0, max_stress_p95_pct=st.p95.max() if len(st) else 0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2020-03-02")
    ap.add_argument("--end")
    ap.add_argument("--universe")
    ap.add_argument("--tag", default="earnings")
    a = ap.parse_args()
    bt = Backtest(Config(), a.start, a.end, a.universe.split(",") if a.universe else None)
    _, _, runs = report(bt, RULES, a.tag, "Module 27 earnings handling (base G without phases)",
                        "Only the earnings rule varies; H uses the full adaptive policy J.")
    m = pd.DataFrame({RULES[k].name: event_metrics(bt, r) for k, r in runs.items()}).T.rename_axis("variant")
    m["missed_upside"] = m.stock_gains.iloc[0] - m.stock_gains          # vs A (ignore earnings)
    md = ["## Earnings events (USD; report session vs prior close, names held)", "",
          "event_losses = sum of losing events; iv_crush = option P&L on report sessions; missed_upside = A's stock "
          "gains on report sessions minus this variant's; stress = max daily loss at -20% / at the name's p95 "
          "downside for names reporting within 5 sessions, % of equity.", "", md_table(m, ",.3f"), ""]
    with open(OUT / a.tag / "REPORT.md", "a") as f:
        f.write("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
