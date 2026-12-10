"""Every threshold in the spec is a research hypothesis: they all live here, overridable per run with
dataclasses.replace(). Defaults = the spec's initial values."""
from dataclasses import dataclass, field

# Sector bucket per name; each bucket is capped at Risk.max_sector (spec §17 tech cap, extended to every sector).
# AMZN stays in tech as in the spec's correlated-tech bucket; sector ETFs share their sector's cap.
SECTOR = {
    "SPY": "broad", "IWM": "small_cap", "GLD": "gold",
    **dict.fromkeys(("QQQ", "GOOGL", "MSFT", "NVDA", "AMZN", "META", "AAPL", "SNDK", "AMD", "AVGO", "MU"), "tech"),
    **dict.fromkeys(("JPM", "GS", "BAC", "BRK.B", "V", "XLF"), "financials"),
    **dict.fromkeys(("XOM", "CVX", "XLE"), "energy"),
    **dict.fromkeys(("UNH", "LLY", "ABBV", "JNJ", "XLV"), "healthcare"),
    **dict.fromkeys(("WMT", "COST", "KO", "XLP"), "staples"),
    **dict.fromkeys(("CAT", "GE", "XLI"), "industrials"),
    **dict.fromkeys(("TSLA", "HD"), "discretionary"),
}
UNIVERSE = tuple(SECTOR)
# First tradable session when earlier history is unusable: GE spun off GE HealthCare (2023-01) and GE Vernova
# (2024-04); bars are split-adjusted only, so each spin-off would look like a one-day crash.
FIRST = {"GE": "2024-04-02"}


@dataclass(frozen=True)
class Costs:
    stock_per_share: float = 0.005          # IBKR fixed
    stock_min: float = 1.0
    option_per_contract: float = 0.65       # IBKR + typical exchange/ORF fees
    fx_bps: float = 2.0                     # CAD<->USD conversion cost (applied in reporting)
    max_spread_pct: float = 0.10            # skip contracts whose spread > 10% of mid
    max_spread_abs: float = 0.50


@dataclass(frozen=True)
class Regime:
    # max equity exposure (shares + put assignment notional) per regime
    exposure: dict = field(default_factory=lambda: {
        "strong_bull": 0.80, "bull": 0.60, "sideways": 0.40, "bear": 0.20, "strong_bear": 0.0})


@dataclass(frozen=True)
class Stock:
    beta_lookback: int = 60
    sortino_lookback: int = 14
    sortino_smooth: int = 3
    signal_ema: int = 7
    rsi_len: int = 14
    rsi_signal_ema: int = 14
    dd_lookback: int = 60                   # DD score: drawdown lookback
    dd_weight: float = 0.10                 # DD score: drawdown penalty weight
    ha_len: int = 10                        # weighted Heikin Ashi window
    ha_weekly_len: int = 4                  # weighted Heikin Ashi window on weekly bars


@dataclass(frozen=True)
class IV:
    lookback_sessions: int = 20
    smooth: int = 3
    elevated: float = 1.5
    spike: float = 2.0
    extreme: float = 3.0
    cheap: float = -1.0
    min_samples: int = 10
    robust: bool = False                    # median/MAD instead of mean/std
    delta_buckets: tuple = (0.10, 0.20, 0.30, 0.40, 0.50)
    dte_buckets: tuple = (0, 1, 3, 6, 10, 20, 35, 60)


@dataclass(frozen=True)
class Earnings:
    """Event-risk engine phases, in trading sessions relative to the report session (0 = first session
    that trades on the news). Conservative initial rules, not optimized."""
    monitor_from: int = -15                 # -15..-11: monitor only (no restriction)
    expire_before_from: int = -10           # -10..-5: only options expiring before the report
    no_new_from: int = -4                   # -4..0: no new positions exposed to earnings
    observe_until: int = 0                  # report session (0) and first session after: no trades
    reversal_until: int = 3                 # 1..3: only confirmed directional reversals (stock buys)
    event_budget: float = 0.0075            # Module 27: stressed loss per event, fraction of equity
    combined_budget: float = 0.02           # all reports within the next 30 sessions
    min_shock: float = 0.10                 # stress move floor (else the name's p95 historical downside)
    # >= reversal_until: normal strategy


@dataclass(frozen=True)
class Risk:
    max_name: float = 0.10
    max_sector: float = 0.30
    dd_pause: float = 0.03
    dd_reduce: float = 0.05
    dd_suspend: float = 0.10


@dataclass(frozen=True)
class Options:
    put_delta: float = 0.25
    call_delta: float = 0.20
    dte: int = 30
    put_em_sd: tuple = (0.75, 1.0)          # strike distance in expected-move SDs (filter, not target)
    call_em_sd: tuple = (1.0, 1.25)
    profit_take: float = 0.75               # close at 75% premium captured; None = hold to expiry
    use_em_filter: bool = False


@dataclass(frozen=True)
class Config:
    capital: float = 1_000_000.0            # USD (spec: 1.1M CAD); CAD reported via FX series
    universe: tuple = UNIVERSE
    costs: Costs = Costs()
    regime: Regime = Regime()
    stock: Stock = Stock()
    iv: IV = IV()
    earnings: Earnings = Earnings()
    risk: Risk = Risk()
    options: Options = Options()
    hold_days: int = 30                     # stock-only reversal hold (calendar days)
