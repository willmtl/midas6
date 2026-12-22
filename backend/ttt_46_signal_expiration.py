"""Item 46, signal expiration. Timestamped signals available locally: the swing-dip study's trade list
(engine/.cache/swing_entry.csv, entry 'k0' = the study's first executable entry close d_in, exit close d_out; rules
'2nd dip < 35/30 + 4% day' and 'RSI first < 25', 2017-2026, top-500 names). Replay each trade entering 0, 1, 3, 5 and 10
sessions later. Primary: exit fixed at the original d_out (a signal whose delay reaches d_out expires, counted). Variant:
constant holding period (original length, shifted). Return in excess of the EW live universe, 10 bp round trip. Paired
difference vs delay 0, monthly clustered by original entry month; IS = entries 2020-2023, OOS 2024+ (2017-19 shown too)."""
import numpy as np, pandas as pd, ttt_common as C

P = C.panel()
T = pd.read_csv("/app/engine/.cache/swing_entry.csv", parse_dates=["d_in", "d_out"])
T = T[T.entry == "k0"].copy()
cf = P["cf"]; miss = sorted(set(T.t) - set(cf.columns))
if miss:
    cf = cf.join(C.closes(miss).reindex(cf.index).ffill())
idx = cf.index; A = cf.values; E = P["ewi"].reindex(idx).values; col = {t: k for k, t in enumerate(cf.columns)}
T["i0"] = idx.searchsorted(T.d_in.values); T["i1"] = idx.searchsorted(T.d_out.values)
T = T[(T.i1 < len(idx)) & (T.i1 > T.i0)].copy()
ci = T.t.map(col).values
out = {}
for k in (0, 1, 3, 5, 10):
    a = T.i0.values + k
    for mode in ("fixed exit", "const hold"):
        b = T.i1.values if mode == "fixed exit" else T.i1.values + k
        ok = (a < b) & (b < len(idx))
        r = np.full(len(T), np.nan)
        r[ok] = 100 * (A[b[ok], ci[ok]] / A[a[ok], ci[ok]] - 1 - (E[b[ok]] / E[a[ok]] - 1)) - .10
        out[(mode, k)] = r; out[(mode, k, "exp")] = a >= b    # expired = delay reached the exit (not: exit past the data end)
T = T.assign(d=T.d_in)
rows, summ = [], []
for mode in ("fixed exit", "const hold"):
    for k in (0, 1, 3, 5, 10):
        T[f"x_{k}"] = out[(mode, k)]; T[f"e_{k}"] = out[(mode, k, "exp")]
        sub = T.dropna(subset=[f"x_{k}"])
        for lab, (a, b) in {"2017-19": ("2017-01-01", "2019-12-31"), "IS": C.IS, "OOS": C.OOS}.items():
            s = sub[(sub.d >= a) & (sub.d <= b)][f"x_{k}"]
            summ.append(dict(mode=mode, delay=k, period=lab, n=len(s), expired=int(T[(T.d >= a) & (T.d <= b)][f"e_{k}"].sum()),
                             mean=s.mean(), median=s.median(), win=(s > 0).mean() * 100, p5=s.quantile(.05), p95=s.quantile(.95),
                             t=C.tstat(s.groupby(sub[(sub.d >= a) & (sub.d <= b)].d.dt.to_period("M")).mean())))
    for k in (1, 3, 5, 10):
        T["dd"] = T[f"x_{k}"] - T["x_0"]
        p = C.halves(T.dropna(subset=["dd"]), "dd")
        rows.append(dict(item=46, test=f"{mode}: delay {k} - delay 0", d_is=p["is"][0], t_is=p["is"][1], d_oos=p["oos"][0], t_oos=p["oos"][1],
                         d_all=p["all"][0], t_all=p["all"][1], nA=p["all"][2], nB=np.nan))
R = C.judge(rows)
S = pd.DataFrame(summ).round(2)
body = (f"Trades: {len(T)} ({T.rule.value_counts().to_dict()}).\n\n## Paired tests (excess %, per trade, monthly-clustered)\n\n```\n" + R.round(3).to_string() +
        "\n```\n\n## Excess per trade by delay (net 10 bp; t = monthly-clustered level)\n\n```\n" + S.to_string() + "\n```\n")
C.write("ttt_46_signal_expiration", __doc__, body)
