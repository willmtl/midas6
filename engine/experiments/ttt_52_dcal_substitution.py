"""Item 52 replay, double-calendar strike substitution (QQQ, 16:15 EOD chains 2020-2026). One double calendar per ~7-DTE
cycle as the live D leg (wheel_ideas_batch6.dcal_weeks): short 0.15-delta put and call in the expiry closest to 7 DTE (3-12),
long the same strikes in the expiry closest to 30 DTE (21-45, >= 7 days after the short), closed at the short expiry (short
at intrinsic, long at the 16:15 mid; natural fill = long bid). When a side's short strike is not quoted (bid > 0, ask >= bid)
in the long expiry, three policies:
  skip     no trade this cycle (what dcal_weeks does now);
  strike   move that side's short AND long leg to the nearest strike quoted in both expiries (identical strikes per side);
  expiry   keep the strikes, move both long legs to the other 21-45 DTE expiry closest to 30 DTE that quotes both (shared
           later expiry).
Per cycle: return on the total debit at mid and natural, $0.65 a contract a fill. Book effect at the live size (3% of equity
in debit a cycle): substitute - skip on the missing cycles (skip = 0), month-clustered, IS 2020-23 / OOS 2024+, BH.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_52_dcal_substitution.py
shortcut: EOD 16:15 marks, no intraday management; cycles with no long quote at the short expiry are dropped (all policies)."""
import numpy as np, pandas as pd
from engine.experiments._chain_common import chain, spot, split_row, judge, tails_split, write, fmt, FEE

C = chain("QQQ"); B = spot("QQQ")
C = C[C.ok]
Q = C.set_index(["date", "expiration", "strike", "right"])[["bid", "ask", "mid"]]
Q = Q[~Q.index.duplicated()]
QD = Q.to_dict("index")
G = {d: g for d, g in C.groupby("date")}
days = B.index[(B.index >= C.date.min()) & (B.index <= C.date.max())]
F = 3 * FEE / 100                                                     # short open, long open + close (short expires)


def side(d, x, L, K, rt, Kl=None):
    """per-share (debit mid, debit nat, exit mid, exit nat) of one calendar side, or None."""
    xs = days[days.searchsorted(x, side="right") - 1]                  # exit session: a holiday-dated expiry settles the session before
    s, l, lx = QD.get((d, x, K, rt)), QD.get((d, L, K, rt)), QD.get((xs, L, K, rt))
    if s is None or l is None or lx is None:
        return None
    S1 = B.close[xs]; intr = max(S1 - K, 0) if rt == "C" else max(K - S1, 0)
    return l["mid"] - s["mid"], l["ask"] - s["bid"], lx["mid"] - intr, lx["bid"] - intr


rows, i = [], 0
while i < len(days) - 1:
    d = days[i]; g = G.get(d)
    if g is None:
        i += 1; continue
    sh = g[g.dte.between(3, 12)]
    if not len(sh):
        i += 1; continue
    x = sh.expiration.iloc[((sh.dte - 7).abs()).argmin()]
    if x > days[-1]:                                                  # (a holiday-dated expiry used to end the whole replay here)
        break
    sx = sh[(sh.expiration == x) & (sh.bid > 0) & sh.delta.notna()]
    lg = g[g.dte.between(21, 45) & (g.expiration >= x + pd.Timedelta(days=7))]
    if not len(lg) or not len(sx):
        i += 1; continue
    lex = sorted(lg.expiration.unique(), key=lambda e: abs((e - d).days - 30)); L = lex[0]
    K = {rt: sx[sx.right == rt].pipe(lambda h: h.loc[(h.delta.abs() - .15).abs().idxmin()].strike) for rt in ("P", "C")}
    have = {rt: (d, L, K[rt], rt) in QD for rt in K}
    r = dict(d=d, x=x, miss=not all(have.values()))
    for pol in ("skip", "strike", "expiry"):
        legs = []
        for rt in ("P", "C"):
            if have[rt] or pol == "skip":
                legs.append(side(d, x, L, K[rt], rt) if have[rt] else None)
            elif pol == "strike":
                ks = set(sx[sx.right == rt].strike) & set(lg[(lg.expiration == L) & (lg.right == rt)].strike)
                k2 = min(ks, key=lambda k: abs(k - K[rt])) if ks else None
                legs.append(side(d, x, L, k2, rt) if k2 is not None else None); r[f"dk_{rt}"] = abs(k2 - K[rt]) / B.close[d] if k2 else np.nan
        if pol == "expiry":
            L2 = next((e for e in lex if all((d, e, K[rt], rt) in QD for rt in K)), None)
            legs = [side(d, x, L2, K[rt], rt) for rt in ("P", "C")] if L2 is not None else [None]
            r["dL"] = (L2 - L).days if L2 is not None else np.nan
        if all(v is not None for v in legs):
            dm, dn, xm, xn = np.sum(legs, axis=0)
            r[f"{pol}_mid"] = (xm - dm - 2 * F) / dm if dm > 0 else np.nan
            r[f"{pol}_nat"] = (xn - dn - 2 * F) / dn if dn > 0 else np.nan
    rows.append(r)
    ix = days.searchsorted(x, side="right") - 1; i = ix if ix > i else i + 1
