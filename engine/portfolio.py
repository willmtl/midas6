"""Portfolio ledger: cash, shares, short options, collateral, assignment/expiry, dividends, splits, cash
interest, commissions. Every cash movement is a ledger row (rolls are a close row + an open row, never
netted). Hard rules enforced here, not in strategies: no naked calls, puts fully cash-secured, no
leverage (cash never < 0)."""
from dataclasses import dataclass

MULT = 100


@dataclass
class Short:
    tk: str
    right: str            # 'P' / 'C'
    strike: float
    expiration: object    # date
    qty: int              # contracts (positive = short)
    premium: float        # per share, received at open (net of nothing; fees booked separately)
    opened: object
    tag: str = ""


class Portfolio:
    def __init__(self, cash, costs):
        self.cash = float(cash)
        self.costs = costs
        self.shares = {}          # tk -> int
        self.basis = {}           # tk -> total cost (USD) incl. assignment premium adjustments
        self.shorts = []          # list[Short]
        self.ledger = []          # dicts

    # ---- bookkeeping ----
    def _book(self, day, kind, tk, amount, **kw):
        self.cash += amount
        self.ledger.append(dict(day=day, kind=kind, tk=tk, amount=amount, cash=self.cash, **kw))

    def _stock_fee(self, n):
        return max(self.costs.stock_min, abs(n) * self.costs.stock_per_share) if n else 0.0

    def put_collateral(self, tk=None):
        return sum(s.strike * s.qty * MULT for s in self.shorts if s.right == "P" and (tk is None or s.tk == tk))

    def free_cash(self):
        """Cash not reserved for open puts."""
        return self.cash - self.put_collateral()

    def covered_shares(self, tk):
        return sum(s.qty * MULT for s in self.shorts if s.right == "C" and s.tk == tk)

    def exposure(self, tk, px):
        """Shares + put assignment notional (spec §6, §17)."""
        return self.shares.get(tk, 0) * px + self.put_collateral(tk)

    # ---- stock ----
    def buy(self, day, tk, n, px):
        fee = self._stock_fee(n)
        if n <= 0 or n * px + fee > self.free_cash() + 1e-6:
            raise ValueError(f"buy {tk} x{n}: insufficient uncommitted cash")
        self._book(day, "buy", tk, -n * px, qty=n, px=px)
        self._book(day, "fee", tk, -fee)
        self.shares[tk] = self.shares.get(tk, 0) + n
        self.basis[tk] = self.basis.get(tk, 0.0) + n * px

    def sell(self, day, tk, n, px, kind="sell"):
        held = self.shares.get(tk, 0)
        if n <= 0 or n > held - self.covered_shares(tk) or not px > 0:   # NaN px (no bar on the fill day) would poison cash
            raise ValueError(f"sell {tk} x{n}: would uncover short calls, exceed holdings, or no price")
        cost = self.basis[tk] * n / held
        self._book(day, kind, tk, n * px, qty=-n, px=px, realized=n * px - cost)
        self._book(day, "fee", tk, -self._stock_fee(n))
        self.shares[tk] = held - n
        self.basis[tk] -= cost

    # ---- options ----
    def sell_option(self, day, tk, right, strike, expiration, qty, bid, tag=""):
        if qty <= 0 or bid <= 0:
            raise ValueError("bad option order")
        if right == "P" and strike * qty * MULT > self.free_cash() + 1e-6:
            raise ValueError(f"put {tk} {strike}: not cash-secured")
        if right == "C" and qty * MULT > self.shares.get(tk, 0) - self.covered_shares(tk):
            raise ValueError(f"call {tk} {strike}: naked")
        self._book(day, "sell_" + right, tk, bid * qty * MULT, qty=qty, strike=strike, exp=expiration, px=bid)
        self._book(day, "fee", tk, -self.costs.option_per_contract * qty)
        self.shorts.append(Short(tk, right, strike, expiration, qty, bid, day, tag))

    def buy_back(self, day, short, ask):
        pnl = (short.premium - ask) * short.qty * MULT
        self._book(day, "buyback_" + short.right, short.tk, -ask * short.qty * MULT, qty=short.qty,
                   strike=short.strike, px=ask, realized=pnl)
        self._book(day, "fee", short.tk, -self.costs.option_per_contract * short.qty)
        self.shorts.remove(short)

    def expire(self, day, spot):
        """Settle every short expiring on/before `day` at the raw closing spot: ITM (>= $0.01) is assigned
        (OCC auto-exercise), else expires worthless. spot: tk -> raw close."""
        for s in [s for s in self.shorts if s.expiration <= day]:
            S = spot[s.tk]
            if S != S:                                                 # no bar today: settle on the next one, not as worthless
                continue
            if (s.right == "P" and S < s.strike - 0.005) or (s.right == "C" and S > s.strike + 0.005):
                self.assign(day, s, S)
            else:
                self.shorts.remove(s)
                self.ledger.append(dict(day=day, kind="expire_" + s.right, tk=s.tk, amount=0.0, cash=self.cash,
                                        strike=s.strike, realized=s.premium * s.qty * MULT))

    def assign(self, day, s, S):
        """Assignment at expiry or early (backtest calls this for ITM calls before ex-dividend). The option
        leg realizes premium - intrinsic; shares enter/leave at spot S so stock P&L is not double-counted
        (tax ACB, where the premium adjusts cost, is a reporting concern)."""
        n = s.qty * MULT
        self.shorts.remove(s)
        if s.right == "P":
            self._book(day, "assign_P", s.tk, -s.strike * n, qty=n, strike=s.strike, px=S,
                       realized=(s.premium - (s.strike - S)) * n)
            self.shares[s.tk] = self.shares.get(s.tk, 0) + n
            self.basis[s.tk] = self.basis.get(s.tk, 0.0) + S * n
        else:
            held = self.shares[s.tk]
            cost = self.basis[s.tk] * n / held
            self._book(day, "assign_C", s.tk, s.strike * n, qty=-n, strike=s.strike, px=S,
                       realized=(s.premium - (S - s.strike)) * n, stock_realized=S * n - cost)
            self.shares[s.tk] = held - n
            self.basis[s.tk] -= cost

    def dividend(self, day, tk, per_share):
        n = self.shares.get(tk, 0)
        if n:
            self._book(day, "dividend", tk, n * per_share)

    def interest(self, day, annual_rate, days):
        """Interest on all cash (put collateral sits in T-bills too). No interest on a negative balance."""
        if self.cash > 0:
            self._book(day, "interest", "", self.cash * annual_rate * days / 365)

    def split(self, day, tk, ratio):
        if self.shares.get(tk):
            self.shares[tk] = int(round(self.shares[tk] * ratio))
            self.ledger.append(dict(day=day, kind="split", tk=tk, amount=0.0, cash=self.cash, ratio=ratio))

    # ---- marking ----
    def value(self, spot, opt_ask):
        """Mark to market. opt_ask(short) -> executable buyback price (ask); intrinsic if no quote."""
        v = self.cash + sum(n * spot[t] for t, n in self.shares.items() if n)
        for s in self.shorts:
            a = opt_ask(s)
            if a is None:
                a = max(0.0, (s.strike - spot[s.tk]) if s.right == "P" else (spot[s.tk] - s.strike))
            v -= a * s.qty * MULT
        return v
