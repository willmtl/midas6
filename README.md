# rotation

Sector-rotation and options research stack: a Django/Celery backend with a Postgres market-data store, a research
engine for the QQQ wheel and equity books, and many one-off study scripts. Everything runs in Docker.

## Architecture

| Part | Where | What it does |
|---|---|---|
| Backend (Django + DRF) | `backend/rotation`, `backend/core`, `backend/api` | Postgres models (`core/models.py`: Candle, DelistedCompany, Sector/Holding, FinancialReport, Trade, ...), REST API, Celery tasks |
| Workers | compose services `celery-worker`, `celery-beat`, `studies-worker` | scheduled data refresh (`celery-beat`, DB scheduler), study queue (`studies.py`) |
| Root scripts | `*.py` at the repo root | data fetchers (`fetch_*.py`), rotation/sector logic (`config.py`, `sector_holdings.py`, `studies.py`, `indicators.py`), older studies. Bind-mounted into `/app` of every backend container, over the empty placeholders in `backend/`: **edit the root copy** ([duplicate audit](engine/reports/ttt_eng_duplicate_scripts.md)) |
| Research engine | `engine/` | market-data cache, option backtester, wheel experiments, live wheel. Mounted at `/app/engine`. See [engine/README.md](engine/README.md) (research vs replay vs live) |
| Study scripts | `backend/ttt_*.py`, `backend/*_study.py`, `engine/experiments/` | one script per question; reports in `engine/reports/`, findings in `engine/RESEARCH_LOG.md` |
| Other services | `thetaterminal`, `tv`, `sentiment`, `vpn`, `frontend`, `db`, `redis` | ThetaData terminal (one session per key), TradingView bar fetcher, news/sentiment collector, VPN sidecar, web UI, Postgres, Redis |

## Data dependencies

Where each dataset is stored, cache sharing between worktrees and data rules: [DATA.md](DATA.md).

| Source | Key | Used for | Notes |
|---|---|---|---|
| Postgres `core_candle` | - | daily closes (split-adjusted, price only), PIT top-500 panel (`backend/swing_scanner.pit_top`) | delisted names kept (`DelistedCompany`) |
| Polygon | `POLYGON_API_KEY` | stock bars, grouped daily (unadjusted), splits, dividends | see `POLYGON_SETUP.md` |
| ThetaData | `THETADATA_API_KEY` | option chains (EOD 16:15 and intraday) | 2020+; **one session per key**: never run two chain jobs at once |
| EODHD | `EODHD_API_KEY` | earnings dates and timing, long price history | the subscription currently answers HTTP 402; only cached files work |
| FRED | none | VIX, credit spread, curve, T-bill, CPI | cached in `engine/.cache/fred` |
| IBKR Gateway | IBC login | live wheel orders (`engine/live/`) | the wheel drafts orders, a human transmits |

Caches live in `engine/.cache/` (gitignored). Research reads them, so results depend on the cache state: the registry
(`backend/ttt_registry.py`) records a data version per study.

## Common commands

Run code only inside containers (`deck-stack exec` in deck worktrees, `docker compose` elsewhere):

```
docker compose up -d db redis backend                     # API + DB
deck-stack exec backend -- python manage.py migrate
deck-stack exec backend -- python -m unittest discover -s engine/tests -t .     # engine tests
deck-stack exec backend -- python -m unittest test_forward_score test_forward_marks test_ttt_regressions test_ttt_registry
deck-stack exec backend -- python ttt_10_briefing.py                             # premarket briefing -> engine/reports/ttt_10_briefing.md
deck-stack exec backend -- python ttt_registry.py                                # rebuild research registry -> engine/reports/ttt_8_registry.md
deck-stack exec backend -- python forward_score.py                               # score frozen flagship books
deck-stack exec backend -- python forward_marks.py                               # explain missing marks + recovery sensitivity
cd engine/live && docker compose run --rm wheel --dry                            # live wheel, dry run
```

Research rules used throughout (`docs/experiment_guide.md`): point-in-time data with delisted names, IS 2020-23 /
OOS 2024+, same sign and |t| > 2 in both halves plus BH q < 0.10, tails and big wins checked, never judged by the mean.
