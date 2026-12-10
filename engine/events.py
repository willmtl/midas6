"""Earnings event-risk engine: overrides normal signals around reports. Phase per spec addendum, in
trading sessions relative to the report session (session 0 = first session trading on the news:
the report date if before the open, the next session if after the close)."""
import bisect
import pandas as pd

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
    def __init__(self, sessions, report_idx, cfg):
        """sessions: sorted list of dates; report_idx: session indices (from report_sessions); cfg: config.Earnings."""
        self.sessions, self.idx, self.cfg = sessions, sorted(report_idx), cfg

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

    def allows(self, i, action, expiry_session=None):
        """action: 'buy_stock' | 'sell_put' | 'sell_call'. expiry_session: session index of the option's
        expiration (options are blocked if they span the next report, except in NORMAL/MONITOR where
        the report is too far to matter for the tested DTEs — still checked)."""
        p = self.phase(i)
        _, _, nxt = self._rel(i)
        spans = (action != "buy_stock" and nxt is not None and expiry_session is not None
                 and expiry_session >= nxt and nxt > i)
        if p in (OBSERVE, NO_NEW):
            return False
        if p == REVERSAL_ONLY:
            return action == "buy_stock"
        return not spans                         # EXPIRE_BEFORE / MONITOR / NORMAL: never sell across a report
