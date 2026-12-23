"""Fed-official hawkish / dovish remarks (e.g. Musalem 2026-12-14 "a few more rate increases") and the QQQ reaction.
Source: every Polygon news headline (no ticker filter, ~6k/week), cached per month; a headline counts when it names a
Fed official AND a policy-direction word. One event per (official, day). Event day = first session whose close is
after publication. Reaction = QQQ close-to-close on that day, +5d drift, and for in-session headlines the 5-minute
move from publication to +60 min / to the close. Baseline = same windows on all days in the sample.
Run: deck-stack exec backend -- python -m engine.experiments.fed_speak [START]"""
import re, sys
import numpy as np, pandas as pd
from engine.data import _cached, _polygon, bars, bars_5m

START = sys.argv[1] if len(sys.argv) > 1 else "2021-06"
OFFICIALS = (r"Powell|Jefferson|Barr|Bowman|Cook|Kugler|Waller|Miran|Brainard|Clarida|Quarles|Williams|Musalem|Bullard|"
             r"Mester|Hammack|Kashkari|Logan|Daly|George|Schmid|Bostic|Barkin|Evans|Goolsbee|Harker|Paulson|Collins|"
             r"Rosengren|Kaplan|Fed's|Fed (?:Chair|Governor|President|Vice|official)")
# shortcut: surnames like Cook/George/Williams/Collins also hit companies; the policy word + "Fed" requirement filters most
HAWK = r"rate (?:hike|increase|rise)s?|hike|raise rates|tighten|hawkish|higher for longer|more work|restrictive|not done|50 ?(?:bp|basis)"
DOVE = r"rate cuts?|\bcut\b|cutting|dovish|\bpause\b|patient|\bease\b|easing|done hiking|end of (?:rate )?hikes|slow(?:ing)? (?:the )?(?:pace|hikes)"


def month_news(m):
    a = pd.Period(m, "M")
    return _cached(f"news_all_{m}", lambda: pd.DataFrame(
        [{"t": r["published_utc"], "title": r["title"], "pub": r.get("publisher", {}).get("name")}
         for r in _polygon("/v2/reference/news", limit=1000, order="asc", sort="published_utc",
                           **{"published_utc.gte": str(a.start_time.date()),
                              "published_utc.lt": str((a + 1).start_time.date())})]),
        final=a < pd.Timestamp.now(tz="America/New_York").tz_localize(None).to_period("M"))   # never cache the current partial month


def events():
    months = pd.period_range(START, pd.Timestamp.today(), freq="M").astype(str)
    df = pd.concat([month_news(m) for m in months], ignore_index=True).drop_duplicates("title")
    fed = df[df.title.str.contains(OFFICIALS) & df.title.str.contains(r"\bFed\b|Fed's|Federal Reserve|FOMC")]
    hawk, dove = fed.title.str.contains(HAWK, case=False), fed.title.str.contains(DOVE, case=False)
    fed = fed.assign(side=np.select([hawk & ~dove, dove & ~hawk], ["hawk", "dove"], ""))
    fed = fed[fed.side != ""].copy()
    fed["ts"] = pd.to_datetime(fed.t, utc=True).dt.tz_convert("America/New_York")
    fed["who"] = fed.title.str.extract(f"({OFFICIALS})", expand=False)
    return fed


