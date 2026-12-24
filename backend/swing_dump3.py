"""3%-day playbook trades for the swing sleeve (user: "what if we add the 3%", 2026-12-24): swing_dump.py with the up day at
3% instead of 4%, kept only for 3%..4% days (4% days are already in swing_entry.csv) that pass the filters the 2026-12-22
scanner study found consistent: volume >= 1.3x its 50-day average, close above the prior day's high, QQQ below its 20d (NOFILT=1: none of them).
pullback10 entry only (the sleeve's). Writes engine/.cache/swing_entry3.csv."""
import os
s = open("swing_dump.py").read()
for a, b in (('"close")', '"close", "volume")'), ('"l", "c"]', '"l", "c", "v"]'),
             ("scan(t, c0, len(c0))", "scan(t, c0, len(c0), day=.03)"),
             ("        w = why(c0, s)\n", "        vv = b.v.astype(float)\n"
              "        if '% day' not in k or ret >= .04 or not (os.environ.get('NOFILT') or vv.iloc[s] >= 1.3 * vv.iloc[s - 50:s].mean() and c0.iloc[s] > b.h.iloc[s - 1]\n"
              "                and Q.asof(pd.Timestamp(d)) < Q[:pd.Timestamp(d)].iloc[-20:].mean()):\n            continue\n"
              "        w = why(c0, s); k = k.replace('4% day', '3% day')\n"),
             ("for v, f in ENTRY.items():", "for v, f in (('pullback10', ENTRY['pullback10']),):"),
             ('str("swing_trades.csv")', 'str("engine/.cache/swing_entry3.csv")'), ('os.replace(_tmp, "swing_trades.csv")', 'os.replace(_tmp, "engine/.cache/swing_entry3.csv")')):
    assert a in s, a
    s = s.replace(a, b)
exec(s.replace("engine/.cache/swing_entry3.csv", "engine/.cache/swing_entry3_nofilt.csv") if os.environ.get("NOFILT") else s)
