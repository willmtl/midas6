"""Event-driven daily backtester on real ThetaData closing bid/ask chains.

Timing (no look-ahead): every decision uses data up to session i's close; orders execute at session
i+1's closing quote (stock at the raw close, options at the bid when selling / ask when buying).
Expiries settle at the expiration session's raw close. Interest accrues on all cash at the 3-month
T-bill rate; dividends are paid on ex-date to shares held at the prior close; ITM short calls are
assigned early the session before an ex-date when their extrinsic value is below the dividend; open
options are bought back the session before a split (rare: AAPL/NVDA/GOOGL/AMZN 2020-24)."""
import bisect
import datetime as dt
import dataclasses
import math
import os
import numpy as np
import pandas as pd
from engine import data, indicators as ind, vol
from engine.config import Config, SECTOR, FIRST
from engine.events import EventRisk, report_sessions
from engine.portfolio import Portfolio, MULT

IV_MODEL = os.environ.get("IV_MODEL", "bs")   # 'tree': IBKR-style 100-step American binomial with dividends


# ---------------------------------------------------------------- market data per ticker

# OCC-adjusted series in the cached chains: from this day every strike listed before it reappears shifted (QQQ 400 -> 399.78),
# next to newly listed standard strikes. Keyed by original strike: marks a contract held across the change, never picked anew.
STRIKE_ADJ = {"QQQ": (pd.Timestamp("2023-12-27"), -0.22)}


def split_adjusted(tk, ch):
    """(standard rows, adjusted rows re-keyed to their original strike) of a chain frame."""
    if tk not in STRIKE_ADJ or ch.empty:
        return ch, ch.iloc[:0]
    d0, off = STRIKE_ADJ[tk]
    k0 = (ch.strike - off).round(2)                                # the strike as originally listed
    grid = lambda k: (k * 2).round(6) % 1 == 0                     # standard strikes sit on the $0.50 grid
    a = (ch.date >= d0) & ~grid(ch.strike) & grid(k0)
    return ch[~a], ch[a].assign(strike=k0[a])


def _on_session(index, day):
    """A corporate-action date that is not one of the bars' sessions (holiday/weekend-dated record, missing bar)
    takes effect on the next session; dates outside the bars' span are kept as they are."""
    day = pd.Timestamp(day)
    if len(index) == 0 or day in index or day < index[0] or day > index[-1]:
        return day
    return index[index.searchsorted(day)]


class Ticker:
    def __init__(self, tk, spy_adj, cfg, years):
        self.tk = tk
        b = data.bars(tk)[FIRST.get(tk):]
        self.bars = b
        self.close = b["close"]
        a = b["adj_close"]
        r = ind.rsi(a, cfg.stock.rsi_len)
        self.ind = ind.independent(a, spy_adj, cfg.stock).assign(
            rsi=r, rsi_sig=ind.ema(r, cfg.stock.rsi_signal_ema), ema50=ind.ema(a, 50), ema200=ind.ema(a, 200), adj=a,
            wha=ind.weighted_ha(b["adj_open"], b["adj_high"], b["adj_low"], a, cfg.stock.ha_len),
            wha_w=ind.weekly_ha(b["adj_open"], b["adj_high"], b["adj_low"], a, cfg.stock.ha_weekly_len)
        ).join(ind.weekly(a, spy_adj, cfg.stock))
        dv = data.dividends(tk)
        self.divs = {}   # ex-date -> total cash; a regular + special paid on one ex-date are both owed
        for d, x in zip(dv["ex_dividend_date"], dv["cash_amount"]):
            d = _on_session(b.index, d)
            self.divs[d] = self.divs.get(d, 0.0) + float(x)
        sp = data.splits(tk)
        self.splits = {_on_session(b.index, d): f_to / f_from for d, f_from, f_to in   # a repeated record is one split
                       zip(sp["execution_date"], sp["split_from"], sp["split_to"])}
        sessions = list(b.index)
        self.events = None
        if tk not in ("SPY", "QQQ"):
            e = data.earnings(tk)
            self.events = EventRisk(sessions, report_sessions(zip(e["report_date"], e["when"]),
                                                              [s.date() for s in sessions]), cfg.earnings, a)
        self.sidx = {d: i for i, d in enumerate(sessions)}
        ch = pd.concat([data.chain_eod(tk, y) for y in years], ignore_index=True)  # QUOTE=15:50: chain_at NBBO
        ch = ch[(ch.bid >= 0) & (ch.ask > 0) & (ch.ask >= ch.bid)]
        ch, adj = split_adjusted(tk, ch)
        self.adj = {d: g.reset_index(drop=True) for d, g in adj.groupby("date")}
        self.chain = {d: g.reset_index(drop=True) for d, g in ch.groupby("date")}
        self.bt = None
        self._surf = {}

    @property
    def iv_z(self):                      # lazy: built on first use, it was ~97% of a Backtest's start-up (book/wheel never read it)
        if "_iv_z" not in self.__dict__:
            self._iv_z = self.bt._daily_iv_z(self) if self.bt else None
        return self._iv_z

    def quote(self, day, right, strike, exp):
        g = self.chain.get(day)
        if g is None and day not in self.adj:   # 2023-12-27/28: every QQQ row is adjusted, no standard chain that day
            return None
        m = None if g is None else g[(g.right == right) & (g.strike == strike) & (g.expiration == exp)]
        if (m is None or m.empty) and day in self.adj:   # held across an OCC strike adjustment: its series now trades as the adjusted one
            a = self.adj[day]
            m = a[(a.right == right) & (a.strike == strike) & (a.expiration == exp)]
        if m.empty:
            return None
        bid, ask = float(m.bid.iloc[0]), float(m.ask.iloc[0])
        return (bid, ask) if 0 <= bid <= ask and 0 < ask < math.inf else None

    def surface(self, day, right, rate):
        """Day's chain for one right with mid IV, delta, DTE (calendar) added (memoized: variants share it)."""
        k = (day, right)
        if k not in self._surf:
            self._surf[k] = self._surface(day, right, rate)
        return self._surf[k]

    def _surface(self, day, right, rate):
        g = self.chain.get(day)
        S = self.close.get(day)
        if os.environ.get("QUOTE") and g is not None and S is not None:   # no close: not a session of this ticker (before FIRST)
            b = data.bars_5m(self.tk, f"{day:%Y-%m-%d}")
            h, m = map(int, os.environ["QUOTE"].split(":"))
            b = b[b.index.time < dt.time(h, m)]
            S = float(b.close.iloc[-1]) if len(b) else None  # last 5-min bar closing at QUOTE
        if g is None or S is None:
            return None
        g = g[g.right == right].copy()
        if g.empty:
            return None
        T = ((g.expiration + pd.Timedelta(hours=16)) - (day + pd.Timedelta(hours=16))).dt.total_seconds() / vol.YEAR_SECONDS
        g["T"], g["dte"] = T.to_numpy(), (g.expiration - day).dt.days
        g = g[(g["T"] > 0) & (g.bid > 0) & (g.bid <= g.ask) & np.isfinite(g.ask)]
        mid = (g.bid + g.ask) / 2
        g["iv"] = vol.implied_vol(mid, S, g.strike, g["T"], right, rate)
        g["delta"] = vol.bs_delta(S, g.strike, g["T"], g["iv"].fillna(0.3), right, rate)
        if IV_MODEL == "tree":   # shortcut: tree only up to 60 DTE (speed), BS beyond; no strategy here sells longer
            m = (g.dte <= 60).to_numpy()
            divs = [((x - day).days / 365, c) for x, c in self.divs.items() if day < x <= day + pd.Timedelta(days=60)]
            iv, dl = vol.tree_iv_delta(mid[m], S, g.strike[m], g["T"][m], right, rate, divs)
            g.loc[m, "iv"], g.loc[m, "delta"] = iv, dl
        g["spot"] = S
        return g.dropna(subset=["iv"])