def main():
    ev = events()
    q = bars("QQQ", "2021-01-01")
    px = q["adj_close"] if "adj_close" in q else q["close"]
    r1, r5 = px.pct_change(), px.shift(-5) / px - 1
    days = px.index
    # event day: first session whose 16:00 close is after publication (headlines after the last bar have none -> dropped)
    pos = [days.searchsorted(ts.tz_localize(None).normalize(), "right" if ts.hour >= 16 else "left") for ts in ev.ts]
    ev = ev[np.array(pos) < len(days)].copy()
    ev["day"] = days[[p for p in pos if p < len(days)]]
    ev = ev.drop_duplicates(["who", "day", "side"]).sort_values("ts")
    ev["r1"], ev["r5"] = r1.reindex(ev.day).values, r5.reindex(ev.day).values
    intra = []
    for _, e in ev.iterrows():
        t = e.ts.tz_localize(None)
        if not (pd.Timestamp("09:35").time() <= t.time() < pd.Timestamp("15:00").time()):
            intra.append((np.nan, np.nan)); continue
        b = bars_5m("QQQ", str(t.date()))
        if b.empty:
            intra.append((np.nan, np.nan)); continue
        b = b["close"]
        b.index = b.index.tz_localize(None) if b.index.tz is not None else b.index
        # index = bar START: a bar is closed (its close known) at start + 5 min
        p0 = b[b.index <= t - pd.Timedelta(minutes=5)].iloc[-1]
        intra.append((b[b.index <= t + pd.Timedelta(minutes=55)].iloc[-1] / p0 - 1, b.iloc[-1] / p0 - 1))
    ev["i60"], ev["i_close"] = zip(*intra)
    base = pd.DataFrame({"r1": r1, "r5": r5}).loc[ev.day.min():]
    pd.set_option("display.width", 200, "display.max_colwidth", 110, "display.max_rows", 400)
    print(f"{len(ev)} events {ev.day.min().date()}..{ev.day.max().date()}\n")
    print(ev[["ts", "side", "r1", "i60", "i_close", "title"]].assign(ts=ev.ts.dt.strftime("%Y-%m-%d %H:%M"))
          .to_string(index=False, float_format=lambda x: f"{x:+.2%}"))

    def row(name, s):
        s = s.dropna()
        return {"group": name, "n": len(s), "mean": s.mean(), "median": s.median(), "hit<0": (s < 0).mean(),
                "t": s.mean() / s.std() * np.sqrt(len(s)) if len(s) > 1 else np.nan}
    named = ~ev.who.str.startswith("Fed")
    print("\nnamed officials:\n" + ev[named][["ts", "side", "r1", "r5", "title"]].assign(ts=ev.ts.dt.strftime("%Y-%m-%d %H:%M"))
          .to_string(index=False, float_format=lambda x: f"{x:+.2%}"))
    out = []
    for col in ["r1", "r5", "i60", "i_close"]:
        for side in ["hawk", "dove"]:
            out.append({"win": col, **row(side, ev.loc[ev.side == side, col])})
            # named official speaking (drops generic "Fed's rate hike" commentary pieces)
            out.append({"win": col, **row(side + " named", ev.loc[(ev.side == side) & named, col])})
        if col in base:
            out.append({"win": col, **row("all days", base[col])})
    print("\n" + pd.DataFrame(out).to_string(index=False, float_format=lambda x: f"{x:+.4f}"))
    # 30/60/90 calendar days ~ 21/42/63 sessions; windows overlap, so also keep only events >= window apart
    long = []
    for n in (21, 42, 63):
        fwd = px.shift(-n) / px - 1
        b = fwd.loc[ev.day.min():].dropna()
        for side in ["hawk", "dove"]:
            for sub, m in (("all", ev.side == side), ("named", (ev.side == side) & named)):
                d = ev[m].drop_duplicates("day")
                sel, last = [], None
                for i, day in zip(d.index, d.day):
                    if last is None or days.get_loc(day) - days.get_loc(last) >= n:
                        sel.append(i); last = day
                for name, idx in ((sub, d.index), (sub + " non-overlap", sel)):
                    x = fwd.reindex(ev.loc[idx, "day"]).dropna()
                    long.append({"days": n, "group": f"{side} {name}", "n": len(x), "mean": x.mean(), "base": b.mean(),
                                 "excess": x.mean() - b.mean(), "hit>base": (x > b.mean()).mean(),
                                 "t": (x.mean() - b.mean()) / x.std() * np.sqrt(len(x)) if len(x) > 1 else np.nan})
    print("\n" + pd.DataFrame(long).to_string(index=False, float_format=lambda x: f"{x:+.4f}"))
    # hawk minus all-days mean, Welch t
    for col in ["r1", "r5"]:
        h, b = ev.loc[ev.side == "hawk", col].dropna(), base[col].dropna()
        print(f"hawk-minus-base {col}: {h.mean() - b.mean():+.4%}  t={(h.mean() - b.mean()) / np.sqrt(h.var() / len(h) + b.var() / len(b)):+.2f}")


if __name__ == "__main__":
    main()
