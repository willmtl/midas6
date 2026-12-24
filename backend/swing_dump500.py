"""Playbook up-day trades on the point-in-time top 500 (user: "try expanding to top 500 for the 4% and 3% sleeve, maybe a
5% 6% one in lower cap", 2026-12-24): swing_dump.py with pit_top(500), up day >= 3% (bucket later by the 'day' column),
2nd-dip rules only, pullback10 entry (the sleeve's). Extra columns: vr = volume / prior 50d average, phigh = close above
the prior day's high, q20 = QQQ below its 20d, top100 = in that year's top 100. Writes engine/.cache/swing_entry500.csv."""
s = open("swing_dump.py").read()
for a, b in (("top = pit_top(100)", "top = pit_top(500); t100 = pit_top(100)"),
             ('"close")', '"close", "volume")'), ('"l", "c"]', '"l", "c", "v"]'),
             ("scan(t, c0, len(c0))", "scan(t, c0, len(c0), day=.03)"),
             ("        w = why(c0, s)\n", "        if '% day' not in k:\n            continue\n        vv = b.v.astype(float)\n"
              "        X = (vv.iloc[s] / vv.iloc[s - 50:s].mean(), c0.iloc[s] > b.h.iloc[s - 1],\n"
              "             Q.asof(pd.Timestamp(d)) < Q[:pd.Timestamp(d)].iloc[-20:].mean(), t in t100.get(d.year, ()))\n"
              "        w = why(c0, s); k = k.replace(' + 4% day', ' + up day')\n"),
             ("for v, f in ENTRY.items():", "for v, f in (('pullback10', ENTRY['pullback10']),):"),
             ("rows.append((v, t, k,", "rows.append((v, t, k, *X,"), ('"rule",', '"rule", "vr", "phigh", "q20", "top100",'),
             ('str("swing_trades.csv")', 'str("engine/.cache/swing_entry500.csv")'), ('os.replace(_tmp, "swing_trades.csv")', 'os.replace(_tmp, "engine/.cache/swing_entry500.csv")')):
    assert a in s, a
    s = s.replace(a, b)
exec(s)
