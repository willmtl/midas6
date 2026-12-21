"""Earnings event-risk engine: overrides normal signals around reports. Phase per spec addendum, in
trading sessions relative to the report session (session 0 = first session trading on the news:
the report date if before the open, the next session if after the close)."""
import bisect
import numpy as np
import pandas as pd
from engine import vol

MONITOR, EXPIRE_BEFORE, NO_NEW, OBSERVE, REVERSAL_ONLY, NORMAL = (
    "monitor", "expire_before", "no_new", "observe", "reversal_only", "normal")


def report_sessions(reports, sessions):
    """reports: iterable of (date, 'BeforeMarket'|'AfterMarket'|None). sessions: sorted trading dates.
    Unknown timing is treated as after the close (the more conservative choice for selling options)."""
    out = []
    for d, when in reports:
        d = pd.Timestamp(d).date()
        i = bisect.bisect_left(sessions, d)
        if i < len(sessions) and (sessions[i] > d or not (isinstance(when, str) and when.lower().startswith(("before", "bmo", "pre")))):
            i += 1 if sessions[i] == d else 0
        if i < len(sessions):
            out.append(i)
    return sorted(set(out))


class EventRisk:
    def __init__(self, sessions, report_idx, cfg, close=None):
        """sessions: sorted list of dates; report_idx: session indices (from report_sessions); cfg: config.Earnings;
        close: split-adjusted closes on `sessions` (for the historical reaction moves)."""
        self.sessions, self.idx, self.cfg = sessions, sorted(report_idx), cfg
        c = None if close is None else np.asarray(close, float)
        self.moves = {} if c is None else {i: c[i] / c[i - 1] - 1 for i in self.idx if i > 0}

    def to_next(self, i):
        return self._rel(i)[0]

    def since(self, i):
        return self._rel(i)[1]

    def spans(self, i, expiry_session):
        """An option expiring at expiry_session is open on the next report session."""
        nxt = self._rel(i)[2]
        return nxt is not None and expiry_session is not None and expiry_session >= nxt and nxt > i

    def move_stats(self, i, min_reports=4):
        """(median |move|, p90 |move|, p95 downside move) of reaction moves known at session i's close."""
        m = np.array([v for k, v in self.moves.items() if k <= i])
        if len(m) < min_reports:
            return np.nan, np.nan, np.nan
        return float(np.median(np.abs(m))), float(np.quantile(np.abs(m), 0.9)), float(np.quantile(m, 0.05))

    def shock(self, i):
        """Downside stress for event sizing: the larger of cfg.min_shock and the p95 historical downside."""
        return max(self.cfg.min_shock, -np.nan_to_num(self.move_stats(i)[2], nan=0.0))

    def _rel(self, i):
        """(sessions to next report or None, sessions since last report or None, next report index)."""
        j = bisect.bisect_left(self.idx, i)
        nxt = self.idx[j] if j < len(self.idx) else None
        prv = self.idx[j - 1] if j > 0 else None
        if nxt == i:
            prv = i
        return (nxt - i if nxt is not None else None), (i - prv if prv is not None else None), nxt

    def phase(self, i):
        c = self.cfg
        to_next, since, _ = self._rel(i)
        if since is not None and since <= c.observe_until + 1:
            return OBSERVE                       # report session and the first session after it
        if to_next is not None and to_next <= -c.no_new_from:
            return NO_NEW
        if since is not None and since <= c.reversal_until:
            return REVERSAL_ONLY
        if to_next is not None and to_next <= -c.expire_before_from:
            return EXPIRE_BEFORE
        if to_next is not None and to_next <= -c.monitor_from:
            return MONITOR
        return NORMAL

    def allows(self, i, action, expiry_session=None, allow_span=False):
        """action: 'buy_stock' | 'sell_put' | 'sell_call'. expiry_session: session index of the option's
        expiration (options are blocked if they span the next report, except in NORMAL/MONITOR where
        the report is too far to matter for the tested DTEs — still checked)."""
        p = self.phase(i)
        spans = action != "buy_stock" and self.spans(i, expiry_session)
        if p in (OBSERVE, NO_NEW):
            return False
        if p == REVERSAL_ONLY:
            return action == "buy_stock"
        return allow_span or not spans           # EXPIRE_BEFORE / MONITOR / NORMAL: never sell across a report


def implied_event_move(g, S, day, report_day, rate):
    """(straddle move, event move) from one session's chain g (both rights, bid/ask): straddle = ATM call+put
    mid / S in the first expiry trading on the report; event move = sqrt of the variance that expiry carries
    above the second one, assuming one diffusive vol across both (sigma1^2 T1 = s^2 T1 + e, same for T2)."""
    out = []
    for e in sorted(x for x in g.expiration.unique() if x >= report_day)[:2]:
        h = g[(g.expiration == e) & (g.bid > 0)]
        k = h.strike.iloc[(h.strike - S).abs().argmin()] if len(h) else None
        c, p = h[(h.strike == k) & (h.right == "C")], h[(h.strike == k) & (h.right == "P")]
        if c.empty or p.empty:
            break
        mc, mp = (c.bid.iloc[0] + c.ask.iloc[0]) / 2, (p.bid.iloc[0] + p.ask.iloc[0]) / 2
        T = (e - day).days * 86400 / vol.YEAR_SECONDS
        iv = vol.implied_vol(np.array([mp]), S, np.array([k]), np.array([T]), "P", rate)[0]
        out.append(((mc + mp) / S, iv, T))
    if not out:
        return np.nan, np.nan
    if len(out) < 2 or out[1][2] <= out[0][2]:
        return out[0][0], np.nan
    (_, v1, t1), (_, v2, t2) = out
    ev = (v1 ** 2 - v2 ** 2) * t1 * t2 / (t2 - t1)
    return out[0][0], np.nan if np.isnan(ev) else float(np.sqrt(ev)) if ev > 0 else 0.0   # NaN: an IV failed, unknown not zero