R = pd.DataFrame(rows).set_index("d")
M = R[R.miss]; N = R[~R.miss]
txt = [f"cycles {len(R)}, short strike missing in the ~30-DTE long expiry {len(M)} ({100 * R.miss.mean():.1f}%; IS "
       f"{100 * R.miss[:'2023'].mean():.1f}%, OOS {100 * R.miss['2024':].mean():.1f}%); strike substitute found {M.strike_mid.notna().sum()}, "
       f"median move {100 * M[['dk_P', 'dk_C']].stack().median():.2f}% of S; expiry substitute found {M.expiry_mid.notna().sum()}, "
       f"median shift {M.dL.median():.0f} days", ""]
tab = ["| trades | n | q10 | q50 | q90 | win % | mean | mean ex top 5 | IS mean | OOS mean |", "|---" * 10 + "|"]
for lab, s in (("exact strikes (normal cycles), mid", N.skip_mid), ("exact strikes, natural", N.skip_nat),
               ("strike substitute (missing cycles), mid", M.strike_mid), ("strike substitute, natural", M.strike_nat),
               ("expiry substitute (missing cycles), mid", M.expiry_mid), ("expiry substitute, natural", M.expiry_nat)):
    s = s.dropna()
    if len(s) < 5:
        tab.append(f"| {lab} | {len(s)} | | | | | | | | |"); continue
    tab.append(f"| {lab} | {len(s)} | {s.quantile(.1):.3f} | {s.median():.3f} | {s.quantile(.9):.3f} | {100 * (s > 0).mean():.0f} | "
               f"{s.mean():.3f} | {s.sort_values().iloc[:-5].mean():.3f} | {s[:'2023'].mean():.3f} | {s['2024':].mean():.3f} |")
rows = []
for pol in ("strike", "expiry"):
    for fl in ("mid", "nat"):
        rows.append(split_row(f"{pol} substitute - skip, book % (3% debit), {fl}", 100 * .03 * M[f"{pol}_{fl}"].fillna(0), cluster="M"))
        rows.append(split_row(f"{pol} substitute trades, return on debit, {fl}", M[f"{pol}_{fl}"].dropna(), cluster="M"))
    rows.append(split_row(f"exact trades (normal cycles), return on debit, {'mid' if pol == 'strike' else 'nat'}",
                          N[f"skip_{'mid' if pol == 'strike' else 'nat'}"].dropna(), cluster="M"))
J = judge(rows)
body = ("\n".join(txt) + "\n## Per-trade return on debit\n\n" + "\n".join(tab) + "\n\n## Tests (missing cycles, month-clustered; BH)\n\n"
        + fmt(J) + "\n\nTails of strike substitute - skip, book % per missing cycle (mid):\n```\n"
        + tails_split(100 * .03 * M.strike_mid.fillna(0)).to_string() + "\n```\n")
pas = J[J["pass"]]
body += "\n**Verdict:** " + ("passes: " + "; ".join(pas.test) if len(pas) else "no test passes (same sign, |t|>2 both halves, q<0.10)") + ".\n"
write("ttt_52_dcal_substitution", __doc__, body)
