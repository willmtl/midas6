"""User 2026-12-19: elections depend on who wins. S&P (price, ^GSPC 1928+) from the close on election day (results come
overnight) at 3 / 10 / 40 sessions, split by winner party, White House party change, and midterm chamber loss.
  deck-stack exec backend -- env PYTHONPATH=.pylib python -W ignore -m engine.experiments.election_winner"""
import pandas as pd
import yfinance as yf
from engine import data
from engine.themes import H

p = data._cached("gpr/gspc_1928", lambda: yf.download("^GSPC", start="1927-12-01", auto_adjust=True, progress=False)[
    ["Close"]].droplevel(1, axis=1))["Close"].dropna()
# election day: (winner party, White House changed party)
PRES = {"1928-11-06": ("R", 0), "1932-11-08": ("D", 1), "1936-11-03": ("D", 0), "1940-11-05": ("D", 0), "1944-11-07": ("D", 0),
        "1948-11-02": ("D", 0), "1952-11-04": ("R", 1), "1956-11-06": ("R", 0), "1960-11-08": ("D", 1), "1964-11-03": ("D", 0),
        "1968-11-05": ("R", 1), "1972-11-07": ("R", 0), "1976-11-02": ("D", 1), "1980-11-04": ("R", 1), "1984-11-06": ("R", 0),
        "1988-11-08": ("R", 0), "1992-11-03": ("D", 1), "1996-11-05": ("D", 0), "2000-11-07": ("R", 1), "2004-11-02": ("R", 0),
        "2008-11-04": ("D", 1), "2012-11-06": ("D", 0), "2016-11-08": ("R", 1), "2020-11-03": ("D", 1), "2024-11-05": ("R", 1)}
# midterm day: president's party lost the House or Senate (2026 result not in our data, left out)
MID = {"1946-11-05": 1, "1950-11-07": 0, "1954-11-02": 1, "1958-11-04": 0, "1962-11-06": 0, "1966-11-08": 0, "1970-11-03": 0,
       "1974-11-05": 0, "1978-11-07": 0, "1982-11-02": 0, "1986-11-04": 1, "1990-11-06": 0, "1994-11-08": 1, "1998-11-03": 0,
       "2002-11-05": 0, "2006-11-07": 1, "2010-11-02": 1, "2014-11-04": 1, "2018-11-06": 1, "2022-11-08": 1}


def outcomes(d):
    i = p.index.searchsorted(pd.Timestamp(d), "right") - 1
    return {**{f"ret{h}": (p.iloc[i + h] / p.iloc[i] - 1) * 100 for h in H},
            **{f"dip{h}": (p.iloc[i + 1:i + h + 1].min() / p.iloc[i] - 1) * 100 <= -5 for h in H}}


def summ(e):
    return pd.Series({"n": len(e), **{f"P up {h}": (e[f"ret{h}"] > 0).mean() * 100 for h in H},
                      **{f"med {h}": e[f"ret{h}"].median() for h in H}, **{f"P dip5 {h}": e[f"dip{h}"].mean() * 100 for h in H}})


fwd = {h: p.shift(-h) / p - 1 for h in H}
base = pd.Series({"n": len(p), **{f"P up {h}": (fwd[h].dropna() > 0).mean() * 100 for h in H}, **{f"med {h}": fwd[h].median() * 100 for h in H},
                  **{f"P dip5 {h}": ((p[::-1].rolling(h).min()[::-1].shift(-1) / p - 1).dropna() <= -.05).mean() * 100 for h in H}})
pr = pd.DataFrame({d: {"party": w, "change": c, **outcomes(d)} for d, (w, c) in PRES.items()}).T
mid = pd.DataFrame({d: {"lost": l, **outcomes(d)} for d, l in MID.items()}).T
g = {"all S&P days 1928+": base, "president: all": summ(pr), "R wins": summ(pr[pr.party == "R"]), "D wins": summ(pr[pr.party == "D"]),
     "party change": summ(pr[pr.change == 1]), "same party": summ(pr[pr.change == 0]),
     "R takes over": summ(pr[(pr.party == "R") & (pr.change == 1)]), "D takes over": summ(pr[(pr.party == "D") & (pr.change == 1)]),
     "1985+ R wins": summ(pr[(pr.party == "R") & (pr.index >= "1985")]), "1985+ D wins": summ(pr[(pr.party == "D") & (pr.index >= "1985")]),
     "midterm: all": summ(mid), "pres party loses a chamber": summ(mid[mid.lost == 1]), "no chamber lost": summ(mid[mid.lost == 0])}
pd.set_option("display.width", 250)
print("## S&P after US elections, from the election-day close (%; med = median return %)\n", pd.DataFrame(g).T.round(1).to_string())
print("\n## Each presidential election\n", pr[["party", "change"] + [f"ret{h}" for h in H]].astype({f"ret{h}": float for h in H}).round(1).to_string())
