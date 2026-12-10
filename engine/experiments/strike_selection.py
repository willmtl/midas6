"""Research Q6: strike selection by fixed delta vs fixed % OTM vs expected-move multiple vs regime-dynamic,
on the traditional wheel (variant E) so only the strike rule changes.
  deck-stack exec backend -- python -m engine.experiments.strike_selection --start 2020-03-02"""
import argparse
import dataclasses
from engine.backtest import Backtest, VARIANTS
from engine.config import Config
from engine.run import report

E = VARIANTS["E"]
RULES = {
    "d15": dataclasses.replace(E, name="delta .15/.10", put_delta=0.15, call_delta=0.10),
    "d25": dataclasses.replace(E, name="delta .25/.20 (E)"),
    "d35": dataclasses.replace(E, name="delta .35/.30", put_delta=0.35, call_delta=0.30),
    "p3": dataclasses.replace(E, name="3% OTM", strike_mode="pct", pct_otm=0.03),
    "p5": dataclasses.replace(E, name="5% OTM", strike_mode="pct", pct_otm=0.05),
    "p8": dataclasses.replace(E, name="8% OTM", strike_mode="pct", pct_otm=0.08),
    "em075": dataclasses.replace(E, name="0.75 EM", strike_mode="em", pct_otm=0.75),
    "em100": dataclasses.replace(E, name="1.0 EM", strike_mode="em", pct_otm=1.0),
    "em125": dataclasses.replace(E, name="1.25 EM", strike_mode="em", pct_otm=1.25),
    "dyn": dataclasses.replace(E, name="regime-dynamic delta", strike_mode="dynamic", regime_gate=True),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2020-03-02")
    ap.add_argument("--end")
    ap.add_argument("--universe")
    a = ap.parse_args()
    bt = Backtest(Config(), a.start, a.end, a.universe.split(",") if a.universe else None)
    report(bt, RULES, "strike_selection", "Q6 strike selection (wheel E, only the strike rule varies)",
           "Delta mode uses the config delta ranges; the dynamic row also gates by regime.")


if __name__ == "__main__":
    main()
