"""mix_macd 6/6/-20% with the stock's rolling Sortino at the signal as a filter, and hold lengths. Same metrics as mix_macd_grid."""
from mix_macd import macd_trades
from mix_macd_grid import B, fmt, row
for lab, kw in [("6/6 -20% (as is)", {})] + [(f"Sortino {n}d in [{lo}, {hi}]", dict(so=(n, lo, hi))) for n in (21, 63, 126)
                                            for lo, hi in ((-99, -2), (-99, 0), (-2, 99), (0, 99))] + [(f"hold {H}d", dict(H=H)) for H in (10, 15, 30, 42)]:
    print(f"{lab:58} {fmt(row(macd_trades(w=6, k=6, drop=-.2, **{**kw})))}")