def pick(surf, target_delta, dte, delta_range, costs, mode="delta", pct=None, support=None):
    """Contract nearest the target delta (or strike nearest spot*(1 -/+ pct) in 'pct' mode, pct expected
    moves in 'em' mode; 'safe' = delta with the strike >= pct below spot and below `support` when possible) in the
    expiration closest to `dte` calendar days. Liquidity: spread <= max(abs, pct of mid)."""
    if surf is None or surf.empty:
        return None
    exps = surf.dte.unique()
    best = exps[np.argmin(np.abs(exps - dte))]
    if abs(best - dte) > max(3, 0.5 * dte):
        return None
    g = surf[surf.dte == best]
    mid = (g.bid + g.ask) / 2
    valid = (g.bid > 0) & (g.ask >= g.bid) & np.isfinite(g.ask)
    g = g[valid & ((g.ask - g.bid) <= costs.max_spread_pct * mid + 0.05)]
    if g.empty:
        return None
    if mode in ("pct", "em"):                     # em: pct = expected-move SDs, from the ATM IV (spec §13)
        S, sign = g.spot.iloc[0], (-1 if g.right.iloc[0] == "P" else 1)
        if mode == "em":
            atm = g.iloc[(g.strike - S).abs().argmin()]
            pct = pct * vol.expected_move(atm.iv, atm["T"])
        row = g.iloc[(g.strike - S * (1 + sign * pct)).abs().argmin()]
    else:
        ad = g.delta.abs()
        g = g[(ad >= delta_range[0]) & (ad <= delta_range[1])]
        if mode == "safe":
            g = g[g.strike <= g.spot * (1 - pct)]
            if support is not None and (g.strike <= support).any():
                g = g[g.strike <= support]
        if g.empty:
            return None
        row = g.iloc[(g.delta.abs() - target_delta).abs().argmin()]
    return row


# ---------------------------------------------------------------- policy (variants A..J are flag sets)

@dataclasses.dataclass(frozen=True)
class Policy:
    name: str
    hold: str = None              # 'spy' | 'universe': buy-and-hold benchmarks
    stock_entry: bool = False     # buy shares on bullish reversals
    stock_exit: str = "fixed"     # 'fixed' (cfg.hold_days) | 'dynamic' | None (hold, wheel-managed)
    puts: bool = False
    calls: str = None             # 'always' | 'weak' (only when momentum weakens)
    regime_gate: bool = False
    momentum_gate: bool = False
    iv_gate: float = None         # daily IV z-score threshold for selling
    strike_mode: str = "delta"    # 'delta' | 'pct' | 'em' | 'dynamic'
    pct_otm: float = 0.05         # 'pct': fraction OTM; 'em': expected-move SDs OTM
    earnings: bool = False        # addendum phases
    earn_mode: str = None         # Module 27: 'block' | 'exit' | 'half' | 'budget' | 'after' | 'puts' | 'span'
                                  # (see EARN_MODES)
    profit_take: float = None
    dd_overlay: bool = False
    dte: int = 30
    put_delta: float = 0.25
    call_delta: float = 0.20
    caps: bool = True             # spec §17 name/sector caps
    regime_table: bool = False    # REGIME_TABLE: per-regime put delta/distance/support, DTE, take-profit, exposure
    rank_n: int = None            # new entries only in each strategy's own top-n of the day (see _rank)
    manage: bool = False          # open-position management: protect calls in reversals, dodge breaking-down
                                  # assignments, re-sell a call right after its profit-take, calls above cost basis
    inflation: bool = False       # trend regime lowered one step while CPI YoY > 3% and rising (inflation_overlay)
    sleeve: str = None            # park free cash (beyond put collateral and a buffer) in this ETF instead of T-bills
    sleeve_cap: bool = False      # sleeve + active exposure held within the regime's max exposure (T-bills beyond)
    put_iv: float = None          # puts' own IV z threshold (iv_gate otherwise)
    put_rv: float = None          # sell puts only when SPY 20-session realized vol (annualized) is at least this
    call_dd: bool = False         # sell calls only while the name's DD Independent score is positive
    ha_weekly: bool = False       # reversals and puts need a rising weekly Heikin Ashi; a falling one allows calls
    sell_open: tuple = ()         # SPY regimes (at the signal close) whose stock sells fill at the next open, not close


