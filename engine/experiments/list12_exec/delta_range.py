"""List 12 #10: pick the wheel put by a delta range (delta at the bid and at the ask) instead of the delta at the mid.
Live wheel: expiry closest to 7 DTE, put nearest 0.20 |delta| among spreads <= 10% of mid, sold at 15:50, held to expiry.
Range pick: the put whose [|delta| at bid, |delta| at ask] range contains 0.20, else whose nearer end is closest; ties to the
narrower range. Each pick sold at the mid and at the bid, settled on the raw close at expiry, per share and per $100 strike."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, pandas as pd
from _l12 import chain1550, settle_px, split, OUT

c = chain1550()
px = settle_px()
p = c[(c.right == "P") & (c.bid > 0) & (c.ask > c.bid) & ((c.ask - c.bid) <= 0.10 * c.mid) & c.d_mid.notna() & c.d_bid.notna() & c.d_ask.notna() & (c.strike <= c.S)].copy()  # OTM, IV at both sides
p["dte"] = (p.expiration - p.date).dt.days
p = p[p.dte.between(3, 12)]
p["dd"] = (p.dte - 7).abs()
p = p[p.dd == p.groupby("date").dd.transform("min")]
lo, hi = p.d_bid.abs(), p.d_ask.abs()                                        # |delta| rises with the price for puts
p["lo"], p["hi"] = np.minimum(lo, hi), np.maximum(lo, hi)
p["e_mid"] = (p.d_mid.abs() - 0.20).abs()
p["e_rng"] = np.where((p.lo <= 0.20) & (p.hi >= 0.20), 0, np.minimum((p.lo - 0.20).abs(), (p.hi - 0.20).abs())) + 1e-3 * (p.hi - p.lo)
mid_pk = p.loc[p.groupby("date").e_mid.idxmin()].set_index("date")
rng_pk = p.loc[p.groupby("date").e_rng.idxmin()].set_index("date")


def pnl(k):
    k = k.copy()
    k["Sx"] = k.expiration.map(px)
    k = k[k.Sx.notna()]
    intr = np.maximum(k.strike - k.Sx, 0)
    k["pnl_mid"] = (k.mid - intr) / k.strike * 100                         # per $100 of strike (collateral)
    k["pnl_bid"] = (k.bid - intr) / k.strike * 100
    k["width"] = (k.hi - k.lo)
    return k


m, r = pnl(mid_pk), pnl(rng_pk)
j = m.join(r, rsuffix="_r", how="inner")
diff = j[j.strike != j.strike_r]
out = [__doc__, f"days {len(j)}, picks differ on {len(diff)} ({100 * len(diff) / len(j):.1f}%)",
       f"median |delta| range width of the mid pick: {m.width.median():.3f} (q90 {m.width.quantile(.9):.3f})",
       f"strike gap when they differ: median {(diff.strike_r - diff.strike).median():+.2f}, "
       f"range pick further OTM on {100 * (diff.strike_r < diff.strike).mean():.0f}%"]
if len(diff):
    diff = diff.assign(d_mid_pnl=diff.pnl_mid_r - diff.pnl_mid, d_bid_pnl=diff.pnl_bid_r - diff.pnl_bid,
                       date=diff.index)
    out += ["\nrange pick minus mid pick, days they differ, per $100 strike (sold at mid):", split(diff, "d_mid_pnl").to_string(float_format=lambda v: f"{v:.4f}"),
            "\nsame, sold at the bid:", split(diff, "d_bid_pnl").to_string(float_format=lambda v: f"{v:.4f}")]
for nm, k in (("mid pick", m), ("range pick", r)):
    out += [f"\n{nm}, all days, pnl per $100 strike at mid:", split(k.assign(date=k.index), "pnl_mid").to_string(float_format=lambda v: f"{v:.4f}"),
            f"{nm} realized |delta| at mid: median {k.d_mid.abs().median():.3f}"]
txt = "\n".join(out); print(txt)
open(f"{OUT}/delta_range.txt", "w").write(txt)