VARIANTS = {
    "A": Policy("A buy-hold SPY", hold="spy", caps=False),
    "B": Policy("B buy-hold universe", hold="universe", caps=False),
    "C": Policy("C reversal, hold 30d", stock_entry=True, regime_gate=True),
    "D": Policy("D reversal, dynamic exit", stock_entry=True, stock_exit="dynamic", regime_gate=True),
    "E": Policy("E wheel", puts=True, calls="always", stock_exit=None),
    "F": Policy("F wheel+regime", puts=True, calls="always", stock_exit=None, regime_gate=True),
    "G": Policy("G wheel+regime+momentum", puts=True, calls="always", stock_exit=None, regime_gate=True,
                momentum_gate=True, earnings=True),
    "H": Policy("H G+daily IV z", puts=True, calls="always", stock_exit=None, regime_gate=True,
                momentum_gate=True, earnings=True, iv_gate=1.5),
    "I": Policy("I H+dynamic strike", puts=True, calls="always", stock_exit=None, regime_gate=True,
                momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic"),
    "J": Policy("J full adaptive", stock_entry=True, stock_exit="dynamic", puts=True, calls="weak",
                regime_gate=True, momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                profit_take=0.75, dd_overlay=True),
    "K": Policy("K J+strategy rankings", stock_entry=True, stock_exit="dynamic", puts=True, calls="weak",
                regime_gate=True, momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                profit_take=0.75, dd_overlay=True, rank_n=10),
    "L": Policy("L K+regime table", stock_entry=True, stock_exit="dynamic", puts=True, calls="weak",
                regime_gate=True, momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                profit_take=0.75, dd_overlay=True, rank_n=10, regime_table=True),
    "M": Policy("M L+position management", stock_entry=True, stock_exit="dynamic", puts=True, calls="weak",
                regime_gate=True, momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                profit_take=0.75, dd_overlay=True, rank_n=10, regime_table=True, manage=True),
    "N": Policy("N L+SPY cash sleeve", stock_entry=True, stock_exit="dynamic", puts=True, calls="weak",
                regime_gate=True, momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                profit_take=0.75, dd_overlay=True, rank_n=10, regime_table=True, sleeve="SPY"),
    "P": Policy("P L+inflation overlay", stock_entry=True, stock_exit="dynamic", puts=True, calls="weak",
                regime_gate=True, momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                profit_take=0.75, dd_overlay=True, rank_n=10, regime_table=True, inflation=True),
    "Q": Policy("Q N+inflation overlay", stock_entry=True, stock_exit="dynamic", puts=True, calls="weak",
                regime_gate=True, momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                profit_take=0.75, dd_overlay=True, rank_n=10, regime_table=True, sleeve="SPY", inflation=True),
    "O": Policy("O M+SPY cash sleeve", stock_entry=True, stock_exit="dynamic", puts=True, calls="weak",
                regime_gate=True, momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                profit_take=0.75, dd_overlay=True, rank_n=10, regime_table=True, manage=True, sleeve="SPY"),
    "R": Policy("R N without calls", stock_entry=True, stock_exit="dynamic", puts=True,
                regime_gate=True, momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                profit_take=0.75, dd_overlay=True, rank_n=10, regime_table=True, sleeve="SPY"),
    "S": Policy("S N without rankings", stock_entry=True, stock_exit="dynamic", puts=True, calls="weak",
                regime_gate=True, momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                profit_take=0.75, dd_overlay=True, regime_table=True, sleeve="SPY"),
    "T": Policy("T N+regime-capped sleeve", stock_entry=True, stock_exit="dynamic", puts=True, calls="weak",
                regime_gate=True, momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                profit_take=0.75, dd_overlay=True, rank_n=10, regime_table=True, sleeve="SPY", sleeve_cap=True),
    "U": Policy("U N+weekly Heikin Ashi", stock_entry=True, stock_exit="dynamic", puts=True, calls="weak",
                regime_gate=True, momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                profit_take=0.75, dd_overlay=True, rank_n=10, regime_table=True, sleeve="SPY", ha_weekly=True),
    "V": Policy("V N+puts only when SPY RV >= 15%", stock_entry=True, stock_exit="dynamic", puts=True, calls="weak",
                regime_gate=True, momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                profit_take=0.75, dd_overlay=True, rank_n=10, regime_table=True, sleeve="SPY", put_rv=0.15),
    "W": Policy("W N+calls only on DD score > 0", stock_entry=True, stock_exit="dynamic", puts=True, calls="weak",
                regime_gate=True, momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                profit_take=0.75, dd_overlay=True, rank_n=10, regime_table=True, sleeve="SPY", call_dd=True),
    "X": Policy("X T+puts only when SPY RV >= 15%", stock_entry=True, stock_exit="dynamic", puts=True, calls="weak",
                regime_gate=True, momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                profit_take=0.75, dd_overlay=True, rank_n=10, regime_table=True, sleeve="SPY", sleeve_cap=True,
                put_rv=0.15),
    "Y": Policy("Y N+stock sells at the next open", stock_entry=True, stock_exit="dynamic", puts=True, calls="weak",
                regime_gate=True, momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                profit_take=0.75, dd_overlay=True, rank_n=10, regime_table=True, sleeve="SPY", sell_open=ind.REGIMES),
    "Z": Policy("Z N+stock sells at the next open except in bear", stock_entry=True, stock_exit="dynamic", puts=True,
                calls="weak", regime_gate=True, momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                profit_take=0.75, dd_overlay=True, rank_n=10, regime_table=True, sleeve="SPY",
                sell_open=("strong_bull", "bull", "sideways", "strong_bear")),     # bear nights: -29 bp/session
    "AA": Policy("AA T without calls", stock_entry=True, stock_exit="dynamic", puts=True,
                 regime_gate=True, momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                 profit_take=0.75, dd_overlay=True, rank_n=10, regime_table=True, sleeve="SPY", sleeve_cap=True),
    "AB": Policy("AB AA+puts at IV z > 0", stock_entry=True, stock_exit="dynamic", puts=True, put_iv=0.0,
                 regime_gate=True, momentum_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                 profit_take=0.75, dd_overlay=True, rank_n=10, regime_table=True, sleeve="SPY", sleeve_cap=True),
    "AC": Policy("AC AA+puts without the momentum gate", stock_entry=True, stock_exit="dynamic", puts=True,
                 regime_gate=True, earnings=True, iv_gate=1.5, strike_mode="dynamic",
                 profit_take=0.75, dd_overlay=True, rank_n=10, regime_table=True, sleeve="SPY", sleeve_cap=True),
    "AD": Policy("AD AA+puts across reports, event budget", stock_entry=True, stock_exit="dynamic", puts=True,
                 regime_gate=True, momentum_gate=True, earnings=True, earn_mode="puts", iv_gate=1.5,
                 strike_mode="dynamic", profit_take=0.75, dd_overlay=True, rank_n=10, regime_table=True, sleeve="SPY",
                 sleeve_cap=True),
    "AE": Policy("AE AA+puts across reports, normal size", stock_entry=True, stock_exit="dynamic", puts=True,
                 regime_gate=True, momentum_gate=True, earnings=True, earn_mode="span", iv_gate=1.5,
                 strike_mode="dynamic", profit_take=0.75, dd_overlay=True, rank_n=10, regime_table=True, sleeve="SPY",
                 sleeve_cap=True),
}
SLEEVE = "sleeve"                 # Portfolio.shares key of the cash sleeve (kept apart from a traded SPY position)

# Module 27 earnings handling (experiments run on top of a base policy):
#   block  = no option open across a report;  exit = also sell stock and buy back options the session before;
#   half   = block + sell 50% of the stock before;  budget = options may span, size so the stressed loss is
#   <= event_budget per report and combined_budget overall (stock trimmed before);  after = block + new
#   positions only 1-3 sessions after a report;  puts = only puts may span, sized to the budget like `budget`,
#   stock untouched;  span = puts may span at normal size (the phases still apply when `earnings` is set).
EARN_MODES = ("block", "exit", "half", "budget", "after", "puts", "span")


def _within(distance, limit):
    return distance is not None and 0 <= distance <= limit


def stress(P, tk, S, shock):
    """Loss if tk drops by `shock`: shares plus short puts at assignment (short calls ignored)."""
    return P.shares.get(tk, 0) * S * shock + sum(s.qty * MULT * max(0.0, s.strike - S * (1 - shock))
                                                 for s in P.shorts if s.tk == tk and s.right == "P")


# spec §12/§13: delta and share coverage by regime for the 'dynamic' strike mode
DYN_PUT = {"strong_bull": 0.30, "bull": 0.25, "sideways": 0.15}
# Proposed starting parameters per regime, not optimized: put |delta|, min distance below spot, DTE (puts and
# calls), take-profit share of premium, max exposure (cash = the rest). Bear puts allowed but far OTM.
REGIME_TABLE = {"strong_bull": (0.30, 0.03, 30, 0.60, 0.85), "bull": (0.25, 0.04, 30, 0.60, 0.80),
                "sideways": (0.20, 0.05, 21, 0.50, 0.60), "bear": (0.12, 0.08, 14, 0.50, 0.30),
                "strong_bear": (0.12, 0.10, 14, 0.50, 0.20)}
DYN_CALL = {"strong_bull": (0.15, 0.5), "bull": (0.20, 0.75), "sideways": (0.30, 1.0), "bear": (0.45, 1.0),
            "strong_bear": (0.45, 1.0)}


# ---------------------------------------------------------------- engine

class Backtest:
    def __init__(self, cfg=Config(), start="2020-01-02", end=None, universe=None):
        self.cfg = cfg
        self.universe = universe or cfg.universe
        spy = data.bars("SPY")
        self.sessions = [d for d in spy.index if d >= pd.Timestamp(start) and (end is None or d <= pd.Timestamp(end))]
        years = range(self.sessions[0].year, self.sessions[-1].year + 1)
        self.regime = ind.market_regime(spy["adj_close"])
        self.regime_cpi = ind.inflation_overlay(self.regime, data.fred("CPIAUCSL"))
        self.spy_close = spy["adj_close"]
        self.spy_rv = spy["adj_close"].pct_change().rolling(20).std() * np.sqrt(252)
        self.t = {tk: Ticker(tk, spy["adj_close"], cfg, years) for tk in self.universe}
        rates = data.fred("DTB3") / 100
        self.rate = rates.reindex(spy.index, method="ffill").fillna(0.0)
        self.fx = data.fred("DEXCAUS").reindex(spy.index, method="ffill")
        for t in self.t.values():
            t.bt = self

    def _daily_iv_z(self, t):
        """EOD IV of the ~25-delta put in the ~30-DTE expiry; z vs the previous 20 sessions."""
        out, base = {}, {}
        for d in self.sessions:
            row = pick(t.surface(d, "P", self.rate[d]), 0.25, 30, (0.15, 0.35), self.cfg.costs)
            if row is not None:
                out[d] = row.iv
                span = t.events is not None and t.events.spans(t.sidx[d], t.sidx.get(row.expiration, 10 ** 9))
                base[d] = np.nan if span else row.iv               # rule 9: baseline excludes event IV
        s, b = pd.Series(out, dtype=float), pd.Series(base, dtype=float)
        lb, ms = self.cfg.iv.lookback_sessions, self.cfg.iv.min_samples
        z = (s - b.shift(1).rolling(lb, ms).mean()) / b.shift(1).rolling(lb, ms).std()
        return ind.ema(z, self.cfg.iv.smooth) if self.cfg.iv.smooth > 1 else z

    # ---- helpers
    def _spot(self, d):
        return {tk: t.close.get(d, np.nan) for tk, t in self.t.items()}

    def _ask(self, d, carry=None, spot=None):
        """Short's ask at d. carry (dict) + spot: a contract missing from today's chain keeps its last seen ask
        (floored at intrinsic on spot) instead of falling to intrinsic alone (an OTM short would mark at 0)."""
        def f(s):
            q = self.t[s.tk].quote(d, s.right, s.strike, s.expiration)
            k = (s.tk, s.right, s.strike, s.expiration)
            if q:
                if carry is not None:
                    carry[k] = q[1]
                return q[1]
            if carry is None or k not in carry:
                return None
            S = spot.get(s.tk, math.nan) if spot is not None else math.nan
            iv = max(0.0, (s.strike - S) if s.right == "P" else (S - s.strike)) if math.isfinite(S) else 0.0
            return max(carry[k], iv)
        return f

    def run(self, pol):
        cfg = self.cfg
        P = Portfolio(cfg.capital, cfg.costs)
        eq, gross, pending, held_since, marks, stress_d = {}, {}, [], {}, {}, {}
        hwm, cool, halved = cfg.capital, 0, False
        prev, last, asks = None, {}, {}                    # asks: last seen ask per held contract (marks over a quote gap)
        for i, d in enumerate(self.sessions):
            spot = self._spot(d)
            if pol.sleeve:
                spot[SLEEVE] = spot[pol.sleeve]
            last |= {k: v for k, v in spot.items() if not math.isnan(v)}   # marks carry the last close over a missing bar
            if prev is not None:
                P.interest(d, self.rate[prev], (d - prev).days)
            prev = d
            for tk, t in self.t.items():                               # corporate actions at the open
                if d in t.splits:
                    P.split(d, tk, t.splits[d])                        # orders sized pre-split: re-decide
                    if tk == pol.sleeve:
                        P.split(d, SLEEVE, t.splits[d])
                    # A carried pre-split mark must change units with the share count.
                    if math.isnan(spot[tk]) and tk in last:
                        last[tk] /= t.splits[d]
                        if tk == pol.sleeve:
                            last[SLEEVE] = last[tk]
                    pending = [o for o in pending if len(o) < 2 or getattr(o[1], "tk", o[1]) != tk]
                if d in t.divs:
                    P.dividend(d, tk, t.divs[d])
                    if tk == pol.sleeve:
                        P.dividend(d, SLEEVE, t.divs[d])
            buf = 0.01 * cfg.capital
            if pol.sleeve:                                             # sell just enough sleeve to fund the orders
                need = sum(self._cash_need(d, o, spot) for o in pending) + buf - P.free_cash()
                n = min(P.shares.get(SLEEVE, 0), math.ceil(need / spot[SLEEVE])) if need > 0 and spot[SLEEVE] > 0 else 0
                if n > 0:
                    P.sell(d, SLEEVE, n, spot[SLEEVE])
            for o in pending:                                          # yesterday's orders at today's close
                self._execute(P, d, o, spot, held_since, pol)
            pending = []
            P.expire(d, spot)
            if pol.sleeve and 0 < spot[SLEEVE] < math.inf:
                px, held = spot[SLEEVE], P.shares.get(SLEEVE, 0)
                tgt = held + int((P.free_cash() - buf) / px) if cool == 0 else held   # not while the overlay sits in cash
                if pol.sleeve_cap and i > 0:                           # regime known at yesterday's close
                    rt = REGIME_TABLE.get(self.regime.get(self.sessions[i - 1]))
                    active = sum(P.exposure(tk, spot[tk]) for tk in self.t if not math.isnan(spot[tk]))
                    tgt = min(tgt, max(0, int(((rt[4] if rt else 0.0) * P.value(last, self._ask(d, asks, last)) - active) / px)))
                if tgt < held:
                    P.sell(d, SLEEVE, held - tgt, px)
                elif tgt > held and P.free_cash() > 2 * buf:
                    P.buy(d, SLEEVE, tgt - held, px)
            nxt = self.sessions[i + 1] if i + 1 < len(self.sessions) else None
            for s in list(P.shorts):                                   # split / early assignment, decided at close
                t = self.t[s.tk]
                if nxt is not None and nxt in t.splits:
                    q = t.quote(d, s.right, s.strike, s.expiration)
                    px = spot[s.tk] if math.isfinite(spot[s.tk]) else last.get(s.tk, math.nan)   # no bar: carried close
                    if q or math.isfinite(px):                         # neither quote nor any close: keep the short
                        P.buy_back(d, s, q[1] if q else max(0.0, (s.strike - px) * (1 if s.right == "P" else -1)))
                elif s.right == "C" and nxt in t.divs and spot[s.tk] > s.strike:
                    q = t.quote(d, "C", s.strike, s.expiration)
                    if q is None or q[0] - (spot[s.tk] - s.strike) < t.divs[nxt]:   # holder sells at bid
                        P.assign(d, s, spot[s.tk])
            marks[d] = P.marks(last, self._ask(d, asks, last))
            v = P.cash + sum(stock + options for stock, options in marks[d].values())
            eq[d] = v
            near = [(tk, t) for tk, t in self.t.items() if tk in marks[d] and t.events and d in t.sidx
                    and _within(t.events.to_next(t.sidx[d]), 5)]           # report within 5 sessions
            stress_d[d] = {k: sum(stress(P, tk, last[tk], sh if sh else t.events.shock(t.sidx[d])) for tk, t in near) / v
                           for k, sh in (("s10", 0.1), ("s20", 0.2), ("s30", 0.3), ("p95", None))}
            gross[d] = sum(P.exposure(tk, last[tk]) for tk in marks[d]) / v
            hwm = max(hwm, v)
            dd = v / hwm - 1
            if pol.dd_overlay:
                if cool > 0:
                    cool -= 1
                    if cool == 0:
                        hwm, dd = v, 0.0                               # resume from a fresh high-water mark
                elif dd <= -cfg.risk.dd_suspend:
                    pending = [("liquidate",)]
                    cool = 21
                    continue
            if nxt is None:
                break
            halve = pol.dd_overlay and dd <= -cfg.risk.dd_reduce and not halved   # once per drawdown episode
            halved = pol.dd_overlay and dd <= -cfg.risk.dd_reduce
            pending = self._decide(pol, P, i, d, spot, v, dd if pol.dd_overlay else 0.0, cool, held_since, halve)
        led = pd.DataFrame(P.ledger)
        e = pd.Series(eq)
        return dict(policy=pol, equity=e, equity_cad=e * self.fx.reindex(e.index), gross=pd.Series(gross),
                    ledger=led, portfolio=P, marks=marks, event_stress=pd.DataFrame(stress_d).T)

    def _cash_need(self, d, o, spot):
        """Cash an order will take at d's close (buys, put collateral, call buybacks at today's ask)."""
        if o[0] == "buy":
            return 0.0 if math.isnan(spot[o[1]]) else o[2] * spot[o[1]]
        if o[0] == "sell_opt" and o[2] == "P":
            return o[3] * o[5] * MULT
        if o[0] == "buyback" and o[1].right == "C":
            q = self.t[o[1].tk].quote(d, "C", o[1].strike, o[1].expiration)
            return (q[1] if q else spot[o[1].tk]) * o[1].qty * MULT
        return 0.0

    # ---- order execution at d's close
    def _execute(self, P, d, o, spot, held_since, pol):
        kind = o[0]
        try:
            if kind == "buy":
                _, tk, n = o
                if n > 0 and not math.isnan(spot[tk]):
                    n = min(n, int((P.free_cash() - 10) / (spot[tk] + self.cfg.costs.stock_per_share)))   # fee above $10 past 2,000 shares
                    if n > 0:
                        P.buy(d, tk, n, spot[tk]); held_since.setdefault(tk, d)
            elif kind == "sell":
                _, tk, n = o
                n = min(n, P.shares.get(tk, 0) - P.covered_shares(tk))
                if n > 0:
                    at_open = self.regime.asof(d - pd.Timedelta(days=1)) in pol.sell_open
                    P.sell(d, tk, n, self.t[tk].bars["open"].get(d, spot[tk]) if at_open else spot[tk])
                if P.shares.get(tk, 0) == 0:
                    held_since.pop(tk, None)
            elif kind == "sell_opt":
                _, tk, right, strike, exp, qty = o
                q = self.t[tk].quote(d, right, strike, exp)
                if q and 0 < q[0] <= q[1] < math.inf and (q[1] - q[0]) <= self.cfg.costs.max_spread_pct * (q[0] + q[1]) / 2 + 0.05:
                    if right == "P":
                        qty = min(qty, int(P.free_cash() // (strike * MULT)))
                    else:
                        qty = min(qty, (P.shares.get(tk, 0) - P.covered_shares(tk)) // MULT)
                    if qty > 0:
                        P.sell_option(d, tk, right, strike, exp, qty, q[0])
            elif kind == "buyback":
                s = o[1]
                if s in P.shorts:
                    q = self.t[s.tk].quote(d, s.right, s.strike, s.expiration)
                    if q:
                        P.buy_back(d, s, q[1])
            elif kind == "liquidate":
                for s in list(P.shorts):
                    q = self.t[s.tk].quote(d, s.right, s.strike, s.expiration)
                    if q is None and math.isnan(spot[s.tk]):              # no quote, no bar: keep it (not bought back at 0)
                        continue
                    intrinsic = max(0.0, (s.strike - spot[s.tk]) if s.right == "P" else (spot[s.tk] - s.strike))
                    P.buy_back(d, s, q[1] if q else intrinsic)
                for tk, n in list(P.shares.items()):
                    if n and not math.isnan(spot[tk]):
                        P.sell(d, tk, n, spot[tk])
                held_since.clear()
        except ValueError:
            pass                                                     # rule violation = order rejected, never forced

    # ---- signals at d's close -> orders for the next session
    def _rank(self, P, d, n):
        """Separate daily rankings per strategy (mean of cross-sectional percentile ranks; missing = last):
        stock = independent Sortino, beta-adjusted momentum, reversal strength (Sortino change);
        put = IV z, improving momentum (Sortino signal change, RS slope), low beta as the downside proxy;
        call = IV z, weakening momentum (signal minus Sortino), 20-delta call bid / spot (names with free shares).
        Returns ({strategy: top-n names}, names ordered by their best score) so top names get capital first."""
        rows = {}
        for tk, t in self.t.items():
            if d not in t.ind.index or t.sidx[d] == 0:
                continue
            x, xp = t.ind.loc[d], t.ind.iloc[t.sidx[d] - 1]
            prem = np.nan
            if P.shares.get(tk, 0) - P.covered_shares(tk) >= MULT:
                row = pick(t.surface(d, "C", self.rate[d]), 0.20, 30, (0.13, 0.27), self.cfg.costs)
                prem = row.bid / t.close[d] if row is not None else np.nan
            rows[tk] = dict(srt=x.isortino, mom=x.bmom, rev=x.isortino - xp.isortino,
                            ivz=t.iv_z.get(d, np.nan) if t.iv_z is not None else np.nan,
                            sig_up=x.isortino_sig - xp.isortino_sig, rs_up=x.rs_slope, low_beta=-x.beta,
                            weak=x.isortino_sig - x.isortino, prem=prem)
        if not rows:
            return {"stock": set(), "put": set(), "call": set()}, list(self.t)
        f = pd.DataFrame(rows).T.astype(float).rank(pct=True).fillna(0)
        f["improve"] = f[["sig_up", "rs_up"]].mean(axis=1)
        score = pd.DataFrame({"stock": f[["srt", "mom", "rev"]].mean(axis=1),
                              "put": f[["ivz", "improve", "low_beta"]].mean(axis=1),
                              "call": f[["ivz", "weak", "prem"]].mean(axis=1)})
        top = {k: set(score[k].nlargest(n).index) for k in score}
        order = list(score.max(axis=1).sort_values(ascending=False).index)
        return top, order + [tk for tk in self.t if tk not in order]

    def _decide(self, pol, P, i, d, spot, equity, dd, cool, held_since, reduce_half=False):
        cfg, orders = self.cfg, []
        reg = (self.regime_cpi if pol.inflation else self.regime).get(d)
        if pol.hold:
            if i == 0:
                names = ["SPY"] if pol.hold == "spy" else [tk for tk in self.t if not math.isnan(spot[tk])]
                for tk in names:
                    orders.append(("buy", tk, int(equity / len(names) * 0.995 / spot[tk])))
            return orders
        cap = cfg.regime.exposure.get(reg, 0.0) if pol.regime_gate else 1.0
        rt = REGIME_TABLE.get(reg) if pol.regime_table else None
        if rt:
            cap = rt[4]
        dte, take = (rt[2], rt[3]) if rt else (pol.dte, pol.profit_take)
        no_new = cool > 0 or dd <= -cfg.risk.dd_pause
        expo = sum(P.exposure(tk, spot[tk]) for tk in self.t if not math.isnan(spot[tk]))
        sector, event_used = {}, 0.0                                      # event_used: today's budget-mode put sales
        for tk in self.t:
            if not math.isnan(spot[tk]):
                sector[SECTOR[tk]] = sector.get(SECTOR[tk], 0.0) + P.exposure(tk, spot[tk])
        top, order = self._rank(P, d, pol.rank_n) if pol.rank_n else (None, list(self.t))
        for tk in order:
            t, S = self.t[tk], spot[tk]
            if math.isnan(S) or d not in t.ind.index or t.sidx[d] == 0:     # need a previous bar
                continue
            x, xp = t.ind.loc[d], t.ind.iloc[t.sidx[d] - 1]
            si = t.sidx[d]
            ev = t.events if ((pol.earnings or pol.earn_mode) and t.events) else None
            mode = pol.earn_mode if ev else None

            def ev_ok(action, exp_s=None):
                if ev is None:
                    return True
                span_ok = mode == "budget" or (mode in ("puts", "span") and action == "sell_put")
                if pol.earnings and not ev.allows(si, action, exp_s, allow_span=span_ok):
                    return False
                if mode == "after" and not 1 <= (ev.since(si) or 99) <= 3:
                    return False
                return span_ok or action == "buy_stock" or not ev.spans(si, exp_s)
            shares, free_sh = P.shares.get(tk, 0), P.shares.get(tk, 0) - P.covered_shares(tk)
            my_shorts = [s for s in P.shorts if s.tk == tk]
            ivz = t.iv_z.get(d, np.nan) if t.iv_z is not None else np.nan
            mom_ok = x.isortino_sig >= xp.isortino_sig and x.rs_slope >= 0           # stable / improving
            weak = x.isortino < x.isortino_sig or x.rsi < xp.rsi                     # momentum fading
            bear_stock = x.isortino < 0 and x.adj < x.ema50
            reversal = (xp.rsi <= xp.rsi_sig and x.rsi > x.rsi_sig                    # RSI crosses up its EMA
                        and x.isortino > 0 and x.isortino > xp.isortino and x.bmom > 0 and x.wha > 0)
            if pol.ha_weekly:
                reversal, mom_ok, weak = reversal and x.wha_w > 0, mom_ok and x.wha_w > 0, weak or x.wha_w < 0
            target = equity * (cfg.risk.max_name if pol.caps else 1.0 / len(self.t))
            room = min(target - P.exposure(tk, S), cap * equity - expo,
                       (cfg.risk.max_sector * equity - sector.get(SECTOR[tk], 0.0)) if pol.caps else 1e18)

            # profit taking on shorts (decided on today's ask)
            closing = []
            if take:
                for s in my_shorts:
                    q = t.quote(d, s.right, s.strike, s.expiration)
                    if q and (s.premium - q[1]) / s.premium >= take:
                        closing.append(s)
            if pol.manage:
                for s in my_shorts:
                    if s not in closing and ((s.right == "C" and reversal and S > 0.98 * s.strike)   # keep the upside
                                             or (s.right == "P" and S < s.strike and bear_stock)):   # don't catch it
                        closing.append(s)
            orders += [("buyback", s) for s in closing]
            rolled = pol.manage and any(s.right == "C" for s in closing)
            if pol.manage:
                free_sh = shares - sum(s.qty * MULT for s in my_shorts if s.right == "C" and s not in closing)

            # Module 27: act at the close two sessions before the report so orders fill on the last pre-news close
            if mode in ("exit", "half", "budget") and ev.to_next(si) == 2 and (shares or my_shorts):
                sh = ev.shock(si)
                keep = shares
                if mode == "exit":
                    keep = 0
                elif mode == "half":
                    keep = shares - shares // 2
                elif stress(P, tk, S, sh) > cfg.earnings.event_budget * equity:
                    put_loss = stress(P, tk, S, sh) - shares * S * sh
                    keep = max(0, min(shares, int((cfg.earnings.event_budget * equity - put_loss) / (S * sh))))
                for s in my_shorts:
                    if mode == "exit" or (s.right == "C" and keep < shares):
                        orders.append(("buyback", s))
                if keep < shares:
                    orders.append(("sell", tk, shares - keep))
                continue

            # stock exits
            if shares:
                exit_ = False
                if pol.stock_exit == "fixed" and tk in held_since and (d - held_since[tk]).days >= cfg.hold_days:
                    exit_ = True
                elif pol.stock_exit == "dynamic" and (bear_stock or reg == "strong_bear"
                                                      or (x.isortino < x.isortino_sig and x.rsi < 50)):
                    exit_ = True
                elif pol.momentum_gate and pol.stock_exit is None and bear_stock and reg in ("bear", "strong_bear"):
                    exit_ = True                                                     # §16: both bearish -> reduce
                if exit_ or reduce_half:
                    for s in my_shorts:
                        if s.right == "C":
                            orders.append(("buyback", s))
                    orders.append(("sell", tk, shares if exit_ else shares // 2))
                    continue
            if no_new:
                continue

            # direct stock purchase
            if pol.stock_entry and not shares and not my_shorts and reversal \
                    and (reg not in ("bear", "strong_bear") or (rt and reg == "bear" and x.adj > x.ema50 and x.rs_slope > 0)) \
                    and ev_ok("buy_stock") and room > S and (top is None or tk in top["stock"]):
                orders.append(("buy", tk, int(room / S)))
                expo += room
                sector[SECTOR[tk]] = sector.get(SECTOR[tk], 0.0) + room
                continue

            # sell puts
            if pol.puts and not shares and not my_shorts and room > 0:
                ok = top is None or tk in top["put"]
                if pol.regime_gate and (reg is None or (reg in ("bear", "strong_bear") and not rt)):
                    ok = False
                if pol.momentum_gate and not mom_ok:
                    ok = False
                gate = pol.iv_gate if pol.put_iv is None else pol.put_iv
                if gate is not None and not (ivz > gate):
                    ok = False
                if pol.put_rv is not None and not self.spy_rv.get(d, 0.0) >= pol.put_rv:
                    ok = False
                if ok:
                    delta = DYN_PUT.get(reg, 0.15) if pol.strike_mode == "dynamic" else pol.put_delta
                    if rt:                     # shortcut: support = 20-session low of raw closes; a split inside skews it
                        row = pick(t.surface(d, "P", self.rate[d]), rt[0], dte, (rt[0] - 0.07, rt[0] + 0.07), cfg.costs,
                                   "safe", rt[1], t.close.iloc[max(0, si - 20):si + 1].min())
                    else:
                        row = pick(t.surface(d, "P", self.rate[d]), delta, dte, (delta - 0.07, delta + 0.07), cfg.costs,
                                   pol.strike_mode if pol.strike_mode in ("pct", "em") else "delta", pol.pct_otm)
                    exp_s = t.sidx.get(row.expiration, 10 ** 9) if row is not None else None
                    if row is not None and ev_ok("sell_put", exp_s):
                        qty = int(room // (row.strike * MULT))
                        if mode in ("budget", "puts") and ev.spans(si, exp_s):
                            sh = ev.shock(si)
                            used = sum(stress(P, k, spot[k], u.events.shock(u.sidx[d])) for k, u in self.t.items()
                                       if u.events and d in u.sidx and _within(u.events.to_next(u.sidx[d]), 30))
                            left = min(cfg.earnings.event_budget * equity,
                                       cfg.earnings.combined_budget * equity - used - event_used)
                            per = MULT * max(1e-9, row.strike - S * (1 - sh))
                            qty = max(0, min(qty, int(left // per)))
                            event_used += qty * per
                        if qty > 0:
                            orders.append(("sell_opt", tk, "P", row.strike, row.expiration, qty))
                            expo += qty * row.strike * MULT
                            sector[SECTOR[tk]] = sector.get(SECTOR[tk], 0.0) + qty * row.strike * MULT

            # covered calls
            if pol.calls and free_sh >= MULT:
                ok = (pol.calls == "always" or (weak and not reversal)) and (top is None or tk in top["call"])
                if pol.call_dd and not x.isortino > 0:
                    ok = False
                if pol.iv_gate is not None and pol.calls == "weak" and not (ivz > pol.iv_gate):
                    ok = False
                if rolled and not reversal:                                    # re-sell right after a profit-take
                    ok = True
                if ok:
                    delta, cover = DYN_CALL.get(reg, (0.20, 1.0)) if pol.strike_mode == "dynamic" else (pol.call_delta, 1.0)
                    if pol.calls == "always":
                        cover = 1.0
                    n_contracts = int(shares * cover) // MULT - (shares - free_sh) // MULT
                    rng = (delta - 0.07, delta + 0.07)
                    surf = t.surface(d, "C", self.rate[d])
                    if pol.manage and surf is not None:                        # never lock in a loss on the shares
                        surf = surf[surf.strike >= P.basis.get(tk, 0.0) / shares]
                    row = pick(surf, delta, dte, rng, cfg.costs,
                               pol.strike_mode if pol.strike_mode in ("pct", "em") else "delta", pol.pct_otm)
                    if n_contracts > 0 and row is not None and \
                            ev_ok("sell_call", t.sidx.get(row.expiration, 10 ** 9)):
                        orders.append(("sell_opt", tk, "C", row.strike, row.expiration, n_contracts))
        return orders
