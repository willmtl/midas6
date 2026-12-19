# Research log

Every result here comes from a run of the code in this folder on real cached data; reports live under
`engine/reports/`. Nothing is estimated by hand.

## Assumptions and known biases

- Universe is fixed (`config.SECTOR`: the spec's 9 names plus 25 sector candidates), picked today:
  survivorship and hindsight bias toward winners. SNDK trades only from its 2025 relisting; GE only from
  2024-04-02 (spin-offs before that are not modelled).
- History starts 2020-01 (ThetaData VALUE). Backtests start 2020-03-02 so EMA/beta windows warm up on 2019
  bars. One bull-heavy regime cycle (2020 crash, 2022 bear, 2023-25 rally) is a small sample.
- Fills: next session's closing quote, bid when selling and ask when buying, contracts with spread
  > 10% of mid + $0.05 rejected. No size limits or market impact at the bid (1M USD account).
- IV/delta: European Black-Scholes on American options, rate = DTB3, no dividend yield. Deep ITM puts and
  calls before ex-dates are slightly mispriced; affects strike choice only, never P&L (P&L uses quotes).
- Early assignment modelled only for ITM short calls the session before an ex-dividend date when the
  ask's extrinsic value is below the dividend. Other early exercise is ignored.
- Open options are bought back the session before a split; stock is split by the ledger.
- Cash (including put collateral) earns the 3-month T-bill rate daily; no margin, no leverage.
- Costs: 0.005 USD/share (min 1), 0.65 USD/contract; FX 2 bp noted in config but reporting in CAD is a
  translation of the USD curve by DEXCAUS, not a converted account.
- Spec §17 caps apply to every active variant: 10% per name, 30% per sector bucket (the spec's tech cap,
  extended to every sector in `config.SECTOR`). With the 9-name universe the active book could not exceed
  ~40% of equity; results from before the sector expansion are not comparable.
- Earnings phases are the conservative initial rules from the spec addendum, not optimized. Report timing
  missing = treated as after the close (later session, more conservative).
- RSI with no down days in the window = 100. Missing or unknown earnings timing = after the close.
- Alpha and beta are computed on returns in excess of DTB3; capture ratios on raw returns.
- The running year's option chains and the reference data (splits, dividends, earnings) are cached per
  month, so a run can be up to a month behind.
- Daily IV z-score (variants H-J) = z of the ~25-delta ~30-DTE put's closing IV vs the previous 20 sessions.
  The intraday matched-bucket z-score is used in the Q3 experiment, which samples sessions, so its
  "previous 20" are the previous 20 sampled sessions; a bucket unseen in that window has no z.
  Q3 drops samples with a split during the hold.

- Module 27 (earnings): report timing only as EODHD's date + before/after market (no timestamps, no
  confirmed-vs-estimated flag, no revenue/guidance, no macro calendar). EPS estimates are as EODHD stores
  them today; point in time is not verifiable from one source (post_earnings reports beat rate and exact
  matches as a check). Stress for event sizing = max(10%, the name's p95 historical report-day drop, known
  at the time); a first-ever large drop (FB 2022-02-03, -26%) exceeds it. Daily IV z (H-J) baseline excludes
  sessions whose ~30-DTE put spans a report (rule 9); the current value is still compared.
- Ticker renames: both vendors key history by the symbol of the day. `data.RENAMES` maps META to FB before
  2022-06-09; ticker `META` before that date is an unrelated Roundhill ETF (strikes near 15).
- Transient ThetaData errors (UNAUTHENTICATED when a second client logs in with the same key) are retried
  with a fresh login and never cached as empty months.

## Entries

(appended below by date as runs complete)

### 2026-12-10: full 34-name run, A / J / K (`reports/rank/`)

2020-03-02..2026-12-09, 1M USD. A buy-hold SPY: CAGR 14.7%, max DD -27.4%, Sharpe 0.67. J full adaptive: CAGR 6.4%,
max DD -6.6%, Sharpe 0.66, beta 0.12, average gross exposure 25%, 29% of days all cash; 238k of J's 520k total P&L
is T-bill interest on idle cash (stock 209k, puts 67k, calls -26k). K (J + separate per-strategy top-10 rankings):
CAGR 5.3%, Sharpe 0.49; rankings cut stock P&L to 107k and barely changed puts (71k). Rankings as built do not help.
ThetaData greeks/IV endpoints need a STANDARD subscription (PERMISSION_DENIED on VALUE); IV stays our Black-Scholes.
L (K + REGIME_TABLE, `reports/regime/`): CAGR 6.6%, max DD -5.5%, Sharpe 0.74, Sortino 1.08, beta 0.12, average
gross 23%. Puts P&L 136k (K 71k), stock 177k, calls -26k, interest 237k. Best risk-adjusted of J/K/L, but still
under half of SPY's return; the regime table's far-OTM bear puts and per-regime DTE/take-profit roughly doubled put
P&L. Covered calls lose money in every adaptive variant.

### 2026-12-10: position management, cash sleeve, inflation overlay, DD Independent score (`reports/manage/`, `ddscore/`, `ablate/`, `lag1/`)

Old isortino and reversal (`manage/`): M (L + position management) CAGR 5.8%, Sharpe 0.61: buying back threatened puts cut put
P&L from 136k to 51k; rejected. N (L + free cash in SPY instead of T-bills) CAGR 14.9%, max DD -27.7%, Sharpe 0.80.

Reversal redefined as RSI(14) crossing up its EMA(14), isortino replaced by the Pine "DD Independent" score (`ddscore/`):
L CAGR 10.3%, max DD -8.5%, Sharpe 0.94; N CAGR 22.1%, max DD -18.3%, Sharpe 1.08, Sortino 1.54 (SPY 14.7%, -27.4%, 0.67).
Inflation overlay (CPI YoY > 3% and rising lowers the regime one step) hurts both: P 8.0% (vs L), Q 16.3% (vs N).
Look-ahead check (`lag1/`, every indicator one more session stale): N 18.3%, Sharpe 0.91; L 8.1%. Degrades, does not
collapse: no leak, but the signals lose value fast.
Ablations of N (`ablate/`): R without calls 24.1%, Sharpe 1.20, max DD -25.2%; S without rankings 21.1%, -25.2%;
T sleeve capped at the regime's max exposure 16.7%, max DD -14.0% (same Calmar as N); U weekly Heikin Ashi gate 18.8%,
Sharpe 0.92 (hurts).
Where N's money comes from: SPY sleeve 1.16M realized, then a few large winners (SNDK 453k, NVDA 197k, TSLA 190k,
MU 125k): the hindsight-picked universe matters. Puts 93k: sold with SPY 20-day RV in the top tercile +65k over 48
trades (92% win), bottom tercile -0.9k over 37. Calls 8k: +12.5k on names with DD score > 0, -4k below 0.
Calendar: SPY 2017-2026, the previous month's return does not change the next month's odds of falling (pooled over the
34 names 2019+: 40-45% down in every bucket of the previous month); 10 Decembers cannot show a December effect.
Split (`split_a` 2020-03..2022-12, `split_b` 2023-01..2026-12, capital reset): N 19.2% / 23.5% vs SPY 10.4% / 18.7%,
Sharpe 0.98 / 1.16: holds in both halves. R (no calls) 16.7% / 16.3%: loses to N in both halves, so its full-period win
is path luck, not a call drag. T 14.2% / 18.6% with max DD -13.0% / -10.1%: lowest drawdown in both.
Gates (`gates/`): V (puts only when SPY RV >= 15%) 22.3%, Sharpe 1.12 vs N 1.08: put P&L 93k to 68k, freed cash
earned in stock instead; within noise. W (calls only on DD score > 0) 22.1%: no change.
Overnight vs session (Polygon adjusted bars 2020-03..2026-12): close-to-open beats open-to-close on most names
(NVDA +1,304% vs +37%, AVGO +1,174% vs -13%, IWM +198% vs -39%; AAPL and GOOGL the exceptions). By SPY regime, mean
log return per session: bull night +19 bp / day +15; bear night -29 / day +11. Variant Y (stock sells at the next open)
tests keeping the night and skipping the day.
Week of month (`month_weeks/`, TradingView daily 2015-01..2026-11, 142 full months): SPY wk1 (sessions 1-5) +0.42%,
up 63% of months, t 2.1, positive in 9 of 12 years; wk2 +0.28%; wk3 -0.12% (holds the monthly expiry); sessions 16
to the last 6 0.00%; last5 +0.34%, positive in 10 of 12 years. Pooled over 37 names: wk1 +0.55% (t 2.6), last5
+0.37%. The first week is not a down week; the flat stretch is mid-month.
Universe: the names in the S&P 500 top 10 by market cap at any January/July 2020-2026 (Polygon) are all in it after
adding BRK.B, V and JNJ (ThetaData lists BRK.B options as BRKB).
Variants X, Y, Z (split at 2023, capital reset). X (T + puts only when SPY RV >= 15%): CAGR 15.4% / Sharpe 0.97 vs
T 16.7% / 1.06, behind T in both halves; rejected. Y (stock sells fill at the next open): full 22.0% / Sharpe 1.10 /
max DD -26.2% vs N 22.1% / 1.08 / -18.3%; 2020-03..2022 15.4% vs N 19.2% (DD -26% vs -18%), 2023+ 27.8% / 1.43 vs N
23.5% / 1.16. Z (Y but close fills while SPY is in bear, where nights average -29 bp) is Y within 0.1%: the 2022
drawdown does not come from bear-regime sells. Selling at the open swings with the period, not the regime; N stays.
37-name universe (adds BRK.B, V, JNJ: every S&P top-10 name since 2020). Full: N 19.9% / Sharpe 0.98 / max DD -25.2%
(was 22.1% / 1.08 / -18.3% on 34), T 17.1% / 1.09 / -14.7%, SPY 14.7% / 0.67 / -27.4%. 2020-03..2022: N 15.9% / 0.83,
T 13.1% / 0.97 / -13.7%, SPY 10.4%. 2023+: N 17.0% / 0.83, behind SPY's 18.7%; T 21.8% / 1.26 / -9.6%. N's lead on 34
names leaned on how the universe was picked; T (exposure capped by regime, T-bills beyond) beats SPY in both halves
with half its drawdown and is the variant to build on.
Event study, 37 names with open interest (13,760 name-days, every 3 sessions, 2020-03..2026-12). Mean per sample:
the ~25-delta put earns in every bucket except February (-40 bp; 2020 crash, 2025 tariffs), 75-85% win. It pays more
after weakness: IV z > 1.5 81 bp vs < 0 30 bp; SPY RV > 20% 74 vs < 12% 48; 5-session drop > 3% 83 vs flat 44;
weekly Sortino negative 71 vs positive 49; weekly Sortino-RSI below its signal 65 vs above 40; SPY put/call volume
put-heavy 67 vs call-heavy 36; the name's put/call OI call-heavy 65 vs put-heavy 44; gap up > 0.5% 78 vs flat 46.
The ~20-delta call overlay loses in every bucket except February (least bad: flat skew -37 bp, SPY put/call
call-heavy -36, flat 5-session move -38, August -8); after a > 3% 5-session rally -106. Week of month: puts 45 bp
in week 1 vs 66 in week 2; calls worst in week 1 (-75) and least bad in week 3 (-41). The entry day's gap and
open-to-close split puts and calls the same way as the 1-session move (bigger moves, bigger premium, bigger loss).
AA (T without calls) and AB (AA, puts at IV z > 0 instead of > 1.5), 37 names. Full: T 17.1% / Sharpe 1.09 / max DD
-14.7%, AA 17.7% / 1.11 / -14.1%, AB 15.4% / 1.00 / -16.3%. 2020-03..2022: T 13.1% / 0.97, AA 13.8% / 1.01, AB 13.1%.
2023+: T and AA 21.8% (Sharpe 1.26 / 1.23), AB 17.6%. AA is T or better in both halves with one leg fewer: calls
come out. AB nearly doubles put P&L (131k vs 73k) but the cash the puts secure crowds out stock (1.30M vs 1.71M);
rejected. Put edge per contract does not survive as a portfolio edge when it displaces equity.
AC (AA, puts without the momentum gate): full 16.7% / Sharpe 1.08 / max DD -15.9% vs AA 17.7% / 1.11 / -14.1%;
2020-03..2022 12.5% vs 13.8%, 2023+ 17.6% vs 21.8%. Same pattern as AB: puts double (149k vs 73k), stock drops
(1.48M vs 1.71M). More puts lose to holding the stock; AA stays.
QQQ wheel (`experiments/qqq_wheel`, 2020-03..2026-12, next-session bid fills, short legs marked at intrinsic so
drawdowns are understated). Single puts: ~25-delta put on RSI(10) < 30 days +126 bp of strike, 92% win (63 days)
vs +61 bp on all days. As a wheel (put on signal, calls after assignment until called away, T-bills between):
RSI(10) < 30 9.1% / Sharpe 0.77 / max DD -13%, invested 35% of days; adding "let it run" (no call while DD score > 0
and RSI(14) over its signal) 10.3% / 0.84; RSI(5) crossing under 30 7.4% with it, crossing back over 30 9.9%; put
every time in cash 13.1% / 0.74 / -31%. QQQ buy-hold 17.8% / 0.78 / -36%. Never in cash (no signal: hold QQQ):
13.3-15.1% / 0.65-0.73 / -35%, nearly no puts get sold since cash goes straight back into shares; the calls only
give away upside. No version beats holding QQQ on return; RSI(10) + let it run beats it on Sharpe and drawdown.

QQQ wheel, never in cash, let assignment happen (user: "you let it assign"). Always a short put when flat; shares
kept after assignment. Calls sold only in a downtrend (adj close below EMA50 and DD score < 0), so called away in
selloffs and back in via puts: 0.25-delta puts 22.6% / Sharpe 1.06 / max DD -23% (2020-22 18.2%, 2023+ 26.1%) vs
QQQ buy-hold 17.8% / 0.78 / -36% (7.6%, 26.0%). Same with 0.50d puts 18.6%, 0.70d 16.8% (ITM puts pay less time
value, assign at worse prices). Never sell calls: 19.3% / 0.85 / -35% (one assignment, then buy-hold). Calls in
every non-momentum state: 11-13%. RSI(10)-adaptive put delta: no gain. Caveats: 7 assignments on one path; shorts
marked at intrinsic (understates intra-trade drawdown); no dividends on held shares (understates holding, ~0.6%/yr).

engine/experiments/wheel.py: the never-idle wheel on any name (splits handled; buy-hold on the dividend-adjusted
close, so it is favoured). Adds call rules using volatility and the intraday move, plus a put roll (user idea): stock
below its level at the sale while the put still trades under its premium -> buy back at the ask, sell a fresh
25-delta put. QQQ (CAGR / Sharpe / max DD / 2020-22 / 2023+):
  buy-hold               17.8% / 0.78 / -36% /  7.6% / 26.0%
  never calls            19.3% / 0.85 / -35% / 11.5% / 25.6%
  down (EMA50, DD<0)     22.6% / 1.06 / -23% / 18.2% / 26.0%
  down+intra             24.6% / 1.10 / -24% / 17.7% / 30.0%   calls only if the signal session closed below its open
  BEST down+intra +roll  25.7% / 1.17 / -19% / 23.3% / 27.6%   4 assignments, 24 rolls
The roll alone on "down" cut CAGR to 18.9% (more rolls, more spread). Other rows in reports/wheel/QQQ.csv.

wheel.py on 11 names (fixed: no fills on a split day, the surface is already post-split; end-of-data index).
CAGR / Sharpe:
                    QQQ        SPY        META       MSFT       GOOGL      AMZN       AAPL       NVDA       AMD        AVGO       TSLA
  buy-hold          17.8/0.78  13.4/0.73  19.4/0.62  15.5/0.63  23.1/0.80  15.4/0.58  25.8/0.90  54.9/1.08  38.9/0.85  42.8/1.02  33.5/0.77
  never calls       19.3/0.85  14.8/0.82  20.6/0.65  12.6/0.59  13.8/0.63   8.6/0.44  27.3/0.96  45.2/1.00  34.0/0.82  32.5/0.92  34.7/0.79
  down (EMA50)      22.6/1.06  14.8/0.82  18.6/0.68  11.4/0.65   8.3/0.49   8.0/0.45  13.9/0.69  25.1/0.82  35.1/0.89  13.2/0.59  32.6/0.81
  down100           16.7/0.90  14.8/0.82  28.8/0.87  13.6/0.73  17.0/0.79   7.6/0.44  15.9/0.71  26.4/0.81  39.1/0.94  32.3/1.04  34.7/0.83
  down+vol          25.9/1.19  14.8/0.82  22.7/0.77  15.9/0.83  15.9/0.76  12.8/0.58  14.8/0.69  26.0/0.82  38.1/0.93  12.8/0.57  33.4/0.80
  down+intra +roll  25.7/1.17  14.8/0.82  13.6/0.56   7.7/0.51   6.6/0.41  11.2/0.63  17.2/0.86  11.8/0.53  14.4/0.55  19.6/0.77  41.0/0.96
SPY never sells calls (its DD Independent score vs itself is not < 0), so every SPY row is the put-then-hold path.
QQQ's best (down+intra +roll) does not carry to single stocks. Most robust on Sharpe: down100 (beats buy-hold
Sharpe on 7/11: QQQ SPY META MSFT AMD AVGO TSLA; META 28.8% vs 19.4%). Best on QQQ: down+vol 25.9% / 1.19.
Single-stock wheels lose CAGR vs buy-hold on the big trenders (NVDA, AVGO, GOOGL, AMZN): 25-delta puts stay OTM in
rallies (never assigned, upside missed) and calls get the shares called away before rebounds. Full rows: reports/wheel/*.csv.

Adaptive wheel (wheel.py "adaptive"): never idle; put delta 0.50 in an uptrend (above EMA50 and DD score > 0, so
it gets assigned and rides the trend), 0.25 otherwise; calls only below EMA100 with DD score < 0 and 20-day realized
vol above its 1-year median. "+wom": no calls opened in days 1-7. CAGR / Sharpe:
                      QQQ        SPY        META       MSFT       GOOGL      AMZN       AAPL       NVDA       AMD        AVGO       TSLA
  buy-hold            17.8/0.78  13.4/0.73  19.4/0.62  15.5/0.63  23.1/0.80  15.4/0.58  25.8/0.90  54.9/1.08  38.9/0.85  42.8/1.02  33.5/0.77
  adaptive            19.7/0.94  14.8/0.82  22.1/0.73  14.3/0.64  20.5/0.86  13.2/0.58  19.1/0.79  36.8/0.93  35.8/0.87  32.1/0.94  28.3/0.73
  adaptive +roll      20.9/1.00  14.8/0.82  19.5/0.70  12.2/0.60  23.4/0.95  14.3/0.62  16.0/0.70  20.1/0.67  32.4/0.83  42.0/1.13  25.1/0.69
  adaptive+wom        18.5/0.89  14.8/0.82  22.1/0.73  15.3/0.67  20.4/0.85  13.1/0.57  20.4/0.84  47.5/1.08  36.7/0.87  28.6/0.89  29.6/0.75
Max DD adaptive vs buy-hold: QQQ -21/-36, SPY -25/-29, META -67/-77, MSFT -34/-38, GOOGL -34/-44, AMZN -47/-56,
AAPL -31/-33, NVDA -50/-66, AMD -58/-65, AVGO -38/-41, TSLA -66/-74 (smaller on all 11).
BEST GENERAL RULE so far: adaptive (or adaptive+wom). Profitable on all 11 names over the period; smaller drawdown than
buy-hold on all 11; Sharpe at or above buy-hold on 7 (QQQ SPY META MSFT GOOGL AMZN AMD); both halves positive on 9
(META and AMZN lost in 2020-22: -8 and -10 vs buy-hold -16 and -5). It still trails buy-hold CAGR on the strongest
trenders (NVDA, AVGO, AAPL, TSLA): calls in high-vol dips hand the shares away before the rebound. The 0.50-delta
uptrend put lifted the trenders the most (GOOGL 8.3 -> 20.5%, NVDA 25 -> 37%, AMZN 8 -> 13%). The wom gate helped
NVDA (47.5%) and AAPL, otherwise mixed: noise. The roll helps QQQ, GOOGL and AVGO and hurts the rest.

adaptive vs adaptive2 on all 37 names (wheel.py; adaptive2 = adaptive + SPY regime + intraday move: in a bear or
strong_bear regime puts drop to 0.15 delta and calls also go out below EMA50 on a session that closed below its open).
Fixed: half-period stats on short histories (SNDK, GE). Counts vs buy-hold, 36 names excluding SNDK (listed 2025):
  rule             profitable  both halves +  Sharpe>=BH  smaller maxDD  CAGR>=BH  mean CAGR (BH 20.1%)
  adaptive         36          33             24          35             15        18.6%
  adaptive +roll   36          33             20          36             12        16.5%
  adaptive2        36          34             23          36             15        17.9%
  adaptive2 +roll  36          32             20          36             10        15.0%
25 holdout names (never used to design rules): adaptive profitable on 25, both halves positive on 24, Sharpe >= BH on 18,
smaller DD on 24; adaptive2 25 / 24 / 15 / 25. So the edge is risk reduction, not extra return: same CAGR as holding
minus ~1.5-2 pts/yr, smaller drawdowns almost everywhere.
Losing halves: buy-hold AMZN, META, MU (2020-22), UNH (2023+); adaptive AMZN -10, META -8, UNH -7; adaptive2 only
META -6 (vs -16 holding) and UNH -10 (vs -9 holding). adaptive2 standouts: TSLA 42.6% / 0.94 / -45% (BH 33.5 / 0.77 / -74),
AMZN 16.4 / 0.71 / -33 (BH 15.4 / 0.58 / -56), CVX 21.8 / 0.98 (BH 12.4 / 0.52), XOM 22.7 / 1.00 (BH 17.8 / 0.67), QQQ
22.3 / 1.05 / -21. It hurts high-beta trenders (AMD 21 vs 39, AVGO 23 vs 43, CAT 13.5 vs 25): bear-regime calls
sell them at dips. Practical pick: adaptive2 on index, energy, financial and defensive names; adaptive on the
high-beta trenders (the per-name choice is in-sample, unvalidated).

Mag 7 RSI rotation (user idea; engine/experiments/mag7_rotation.py): one name at a time, all capital. Flat -> sell a
~30 DTE put on the Mag 7 name whose RSI(14) crossed over its EMA signal while below 50 (ties: highest DD score);
assigned -> hold, ~20-delta call once RSI(14) >= 70; called away -> flat, the next put must be another name.
  variant                 CAGR / Sharpe / maxDD / 2020-22 / 2023+   assigned  called  invested
  put 0.25d               18.9% / 0.79 / -40% / 14.7% / 21.0%       5         4       69%
  BEST put 0.40d          29.5% / 1.02 / -39% / 17.0% / 39.4%       8         7       85%
  put 0.50d               27.6% / 0.96 / -40% / 14.7% / 37.9%       8         7       85%
  Mag 7 equal weight      31.7% / 1.03 / -50% / 16.2% / 44.7%   (daily rebalanced, dividends in)
  QQQ buy-hold            17.8% / 0.78 / -36% /  7.6% / 26.0%
0.40d beats QQQ by ~12 pts/yr and matches equal-weight Mag 7 on Sharpe with a smaller drawdown, but trails it on
CAGR. Only 8 cycles: AAPL 2020, MSFT held 2020-10..2023-06 (through 2022), AAPL 2023-24, AMZN 2024, MSFT 2025,
GOOGL, META, NVDA 2026: result rides a handful of picks. Trades in reports/mag7_rotation/trades.csv.

RSI / DD-RSI variants of adaptive on 11 names (CAGR / Sharpe):
                  QQQ        SPY        META       MSFT       GOOGL      AMZN       AAPL       NVDA       AMD        AVGO       TSLA
  adaptive        19.7/0.94  14.8/0.82  22.1/0.73  14.3/0.64  20.5/0.86  13.2/0.58  19.1/0.79  36.8/0.93  35.8/0.87  32.1/0.94  28.3/0.73
  adaptive+rsi    25.8/1.14  14.8/0.82  19.8/0.68  14.1/0.62  18.5/0.75  11.6/0.53  23.5/0.93  38.7/0.96  37.1/0.88  25.6/0.82  31.7/0.78
  adaptive+srsi   18.9/0.91  14.8/0.82  22.2/0.73  14.5/0.64  19.1/0.81   8.7/0.44  20.2/0.84  31.5/0.88  35.7/0.87  37.7/1.03  35.6/0.83
+rsi (0.50 put also at RSI(10) < 30; calls need RSI(14) under its signal) is better on 5 (QQQ 25.8/1.14 is the best QQQ
Sharpe so far), worse on 5; +srsi better on 4, worse on 5. Neither beats adaptive across names: noise, keep adaptive.

Mag 7 rotation, corrected signal (user: RSI(14) must cross DOWN through its EMA signal while below 50) plus a grid on
put expiry (30 DTE, 7 DTE weekly, "vol" = 7 DTE while the name's 20-day realized vol is above its 1-year median, else
30) and the hold/call switch ("RSI>=70" vs "DD<0" = call while the DD Independent score < 0, hold while >= 0, no RSI).
2020-03..2026, CAGR / Sharpe / max DD / CAGR 2020-22 / 2023+ / assignments:
  put 0.25d 30DTE  RSI>=70  22.6 / 0.84 / -42 /   2.4 / 38.9 /  5
  put 0.25d 30DTE  DD<0     15.5 / 0.65 / -36 /  -1.0 / 33.2 /  7
  put 0.25d 7DTE   RSI>=70  11.7 / 0.50 / -51 /  -7.6 / 27.6 /  4
  put 0.25d 7DTE   DD<0     25.8 / 0.89 / -42 /  -0.4 / 47.6 / 10
  put 0.25d volDTE RSI>=70  25.6 / 0.94 / -32 /  10   / 38   /  5   <- best Sharpe and drawdown of the grid
  put 0.25d volDTE DD<0     16   / 0.65 / -35 /  -3   / 37   /  8
  put 0.40d 30DTE  RSI>=70  20.9 / 0.79 / -39 /  14.2 / 25.7 /  4
  put 0.40d 30DTE  DD<0     18   / 0.66 / -45 /   5   / 32   / 13
  put 0.40d 7DTE   RSI>=70  11   / 0.48 / -52 /  -9   / 28   /  4
  put 0.40d 7DTE   DD<0      8   / 0.41 / -55 / -13   / 26   / 13
  put 0.40d volDTE RSI>=70  15   / 0.63 / -49 /  -5   / 31   /  4
  put 0.40d volDTE DD<0     14   / 0.56 / -58 /  -5   / 29   / 10
  (old cross-UP signal, 0.40d 30DTE RSI>=70: 29.5 / 1.02 / -39; equal-weight Mag 7 31.7 / 1.03 / -50; QQQ 17.8 / 0.78 / -36)
Cross-down is worse than cross-up at 0.40d (20.9 vs 29.5). Weekly puts alone hurt (more assignments into falls); weekly
only in high vol with 0.25d puts and RSI>=70 calls is the best cross-down cell (25.6 / 0.94 / -32), still under
equal-weight Mag 7 on CAGR but with a far smaller drawdown. DD-alone calls cut drawdown sometimes but churn (13 cycles at
0.40d) and lose CAGR in 5 of 6 cells; the 7DTE DD<0 0.25d cell (25.8) is the exception and has a flat 2020-22 half.
4-13 cycles per variant: no cell is statistically distinct from the others.

Mag 7 rotation + resell (user idea): holding assigned shares, the entry signal fires again on the name (RSI(14) crosses
down through its EMA while below 50) and the close is above the assigned strike minus the put premium -> sell the
shares at the next close (an open call too if it is in profit: buy it back at the ask), go flat, sell a fresh put.
CAGR / Sharpe / max DD / 2020-22 / 2023+ / assigned / called away / resold, vs the same cell without resell:
  put 0.25d 7DTE   RSI>=70 resell  37 / 1.04 / -45 /  12 / 58 / 11 / 5 /  5   (without: 12 / 0.50 / -51)  <- best CAGR
  put 0.40d volDTE RSI>=70 resell  31 / 1.12 / -40 /   6 / 52 / 14 / 6 /  8   (without: 15 / 0.63 / -49)  <- best Sharpe
  put 0.25d 7DTE   DD<0    resell  31 / 1.06 / -37 /   5 / 53 / 13 / 7 /  6   (without: 26 / 0.89 / -42)
  put 0.40d volDTE DD<0    resell  20 / 0.75 / -48 /  -6 / 47
  put 0.25d 30DTE  RSI>=70 resell  23 / 0.88 / -42 (unchanged, 1 resale); 0.25d volDTE RSI>=70 resell 22 / 0.85 / -32 (was 26 / 0.94)
  put 0.40d 30DTE  RSI>=70 resell  19 / 0.70 / -39 (was 21 / 0.79); 0.40d 7DTE RSI>=70 resell 16 / 0.58 / -73 (was 11 / 0.48)
  Equal-weight Mag 7 32 / 1.03 / -49; QQQ 18 / 0.78 / -36.
Resell helps most with short-DTE puts (more signals, faster re-entry): the two best cells beat equal-weight Mag 7 on
Sharpe with a smaller drawdown, and 0.25d 7DTE beats it on CAGR. It hurts the 30DTE cells slightly. Still 11-14 cycles,
in-sample grid of 24 cells: the winners are the max of many tries, not validated.

adaptive3 (adaptive2 with the bear-regime parts only while the name's 1-year beta to SPY <= 1.2) on 36 names (excl.
SNDK): all profitable, both halves + 33, Sharpe >= BH 22, smaller DD 36, CAGR >= BH 14, mean CAGR 18.2 vs BH 20.1
(adaptive 18.6, adaptive2 17.9). Fixes the high-beta damage (AVGO 32.1 = adaptive, was 23.2 on adaptive2; META 22.9,
MSFT 16.1 best of the three) but not CAT (13.5, beta <= 1.2) and loses adaptive2's QQQ edge (18.9 vs 22.3). UNH 2023+
still -10. Marking open shorts at the quoted ask instead of intrinsic ("q" rows, 10 names) moves CAGR by < 0.6 pt and
Sharpe by 0.01-0.07 (QQQ 19.2/0.97, MSFT 16.6/0.74): the intrinsic marks do not flatter the results.

Puts across earnings reports (branch engine/earnings-puts). Prompt: an outside study (Chronos-3 forecasts vs real
EOD chains, ~25-delta ~30-DTE puts sampled every 5 sessions, held to expiry at the bid) found puts whose window spans a
report earned +89 bp of collateral per trade vs +21 to +38 bp without, at the same win rate (~87%) and 5th percentile
(~-5%). Two new Module 27 modes keep the addendum phases (no new positions -4..0) and only let puts span a report:
`puts` sizes them to event_budget/combined_budget like `budget` but leaves stock alone (`budget` also trims stock
before every report, which a 10% name cap with a 10% shock always triggers); `span` uses normal size.
On AA, 37 names (CAGR / Sharpe / max DD): full AA 17.7% / 1.11 / -14.1%, AD (`puts`) 18.0% / 1.13 / -14.7%, AE (`span`)
15.4% / 1.02 / -14.6%. AD doubles put P&L (153k vs 73k) at nearly the same stock P&L; AE's full-size collateral crowds
out stock (1.29M vs 1.71M), the AB/AC pattern again. Split (capital reset): 2020-03..2022 AA 13.8% / 1.01, AD 13.5% /
0.99; 2023+ AA 21.8% / 1.23, AD 21.0% / 1.19 (puts 53k vs 16k, stock 941k vs 1.03M). AD loses in both halves: the
full-period gain is path, not edge. Rejected; AA stays.
Vol forecasts for sizing (stock-lab sizing_test, 37 names, weekly 5-session realised vol, 2020-03..2026-12): EWMA has
the best QLIKE (0.47 / 0.55 in Feb 2025+) and risk fit (std of return / forecast vol 1.05 / 1.07); Chronos-3 has the
lowest MAE but runs 2-3 points low (QLIKE 0.50 / 0.62, risk fit 1.19 / 1.23). Inverse-vol portfolios: EWMA, RV20 and
Chronos within 0.03 Sharpe of each other. Chronos-3 adds nothing for sizing; EWMA is the input to use.
Bug, not fixed: vol.har_rv_forecast clips a negative fitted variance to 1e-10, i.e. 0.02% annual vol (NVDA 2023-05-25,
LLY 2023-08-08, GS/ABBV 2024-11-13: realised 14-62%); about 1 forecast in 1,000. Only experiments/iv_timing uses it;
anything that sizes with it would put almost all weight on that name. Fix before use: fall back to RV_m (or fit on
log RV) when the fitted value is not positive.

RSI(14) divergence on QQQ (`experiments/rsi_divergence`, 2020-03..2026-12). Pivot = adj close is the min (max) of the
2k+1 sessions around it, signal k sessions later; bullish = lower price low with higher RSI low within 60 sessions,
bearish = mirror. 21-session forward return: all days +1.7% (win 66%); bull k3 +1.4% (n 8), k5 +3.0% (n 7); bear k3
+1.6% (n 26, win 73%), k5 +2.0% (n 23): bearish divergence is not followed by weakness, bullish adds nothing; n too
small anyway. Cash wheel, put on bull div (last 5 sessions): k3 4.6% / Sharpe 0.73 / DD -10%, k5 5.0% / 1.05 / -8%,
invested 7-9% of days (1-2 assignments) vs RSI(10) < 30 8.8% / 0.74. Flagship (0.25d puts, calls only below EMA50 &
DD<0) 22.2% / 1.05 / -23%; calls on bear div instead 18.1-18.2% / 0.87-0.89 / -35%; calls on downtrend or bear div
18.2-18.9% / 0.96 / -22% (2020-22 drops from 18.2% to ~10%). Divergence does not help the wheel; keep the flagship.

### 2026-12-13: backend flagship configs re-run on survivorship-corrected data (`.data/studies/flagship_history*.json`)

US/CA small-cap sector-accel flagship (`backend/survivorship_smallcap_study.py` FLAGSHIP_TRACE, delisted names
included), 2016..2026-11, ~122 months. Pre/post = compounded net return before / from 2020. SPY over the window ~+280%.

| config | total | CAGR | Sharpe | max DD | t | pre-2020 | 2020+ |
|---|---|---|---|---|---|---|---|
| adaptive (deployed: regime switch + SI gate + tl_support + 4x conviction) | +11,816% | 58.8% | 1.38 | -39.4% | 4.44 | +131% | +5,061% |
| core (tl_support + 4x conviction only) | +9,706% | 57.0% | **1.44** | **-30.8%** | **4.59** | +150% | +3,822% |
| middle (core + skip large-cap sleeves, keep commodities) | +4,051% | 45.6% | 1.10 | -60.7% | 3.47 | +166% | +1,463% |
| aggressive (core + skip all large-cap sleeves) | +6,720% | 53.1% | 1.13 | -55.8% | 3.55 | +151% | +2,619% |
| plain (no entry filter, equal weight: bare idea) | +2,294% | 36.7% | 1.03 | -39.7% | 3.27 | +143% | +886% |
| adaptive, 50 bps cost | +3,718% | 42.3% | 1.09 | -50.3% | 3.52 | +63% | +2,245% |
| plain, 50 bps cost | +797% | 24.1% | 0.76 | -47.7% | 2.43 | +74% | +416% |

Read: the regime/SI layers of adaptive add return but not risk-adjusted return: core has the better Sharpe, DD and t.
The bare idea (plain) still beats SPY after 50 bps, so the edge is not only the layers, but tl_support + conviction
roughly triple the bare total, and all of that extra is post-2020 (pre-2020 every config is +130..166%). Costs are
the biggest haircut: 50 bps takes adaptive from 58.8% to 42.3% CAGR and DD to -50%. Forward test started: LIVE_PICK
now freezes each formed month into `forward_ledger.jsonl`, scored by `backend/forward_score.py`.

### 2026-12-13: quality gates on the flagship (keep the better half of a sector's cheap small-caps, then cheapest P/B)

| config | total | CAGR | Sharpe | max DD | t | pre-2020 | 2020+ |
|---|---|---|---|---|---|---|---|
| core | +9,706% | 57.0% | 1.44 | -30.8% | 4.59 | +150% | +3,822% |
| core + revenue growth | +6,261% | 50.5% | 1.30 | -38.6% | 4.16 | +96% | +3,151% |
| core + net margin | +7,503% | 53.1% | 1.40 | -35.8% | 4.47 | +184% | +2,581% |
| plain | +2,294% | 36.7% | 1.03 | -39.7% | 3.27 | +143% | +886% |
| plain + revenue growth | +2,248% | 36.4% | 1.01 | -33.7% | 3.21 | +151% | +834% |
| plain + net margin | +3,318% | 41.5% | 1.15 | -44.6% | 3.67 | +186% | +1,096% |

Revenue growth does not help (hurts core, neutral on plain). Net margin improves the bare idea in both halves, but not
core. Dilution check on core's 672 picks (1-month return by trailing-year share growth): <=2% +2.3% mean / 53% hit,
>25% +3.9% / 51% hit, so heavy diluters (FCEL +188%, RDW +72%) were not worse over a one-month hold.

## 2026-12-13 — adaptive's si_days gate was a no-op; with real short interest it hurts
.data/short_interest.jsonl had been 0 bytes since 2026-12-08 (si_fetch opened it for writing before fetching; a failed run
truncated it), so adaptive's quality_gate="si_days" kept every candidate. Fixed: si_fetch writes to a temp file and swaps
it in only if rows came back; all readers now use .data/short_interest_polygon.jsonl (old file is root-owned). Refetched
from Polygon: 612,569 rows, 5,457 tickers, 2017-12-29 to 2026-11-30, no duplicates. Panel covers 1,852 names, 51% of cells.

| adaptive (survivorship-corrected, 0 bps) | total | CAGR | Sharpe | DD |
|---|---|---|---|---|
| gate off (empty file, prior result) | +11,816% | 58.8% | 1.38 | -39.4% |
| gate on (real SI) | +8,860% | 54.5% | 1.26 | -43.6% |
| core (no gate, for reference) | +9,706% | 57.0% | 1.44 | -30.8% |

Gate on is worse on every measure. Earlier adaptive results that beat core came from the empty file. Best risk-adjusted
config is core. flagship_history.json/html now hold the gate-on adaptive run. Next: drop si_days from adaptive or test
the rest of adaptive (regime switch, small_min, no_cash) without it.

## 2026-12-13 — NEW FLAGSHIP: core minus serial issuers (max_dil=0.30)
Filter: before picking the cheapest P/B in a sleeve, drop candidates whose split-consistent share count (sh_adj, PIT)
grew more than X over the last 12 months; no share data = keep. Survivorship-corrected, 0 bps.

| config | total | CAGR | Sharpe | DD |
|---|---|---|---|---|
| core | +9,706% | 57.0% | 1.44 | -30.8% |
| **core, max_dil 0.30 (flagship)** | **+13,320%** | **61.9%** | **1.55** | **-25.6%** |
| adaptive (real SI) | +8,860% | 54.5% | 1.26 | -43.6% |
| adaptive, max_dil 0.15 | +9,958% | 56.2% | 1.30 | -38.9% |

Both configs improve on every measure. Adopted as flagship by user: CONFIG default and LIVE_PICK now "flagship";
adaptive moved to flagship_history_adaptive.*. December book (2026-11-30): SPIR, DQ, SEDG, ATO, AMZN, MNST; FCEL and
RDW are filtered out (Hydrogen sleeve skips). Pending robustness: core 0.15, adaptive 0.30. Caveat: thresholds 0.15/0.30
chosen after seeing the serial-diluter screen; not yet split-half tested.

### max_dil sweep (core) and split halves (H1 to 2021-09, H2 after)
| max_dil | total | CAGR | Sharpe | DD | H1 | H2 |
|---|---|---|---|---|---|---|
| none | +9,706% | 57.0% | 1.44 | -30.8% | +1,313% / 1.59 | +594% / 1.27 |
| 0.15 | +7,825% | 53.7% | 1.47 | -25.0% | +1,187% / 1.60 | +516% / 1.32 |
| 0.20 | +13,284% | 61.9% | 1.56 | -29.6% | +1,396% / 1.66 | +795% / 1.44 |
| 0.25 | +14,043% | 62.8% | 1.57 | -25.6% | +1,662% / 1.72 | +703% / 1.41 |
| **0.30** | **+13,320%** | **61.9%** | **1.55** | **-25.6%** | **+1,506% / 1.66** | **+736% / 1.44** |
| 0.40 | +12,060% | 60.4% | 1.55 | -25.6% | +1,522% / 1.64 | +650% / 1.46 |
| 0.50 | +14,491% | 63.3% | 1.58 | -25.6% | +1,566% / 1.68 | +776% / 1.47 |

Plateau from 0.20 to 0.50: every cap beats core in both halves on return and Sharpe. 0.15 is too tight (cuts growth
issuers too). Kept 0.30, the middle of the plateau, rather than the best cell. Adaptive does not benefit: max_dil 0.30
gives +8,721% / 1.23 / -45.1% (vs +8,860% / 1.26 without), 0.15 gives +9,958% / 1.30; noise around a weaker base.

## 2026-12-13 — Flagship rebalance timing: entry delay and semi-monthly (`backend/rebal_timing_score.py`)
Daily-close rescoring of the flagship (core + max_dil 0.30) books, 2016-09 to 2026-12. Day +0 reproduces the engine (+12,770% vs +13,320%).

| arm | total | Sharpe | DD | net 25 bps/side |
|---|---|---|---|---|
| monthly, trade day +0 | +12,770% | 1.55 | -32.2% | +7,699%, Sh 1.41 |
| monthly, +1 | +13,362% | 1.53 | -36.1% | +8,058%, Sh 1.39 |
| monthly, +2 | +9,034% | 1.45 | -41.1% | +5,435%, Sh 1.31 |
| monthly, +3 | +6,869% | 1.36 | -40.9% | +4,123%, Sh 1.22 |
| monthly, +5 | +7,494% | 1.37 | -39.7% | +4,502%, Sh 1.24 |
| semi-monthly (month-end + 15th books), +0 | +3,689% | 1.18 | -42.8% | +1,550%, Sh 0.95 |

- Trade the new book on the 1st trading day (2nd at latest); day +2 on gives up a third or more, mostly in H2 (+726% at +0 vs +266% at +5).
- Semi-monthly is rejected: books formed on the 15th alone (MID_MONTH=1 trace) make only +933%; the signal is a month-end one.
- Caveat: raw closes, daily moves < -65% / > +200% zeroed as splits.

## 2026-12-13 — Flagship criteria on large caps (`engine/experiments/largecap_criteria.py`)
Universe: PIT top 100 by market cap (`top_pit.py 100`), monthly 2019-06 to 2026-12, 9,100 stock-months. Monthly rank IC vs next-month return:
sector accel -0.014 (t -0.7), cheap P/B -0.011 (t -0.5), low share growth +0.010 (t 0.7), A/D divergence -0.008 (t -0.5). **None predicts on large caps.**
Flagship-like book (top-10 sector, cheaper-half P/B, share growth <= 30%; ~3 names, empty in 35 of 90 months -> hold the top 100): +245%, Sharpe 0.82, DD -28%
vs equal-weight top 100 +155%, Sharpe 0.86, DD -25%. Higher return comes from concentration, not better risk-adjusted; with ICs ~0 it is luck.
A/D divergence on QQQ (17 of 134 months) and the Mag 7 pooled (135 signals: +8.5% 3m vs +8.4% otherwise) also has no edge.
Conclusion: the flagship's edge is a small-cap phenomenon; don't use its criteria to pick mega caps. Not tested: tl_support entry.
Sector P/E bottom signal (backend/sector_pe_bottom_scan.py + sector_bottom_backtest.py, 2026-12-08..13). Per sector or
theme ETF: comp_z = mean expanding z of log P/E, implied forward P/E, P/B vs its own history; bottom = comp_z <= -1 and
up >= 0.25 off its 6-month low, minus selloff bottoms (px_sh >= 0.5: P/E fall mostly from price, rel6 -3.5%). Portfolio:
equal-weight ETFs that fired in the last 6 months, next-month excess vs equal-weight all sector ETFs.
- Today's rosters, survivor-only: +9.6%/yr t 2.38, 92 months, hold 3m +17%/yr t 2.92 (month-end offset luck: 6m fair ~+7%).
- Weekly refuted: +2.2%/yr t 0.56 (z noise fires the turn).
- + 1,420 delisted names in their GICS sector: +8.6% t 2.28; GICS sectors alone ~0 (+0.7% t 0.09).
- + 781 delisted names in themes by EODHD industry (PIT=0): +6.7% t 1.82, themes +6.9% t 1.78.
- BEST-EFFORT TRUTH, point-in-time rosters from SEC N-PORT (quarterly from 2019-Q3, 70 ETFs, fetch_nport_rosters.py):
  +3.5%/yr t 0.71, hit 48%, excess DD -30%; themes +4.5% t 0.91; GICS 0.0; hold 3m +6.9% t 0.89; 0 of 54 grid combos
  t>2 (was 15%). Most of the edge was survivorship. Kept as an info-only scan; paper trade logs each completed month to
  backend/sector_bottom_paper.csv (first: 2026-11 XRT, WOOD, MSOS) to test it forward.
- Chain-linked sector multiples (CHAIN=1, default: each month's change over names held at both ends, so quarterly
  roster changes stop making the aggregate jump), PIT rosters: all ETFs +6.3%/yr t 1.12, excess DD -23% (unchained
  same day +4.3% t 0.81, -31%); themes +7.1% t 1.30, both halves positive (2019-22 +9.7%, 2023-26 +4.5%); hold 3m
  +2.6%; 0 of 54 grid combos t>2. Better method, still not significant: info only, wait for the paper log.
- P/S z added to comp_z (PS=1): refuted, all +6.3% t 1.12 -> +0.6% t 0.09, themes +7.1% -> +1.1%. Default stays off.
- Validation of the deployed rule (sector_bottom_backtest.py VALIDATE=1, PIT + CHAIN scan, +6.3%/yr): placebo (each
  sector's signal shifted by a random lag, 1,000 runs) mean -1.7%/yr, 95th pct +4.9%, p 0.023: the TIMING beats random
  timing in the same sectors. Leave one sector out +4.0..+10.7% (no single carrier; Rare Earth, Oil, Psychedelics,
  LatAm matter most). Factor alpha +7.0% t 1.25 (small-cap loading +0.34 t 2.3, value/momentum/EM/materials ~0).
  Costs 25bp one way: +5.5% t 0.98 (27%/mo turnover). Block bootstrap 95% -1.6..+16.9%, P(<=0) 0.05.
  Read: probably a real timing effect, size uncertain (could be ~0 to large); vs the plain benchmark still not t>2.
### 2026-12-12: sector acceleration techniques and the small-cap flagship stress test (`backend/accel_window_study.py`, `VERIFY_SMALL=1 backend/survivorship_smallcap_study.py`)

Acceleration techniques (accel_window_study, top-10 sectors, cheapest P/B, today's rosters, 134 months; Sharpe / net of 30bps / top-10 overlap with accel_3mo):
accel_3mo 1.09 / 2130% / 100; accel_3mo vs SPY 1.06 / 2011% / 97; MACD histogram 63/126/42d 0.94 / 1227% / 55;
blend 2/3/4mo 0.95 / 1091% / 57; 6mo quadratic curvature 0.85 / 844% / 75; risk-adjusted accel 0.91 / 690% / 61;
13612W 0.80 / 525% / 37 and 12-1 momentum slope 0.77 / 461% / 23 (both from month 15, where accel_3mo = 1.06).
Nothing beats accel_3mo, but accel_2mo / accel_4mo give 393% / 1149%: the 3mo result is window-sensitive.

Flagship with_delisted_small (accel top-10 sectors, cheapest drift-adjusted P/B under $2B, $5M dvol floor, value-trap
filter, A/D-divergence names weighted 4x, monthly; delisted names included while alive):

| sector signal | period | cost | total | CAGR | Sharpe | DD | SPY Sharpe |
|---|---|---|---|---|---|---|---|
| accel_3mo | full (122m) | 0 | 3360% | 41.7% | 1.15 | -32% | 0.97 |
| accel_3mo | full | 50bps | 1205% | 28.7% | 0.88 | -41% | 0.97 |
| accel_3mo | 2021+ | 50bps | 266% | 25.3% | 0.83 | -41% | 0.95 |
| accel_2mo | 2021+ | 50bps | -40% | -8.5% | -0.09 | -64% | 0.94 |
| accel_4mo | full | 50bps | 220% | 11.9% | 0.45 | -57% | 0.95 |
| blend 2/3/4 | full | 50bps | 1434% | 30.5% | 0.93 | -38% | 1.00 |
| blend 2/3/4 | 2021+ | 50bps | 218% | 22.0% | 0.76 | -38% | 1.01 |

At 50bps the flagship beats SPY on total return only with more risk; risk-adjusted it is below SPY (0.88 vs 0.97).
Survivorship bias is small (October run: -5% total). The 2021+ split is not out-of-sample (parameters were tuned on it).
Turnover was not measured, so 50bps is an assumption; 25bps not run.
Mag 7 rotation: regime / intraday inputs and an out-of-sample basket (OTHERS = 19 non-Mag 7 stocks: AMD AVGO MU JPM GS
BAC V XOM CVX UNH LLY ABBV JNJ WMT COST KO CAT GE HD; same rules, picked on Mag 7). All cells: call at RSI>=70, resell.
"bear" = 0.15-delta puts while SPY is bear/strong_bear; "intra" = the signal session closed below its open.
CAGR / Sharpe / max DD / 2020-22 / 2023+:
                         Mag 7                       others
  0.25d 7DTE             37 / 1.04 / -45 / 12 / 58   46 / 1.15 / -34 / 26 / 62
    + intra              35 / 1.03 / -45             45 / 1.17 / -34
    + bear               33 / 1.00 / -45 /  4 / 59   42 / 1.09 / -30
  0.25d volDTE           22 / 0.85 / -32             35 / 1.08 / -34
  0.40d volDTE           31 / 1.12 / -40 /  6 / 52   42 / 1.20 / -38 / 23 / 57
    + intra              24 / 0.90                   38 / 1.15
    + bear               27 / 1.10 / -34 / -1 / 51   40 / 1.17 / -37 / 36 / 44
  0.40d 7DTE             16 / 0.58 / -73             18 / 0.69 / -36
  0.40d 30DTE no resell  21 / 0.79 / -39             14 / 0.56 / -58
  equal weight (daily)   32 / 1.03 / -49 / 16 / 45   25 / 1.22 / -28 / 19 / 30
Out-of-sample holds: both Mag 7 winners (0.25d 7DTE, 0.40d volDTE, with resell) beat the OTHERS basket's equal weight on
CAGR by 17-21 pts at a similar Sharpe, profitable in both halves. Regime and intraday filters do not help: fewer signals,
lower CAGR, at most a few points less drawdown. Current best rule: put 0.25d 7DTE (or 0.40d, 7DTE only in high vol),
call at RSI>=70, resell on a repeat signal in profit.

Timing (user idea): puts only filled on one weekday or part of the month; a signal stays armed 5 sessions until then.
Every filter loses to "any day" on Mag 7 (CAGR 6-30 vs 37 / 31); on OTHERS only Thu fills (0.25d 7DTE: 38 / 1.36 /
-26) and Fri fills (0.40d volDTE: 38 / 1.30 / -30) improve Sharpe, and the best weekday differs per basket and per
rule: noise. Skipping signals costs more than the timing gains. Time of day untestable (EOD option quotes only).

Rotation rule run on each name alone (36 names, put 0.25d 7DTE or 0.40d volDTE, RSI>=70 calls, resell): all
profitable, smaller DD on all 36, but mean CAGR 10.9 / 11.0 vs buy-hold 20.1, CAGR >= BH on only 6 / 5 names. The
signal is rare on one name and the cash idles: the rotation's edge needs a basket.

Distance below the all-time high (since 2019), 0.25d 7DTE / 0.40d volDTE, resell; CAGR / Sharpe / max DD:
  Mag 7: none 37/1.04/-45, 31/1.12/-40; near (<=10% off) 2/0.21, 9/0.46; far (>=20% off) 25/0.78/-59, 20/0.68/-59;
         rank (closest to the high first) 35/1.02, 31/1.09; delta (0.40 put when >=20% off) 29/0.91, 31/1.12
  others: none 46/1.15/-34, 42/1.20/-38; near 15/0.91/-27, 30/1.37/-18; far -, 24/0.79/-53; rank -, 13/0.58;
          delta 35/0.98/-54, 42/1.20/-38
No ATH rule beats "none" on both baskets; "near" on OTHERS 0.40d is the only Sharpe gain (1.37, -18 DD) and fails on
Mag 7 (9%). Not used.

Fill timing: same close (signal read ~15:45, traded before the bell; slightly optimistic) vs next session:
  Mag 7 0.25d 7DTE 19/0.66/-60 vs 37/1.04/-45; 0.40d volDTE 29/0.89/-59 vs 31/1.12/-40
  others 0.25d 7DTE 7/0.36/-59 vs 46/1.15/-34; 0.40d volDTE 24/0.90/-31 vs 42/1.20/-38
A one-day shift halves the result: the one-position rotation rides 11-19 path-dependent assignments, so the 37 / 46
headline numbers are luck of the path, not a robust edge. Next: several positions at once (book(), 1/N of equity each).

Multi-position book (book(): up to N names at once, each new put sized at 1/N of equity and secured by the cash not
backing other puts; best DD scores first; same RSI cross-down puts, RSI>=70 calls, resell). CAGR / Sharpe / max DD /
2020-22 / 2023+ / % invested, next-session vs same-close fills:
  others 3 slots 0.25d 7DTE    41/1.67/-25/32/47/88   vs 30/1.27/-22
  others 5 slots 0.25d 7DTE    25/1.40/-21            vs 27/1.48/-17
  others 5 slots 0.40d volDTE  31/1.55/-21/24/35/85   vs 21/1.24/-19
  others 10 slots 0.25d 7DTE   18/1.39/-18            vs 18/1.52/-16
  all 26 3 slots 0.40d volDTE  38/1.42/-32/33/42/91   vs 30/1.21/-25
  all 26 5 slots 0.25d 7DTE    30/1.43/-24/18/40/86   vs 17/0.88/-36
  all 26 5 slots 0.40d volDTE  28/1.40/-23/28/29/87   vs 25/1.21/-25
  all 26 10 slots 0.25d 7DTE   21/1.38/-20/13/27/73   vs 20/1.37/-22
  all 26 10 slots 0.40d volDTE 22/1.35/-22/14/29/77   vs 20/1.34/-25
  Mag 7 3-5 slots: 9-17% (only 7 names, 39-62% invested): too few names for a book.
  (1 slot: others 46/1.15/-34 vs 7/0.36/-59; equal weight others 25/1.22/-28, Mag 7 32/1.03/-49, QQQ 18/0.78/-36)
More slots trade CAGR for robustness: at 10 slots on 26 names the fill-day shift moves CAGR by 1-2 pts (vs 30-40 at 1
slot), Sharpe 1.35-1.38 on both timings, drawdown -20 to -25, both halves profitable, 100+ assignments. That is the
first version that is not path luck. Best robust pick: all 26 names, 5-10 slots, 0.40d volDTE puts (Sharpe 1.21-1.40,
DD -22 to -25 on both timings). Next: top-50 basket (fetch running), and lifting the 73-77% invested level.

Book with idle cash parked in SPY (park=True: cash not securing a put earns SPY's daily return, rebalanced at the
close, no costs), all 26 names, CAGR / Sharpe / max DD, next vs same close:
  5 slots 0.25d 7DTE    31/1.32/-26 vs 18/0.83/-38   (no park 30/1.43/-24 vs 17/0.88/-36)
  5 slots 0.40d volDTE  30/1.31/-24 vs 26/1.10/-27   (no park 28/1.40/-23 vs 25/1.21/-25)
  10 slots 0.25d 7DTE   22/1.13/-25 vs 20/1.04/-27   (no park 21/1.38/-20 vs 20/1.37/-22)
  10 slots 0.40d volDTE 24/1.15/-26 vs 20/1.05/-27   (no park 22/1.35/-22 vs 20/1.34/-25)
  all 26 equal weight 27.6/1.25/-27; SPY 13.4/0.73/-29
Parking adds 1-2 pts CAGR but costs 0.1-0.25 Sharpe and 2-5 pts drawdown: keep T-bills. Against the same 26 names held
equal weight, the 5-slot 0.40d volDTE book wins on all three with next-session fills (28/1.40/-23) and roughly ties
with same-close fills (25/1.21/-25); the 10-slot books give up ~6 pts CAGR for +0.1 Sharpe and ~5-7 pts less drawdown.

Top-50 extension: 23 new large caps fetched (ORCL NFLX MA PG PLTR CRM CSCO IBM MRK PM ABT LIN MCD PEP TMO WFC MS AXP TXN
QCOM ADBE AMAT DIS), an out-of-sample basket for rules picked on the first 26. Book (RSI cross-down puts, RSI>=70 calls,
resell), CAGR / Sharpe / max DD / 2020-22 / 2023+, next vs same close:
  new 23 equal weight          16/0.82/-28/11/20
  new 23 5 slots 0.25d 7DTE    13/0.85/-23/7/17      vs 10/0.59/-46
  new 23 5 slots 0.40d volDTE  14/0.86/-37/6/20      vs  9/0.59/-28
  new 23 10 slots 0.25d 7DTE   12/0.95/-21/3/19      vs 12/0.91/-28
  new 23 10 slots 0.40d volDTE 13/0.97/-22/7/18      vs 10/0.74/-23
  top 49 equal weight          22/1.07/-26/15/27
  top 49 5 slots 0.25d 7DTE    26/1.30/-32/13/36     vs 19/0.89/-39
  top 49 5 slots 0.40d volDTE  20/1.08/-29           vs 21/1.12/-22
  top 49 10 slots 0.25d 7DTE   19/1.19/-26/7/29      vs 14/0.83/-36
  top 49 10 slots 0.40d volDTE 18/1.20/-17/17/19     vs 21/1.24/-18/17/23   <- most robust
Out of sample (new 23) the book is profitable in every cell and both halves but trails equal weight by 2-7 pts CAGR,
with Sharpe about equal (0.74-0.97 vs 0.82) and drawdown similar or smaller. On the full 49 the 10-slot 0.40d volDTE book
is the most stable result so far: 18-21% CAGR, Sharpe 1.20-1.24, max DD -17/-18 on both fill timings, both halves
profitable, 100+ assignments, vs equal weight 22/1.07/-26. Conclusion: the strategy is a lower-drawdown way to own a
large-cap basket (same-or-better Sharpe, ~8 pts less drawdown), not a return booster; the high 1-slot numbers were path
luck. Final rule: 49 large caps, up to 10 positions at 1/10 equity, 0.40-delta puts (7DTE while the name's 20-day RV is
above its 1-year median, else 30DTE) on an RSI(14) cross-down below 50 (best DD scores first), hold if assigned,
20-delta 30DTE call at RSI>=70, sell (and close a profitable call) on a repeat signal above cost; idle cash in T-bills.

## Time of day (5-minute option quotes), 2026-12-11

Test: for every put the final-rule book sold (top 49, 10 slots, 0.40 delta, vol expiry), the same contract's bid at
5-minute marks of the fill session vs the EOD bid the backtest uses (ThetaData `chain_5m`, 99% quoted). Same strike and
expiry, so the payoff is identical: the bid gap is the whole timing effect. bp/yr = summed gap / equity / 6.8 years.

| Mark | Next session: median / mean gap, win, bp/yr | Signal day (same close): median / mean gap, win, bp/yr |
|---|---|---|
| 09:45 | +3.0% / +8.6%, 55%, +51 | -17% / -18%, 19%, -143 |
| 10:30 | +2.9% / +6.9%, 56%, +48 | -10% / -11%, 32%, -91 |
| 11:00 | +2.9% / +8.0%, 57%, +50 | -6% / -8%, 35%, -68 |
| 12:00 | +3.1% / +4.9%, 56%, +36 | -5% / -6%, 36%, -50 |
| 14:00 | +1.2% / +2.7%, 52%, +21 | -2% / -2%, 39%, -12 |
| 15:45 | +0.6% / +0.9%, 51%, +7 | 0% / 0%, 47%, +1 |
| 15:55 | 0% / -0.7%, 42%, -8 | 0% / -1%, 37%, -10 |

- Next session: selling 09:45-11:00 beats the close by ~3% of premium (median), +0.3-0.5 pts CAGR. Small but consistent.
- Signal day: puts get richer into the close (the dip that makes the signal), so an early same-day sale loses ~10-18%.
  15:45 ≈ the close, so the same-close backtest is reachable at 15:45 (signal still provisional then).
- Rule update: fill the put the morning after the signal, 09:45-11:00. Script: engine/reports/tod.py (scratch).

## Regime and intraday volatility as inputs on the book, 2026-12-11

Earlier regime/intraday tests ran on the single-position rotation (path luck); retested on the 10-slot book via
`book(..., adapt=)`, adapt(tk, d) -> (put delta or None, put days, call RSI threshold). Regime = SPY `bt.regime`
bear/strong_bear. Intraday vol = 20-day Parkinson (high/low) vol above its 1-year median; "whipsaw" = Parkinson/close-to-close
vol ratio above its median. CAGR / Sharpe / max DD, next session | same close.

Top 49 (scripts engine/reports/book_adapt.py):
| Variant | Next | Same |
|---|---|---|
| base: 0.40d, 7 DTE if RV high else 30, call RSI>=70 | 18.0 / 1.20 / -17 | 20.8 / 1.24 / -18 |
| ivol picks expiry instead of RV | 19.3 / 1.23 / -16 | 19.4 / 1.21 / -17 |
| **regime defensive: bear -> 0.25d 30 DTE puts, calls at RSI>=60** | **18.9 / 1.36 / -14** | **19.2 / 1.34 / -15** |
| bear -> 0.50d puts (buy the dip) | 19.0 / 1.23 / -17 | 20.0 / 1.34 / -16 |
| bear -> no puts | 13.2 / 1.08 / -16 | 17.6 / 1.27 / -17 |
| bear -> no calls | 18.5 / 1.26 / -15 | 17.7 / 1.13 / -18 |
| ivol high -> 0.25d 7 DTE, else 0.40d 30 | 18.0 / 1.24 / -16 | 19.0 / 1.21 / -22 |
| whipsaw -> 0.50d | 17.1 / 1.13 / -19 | 18.1 / 1.15 / -18 |
| whipsaw -> no calls | 19.1 / 1.20 / -22 | 16.4 / 1.03 / -23 |
| ivol high -> calls RSI>=60 | 17.1 / 1.19 / -17 | 19.0 / 1.17 / -16 |

Split check (book_adapt_oos.py): regime defensive vs base
| Universe | Base next | Regime next | Base same | Regime same | Equal weight |
|---|---|---|---|---|---|
| old 26 | 22.3 / 1.35 / -22 | 22.0 / 1.68 / -16 | 20.1 / 1.34 / -25 | 18.7 / 1.40 / -20 | 27.6 / 1.25 / -27 |
| new 23 | 13.2 / 0.97 / -22 | 10.8 / 0.94 / -18 | 9.6 / 0.74 / -23 | 12.8 / 1.00 / -21 | 16.2 / 0.82 / -28 |

- Regime defensive lowers max DD in all 4 split cells (2-6 pts) and raises Sharpe in 3 of 4; CAGR mixed (-2.4 to +3.2).
  Adopted as the regime layer: it trades return for drawdown, consistent with what the strategy is.
- Intraday vol (Parkinson level or whipsaw ratio) as expiry/delta/call switch: no variant better on both timings. Dropped;
  intraday enters only through the time-of-day fill (09:45-11:00 next morning).

Current rule: base rule (top-50 entry) + in SPY bear/strong_bear regime sell 0.25d 30 DTE puts and calls at RSI>=60;
put fills 09:45-11:00 the morning after the signal.

## 3- and 5-slot books out of sample, 2026-12-12

The 3-slot books that beat equal weight on the first 26 (others 41/1.67/-25, all 26 38/1.42/-32) on the new 23 and top 49
(engine/reports/book50_3slot.py). CAGR / Sharpe / max DD, next session | same close:
| Universe, slots, put | Next | Same | Equal weight |
|---|---|---|---|
| new 23, 3, 0.25d 7DTE | 11.6 / 0.65 / -30 | 7.2 / 0.43 / -40 | 15.7 / 0.80 / -28 |
| new 23, 3, 0.40d vol | 12.6 / 0.63 / -55 | 14.0 / 0.71 / -40 | |
| new 23, 5, 0.25d 7DTE | 12.4 / 0.84 / -23 | 10.1 / 0.58 / -46 | |
| new 23, 5, 0.40d vol | 13.8 / 0.85 / -37 | 9.0 / 0.58 / -28 | |
| top 49, 3, 0.25d 7DTE | 21.6 / 1.01 / -25 | 16.7 / 0.76 / -47 | 21.7 / 1.05 / -26 |
| top 49, 3, 0.40d vol | 14.3 / 0.75 / -28 | 17.2 / 0.80 / -31 | |
| top 49, 5, 0.25d 7DTE | 25.3 / 1.28 / -32 | 18.5 / 0.88 / -39 | |
| top 49, 5, 0.40d vol | 19.1 / 1.05 / -29 | 21.3 / 1.13 / -22 | |
3 slots does not carry out of sample: below equal weight on every new-23 cell, drawdowns up to -55. The 41/38% results
were concentration luck on the tuning names. Fewer slots = more path dependence; 10 slots stays the robust choice.

## ADX / +DI / -DI (daily, Wilder 14; `indicators.dmi`) on the book, 2026-12-12

10-slot book, base = current rule (regime defensive). Variants override puts/calls by the name's own DMI
(engine/reports/book_dmi.py). CAGR / Sharpe / max DD, next | same:
| Variant | old 26 next | old 26 same | new 23 next | new 23 same |
|---|---|---|---|---|
| base | 21.7/1.66/-16 | 18.5/1.38/-20 | 10.6/0.92/-18 | 12.6/0.99/-21 |
| **strong down (ADX>25, -DI>+DI): 0.25d 30DTE put** | **21.2/1.77/-11** | **18.6/1.42/-14** | **11.8/1.04/-16** | **12.4/1.03/-19** |
| strong down: no put | 19.5/1.52/-16 | 19.4/1.41/-22 | 11.1/1.02/-14 | 12.6/1.07/-16 |
| strong up (ADX>25, +DI>-DI): 0.50d put | 22.1/1.67/-15 | 19.1/1.40/-20 | 10.4/0.90/-18 | 12.4/0.99/-21 |
| strong up: no calls | 20.6/1.61/-13 | 18.1/1.35/-21 | 11.6/0.93/-20 | 13.5/0.99/-25 |
| -DI>+DI: calls at RSI>=60 | 21.7/1.66/-16 | 18.4/1.37/-20 | 10.1/0.87/-18 | 12.0/0.95/-21 |
| ADX<20: 0.40d 7DTE put | 20.4/1.55/-15 | 20.0/1.32/-21 | 9.2/0.75/-22 | 10.7/0.80/-24 |
| combo (up 0.50d no calls, strong down no put) | 19.2/1.46/-16 | 20.5/1.43/-23 | 12.6/1.09/-15 | 12.5/0.94/-20 |
Equal weight: old 26 27.2/1.23/-27, new 23 15.7/0.80/-28.
- Strong downtrend -> 0.25d 30DTE put raises Sharpe and cuts max DD in all 4 cells (DD -2 to -6 pts), CAGR -0.5..+1.2.
  Adopted. It extends the regime layer from SPY to the name's own trend.
- Everything else mixed or worse. ADX<20 weekly puts are worst out of sample (range weeklies get run over).

Current rule: puts 0.25d 30DTE when SPY is in a bear regime OR the name is in a strong downtrend (ADX>25, -DI>+DI);
else 0.40d, 7DTE if 20-day RV > 1y median else 30DTE. Calls 0.20d 30DTE at RSI>=70 (60 in a bear regime). Rest unchanged.

## Sideways range rule (user idea), 2026-12-12

Put on RSI(14) crossing DOWN its signal while sideways (ADX < 20 or 25) with RSI in a band around 50; holding shares ->
call on RSI crossing UP its signal under the same conditions (optionally also RSI>=70). 10-slot book, regime-defensive put
sizing (engine/reports/book_range.py, `book(entry=, calls=)`). CAGR / Sharpe / max DD, next | same:
| Variant | old 26 next | old 26 same | new 23 next | new 23 same |
|---|---|---|---|---|
| current rule (cross-down <50, RSI>=70 calls) | 21.7/1.66/-16 | 18.5/1.38/-20 | 10.6/0.92/-18 | 12.6/0.99/-21 |
| ADX<20, RSI 45-55, cross-up calls | 20.4/1.50/-20 | 19.3/1.39/-20 | 11.3/0.99/-15 | 11.1/0.91/-15 |
| ADX<20, RSI 45-55, cross-up or RSI>=70 | 20.2/1.59/-20 | 16.3/1.21/-22 | 9.8/0.89/-13 | 11.8/1.06/-14 |
| ADX<20, RSI 40-60, cross-up calls | 15.3/1.12/-26 | 15.9/1.12/-24 | 8.1/0.68/-17 | 9.6/0.79/-20 |
| ADX<25, RSI 45-55, cross-up calls | 19.3/1.41/-22 | 17.3/1.19/-23 | 10.4/0.87/-17 | 11.7/0.98/-16 |
| ADX<25, RSI 40-60, cross-up or RSI>=70 | 16.6/1.26/-21 | 15.4/1.04/-27 | 11.4/0.94/-17 | 12.5/1.06/-16 |
| no ADX, RSI 40-60, cross-up or RSI>=70 | 14.4/1.11/-23 | 14.5/1.05/-24 | 10.6/0.85/-19 | 7.9/0.69/-21 |
- Tight band (45-55) beats the wide one (40-60) everywhere; ADX<20 beats ADX<25 on the tuning names; the ADX filter beats none.
- Best range version (ADX<20, 45-55) cuts max DD on the new 23 (-13..-15 vs -18..-21) but loses 3-5 pts DD and up to
  0.16 Sharpe on the old 26 and ~1 pt CAGR. Not adopted: no cell-by-cell improvement over the current rule.
- Cross-up calls get called away more (fewer upside rebounds kept); the RSI<50 cross-down entry is what does the work.

## Put entry by RSI level at the cross-down, 2026-12-12

Put on RSI(14) crossing DOWN its signal, by RSI level at the cross; current rule otherwise (regime/ADX-defensive puts)
(engine/reports/book_level.py). CAGR / Sharpe / max DD:
| RSI at cross | old 26 next | old 26 same | new 23 next | new 23 same |
|---|---|---|---|---|
| **<50 (current)** | **21.2/1.77/-11** | **18.6/1.42/-14** | **11.8/1.04/-16** | **12.4/1.03/-19** |
| >=50 | 17.3/1.35/-19 | 18.0/1.22/-22 | 10.9/0.89/-20 | 12.2/1.01/-19 |
| any level | 21.7/1.65/-19 | 18.7/1.23/-22 | 14.2/1.06/-24 | 12.8/0.98/-25 |
| <40 | 14.5/1.79/-7 | 14.5/1.52/-10 | 7.6/0.78/-11 | 6.9/0.75/-11 |
| 40-50 | 22.4/1.84/-14 | 18.0/1.40/-20 | 9.6/0.84/-20 | 10.3/0.89/-18 |
| 50-60 | 16.8/1.29/-22 | 13.0/0.91/-29 | 13.3/1.11/-15 | 9.3/0.80/-18 |
| 60-70 | 15.5/1.31/-16 | 16.1/1.37/-17 | 8.1/0.75/-17 | 8.7/0.87/-16 |
| >=70 | 11.7/1.77/-7 | 10.4/1.37/-15 | 5.2/0.63/-16 | 5.4/0.70/-16 |
Equal weight: old 26 27.2/1.23/-27, new 23 15.7/0.80/-28.
- Cross-down above 50 is worse than below 50 in all 4 cells (Sharpe -0.02..-0.42, DD up to -8 pts): more assignments at
  higher prices. "Any level" adds CAGR (more trades, more invested) but costs 5-9 pts of max DD.
- Lower RSI at the cross = safer (fewer trades, smaller DD), higher = riskier. <50 is the best trade-off. Kept.

## Exit on RSI cross-down above 50 (user idea), 2026-12-12

Close the name when RSI(14) crosses DOWN its signal while RSI >= 50 (or 60): buy back the short (or keep puts), sell the
shares at the fill session, free the slot. Current rule otherwise (engine/reports/book_exit.py, `book(exit=, exit_puts=)`).
CAGR / Sharpe / max DD:
| Variant | old 26 next | old 26 same | new 23 next | new 23 same |
|---|---|---|---|---|
| **current rule (no exit)** | **21.2/1.77/-11** | **18.6/1.42/-14** | **11.8/1.04/-16** | **12.4/1.03/-19** |
| exit all >=50 | 16.2/1.35/-14 | 15.7/1.32/-12 | 10.1/0.93/-20 | 10.7/0.96/-22 |
| exit shares+calls >=50 | 16.7/1.38/-15 | 16.7/1.37/-13 | 11.1/1.03/-19 | 10.7/0.96/-22 |
| exit all >=60 | 13.3/1.01/-18 | 17.3/1.29/-15 | 11.0/0.99/-17 | 9.5/0.79/-22 |
| exit shares+calls >=60 | 13.4/1.01/-18 | 17.0/1.27/-15 | 11.0/0.99/-17 | 8.6/0.71/-26 |
| exit all >=50, no calls | 16.9/1.41/-13 | 15.5/1.32/-11 | 10.2/0.92/-20 | 11.0/0.99/-22 |
| exit shares+calls >=50, no calls | 17.3/1.42/-15 | 16.6/1.37/-13 | 11.0/0.99/-19 | 10.1/0.90/-22 |
- Every exit variant loses 1-5 pts CAGR vs the current rule; Sharpe lower in 27 of 28 cells; max DD mostly worse.
- Why: 95-206 exits sell shares that are often still below cost after assignment (the exit locks the loss the call/resell
  rule would recover) and cut invested time from ~77% to ~63%; assignments rise (54% more puts re-sold on new names).
  Not adopted.

## 2026-12-12 Book: profit-only / touched-70 exits, weekly RSI, rolling Sortino (49 large caps, 10 slots, current rule)
Cells: old 26 next / old 26 same / new 23 next / new 23 same, CAGR % / Sharpe / max DD %.
Current rule: 21.2/1.77/-11, 18.6/1.42/-14, 11.8/1.04/-16, 12.4/1.03/-19.
- Exit all on RSI cross-down >=50, only in profit (`exit_profit`): 16.8/1.33/-16, 15.2/1.18/-20, 9.2/0.77/-23, 9.9/0.83/-26.
  The cross found the name below cost about half the time (old 26: 140 of 305, new 23: 194 of 328), mostly fresh short puts
  marked at the ask. >=60 and shares+calls-only: also worse. Not adopted.
- Exit after RSI touched 70 while held (`exit_armed=70`), then cross-down >=50: 13.0/1.00/-18, 15.8/1.19/-20, 9.9/0.88/-16, 8.7/0.74/-22.
  With profit check or without calls: also worse in all cells. About 90 exits, invested time 77% -> 69%. Not adopted:
  holding through the cross until called away or resold beats every exit tried.
- Weekly RSI(14) vs EMA(14) (Friday close, used the next week):
  - puts only when weekly over: 17.5/1.97/-8, 15.6/1.74/-9, 8.8/0.93/-15, 9.8/0.92/-15.
    Best old-26 Sharpe and DD so far, but puts and invested time halve (~50%) and the new 23 is worse.
  - puts only when weekly under: 21.3/1.73/-15, 17.5/1.37/-18, 9.3/0.81/-23, ... Worse.
  - weekly under: defensive 0.25d 30d put and calls at RSI>=60: 19.2/1.65/-14, 15.8/1.28/-21, 9.4/0.83/-19, 12.1/1.13/-17. Mixed.
- Rolling Sortino (isortino, its EMA(7) signal, its RSI) as put gate, call trigger, ranking (`rank` hook), 15 variants.
  None beats the current rule in all four cells.
  - calls at RSI>=70 and Sortino under its signal: 20.4/1.59/-14, 19.2/1.49/-15, 12.9/1.06/-17, 15.1/1.08/-25.
    3 of 4 cells better on CAGR and Sharpe, incl. both out of sample; DD deeper.
  - rank by Sortino signal: 23.2/1.82/-11, 19.4/1.48/-15, 10.0/0.90/-17, 12.5/1.04/-19.
  - rank by Sortino RSI: 20.9/1.77/-10, 19.7/1.50/-15, 10.9/0.96/-18, 13.1/1.07/-19.
  - puts only when Sortino rising: 14.3/1.76/-7, 12.9/1.34/-13, 9.1/0.99/-14, 8.6/1.03/-10.
    Lowest DD everywhere, invested ~40%.
  - calls when Sortino < 0, puts gated on Sortino > 0, lowest-first ranks: clearly worse.
- Next: size up the half-invested filters (weekly over, Sortino rising) to use the idle cash; RSI>=70 and Sortino-under calls.
Scripts and CSVs: engine/reports/book_{exit_profit,armed,weekly,weekly_under,sortino}.py, mag7_rotation/*.csv (untracked).

## 2026-12-12 Book combinations, walk-forward, wheel on 9 ETFs
Book cells as before (old 26 next / same, new 23 next / same; CAGR % / Sharpe / max DD %).
Current rule: 21.2/1.77/-11, 18.6/1.42/-14, 11.8/1.04/-16, 12.4/1.03/-19.
Combinations (engine/reports/book_combo.py):
- weekly RSI over its EMA gate, 5 slots: 23.9/1.68/-13, 22.0/1.56/-17, 7.0/0.53/-23, 11.9/0.78/-22.
  Gains on the tuning set; fails out of sample.
- Sortino rising gate, 5 slots: 19.4/1.40/-20, 20.9/1.18/-22, 14.5/1.04/-18, 10.5/0.79/-20.
- weekly under / Sortino falling as a 0.25d 30d put switch: worse in all cells.
- calls RSI>=70 (>=60 bear) and Sortino under its signal:
  - rank by Sortino signal: 20.9/1.65/-11, 19.1/1.43/-18, 14.0/1.15/-17, 14.4/1.06/-23.
  - rank by Sortino RSI: 20.3/1.61/-11, 18.9/1.35/-20, 12.5/1.07/-17, 17.0/1.22/-24.
  - Best candidate: +2 to +4.6 CAGR on the out-of-sample 23, Sharpe up there, but drawdowns 4-5 points deeper.
- weekly over OR Sortino rising gate: 20.5/1.93/-7, 19.2/1.62/-12, 9.2/0.84/-16, 9.7/0.86/-16.
  Best Sharpe and DD on the tuning set; weaker out of sample.
- weekly over AND Sortino rising: 11% invested, 4-8% CAGR.
- weekly over 5 slots + new call rule: 25.7/1.52/-21, 18.8/1.36/-16, 10.9/0.73/-27, 15.7/0.90/-23.
Walk-forward (each year from 2022 take the variant with the best compounded return in the prior years):
- old 26: 121% vs current 135% (next); 112% vs 112% (same).
- new 23: 68% vs 66% (next); 57% vs 50% (same).
- Years beating the current rule (of 7): new call rule 4-5 in every cell; weekly-over 5 slots 5/5/3/3.
- Current rule yearly: worst year 2022 (old 26 +1.4 / -8.1, new 23 -4.1 / -10.6).
Verdict: no variant robustly beats the current rule. The RSI>=70 & Sortino-under call rule is the one to watch
(wins most years out of sample) at the cost of a deeper drawdown. Pre-2020 not tested: chains are cached from 2020 only.
Wheel 'down+intra +roll' on ETFs (wheel.py, new `same` fill, sales now logged; engine/reports/wheel_etf.py), next / same:
- QQQ: 25.3/1.14/-19 and 20.8/1.01/-21 vs buy-hold 17.4/0.76/-36.
- SPY: 14.3/0.80/-25 and 13.8/0.77/-25 vs 13.0/0.70/-29.
- IWM: 10.3/0.67/-27 and 14.8/0.86/-28 vs 8.6/0.44/-34.
- XLE: 14.8/1.04/-15 and 20.6/1.10/-15 vs 14.5/0.57/-50.
- XLV: 8.0/0.83/-14 vs 9.5/0.59/-25.
- XLP: 4.9/0.58/-10 vs 5.8/0.42/-23.
- XLF: 6.8/0.62/-17 vs 10.3/0.52/-37.
- GLD: 4.8/0.51/-20 vs 13.0/0.73/-35.
- XLI: 3.3/0.45/-16 vs 12.1/0.62/-37.
- Summary: smaller DD on 9/9, better Sharpe on 7/9, better CAGR on 4/9; QQQ's +8 CAGR is mostly one episode
  (called away Oct 2021, puts through the 2022 drop, assigned Apr 2022) and drops to +3.4 with same-close fills.
QQQ trade chart with value after each trade and the reason: engine/reports/qqq_wheel_chart.html (untracked).

## 2026-12-12 No calls under cost after assignment ("assigned -> hold", user rule)

`hold_under=True` in `book()` and `wheel()`: once assigned, no call while the close is under the cost basis (strike - put premium).
engine/reports/hold_under.py (wheel, `wheel/etf_hold_under.csv`), engine/reports/book_hold.py (`mag7_rotation/book_hold.csv`).
CAGR / Sharpe / max DD.

Book, 49 large caps, 10 slots:
| Variant | old 26 next | old 26 same | new 23 next | new 23 same |
|---|---|---|---|---|
| current rule | 21.2/1.77/-11 | 18.6/1.42/-14 | 11.8/1.04/-16 | 12.4/1.03/-19 |
| current rule, hold under cost | 22.1/1.61/-14 | 20.3/1.51/-15 | 13.3/1.13/-17 | 13.1/1.05/-19 |
| new call rule (RSI>=70 & Sortino under signal, rank Sortino sig) | 20.9/1.65/-11 | 19.1/1.43/-18 | 14.0/1.15/-17 | 14.4/1.06/-23 |
| **new call rule, hold under cost** | **22.6/1.78/-11** | 19.1/1.42/-18 | **14.3/1.19/-17** | 14.0/1.02/-24 |

QQQ-style wheel (down+intra +roll) on ETFs, next | same:
| ETF | current | hold under cost |
|---|---|---|
| QQQ | 25.3/1.15/-19, 20.8/1.01/-21 | 24.7/1.11/-22, 23.5/1.04/-29 |
| IWM | 10.3/0.68/-27, 14.8/0.87/-28 | 12.9/0.71/-27, 14.6/0.77/-28 |
| GLD | 4.8/0.52/-20, 5.2/0.52/-20 | 4.9/0.50/-24, 5.8/0.54/-24 |
| XLE | 14.8/1.04/-15, 20.6/1.11/-15 | 21.0/1.06/-18, 27.6/1.20/-26 |
| XLF | 6.8/0.63/-17, 8.8/0.75/-15 | 11.3/0.81/-19, 8.6/0.67/-16 |
| XLP | 4.9/0.58/-10, 6.3/0.87/-10 | 4.7/0.57/-10, 6.3/0.87/-10 |
SPY, XLI, XLV unchanged (never a call under cost).

- Book: hold under cost raises CAGR in 7 of 8 cells (+0.3..+1.7); shares are no longer called away cheap on the rebound.
  With the current rule it costs drawdown on the old 26 next (-11 -> -14).
- **Best so far on next-session fills: new call rule + hold under cost, 22.6/1.78/-11 (old 26) and 14.3/1.19/-17 (new 23)**,
  better than or equal to every other variant in both next cells; same-close cells flat to slightly worse.
- ETF wheel: more return, deeper drawdown (QQQ same -21 -> -29, XLE same -15 -> -26); Sharpe mixed. Shares are held unhedged.
- Charts (untracked): reports/qqq_wheel_chart.html, qqq_wheel_weekly_chart.html (7-day options), book_current_chart.html,
  book_new_chart.html, all with hold under cost, built by reports/chart_html.py.

## 2026-12-12 Resell at the expiry close when an option expires in profit ("exp_same", user rule)

Wheel `exp_same=True`: when the short option expires worthless (no assignment, no call-away), the next sale fills at that expiry-day close instead of the next session; other fills stay next session. ETF wheel, 2020-03 to now, CAGR % / Sharpe / max DD %.

| ETF dte | current next | current same | expiry resale | hold-under next | hold-under same | expiry resale + hold-under |
|---|---|---|---|---|---|---|
| QQQ 30 | 25.3/1.15/-19 | 20.8/1.01/-21 | 25.3/1.15/-19 | 24.7/1.11/-22 | 23.5/1.04/-29 | 24.6/1.11/-21 |
| **QQQ 7** | 19.7/0.99/-31 | 19.3/0.92/-25 | **27.9/1.30/-21** | 17.3/0.84/-34 | 18.4/0.83/-33 | 20.6/0.93/-34 |
| SPY 30 | 14.3/0.80/-25 | 13.8/0.77/-25 | 14.3/0.80/-25 | 14.3/0.80/-25 | 13.8/0.77/-25 | 14.3/0.80/-25 |
| SPY 7 | 15.2/0.86/-25 | 13.4/0.75/-25 | 15.2/0.86/-25 | 15.2/0.86/-25 | 13.4/0.75/-25 | 15.2/0.86/-25 |
| IWM 30 | 10.3/0.68/-27 | 14.8/0.87/-28 | 6.6/0.42/-27 | 12.9/0.71/-27 | 14.6/0.77/-28 | 9.5/0.52/-27 |
| IWM 7 | 9.0/0.51/-29 | 9.9/0.56/-28 | 9.7/0.52/-31 | 9.7/0.50/-33 | 7.8/0.43/-31 | 10.4/0.52/-33 |
| GLD 30 | 4.8/0.52/-20 | 5.2/0.52/-20 | 5.1/0.51/-19 | 4.9/0.50/-24 | 5.8/0.54/-24 | 7.7/0.62/-24 |
| GLD 7 | 6.7/0.48/-36 | 6.2/0.47/-30 | 7.7/0.56/-31 | 10.0/0.63/-30 | 8.9/0.57/-30 | 7.1/0.48/-34 |
| XLE 30 | 14.8/1.04/-15 | 20.6/1.11/-15 | 13.6/0.99/-19 | 21.0/1.06/-18 | 27.6/1.20/-26 | 20.4/1.11/-20 |
| XLE 7 | 14.2/0.68/-34 | 18.2/0.80/-30 | 15.8/0.75/-30 | 19.9/0.82/-38 | 19.1/0.78/-35 | 19.4/0.81/-35 |
| XLF 30 | 6.8/0.63/-17 | 8.8/0.75/-15 | 9.1/0.68/-23 | 11.3/0.81/-19 | 8.6/0.67/-16 | 9.6/0.67/-24 |
| XLF 7 | 9.7/0.62/-19 | 12.9/0.79/-25 | 11.5/0.73/-20 | 10.7/0.65/-26 | 15.1/0.86/-22 | 11.7/0.71/-26 |
| XLI/XLP/XLV | ~unchanged | | | | | |

- Best: QQQ weekly with expiry resale, 27.9/1.30/-21 vs 19.7/0.99/-31: beats the QQQ 30d wheel and buy-hold (17.4/0.76/-36). Weekly cadence gains most from not losing a day per cycle.
- 30 DTE: little or no effect (few expiries). Mixed on IWM (worse) and GLD/XLF (better): the single path matters, treat non-QQQ differences as noise.
- Hold-under-cost hurts QQQ weekly (20.6 vs 27.9).

Page stats (hold-under, next fills, 2020-03 to now): QQQ 30d 24.7/1.11/-22; QQQ weekly 17.3/0.84/-34 (36 P, 24 C, 5 assigned); book_current 49 names 17.0/1.38/-13; book_new 21.7/1.43/-15; equal weight 49 21.7/1.05/-26.

## 2026-12-12 Where the book's profit comes from (P&L split, per-sale averages)

`book()` now splits P&L (`eq.attrs`): T-bill interest, share moves while held (split-adjusted), options = the rest (premiums minus intrinsic paid at assignment/buyback). 49 names, 10 slots, hold-under, next fills, % of the $1M start:

| | interest | shares | options (net) | gross premium |
|---|---|---|---|---|
| book_new | +22% | **+239%** | +17% | +114% (puts 102, calls 12) |
| book_current | +20% | +151% | +18% | +100% |

Per sale, % of strike (book_new / current): puts 2.2 / 2.1 premium (median 1.9, 39% annualized), assigned 34 / 30%, net after assignment loss **+0.45 / +0.65**; 7d puts 1.34 prem, 0.36 net; 30d 2.73 prem, 0.51 net. Calls 0.9 / 0.8 premium, called away 26 / 19%, net after the capped upside **-1.8 / -0.3**.
- The options are mostly a way to buy pullbacks: ~3/4 of put premium goes back on assignments; the return is holding assigned shares. Calls on these names cost more upside than they earn. Next: no calls, or calls only at higher RSI.

Speed: `Backtest.__init__` spent ~97% of a book run in `_daily_iv_z` (a surface per name per day). Now lazy (`Ticker.iv_z` property): book run 29 s, same results.

## 2026-12-12 QQQ: weekly put on daily RSI cross-down, exit shares on weekly RSI (user rule)

`reports/qqq_rsi.py`, wheel hooks `puts` / `roll_sig` / `exit`. Flat: sell a weekly (7d) put only when daily RSI(14) crosses down its EMA14. Next cross with the put in profit (ask < premium) and a later weekly available: close it, sell the new one. Assigned: hold, no calls; sell the shares at the next close once weekly RSI(14) has been over 70 and crosses down its EMA14 ("weekly call": sell a 0.20-delta weekly call instead). Next fills, 2020-03 to now.

| variant | CAGR | Sharpe | max DD | 2020-22 | 2023+ | puts | rolled | assigned |
|---|---|---|---|---|---|---|---|---|
| QQQ buy-hold | 17.4 | 0.76 | -36 | 7.6 | 25.3 | | | |
| 0.25 delta, sell shares | 16.3 | 0.87 | -35 | 1.0 | 28.9 | 40 | 5 | 11 |
| 0.25 delta, sell shares, no roll | 16.2 | 0.86 | -35 | 0.3 | 29.6 | 37 | 0 | 11 |
| 0.25 delta, weekly call | 15.0 | 0.76 | -35 | 2.6 | 25.1 | 9 | 2 | 1 |
| 0.40 delta, sell shares | 15.7 | 0.81 | -35 | 1.2 | 27.6 | 34 | 4 | 11 |
| 0.40 delta, weekly call | 15.5 | 0.78 | -35 | 3.8 | 25.0 | 9 | 2 | 1 |

- Worse than the current best QQQ wheel (weekly, expiry resale: 27.9/1.30/-21) and about buy-hold. Only ~40 puts in 6.8 years (cross-downs are sparse); assigned shares ride the whole 2022 bear (no exit until weekly RSI > 70), so the drawdown equals buy-hold. The in-profit roll adds little (5 rolls).

## 2026-12-12 Early put close at the same close (user rule "roll_same")

QQQ wheel down+intra +roll, expiry resale (`exp_same`), no hold-under. `roll_same=True`: the early buyback (QQQ under its level at the sale, put ask < premium) and the new put both fill at the signal day's close instead of the next session.

| dte | roll next session | roll same close |
|---|---|---|
| 7 | **27.9/1.30/-21** (48 rolls, 13 assigned) | 20.6/0.95/-28 (50 rolls, 13 assigned) |
| 30 | 25.3/1.15/-19 | **26.9/1.20/-18** (2023+ 29.8) |

- Weekly: worse by 7 points of CAGR with almost the same trades: the weekly 27.9 depends on the exact fill path (fragile, treat as an upper bound). 30-day: same-close roll helps a little.

## QQQ best wheel: why it beats buy-hold, and is selling below cost robust (2026-12-12)
Best = `wheel(bt,"QQQ",rules["down+intra"],True,dte=7,exp_same=True)`: 27.9% CAGR / 1.30 / -21.4% vs buy-hold 17.4 / 0.76 / -35.6.
- P&L split on $1M: total +437% = interest +23%, shares +432%, options -18% net (premiums minus assigned-put and capped-call losses). In shares 72% of days. 116 puts, 48 early closes, 40 calls, 13 assigned, 12 called away.
- By year, wheel vs QQQ: 2020 +71/+45 (assigned at 180 near the low), 2021 +28/+29, 2022 -4/-34, 2023 +41/+55, 2024 +22/+27, 2025 +22/+20, 2026 +21/+4. The edge is timing: out of shares in downtrends, back in lower via puts. Not premium.
- Roll days: next session QQQ mean -0.46% (56% down) vs +0.08% (44%) all days: why next-session rolls beat same-close on weeklies (March 2020: 182.5 vs 200 strike).
- 3 of 12 share cycles lost (all 2022: -4.4%, -2.5%, -4.9%), calls sold below cost; QQQ then fell 9-15% in 3 months, so it helped there.
- Selling below cost vs hold_under, same weekly setup: QQQ 27.9 vs 20.6, AAPL 20.5 vs 17.4, TSLA 33.2 vs 32.3, SPY equal, MSFT 11.5 vs 17.3, NVDA 47.9 vs 55.1, AMZN 4.6 vs 10.0, GOOGL 18.6 vs 23.1, META 16.2 vs 18.7. Lower max DD on 6/9, but lower CAGR on 5/9: the QQQ gain is mostly the one 2022 bear; expect less forward.
- hold_under only outside a SPY bear (calls below cost allowed while SPY regime is bear/strong_bear, 21% of days), CAGR/Sharpe/maxDD, vs sell-below-cost | hold_under always:
  QQQ 27.0/1.22/-27 (27.9 | 20.6), AAPL 17.4/0.79/-31 (20.5 | 17.4), MSFT 14.5/0.63/-35 (11.5 | 17.3), NVDA 56.2/1.17/-56 (47.9 | 55.1), AMZN 9.8/0.47/-50 (4.6 | 10.0), GOOGL 23.5/0.91/-41 (18.6 | 23.1), META 17.1/0.62/-67 (16.2 | 18.7), TSLA 38.0/0.87/-71 (33.2 | 32.3), SPY equal.
  Mean of 8 (no SPY): CAGR 25.4 vs 22.6 | 24.3, Sharpe 0.84 vs 0.80 | 0.79, max DD -47 vs -46 | -50. Best average of the three, one rule for all; wins on no single name by much. Single bear (2022), small edge.

## Vol-rank triggers on the weekly wheel, 8 names (2026-12-12)
rank = 20d realized vol percentile in the name's past 252 sessions (hi > 0.7, lo < 0.3). Base = down+intra calls, put 0.25, hold under cost unless SPY bear, dte 7, exp_same, +roll. Script engine/reports/vol_wheel.py (untracked).
Average of QQQ AAPL MSFT NVDA AMZN GOOGL META TSLA, CAGR / Sharpe / max DD:
base 25.4/0.84/-47; calls only rank>0.5 25.0/0.81/-49; calls only rank<=0.5 20.3/0.71/-49; put .35 hi 24.7/0.81; put .35 hi/.15 lo 22.6/0.77; put .15 hi/.35 lo 21.7/0.78; puts skip lo vol 21.4/0.74; puts only rank>0.5 20.7/0.74.
No vol-rank trigger beats base on average. Calls-in-high-vol helps AAPL (21.0) and META (23.5) but hurts QQQ, MSFT, AMZN. Skipping puts in calm markets loses most: calm = uptrend, being in cash misses it.

## Fixes for the 2026 drawdown (exit, call delta, rolls), 8 names (2026-12-12)
Base = QQQ best config (down+intra calls 0.20, sells below cost, dte 7, exp_same, +roll). weak = adj < EMA50, bear = SPY regime. Script engine/reports/exit_wheel.py (untracked).
QQQ, CAGR/Sharpe/maxDD, 2020-22 | 2023+, from the 2026 peak: base 27.9/1.30/-21, 29.9 | 26.5, -11.2;
**calls 0.50: 27.9/1.46/-16.7, 26.0 | 29.2, -3.0**; calls 0.35: 29.1/1.41/-20.8, 29.9 | 28.7?, -3.4; exit weak+bear 12.3/0.88/-16; no roll when weak 24.0/1.11/-20; put .15 when weak 19.7.
Average of 8: base 22.6/0.80/-46; calls .50 17.5/0.79/-37; calls .35 16.1/0.71/-42; exit weak+bear 14.7/0.73/-31; exit+dd<0+bear 17.9/0.78/-35; no roll when weak 23.5/0.81/-45; put .15 weak 21.0/0.80/-45; combo 12.2/0.66/-32; combo+no puts 8.6.
Calls closer to the money help QQQ (same CAGR, Sharpe 1.46, DD -17, 2026 loss -3% vs -11%) but cut CAGR on single names (TSLA 33->8, NVDA 48->34): fine for an index, not stocks. Outright exits halve drawdowns on single names but cost ~8 CAGR points; on QQQ they cost 15.

## 2026-12-12: call-signal third leg, weak definitions, call delta while weak, distance from high x vol

QQQ best wheel (down+intra +roll, 7-day, resale at expiry close) and the same on 7 single names (AAPL MSFT NVDA AMZN GOOGL META TSLA). Averages over the 8 names; QQQ as cagr/sharpe/maxdd.

**Third leg of the call signal** (EMA50 and red day kept; `engine/reports/dd_leg.py`):

| third leg | avg cagr | sharpe | max dd | 2026 off peak | QQQ |
|---|---|---|---|---|---|
| DD score < 0 (base) | 22.6 | 0.80 | -45.6 | -16.4 | 27.9/1.30/-21.4 |
| none | 16.6 | 0.69 | -42.4 | -16.0 | 18.5/1.03/-20.2 |
| >5% off high | 16.8 | 0.70 | -42.5 | -16.0 | 20.7/1.11/-20.8 |
| >10% off high | 16.7 | 0.68 | -45.4 | -17.5 | 19.3/1.00/-27.1 |
| >15% / >20% off high | 15.2 / 18.8 | 0.63 / 0.69 | -46.5 / -46.8 | -20 | 19.5 / 17.3 |
| DD<0 or >10% off | 16.4 | 0.68 | -42.6 | -17.1 | 19.0/1.04/-20.7 |

Refuted: drawdown size is no substitute for the DD score. The relative-weakness leg (QQQ vs SPY) is worth ~6 CAGR points; calls in plain drawdowns cap the rebound.

**Weak definitions** (exit shares / no put roll / both while weak; `weak_defs.py`): only "rates rising" (3m T-bill +0.25 pt over 63 sessions) with exit beats base on average: 23.6/0.91/-32.8 vs 22.6/0.80/-45.6 (TSLA dd -70 -> -46), but the gain is all 2020-22 (one rate cycle), 2023+ flat to worse, QQQ 25.4/1.32/-19.9 (costs 2.5 pts). EMA20/50/falling and >10%-off exits cost 10+ CAGR points. Not adopted; watch list.

**Call delta** (`calls_weak.py`): 0.50 always: avg 17.5/0.79/-37.1 (QQQ 27.9/1.46/-16.7, best QQQ risk-adjusted); 0.50 only when rates rising: avg 22.4/0.85/-39.2, QQQ 29.7/1.41/-20.0 (best all-name compromise); 0.50 if below EMA200: avg 20.6/0.82, QQQ 30.2/1.44/-19.7. QQQ: 0.50 calls; single names: 0.20 (or 0.50 only while rates rise).

**Forward returns by distance from high x 20d-vol rank** (9 names pooled, `fwd.py`): >15% off high with low vol: +5.4% next 20d (73% up), +15.7% next 60d (81% up) vs unconditional +2.7% / +7.7%. Best hold zone confirmed; not yet a wheel rule.

Page: `engine/reports/qqq_wheel_calls50_chart.html` (untracked), wheel 27.9/1.46/-16.7 vs buy-hold 17.4/0.76/-35.6.

## 2026-12-12: DD-score reference QQQ instead of SPY for single names (`engine/reports/dd_ref.py`)

Call signal = below EMA50 and red day and DD score < 0, with the score's reference SPY (base) or QQQ. QQQ best wheel config, 0.20 calls, 7 names (AAPL MSFT NVDA AMZN GOOGL META TSLA).

| reference | avg cagr | sharpe | max dd | 2020-22 | 2023+ |
|---|---|---|---|---|---|
| SPY (base) | 21.8 | 0.73 | -49.0 | 10.7 | 31.8 |
| **QQQ** | **24.1** | **0.77** | -49.3 | 13.1 | 34.0 |
| both < 0 | 23.1 | 0.74 | -49.7 | 12.0 | 33.0 |
| either < 0 | 22.8 | 0.76 | -48.6 | 11.8 | 32.7 |

QQQ reference better on 6 of 7 names, both halves (MSFT 11.5 -> 14.1, NVDA 47.9 -> 55.3 but dd -55 -> -62, AMZN 4.6 -> 6.7, GOOGL 18.7 -> 19.9, AAPL 20.5 -> 21.7, TSLA 33.4 -> 35.0); META a tie (16.2 vs 16.0). Weakness vs the stock's own peer group (tech) is a sharper call filter than weakness vs the market. Adopt QQQ as the reference for single tech names; drawdowns unchanged.

## 2026-12-12: beating the QQQ wheel with more risk: margin, single-name basket, QLD/TQQQ (`engine/reports/lev_tests.py`)

QQQ best config (down+intra +roll, 7-day, resale at expiry close). cagr / sharpe / max dd / 2026 off peak.

**Margin (puts sized on lev x cash, borrow at T-bill + 1%, no margin calls modelled):**

| | 0.20 calls | 0.50 calls |
|---|---|---|
| 1x | 27.9 / 1.30 / -21.4 / -11.9 | 27.9 / 1.46 / -16.7 / -4.1 |
| 1.25x | 33.4 / 1.26 / -26.7 / -15.0 | **33.9 / 1.42 / -20.9 / -5.3** |
| 1.5x | 38.4 / 1.23 / -31.6 / -18.1 | 39.8 / 1.40 / -24.9 / -6.5 |
| 2x | 48.0 / 1.17 / -41.2 / -23.9 | 51.5 / 1.36 / -32.9 / -8.5 |
| 1.25x only above EMA200 | 30.4 / 1.25 / -25.1 | 30.2 / 1.41 / -21.5 |

The edge scales almost linearly; Sharpe slips ~0.03 per 0.25x (borrow cost). 0.50 calls at 1.25x has the base 0.20 drawdown with +6 CAGR. EMA200 gating gives up half the gain for no drawdown benefit.

**Basket** (equal weight, no rebalancing; single names with QQQ as DD reference, 0.20 calls): 7 names 29.9 / 1.02 / -51.1; 7 names + QQQ 29.7 / 1.06 / -46.3; NVDA+TSLA 47.0 / 1.10 / -62.8. Diversification does not fix single-name drawdowns (they crash together).

**Leveraged ETFs with QQQ's call signal:** QLD 0.20 calls 10.0 / 0.44 / -60.3, 0.50 calls 6.8 / 0.36 / -50.2 (buy-hold 24.7 / 0.69 / -63.8): the wheel loses to buy-hold, thin chains (~50k option rows a year vs TQQQ ~250k) and decay. TQQQ 0.50 calls 40.4 / 0.87 / -57.0 (buy-hold 23.6 / 0.66 / -81.8). Both refuted vs QQQ on margin.

Best: QQQ, 0.50 calls; 1.25-1.5x margin if leverage is wanted (2x: margin-call risk in a 2022-type fall not modelled).

## 2026-12-12: TQQQ only in some periods, QQQ otherwise (`engine/reports/tqqq_switch.py`, `wheel(switch=)`)

QQQ wheel (0.50 calls, QQQ's call signal); when flat, the next put goes on TQQQ if the condition holds, and the wheel stays in that name until called away. cagr / sharpe / max dd (2020-22, 2023+, % days condition on, 2026 off peak):

| TQQQ when | cagr | sharpe | max dd | 20-22 | 23+ | on | 2026 |
|---|---|---|---|---|---|---|---|
| never (QQQ only) | 27.9 | **1.46** | **-16.7** | 26.0 | 29.2 | 0% | -4.1 |
| always | 40.4 | 0.87 | -57.0 | 17.9 | 59.3 | 100% | -31.8 |
| rates not rising | **44.9** | 0.99 | -53.7 | 44.9 | 44.8 | 79% | -17.1 |
| > EMA200 and low vol | 40.0 | 1.02 | -45.8 | 20.8 | 55.8 | 39% | -29.6 |
| >15% off high and low vol | 29.1 | 1.03 | -45.9 | 4.2 | 49.8 | 7% | -4.0 |
| QQQ > EMA200 / EMA50 > EMA200 / SPY strong_bull / low vol | 34.6-37.2 | 0.87-0.92 | -49 to -54 | | | 42-73% | -29 |

Refuted: every switch rule takes a -46% to -57% drawdown (once assigned TQQQ, a fall within the cycle is 3x, and the trend filters are too late). QQQ at 2x margin, 51.5 / 1.36 / -32.9, beats them all on return and drawdown.

## 2026-12-12: put delta with 0.50 calls (`engine/reports/put_delta.py`) and Omega

QQQ best wheel (down+intra +roll, 7-day, resale at expiry close), 0.50 calls. cagr / sharpe / max dd (2020-22, 2023+), assignments, 2026 off peak, % days in shares:

| put | cagr | sharpe | max dd | 20-22 | 23+ | assigned | 2026 | shares |
|---|---|---|---|---|---|---|---|---|
| 0.10 | 18.3 | 1.57 | -12.3 | 16.2 | 20.1 | 14 | 0.0 | 26% |
| 0.15 | 20.8 | 1.44 | -12.8 | 19.1 | 22.0 | 14 | -7.4 | 46% |
| **0.20** | **29.1** | **1.53** | **-13.8** | 29.1 | 29.1 | 19 | -4.8 | 56% |
| 0.25 (old) | 27.9 | 1.46 | -16.7 | 26.0 | 29.2 | 19 | -4.1 | 56% |
| 0.30 | 27.9 | 1.36 | -17.9 | 26.4 | 28.7 | 21 | -8.8 | 66% |
| 0.35 / 0.40 / 0.50 | 26.1 / 24.0 / 21.8 | 1.23 / 1.10 / 1.00 | -19.5 / -20.2 / -23.6 | | | | | 78-82% |
| 0.50 uptrend else 0.25 | 26.9 | 1.32 | -18.2 | 25.5 | 27.9 | 22 | -6.5 | 70% |
| 0.15 bear / high vol else 0.25 | 21.7 / 22.2 | 1.35 / 1.40 | -17.2 / -14.1 | | | | | |
| 0.35 bear else 0.25 | 27.4 | 1.36 | -16.6 | 22.0 | 31.4 | 20 | -3.0 | 58% |

Plateau check: puts 0.17-0.23 with 0.50 calls give 26.0-29.1 cagr, sharpe 1.46-1.55, max dd -13.3 to -14.2; with a 0.20 put, calls 0.40-0.60 give 29.1-30.3 / 1.53-1.59 / -13.9 to -14.2. Not a spike. **New best: put 0.20, call 0.50: 29.1 / 1.53 / -13.8, halves 29.1 / 29.1.** Adaptive put rules all lose to a constant.

Omega over T-bills (daily): QQQ buy-hold 1.12, wheel 0.20 calls 1.26, 0.50 calls 1.34 (unchanged 1x-2x leverage), TQQQ wheel 1.19. Same ranking as Sharpe; the wheel's skew is positive (+0.47), so Sharpe does not flatter it. Omega and Sharpe are leverage-invariant: size leverage on drawdown / worst-5% day instead.

## 2026-12-12: best QQQ wheel rules on RKLB (`engine/reports/rklb.py`, 2021-09 to 2026-12)

RKLB years: 2022 -69%, 2023 +43%, 2024 +380%, 2025 +179%, 2026 -27% (max dd -83%). cagr / sharpe / max dd / money multiple:

| | cagr | sharpe | max dd | x |
|---|---|---|---|---|
| ref SPY, put 0.20, call 0.50 | -9.7 | 0.02 | -70.9 | 0.58 |
| ref SPY, put 0.20, call 0.20 | 5.1 | 0.38 | -64.0 | 1.30 |
| ref QQQ, put 0.20, call 0.50 / 0.20 | -11.0 / 0.3 | -0.01 / 0.31 | -70.9 / -64.0 | 0.54 / 1.02 |
| never call (put until assigned, then hold) | 41.8 | 0.83 | -69.7 | 6.28 |
| RKLB buy-hold | 38.3 | 0.79 | -83.0 | 5.51 |
| QQQ best wheel, same period | 24.6 | 1.39 | -13.7 | 3.19 |

Refuted on RKLB: the call signal sells the shares in dips that the stock then multiplies past (2023-25); 0.50 calls are the worst. The QQQ rules do not transfer to small, very high-vol names. Only "sell a put to enter, then hold" beats buy-hold (better entry), still -70% dd.

## 2026-12-12: z-score of the price as the call-signal third leg (`engine/reports/zscore.py`)

EMA50 and red-day legs kept; third leg DD score < 0 vs z-score of the price or of price / SPY over 20 / 50 sessions. QQQ put 0.20 call 0.50; 7 names (AAPL MSFT NVDA AMZN GOOGL META TSLA) and RKLB put 0.20 call 0.20. cagr / sharpe / max dd:

| third leg | avg 7 names | QQQ | RKLB |
|---|---|---|---|
| **DD score < 0** | **20.7 / 0.71 / -47.6** | **29.1 / 1.53 / -13.8** | 5.0 / 0.38 / -64.0 |
| none | 14.6 / 0.62 / -44.6 | 13.8 / 1.10 / -12.3 | 4.0 / 0.36 / -63.0 |
| z20 < -1 / < -2 | 16.6 / 0.64 · 20.6 / 0.71 | 12.9 / 1.03 · 20.6 / 1.11 / -32.7 | 11.5 · 43.9 / 0.85 |
| z50 < -1 / < -2 | 19.6 / 0.72 · 19.7 / 0.67 | 11.0 / 0.83 · 15.0 / 0.86 | 44.0 · 43.2 |
| z20 / z50 > -1 | 16.7 / 0.62 · 14.5 / 0.56 | 16.2 / 0.88 · 16.3 / 0.96 | 27.6 · 10.1 |
| price/SPY z20 < -1 / < 0 | 17.6 / 0.67 · 16.3 / 0.65 | 23.7 / 1.40 · 21.6 / 1.35 | -0.9 · 3.3 |
| price/SPY z50 < -1 / < 0 | 14.9 / 0.63 · 15.8 / 0.65 | 24.8 / 1.40 · 21.1 / 1.35 | 46.3 · 15.9 |

Refuted: no z-score leg beats the DD score on QQQ (best 24.8 / 1.40) or on the 7-name average. Relative z (vs SPY) beats plain price z on QQQ: relative weakness is the part that matters, and the DD score measures it best. On RKLB the z legs that rarely fire (z < -2, rel z50 < -1) score 43-46%, i.e. close to never selling calls (41.8%).

## 2026-12-12: is beta why calls fail on RKLB? (`engine/reports/beta_calls.py`)

2021-09 on, put 0.20, call 0.50 on the down+intra signal (DD ref SPY) vs never-call. beta / vol / idiosyncratic vol (residual vs SPY, annualised %) and CAGR gain from calls:

| name | beta | vol | idio | calls cagr / dd | never cagr / dd | gain |
|---|---|---|---|---|---|---|
| MSFT | 1.11 | 28 | 21 | 11.1 / -17 | 5.7 / -37 | +5.3 |
| AAPL | 1.12 | 28 | 20 | 12.0 / -26 | 16.9 / -33 | -4.9 |
| GOOGL | 1.24 | 33 | 24 | 10.9 / -23 | 12.1 / -37 | -1.2 |
| QQQ | 1.28 | 23 | 7 | 24.6 / -14 | 11.4 / -35 | +13.3 |
| AMZN | 1.46 | 36 | 26 | 3.6 / -42 | 6.3 / -37 | -2.7 |
| META | 1.56 | 45 | 36 | 10.2 / -45 | 12.8 / -73 | -2.7 |
| TSLA | 2.02 | 59 | 48 | -5.4 / -61 | 0.8 / -67 | -6.2 |
| RKLB | 2.15 | 82 | 73 | -9.7 / -71 | 41.8 / -70 | -51.6 |
| NVDA | 2.19 | 54 | 38 | 10.5 / -40 | 40.5 / -66 | -30.1 |
| QLD | 2.55 | 47 | 15 | 0.4 / -51 | 11.1 / -58 | -10.7 |
| TQQQ | 3.80 | 70 | 22 | 30.3 / -53 | 6.4 / -81 | +24.0 |

Correlation of gain with beta 0.05, with vol -0.49, with idiosyncratic vol -0.78. Not beta: TQQQ (beta 3.8) gains the most from calls. What kills calls is stock-specific volatility (RKLB, NVDA, TSLA): own-news rebounds blow through the strike. Calls on the signal pay on index-like names (low idio vol); calls cut drawdowns almost everywhere (MSFT, META, TQQQ).

## 2026-12-12: do higher-vol names pay more per call? (`engine/reports/call_edge.py`)

Calls sold on the signal (0.50 delta, 7 days, put 0.20, 2021-09 on): premium vs intrinsic paid at expiry, % of spot, mean per call:

| name | calls | premium | paid out | edge | ITM % | worst |
|---|---|---|---|---|---|---|
| QQQ | 26 | 1.53 | 1.91 | -0.38 | 65 | -6.2 |
| MSFT | 40 | 1.72 | 1.80 | -0.09 | 50 | -15.8 |
| AAPL | 37 | 1.80 | 2.24 | -0.44 | 49 | -11.6 |
| GOOGL | 46 | 1.83 | 1.40 | +0.42 | 41 | -6.9 |
| AMZN | 35 | 2.19 | 2.24 | -0.05 | 51 | -7.6 |
| META | 42 | 2.36 | 1.83 | +0.53 | 48 | -14.8 |
| NVDA | 38 | 2.97 | 2.49 | +0.48 | 39 | -12.9 |
| TSLA | 44 | 3.11 | 3.73 | -0.62 | 50 | -19.3 |
| RKLB | 26 | 4.06 | 4.10 | -0.04 | 42 | -21.9 |
| TQQQ | 38 | 4.12 | 4.05 | +0.07 | 47 | -14.0 |
| QLD | 5 | 4.68 | 5.41 | -0.73 | 40 | -12.1 |

Premium rises with vol (1.5% QQQ to 4.1% RKLB per week) but the payout rises with it: edge per call ~0 on every name, no vol premium to harvest at 0.50 delta after a down day. The call's value is not its premium but the exit: called away near the strike, back to cash, re-enter lower through puts. That pays when dips continue (QQQ, TQQQ: index moves trend), costs when they snap back (RKLB, NVDA: missed rebound, the forgone upside is not in "paid out" above since puts re-enter lower and later).

## 2026-12-12: can the call edge be predicted at sale? (`engine/reports/call_predict.py`)

377 signal calls pooled over 11 names (0.50 delta, 7 days, 2021-09 on). Edge = premium - intrinsic at expiry, % spot; mean 0.00. Features at the sale close, rank correlation with edge and mean edge by tercile (low / mid / high):

| feature | rank corr | low | mid | high |
|---|---|---|---|---|
| implied / 20d realised vol | +0.02 | -0.17 | +0.43 | -0.27 |
| premium % spot | +0.32 | +0.04 | -0.13 | +0.08 |
| DD score | +0.03 | +0.03 | -0.28 | +0.24 |
| % vs EMA50 | -0.18 | -0.00 | +0.00 | -0.01 |
| 5-day return | -0.13 | +0.27 | +0.02 | -0.30 |
| % off 1-year high | -0.18 | -0.17 | -0.00 | +0.16 |

Refuted: no feature sorts the mean edge; tercile spreads (≤ 0.6 pt) are within noise for 126 calls each. Premium's +0.32 rank correlation is more small wins offset by bigger losses, mean flat. Implied vol is an ATM approximation from the bid.

## 2026-12-12: implied expected move vs actual move (`engine/reports/vrp.py`)

Every session 2021-09 on, ~7-day ATM straddle per name (13 066 straddles). Expected move = ATM IV x sqrt(T) x spot; a normal distribution gives mean |move| = 0.80 x expected move and 32% beyond it. Edge = straddle premium - |close at expiry - strike|, % spot, per week:

| name | mean |move| / expected | % beyond expected | edge at bid | edge at mid |
|---|---|---|---|---|---|
| QQQ | 0.82 | 33 | -0.04 | -0.01 |
| AAPL | 0.83 | 34 | -0.18 | -0.10 |
| MSFT | 0.81 | 32 | -0.16 | -0.05 |
| AMZN | 0.78 | 31 | -0.09 | +0.01 |
| GOOGL | 0.85 | 34 | -0.33 | -0.21 |
| META | 0.84 | 34 | -0.42 | -0.33 |
| NVDA | 0.85 | 33 | -0.32 | -0.23 |
| TSLA | 0.84 | 32 | -0.46 | -0.38 |
| TQQQ | 0.85 | 36 | -0.60 | -0.36 |
| RKLB | 0.81 | 30 | -1.07 | -0.15 |
| QLD (307) | 0.97 | 41 | -1.42 | -0.73 |
| all | 0.83 | 33 | -0.37 | -0.20 |

By IV / 20d realised vol tercile (low / mid / high): edge at mid -0.30 / -0.22 / -0.08. By DD score tercile: -0.32 / -0.21 / -0.08.

Refuted: no volatility risk premium in 7-day ATM options on these names since 2021-09; actual moves match or slightly exceed the implied move, and selling straddles loses after the spread. Highest IV vs realised and highest DD score lose least but stay negative. Consistent with call edge ~0 (call_edge.py): the wheel's return comes from timing the stock, not from overpriced options.

## 2026-12-12: take profit on the QQQ best wheel (`engine/reports/take_profit.py`, wheel `take`)

Put 0.20, call 0.50, 7 days, 2020-03 on. Buy back at the next session's ask once the close ask <= x of the premium, then sell the next option as usual:

| variant | cagr | sharpe | max dd | half 1 | half 2 | taken | sold |
|---|---|---|---|---|---|---|---|
| **no take (best)** | **29.1** | **1.53** | **-13.8** | 33.7 | 24.8 | 0 | 210 |
| take 50% puts+calls | 23.8 | 1.23 | -20.8 | 27.1 | 20.7 | 128 | 265 |
| take 50% puts | 23.3 | 1.22 | -18.8 | 27.1 | 19.9 | 122 | 284 |
| take 50% calls | 29.5 | 1.54 | -16.3 | 33.2 | 25.9 | 18 | 193 |
| take 25% puts+calls | 23.9 | 1.35 | -18.5 | 29.2 | 19.0 | 96 | 266 |
| take 75% puts+calls | 20.2 | 1.09 | -20.1 | 24.1 | 16.5 | 199 | 324 |

Refuted: take profit on puts costs 5-9 pt of CAGR and 5-7 pt of drawdown, in both halves. With 7-day options the remaining premium is small, the buy-back pays the ask, and the new put is sold nearer a market that has just risen (more assignments at higher prices). On calls (18 hits) it ties the best on CAGR with a deeper drawdown: no gain.

Near-full profit (same test, ask <= 1 / 5 / 10% of the premium):

| variant | cagr | sharpe | max dd | half 1 | half 2 | taken | sold |
|---|---|---|---|---|---|---|---|
| 99% profit | 29.1 | 1.53 | -13.8 | 33.7 | 24.8 | 0 | 210 |
| 95% profit | 28.4 | 1.49 | -13.8 | 33.0 | 24.2 | 15 | 209 |
| 90% profit | 25.3 | 1.43 | -14.1 | 30.7 | 20.1 | 55 | 247 |
| 90% profit puts | 26.4 | 1.47 | -13.8 | 33.2 | 20.1 | 52 | 244 |

99% never triggers (the ask on a weekly option rarely drops to 1% of the premium before expiry: minimum tick). 95-90% lose 0.7-3.8 pt. Holding weeklies to expiry stays best.

## 2026-12-12: rolling the calls on the QQQ best wheel (`engine/reports/call_roll.py`, wheel `croll`)

Put 0.20, call 0.50, 7 days, 2020-03 on. Buy the call back at the next session's ask on the trigger; a new call follows only on the call signal:

| call buy-back trigger | cagr | sharpe | max dd | half 1 | half 2 | bought back | called away | calls sold |
|---|---|---|---|---|---|---|---|---|
| **none, hold to expiry (best)** | **29.1** | **1.53** | **-13.8** | 33.7 | 24.8 | 0 | 19 | 30 |
| in the money (close > strike) | 17.4 | 0.84 | -38.6 | 21.0 | 14.0 | 62 | 2 | 81 |
| close > sale spot, call in profit (put-roll mirror) | 28.5 | 1.46 | -14.6 | 33.3 | 24.0 | 8 | 17 | 34 |
| call signal off | 19.7 | 0.95 | -33.2 | 23.2 | 16.3 | 84 | 2 | 87 |
| DD score > 0 | 27.7 | 1.42 | -17.3 | 33.1 | 22.7 | 9 | 16 | 33 |
| close > EMA50 | 29.4 | 1.48 | -16.7 | 36.1 | 23.1 | 8 | 16 | 33 |

Refuted: no call roll beats holding to expiry. Rolling to avoid assignment (in the money, signal off) is the worst: the shares are almost never called away (2 vs 19), so the wheel rides the falls (-33 to -39% dd). Confirms the call's job is the exit, not the premium. Close > EMA50 ties on CAGR with a deeper drawdown.

Roll out / up (wheel `croll_to=(delta, dte)`: after the buy-back, sell that call at once whatever the signal):

| trigger -> new call | cagr | sharpe | max dd | rolled | called away |
|---|---|---|---|---|---|
| **hold to expiry (best)** | **29.1** | **1.53** | **-13.8** | 0 | 19 |
| itm -> 0.50 14d / 30d | 23.9 / 20.8 | 1.09 / 0.98 | -23.8 / -25.7 | 129 / 104 | 4 / 1 |
| itm -> 0.30 7d / 14d / 30d | 20.0 / 19.2 / 20.0 | 0.95 / 0.90 / 0.91 | -26.8 / -34.7 / -36.2 | 55 / 53 / 42 | 3 / 2 / 1 |
| itm -> 0.20 30d | 19.8 | 0.89 | -34.4 | 36 | 0 |
| up -> 0.50 14d / 30d | 30.3 / 28.8 | 1.50 / 1.44 | -15.1 / -15.4 | 11 / 19 | 17 / 15 |
| up -> 0.30 7d / 14d / 30d | 27.0 / 28.9 / 28.3 | 1.37 / 1.42 / 1.39 | -18.4 / -16.5 / -18.7 | 8 / 14 / 20 | 16 / 15 / 15 |
| up -> 0.20 30d | 28.1 | 1.37 | -21.3 | 24 | 15 |
| close > EMA50 -> 0.50 14d / 30d | 24.8 / 19.8 | 1.25 / 1.00 | -16.7 / -22.1 | 298 / 370 | 9 / 7 |
| close > EMA50 -> 0.30 7d / 14d / 30d | 23.8 / 25.5 / 20.2 | 1.19 / 1.22 / 0.98 | -17.7 / -17.5 / -22.8 | 154 / 307 / 384 | 14 / 10 / 7 |
| close > EMA50 -> 0.20 30d | 20.1 | 0.98 | -22.9 | 371 | 7 |

Refuted: rolling out (later expiry) or up (higher strike, 0.30 / 0.20 delta) never beats holding to expiry. Rolling the in-the-money call to dodge assignment costs 5-10 pt CAGR and doubles the drawdown. Best roll, up -> 0.50 14d, +1.2 pt CAGR with lower Sharpe and deeper drawdown on 11 rolls: noise. The EMA50 trigger re-fires every day above EMA50, so it churns (300+ rolls).

## 2026-12-12: FINAL strategy (user decision)

QQQ wheel: down+intra +roll, 7-day options, 0.20-delta puts, 0.50-delta calls, next-session fills, resale at the expiry close.
`wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5)`: 29.1% CAGR / Sharpe 1.53 / max dd -13.8% (2020-03 to 2026-12; QQQ buy-hold 17.4 / 0.76 / -35.6).
Refuted around it: other put / call deltas (plateau 0.17-0.23 / 0.40-0.60), drawdown-size or price z-score third leg, QQQ-ref single names, basket, QLD / TQQQ (incl. switching), take profit 25-99%, call rolls (close, out, up), high-vol names (calls lose on idiosyncratic vol), vol risk premium (none in weekly ATM). Margin (lev 1.25-2x) raises CAGR at a lower Sharpe; optional, not part of the base.

## 2026-12-12: DD-score blind spot: market-wide legs and DD-score z-score (`engine/reports/market_leg.py`)

QQQ best wheel (put 0.20, call 0.50, 7 days, 2020-03 on); call signal = EMA50 + red + third leg. cagr / sharpe / max dd, year 2022 / 2026 %:

| third leg | cagr | sharpe | max dd | 2022 | 2026 |
|---|---|---|---|---|---|
| **DD < 0 (best)** | **29.1** | **1.53** | **-13.8** | 7.6 | 31.2 |
| none | 13.8 | 1.10 | -12.3 | 4.1 | 13.7 |
| DD<0 or QQQ absolute Sortino < 0 / alone | 13.5 / 12.1 | 1.08 / 0.98 | -12.3 / -12.4 | 2.5 / -4.8 | 13.8 / 13.9 |
| DD<0 or SPY absolute Sortino < 0 / alone | 13.7 / 11.7 | 1.09 / 0.95 | -12.2 / -15.9 | 3.3 / -7.0 | 13.9 / 13.7 |
| DD<0 or SPY < EMA50 / alone | 13.8 / 11.8 | 1.10 / 0.96 | -12.3 / -16.2 | 4.1 / -3.0 | 13.7 / 13.7 |
| DD<0 or QQQ > 10% off 1y high / alone | 13.0 / 8.9 | 1.02 / 0.68 | -10.3 / -17.6 | 4.1 / -2.5 | 13.8 / -3.0 |
| DD<0 or DD z50 < -1 / alone | 24.5 / 19.2 | 1.41 / 0.94 | -13.9 / -27.4 | 7.5 / -25.4 | 31.4 / 18.6 |
| DD<0 or DD z50 < 0 / alone | 18.5 / 18.1 | 1.22 / 1.20 | -14.6 / -14.7 | 1.0 / -1.5 | 13.9 / 12.6 |
| DD<0 or DD z100 < -1 / alone | 29.1 / 23.7 | 1.53 / 1.09 | -13.8 / -27.8 | 7.6 / -23.7 | 31.2 / 15.5 |
| DD<0 or DD z252 < -1 / alone | 29.1 / 23.5 | 1.53 / 1.06 | -13.8 / -28.3 | 7.6 / -24.3 | 31.2 / 16.7 |
| DD<0 or DD z252 < 0 | 24.7 | 1.43 | -11.8 | 2.5 | 13.9 |
| QQQ buy-hold | 17.4 | 0.76 | -35.6 | -33.7 | 4.5 |

Refuted: every market-wide leg (absolute Sortino, SPY < EMA50, off-high) adds calls in broad selloffs, which then rebound: CAGR roughly halves. Z-scoring the DD score drops its sign (z < -1 fires when the score is still positive, misses 2022: -24%); OR-ed with DD < 0 it adds nothing or costs. The DD score's sign (relative weakness vs SPY) stays the leg; the blind spot has no fix found: in broad falls, holding without calls has paid more than selling calls.
State 2026-12-11: QQQ 640.57, EMA50 677.04, DD score +0.445, no call signal. 0.20-delta put 2026-12-18 617 bid 3.40 (IV 34%).

VIX legs (Cboe VIX_History.csv; FRED timed out). Same test, cagr / sharpe / max dd, 2022 / 2026 %:

| third leg | DD<0 or leg | leg alone |
|---|---|---|
| VIX > 20 | 13.2 / 1.04 / -10.4, 4.1 / 13.9 | 11.6 / 0.90 / -16.7, 0.3 / 10.4 |
| VIX > 25 | 16.8 / 1.20 / -10.8, 4.1 / 13.9 | 14.7 / 0.96 / -21.5, -2.8 / 2.6 |
| VIX > 30 | 16.9 / 1.24 / -11.1, 9.3 / 13.9 | 10.0 / 0.66 / -27.1, -19.3 / -6.6 |
| VIX > its 50d mean | 13.5 / 1.08 / -12.3, 2.5 / 13.8 | 14.2 / 1.04 / -12.3, -2.3 / 13.9 |
| VIX < 20 | 28.5 / 1.54 / -14.7, 7.6 / 31.5 | 23.7 / 1.08 / -30.6, -28.7 / 23.8 |

Refuted: calls on high VIX (fear) cut CAGR to 10-17%: high-VIX selloffs rebound, the calls lose the shares at the bottom. Only "DD<0 or VIX < 20" ties the best (28.5 / 1.54), no gain. VIX 2026-12-11: 23.25.

VIX now from TradingView (`deck-stack exec tv -- tv/tv_fetch.js CBOE:VIX D 2000` -> engine/.cache/tv/CBOE_VIX_D.json): same results as Cboe.

SPY % below its all-time high (adj closes since 2019), same test, cagr / sharpe / max dd, 2022 %:

| third leg | cagr | sharpe | max dd | 2022 |
|---|---|---|---|---|
| **DD < 0 (best)** | **29.1** | **1.53** | **-13.8** | 7.6 |
| DD<0 or SPY > 5 / 10 / 15 / 20% off ATH | 13.7 / 15.0 / 16.1 / 21.8 | 1.08 / 1.14 / 1.21 / 1.35 | -10.4 / -13.1 / -11.7 / -13.7 | 4.1 / 4.1 / 2.5 / 1.6 |
| SPY > 5 / 10 / 15 / 20% off ATH alone | 10.1 / 11.5 / 10.6 / 13.2 | 0.78 / 0.70 / 0.63 / 0.70 | -15.8 / -27.0 / -28.2 / -36.8 | -2.7 / -15.2 / -19.7 / -31.9 |
| DD<0 and SPY < 5 / 10 / 15 / 20% off ATH | 23.7 / 25.1 / 27.1 / 29.2 | 1.11 / 1.24 / 1.34 / 1.50 | -29.8 / -24.8 / -21.8 / -13.8 | -24.7 / -19.6 / -11.5 / 5.0 |

Refuted both ways: calls when SPY is far off its high sell into falls that rebound (CAGR 10-22%); blocking calls when SPY is far off its high drops the 2022 calls (dd -22 to -30%). The DD score alone stays best. State 2026-12-11: SPY 9.5% off its high, VIX 23.25.

## 2026-12-12: dip-buy sleeve for the idle cash (`engine/reports/dip_sleeve.py`)

Buy QQQ (or each Mag 7 name, 1/7 slot each) the session after it closes x% below its all-time high (adj closes since 2019), sell when back within 1% of the high; T-bills otherwise. 2020-03 on:

| sleeve alone | cagr | sharpe | max dd | time in |
|---|---|---|---|---|
| T-bills | 3.0 | - | 0 | 0 |
| QQQ buy-hold | 17.4 | 0.76 | -35.6 | 100 |
| Mag 7 equal-weight buy-hold | 31 | 1.02 | -49 | 100 |
| QQQ 10 / 15 / 20 / 25 / 30% off ATH | 14.7 / 10.0 / 13.9 / 11.3 / 7.9 | 0.75 / 0.60 / 0.84 / 0.78 / 0.75 | -29.9 / -29.9 / -29.9 / -21.9 / -21.9 | 48 / 35 / 32 / 27 / 22 |
| Mag 7 10 / 15 / 20 / 25 / 30% off ATH | 20.8 / 22.9 / 22.1 / 22.2 / 24.1 | 0.81 / 0.90 / 0.95 / 1.02 / 1.25 | -47.1 / -45.3 / -40.8 / -38.8 / -33.6 | 71 / 61 / 47 / 42 / 35 |

Combined with the best QQQ wheel (fixed weights, daily rebalance; at $300k the cash left under 4 put contracts is ~18%):

| portfolio | cagr | sharpe | max dd |
|---|---|---|---|
| wheel 82% + T-bills 18% | 24.2 | 1.57 | -11.3 |
| wheel 82% + QQQ 20% off 18% | 26.4 | 1.49 | -12.0 |
| wheel 82% + Mag 7 20% off 18% | 28.1 | 1.49 | -14.5 |
| **wheel 82% + Mag 7 30% off 18%** | **28.4** | **1.58** | **-12.4** |
| wheel 70% + T-bills 30% | 21.0 | 1.60 | -9.6 |
| wheel 70% + Mag 7 30% off 30% | 27.9 | 1.58 | -12.2 |

Plausible: Mag 7 bought 30% off their highs adds ~4 pt CAGR to the idle cash at the same Sharpe. QQQ dip-buying alone is worse than holding QQQ (too few dips, sells at the high). Caveat: the Mag 7 were picked knowing they won (survivorship); 'all-time high' only since 2019.

## 2026-12-12: put/call ratio, open interest and VIX/MOVE at peaks (`engine/reports/pcr.py`, `engine/reports/mkt_pcr.py`)

Peak = close is the max of +-20 sessions and a >= 10% fall follows within 60 sessions. z = 5-day mean vs the previous 60 sessions.

Per name (ThetaData chains, DTE <= 60; QQQ, SPY, Mag 7; 2020 on; 179 peaks):
- At peaks: volume PCR z -0.40 (call-heavy), OI PCR z +0.25, OI +13.4% over 20 sessions (all days +8.1%). 32% of peaks have volume PCR z < -1 vs 21% of all days.
- Forward 20d by volume PCR z quintile (low = most calls): QQQ +0.53 +1.98 +1.26 +1.72 +2.43, SPY +0.73 +1.36 +1.42 +1.25 +1.62; pooled flat. OI PCR z: QQQ +1.92 +2.41 +2.13 +1.04 +0.43 (opposite sign), SPY flat. OI change: flat.

Market-wide (TradingView USI:PCC total, USI:PCCE equity, TVC:MOVE, CBOE:VIX):
- At QQQ peaks PCC z -0.72, PCCE z -0.77, VIX/MOVE z -0.75 (SPY peaks -0.77 / -0.73 / -1.27): complacency before the top, in hindsight.
- Forward 20d QQQ by PCC z quintile: +2.03 +1.27 +1.13 +1.11 +1.93 (U-shape: low PCR is not followed by weak returns). VIX/MOVE level: +1.92 +0.46 +0.39 +1.20 +3.78, worst 60d -4.4 -7.4 -7.9 -7.1 -3.6 (equity fear above bond fear = best forward returns, contrarian).
- As the call leg of the final QQQ wheel (29.09 / 1.53 / -13.77): DD<0 or PCC z<-1 28.23 / 1.51; DD<0 or VIX/MOVE z>1 18.52 / 1.25; DD<0 and not VIX/MOVE z>1 27.39 / 1.31 / -19.06; DD<0 and not PCC z>1 24.66 / 1.25 / -21.41; others tie or lose.

Verdict: refuted as a trading leg. Low put/call ratios do show up at peaks, but they are just as common before rallies, so they don't predict a top. Final strategy unchanged.
Now (2026-12-11): PCC 0.93 (z +0.44), PCCE 0.77 (z -0.25), MOVE 87.6, VIX/MOVE 26.5 (z +1.36): no complacency signal.

## 2026-12-13: VIX/MOVE as a wheel rule refuted; dip sleeve live signal; flagship A/D divergence on dips (`engine/reports/vixmove_rule.py`, `sleeve_signal.py`, `dip_ad.py`)

VIX/MOVE "high fear" = above its trailing 252-session 70/80/90th percentile (no look-ahead). On the final QQQ wheel (29.09 / 1.53 / -13.77):
- No calls on high fear: 26.8 / 1.27 / -22.7 (p70), the same pattern at p80 / p90. Blocking calls removes the exits that keep drawdowns small.
- 0.35 / 0.50-delta puts on high fear (own the rally): 28.6 / 1.41 / -18.1 at best. Both: worse.
- Verdict: refuted. The forward-return edge after stock fear runs above bond fear is already captured by holding the shares between call signals.

Dip sleeve, live: `python engine/reports/sleeve_signal.py <capital> <put strike>`. Idle cash = capital - QQQ put collateral, split 1/7 per Mag 7 name; the state is replayed from 2019 so a name already held stays held. 2026-12-11, $300k with 4 puts at 617: idle 53,200, 7,600 per name. GOOGL (33.2% off ATH), NVDA (46.7%) and TSLA (28.7%: bought earlier, not yet back at its high) are held; the others are flat.

Flagship piece on the dips: buy only when A/D diverges (A/D line up over 63 sessions while the price fell). Sleeve alone / wheel 82% + sleeve 18%:
- 20% off: 22.1 / 0.95 / -40.8 -> with A/D 24.3 / 1.14 / -36.1; combo 28.1 / 1.49 -> 28.5 / 1.55.
- 25% off: 22.2 / 1.02 -> 25.0 / 1.24; combo 28.1 / 1.52 -> 28.6 / 1.57.
- 30% off: 24.1 / 1.25 / -33.6 -> 23.4 / 1.38 / -31.6; combo 28.4 / 1.58 / -12.4 -> 28.3 / 1.61 / -11.9.
- Verdict: A/D helps shallower dips, but it adds nothing at 30% (7 names, few trades). The live rule stays at 30% off ATH, no filter. Sector acceleration and P/B don't apply to 7 mega caps.

## 2026-12-13: flagship acceleration and A/D on the final strategy refuted (`engine/reports/accel_ad.py`)

Acceleration = 63-session return minus the 63 before (the flagship's accel_3mo, daily). A/D = the 63-session change of the accumulation/distribution line.

As the QQQ wheel call leg (best 29.09 / 1.53 / -13.77):
- DD<0 or QQQ accel<0: 16.9 / 1.27 / -10.4. DD<0 and QQQ accel<0: 24.9 / 1.27 / -24.1.
- DD<0 or QQQ A/D down: 24.7 / 1.43 / -12.4. DD<0 and QQQ A/D down: 25.8 / 1.19 / -22.6.
- DD<0 or QQQ distribution (A/D down, price up): 28.0 / 1.50 / -13.8. The "and" version: 18.5 / 0.85 / -35.1.
- DD<0 or XLK accel<0: 15.4 / 1.16. The "and" version: 24.5 / 1.26 / -22.5.

As a buy filter on the 30%-off Mag 7 dip sleeve (sector: XLK for AAPL/MSFT/NVDA, XLC for GOOGL/META, XLY for AMZN/TSLA). Sleeve alone / wheel 82% + sleeve 18%:
- No filter: 24.1 / 1.25 / -33.6; combo 28.4 / 1.58 / -12.4.
- Sector accel>0: 15.3 / 1.06; combo 26.8 / 1.60 / -11.3. Stock accel>0: 16.2 / 1.11; combo 27.0 / 1.60.
- Stock A/D up: 23.0 / 1.33 / -31.6; combo 28.2 / 1.59 / -11.9. Sector accel and A/D: 13.2 / 1.01; combo 26.4 / 1.60.

Verdict: refuted. Momentum filters make a dip buyer wait for the turn and miss the rebound, and they make a call seller sell into strength that keeps running. Both rules are unchanged.

## 2026-12-13: top-10 market-cap dip sleeve on the wheel's leftover cash (`engine/reports/top10_dip.py` -> `top10_dip.html`)

Setup:
- QQQ final wheel at $300k. `wheel(..., cap=)` is new; `e.attrs['idle']` = cash not securing a put.
- The leftover cash (whole contracts leave ~$20-60k), plus the sleeve's own gains, is split equally over the names in a dip.
- A name enters the session after it closes >= X% below its ATH (since 2016-12), only while it is in that year's top 10 by market cap. It exits after a close within 1% of its ATH. With no name in a dip, the cash earns T-bills.
- Fills at the next session's close.

| $300k, 2020-03 to 2026-12 | cagr | sharpe | max dd | end $ |
|---|---|---|---|---|
| wheel + T-bills (final) | 28.7 | 1.53 | -13.3 | 1,669,430 |
| + top-10 dips 20% | 29.1 | 1.49 | -14.9 | 1,711,534 |
| + top-10 dips 25% | 30.2 | 1.51 | -17.3 | 1,811,938 |
| + top-10 dips 30% | 31.4 | 1.55 | -17.0 | 1,920,264 |
| QQQ buy-hold | 17.4 | 0.76 | -35.6 | 887,954 |

- The sleeve at 30% was invested 87% of sessions. +2.7 pt CAGR, with a deeper drawdown: the sleeve's gains compound in stocks, not in more puts.
- Held on 2026-12-11: META, TSLA, AVGO, GOOGL, NVDA. $52,800 leftover is $10,560 per name.
- Caveats: the yearly top-10 lists are typed from memory (approximate). Equal weight is rebalanced daily. Dividends are ignored.
- Verdict: plausible. Adopted for the leftover cash at 30%.

## 2026-12-13: top-10 dip sleeve at 300k CAD, entry/exit grid with the DD score (`engine/reports/top10_dip.py 300000`)

The account is 300,000 CAD, which is $208,623 USD at USD/CAD 1.4380 (TradingView FX_IDC:USDCAD, 2026-12-10). That buys 3 QQQ puts near 618 ($185,400); $23,227 is left for the sleeve.

DD = the DD score vs SPY (`ind.independent(...).isortino`, the same settings as QQQ), per top-10 name.

| + sleeve rule (entry -> exit) | cagr | sharpe | max dd |
|---|---|---|---|
| wheel + T-bills (final) | 28.46 | 1.54 | -13.59 |
| 30% off -> within 1% of ATH | 32.24 | 1.55 | -17.95 |
| 20% off -> within 1% of ATH | 29.27 | 1.49 | -14.97 |
| 30% off -> 10% off ATH | 30.85 | 1.52 | -16.84 |
| 30% off -> DD < 0 after > 0 | 29.95 | 1.49 | -16.83 |
| 20% off -> DD < 0 after > 0 | 29.47 | 1.48 | -17.03 |
| 30% off and DD > 0 -> DD < 0 | 28.96 | 1.50 | -15.10 |
| 20% off and DD > 0 -> DD < 0 | 29.98 | 1.52 | -15.03 |
| 10% off and DD > 0 -> DD < 0 | 28.41 | 1.46 | -15.84 |
| 30% off -> DD < 0 after > 0, or ATH | 29.87 | 1.49 | -16.35 |
| no dip, DD > 0 -> DD < 0 (top-10 momentum) | 28.34 | 1.47 | -14.80 |

- In CAD: wheel + T-bills 29.8 / -15.4; + 30%-to-ATH sleeve 33.7 / -18.8.
- Verdict: the DD-score entries and exits are refuted. Selling a mega-cap dip on a DD wobble cuts the rebound short, and a higher exit or no exit wins. The rule stays 30% off -> within 1% of ATH.

### Top-10 dip sleeve: exits above the pre-dip high (300k CAD = $208,623 USD)
Entry at 30% off the all-time high. The high is fixed at entry (h0). g = % over h0, measured from the buy onward.

| exit | cagr | sharpe | max dd |
|---|---|---|---|
| within 1% of the ATH (baseline) | 32.24 | 1.55 | -17.95 |
| 5% over the pre-dip high | 31.13 | 1.51 | -18.04 |
| 10% over | 30.79 | 1.51 | -17.96 |
| 20% over | 29.42 | 1.48 | -18.76 |
| 30% over | 29.58 | 1.50 | -16.59 |
| back at the high, then a 5% drop from the peak since the buy | 30.64 | 1.50 | -17.59 |
| back at the high, then a 10% drop from the peak | 30.07 | 1.50 | -16.90 |
| back at the high, then a 15% drop from the peak | 29.60 | 1.50 | -14.78 |

- Verdict: refuted. Holding past the old high only lowers CAGR and Sharpe. The recovery to the high is where the dip edge lives. The cash freed at that point is better used on the next dip, or held in T-bills under the puts. The rule stays 30% off -> within 1% of ATH.

### Top-10 sleeve: whole sleeve in one name (300k CAD = $208,623 USD)
Each variant puts all of the leftover cash into a single top-10 name. A new name is picked only after the current one is sold. Fills at the next close.

| rule | cagr | sharpe | max dd |
|---|---|---|---|
| equal weight, 30% off -> within 1% of ATH (previous best) | 32.24 | 1.55 | -17.95 |
| highest DD score (DD > 0) -> DD < 0 | 28.37 | 1.47 | -13.53 |
| biggest dip >= 10% with DD > 0 -> within 1% of ATH | 29.89 | 1.46 | -16.86 |
| biggest dip >= 10% with DD > 0 -> DD < 0 | 29.87 | 1.49 | -16.80 |
| biggest dip >= 20% with DD > 0 -> within 1% of ATH | 29.86 | 1.49 | -16.32 |
| biggest dip >= 20% with DD > 0 -> DD < 0 | 30.05 | 1.52 | -15.73 |
| **biggest dip >= 30% with DD > 0 -> within 1% of ATH** | **35.77** | **1.62** | -16.52 |
| biggest dip >= 30% with DD > 0 -> DD < 0 | 28.69 | 1.49 | -15.40 |
| biggest dip >= 30% (no DD filter) -> within 1% of ATH | 36.02 | 1.60 | -20.45 |

- Trades of the best rule: JPM 2020-03 -> 2021-01; TSLA 2021-06 -> 2021-10; NVDA 2022-01 -> 2023-05; AMZN 2023-05 -> 2024-04; TSLA 2024-04 -> 2024-12; TSLA 2025-03 -> 2025-12; AVGO bought 2026-10-30, still held (27% off, DD +0.64).
- Only 6 round trips. The jump from about 30 at the 20% threshold to 35.8 at 30% suggests the result is fragile and depends on a few trades.
- The DD > 0 filter keeps the CAGR and cuts the max drawdown from -20.5 to -16.5.
- Monday: the whole sleeve goes into AVGO (~66 shares at 350.80).

### Standalone one-name dip strategy, no options (300k CAD = $208,623 USD, 2020-03 to 2026-12-11)
The whole account sits in the deepest top-10 dip that is at least X% off its ATH with DD > 0. It is sold within 1% of the ATH. When nothing qualifies, the account is in T-bills. Script: `engine/reports/one_dip.py`, output `one_dip.html`.

| rule | cagr | sharpe | max dd |
|---|---|---|---|
| >= 20% with green DD | 27.88 | 0.73 | -71.69 |
| >= 25% with green DD | 41.20 | 0.95 | -71.69 |
| **>= 30% with green DD** | **63.78** | **1.29** | -60.82 |
| >= 35% with green DD | 54.49 | 1.19 | -60.82 |
| >= 40% with green DD | 42.18 | 1.03 | -61.99 |
| >= 30%, no DD filter | 67.40 | 1.25 | -60.82 |
| QQQ wheel + T-bills | 28.46 | 1.54 | -13.59 |
| QQQ buy-hold | 17.40 | 0.76 | -35.62 |

- Yearly returns (30% with green DD): 2020 +35.6, 2021 +61.2, 2022 -33.4, 2023 +237.1, 2024 +197.4, 2025 +71.9, 2026 +12.3.
- 7 trades, all winners so far. JPM +, TSLA +45.9, NVDA +77.5 (bought 2022-01; the -60.8% drawdown is NVDA in 2022), AMZN +54.2, TSLA +143.4, TSLA +70.0, AVGO open +8.9.
- Verdict: the return is huge, but it comes from a handful of picks, with a -61% drawdown and a sharpe below the wheel's. The 20-25% thresholds fall to a -72% drawdown. Too fragile to be the main strategy; at most a small sleeve.

### Point-in-time top 10 (replaces the lists typed from memory): dip strategies redone
- Membership is recomputed every session by `engine/reports/top10_pit.py`, written to `engine/.cache/top10_pit.json`. Market cap = DB close x shares outstanding from the latest FinancialReport with avail_date <= that day.
- Candidates are the 40 largest at each quarter start. Filters: report <= 400 days old, 20-day median $ volume >= $500M, one share class per company (GOOGL, BRK-B, META incl. FB_old). TNT is excluded for broken candles (~$8,600 a share in 2021). ADRs (BABA, TSM) and new listings (SPCX, ANT, SKHY) are included.
- Bars: tickers with '-' are mapped to '.'. When a ticker was reused (SPCX), only bars after the last >20-day gap are kept.

| standalone one name, 300k CAD | cagr | sharpe | max dd |
|---|---|---|---|
| deepest dip >= 30% with green DD (was 63.8 on the memory lists) | -8.37 | 0.04 | -72.48 |
| deepest dip >= 20% / 25% with green DD | -9.66 / -7.01 | 0.02 / 0.09 | -76.7 / -74.1 |
| deepest dip >= 35% / 40% with green DD | 40.59 / 32.11 | 0.98 / 0.89 | -60.8 / -62.0 |
| deepest dip >= 30%, no DD filter | 53.92 | 1.10 | -60.82 |
| green DD + RSI crosses up through 50 -> DD < 0 / under EMA50 / RSI < 50 | 4.05 / 11.70 / 14.74 | 0.29 / 0.52 / 0.57 | -60.6 / -57.6 / -55.5 |
| green DD + price crosses up through EMA50 -> DD < 0 / under EMA50 / RSI < 50 | -5.26 / 0.86 / -9.37 | -0.07 / 0.17 / -0.25 | -56.7 / -49.5 / -68.0 |
| green DD + either cross -> DD < 0 / under EMA50 / RSI < 50 | -7.93 / 7.31 / 4.06 | -0.06 / 0.38 / 0.29 | -72.3 / -56.8 / -61.0 |
| QQQ buy-hold | 17.40 | 0.76 | -35.62 |

- The 30% rule: V 2020-03 -> 2020-08 +39.2%, then BABA bought 2021-06 at 30.8% off and never got back to its high. It has been held since, -60.3%. The memory lists had left out ADRs, which hid this.
- Wheel + equal-weight sleeve, 30% off -> within 1% of ATH, on point-in-time lists: 29.35 / 1.48 / -15.09 (was 32.24 on the memory lists). Wheel + T-bills: 28.46 / 1.54 / -13.59.
- Verdict: the one-name dip result was an artifact of the hand-picked lists. Green DD + RSI / EMA50 crossovers lose to QQQ buy-hold. None of these beat the wheel on Sharpe.

### Green DD + crossover entries, exit on red DD + cross down (point-in-time top 10, standalone one name, 300k CAD)
Entry: DD > 0 on the day of a cross up; the highest DD is picked when several names fire. Exit "cross down": DD < 0 on the day of the matching cross down. Exit "below": DD < 0 while the stock is already under the line.

| entry | exit | cagr | sharpe | max dd |
|---|---|---|---|---|
| RSI crosses up through 50 | red DD + RSI crosses down through 50 | **28.10** | **0.87** | -40.19 |
| RSI crosses up through 50 | red DD + RSI under 50 | 16.35 | 0.59 | -55.19 |
| price crosses up through EMA50 | red DD + cross down | -5.93 | 0.00 | -59.12 |
| price crosses up through EMA50 | red DD + below | -3.18 | 0.03 | -55.04 |
| either cross | red DD + either cross down | 6.07 | 0.35 | -72.57 |
| either cross | red DD + below | -1.77 | 0.12 | -71.27 |

- Best rule: 46 trades, 21 winners, x5.13 in total. NVDA alone is x3.72: 2022-12 -> 2023-04 +75.7%, 2024-01 -> 04 +68.4%, 2025-02 -> 09 +28.6%. All other names are about x1.38 together, roughly 5% a year.
- Verdict: the CAGR is near the wheel's, but the Sharpe is 0.87 vs 1.54 and the drawdown is -40 vs -14. The edge is NVDA's 2023-25 run. Refuted as a standalone strategy.

### Same entry (green DD + RSI crosses up through 50), exit on RSI vs its moving average (SMA 14 of RSI)
| exit | cagr | sharpe | max dd |
|---|---|---|---|
| red DD + RSI crosses down through 50 (best so far) | 28.10 | 0.87 | -40.19 |
| RSI crosses down its MA | 1.40 | 0.20 | -52.09 |
| red DD + RSI crosses down its MA | 19.68 | 0.66 | -43.33 |
| RSI under its MA | 2.10 | 0.21 | -49.30 |

- RSI crosses down its MA: 114 trades, 53 winners, x1.01 in total, 12 days on average. It exits too early: RSI dips under its MA on every pullback, so the big runs get cut.
- Verdict: refuted. The best exit is still red DD + RSI crosses down through 50.

### Entry: green DD + RSI crosses up its moving average (SMA 14 of RSI), one name, point-in-time top 10
| entry | exit | cagr | sharpe | max dd |
|---|---|---|---|---|
| green DD + RSI crosses up its MA | red DD + RSI crosses down its MA | 28.79 | 0.90 | -35.65 |
| green DD + RSI crosses up its MA | red DD + RSI crosses down through 50 | 6.25 | 0.35 | -66.80 |
| green DD + RSI crosses up its MA, RSI under 50 | red DD + RSI crosses down its MA | 4.78 | 0.31 | -39.95 |
| green DD + RSI crosses up its MA, RSI under 50 | red DD + RSI crosses down through 50 | 5.05 | 0.31 | -65.05 |
| (previous best) green DD + RSI crosses up through 50 | red DD + RSI crosses down through 50 | 28.10 | 0.87 | -40.19 |

- The best (MA cross both ways): 28 trades, 13 winners, x5.48 in total, 82 days on average. Spread across names: AVGO x1.73, META x1.58, TSLA x1.49; no single name carries it. Holds AVGO since 2026-12-11.
- Requiring RSI under 50 at the cross kills it.
- The signal must fire on the same day DD is green. META on 2026-08-25 had DD -0.04, so it was skipped; GOOGL was taken that day.
- Verdict: about equal to the previous best on CAGR, with a smaller drawdown. Still far below the QQQ wheel's Sharpe (1.54). Tuned on the same 2020-2026 data.

### Same MA-cross entry, exit on RSI crossing down its MA alone (no red DD needed)
| entry | exit | cagr | sharpe | max dd |
|---|---|---|---|---|
| green DD + RSI crosses up its MA | RSI crosses down its MA | -4.16 | 0.01 | -68.55 |
| green DD + RSI crosses up its MA, RSI under 50 | RSI crosses down its MA | -0.11 | 0.08 | -34.03 |
| green DD + RSI crosses up its MA (best) | red DD + RSI crosses down its MA | 28.79 | 0.90 | -35.65 |

- With the plain exit: 236 trades, 96 winners, x0.70 in total, 7 days on average. It whipsaws in and out on every RSI wiggle, and with fills at the next close it loses on most round trips.
- Verdict: refuted. The red-DD condition on the exit is what makes the rule work.

### Sideways-market filters on the MA-cross entry (green DD + RSI crosses up its SMA 14)
| filter at entry | exit red DD + RSI down its MA (cagr / sharpe / max dd) | exit RSI down its MA (cagr / sharpe / max dd, trades) |
|---|---|---|
| none | 28.79 / 0.90 / -35.65 | -4.16 / 0.01 / -68.55, 236 |
| ADX 14 > 20 | 28.03 / 0.96 / -33.73 | 3.42 / 0.26 / -56.37, 211 |
| ADX 14 > 25 | 10.63 / 0.47 / -44.82 | -0.41 / 0.10 / -50.28, 173 |
| efficiency ratio 20d > 0.3 | 10.25 / 0.45 / -53.92 | -6.17 / -0.20 / -49.77, 166 |
| above a rising EMA50 | 10.15 / 0.44 / -50.14 | -4.21 / -0.04 / -70.52, 220 |

- Filtering entries doesn't fix the plain exit. The churn happens after the entry, while the position is held, so the exit needs the filter. Red DD on the exit already plays that role.
- ADX > 20 is about neutral (slightly better Sharpe and drawdown, slightly lower CAGR). Stricter filters skip the good entries.
- Verdict: no new rule adopted. The way to sit out sideways markets is the red-DD condition on the exit.

## PARKED: green DD + RSI crosses its MA (one name from the point-in-time top 10)
Promising, but not adopted: the QQQ wheel + T-bills (28.46 / 1.54 / -13.59) stays the strategy. Come back to this later.
- Rule: each day, among the top 10 US stocks by market cap on that day, buy the one with the highest DD score whose DD is green (> 0) and whose RSI 14 crosses up its SMA 14 that day. Put the whole account in it. Sell when DD turns red and RSI crosses down its SMA 14 on the same day. Signals on the close, fills at the next close, T-bills when flat.
- Result (2020-03 to 2026-12): 28.79 CAGR, 0.90 Sharpe, -35.65 max dd, 28 trades, x5.48. ADX > 20 at entry: 28.03 / 0.96 / -33.73.
- Refuted variants: exit without the red-DD condition (whipsaws in sideways markets), RSI under 50 at entry, crosses through 50, ER / rising-EMA50 / ADX > 25 entry filters.
- To rerun: `python engine/experiments/top10_pit.py` (writes engine/.cache/top10_pit.json from the DB), then `python engine/experiments/one_dip.py 300000 'green DD + RSI crosses up its MA -> red DD + RSI crosses down its MA'` (inside the backend container, PYTHONPATH=/app).
- Next ideas: as the wheel's idle-cash sleeve instead of T-bills; allow green DD a few days before or after the cross; ADX filter on the exit side; trading costs.

### 2026-12-13: the four next ideas (`engine/experiments/one_dip.py`, CAGR / Sharpe / max dd, 2020-03 to 2026-12)
| variant | CAGR | Sharpe | max dd |
|---|---|---|---|
| parked rule | 28.79 | 0.90 | -35.65 |
| green DD in the 3 / 5 / 10 days before the cross | 31.09 / 26.83 / 21.36 | 0.95 / 0.85 / 0.72 | -35.65 / -41.49 / -41.49 |
| cross in the last 3 / 5 / 10 days, RSI still above its MA, DD green today | 40.57 / 31.42 / 21.11 | 1.10 / 0.92 / 0.72 | -48.71 / -48.71 / -50.78 |
| exit also on a plain RSI cross down when ADX < 20 / ADX < 25 / ADX falling | 18.01 / 10.12 / 22.74 | 0.64 / 0.45 / 0.79 | -38.82 / -53.75 / -41.69 |
| parked exit only when ADX < 20 / ADX < 25 / ADX falling | 16.41 / 18.81 / 13.78 | 0.65 / 0.69 / 0.54 | -43.68 / -49.93 / -54.39 |
| costs 5 / 10 / 25 bps a side | 28.28 / 27.77 / 26.24 | 0.89 / 0.88 / 0.84 | -35.78 / -35.91 / -36.29 |
| QQQ wheel, idle cash in the parked rule (0 / 10 bps) | 28.17 / 28.15 | 1.51 / 1.51 | -13.82 / -13.85 |
| QQQ wheel + T-bills | 28.46 | 1.54 | -13.59 |

- Timing window: no robust gain. The 3-day windows look better (40.6 after, 31.1 before), but 5 and 10 days fall below the parked rule, and the 3-day-after version has a deeper drawdown (-48.7). A gain only at one window size looks like noise.
- ADX on the exit: refuted in every form. It cuts winners short and makes the drawdown deeper.
- Costs: about -0.5 pt CAGR per 5 bps a side with 28 trades. Not a deal breaker.
- Wheel idle-cash sleeve: -0.3 pt CAGR and a slightly lower Sharpe than T-bills. The cash not securing a put is small, and the sleeve sits in it when the wheel is already exposed. Shortcut: sleeve P&L is added on top of the wheel and not fed back into its cash.
- Verdict: still parked. The QQQ wheel + T-bills stays the strategy.
- Setup in a fresh worktree: FRED can time out from the backend container (seed engine/.cache/fred from CSVs). The script uses FRED DEXCAUS when the tv USDCAD cache is missing. The wheel needs the ThetaData chain cache (engine/.cache/chain_eod), because the API allows only one session at a time.

### 2026-12-13: cutting the drawdown of the cross-in-the-last-k-days entry (CAGR / Sharpe / max dd)
- Where the 3-day window's -48.7% comes from: 2026-05-14 to 2026-07-29, fully invested the whole time (MU 26 sessions, WMT 23, AVGO 3). It is a single-name loss inside a bull market, not a market crash.
| variant | 3-day window | 5-day window |
|---|---|---|
| no cut | 40.57 / 1.10 / -48.71 | 31.42 / 0.92 / -48.71 |
| SPY above EMA200 at entry | 23.95 / 0.80 / -48.71 | 12.01 / 0.51 / -41.90 |
| same, plus exit when SPY falls below EMA200 | 11.26 / 0.49 / -54.09 | 12.56 / 0.53 / -39.10 |
| exit on red DD alone | 19.67 / 0.68 / -45.64 | 19.04 / 0.66 / -50.96 |
| 10% trailing stop (name barred 10 sessions) | 12.23 / 0.55 / -61.97 | 28.01 / 0.95 / -41.34 |
| 15% trailing stop | 40.08 / 1.23 / -46.31 | 45.23 / 1.37 / -35.83 |
| 20% trailing stop | 43.74 / 1.20 / -43.07 | 41.82 / 1.20 / -43.07 |
- SPY trend gate: refuted. The loss happened with SPY above its EMA200, so the gate only removes good trades.
- Trailing stop: 15-20% raises CAGR and Sharpe, but the drawdown stays at -36 to -46%, and 10% is much worse than 15%. Results jump around between nearby settings, so this is likely fitted to the few trades.
- Conclusion: with the whole account in one stock, the drawdown is a single-stock drawdown, and exit rules don't fix that. Next lever: split across the top 2-3 qualifying names.

### 2026-12-13: split across the top n qualifying names (`runn` in one_dip.py, equal slots rebalanced daily, empty slots in T-bills; CAGR / Sharpe / max dd)
| entry -> exit | 1 name | top 2 | top 3 | top 2, 15% stop | top 3, 15% stop | top 2 / top 3 @ 10 bps a side |
|---|---|---|---|---|---|---|
| parked rule (cross today) | 28.79 / 0.90 / -35.65 | **38.45 / 1.30 / -25.93** | 27.35 / 1.10 / -24.70 | | | |
| cross in the last 3 days | 40.57 / 1.10 / -48.71 | 38.67 / 1.30 / -33.14 | **40.16 / 1.44 / -29.63** | 34.80 / 1.25 / -25.08 | 34.83 / 1.37 / -27.50 | 37.20 / 1.27 / -33.34; 38.85 / 1.41 / -30.52 |
| cross in the last 5 days | 31.42 / 0.92 / -48.71 | 29.98 / 1.03 / -42.10 | 32.19 / 1.17 / -32.53 | 30.85 / 1.14 / -25.63 | 28.15 / 1.17 / -30.73 | 28.57 / 0.99 / -42.91; 30.78 / 1.13 / -33.34 |
| QQQ wheel + T-bills | 28.46 / 1.54 / -13.59 | | | | | |

Year by year (%):
| | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| parked, top 2 | 45.6 | 33.7 | -11.2 | 49.2 | 117.0 | 48.7 | 8.6 |
| parked, top 3 | 41.4 | 25.8 | -14.9 | 39.2 | 76.8 | 51.2 | -9.0 |
| 3-day window, top 2 | 43.2 | 21.8 | -13.8 | 130.4 | 90.7 | 50.6 | -8.0 |
| 3-day window, top 3 | 71.4 | 27.2 | -24.1 | 82.2 | 92.1 | 63.9 | 3.3 |
| QQQ wheel + T-bills | 58.2 | 18.0 | 8.5 | 39.1 | 12.7 | 30.9 | 31.0 |

- Splitting is the lever that works. Every entry gets a better Sharpe and a shallower drawdown with 2-3 names than with 1. The 3-day window with the top 3 names is the best balance: 40.2 / 1.44 / -29.6, and 38.9 / 1.41 / -30.5 after 10 bps a side.
- Still behind the wheel on risk. The drawdown is about 2x the wheel's -13.6. The split beats the wheel on CAGR in 2023-2025 (the 2023-24 mega-cap AI run), but loses in 2022 (-11 to -24 vs +8.5) and in 2026.
- Fragile: parked top 2 vs top 3 differs by 11 pt CAGR, with about 30 entries in all. Not tested on a separate period.
- Verdict: still parked, but now a real candidate. The 3-day window with the top 3 names is the version to keep. Next: walk-forward (fit on 2020-2023, test on 2024-2026); a 50/50 mix of it and the wheel (low correlation in 2022 and 2026).

### 2026-12-13: walk-forward and mix with the QQQ wheel (end of one_dip.py)
Walk-forward: all 70 variants in the script ranked by Sharpe on 2020-03 to 2023-12, then checked on 2024-01 to 2026-12. This is optimistic, because the variants were designed looking at the full period.
- Rank correlation of Sharpe in vs out of sample: 0.66. The ordering mostly holds.
- Top in-sample picks, out of sample (CAGR / Sharpe / max dd, OOS rank of 70): 3-day window 1 name 20% stop 34 / 0.93 / -43 (24); 3-day top 2 15% stop 28 / 1.03 / -25 (18); 3-day top 3 15% stop 33 / 1.31 / -27 (8); 3-day top 2 40 / 1.28 / -33 (11). Single-name variants fade out of sample; the split versions hold.
- 3-day window top 3: in sample 33.4 / 1.23 / -29.6, out of sample 50.1 / 1.74 / -19.7. QQQ wheel: in 31.1 / 1.61 / -11.1, out 25.9 / 1.47 / -13.6.

Mix (3-day window top 3 at 10 bps a side + the QQQ wheel; weights reset daily). Daily return correlation with the wheel: 0.50.
| mix (strategy / wheel) | CAGR | Sharpe | max dd | OOS 2024-26 | 2022 | 2026 |
|---|---|---|---|---|---|---|
| 0 / 100 (wheel) | 28.46 | 1.54 | -13.59 | 25.9 / 1.47 / -13.6 | 8.5 | 31.0 |
| **30 / 70** | **32.20** | **1.70** | **-13.26** | 33.0 / 1.79 / -13.3 | -2.2 | 22.3 |
| 50 / 50 | 34.41 | 1.67 | -14.47 | 37.6 / 1.84 / -13.1 | -9.1 | 16.6 |
| 70 / 30 | 36.37 | 1.58 | -20.16 | 42.1 / 1.81 / -15.6 | -15.6 | 11.0 |

- 30 / 70 beats the wheel alone on all three numbers, in sample and out of sample. 50 / 50 gives +6 pt CAGR for about 1 pt more drawdown.
- Shortcuts: the weights reset every day (no drift, no rebalancing cost), and the wheel is scaled linearly. With 70% of $300k the wheel still trades whole QQQ contracts, so a real run needs `wheel(cap=0.7 * CAP)`.
- Verdict: best result so far. Candidate: 30 / 70 or 50 / 50, 3-day window top 3 + the QQQ wheel. Before adopting: rerun with the real split capital and a monthly rebalance, and paper-trade the strategy's live picks alongside the wheel.

### 2026-12-13: the mix with real capital (two separate accounts, never rebalanced)
The wheel sim takes no cash in or out mid-run, so a monthly rebalance would need changes to `wheel()`. Instead, each sleeve runs on its own share of $300k CAD (= $208,627 USD): the wheel through `wheel(cap=...)` with whole contracts, and the strategy at 10 bps a side.
| mix (strategy / wheel) | CAGR | Sharpe | max dd | OOS 2024-26 | strategy weight at the end | 2022 | 2026 |
|---|---|---|---|---|---|---|---|
| 30 / 70 | 32.12 | 1.67 | -13.32 | 33.5 / 1.76 / -13.3 | 42% | -2.5 | 17.1 |
| 50 / 50 | 33.50 | 1.61 | -15.02 | 38.2 / 1.76 / -15.0 | 65% | -9.7 | 10.7 |
- 30 / 70 matches the daily-reset version (32.20 / 1.70 / -13.26): whole contracts and drift barely matter. The wheel alone on $146k: 28.54 / 1.53, same as on the full account.
- Without rebalancing, the strategy grows from 30% to 42% of the account, and 50 / 50 drifts to 65%, so its drawdown rises to -15.0. A yearly reset back to the target weights keeps the risk where it was chosen.
- Verdict: adopt-ready on paper: 30 / 70, rebalanced once a year. Next: paper-trade the strategy's live picks next to the wheel.

### 2026-12-13: yearly reset tested (one wheel run per calendar year on its target share of the account at the year's first session)
| setup | CAGR | Sharpe | max dd | OOS 2024-26 | 2022 | 2026 |
|---|---|---|---|---|---|---|
| wheel alone, continuous | 28.46 | 1.54 | -13.59 | 25.9 / 1.47 / -13.6 | 8.5 | 31.0 |
| wheel alone, restarted yearly (control) | 27.73 | 1.55 | -15.43 | | | |
| 30 / 70, reset yearly | 32.12 | 1.73 | -14.81 | 32.6 / 1.88 / -14.8 | -3.6 | 22.3 |
| 50 / 50, reset yearly | 34.13 | 1.69 | -15.81 | 38.5 / 1.91 / -14.2 | -11.2 | 17.2 |
- The restart itself costs the wheel 0.7 pt CAGR and 1.8 pt of drawdown (a flat restart sells shares mid-recovery and opens new puts). Against that like-for-like control, 30 / 70 adds +4.4 pt CAGR and +0.18 Sharpe with a smaller drawdown (-14.8 vs -15.4).
- The reset keeps 50 / 50 from drifting to 65% strategy: Sharpe 1.69 vs 1.61 without it.
- A real yearly reset only moves cash between the two accounts, so the wheel doesn't need to restart flat. The true result should land between this and the no-rebalance run (32.1 / 1.67 / -13.3).
- Verdict: confirmed. 30 / 70 reset once a year beats the wheel alone on CAGR and Sharpe, with about the same drawdown. Next: paper-trade.

## 2026-12-13: four ideas on the best wheel, QQQ and SPY (`engine/experiments/wheel_ideas.py`)
Setup: best wheel ('down+intra +roll', 7-day options, 0.20-delta puts, 0.50-delta calls, resale at the expiry close), $208,623 start, 2020-03 to 2026-12. Event dates: CPI and Fed rate decisions from the EODHD economic calendar (127 events); earnings report dates of AAPL, MSFT, NVDA, AMZN, META, GOOGL from EODHD (report day and the day after). "Inside its life" = an event within 10 calendar days after the signal day.

QQQ (cagr / sharpe / max dd / cagr 2020-22 / cagr 2023+):
| idea | result |
|---|---|
| baseline | 28.46 / 1.54 / -13.59 / 28.22 / 28.60 |
| (1) put 0.30 delta in uptrend (above EMA50, DD > 0), 0.20 otherwise | 26.99 / 1.46 / -14.85 |
| (1) put 0.40 / 0.20 | 25.88 / 1.34 / -16.17 |
| (1) put 0.30 / 0.15 | 21.11 / 1.35 / -16.03 |
| (2) ladder, 3 tranches started 0/2/4 sessions apart | 25.76 / 1.52 / -12.85 |
| (3) no new put when FOMC + CPI inside its life | 17.78 / 1.04 / -17.43 |
| (3) 0.10-delta put when FOMC + CPI inside its life | 18.84 / 1.39 / -14.06 |
| **(3) no new put when mega-cap earnings inside its life** | **31.31 / 1.83 / -9.56 / 35.20 / 28.53** |
| (3) 0.10-delta put when mega-cap earnings inside its life | 29.75 / 1.66 / -14.56 |
| (3) no new put, FOMC + CPI + earnings | 16.94 / 1.08 / -17.43 |
| (4) 20% / 30% / 50% in the parked one-name rule (daily rebalanced) | 29.64 / 1.57 / -17.08; 30.02 / 1.51 / -18.83; 30.37 / 1.31 / -22.96 |

Earnings skip robustness (QQQ, share of days blocked):
| variant | blocked | result |
|---|---|---|
| window 5 days | 19% | 27.27 / 1.52 / -14.74 (too short: does not cover a 7-day put) |
| window 7 days | 26% | 32.44 / 1.84 / -9.41 / 39.82 / 27.30 |
| window 10 days | 31% | 31.31 / 1.83 / -9.56 |
| window 14 days | 41% | 30.68 / 1.80 / -10.42 |
| drop AAPL / MSFT / GOOGL | ~30% | about unchanged |
| drop AMZN / META | 30% | 29.94 / 1.77; 30.23 / 1.76 |
| drop NVDA | 18% | 32.90 / 1.74 / -15.07 (NVDA earnings carry the drawdown cut) |
| NVDA only | 12% | 27.87 / 1.60 / -10.30 |
- Years with the 10-day window: 2021 17.5, 2022 26.6, 2023 27.2, 2024 11.5, 2025 36.0, 2026 38.9.

SPY: its DD score vs SPY is always 0, so the call signal never fires and the wheel just holds shares (15.82, same as buy-hold). With SPY's own absolute DD score (`dd_stock`) instead: baseline 8.37 / 0.95 / -11.18; best 0.40 / 0.20 put delta 13.16 / 1.09; 20% one-name 13.24 / 1.21; earnings skip 6.61; FOMC + CPI skip 2.20. SPY premiums are too thin: QQQ stays the underlying.

Verdict:
- Candidate: skip new QQQ puts when AAPL / MSFT / NVDA / AMZN / META / GOOGL report within the next 7-10 days. +2.9 to +4.0 CAGR, Sharpe 1.54 to 1.83, max dd -13.6 to -9.5, and it holds across windows of 7-14 days and with any single name dropped. Caveat: the rule was found on the same data it was scored on, and EODHD report dates are actual dates (normally announced 2-4 weeks ahead, so usable live).
- Refuted: regime put delta on QQQ, ladder (contract rounding at $69k a tranche costs return), FOMC/CPI skip, the SPY wheel. Sleeve: +1 to +2 CAGR for a worse drawdown.

## 2026-12-13: FINAL strategy updated: earnings skip added (user decision)
QQQ wheel as before (down+intra +roll, 7-day options, 0.20-delta puts, 0.50-delta calls, next-session fills, resale at the expiry close), plus: no new put while AAPL, MSFT, NVDA, AMZN, META or GOOGL reports within the next 10 calendar days (report day or the day after). The cash waits in T-bills; shares already held and their calls are unaffected.
`wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, puts=~earnings_block(bt.sessions))`
- $1M start (chart): 32.18% CAGR / Sharpe 1.82 / max dd -10.0% (2020-22 36.3, 2023+ 29.2), vs 29.1 / 1.53 / -13.8 without the skip. $208,623 start: 31.31 / 1.83 / -9.56.
- Chart: `python engine/reports/qqq_chart.py earn`, then `chart_html.py engine/reports/qqq_wheel_earn_chart.json engine/reports/qqq_wheel_earn_chart.html`.
- Next blocked window: 2027-01-18 to 2027-01-28 (MSFT / META 01-27, AAPL 01-28). NVDA, AMZN and GOOGL's next dates were not in EODHD yet: check them before each put from February on.

## 2026-12-13: four more ideas on the final wheel (QQQ wheel + earnings skip), $208,623 start, 2020-03 to 2026-12

Script: `engine/experiments/wheel_ideas2.py`. The baseline is the final wheel: 7-day options, 0.20-delta puts, 0.50-delta calls and the down+intra rule, with no new put while a mega cap reports within 10 days. Columns are CAGR %, Sharpe, max drawdown %, CAGR 2020-22 and CAGR 2023+.

| variant | CAGR | Sharpe | max DD | 2020-22 | 2023+ |
|---|---|---|---|---|---|
| final wheel (earnings skip) | 31.31 | 1.83 | -9.56 | 35.20 | 28.53 |
| (1) SPY put during the earnings window | 26.89 | 1.55 | -13.37 | 30.16 | 24.54 |
| (1) IWM put during the earnings window | 20.96 | 1.18 | -17.47 | 25.39 | 17.83 |
| (1) XLV put during the earnings window | 20.57 | 1.28 | -17.77 | 35.20 | 10.95 |
| (1) GLD put during the earnings window | 19.97 | 1.16 | -21.16 | 17.33 | 21.89 |
| (2) also no new call in the window | 23.71 | 1.31 | -21.09 | 23.22 | 24.05 |
| (3) also no new put in the monthly opex week | 25.24 | 1.56 | -15.69 | 36.07 | 17.80 |
| (3) also no new put in the last 3 sessions of the month | 18.23 | 1.16 | -16.15 | 15.98 | 19.87 |
| (3) also no new put in the December opex week | 31.39 | 1.84 | -9.55 | 35.28 | 28.47 |
| (4) 30% top-3 rule / 70% final wheel (two accounts, never rebalanced) | 33.69 | 1.88 | -11.47 | 30.67 | 35.97 |
| (4) 50% top-3 rule / 50% final wheel | 34.92 | 1.75 | -14.59 | 26.35 | 41.62 |

Ideas 1 to 3 are refuted. Putting the idle cash to work on another ETF during the earnings window hurts. The switched shares then also carry the QQQ call rule, and those names get assigned without the QQQ rebound. Holding calls back makes things worse as well, because the calls are what free the shares. Opex and month-end skips cost premium for no risk gain. The December skip touches only 2% of days and changes nothing.

Idea 4 holds up. Thirty percent in the top-3 one-name rule and 70% in the final wheel gives 33.69 / 1.88 / -11.47: more CAGR and Sharpe than the wheel alone, for 1.9 points more drawdown. All of that gain comes from 2023 onward, while 2020-22 is lower (30.7 vs 35.2). The top-3 rule has no fees beyond its 10 bps a side and is not paper-traded yet.

Caveat: the top-3 curve is the other session's one_dip.py output (engine/.cache/top3_eq.parquet). It was not regenerated here.

Decision (2026-12-13): the user keeps 100% in the final wheel (QQQ wheel + earnings skip). The 30/70 top-3 mix is not adopted for now: its gain comes only from the 2023-25 mega-cap momentum run, the top-3 rule lost 28.9% in 2022, and the mix trails the wheel in 2020-22.

## 2026-12-13: re-tune, put spread in the earnings window, margin, on the final wheel ($208,623, `engine/experiments/wheel_ideas3.py`)

The baseline is the final wheel: QQQ, 0.20-delta 7-day puts, 0.50-delta calls, the down+intra rule and the earnings skip. It makes 31.31 / 1.83 / -9.56, with CAGR 35.20 in 2020-22 and 28.53 in 2023+. Each row below changes one thing.

| variant | CAGR | Sharpe | max DD | 2020-22 | 2023+ |
|---|---|---|---|---|---|
| put delta 0.15 | 16.46 | 1.36 | -11.58 | 16.65 | 16.31 |
| put delta 0.25 | 29.86 | 1.70 | -12.20 | 32.88 | 27.68 |
| put delta 0.30 | 26.77 | 1.42 | -17.12 | 29.95 | 24.29 |
| 5-day options | 19.21 | 1.14 | -14.40 | 15.85 | 21.57 |
| 10-day options | 13.71 | 1.08 | -14.72 | 4.77 | 20.62 |
| 14-day options | 20.34 | 1.24 | -16.27 | 23.30 | 18.22 |
| call delta 0.3 | 28.82 | 1.59 | -13.70 | 34.19 | 25.07 |
| call delta 0.4 | 27.63 | 1.64 | -11.03 | 32.74 | 24.03 |
| call delta 0.6 | 28.73 | 1.76 | -11.01 | 30.21 | 27.63 |
| put spread 3% wide in the window | 27.52 | 1.51 | -13.73 | 27.70 | 27.36 |
| put spread 5% wide in the window | 27.92 | 1.51 | -13.96 | 27.48 | 28.20 |
| put spread 10% wide in the window | 28.33 | 1.53 | -13.65 | 27.93 | 28.58 |
| lev 1.1 (margin) | 34.60 | 1.81 | -11.00 | 39.04 | 31.43 |
| lev 1.2 | 37.27 | 1.80 | -12.28 | 42.18 | 33.78 |
| lev 1.3 | 40.37 | 1.79 | -13.71 | 45.79 | 36.53 |

Re-tune: the current settings stay best. The result is sharply peaked, though: 0.15 delta halves the CAGR and 10-day options give 13.7. That is a warning sign of fitting to this sample, so the 31% should be treated as optimistic.

Put spread (new `wheel(wing=(frac, Series))`): it is worse than skipping at every width. The short leg still gets assigned in the window, and the wing only pays below its strike, so the skip's protection is mostly lost.

Margin: each 0.1 of leverage adds about 3 points of CAGR and 1.4 points of drawdown, with the Sharpe flat. It is the same strategy at a bigger size, and lev 1.2 fills the 4th contract at $208k. Not modelled: IBKR margin hikes and forced selling in a crash. It needs a margin account. Not adopted unless the user chooses it.

## 2026-12-13: the 30 / 70 mix redone against the final wheel (earnings skip), $208,627 start
`one_dip.py` now runs every wheel with `puts=~earnings_block(...)`. Strategy sleeve: cross in the last 3 days, top 3 names, 10 bps a side. Daily return correlation with the wheel: 0.43 (0.50 before the skip).
| setup | CAGR | Sharpe | max dd | OOS 2024-26 | 2022 |
|---|---|---|---|---|---|
| final wheel alone | 31.31 | 1.83 | -9.56 | | |
| final wheel, restarted yearly (control) | 30.97 | 1.83 | -12.92 | | |
| 30 / 70, daily reset | 34.30 | 1.94 | -10.21 | 35.8 / 2.00 / -10.2 | 9.0 |
| 30 / 70, never rebalanced (real capital) | 33.69 | 1.88 | -11.47 | 35.5 / 1.93 / -11.5 | 9.4 |
| 30 / 70, reset yearly (chained yearly wheels) | 34.69 | 1.96 | -12.85 | 36.5 / 2.08 / -11.2 | 7.5 |
| 50 / 50, reset yearly | 36.02 | 1.85 | -16.33 | 40.9 / 2.05 / -13.8 | -3.1 |
- 30 / 70 still adds +2.4 to +3.7 pt CAGR and +0.05 to +0.13 Sharpe over the final wheel. The drawdown is 1-2 pt deeper than the wheel's -9.6 (vs its own restart control, about the same).
- 2022 is positive in the mix (+7.5 to +9.4) even though the sleeve lost 24.1% that year. The 2023-25 objection in the earlier decision ("gain only from the mega-cap run") still holds for the sleeve on its own.
- Live picks for the sleeve (signals on the 2026-12-11 close): AAPL, AMZN, LLY, 1/3 each. AMZN replaced MSFT on 2026-12-09. Each holding is sold when its DD is red and its RSI crosses down its MA.

## 2026-12-13: crash switch: 100% in the top-3 sleeve while SPY is down X% (else 30 / 70 with the final wheel)
Back to 30 / 70 when SPY is within X/2 of its high. Daily-reset weights, 10 bps a side on the sleeve. SPY's max drawdown in the backtest: -34.1% (2020-03-23); 2022 max -25.4%.
| switch at SPY | CAGR | Sharpe | max dd | 2020 | 2022 | 2023 |
|---|---|---|---|---|---|---|
| never (30 / 70) | 34.30 | 1.94 | -10.21 | 62.9 | 9.0 | 42.1 |
| -10% | 31.89 | 1.58 | -26.02 | 48.1 | -18.7 | 94.5 |
| -15% | 31.18 | 1.62 | -26.02 | 41.8 | -16.7 | 83.4 |
| -20% | 31.64 | 1.64 | -26.02 | | | |
| -25% | 33.17 | 1.77 | -14.55 | 45.8 | -5.9 | 73.7 |
| -30% | 31.16 | 1.85 | -10.21 | 38.8 | 9.0 | 42.1 |
- Refuted at every threshold. The sleeve is a momentum entry (RSI turning up in mega caps), so it keeps buying bounces during a falling market and gets stopped out. In 2022 it lost 24% while the wheel made money: a crash is exactly when the wheel should carry the account, not the sleeve.
- -30% fired once (27 sessions in March-April 2020) and cost 24 pt that year: the sleeve was buying into the crash's last leg.

### Top-3 sleeve made practical: engine/experiments/top3_sleeve.py (2026-12-13)
Daily runner for the 30% sleeve as traded: buy 1/3 of the sleeve at entry, let it drift (no daily rebalance), whole shares, 10 bps a side, fill at the next close. Prints holdings (entry date/price, P&L, weak flag) and the next close's orders.
- Drift version: 38.76% CAGR / Sharpe 1.39 / max dd -33.15%, 94 trades, win rate 54%, avg +3.4%, median 45 days held (daily-rebalance 10 bps: 38.85 / 1.41 / -30.52). Drift costs ~3 pts of drawdown: winners grow (AAPL 44% of the sleeve now).
- Holdings 2026-12-11: AAPL since 2026-05-06 +17.8%, LLY since 2026-08-20 +10.5% (both red DD, RSI under MA: lagging exit, still in profit), AMZN since 2026-12-10 +1.0%. No orders.
- DECISION 2026-12-13: not adopted, parked again. 30/70 reset yearly (34.7 / 1.96 / -12.9) doesn't beat the final wheel (31.3 / 1.83 / -9.6) by enough for the extra work and single-name risk. Stay 100% QQQ wheel.

### Top-3 sleeve on the final wheel's idle cash only (2026-12-13): refuted
Cash not securing a put (wheel attrs['idle']) goes into the top-3 sleeve (10 bps), T-bills otherwise; one_dip.py tail. Idle cash = mean 18% / median 5% of equity.
- Wheel + sleeve on idle cash: 31.61 / 1.57 / -17.89 (2022 +12.8, 2023 +51.3) vs wheel alone 31.31 / 1.83 / -9.56 (2022 +26.6).
- +0.3 pt CAGR for double the drawdown. The idle cash is biggest exactly when the wheel waits out a drop (down+intra, earnings skip), so the stocks get the most money in selloffs. Keep idle cash in T-bills.
## 2026-12-13: buy or sell a 7-day put + call on QQQ in the earnings window (`engine/experiments/strangle_window.py`)

This was the user's idea for the window the earnings skip leaves idle. It is tested trade by trade, with no overlap, from 2020-03 to 2026-12. Fills are at the next session's quotes (ask to buy, bid to sell) and positions are settled at intrinsic on the expiry close. Cost and P&L are per trade, in % of spot.

| structure | window | trades | cost | long P&L | short P&L | long win % |
|---|---|---|---|---|---|---|
| straddle 0.50 delta | no | 202 | 2.468 | -0.231 | 0.177 | 37.6 |
| straddle 0.50 delta | yes | 83 | 2.459 | -0.266 | 0.216 | 37.3 |
| strangle 0.20 delta | no | 203 | 0.709 | -0.066 | 0.042 | 31.5 |
| strangle 0.20 delta | yes | 83 | 0.712 | -0.140 | 0.116 | 30.1 |

Buying is refuted. It loses money in and out of the window, and loses more in it, so the window's options are not underpriced for volatility. The window's danger for the wheel is directional (puts assigned on drops), not a bigger move both ways.

Selling earns a little more in the window: +0.12% a week for the 0.20 strangle, which is about +1.8% a year on the account at full size over 31% of days. It needs a naked call (margin, unlimited loss) with the put still assigned on drops. Not adopted; the skip stays.

## 2026-12-13: defined-risk multi-leg trades in the earnings window (`engine/experiments/spreads_window.py`)

These are the same trade-by-trade conditions as `strangle_window.py`: QQQ, 7-day options, ask to buy, bid to sell, settled at intrinsic. Credit and P&L are per trade in % of spot; "% risk" is the P&L as a share of the structure's maximum loss.

| structure | window | trades | credit | P&L | P&L % risk | win % |
|---|---|---|---|---|---|---|
| iron condor (short 0.20 P/C, long 0.10 P/C) | no | 203 | 0.371 | -0.052 | -4.8 | 67.5 |
| iron condor | yes | 82 | 0.370 | -0.051 | -4.1 | 65.9 |
| iron butterfly (short 0.50 P/C, long 0.20 P/C) | no | 202 | 1.706 | 0.047 | 4.4 | 46.5 |
| iron butterfly | yes | 83 | 1.711 | 0.044 | 0.6 | 47.0 |
| bear call spread (short 0.20 C, long 0.10 C) | no | 203 | 0.164 | -0.061 | -7.2 | 76.8 |
| bear call spread | yes | 85 | 0.168 | -0.047 | -7.1 | 76.5 |

All are refuted. The wings cost more than the edge of the short legs: the four bid-ask spreads plus the long legs eat the +0.12% a week the naked strangle made in the window. Only the iron butterfly is slightly positive, and in the window it earns 0.6% of its risk per trade, which is zero within the noise. No structure beats the window's T-bill yield, so the earnings skip stays.

## 2026-12-13: directional structures in the earnings window (`spreads_window.py bull "bear put" risk collar`)

These are the same conditions as the table above. Credit is negative for a debit, and for the collar it includes the shares. A synthetic put (long call + short shares) was skipped: by put-call parity it equals the long put, and buying puts already lost in `strangle_window.py`.

| structure | window | trades | credit | P&L | P&L % risk | win % |
|---|---|---|---|---|---|---|
| bear put spread 0.50 / 0.20 (debit) | no | 206 | -0.873 | -0.100 | -5.9 | 34.0 |
| bear put spread 0.50 / 0.20 | yes | 82 | -0.877 | 0.068 | 8.8 | 41.5 |
| bear put spread 0.30 / 0.10 | no | 205 | -0.468 | -0.069 | -10.2 | 21.0 |
| bear put spread 0.30 / 0.10 | yes | 84 | -0.473 | 0.003 | 3.0 | 25.0 |
| bull call spread 0.50 / 0.20 (debit) | no | 202 | -0.905 | 0.029 | 3.6 | 44.6 |
| bull call spread 0.50 / 0.20 | yes | 86 | -0.923 | -0.045 | -10.4 | 39.5 |
| risk reversal (short 0.20 P, long 0.20 C) | no | 203 | 0.085 | 0.159 | 0.3 | 85.2 |
| risk reversal | yes | 82 | 0.072 | 0.138 | 0.3 | 81.7 |
| collar (shares, long 0.20 P, short 0.20 C) | no | 203 | -100.110 | 0.227 | 8.4 | 61.1 |
| collar | yes | 82 | -100.096 | 0.120 | 3.9 | 56.1 |

The window flips the sign of the directional trades. Bear put spreads lose in normal weeks and win in the window, while the bull call spread does the opposite. This is the same drop risk the earnings skip avoids. The 0.50 / 0.20 bear put spread makes +8.8% of its risk per trade in the window. That comes from 82 trades and a 41.5% win rate, so it is not yet shown to be more than noise.

The risk reversal and collar are long QQQ in disguise. They earn less in the window than outside, and the risk reversal's percent-of-risk figure is meaningless (its max loss is set by the 50% price grid).

Open lead: a small bear put spread as a hedge during the window. This needs a significance test (t-stat, by year) and a run inside the wheel before it counts.

## 2026-12-13: every option strategy on the CBOE list, by market condition (`engine/experiments/option_zoo.py`)

There are 41 unique payoffs (parity duplicates folded in: covered call ~ short put, synthetic stock ~ stock, synthetic put ~ long put). Each is tested on QQQ with 7-day legs, plus 30-day back legs for the calendars, one trade per weekly cycle: 288 cycles from 2020-03 to 2026-12. Results are split by 12 conditions on the signal day:
- all;
- in or outside the earnings window;
- above or below EMA50;
- DD score above or below 0;
- 20-day vol above or below its 1-year median;
- RSI14 under 40 or over 60;
- down+intra call days.

That makes 492 tests. A result counts only with |t| >= 3.4 (Bonferroni 5%) and the same sign in 2020-23 and 2024-26. The full table is in engine/reports/option_zoo.csv (untracked).

12 tests pass. All of them say one of two things.

| condition | structure | trades | P&L % spot / week | t | win % | years + |
|---|---|---|---|---|---|---|
| all | short put 0.20 | 279 | +0.163 | 3.90 | 86.4 | 7/7 |
| DD score > 0 | short put 0.20 | 156 | +0.200 | 3.87 | 87.2 | 7/7 |
| high vol | short put 0.20 | 142 | +0.228 | 3.67 | 88.0 | 7/7 |
| RSI14 < 40 | short put 0.20 | 29 | +0.502 | 5.38 | 96.6 | 6/7 |
| all | long put 0.20 | 279 | -0.175 | -4.19 | 13.6 | 0/7 |
| all | short put calendar | 278 | -0.148 | -4.38 | 37.8 | 0/7 |
| all | short call calendar | 288 | -0.119 | -3.63 | 40.3 | 0/7 |

The remaining passes are the long put 0.20 losing (RSI14 < 40, DD > 0, high vol) and the short put calendar losing (outside the earnings window, DD > 0), the mirrors of the above.

1. Selling the 0.20 put has a real edge, which is the wheel's own leg. It is stronger on oversold days (RSI14 < 40: +0.50% a week, 29 trades), in high vol, and with DD > 0. Buying that put is its mirror and loses.
2. The short calendars lose, but the long calendars are about zero (call -0.014, put +0.004). That loss is the bid-ask cost, not an edge.

No spread, butterfly, condor, ratio, straddle or strangle passes under any condition. The window's bear put spread (+0.068, t below the bar) does not pass either, so it is noise.

Note: standalone, the short 0.20 put earns about the same in the earnings window as outside it (+0.177 vs +0.157). The skip helps the wheel because assignment there leaves it holding falling shares, which a cash-settled trade does not count.

Lead: sell a bigger put (more contracts on margin, or a higher delta) on RSI14 < 40 days. Test it inside the wheel.

## Oversold put inside the wheel (2026-12-13, `experiments/wheel_ideas4.py`)

The option zoo found that the sold put earns about three times its usual weekly P&L when QQQ's RSI14 is below 40. This test applies that signal to the final wheel ($208,623, 2020-03 to 2026-12). RSI14 < 40 occurs on 11.6% of sessions.

| variant on RSI14 < 40 days | CAGR | Sharpe | max DD | 2020-22 | 2023+ |
|---|---|---|---|---|---|
| final wheel (no change) | 31.31 | 1.83 | -9.56 | 35.20 | 28.53 |
| put delta 0.30 | 29.93 | 1.66 | -12.39 | 32.70 | 27.92 |
| put delta 0.40 | 29.38 | 1.58 | -13.46 | 34.37 | 25.85 |
| put delta 0.50 | 27.32 | 1.42 | -15.23 | 32.98 | 23.34 |
| lev 1.2 | 34.77 | 1.79 | -11.36 | 39.03 | 31.73 |
| lev 1.5 | 40.02 | 1.72 | -14.22 | 45.53 | 36.12 |
| put even in the earnings window | 32.94 | 1.82 | -10.92 | 39.33 | 28.45 |
| put delta 0.50 + lev 1.2 | 29.00 | 1.36 | -15.89 | 36.32 | 23.91 |

Verdict: the edge does not carry over into the wheel.
- A higher delta hurts every metric. The standalone edge measured the put alone. Inside the wheel, a deeper strike brings more assignments, and those assignments land in falling markets.
- Margin only on oversold days (lev 1.2: 34.77 / 1.79 / -11.36) is no better than flat margin of 1.1 on every day (34.60 / 1.81 / -11.00, from wheel_ideas3). Timing the margin adds nothing.
- Letting the oversold signal override the earnings skip adds 1.6 points of CAGR. Sharpe stays flat and max DD gets worse by 1.4 points. The gain comes entirely from 2020-22, so it is not adopted.

The final wheel stays unchanged.

## +roll into the same expiration (2026-12-13, `experiments/wheel_roll.py`, `wheel(roll_exp=(lo, hi))`)

The final wheel's +roll buys the put back when QQQ is below its level at the sale but the put still costs less than its premium, then sells a fresh 0.20-delta put about 7 days out (a roll down and out). This test resells in the closed put's own expiration (roll down only) when that put had lo..hi calendar days left, otherwise the usual 7-day put. $208,623, 2020-03 to 2026-12.

| variant | CAGR | Sharpe | max DD | 2020-22 | 2023+ | rolls | assigned |
|---|---|---|---|---|---|---|---|
| final wheel (roll out to ~7 days) | 31.31 | 1.83 | -9.56 | 35.20 | 28.53 | 63 | 16 |
| same expiry always | 22.27 | 1.32 | -21.34 | 24.23 | 20.66 | 53 | 20 |
| same expiry if >= 3 days left | 24.40 | 1.47 | -18.06 | 30.23 | 20.12 | 58 | 17 |
| same expiry if >= 5 days left | 25.59 | 1.51 | -16.02 | 33.20 | 20.32 | 58 | 17 |
| same expiry if <= 2 days left | 26.61 | 1.50 | -15.15 | 28.09 | 25.50 | 48 | 19 |
| same expiry if <= 4 days left | 24.95 | 1.40 | -21.34 | 24.23 | 25.24 | 49 | 19 |

Verdict: refuted. Every same-expiry variant loses 5 to 9 points of CAGR and roughly doubles the drawdown. The value of the roll is the extra week it buys: QQQ gets time to recover, and the later expiry collects more premium. A roll down within the same week collects little premium and still ends in more assignments (17 to 20 against 16). The final wheel keeps rolling out to about 7 days.

## +roll further out or to another delta (2026-12-13, `experiments/wheel_roll.py out`, `wheel(roll_dte=, roll_pd=)`)

Only the put sold right after a +roll buy-back changes; the next put is the usual 0.20-delta 7-day one. Final wheel, $208,623, 2020-03 to 2026-12.

| variant | CAGR | Sharpe | max DD | 2020-22 | 2023+ | rolls | assigned |
|---|---|---|---|---|---|---|---|
| final wheel (roll to ~7 days, 0.20 delta) | 31.31 | 1.83 | -9.56 | 35.20 | 28.53 | 63 | 16 |
| roll out to 10 days | 22.46 | 1.65 | -12.64 | 15.01 | 28.11 | 73 | 14 |
| roll out to 14 days | 15.20 | 1.30 | -12.57 | 11.71 | 17.77 | 84 | 13 |
| roll out to 21 days | 13.41 | 1.12 | -18.53 | 10.17 | 15.80 | 74 | 15 |
| roll out to 30 days | 11.19 | 1.14 | -13.78 | 11.99 | 10.59 | 89 | 9 |
| roll to delta 0.10 | 29.66 | 1.73 | -12.43 | 35.71 | 25.62 | 62 | 18 |
| roll to delta 0.15 | 29.71 | 1.73 | -12.13 | 35.62 | 25.78 | 61 | 18 |
| roll to delta 0.25 | 28.94 | 1.69 | -11.40 | 30.38 | 27.88 | 56 | 16 |
| roll to delta 0.30 | 29.09 | 1.63 | -11.78 | 32.42 | 26.70 | 50 | 17 |
| roll to 14 days, delta 0.15 | 16.47 | 1.43 | -12.10 | 13.96 | 18.29 | 88 | 13 |
| roll to 14 days, delta 0.25 | 14.51 | 1.18 | -12.88 | 9.37 | 18.36 | 79 | 14 |

Verdict: refuted. Rolling further out cuts CAGR sharply, from 31 to between 11 and 22. A longer put drifts further below the falling spot, so it gets rolled again and again (73 to 89 rolls), and each buy-back pays the spread for little premium. Fewer assignments do not make up for that. Changing the roll's delta costs 1.6 to 2.4 points of CAGR and about 2 to 3 points of drawdown in either direction. Combined with the same-expiry test, the roll is already at its best: 7 days and 0.20 delta.

## +roll trigger threshold (2026-12-13, `experiments/wheel_roll.py th`, `wheel(roll_th=)`)

The +roll normally fires on any close below QQQ's level at the put's sale, provided the put still costs less than its premium. Here it fires only once QQQ is x below that level. Final wheel, $208,623, 2020-03 to 2026-12.

| roll trigger | CAGR | Sharpe | max DD | 2020-22 | 2023+ | rolls | assigned |
|---|---|---|---|---|---|---|---|
| any drop (final wheel) | 31.31 | 1.83 | -9.56 | 35.20 | 28.53 | 63 | 16 |
| 0.5% below | 23.64 | 1.43 | -18.69 | 25.84 | 22.04 | 28 | 16 |
| 1% below | 26.74 | 1.52 | -17.10 | 29.91 | 24.46 | 12 | 19 |
| 2% below | 27.56 | 1.56 | -17.45 | 32.08 | 24.34 | 3 | 19 |
| 3% below | 26.42 | 1.43 | -17.10 | 29.41 | 24.27 | 1 | 19 |
| 5% below | 26.23 | 1.41 | -17.10 | 28.52 | 24.37 | 0 | 20 |

Verdict: refuted. Most rolls fire on small dips; even a 0.5% threshold cuts them from 63 to 28. A put bought back early on a small dip is still cheap. Once QQQ is 1% or more below the sale level, the put's ask has usually risen above the premium, so the profit condition blocks the roll and the put runs to assignment. With 5% (no rolls at all) the wheel makes 26.23 / 1.41 / -17.10, so the any-drop roll is worth about 5 points of CAGR and 7.5 points of drawdown. The 0.5% row is worse than having no roll, which looks like path noise (12 more lost rolls, same assignments); I did not dig into it. Taken with the same-expiry, further-out and delta tests, every part of the roll is already at its best.

## +roll at a loss (2026-12-13, `experiments/wheel_roll.py cap`, `wheel(roll_cap=)`)

The +roll normally closes the put only while its ask is below the premium collected (still in profit). Here it closes it while the ask is below `roll_cap` times the premium, so it rolls at a loss. Final wheel, $208,623, 2020-03 to 2026-12.

| roll while put ask < | CAGR | Sharpe | max DD | 2020-22 | 2023+ | rolls | assigned |
|---|---|---|---|---|---|---|---|
| 1x premium (final wheel) | 31.31 | 1.83 | -9.56 | 35.20 | 28.53 | 63 | 16 |
| 1.5x | 27.68 | 1.68 | -10.73 | 28.40 | 27.13 | 109 | 12 |
| 2x | 25.94 | 1.64 | -8.81 | 25.93 | 25.90 | 139 | 9 |
| 3x | 14.66 | 1.42 | -8.31 | 5.10 | 22.09 | 196 | 6 |
| 5x | 10.16 | 1.21 | -10.54 | 4.85 | 14.14 | 218 | 5 |
| any price | 9.98 | 1.26 | -10.42 | 5.01 | 13.71 | 222 | 3 |

Verdict: refuted. Rolling at a loss avoids assignments (16 down to 3), but every roll locks in the loss plus the spread, and rolls more than triple. The 2x cap trims max DD by 0.75 points for 5.4 points of CAGR, which is not worth it. In 2020-22, rolling at a loss chases a falling market: CAGR drops to 5 at caps of 3x and above. Assignment followed by calls recovers better than repeated loss-taking.

## +roll gates round 2 (2026-12-16, `experiments/wheel_roll.py more`, `wheel(roll_cap=<1, roll_if=, take=)`)

Extra conditions on the final wheel's +roll (QQQ below the sale level, put ask < premium: buy back, sell a fresh 0.20-delta ~7-day put). `roll_if(d, short, spot)` is a new knob AND-ed with the usual trigger. Final wheel, $208,623, 2020-03 to 2026-12 (baseline 31.28 today vs 31.31 on 2026-12-13: data refresh).

| variant | CAGR | Sharpe | max DD | 2020-22 | 2023+ | rolls | assigned |
|---|---|---|---|---|---|---|---|
| final wheel (any drop, ask < premium) | 31.28 | 1.83 | -9.56 | 35.20 | 28.47 | 63 | 16 |
| ask < 0.9x premium | 29.36 | 1.63 | -15.55 | 33.64 | 26.32 | 48 | 19 |
| ask < 0.75x premium | 27.31 | 1.49 | -19.31 | 27.57 | 27.09 | 34 | 18 |
| ask < 0.5x premium | 26.08 | 1.41 | -17.14 | 28.35 | 24.24 | 15 | 20 |
| >= 2 days left | 31.28 | 1.83 | -9.56 | 35.20 | 28.47 | 63 | 16 |
| >= 3 days left | 31.20 | 1.75 | -10.49 | 29.89 | 32.12 | 44 | 16 |
| >= 4 days left | 29.76 | 1.60 | -13.85 | 28.95 | 30.31 | 23 | 18 |
| >= 5 days left | 31.00 | 1.65 | -14.08 | 31.66 | 30.28 | 12 | 20 |
| <= 3 days left | 22.88 | 1.42 | -17.60 | 30.37 | 17.53 | 32 | 19 |
| <= 4 days left | 25.66 | 1.57 | -18.54 | 30.45 | 22.28 | 41 | 16 |
| QQQ within 1% of the strike | 26.35 | 1.42 | -17.10 | 28.52 | 24.58 | 2 | 20 |
| within 2% | 24.36 | 1.44 | -13.87 | 31.04 | 19.72 | 32 | 17 |
| within 3% | 27.05 | 1.47 | -14.91 | 24.53 | 28.86 | 41 | 17 |
| within 5% | 29.81 | 1.66 | -11.71 | 31.45 | 28.60 | 60 | 16 |
| drop under 0.5% only | 27.23 | 1.48 | -15.86 | 29.48 | 25.39 | 36 | 20 |
| drop under 1% only | 29.14 | 1.63 | -15.01 | 30.08 | 28.22 | 45 | 18 |
| + take profit on puts at 50% | 21.20 | 1.20 | -18.12 | 21.24 | 20.95 | 61 | 16 |
| + take profit at 25% | 24.41 | 1.45 | -14.67 | 31.83 | 19.09 | 76 | 18 |
| + take profit at 10% | 22.28 | 1.41 | -16.01 | 33.32 | 14.86 | 77 | 16 |

Verdict: refuted, keep the plain rule. Every gate that skips rolls costs Sharpe and roughly doubles max DD: the roll's value is in the early, cheap buy-backs on any dip, and filtering them out sends more puts to assignment. ">= 2 days left" is identical to the baseline (no roll ever fires with < 2 days left: the expiry day is excluded and the profit test rarely holds the day before). ">= 3 days left" wins 2023+ (32.1 vs 28.5) but loses 2020-22 by 5.3 and Sharpe 1.75 vs 1.83: a half-split flip, not adopted. Take-profit without the QQQ-down condition churns premium away (21-24% CAGR). Together with the 2026-12-13 tests (threshold, loss cap, same expiry, further out, delta) the +roll is at its optimum.

## Shorter calls and cancelling recovered calls (2026-12-16, `experiments/wheel_call_dte.py`, `wheel(cdte=)`)

Two ideas on the final wheel's 0.50-delta calls (down+intra signal, puts unchanged at 0.20 / 7 days). (1) Calls 3-5 calendar days instead of 7 (`cdte`): on the 21 logged calls the intrinsic owed at expiry averaged $7.02/share vs $4.42 three sessions after entry. (2) Cancel a queued call when QQQ (adjusted close) is back above its EMA50 at the fill close, or when the whole signal has cleared there (15 of 21 logged calls; they lost $1.83/share after premium). $208,623, 2020-03 to 2026-12.

| calls | DTE | CAGR | Sharpe | max DD | 2020-22 | 2023+ | calls | called away |
|---|---|---|---|---|---|---|---|---|
| signal (final wheel) | 7 | 31.28 | 1.83 | -9.56 | 35.20 | 28.47 | 21 | 16 |
| signal | 3 | 27.46 | 1.64 | -12.98 | 27.81 | 27.18 | 24 | 16 |
| signal | 4 | 28.77 | 1.71 | -13.08 | 30.65 | 27.40 | 22 | 17 |
| signal | 5 | 28.43 | 1.67 | -14.69 | 30.67 | 26.67 | 24 | 17 |
| cancel if above EMA50 at fill | 7 | 26.41 | 1.49 | -16.37 | 26.93 | 26.01 | 21 | 14 |
| cancel if above EMA50 at fill | 3 / 4 / 5 | 24.16 / 25.24 / 24.94 | 1.41 / 1.45 / 1.42 | -16.9 / -16.8 / -19.8 | | | | 14-15 |
| cancel if signal cleared at fill | 7 | 24.90 | 1.29 | -19.94 | 20.28 | 28.32 | 16 | 8 |
| cancel if signal cleared at fill | 3 / 4 / 5 | 26.77 / 23.77 / 23.97 | 1.39 / 1.33 / 1.35 | -20.9 / -18.9 / -13.0 | | | | 9-10 |

Verdict: refuted, both. Shorter calls collect less premium and are re-sold more often (more spread); calls get called away just as often, so CAGR drops 2.5-3.8 points and DD rises 3.4-5 points. Cancelling recovered calls keeps the shares longer, and the drops that follow (2020-22: CAGR 35 -> 20-27) cost more than the call losses saved: per-call losses on the logged trades ignore that the call is what sheds the shares before the next leg down. The 7-day call on the signal day stays. Also not run: a 30-day IWM iron butterfly (IWM hedged VRP already "best of 13, not an edge", line ~3083; iron butterflies on QQQ lost to their wings, line ~1719).

## Idle cash in QQQ, ITM call rolls, stop-loss (2026-12-13, `experiments/wheel_ideas5.py`, `wheel(stop=)`)

Final wheel, $208,623, 2020-03 to 2026-12. Mean idle cash (not securing a put) is 17.6% of equity. The idle-cash fill is an overlay: the idle fraction is held in QQQ instead of T-bills, re-set daily at the close, with no trading cost and no dividends.

| variant | CAGR | Sharpe | max DD | 2020-22 | 2023+ |
|---|---|---|---|---|---|
| final wheel | 31.31 | 1.83 | -9.56 | 35.20 | 28.53 |
| idle cash in QQQ | 24.33 | 1.26 | -23.25 | 28.21 | 21.57 |
| idle cash in QQQ, at most 15% of equity | 31.34 | 1.73 | -11.64 | 35.11 | 28.65 |
| ITM call bought back, new call on signal | 16.76 | 0.85 | -36.76 | 12.49 | 20.12 |
| ITM call rolled to 0.30 delta 7 days | 21.16 | 1.01 | -23.03 | 20.58 | 21.77 |
| ITM call rolled to 0.50 delta 14 days | 27.46 | 1.30 | -21.07 | 24.89 | 29.53 |
| stop 5% below cost, new put at once | 25.95 | 1.70 | -10.87 | 29.49 | 23.41 |
| stop 5% below cost, wait 10 sessions | 25.30 | 1.67 | -11.32 | 28.67 | 22.89 |
| stop 10% or 15% below cost (wait 0 or 10) | 31.31 | 1.83 | -9.56 | 35.20 | 28.53 |

Verdict: all three refuted.
- Idle cash in QQQ: the idle cash is mostly the earnings-skip windows and the days after a call-away. Putting it in QQQ re-adds exactly the risk the skip removes, so max DD goes from -9.6 to -23. A 15% cap gains nothing (+0.03 CAGR) for 2 points more drawdown.
- ITM call rolls lose again on the final wheel, as on the older baseline (call_roll.py): getting called away is what protects the wheel.
- Stop-loss: assigned shares never closed 10% below the cost basis in this period, so 10% and 15% stops never fire. A 5% stop sells at the low and loses 5.4 points of CAGR.

## Poor man's covered call with the leftover cash (2026-12-13, `experiments/pmcc.py`)

The final wheel runs on $208,623 minus a 10.7% sleeve ($22,323, the cash 3 contracts leave idle today). The sleeve buys a ~1-year QQQ call (LEAPS) at the ask and sells it at the bid with 90 days left, buying a new one the same session. Against it, it sells 7-day calls settled at intrinsic. Sleeve cash earns T-bills. The split is fixed at the start and never rebalanced. LEAPS quotes come from ThetaData (`leaps_dip.chain_day` / `marks`, bid marks with gaps carried forward). 2020-03 to 2026-12.

| variant | sleeve CAGR / Sharpe / max DD | sleeve 2020-22 / 2023+ | wheel + sleeve CAGR / Sharpe / max DD | wheel + sleeve 2020-22 / 2023+ |
|---|---|---|---|---|
| final wheel alone | | | 31.31 / 1.83 / -9.56 | 35.20 / 28.53 |
| LEAPS 0.80 only | 27.59 / 0.71 / -90.71 | -17.04 / 76.08 | 31.37 / 1.42 / -25.88 | 32.13 / 30.82 |
| PMCC 0.80 / 0.30 weekly | 37.98 / 0.79 / -72.11 | 21.31 / 52.47 | 32.46 / 1.42 / -21.92 | 34.39 / 31.11 |
| PMCC 0.80 / 0.20 weekly | 28.41 / 0.71 / -82.28 | 3.11 / 51.76 | 31.44 / 1.40 / -22.82 | 33.10 / 30.26 |
| PMCC 0.80 / 0.50 on down+intra | 14.08 / 0.61 / -95.48 | -31.71 / 65.78 | 30.53 / 1.46 / -30.41 | 31.62 / 29.72 |
| PMCC 0.70 / 0.30 weekly | 29.59 / 0.72 / -83.66 | 8.46 / 48.54 | 31.53 / 1.34 / -24.84 | 33.30 / 30.28 |
| QQQ shares | 17.40 / 0.76 / -35.62 | 7.57 / 25.25 | 30.60 / 1.74 / -10.65 | 33.23 / 28.70 |

Verdict: refuted. The best sleeve (PMCC 0.80 long / 0.30 weekly short) adds 1.15 points of CAGR but more than doubles the combined max DD (-9.6 to -21.9), and Sharpe falls from 1.83 to 1.42. The LEAPS is about 3-4x leveraged on QQQ: it lost 72-95% in 2022, and the 90-day roll sold it near the low. The weekly short calls help (0.30 beats no short calls), but they cannot offset the leverage. A first run showed a fake -99% one-day drop: a LEAPS bought for the next session left cash a day before it was marked. That was fixed before these numbers. The sleeve drawdowns rest on ffilled LEAPS bid marks and were not checked contract by contract.

## Implied volatility inside the final wheel (2026-12-13)
IV = the EOD implied vol of the ~0.50-delta 7-DTE QQQ put; rank = its percentile over the past 252 sessions (no look-ahead; > 0.7 on 24.2% of sessions, < 0.3 on 33.2%). IV/RV = IV over 20d realized vol, "rich" when above its 1y median (41.8% of sessions). Script engine/experiments/wheel_iv.py. CAGR / Sharpe / max DD (2020-22, 2023+):
- final wheel 31.31 / 1.83 / -9.56 (35.20, 28.53)
- put delta 0.25 when IV rank > 0.7: 30.54 / 1.75 / -11.39; 0.30: 28.30 / 1.55 / -15.19
- put delta 0.10 when IV rank < 0.3: 29.20 / 1.76 / -9.73; 0.15: 29.94 / 1.78 / -9.74
- put delta 0.30 high / 0.15 low: 26.47 / 1.49 / -16.61
- lev 1.2 when IV rank > 0.7: 33.69 / 1.79 / -11.37 (36.61, 31.57); lev 1.5: 37.43 / 1.74 / -13.91
- lev 0.5 when IV rank < 0.3: 27.37 / 1.75 / -9.21; no put when IV rank < 0.3: 26.26 / 1.62 / -11.07
- put delta 0.30 when IV/RV rich: 29.09 / 1.66 / -11.78; put delta 0.15 when IV/RV cheap: 21.65 / 1.67 / -9.48
- lev 1.2 when IV/RV rich: 34.10 / 1.82 / -11.17 (36.93, 32.04)
Refuted: no IV rule beats the final wheel's Sharpe. The lev-when-rich/high rules only add leverage (average ~1.05-1.08x) and land on the flat lev 1.1 line (34.60 / 1.81 / -11.00), so IV adds no timing. Changing the put delta by IV loses everywhere; skipping or shrinking puts in low IV loses 4-5 pt CAGR. Final wheel unchanged.
### 2026-12-12 Trend-following claims check (`experiments/trend_claims.py`)
Turtle 55/20 close breakout + 2N stop (0.5% capital per trade, non-compounded, no costs) and TSMOM 12m sign
(vol-scaled, monthly) on 23 ETFs 2007-2026 and 22 Yahoo continuous futures 2000-2026 (roll gaps not adjusted).
- Win rate: Turtle 28.5% ETF / 26.4% futures (below the "35-45%" claim). TSMOM asset-months 48-49%.
- Asymmetry: avg win +4.3R vs avg loss -1.3R (payoff 3.3 ETF, 3.0 futures). Top 10% of trades +2443R, other 90%
  -1696R (ETF); futures +2944R vs -2657R. Without its best trade, 8/15 positive futures years flip (ETF only 1/12).
- 2008/2022: Turtle ETF +106%/+21%, futures +77%/+18%; TSMOM +7%/+21% ETF, +13%/+18% futures. Confirmed.
- 2011-19: TSMOM futures +0.3%/yr, Turtle futures -2.2%/yr (flat, confirmed); ETF versions better (+7%, +15%).
- Named trades all caught: USO short 2014 +28R, cocoa long 2024 +47R, USO 2008 +15R, TLT short 2022 +11R,
  USD/JPY short 1985-86 +21R. Turtle risk is extreme: max DD -78% (ETF) / -106% (futures) of capital at 0.5%/trade.
- CAGR TSMOM 5.0-5.5%, Sharpe 0.41: real but modest edge, matching the SG Trend's ~+1.8%/yr 2010-19 (AQR).
- Fund figures (web check): Man AHL 2008 +33.2%, Winton +21.0% (AUM peak $28.5B, not $30B), Mulvaney +108.9%
  (max DD -60.9%), Dunn WMA +51.5%/+60.2% in 2008/2022 (track record from 1984, not 1974), SG Trend +20.9%/+27.4%.
  Turtle 80%/yr was the group average (Faith). No fund is documented making "most of its year" on cocoa.

### Better sleeve criteria, judged by the 30/70 mix with the final wheel (2026-12-13): none beats the base
one_dip.py tail. Top 3, 10 bps, mix reset daily. Columns: mix all | IS <=2023 | OOS 2024+ (CAGR / Sharpe / max dd). Wheel alone 31.31 / 1.83 / -9.56 | 33.20 / 1.91 / -9.11 | 29.66 / 1.76 / -9.56.
| sleeve variant | sleeve alone | mix all | mix IS | mix OOS | mix 2022 |
|---|---|---|---|---|---|
| base: rank DD | 38.85 / 1.41 / -30.52 | **34.30 / 1.94 / -10.21** | 33.74 / 1.92 / -10.19 | 35.77 / 2.00 / -10.21 | 9.0 |
| rank 12-1 momentum | 32.61 / 1.21 / -32.12 | 32.47 / 1.84 / -11.20 | 31.25 / 1.80 / -10.52 | 34.80 / 1.92 / -11.20 | 9.8 |
| rank lowest corr to QQQ | 35.59 / 1.34 / -25.44 | 33.33 / 1.92 / -11.62 | 35.40 / 2.02 / -10.19 | 31.38 / 1.82 / -11.62 | 11.6 |
| rank lowest 20d vol | 28.40 / 1.16 / -29.54 | 31.13 / 1.84 / -11.62 | 31.40 / 1.84 / -10.19 | 31.48 / 1.89 / -11.62 | 11.0 |
| corr to QQQ < 0.6 | 7.53 / 0.48 / -35.20 | 24.22 / 1.66 / -10.17 | 22.55 / 1.58 / -9.16 | 26.99 / 1.79 / -10.17 | 14.3 |
| QQQ > SMA200 gate | 24.38 / 1.12 / -25.85 | 29.86 / 1.89 / -10.23 | 27.88 / 1.92 / -10.23 | 33.20 / 1.91 / -10.21 | 12.3 |
| gate + exit when QQQ < SMA200 | 22.51 / 1.08 / -25.26 | 29.27 / 1.91 / -10.21 | 28.42 / 1.97 / -8.64 | 31.08 / 1.89 / -10.21 | 16.2 |
| exit on red DD alone | 18.26 / 0.80 / -35.84 | 27.93 / 1.65 / -11.72 | 28.11 / 1.72 / -11.72 | 28.38 / 1.61 / -11.33 | 7.5 |
| exit on red DD or RSI < MA | -7.35 / -0.28 / -58.88 | 18.80 / 1.28 / -18.34 | 21.32 / 1.45 / -12.61 | 16.21 / 1.11 / -18.34 | 5.5 |
- Lowest-corr wins IS (2.02) but loses OOS (1.82): not robust. QQQ gate fixes 2022 (+16.2 vs +9.0) but costs 4-5 pts CAGR. Faster exits kill the momentum.
- Conclusion: the base rule is already the best sleeve; the mix's ceiling is ~+3 pts CAGR over the wheel. Criteria aren't the lever. Stay 100% wheel.

### Non-QQQ sleeve next to the final wheel (2026-12-13): lower drawdown, but costs 4-13 pts CAGR
engine/experiments/sleeve_nonqqq.py. Mix reset daily (shortcut). Columns: mix all | IS <=2023 | OOS 2024+ (CAGR / Sharpe / max dd), mix 2022. Wheel alone 31.31 / 1.83 / -9.56, 2022 +26.6.
| sleeve (corr to wheel) | 20% mix | 30% mix |
|---|---|---|
| GLD (0.14) | 27.95 / 1.89 / -8.54 | 26.21 / 1.86 / -8.68 |
| GLD > SMA200 else T-bills (0.11) | 27.50 / 1.91 / -8.51 (OOS 2.05) | 25.56 / 1.90 / -8.33 (IS 1.73, OOS 2.14) |
| DBC > SMA200 else T-bills | 26.87 / 1.91 / -9.62 | 24.62 / 1.91 / -9.67 |
| trend basket GLD/TLT/DBC/UUP/SPY > SMA200 (0.14; alone 6.14 / 1.04 / -6.39) | 26.09 / 1.89 / -7.66 | 23.51 / 1.93 / -7.18 |
| DBMF (0.10) | 25.51 / 1.82 / -11.56 | 22.63 / 1.77 / -12.55 |
| GLD/TLT 50/50 | 25.27 / 1.81 / -8.94 | 22.28 / 1.75 / -9.29 |
| IEF | 23.76 / 1.77 / -9.45 | 20.09 / 1.71 / -10.00 |
| TLT > SMA200 else T-bills (-0.20) | 23.87 / 1.82 / -8.18 | 20.24 / 1.78 / -7.68 |
| TLT | 22.57 / 1.67 / -11.54 | 18.33 / 1.50 / -13.26 |
- Correlation is low as hoped (-0.20..0.14), but the wheel's daily returns already behave well (2022 +26.6), so diversifying barely helps: Sharpe goes from 1.83 to 1.93 at best, drawdown from -9.6 to -7.2 at best, and every sleeve earns far less than the wheel's 31%, so CAGR falls 3-13 pts.
- The top-3 stock sleeve (34.30 / 1.94 / -10.21) has the same Sharpe as the best non-QQQ mix but adds CAGR instead of cutting it.
- Conclusion: no sleeve is worth it. Stay 100% QQQ wheel; the only use is GLD trend 20% if lower drawdown matters more than ~4 pts CAGR.
## Poor man's covered call, v2: trend filter, 2-year LEAPS, bigger sleeve (2026-12-13)
Same PMCC sleeve as above (engine/experiments/pmcc.py v2). Trend = hold the LEAPS only while QQQ closes above its 200d SMA (sell at the bid and buy back the short call when it drops below). 2y = 0.90-delta LEAPS nearest 730 DTE, rolled at 180 days left. CAGR / Sharpe / max DD (2020-22, 2023+), sleeve alone then wheel + 10.7% sleeve; final wheel 31.31 / 1.83 / -9.56:
- trend, 0.80 LEAPS / 0.30 weekly: sleeve 19.82 / 0.61 / -50.23; wheel + sleeve 30.79 / 1.65 / -13.95
- 2y 0.90 roll at 180 / 0.30 weekly: sleeve 29.70 / 0.78 / -62.17; wheel + sleeve 31.54 / 1.69 / -14.91 (34.02, 29.79)
- trend + 2y / 0.30 weekly: sleeve 6.04 / 0.36 / -33.78; wheel + sleeve 30.15 / 1.78 / -9.81
- trend + 2y, no short calls: sleeve 15.14 / 0.59 / -37.69; wheel + sleeve 30.56 / 1.78 / -10.63
- 10.7% QQQ shares: wheel + sleeve 30.60 / 1.74 / -10.65
29% sleeve (enough for ~1x delta), wheel + sleeve:
- PMCC 0.80 / 0.30 weekly: 31.82 / 0.96 / -39.47 (sleeve 33.21 / 0.74 / -73.62)
- trend + 2y: 26.64 / 1.57 / -15.32 (sleeve 5.62 / 0.33 / -51.37)
- QQQ shares: 28.09 / 1.57 / -13.94
Refuted: the best gain is +0.23 pt CAGR (2y LEAPS) for 5 pt more drawdown; the trend filter cuts drawdown but loses more return than it saves (whipsaws sell LEAPS at the bid). The leftover cash stays in cash; final wheel unchanged.

## Leftover cash: IWM wheel, QQQ/SPY put credit spreads, cash yield (2026-12-13)
Final wheel on $208,623 minus a 10.7% sleeve, plus the sleeve (engine/experiments/leftover.py). Spreads: weekly 7-day 0.20-delta put sold, the same-expiry put ~w below bought, contracts = sleeve cash // (width x 100), on the wheel's put days, marked and settled at intrinsic. SPY stands in for XSP (no XSP chains cached). CAGR / Sharpe / max DD (2020-22, 2023+):
- final wheel, cash at T-bills: 31.31 / 1.83 / -9.56 (35.20, 28.53)
- IWM wheel: sleeve 9.21 / 0.86 / -16.99; wheel + sleeve 30.21 / 1.82 / -9.89
- QQQ spread 3%: sleeve -37.94 / 0.49 / -99.42; wheel + 29.36 / 1.36 / -27.10
- QQQ spread 5%: sleeve -37.05 / 0.32 / -99.00; wheel + 29.38 / 1.45 / -23.18
- QQQ spread 10%: sleeve 34.52 / 0.64 / -76.36 (-5.26, 73.28); wheel + 32.08 / 1.63 / -16.34
- SPY spread 3%: sleeve -47.39 / 0.40 / -98.93; wheel + 29.35 / 1.55 / -13.59
- SPY spread 5%: sleeve 7.34 / 0.70 / -96.53; wheel + 29.99 / 1.51 / -21.88
- SPY spread 10%: sleeve 35.92 / 0.86 / -59.33 (14.22, 54.09); wheel + 32.26 / 1.74 / -15.63
- cash at IBKR (T-bills - 0.5%, new wheel arg cash_spread): 31.11 / 1.81 / -9.95
- cash in SGOV (T-bills - 0.09%): 31.28 / 1.82 / -9.63
Refuted: spreads sized to their max loss are ~10-40x levered and blow up the sleeve in 2020-22 (narrow ones lose ~99%); the 10%-wide ones add ~1 pt CAGR for 6-7 pt more drawdown. The IWM wheel earns 9% and drags the total by 1.1 pt. Cash yield: the backtest's full T-bill rate overstates IBKR by ~0.2 pt CAGR; holding the cash in SGOV (T-bills count as put collateral in a margin account) recovers ~0.17 pt of it. Action: keep the leftover as cash, or park all idle cash in SGOV/T-bills; final wheel unchanged.

## Leftover checks: spreads at quote marks, real XSP, box rate, IBKR cash rate (2026-12-13)
engine/experiments/leftover_check.py (FRED SP500 and DFF read from curl'd CSVs in engine/reports: FRED times out from the stack). XSP chains fetched from ThetaData 2020-2026, spot = SP500 / 10. CAGR / Sharpe / max DD (2020-22, 2023+), wheel + 10.7% sleeve; final wheel 31.31 / 1.83 / -9.56:
- QQQ spread 5%: intrinsic 29.38 / 1.45 / -23.18; quote marks 29.55 / 1.30 / -23.39 (sleeve max DD -188.65: worth less than zero at the ask)
- QQQ spread 10%: intrinsic 32.08 / 1.63 / -16.34; quote marks 32.20 / 1.44 / -24.09 (sleeve -196.66)
- SPY spread 5%: intrinsic 29.99 / 1.51 / -21.88; quote 30.13 / 1.47 / -21.48
- SPY spread 10%: intrinsic 32.26 / 1.74 / -15.63; quote 32.35 / 1.63 / -15.76
- XSP spread 5%: intrinsic 29.61 / 1.67 / -15.44 (sleeve -32.35% CAGR); quote 29.61 / 1.65 / -15.44 (sleeve -105.14)
- XSP spread 10%: intrinsic 29.64 / 1.68 / -13.20 (sleeve -22.64% CAGR); quote 29.64 / 1.67 / -12.71
Quote marks show the intrinsic marks hid most of the spreads' intra-week risk (sleeve drawdowns past -100%); real XSP loses money in both widths (wider quotes than SPY). Spreads stay refuted.
Box rate from XSP quotes (K ~ 0.9/1.1 spot, 30-60 DTE, every 5th session, 292 samples): mid mean 5.82% (outliers), median mid - DTB3 +0.40%; at the quoted ask -83% (far-strike XSP quotes are too wide to trade at the touch). DTB3 2.97%, DFF 2.95% on those days; DFF - DTB3 since 2020-03 -0.01%.
Cash yield on the final wheel (IBKR Pro: benchmark - 0.5%, nothing on the first $10,000; new wheel arg cash_free):
- cash at T-bills (backtest): 31.31 / 1.83 / -9.56
- cash at IBKR Pro: 31.07 / 1.81 / -10.03 (the realistic baseline if cash sits idle)
- cash in SGOV: 31.28 / 1.82 / -9.63
- cash in boxes at the median mid: 31.47 / 1.84 / -9.17 (only if box orders fill near mid)
Action: hold the idle cash in SGOV/T-bills (+0.21 pt CAGR vs IBKR's rate); boxes add another ~0.2 pt only with mid fills on liquid SPX boxes.
### 2026-12-13: does implied-volatility skew predict the market? (`experiments/iv_skew`)

Two skew measures vs forward index log returns at 5/21/63 sessions; signal = level and its 252-session percentile
(past only). Spearman IC, OLS t-stat with Newey-West (lag = horizon), quintile means, P(21d drop > 5%).
1. CBOE SKEW index vs SPX price (CBOE CSVs, 1990-2026, n=9289). No directional edge: return IC -0.07..+0.04, best
   |NW t| 1.86 (pct1y, 21d). Top-quintile pct1y 21d fwd +0.17% vs bottom +1.19%, but only in the 2010+ half
   (1990-2009 flat). Crash odds do not rise with SKEW (2010+: top quintile 5.7% vs bottom 9.6%). Consistent in
   both halves: high SKEW precedes LOWER realized vol (IC -0.13..-0.24): tail hedges are bid in calm markets.
   Timing SPX (cash when pct1y > 0.8): CAGR 7.2% / Sharpe 0.51 vs buy-hold 8.5% / 0.54.
2. Chain skew, ThetaData EOD 2020-03..2026-12 (SPY n=1698, QQQ n=1681): IV(25d put) - IV(25d call) at ~30 DTE,
   median 6.0 vol pts for both; also normalized by the 50d put IV.
   - Raw skew: high level -> higher fwd return (SPY 21d IC +0.13 t 2.07, 63d IC +0.21 t 2.18; QQQ 21d t 1.45),
     but it rides the vol level (fwd vol IC +0.40): it is buy-after-a-selloff (2020, 2022), not skew.
   - Normalized skew pct1y, 63d: SPY IC +0.17 t 1.77, QQQ IC +0.21 t 2.17; top quintile +5.4% / +7.1% vs bottom
     +2.4% / +1.8%; again lower fwd vol (IC -0.24..-0.29). Contrarian sign (steep skew -> better returns), ~27
     independent 63d windows, ~48 tests: not significant after multiple testing.
   - Timing (cash when normalized pct1y > 0.8) disagrees across ETFs: QQQ Sharpe 0.79 vs 0.67 buy-hold, SPY 0.64 vs
     0.74. It also contradicts the IC sign above, so it is noise.
Verdict: skew does not predict market direction. It is a volatility signal: raw skew moves with the vol
level, while relative skew (CBOE SKEW, normalized) is high before calm periods. Not added to the wheel or flagship.

### 2026-12-13: hold the sector ETFs instead of the small-cap pick (`ETF_ONLY=1 backend/accel_window_study.py`)

Same 142 sleeves, top-10 by each signal, equal-weight ETFs, monthly, 125 months (SPY 282%, Sharpe 0.94, DD -24%).
Total / Sharpe / DD / turnover per month: accel_3mo 78% / 0.42 / -25% / 63%; blend 2/3/4 147% / 0.62 / -25%;
MACD histogram 153% / 0.58 / -32%; curvature 113% / 0.56 / -22%; risk-adjusted accel 111% / 0.61 / -20%;
accel_1mo 164% / 0.63; 12-1 momentum slope (from month 15) 239% / 0.74 / -24%, the best and still below SPY.
Every ETF-only variant loses to SPY. The sector-acceleration signal has no edge on its own; the flagship's edge comes
from the stock pick (cheap small-cap P/B + A/D weighting), not from the sector rotation. Not tested: GICS-only
sleeves (theme ETFs like cannabis and solar may drag), and the pick without the sector filter.

### DD score on sector ETFs as a sleeve (2026-12-13): refuted, no better than equal weight
engine/experiments/sleeve_sectors.py. 11 SPDR sectors, 10 bps a side, mix with the final wheel reset daily. Wheel alone 31.31 / 1.83 / -9.56.
| sector sleeve | alone | corr to wheel | 20% mix | 30% mix |
|---|---|---|---|---|
| DD/RSI entry, top 3, parked exit | 11.24 / 0.68 / -24.09 | 0.54 | 27.30 / 1.72 / -11.15 | 25.28 / 1.63 / -12.11 |
| same, no XLK/XLC/XLY | 6.35 / 0.45 / -21.74 | 0.40 | 26.20 / 1.72 / -9.62 | 23.67 / 1.62 / -10.67 |
| top 3 green DD, weekly | 9.82 / 0.58 / -25.19 | 0.59 | 26.97 / 1.66 / -11.00 | 24.81 / 1.54 / -11.89 |
| top 3 green DD, weekly, no XLK/XLC/XLY | 1.72 / 0.19 / -28.40 | 0.43 | 25.08 / 1.64 / -10.61 | 22.02 / 1.51 / -11.45 |
| top 1 green DD, weekly | 5.99 / 0.36 / -30.51 | 0.52 | 26.24 / 1.58 / -12.95 | 23.70 / 1.42 / -14.63 |
| equal-weight 11 sectors (control) | 10.93 / 0.65 / -32.04 | 0.59 | 27.21 / 1.68 / -11.47 | 25.16 / 1.58 / -14.25 |
- DD picks no better sectors than holding all 11 (best 11.2% vs 10.9%); dropping the tech-like sectors makes it worse. Sectors still correlate 0.4-0.6 with the wheel (more than gold/bonds) and earn ~10%, so every mix lowers CAGR and Sharpe.
- DD works on top-10 megacaps (big dispersion) but not on sectors (diversified baskets, little dispersion). Stay 100% wheel.
- Most oversold sector that just went green (DD crossed up through 0 in the last 5 sessions; rank by depth below the 52w high or lowest 20d RSI; parked exit or exit on red DD; top 1 / top 3). 8 variants, sleeve_sectors.py:
  - best sleeves: deepest, top 1, exit on red DD 18.67 / 0.79 / -37.22 (2022 -36.4); lowest 20d RSI, top 1, parked exit 16.54 / 0.79 / -26.23; lowest 20d RSI, top 3, parked exit 15.16 / 0.85 / -25.67 (the steadiest, beats equal weight 10.93 / 0.65).
  - best mixes: 20% deepest top 1 red-DD exit 29.16 / 1.68 / -11.72; 20% lowest-RSI top 3 parked 28.19 / 1.75 / -10.98. All below the wheel alone (31.31 / 1.83 / -9.56). Deepest top 1 parked exit was the worst (-0.88 / 0.08 / -52.08).
  - Oversold + just green adds ~4-5 pts over equal-weight sectors, but sectors still earn half the wheel and correlate ~0.5 with it. Refuted as a sleeve.

### Sector signal -> cheapest P/B stock inside the ETF (2026-12-13): best sector sleeve yet, still only ties the wheel
engine/experiments/sleeve_sector_value.py (needs engine/.cache/nport_rosters.json = .data/nport_rosters.json copied in). When a sector slot opens, buy the lowest P/B stock(s) in that ETF's latest N-PORT roster (quarter end + 60 days), P/B = Candle close x shares / total_equity as of avail_date, equity > 0. Held until the sector exit. 634 roster tickers, 553 with P/B. Candle closes = no dividends (understates value names). 10 bps, 20% mix reset daily.
| sector rule -> what the slot buys | sleeve alone | corr | 20% mix (all / IS / OOS Sharpe) | 2022 sleeve |
|---|---|---|---|---|
| wheel alone | | | 31.31 / 1.83 / -9.56 (1.91 / 1.76) | |
| lowest 20d RSI, top 3, parked -> ETF | 15.16 / 0.85 / -25.67 | 0.54 | 28.19 / 1.75 / -10.98 | -9.1 |
| lowest 20d RSI, top 3, parked -> cheapest P/B stock | **26.61 / 1.01 / -28.83** | 0.34 | **31.08 / 1.86 / -10.56 (1.79 / 2.00)** | -4.0 |
| lowest 20d RSI, top 3, parked -> 3 cheapest P/B | 23.92 / 1.02 / -25.94 | 0.38 | 30.35 / 1.85 / -10.07 (1.86 / 1.88) | +4.9 |
| DD/RSI entry, top 3 -> cheapest P/B stock | 9.90 / 0.46 / -59.23 | 0.31 | 27.57 / 1.66 / -12.81 | -21.9 |
| DD/RSI entry, top 3 -> 3 cheapest P/B | 18.34 / 0.80 / -40.21 | 0.35 | 29.22 / 1.79 / -12.02 | -7.8 |
| deepest, top 1, red-DD exit -> 3 cheapest P/B | 26.85 / 0.85 / -63.77 | 0.37 | 31.53 / 1.75 / -13.73 | -22.6 |
| deepest, top 1, red-DD exit -> cheapest P/B | 10.09 / 0.44 / -81.97 | 0.34 | 28.60 / 1.51 / -23.10 | -17.9 |
- With the lowest-RSI sector rule, cheap stocks beat the ETF by 9-11 pts and cut correlation to the wheel (0.54 -> 0.34). With the other sector rules it is mixed: one cheapest stock per slot loses to the ETF (9.90 vs 11.24, 10.09 vs 18.67) with -59..-82% dd; the deepest top-1 rule hits -64..-82% (SKYD in the XLC roster looks like a bad ISIN map).
- Best mix 31.08 / 1.86 / -10.56 = same CAGR as the wheel, Sharpe +0.03 (OOS +0.24). Below the top-3 megacap sleeve mix (34.30 / 1.94 / -10.21). Picked after seeing 6 stock variants: selection bias. Not adopted; candidate if revisited (paper trade first).
## Limit-order fills and the CAD view (2026-12-13)
engine/experiments/wheel_fill.py; new wheel arg `fill` = share of the bid-ask spread won when selling and on roll buy-backs (the roll trigger still compares against the real bid). CAGR / Sharpe / max DD (2020-22, 2023+):
- fill 0% (backtest: sell at bid, buy at ask): 31.31 / 1.83 / -9.56 (35.20, 28.53)
- fill 10%: 31.34 / 1.83 / -9.49; 25%: 31.37 / 1.83 / -9.43; 50% (mid): 31.47 / 1.84 / -9.18
- fill 0% in CAD (x DEXCAUS): 32.53 / 1.83 / -10.93 (35.90, 29.79); QQQ buy-hold USD 17.40 / 0.76 / -35.62
QQQ weekly spreads are a few cents wide, so mid fills are worth only +0.16 pt CAGR: the wheel's edge does not hinge on fills. The CAD-funded account gained ~1.2 pt CAGR from USD strength over 2020-26 at ~1.4 pt more drawdown; FX is an unhedged bet either way. Final wheel unchanged; use limit orders at mid then step toward the bid.
Auditor resignations as shorts, round 2 (2026-12-13). Bug fixed: tickers EDGAR now lists but with no bars near the
filing (symbol reused years later, e.g. NUTX filed 2018 traded 2022) opened trades years late; now dropped (first bar
must be within 7 days). 612 resignations with clean prices (was 829); the earlier round's numbers are void.
126-session short vs SPY: entry >= $5 mean +10.0%, median +12.2%, win 69%, t 4.4 (n 341); under $5 median +21.2% but
mean -1.2%. SPAC/reverse-merger flag (EDGAR SIC 6770 or a company name change within a year of the filing): $5+ no-deal
mean +6.2%, median +8.8%, win 66%, t 2.4 (n 221); $5+ deal mean +16.9%, median +16.7%, win 75%, t 3.9 (n 120). The
edge is mostly in the deals (de-SPACs and reverse mergers sinking after the merger), not in the auditor warning.
Book (228 trades, $5+ no deal, 2% of equity each at entry, long SPY same notional, 126 sessions, gross short mean 22%):
fee 0%: CAGR +5.7%, vol 6.1%, Sharpe 0.95, max DD -26.4% (2015-22 +3.4% / Sharpe 1.01 / DD -5.3%; 2023+ +9.4% / 1.07 /
-26.4%). Fee 5%/yr: +4.6% / 0.77 / -30.1%. Fee 20%/yr: +1.3% / 0.23 / -40.8%. No interest on cash, no recalls.
Verdict: small, real-looking edge that borrow cost eats; only worth it at general-collateral borrow (< ~5%).

De-SPAC / reverse-merger shorts (auditor_scan.py shells, 2026-12-13). Events: first 8-K Item 5.06 (change in shell
company status) per company from EDGAR full-text search, 2015..2026-12; 616 with a ticker, 354 with clean prices (262
have no bars at the filing: ticker changed or reused later). Bad-data guard changed for both studies: a >100% day now
drops a name only within 3 days of a split (adj_close missed it); real squeezes stay (the old rule dropped them and
flattered the short). 126-session short vs SPY, entry >= $5 (n 254): mean +37.4%, median +45.6%, win 82%, t 12.7;
63 sessions +19.0% / +21.7%; 5 and 21 sessions ~0 to +3% mean (the drift starts after the first month).
De-SPAC (n 90) +40.4% mean / 83% win; reverse merger (n 164) +35.7% / 82%. Under $5: median +68.7% but mean +5.3%.
Positive mean every year from 2017 (2020 +24%, 2021 +36%, 2022 +47%, 2023 +60%, 2024 +29%, 2025 +63%, n 5-100).
Book (257 trades, 2% each at entry, SPY hedge, 126 sessions, gross short mean 21%, max 129%): fee 0% CAGR +29.5%,
vol 21%, Sharpe 1.33, max DD -38.1% (2015-22 +19.9% / 0.85 / -38.1%; 2023+ +45.6% / 3.00 / -11.9%); fee 20%/yr
+25.1% / 1.16; 50%/yr +18.4% / 0.89; 100%/yr +7.4% / 0.43. 63-session hold: +13.2% / 0.76 (126 is better).
Worst: QTTB (Q32 Bio) -179%, LPRO -100%, AHCO -94%. Auditor study rerun with the new guard: $5+ no deal 126d mean
+6.6% / median +9.5% (n 247); book +11.8% / Sharpe 1.42 at 0% fee, +7.3% / 0.86 at 20%.
Caveats: borrow on fresh de-SPACs is often 30-100%+/yr and hard to locate in the first weeks (low float after
redemptions); no recalls or squeezes beyond what closes show; 262 events without bars are unknown.

Borrow fees for de-SPAC / reverse-merger shorts (auditor_scan.py borrow, IBKR public short-stock file, snapshot
2026-12-12; no fee history, so names at different ages since closing stand in for the hold). 36 shell exits in the last
365 days: only 19 are in IBKR's file at all (the rest: not shortable there, or the EDGAR ticker is not the trading
symbol). Of the 19: fee <= 5%/yr 4, 5-20% 7, 20-50% 5, > 50% 3 (CYAB 463%, XLAB 168%, AGXI 655%). Median fee by age:
< 1 month 13.7%, 1-3 months 22.4%, 3-6 months 13.6%, 6-12 months 15.2% (no decay visible, n 3-9 per bucket). Mean fee
skipping > 50% names: 16.2%. Book at 20%/yr fee: CAGR +25.1%, Sharpe 1.16 (previous entry), so fees alone do not kill
it if > 50% names are skipped; availability does: about half the names cannot be shorted at IBKR, and some list only
1,000-10,000 shares. Next: check the backtest on only names that are shortable (needs fee history: Ortex / S3 / IBKR
daily snapshots collected from now on).

Selling LEAPS puts on top-10 dips (`experiments/leaps_dip`, 2020-01..2026-12, ThetaData EOD put chains up to 800 DTE
fetched per entry day + the chosen contract's daily history; splits mapped to the OCC-adjusted contract). Names in the
point-in-time top 10 by market cap (top10_pit.json) whose adj close is >= dd below its 252-session high: sell the put
nearest 365 DTE at the next session's bid, strike by delta; hold to expiry (intrinsic on the raw close) or buy back at
the ask at 50% of credit (tp0.5). One put per name; N equal cash-secured slots; marked daily at the ask; T-bills on cash.
| variant (slots 10)        | CAGR | vol  | Sharpe | max DD | trades | win |
| dd20% 0.50d hold          | 8.6% | 8.2% | 1.04   | -11.9% | 47     | 77% |
| dd30% 0.50d hold          | 6.5% | 6.1% | 1.06   | -12.3% | 31     | 77% |
| dd20% 0.30d hold          | 5.9% | 6.8% | 0.88   | -11.8% | 46     | 85% |
| dd10% 0.50d hold          | 8.5% | 11.2%| 0.79   | -14.7% | 67     | 75% |
| dd20% shares, 1y hold     | ~16-18% | 30% | 0.70 | -50%   | 64     |     |
| QQQ buy-hold              | 17.0%| 25.2%| 0.75   | -35.6% |        |     |
With 5 slots CAGR rises to 8-10% but max DD to -24..-29% (slots full most days: ~6 names open on average, 3% of days
none). Credit ~19% of strike at 0.50d, ~11% at 0.30d; mean P&L ~8% of strike per year at 0.50d. Losers are the 2022
second legs down: META 2022-01 (-41% of strike), BABA 2021-01 (-38%), TSLA 2021-12 (-33%), AMZN 2022-01. The 50%
take-profit adds trades but no edge (lower or equal Sharpe in 5 of 6 cells). Verdict: a low-vol income sleeve (Sharpe
~1, DD ~-12%) that gives up half of QQQ's and the dip-buy's CAGR; it does not beat the QQQ wheel (9.1% / 0.77 / -13%)
on CAGR. Caveats: one path, 31-67 trades; cash-secured only (no margin); next-day bid/ask fills, no commissions; trade
list in engine/.cache/leaps_dip_trades.csv.

2026-12-13, auditor_scan.py, ticker resolver + puts + paper ledger. EDGAR's ticker list is current-only, so many de-SPACs
(old SPAC symbol) and delisted names got the wrong ticker or none. Each event now takes the Polygon ticker the CIK
traded under after the filing (active or delisted, common stock only). Shells study rerun:
- $5+ shell exits with prices: 254 -> 335. 126 sessions: excess vs SPY mean +40.5%, median +47.5%, win 84%, t 17.3.
  de-SPAC n 132 +41.3%, reverse merger n 203 +40.0%. The recovered names are the delisted ones that went to zero.
- Book (345 trades, 2% each, SPY hedge): fee 0% CAGR +45.1% Sharpe 1.79 max DD -33.0%; 5% +43.6% / 1.74;
  20% +39.1% / 1.58 / -33.5%; 2023+ at 20% +47.9% / 2.98. Gross short mean 25%, max 166%.
- Borrow (IBKR, today): 35 of 39 recent closings listed (was 19 of 36 with the stale tickers); median fee 15%,
  9 over 50%; median 200k shares available, 5 names <= 10k.
Puts instead of the short (puts mode, ThetaData EOD): buy the ATM put closest to 180 DTE (>= 60) at the ask on the first
session with quotes within 30 days of the closing, hold to expiry at intrinsic. 160 of 346 $5+ events had a put that
expired (options list late or never). Put mean +11%, median +10%, win 56%, t 1.6, while the short over the same windows
earned +33% / median +42%. Median ask 3.80 on a 10.62 spot (36% of spot for ~156 days) and a 21% spread: the market
already prices the decline into the puts. By year: 2020 -38%, 2021 +21%, 2022 +4%, few since. Puts are not a better
route; they only cap the squeeze risk.
Forward test: `paper` mode + Celery shell-paper-daily (weekdays 22:50 UTC) appends new Item 5.06 closings with that
day's IBKR fee and shares available, plus daily fee marks for open names, to engine/.cache/paper/shell_shorts.jsonl;
a paper short opens at the next open only with IBKR shares and a $5+ price, held 126 sessions against SPY at the mean
of its fee marks.

Buying LEAPS calls on top-10 dips (`experiments/leaps_buy`, 2020-01..2026-12; same signal, universe and data path as
leaps_dip, calls instead). Buy the call nearest 365 DTE at the next session's ask, strike by delta; sell at the bid at
60 DTE (or at +100%, tp1.0); a name still in its drawdown re-buys the next session (a roll). Sized to lev x the slot in
share exposure (premium capped at the slot), rest in T-bills; marked at the bid. Shares = same entry/exit days.
| variant                         | CAGR  | vol   | Sharpe | max DD | trades | win |
| dd30% 0.50d slots10 lev1        | 11.7% | 9.5%  | 1.21   | -12.2% | 33     |     |
| dd30% 0.50d slots5 lev1         | 17.5% | 15.8% | 1.10   | -21.7% |        |     |
| dd30% 0.50d slots10 lev2        | 19.5% | 17.3% | 1.11   | -24.8% |        |     |
| dd30% 0.80d slots10 lev2        | 23.7% | 23.4% | 1.02   | -44.2% | 33     | 73% |
| dd30% shares slots5 / slots10   | 22.1% / 15.6% | 26.1% / 15.0% | 0.90 / 1.04 | -51% / -29% | | |
| dd20% 0.50d slots5 lev1         | 14.7% | 16.4% | 0.92   | -20.2% | 52     | 58% |
| dd20% shares slots5 / slots10   | 16.0% / 14.3% | 28.7% / 20.9% | 0.66 / 0.75 | -52% / -33% | | |
| dd10% 0.80d slots5 lev1         | 15.6% | 24.8% | 0.71   | -40.4% | 85     | 58% |
| QQQ buy-hold                    | 17.0% | 25.2% | 0.75   | -35.6% |        |     |
Calls at 1x share exposure keep most of the dip-buy's return with about half its drawdown (the premium is the most a
trade can lose); at 0.50d they beat shares on Sharpe in every dd cell. 2x exposure at 0.50d with dd30% beat QQQ on CAGR
(19.5%) and Sharpe (1.11 vs 0.75) with a -25% max DD. Deeper ITM (0.8d) behaves like shares: more CAGR, more DD.
Take-profit at +100% cuts CAGR in most cells (winners are the 2020 and 2023-25 rebounds, +3x to +6x). Losers are the
2022 second legs (META, TSLA, NVDA, BABA, AMZN, TSM calls bought early 2022 all went to ~0). Caveats: dd30% has 33
trades, 2020 Covid and 2023 rebounds carry the mean; fractional contracts; no commissions; one path.
Trades: engine/.cache/leaps_buy_trades.csv.

Buying LEAPS calls on deep dips, point-in-time top-20 market cap (`experiments/leaps_buy 20 0.4,0.5,0.6,0.7`,
2020-01..2026-12; universe from `experiments/top_pit.py 20`, same rules as the top-10 run, tp dropped). 0.50 delta:
dd40% 21 trades: slots5 14.7% / Sharpe 1.03 / DD -17%, slots10 lev2 15.9% / 1.04 / -16% (shares same days slots5
16.6% / 0.80 / -40%). dd50% 12 trades: slots5 10.9% / 1.03 / -12% (shares 13.5% / 0.87 / -31%). dd60% 3 trades
(META, NVDA, TSLA Sep-Dec 2022, all ~7-8x): 10.3% / 1.31 / -6%. dd70% 2 trades (META, TSLA 2022): 8.5% / 1.31 / -8%.
Higher delta (0.7/0.8) adds ~1pt CAGR at more DD. QQQ 17.0% / 0.75 / -36%. Verdict: deeper dips raise win rate but
trades get too rare to deploy capital (60-70% = the 2022 bottom only, n=2-3, not a strategy); dd30% top-10 (19.5% /
1.11 at lev2) stays best. Trades: engine/.cache/leaps_buy_trades_top20.csv.

LEAPS calls sized by premium: 30% of equity per call, one per stock, max 3 open (`leaps_buy`, `prem30%` rows; same
trades as above). 0.50 delta: top-10 dd30% 80.6% CAGR / Sharpe 1.09 / DD -93%; top-20 dd40% 55.3% / 0.92 / -86%,
dd50% 34.0% / 0.76 / -84%, dd60% 37.0% / 0.97 / -52% (3 trades), dd70% 31.0% / 1.11 / -23% (2 trades); top-10 dd10%
13.8% / -99%, dd20% DD ~-90%. Verdict: returns scale with premium but the 2022 calls going to ~0 cost 85-93% of
equity; not investable at 30%. CAGR is path luck from a few 2023 rebounds.

LEAPS calls grid (`leaps_buy`, args: top_n, dd list incl. "0.3+0.45" split buy, target DTE). 10 slots, 2x share
exposure, 2020-01..2026-12. Top-10 dd30%, 1y: strike 1.2x spot 20.2% / Sharpe 1.14 / DD -23%, 1.1x 21.6% / 1.15 /
-26%, ATM 22.7% / 1.13 / -31%, 0.9x 23.3% / 1.09 / -36%, 0.8x 23.8% / 1.05 / -42%, 0.50 delta 19.5% / 1.11 / -25%.
2y calls: +2-3pt CAGR, Sharpe ~1.0, DD similar (ATM 25.0% / 1.00 / -35%); the early-2022 buys that went to ~-99% on 1y
survived on 2y (META +74%, NVDA +416%, AMZN +61%; TSM -74%), per-trade avg +215% vs +163%. Close at +50%: CAGR
roughly halves everywhere (dd30% ATM 10.6%), win ~80% but avg trade +30%; does not save the 2022 losers. Split buy
(half at dd30%, half at dd45%): worse (ATM 13.1% / 1.01 / -23%); dd45% alone 7 trades, 29% win (those names kept
falling). Low vol (20d realized vol <= 1y median): same day as the dip halves trades and cuts CAGR to 8-10%;
dip in the last 60 sessions + low vol now: slightly worse on 1y (ATM 17.4%), top-20 dd40% 2y ATM 26.2% / 1.06 / -32%
on 14 trades (vs 17.7% without; small n). Also fixed: same-day entries were sized off cash already spent that day.
Verdict: 1y or 2y ~ATM-to-1.2x calls on top-10 dd30% stay best (~20-25% CAGR, Sharpe ~1.0-1.15, DD -23 to -35%);
take-profit and scale-in hurt. Trades: engine/.cache/leaps_buy_trades_top{10,20}[_730d].csv.

LEAPS calls, US-only universe without NVDA (`top_pit.py` now drops BABA, TSM, ASML, SKHY as non-US, NVDA by choice as
the outlier, HEXO bad share count; next US name fills the slot). 10 slots, 2x share exposure, hold to 60 DTE.
Top-10 dd30%: 1y ATM 18.1% / Sharpe 1.03 / DD -27% (27 trades, 82% win), 0.50d 14.5% / 0.99 / -24%; 2y ATM 23.0% /
1.00 / -30%, 1.2x 20.4% / 0.90 / -26%. Top-20 dd40% 1y ATM 16.3% / 1.12 / -12% (16 trades), dd50% 12.4% / 1.14 / -12%
(8), dd60-70% 2 trades each. QQQ 17.0% / 0.75 / -36%. Verdict: without NVDA and the ADRs, 1y CAGR drops ~4-5pt;
2y ATM on top-10 dd30% holds up (23.0%) and is the best setup; Sharpe ~1.0 vs QQQ 0.75 at lower DD.

### 2026-12-13: dip LEAPS on a QQQ base, covered calls on top, multi-leg structures (`experiments/leaps_buy`, `leaps_pmcc`, `leaps_combo`)
US-only top-10 (no NVDA), signal 30% below the 252-day high, ATM calls, 10 slots, 2020-01..2026-12. CAGR / Sharpe / maxDD.
QQQ 17.0 / 0.75 / -36.
**QQQ base** (idle cash in QQQ instead of T-bills, calls paid from it; `park` in portfolio_long): 1y calls, 2x share
exposure 24.7 / 0.84 / -45; 5% of equity premium per call 30.0 / 0.90 / -51; 10% 40.4 / 0.93 / -64. 2y calls: 27.7 /
0.84 / -52; 5% 29.3 / 0.89 / -49; 10% 39.8 / 0.95 / -61 (tp50: ~33 / 0.95 / -54). 2y 10% by year: 2020 +134, 2021 +57,
2022 -56, 2023 +154, 2024 +70, 2025 +51, 2026 -2 (QQQ +45/+27/-33/+54/+25/+20/+4); peak 2022-01 to trough 2023-01,
back 2023-11. Starts at the 2020 crash (META +331% first trade), so the CAGR flatters; ~22 trades in two crashes.
**Covered calls on the LEAPS** (0.25-delta ~35 DTE, sold from the first session within `rec` of the 252-day high, held
to expiry or bought back at the LEAPS exit), T-bills, 2x: 1y none 18.1 / 1.03 / -27; rec0 17.9 / 1.06 / -25; rec5%
18.4 / 1.11 / -25; rec10% 18.5 / 1.15 / -24; from day 1 (plain PMCC) 16.4 / 1.17 / -18. 2y none 23.0 / 0.99 / -30, rec0
23.5 / 1.06 / -30, day 1 20.1 / 1.05 / -26. On the QQQ base every variant 25-28 CAGR, -44..-53 DD. Calls smooth, don't add.
**Multi-leg** (one expiry, out at 60 DTE, no margin model), lev1 / lev2 / lev2+QQQ:
1y call 11.0/1.14/-14, 18.1/1.03/-27, 26.3/0.85/-47; synthetic (+C ATM -P ATM) 14.5/1.08/-23, 24.1/0.97/-44,
32.2/0.83/-65; synthetic -C1.2 7.9/1.12/-14, 12.2/0.89/-28, 24.9/0.77/-58; risk reversal (+C1.1 -P0.9) 13.0/1.06/-20,
21.4/0.95/-37, 30.3/0.83/-59; collar (shares +P0.9 -C1.1) 2.9/1.06/-9, 3.0, 10.2/0.59/-32.
2y call 13.9/1.05/-17, 23.0/0.99/-30, 27.7/0.84/-52; synthetic 18.3/1.12/-24, 30.6/1.06/-43, 37.5/0.90/-65; synthetic
-C1.2 8.6/0.73/-17, 13.8/0.63/-32, 28.3/0.81/-54; risk reversal 16.9/1.07/-21, 28.0/1.01/-39, 35.1/0.88/-62; collar
2.2/0.67/-10, 7.6/0.49/-29.
Verdict: the 2y synthetic long is the strongest unlevered-by-QQQ line (30.6 / 1.06 / -43 at 2x) but needs short-put
margin; the short call caps the rebound and costs the most; the collar is useless on a dip signal. Best with long calls
only: QQQ base + 5-10% premium per call (30-40 CAGR, -50..-64 DD); best risk-adjusted: 1y calls + covered calls from
within 10% of the high (18.5 / 1.15 / -24).

### 2026-12-13: LEAPS structures without the 2020 crash, and short-put margin (`experiments/leaps_combo`)
Same setups started 2021-01 (no March-2020 buys). QQQ 2021+: 13.1 / 0.65 / -36. 2y, CAGR / maxDD from 2021, then peak
Reg-T naked-put margin (20% of spot - OTM + put, min 10% of strike) / equity over the full run: call lev2 13.0 / -22;
call lev2 +QQQ 19.0 / -47; synthetic lev2 17.7 / -35, margin 0.81; synthetic lev2 +QQQ 24.5 / -62, margin 1.04 (margin
call); risk reversal lev2 15.3 / -30, margin 0.64; collar 4.1 / -2. QQQ base + premium per call, 2021+: 1y 5% 22.4 /
0.76 / -51, 10% 29.3 / 0.78 / -64; 2y 5% 19.6 / 0.72 / -46, 10% 25.4 / 0.75 / -57. Verdict: without 2020 every CAGR
drops 5-15pt; the edge over QQQ shrinks to Sharpe ~0.75 vs 0.65 for the QQQ-base rows. Synthetic lev2 on T-bills
(17.7 / -35, margin peak 81% of equity) is the cleanest outperformer; +QQQ with short puts breaches margin.

### 2026-12-14: switch the best wheel between QQQ and SPY by regime (`experiments/wheel_switch.py`)
Both wheels (wheel_ideas baseline) run in full; each day takes one curve's return by yesterday's signal, no switching
cost (upper bound). CAGR / Sharpe / maxDD / % days in QQQ / switches, 2020-03..2026-12:
QQQ always 28.46 / 1.54 / -13.59; SPY always 8.37 / 0.95 / -11.18; 63d QQQ-vs-SPY momentum 15.93 / 1.17 / -16.17 (57%,
105); 126d momentum 16.39 / 1.21 / -12.82 (57%, 67); QQQ above EMA200 16.69 / 1.21 / -12.14 (69%, 43); QQQ drawdown
< 10% 18.11 / 1.26 / -13.84 (72%, 59); QQQ 20d vol <= 1.4x SPY's 26.90 / 1.63 / -16.25 (57%, 113).
Verdict: refuted. Every switch rule loses CAGR; the trend/drawdown rules lose ~10-12pt because the QQQ wheel earns most
when QQQ is weak (assigned near lows, rides the rebound), exactly when they move to SPY. The vol rule's Sharpe 1.63 comes
with -1.6 CAGR, a deeper DD and 113 switches that would cost more than the gain. Stay 100% QQQ.

### 2026-12-13: six ways to find mispriced options (`experiments/mispricing`)
ThetaData EOD closing bid/ask 2020-01 to 2026-12; sell at bid, buy at ask (mid shown too); % of spot per trade;
t = mean/std x sqrt(n / overlap). Delta hedges use BS delta at entry IV, daily, no stock costs.
1. **Volatility risk premium** (SPY/QQQ/IWM, ~30 DTE, one trade at a time to expiry, n 86-88): short ATM straddle
   +0.19 / +0.60 / +0.25 (t 0.6-1.6); daily delta-hedged +0.05 / -0.02 / +0.30 (IWM t 2.0); short 25d put +0.41 /
   +0.57 / +0.30 (t 2.1 / 3.0 / 1.2, win 82-89%, worst -9..-12). Once delta-hedged, SPY/QQQ carry no premium: what the
   short put earns is market beta, which the QQQ wheel already takes.
2. **Earnings straddle** (52 names, close before the report to the close of the report session, n 1365): move =
   0.82x straddle; sell +0.32 at mid but the 0.52 round-trip spread makes it -0.14 (t -1.5); buy -0.79. Positive at the
   bid only in 2020 (+0.14) and 2025 (+0.22). Per name in-sample best sells MU/AMAT/NVDA/AAPL/DIS +0.8..+1.0 and worst
   META -1.8 / LLY / UNH / PLTR / ORCL, but none of it persists: trailing 4-8-report mean vs next rank IC -0.02; past
   top quartile +0.03 at the bid (t 0.1). No trade.
3. **Term structure** (short ~30d / long ~58d ATM calendar, daily, 10 sessions, SPY/QQQ/IWM/GLD, n 5137): +0.04 at mid,
   -0.21 after spreads (t -9); inverted (front/back IV > 1) no better (-0.24, > 1.1 -0.27 n 53). Sector SPDRs dropped:
   back-month closing quotes unusable (0% wins). No edge.
4. **Skew** (delta-hedged short 25d put + long 25d call, ~30 DTE to expiry, skew = (put25 IV - call25 IV) / ATM IV,
   percentile vs own past 252 sessions): index ETFs all -0.06 (t -1.2); by tercile -0.18 / -0.08 / +0.09 (t 0.8),
   pct > 0.9 +0.13 (t 0.5, n 487). Monotonic but not significant. Mega 7 negative in every bucket (-0.31 all, t -4.6).
5. **Box spreads / put-call parity** (every box within +-5% of the forward, 20-60 DTE, every 5th session): XSP
   (European) 3.2M boxes, 0 arbitrage after the closing spread; mid box rate = T-bill + 30 bp (cost of borrowing via a
   short box). SPY "arbitrage" in 7.6% of boxes is American early-exercise/dividend value, not free money.
6. **Macro events** (straddle across CPI / Fed decision, SPY/QQQ/IWM, nearest expiry <= 10 DTE): move = 0.79-0.97x
   straddle, same as other days; sell at bid -0.07..+0.08 (all |t| < 0.7). Event days are priced like other days.
Verdict: no new mispricing survives the spread. The only premium left is the short-put/beta one, which the wheel
already collects. Leads worth more data, none tradable yet: index skew at the top tercile, IWM hedged VRP.

### 2026-12-14: intraday option mispricing on 5-minute quotes (`experiments/intraday`)

The six tests above used closing prices only. This one uses ThetaData 5-minute NBBO (`chain_5m`, 09:35-15:55) for
SPY, QQQ, XSP, AAPL and NVDA. Expiry nearest 30 DTE (picked at the prior close), every 15th session from 2021
(~100 sessions per ticker, 2 failed fetches). Underlying = parity forward. Buy at ask, sell at bid. t clustered by session.

1. **Box arbitrage, at every mark** (+-5% strikes; long box for American names, both sides for XSP): 24M boxes, **0 arbs**
   after the spread. The intraday picture matches the close.
2. **Smile outliers** (an OTM option whose ask IV is under, or bid IV over, the line through its neighbours' mid IVs;
   delta-hedged; exit at the opposite side after 5 min, 30 min or at 15:55). Signals fire often (SPY ~280/session),
   but the edge at entry is always smaller than the spread: SPY buy edge $0.60 vs spread $1.46, XSP $4.5 vs $9.0.
   Every row loses: SPY buy -$1.1 (+5m) to -$2.2 (close) per contract, sell -$0.8; QQQ -$0.7 to -$4.3;
   XSP -$2.5 to -$14; AAPL -$1.9 to -$3.1; NVDA -$4 to -$26. t from -1.3 to -13. The "outlier" is the quote
   sitting on the far side of a wide spread, and it doesn't mean-revert fast enough to pay for crossing it.
3. **IV spike fade** (ATM straddle after the 30-min ATM IV change reaches its pooled top/bottom decile, first trigger
   10:05-15:00, delta-hedged, out at 15:55; deciles in-sample, which flatters it). IV does revert a little after
   spikes (SPY +0.15 IV pts, XSP +0.41), but P&L at mid is ~0 (SPY +0.004% of spot) and negative at bid/ask:
   SPY -0.034% (t -1.6), QQQ -0.042%, XSP -0.11%, AAPL -0.18%, NVDA -0.24%. Selling at 10:05 every day does no
   better (SPY -0.037%). Buying after IV drops: also negative.

Verdict: no intraday mispricing survives the bid/ask either. Mid-price edges exist but are smaller than the spread
at every horizon tested. Same conclusion as with closing prices: don't build an option-mispricing strategy.

## 2026-12-14 — Verify deployed flagship (tl_support, max_dil 0.30, RSI>70 skip): sector step, walk-forward, cost/capacity

`VERIFY_FLAGSHIP=1` and `COST_LAB=flagship` in backend/survivorship_smallcap_study.py. 122 months; flagship gross +17,538%, Sharpe 1.63, DD -26%.

**Sector step (the accel ranking is where the edge comes from):**
| Sectors | Total | Sharpe | DD |
|---|---|---|---|
| top-10 by accel (flagship) | 17,538% | 1.63 | -26% |
| all sectors, one pick each | 465% | 0.85 | -30% |
| bottom-10 by accel | 192% | 0.46 | -54% |
| random 10 sectors, 30 draws | median 218% | median 0.46 (p10 0.23, p90 0.83) | — |
The flagship beats 100% of the random draws. The stock pick alone, without accel, is roughly SPY-like. Together with the 2026-12-13 ETF-only result, the edge is the stock pick *inside* the accelerating sectors.

**Walk-forward (36-point grid: rsi_band × max_dil × conv, tuned on data ≤2020):**
- In-sample best: rsi (0,70), max_dil None, conv 4 (Sh 1.73). Top in-sample configs all use conv 4 and RSI skip 70.
- Out-of-sample 2021+ (69 months): IS-best 1,089%, Sh 1.40, DD -22%. Deployed flagship 1,416%, Sh 1.57. Plain (no filters, conv 1) 485%, Sh 1.06.
- The out-of-sample result holds up: the pre-2021 choice nearly matches the deployed one, which lowers the risk that the deployed config was over-fit to the full period.

**Cost + capacity (COST_LAB model: half-spread by $vol + square-root impact, σd 3%, 1-day execution):** turnover 85%/mo, median pick $vol $31M.
| AUM | Net CAGR | Sharpe | DD | Median participation | Worst participation |
|---|---|---|---|---|---|
| $0.1M | 60.1% | 1.52 | -30% | 0.0% | 1% |
| $1M | 53.4% | 1.40 | -34% | 0.5% | 10% |
| $5M | 42.0% | 1.17 | -42% | 2.4% | 49% |
| $10M | 33.9% | 1.00 | -47% | 4.7% | 98% |
| $50M | 4.2% | 0.28 | -72% | 23.5% | 490% |
| $100M | -14.0% | -0.25 | -90% | 47% | 981% |
Capacity: fine up to about $1M. The edge erodes from $5–10M and is gone by $50M. Costs cost about 6 CAGR points even at $0.1M.

### 2026-12-14: best trend indicator? TSMOM vs SMA vs Donchian vs MACD (`experiments/trend_4way.py`)
Long/cash switch on 8 ETFs (SPY QQQ IWM EFA EEM TLT GLD DBC, Yahoo total return, inception-2026), signal on the
close, trade next close, 5 bps/switch, cash at ^IRX. Small grid per indicator; parameter picked on pre-2021 Sharpe,
scored 2021+ (walk-forward). Mean of 8 tickers, 2021+:
  indicator  pre Sharpe  CAGR  Sharpe  maxDD  grid-median Sharpe  switches/yr
  buy&hold      0.41     8%    0.47    -33%        0.47              0
  TSMOM         0.55     7%    0.49    -23%        0.44              9.2
  SMA           0.52     6%    0.44    -25%        0.47              9.4
  Donchian      0.52     5%    0.38    -20%        0.47              3.5
  MACD          0.51     5%    0.43    -24%        0.41              8.5
- SPY 2021+: B&H 13% / 0.80 / -24%; TSMOM 189d 12% / 0.94 / -16%; 50/200 cross 11% / 0.85 / -19%;
  Donchian 252/126 10% / 0.86 / -12%; MACD>0 10% / 0.96 / -13% (but 7 switches/yr).
- QQQ 2021+: B&H 13% / 0.66 / -35%; TSMOM 126d 13% / 0.83 / -24%; 50/200 cross 15% / 0.82 / -23%;
  Donchian 200/100 9% / 0.63 / -15%; MACD>0 11% / 0.80 / -20%.
- Full history QQQ (1999+, incl. dot-com): B&H 7% / 0.41 / -83%; 50/200 cross 11% / 0.64 / -36%; TSMOM 126d 9% /
  0.58 / -43%. MACD signal-line cross (1x/2x/4x) is the worst everywhere (QQQ Sharpe 0.21-0.33).
- IWM, EEM, TLT: every indicator fails or hurts out of sample (choppy, mean-reverting 2021+).
Conclusion: no clear winner; TSMOM (6-12m) and the 50/200 cross are the most robust on indices (same return as
holding, drawdown cut by ~1/3, Sharpe +0.1-0.2), Donchian cuts drawdown most but gives up return, MACD signal-line
cross is noise (only MACD > 0, a slow momentum proxy, works). The edge is drawdown control, not return.

### 2026-12-14: rotate into sectors/commodities when their ratio to SPY trends (`experiments/trend_ratio.py`)
Synthetic ratio = ETF / SPY (total return) for XLB XLE XLF XLI XLK XLP XLU XLV XLY QQQ IWM EFA EEM TLT USO GLD SLV
DBC. The four indicators from `trend_4way.py` run on the ratio. (1) Switch: hold the ETF while its ratio trend is
up, else SPY, 5 bps per leg; parameter picked on pre-2021 information ratio, scored 2021+. (2) Rotation books 2007+:
equal-weight every ETF whose ratio trend is up (SPY when none), plus relative-strength top-N (126d ratio return,
monthly).
- Switch, mean of 18 ETFs, 2021+ IR vs SPY: just holding the ETF -0.11; TSMOM -0.31, SMA -0.22, Donchian -0.16,
  MACD -0.09. The rule beats holding the ETF on only 28-44% of ETFs. Pre-2021 in-sample IR was only 0.03-0.11.
  Only XLE and USO have positive 2021+ IR (+0.3/+0.5), and holding them outright did as well (2022 oil spike).
- Books vs SPY (2007+ CAGR / Sharpe / maxDD; SPY 10% / 0.60 / -55%): best SMA 50/200x 11% / 0.70 / -40%, TSMOM
  252d 10% / 0.66 / -46%, Donchian 252/126 10% / 0.65 / -39%; active return -0% to -5%/yr, IR -0.03 to -0.47 for
  every book. 2021+: none beats SPY on CAGR except MACD 2x (14% / 1.02, IR +0.07, a one-cell fluke between 1x -0.37
  and 4x -0.24) and TSMOM 252d (+1%/yr, IR +0.04). Fast params (63d, SMA 50, MACD 1x) lose 4-9%/yr.
- Relative-strength top-1/3/5: 2007+ IR -0.04 to -0.12; top-1 2021+ +6%/yr but maxDD -48% (one-name bets).
Conclusion: no edge. Sector/commodity ratios to SPY don't trend persistently enough to pay for switching; the
only thing the books add is a slightly smaller drawdown (from holding bonds/gold/staples at times), not return.
Slow rules (6-12m) just approach SPY; fast rules lose. Stay in SPY/QQQ for beta.

## 2026-12-13 — Loss-maker filters on the flagship (`PROFIT` env: 1 | improving | runway) — all rejected
Flagship (core + max_dil 0.30) has 37% loss-making picks; they earned MORE per pick (+6.14%/mo, n=237) than profitable ones (+2.09%, n=406).

| arm | total | Sharpe | DD | H1 | H2 |
|---|---|---|---|---|---|
| flagship | +13,320% | 1.55 | -25.6% | +1,506% (1.66) | +736% (1.44) |
| profitable only (TTM NI > 0) | +3,598% | 1.25 | -34.5% | +625% (1.26) | +410% (1.24) |
| or loss shrinking YoY (improving) | +4,503% | 1.26 | -37.8% | +814% (1.32) | +403% (1.21) |
| or cash >= 1y FCF burn (runway) | +6,685% | 1.43 | -25.0% | +884% (1.46) | +589% (1.40) |

Winner profile (643 picks, in-sample): deepest TTM losses / lowest ROE best (+8.1%/mo bottom quintile vs +0.3% top; IC -0.14), smaller and less liquid better,
conviction picks +5.0% vs +3.5%; P/E, D/E, GP/A, revenue growth no signal. The edge is distressed rebounds, so quality filters remove it.
SPY regime: beta 1.12, corr 0.48; SPY-down months flagship -0.58% vs SPY -3.81% (beats SPY 63%); books formed in a >10% SPY drawdown +4.84%/mo.

## 2026-12-13 — Per-pick stops, loss-maker conviction, SPY dependence — flagship unchanged
**Per-pick stop-loss** (`backend/pick_stop_score.py`, daily closes, exit at the close, cash until rebalance): all worse. No stop +12,917% Sh 1.54 DD -32.2%;
fixed -10% +4,599% Sh 1.24; -15% +7,013% Sh 1.34; -20% +11,305% Sh 1.49 DD -30.3% (best); -25% +10,517% Sh 1.46; -30% +9,953% Sh 1.43; trailing -20% +9,272% Sh 1.42; trailing -25% +10,354% Sh 1.45.
**Conviction on loss-makers** (`CONV_SIG`/`CONV_W` env): loss 2x +8,525% Sh 1.30 DD -40.4% (H2 Sh 1.09); loss 4x +9,932% Sh 1.23 DD -47.3%;
A/D or loss 2x +10,232% Sh 1.35 DD -37.0% — vs flagship +13,320% Sh 1.55 DD -25.6%. Overweighting loss-makers adds drawdown, not return; the per-pick in-sample edge does not survive as a weight.
**SPY dependence**: beta 1.12, R^2 0.23, alpha +3.22%/mo; SPY-hedged +2,993% Sh 1.25 (halves +603% / +340%). Alpha similar in SPY rally / flat / bear regimes (+3.1 / +4.5 / +3.1%/mo).
Concentration: 2020 (+339%) and 2025 (+255%) give ~15x of the 134x; without them ~+760% over 10 years. Weak years 2018 -15%, 2021 +16%, 2023 +4%.

## 2026-12-13 — Flagship robustness: IWM alpha, weak-year regime, best-month dependence (`backend/flagship_regime_check.py`)
122 months, 2016-08 to 2026-11, flagship trace (core + max_dil 0.30).
- **vs IWM:** beta 0.81, R² 0.22, alpha +3.85%/mo. IWM-hedged +6,346%, Sharpe 1.48, halves +862% / +570%. vs SPY: hedged +2,993%, Sh 1.25. vs SPY+IWM: betas 0.68/0.38, alpha +3.41%/mo, hedged +3,807%, Sh 1.34. Small-cap beta does not explain the edge.
- **Weak years (2018 -15%, 2021 +16%, 2023 +4%):** no shared regime trait. Rank IC of formation features with next month: sector turnover +0.01, top accel -0.09, picks -0.05, GLD 3m +0.14 (best), HYG-IEF -0.06, TLT 3m +0.04, IWM 3m +0.05, IWM-SPY 3m +0.11. Even the worst tercile of every feature earns ≥ +1.5%/mo (GLD low tercile +2.7%/mo), so a cash switch only gives up return. No regime switch built. UUP is not in candles, so GLD stands in for the dollar.
- **Best-month dependence:** total / CAGR / Sharpe
  - all months: +13,320% / 61.9% / 1.55
  - minus top 1: +9,187% / 56.7% / 1.54
  - minus top 3: +5,084% / 48.9% / 1.47
  - minus top 5: +3,051% / 42.5% / 1.39
  - minus top 10: +1,123% / 30.8% / 1.17
  - Same cut on the indexes: SPY minus top 5 +131%, minus top 10 +62%; IWM minus top 5 +26%, minus top 10 -25%.
  - Top months: 2020-03 +45%, 2025-04 +34%, 2020-06 +34%, 2021-01 +30%, 2025-08 +27%.
- **Verdict:** the edge is broad, not a 2020/2025 artifact. The flagship stays unchanged.

## 2026-12-13 — What the 10 best flagship months share
Months below are labelled by formation date: "2020-03" was held through April 2020.
- **One stock carries most months:**
  - HL +45%, the only pick in 2020-04
  - NXT +40% (2025-05)
  - BBBY +166% (2020-07)
  - INSM +151% (2017-09)
  - PNFP +25% (2016-11)
  - MVST +172% (2024-12, the only winner of 6 picks)
- **Few names:** 4 of the 10 months held 1–3 picks.
- **Risk-on rebounds:** SPY was up in 9 of 10. Six of them came right after a crash or a shock: Apr–Jul 2020, May 2025 after the tariff selloff, Nov 2016 after the election, plus the Feb 2021 and Sep 2025 speculative rallies.
- **Pick profile, top-10 months vs all months:**
  - loss-makers 55% vs 37%
  - median cap $1.2B vs $1.9B
  - median dollar volume $21M vs $29M
  - A/D conviction 4% vs 7%
  - Sectors: gold, rare earth, biotech, meme e-commerce, lithium/hydrogen.
- **Read:** the flagship is a convex bet on speculative small caps that pays out in rebounds. That fits the earlier finding that loss-makers drive returns, and it explains why the profitability filters hurt.

## 2026-12-13 — Can risk appetite predict the flagship's next month? (`backend/risk_appetite_check.py`)
122 months. IC = rank correlation of a signal at formation with the flagship's next month. No VIX candles, so SPY 21-day realised vol stands in.
- **Single signals are weak (|IC| ≤ 0.12) and most flip sign between halves:** SPY/IWM drawdown, vol, credit, breadth, BTC.
- **Consistent in both halves, but small:**
  - XBI vs SPY 3m: +0.11 (H1 +0.11, H2 +0.10)
  - IWM vs SPLV 3m: +0.10
  - RSP vs SPY 3m: +0.05
- **Best: the "rebound" flag** (IWM ≥10% below its 12m high and up last month). IC +0.16 (H1 +0.17, H2 +0.19). Next month +9.5% when on (14 months) vs +3.9% otherwise.
  - On-months: 2018-11 -11%, 2019-01, 2020-04 through 2020-07, six months of 2022, 2025-05/06.
- **Exposure tilts don't raise Sharpe; the extra total comes from leverage:**
  - rebound 10% ×1.5: +22,253%, Sharpe 1.55, the same as 1×
  - drawdown threshold plateau 5/10/15/20%: Sharpe 1.53 / 1.55 / 1.57 / 1.56
  - expanding-tercile tilts: credit_1m best at Sharpe 1.61–1.62, IWM-SPLV 1.59–1.60, rest 1.35–1.53
  - Margin cost and drawdown are not modelled.
- **Verdict:** the rebound regime is real and stable, but it predicts bigger and riskier months, not better risk-adjusted ones. Nothing deployed; the flagship stays 1×.

## 2026-12-13 — Our DD score + RSI(14)/SMA14 on the flagship (`engine/experiments/dd_rsi_flagship.py`)
DD = `indicators.independent().isortino` vs SPY; green means > 0.
- **Market timing (signal on IWM/SPY/QQQ at formation):**
  - Only IWM RSI > SMA14 holds in both halves: next month +6.2% vs +3.0% (59 months on); halves on minus off +4.2% / +2.5%.
  - IWM green DD + RSI > SMA14: +6.6% vs +3.7%.
  - SPY and QQQ DD/RSI flip sign between halves.
- **Exposure tilts don't raise Sharpe:** IWM RSI 1.5× when on: Sh 1.50, DD -35%; 0.5× when off: Sh 1.45.
- **Cash outside the special months (user idea) is much worse.** The skipped months still average +3–4%.

  | Rule | Months on | Total | Sharpe |
  |---|---|---|---|
  | rebound 10% | 14 | +231% | 0.75 |
  | rebound 5% | 28 | +434% | 0.89 |
  | IWM RSI > SMA14 | 59 | +2,332% | 1.18 |
  | IWM green DD + RSI | 36 | +706% | 0.93 |
  | IWM RSI or rebound | 62 | +2,750% | 1.22 |

- **Per pick (642 picks):**
  - Own DD / RSI ICs are about 0.
  - Green DD has a higher mean (+4.2% vs +2.8%, both halves) but the same median.
  - RSI < 30 at formation: n 20, -7.2% vs +3.9%, both halves.
  - RSI > 70: n 39, -1.1% vs +3.9%, both halves.
- **Pick-filter what-if from the trace** (gross; dropped weight goes to the rest of the book; no replacement pick):

  | Filter | Total | Sharpe | Halves | DD |
  |---|---|---|---|---|
  | all picks | +13,454% | 1.56 | | |
  | skip RSI > 70 | +18,522% | 1.65 | +1,598% / +997% | -25% |
  | skip RSI < 30 or > 70 | +21,232% | 1.67 | +1,720% / +1,072% | -29% |
  | skip red DD + RSI < SMA14 | +9,767% | 1.35 | | |

  Candidate: an RSI-extremes skip, still to be checked in an engine rerun with replacement picks (n is small: 59 picks).

## 2026-12-13 — RSI(14) skip band in the flagship engine (`RSI_SKIP=lo,hi`, off by default)
- **Rule:** at formation, a candidate with RSI(14) on daily closes below lo or above hi is skipped, and the next-cheapest name in the sector takes its place. Full engine reruns, net of costs.
- **Results:**

  | Arm | Total | Sharpe | DD | H1 (Sh) | H2 (Sh) |
  |---|---|---|---|---|---|
  | base | +13,320% | 1.55 | -25.6% | +1,506% (1.66) | +736% (1.44) |
  | 30–70 | +21,136% | 1.67 | -26.4% | +1,696% (1.69) | +1,082% (1.63) |
  | 0–70 | +20,507% | 1.68 | -25.4% | +1,639% (1.71) | +1,085% (1.65) |
  | 30–100 | +13,794% | 1.54 | | | |
  | 25–75 | +13,480% | 1.55 | | | |
  | 35–65 | +9,462% | 1.47 | | | |

- **Upper-threshold plateau (lo = 0):** 65: +10,527% / 1.50 · 68: +10,903% / 1.53 · 70: +20,507% / 1.68 · 72: +18,112% / 1.66 · 75: +13,551% / 1.56 · 80: +14,232% / 1.57.
- **Why 68 falls off a cliff:** it also skips two lottery winners with RSI 68–70, MVST (2024-12 base +17.8% → arm -13.1%) and BBBY (2020-07 +33.8% → +13.9%).
- **The 70 gain is broad:** 37 months differ, 25 of them better, 1.54× base. Without its 3 best swap months it is still 1.32×.
- **Verdict:** the effect is all on the overbought side; skipping oversold names adds nothing. It peaks at 70–72 and is fragile below 70, because a tighter band starts cutting the right-tail winners the strategy lives on. Candidate: RSI_SKIP=0,70 (or 0,72). Not deployed; the flagship switch is the user's decision.

## 2026-12-13 — ADOPTED: flagship skips RSI(14) > 70 at formation
Flagship (`CONFIG=flagship`, LIVE_PICK) = core + max_dil 0.30 + rsi_band (0, 70). Pre-RSI book kept as `CONFIG=flagship_nrsi`.
Rebuilt trace: **+20,507%, Sharpe 1.68, DD -25.4%, 122 months** (was +13,320% / 1.55). Halves Sharpe 1.71 / 1.65.
Fragile below 70 (65: 1.50, 68: 1.53, drops BBBY 2020-07 and MVST 2024-12); 72–80 all ≥ base.
December book (formed 2026-11-30) unchanged: SPIR, DQ, SEDG, ATO, AMZN, MNST. Reconcile live == backtest ✓.
Preliminary 2026-12-31 book (mid-month data, will change): MHK, AVAV, VSNT, CPA, ATO, MSEX.

## 2026-12-13 — Does the flagship (RSI>70 skip) underperform in SPY downtrends? No.
122 months. Same month (beta, not tradable): SPY down months (38) flagship +0.1% vs SPY -3.8%, beats SPY 24/38; SPY down >3% (19) -2.8% vs -6.1%.
Downtrend known at formation, flagship next month (on vs off): SPY<SMA200 (19) +10.7% vs +3.9%; SPY 3m<0 (30) +7.2% vs +4.2%;
SPY<SMA50 (32) +5.8% vs +4.6%; SPY 1m<0 (38) +4.9% vs +4.9%; SPY >=10% off high (14) +7.0% vs +4.7%. Downtrends = rebound months (best ones).
Cash when on: all worse (SMA200 Sharpe 1.31, 3m<0 1.38). Half when on: SMA50 Sharpe 1.75 DD -18% total +9,939%; 1m<0 1.74; vs base 1.68 / -25% / +20,507%.
Only de-risking (cuts vol in months that earn as much), not an edge. No change.

## 2026-12-13 — Exposure overlays on the flagship (monthly net, margin 6%/yr above 1x)
Base +20,507% / Sharpe 1.68 / DD -25%. Half when SPY<SMA50: 1.75 / -18% / +9,939%. Half <SMA50 else 1.25x: 1.71 / -23% / +20,607%.
Flagship vol targeting (6m/12m) and own-DD brake/add: none beat base Sharpe (own-DD add 1.65, DD -29%).
Best: **half only when SPY < SMA50 but >= SMA200** (pullback in an uptrend; below SMA200 = rebound months, keep full): Sharpe 1.76, DD -18%, +18,890%, 16 months half.
Grid fast 20–100 × slow 150/200/250: Sharpe 1.60–1.77; slow 200 best, 150/250 ≈ base (1.65–1.70). Half months earn +2.0% vs +5.4% (H1 +5.0%, H2 -0.7%).
Verdict: drawdown cut (-25% -> -18%) at ~same total, Sharpe gain small and slow-SMA sensitive. Not adopted; offered to user.
- Longer history (2026-12-13, backend/fetch_monthly_history.py -> .data/monthly_px.json): EODHD monthly bars from 2003 for
  6,937 scan names (incl. delisted) + ETFs, ~14k API calls. Market cap now uses split-only close (raw close / later splits),
  not the dividend-adjusted Candle close that pushed old P/E down. ETF returns use total-return adjusted_close.
  Backtest now covers 2010-04..2026-12 (192 months, was 95). Deployed rule, 6m hold: -0.9%/yr t -0.21 (was +6.3% t 1.12).
  VALIDATE: placebo p 0.29 (was 0.023), leave-one-out -2.8..+1.9%, factor alpha +4.5% t 1.01 (small +0.25, materials +0.26),
  25bp costs -1.8%, block bootstrap -8.3..+7.5%, P(<=0) 0.51. 2019-26 alone on the new data +3.7% t 0.60. Grid: 0/54 t>2.
  New current bottom: REM only (was XRT, WOOD, MSOS).
  VERDICT: refuted. The 2019-26 result was sample luck plus the price-adjustment bias; it did not show up in 2010-18.
  Don't trade the sector cheap+bottom rule; keep the scan as a watch list only.
- Near all-time low (2026-12-13, backend/near_atl_study.py): month-end total-return close within 10% of its running all-time
  low (no lookahead, >= 36 months history), 2003-2026. SECTOR/theme ETFs (131, cash/bond funds dropped): 339 signal months,
  108 episodes; next 12m +28.8% mean, +26.2% median, 76% up, +5.3% vs SPY (3m +1.0, 6m +1.1). Mostly 2009/2020 crash rebounds;
  outside SPY bear markets +25.1%, +5.8% vs SPY. But a monthly book holding near-low ETFs the next month: -8.0%/yr vs the
  equal-weight group, t -1.09: they keep falling first. Winners EPOL, VNM, JETS, EIDO; losers COPX, AMLP. Closed ETFs are
  missing (survivorship favors the rebound). COMMODITY ETFs (20): 664 signal months, 12m -1.9% mean, -6.4% median, 36% up,
  -16.6% vs SPY; book -8.2%/yr. Roll decay (contango) makes UNG, WEAT, CORN, CANE, URA, PPLT keep making new lows.
  VERDICT: near-ATL is no buy signal. Sectors: weak bounce only after crashes, not significant. Commodity ETFs: avoid.
- Near-low + our timing (2026-12-13, backend/near_atl_timing.py, daily EODHD 2002-2026, fill next close, 63-session re-entry
  gap). 12m return minus SPY (t over distinct signal months) / exit on red DD + RSI x down its SMA14 (per trade vs SPY):
  SECTORS (115 ETFs): near low any day +2.6% t 0.5 / +0.6%; + green DD +5.7% t 0.9 / -0.4%; + RSI x up SMA14 +3.1% t 0.6 /
  -0.8%; + green DD + RSI x up (3d, parked one_dip entry) n 40 +4.7% t 0.5 / +1.6% (~20 sessions, 57% hit). Same entry
  WITHOUT the low filter: -1.6% t -1.3. COMMODITIES (20): every variant -17..-21% vs SPY over 12m, t about -8; DD/RSI don't help.
  VERDICT: green DD nudges sector entries up a little, RSI adds nothing, nothing reaches t 1; commodity ETFs near lows stay bad.
  CHECKS on near low + green DD, sectors (2026-12-14 rerun, now 127 ETFs: x12 +6.0% t 1.0, n 71): era 2002-14 -1.4%
  (median -1.0, hit 49%, n 39) vs 2015-26 +15.4% (median +16.9, n 32); drop the best trade (TAN 2012 +171%) +3.6%, drop
  best 5 -1.2%, median all +2.4%; placebo (green DD series of each ETF shifted at random, 200x) mean +2.7%, 95th pct
  +8.5% -> p 0.15. ❌ Not an edge: half of the history is negative, five trades carry the mean, the placebo is not beaten.
  2015-26 alone is strong but n 32 is too few to trade; park it, recheck with more episodes.
  + HEIKIN ASHI (2026-12-14, engine weighted_ha len 10 > 0 / weekly_ha len 4 > 0, dividend-adjusted OHLC), sectors x12 vs
  SPY: near low + HA up +4.0% t 0.6 (n 71); + weekly HA up -2.6% t -0.5 (placebo p high, 2002-14 -8.8%); + green DD + HA
  up +4.0% t 0.6; + green DD + weekly HA up +0.3% t 0.0 (placebo p 0.73). Commodities + HA up -19.6%. ❌ HA adds nothing
  over the plain near-low entry (+2.8%) and weekly HA hurts.
  + TAKE PROFIT (2026-12-14, first close >= entry x (1+TP) else 252 sessions, optional stop; x/yr = sum of trade excess /
  days held, so freed cash counts as reusable), sectors, near low + green DD: hold 252 +6.0%/yr vs SPY; TP 10% -5.7; TP 20%
  -3.1; TP 30% -2.2; TP 50% +2.8; TP 20% SL 20% -12.0; TP 30% SL 15% -8.8. Plain near low same pattern (hold +2.8, TP 10%
  -1.9, TP20/SL20 -14.4). ❌ Take profit cuts the few big winners that make the mean; stops sell the dip before the
  rebound (95% of trades exit early, worst trade -28% instead of -49%). Holding is the best exit tested.
  WINNER TRAITS (2026-12-15, top 20% of 123 near-low sector trades vs the rest; 10 entry-day features, gap = 12m excess
  above minus below the feature median, per era 2002-14 / 2015-26): only 1y vol is large and same-sign in both (+21.8 /
  +26.2); also same sign but smaller: RSI higher (+9 / +10), DD score higher (+7 / +7), ETF age (+25 / +9), SPY under its
  200d (-15 / -9), falling last month (-12 / -13). Depth, months since peak, 6m momentum flip sign between eras. Winners
  are spread over 18 ETFs and 10 years (EPOL 4, HYDR 3): no theme. FOLLOW-UP with a fixed vol cut of 35%/yr (chosen
  after seeing the data): near low + vol >= 35% +13.1% t 1.7 (2002-14 +3.7, 2015-26 +27.6, drop best 5 +4.2, worst -88%);
  near low + vol < 35% -1.9%; any day + vol >= 35% +3.1% (so it is not just volatile ETFs beating SPY); near low + vol >=
  35% + green DD +17.0% t 1.7, n 34 (2002-14 +14.1 n 23, 2015-26 +23.0 n 11, drop best 5 +4.1, worst -44%). ⚠️ Lead,
  not proven: t < 2, cut picked in-sample, ~1.4 trades/yr. Needs a placebo and a vol-cut sweep before any use.
  VOL CUT SWEEP + PLACEBO (2026-12-15, near low + 1y vol >= cut + green DD; placebo = green DD shifted at random, 100x;
  x12 / t / n / 2002-14 / 2015-26 / no DD filter / placebo p): 25% +10.1 / 1.4 / 54 / +5.6 / +16.6 / +7.1 / 0.06; 30% +17.8
  / 1.9 / 39 / +14.2 / +23.1 / +9.7 / 0.02; 35% +17.0 / 1.7 / 34 / +14.1 / +23.0 / +13.1 / 0.08; 40% +19.9 / 1.8 / 27 /
  +17.9 / +25.7 / +15.2 / 0.07; 45% +10.9 / 1.3 / 13 / +16.8 / -8.8 (n 3) / +10.8 / 0.60; 50% +6.8 / 0.7 / 9. ⚠️ Holds
  across cuts 25-40% and both eras; near low + high vol is positive even without DD (+7 to +15), green DD adds ~+3 to +8
  with placebo p 0.02-0.08. Still t < 2 everywhere and ~1.5 trades/yr with 12m holds, worst -44%: watch list / paper
  only, not a sleeve (sleeves have lost to plain wheel leverage before).
RSI divergence across stocks (`backend/rsi_ab_divergence_test.py`, 6,437 US names incl. 4,482 delisted, 2014-06..2026,
close >= $5, 20d $vol >= $5M; pivot divergence from `indicators.divergence`, k 5; bull/bear = SPY vs its 200d). The
universe used to come from `.data/analyst_ratings.jsonl`, which now holds only delisted names: it now takes every
name with candles. Returns demeaned against a daily-rebalanced EW index that runs hot, so an every-10th-day control
on the same filters is the baseline: control RSI14 bull 1w -0.21 / 1mo -0.91 / 6mo -6.26%, bear -0.16 / -1.40 / -9.70%.
Minus control (pp): bullish div RSI14 bull -0.11 / -0.07 / -1.05, bear +0.08 / +0.82 / -0.08; bearish div RSI14 bull
+0.08 / +0.04 / +0.88 (stocks do better after it), bear -0.36 / -0.20 / +0.05; RSI10 same picture. Old proxy bulldiv
(20d low, RSI above 10 days ago) bear 1w +0.66 pp, 1mo +1.04 pp, 6mo -0.31: the only bounce, small and short. RSI
divergence has no edge as a long, short, or avoid signal in either regime.
### Final wheel changed by QQQ RSI(14) overbought / oversold (2026-12-13): at most +1 pt, mostly in-sample
engine/experiments/wheel_rsi.py. RSI(14) on QQQ adj close: < 30 on 1.3% of days, < 40 12.0%, > 60 36.6%, > 70 9.2%. Columns all | IS <=2023 | OOS 2024+.
| change | all | IS | OOS |
|---|---|---|---|
| final wheel | 31.31 / 1.83 / -9.56 | 33.20 / 1.91 / -9.11 | 29.66 / 1.76 / -9.56 |
| put delta 0.10 when RSI > 70 | 32.44 / 1.89 / -9.70 | 35.18 / 2.01 / -8.64 | 29.73 / 1.76 / -9.70 |
| no new put when RSI > 70 | 32.41 / 1.88 / -9.73 | 35.08 / 2.01 / -8.64 | 29.79 / 1.76 / -9.73 |
| put delta 0.10 when RSI > 60 | 32.12 / 1.89 / -9.35 | 34.26 / 1.97 / -8.64 | 30.15 / 1.81 / -9.35 |
| no new put when RSI > 60 | 29.34 / 1.71 / -11.19 | 32.34 / 1.87 / -8.64 | 26.30 / 1.55 / -11.19 |
| put delta 0.30 when RSI < 40 | 29.93 / 1.66 / -12.39 | 31.31 / 1.69 / -9.14 | 28.91 / 1.65 / -12.39 |
| put delta 0.30 < 40, 0.10 > 60 | 30.39 / 1.71 / -12.09 | 32.59 / 1.75 / -8.71 | 28.35 / 1.71 / -12.09 |
| puts on 1.5x cash when RSI < 40 | 40.02 / 1.72 / -14.22 | 40.81 / 1.80 / -10.95 | 39.87 / 1.65 / -14.22 |
- Unchanged (identical to the wheel): put delta 0.30 / 1.5x cash at RSI < 30 (too rare when a put is due), call delta 0.30 at RSI > 60 or > 70 (shares rarely held when overbought).
- Overbought -> smaller put: +0.8..1.1 pt CAGR, nearly all in-sample; OOS +0.07..+0.49. Oversold -> bigger put hurts (buys falling knives). 1.5x size when RSI < 40 = more size, lower Sharpe (same as the margin result).
- Most robust: put delta 0.10 when RSI > 60 (better in both halves, dd -9.35). Small; candidate only, not adopted.

### Final wheel settings on TQQQ vs QQQ on margin (2026-12-13): TQQQ refuted again
engine/experiments/wheel_tqqq.py (recheck of the 2026-12-12 TQQQ test on the final wheel: down+intra calls, 0.20d 7DTE puts, 0.50 calls, earnings skip). Columns all | IS <=2023 | OOS 2024+.
| | all | IS | OOS | 2022 |
|---|---|---|---|---|
| QQQ final wheel | 31.31 / 1.83 / -9.56 | 33.20 / 1.91 / -9.11 | 29.66 / 1.76 / -9.56 | +26.6 |
| TQQQ | 27.88 / 0.75 / -52.29 | 3.54 / 0.33 / -52.29 | 68.97 / 1.33 / -43.97 | -32.0 |
| TQQQ, put delta 0.10 | 30.82 / 0.85 / -45.40 | 22.48 / 0.70 / -45.40 | 42.60 / 1.03 / -30.68 | +45.9 |
| QQQ on 1.5x margin | 46.99 / 1.77 / -16.05 | 50.67 / 1.86 / -13.57 | 43.58 / 1.68 / -16.05 | +41.7 |
| QQQ on 2x margin | 62.44 / 1.75 / -21.81 | 68.09 / 1.86 / -17.85 | 57.10 / 1.64 / -21.81 | +58.0 |
| QQQ buy-hold | 17.40 / 0.76 / -35.62 | | | -33.1 |
| TQQQ buy-hold | 23.62 / 0.66 / -81.75 | | | -79.2 |
- TQQQ wheel: less return than QQQ, 5x the drawdown (assigned TQQQ falls 3x within a cycle). Its OOS 69% is the 2024-26 bull only (2025 +85%, 2026 +99%).
- If more return is wanted, leverage the QQQ wheel instead: 1.5x margin = 47.0 / 1.77 / -16.1 beats TQQQ on every column. Margin calls in a fast fall and borrow cost beyond the T-bill rate + 1% not modelled.

### Final wheel on ETFs similar to QQQ (2026-12-14): nothing beats QQQ
engine/experiments/wheel_qqq_like.py. Final wheel settings run on each ETF (cagr / sharpe / max dd, 2020-03..2026-12; QQQM from 2021-01). NDX/XND skipped (cash-settled index options).
- SMH 18.69 / 0.75 / -39.04 (2024+ 26.43); SPY 15.82 / 0.89 / -25.11; SPYG 14.45; VGT 10.90; SCHG 9.44; QQQM 8.24; DIA 8.03; IWF 7.69; IWM 6.96; XLK 3.15 (suspicious, thin chain); IVV / VOO ~3.
- QQEW, QQQE, MGK, VUG, ONEQ: puts never filled (no usable chain), T-bills only. SOXX failed (ThetaData rate limit).
- Every 30% ETF / 70% QQQ wheel mix lowers CAGR vs QQQ alone 31.31. QQQ's option liquidity and vol premium are the edge; clones have thin chains.

### Dividend ETFs as a sleeve next to the wheel (2026-12-14): all dilute
engine/experiments/sleeve_nonqqq.py (SCHD, VYM, DGRO, JEPI added, dividend-adjusted close).
- SCHD buy-hold 9.92 / 0.60 / -27.96; 20% SCHD + 80% wheel 27.04 / 1.71 vs wheel 31.31 / 1.83. VYM and DGRO similar. JEPI 1.50 Sharpe likely missing distributions.

### Ex-dividend option and stock trades (2026-12-14): small stock run-up, nothing in options
engine/experiments/dividend_opts.py, 36 payers, 2020-03..2025-12 cached ThetaData chains, control = every 5th session >= 15 sessions from any ex-date, 10 bps a side.
- Stock run-up (buy E-10, sell day before ex): +0.98% vs control +0.56%, +0.42 pt, t ~2, positive every year. Real but small (~+20 bp per trade after control).
- Dividend capture (buy before ex, sell on ex + dividend): -0.16% event = -0.16% control. No edge: price drops by the dividend.
- Calls (30 DTE ATM, ask in / bid out): run-up and ex-day calls are noise; ex-day call mean +2.06%, median -22%, t 0.7.

### Post-earnings drift on 52 cached large caps (2026-12-14): refuted, survivorship
engine/experiments/pead.py, buy close R+1, excess vs SPY, 10 bps a side. 60d excess: all events +2.04% (t 3.4), gap up > 4% +4.20%, gap down < -4% +3.74%, miss +5.37%.
- Everything drifts up, including misses and gap downs: today's large-cap list is the survivors, not a drift signal.
- Gap-up 60d book 38.10 / 1.43 / -30.47 (20% mix 33.03 / 1.86 / -12.74) is that survivorship; 20d books 11.7-20.6 CAGR with -52..-55 dd. Not adopted.

### Final wheel with calendar and RSI(2) rules (2026-12-14): refuted
engine/experiments/wheel_calendar.py. Columns all | IS <=2023 | OOS 2024+.
| change | all | IS | OOS |
|---|---|---|---|
| final wheel | 31.31 / 1.83 / -9.56 | 33.20 / 1.91 / -9.11 | 29.66 / 1.76 / -9.56 |
| put delta 0.30 in turn of month | 27.90 / 1.58 / -12.53 | 27.81 / 1.56 / -12.53 | 28.80 / 1.65 / -10.93 |
| put delta 0.10 outside turn of month | 19.58 / 1.57 / -9.13 | 20.56 / 1.91 / -7.00 | 18.99 / 1.33 / -9.13 |
| puts on 1.5x cash in turn of month | 36.95 / 1.76 / -14.41 | 38.17 / 1.93 / -11.30 | 36.17 / 1.61 / -14.41 |
| put delta 0.10 May-Oct | 28.62 / 1.74 / -9.33 | 29.69 / 1.78 / -9.33 | 27.96 / 1.73 / -9.11 |
| put delta 0.30 Nov-Apr | 29.44 / 1.56 / -17.36 | 30.92 / 1.56 / -17.36 | 28.29 / 1.61 / -12.44 |
| puts on 1.5x cash Nov-Apr | 42.06 / 1.74 / -14.62 | 43.87 / 1.81 / -13.83 | 40.58 / 1.67 / -14.62 |
| put delta 0.30 when RSI(2) < 10 | 30.26 / 1.77 / -11.13 | 31.95 / 1.82 / -9.14 | 28.83 / 1.73 / -11.13 |
| put delta 0.10 when RSI(2) > 90 | 32.41 / 1.88 / -9.90 | 34.91 / 2.00 / -8.64 | 30.01 / 1.77 / -9.90 |
| puts on 1.5x cash when RSI(2) < 10 | 35.48 / 1.75 / -14.40 | 33.67 / 1.93 / -9.11 | 38.69 / 1.65 / -14.40 |
| calls only when RSI(2) > 50 | 22.31 / 1.16 / -21.03 | 22.81 / 1.15 / -18.84 | 22.39 / 1.21 / -21.03 |
- RSI(2) > 90 smaller put = same +1 pt in-sample-only pattern as RSI(14) > 70. Seasonal 1.5x (42.06 / 1.74) loses to 1.5x always (46.99 / 1.77).

### Margin financed by SPX box spreads (2026-12-14): negligible
engine/experiments/wheel_tqqq.py, borrow T-bills + 0.3% instead of + 1%. 1.5x 47.08 / 1.77 / -15.97 (vs 46.99); 2x 62.85 / 1.76 / -21.77 (vs 62.44). The wheel borrows only while assigned.

### Final wheel with VIX / VIX3M term structure (2026-12-14): refuted
engine/experiments/wheel_vixts.py, FRED VIXCLS / VXVCLS (seeded from engine/.cache/fred_csv; the backend container times out on FRED). Ratio > 1 on 7.2% of days, < 0.85 on 28.1%. Columns all | IS <=2023 | OOS 2024+.
| change | all | IS | OOS |
|---|---|---|---|
| final wheel | 31.31 / 1.83 / -9.56 | 33.20 / 1.91 / -9.11 | 29.66 / 1.76 / -9.56 |
| no new put in backwardation (> 1) | 19.20 / 1.50 / -11.62 | 19.89 / 1.70 / -10.60 | 19.01 / 1.35 / -11.62 |
| put delta 0.10 in backwardation | 24.60 / 1.75 / -9.28 | 21.12 / 1.86 / -9.07 | 30.04 / 1.76 / -9.28 |
| put delta 0.30 in backwardation | 31.34 / 1.74 / -10.18 | 32.64 / 1.75 / -9.36 | 30.44 / 1.76 / -10.18 |
| put delta 0.30 in deep contango (< 0.85) | 30.33 / 1.77 / -11.08 | 31.65 / 1.81 / -11.08 | 29.38 / 1.77 / -9.49 |
| puts on 1.5x cash in deep contango | 33.09 / 1.81 / -13.69 | 35.66 / 1.88 / -13.69 | 30.59 / 1.76 / -10.11 |
| puts on 1.5x cash unless backwardation | 40.52 / 1.83 / -13.63 | 44.10 / 1.94 / -13.63 | 37.15 / 1.74 / -12.47 |
| puts on 1.5x cash always (control) | 46.99 / 1.77 / -16.05 | 50.67 / 1.86 / -13.57 | 43.58 / 1.68 / -16.05 |
- Puts sold in backwardation (stress) earn the most: skipping them costs 12 pt. Keep selling through fear.
- 1.5x except in backwardation: Sharpe 1.83 = wheel, dd -13.6: a de-risked leverage option, not an edge.

## Live runner for the final wheel: engine/live/wheel_live.py (2026-12-13)

A standalone script (no engine imports) runs the final QQQ wheel against IB Gateway once a day near the close and drafts the day's orders. It reads the account (USD cash plus SGOV, QQQ shares, short QQQ options), takes three years of adjusted daily bars for QQQ and SPY from IBKR, and recomputes down+intra (adjusted close under EMA50, residual DD score vs SPY below zero, close under open) on the last completed bar, as the backtest signals at the close and fills at the next one. The earnings block comes from the EODHD earnings calendar (AAPL/MSFT/NVDA/AMZN/META/GOOGL reporting within 10 days). Contracts are picked as the backtest's pick(): the expiry closest to 7 days (within 3.5), IBKR model delta nearest 0.20 (put) or 0.50 (call), spread at most 10% of mid + 0.05. Puts are sized on cash // (strike x 100), calls on all shares. +roll buys back a put whose stock closed below its level at the sale while the put's ask is under the premium (avgCost), then sells a new put; a short expiring out of the money today is replaced at once (exp_same). The spot at each put's sale is kept in wheel_state.json in the working folder.

Orders are limit orders at mid (the fill study found mid fills worth +0.16 pt CAGR) placed with deactivate=True: IBKR stores them without working them until the user transmits them from TWS or Client Portal. transmit=False was the first idea, but those orders live only in the TWS session and are lost on Gateway, which has no window. ib_async 3.1.0 always places orders over protobuf on the Gateway versions it accepts (server 226+), so the deactivate flag always reaches IBKR. If QQQ orders are already open, the script lists them and drafts nothing, so a second run does not duplicate drafts. --dry prints the plan without placing anything.

Security scan of ib_async before use: the repo (github.com/ib-api-reloaded/ib_async, tag v3.1.0) was cloned with --no-checkout and hooks off. The package code only spawns a subprocess in ibcontroller (launching IBC, not used here) and fetches URLs only in flexreport (IBKR Flex). The PyPI wheel matches the tag apart from the generated protobuf modules. osv.dev lists no advisory for ib-async 3.1.0, aeventkit 3.0.1, anest-asyncio 2.0.0 (the maintained nest_asyncio fork from the same org), protobuf 7.37.0, typing-extensions 4.16.0 or tzdata 2026.6. guarddog reports 0 risks on all six wheels. The versions are pinned in engine/live/requirements.txt, and engine/live/Dockerfile runs the script in a container.

Checks: engine/tests/test_wheel_live.py confirms the standalone signal equals the engine's indicators on synthetic data. ib_async order and contract objects build as expected, and the EODHD calendar answered (nothing blocks 2026-12-14; MSFT/META 2027-01-27 and AAPL 2027-01-28 block from mid-January). Not tested against a live Gateway yet: this container cannot reach the host's port 4002.

Live differences from the backtest: the earnings block is checked on the run day, not the signal day (one day earlier); the +roll compares the current ask, not the prior close's ask, with the premium; and a replacement short sold on expiry day overlaps the expiring one for the last minutes, which needs margin.

### IB Gateway kept logged in with IBC, in Docker (2026-12-13)

engine/live/docker-compose.yml runs IB Gateway under IBC 3.24.2 with Xvfb (gateway service, always on) and the wheel runner in Gateway's network namespace (wheel service, `docker compose run --rm wheel`). The runner reaches the API on 127.0.0.1:4002 in both paper and live mode, and IBC rejects other incoming connections. Credentials come from engine/live/.env (gitignored) and are written to a mode-600 config.ini at start. IBC restarts Gateway daily at 11:45 PM without a new login. IBKR still forces a full login with 2FA about once a week, so the IBKR Mobile push must be approved then. IBC retries the login if the 2FA prompt times out.

IBC was retired and its repository archived on 2026-09-01; 3.24.2 (August 2026) is the final release. It works with Gateway 10.53 today, but nobody will fix it if IBKR changes the login window. Security scan: cloned with --no-checkout and hooks off. The release zip's IBC.jar and every script are identical to the repository's. The jar holds 83 classes for 83 source files. The only network code is IBC's optional local command server (CommandServerPort=0, off). There are no downloads, base64 or exec beyond halting the JVM, and the scripts make no network calls. The Dockerfile pins the zip by SHA-256.

Gateway comes from IBKR's "latest" channel (10.53.1e) because the "stable" one (10.50.1k) is older than the 10.51 minimum that ib_async 3.1.0 requires. A test install showed the layout IBC expects (ibgateway/1053/jars). The installer's inst_jre.cfg points at a temporary directory it deletes, so IBC is given --java-path to the bundled Zulu 25 JRE. Without a display, IBC found the jars and the JRE and launched Gateway; the GUI libraries the JRE links (GTK 3, Xtst, Xi, Xrender, ALSA) are installed in the image. Not tested: building the image and a real login, because this environment has no Docker CLI and no IBKR credentials.

## 2026-12-13: historical replay of the live runner (`engine/live/replay.py`)

The live script `engine/live/wheel_live.py` was replayed day by day over the backtest's history (2020-03 to 2026-12, cap $1M) with a fake IB connection: QQQ/SPY daily bars and the ThetaData end-of-day chains stand in for IBKR, the script runs at each close, its drafts fill at their limit (mid) on that close, expiries settle on the close, and cash earns the T-bill rate. Earnings blocks come from the same `earnings_block` the backtest uses. The result is compared with `wheel(... fill=0.5)` of the final wheel.

The replay found three bugs in the live runner, now fixed:
1. +roll timing. The backtest decides the roll on day d's close (stock below its level at the sale and the put's ask at d < its bid at sale) and buys back at d+1. The live script checked one day late, with a decayed ask, so it rolled 101 times against the backtest's 63. Now each run checks the roll on its own close, saves a flag in wheel_state.json, and the next run drafts the buyback and the new put.
2. A roll flagged for an expiry day drafted a buyback with no quote (bid/ask -1). The backtest has no quote then and lets the put settle; the live script now handles expiry first and only drafts a buyback with a real bid and ask.
3. Expiry tie-break. When two expiries are equally far from 7 days (6 and 8), the backtest's `pick()` takes whichever comes first in the chain data; the live script took the earlier one. Live data has no such order, so the live script now takes the later expiry (what the data order gave in 124 of 166 ties).

Earlier parity fixes in the same pass: the roll compares raw prices with the spot at sale and the bid at sale (not avgCost), and earnings are checked on the signal day. The call signal (down+intra) from the live code equals the engine's on all 1,998 days, including on the 3-year window the live script loads.

Final replay, against the backtest with the same later-expiry tie rule: 175 of 176 sells identical, 60 rolls in both, largest equity gap 2.4%. The live runner implements the backtested rule.

The tie-break itself is a material sensitivity of the backtest (fill 0.5 / fill 0):
- data order (the adopted numbers): CAGR 32.70 / 32.18, Sharpe 1.83 / 1.82, max DD -9.98 / -10.00
- later expiry on ties (what the live script does): CAGR 31.62, Sharpe 1.72, max DD -17.45 (trough 2022-05) / CAGR 31.13, Sharpe 1.70, max DD -17.70
- earlier expiry on ties: CAGR 29.50, Sharpe 1.68, max DD -9.96 (fill 0.5)
The 2023+ CAGR is 29.2-29.5 in every variant; the difference is the 2020-22 path. Expect roughly 30% CAGR and Sharpe about 1.7 live, with a drawdown of 10-18%, rather than the 1.83 / -9.6 headline.

## 2026-12-13: expiry tie-break for the final wheel: tighter spread (`engine/live/tiebreak.py`)

The replay above showed that the backtest's choice between two expiries equally far from 7 DTE (6 and 8 days; 166 call days and more put days in 2020-26) comes from the row order of the ThetaData chain files, which is shuffled and cannot be reproduced live. To measure what that luck is worth, the final wheel (fill 0.5) was rerun 20 times with each tie broken by a coin flip, and with two rules a trader could pick for market reasons before seeing any result.

| tie rule | CAGR | Sharpe | max DD |
|---|---|---|---|
| data order (old adopted numbers, not tradable) | 32.70 | 1.83 | -9.98 |
| tighter spread / mid at the picked delta | 32.66 | 1.84 | -10.78 |
| more premium per day (bid / DTE) | 29.49 | 1.68 | -9.96 |
| earlier expiry | 29.50 | 1.68 | -9.96 |
| later expiry | 31.62 | 1.72 | -17.45 |
| coin flip, median of 20 | 29.93 | 1.65 | -17.45 |
| coin flip, 10th-90th percentile | 28.10-31.38 | 1.57-1.75 | -21.66 to -10.78 |

The tighter-spread rule beats all 20 coin-flip runs on CAGR and Sharpe and 16 of 20 on drawdown; more premium per day is no better than chance. Every variant earns 29.3-29.5% a year from 2023; the whole difference is the 2020-22 path. The rule is adopted for the live runner: on a tie `pick()` quotes both expiries one after the other (to stay under IBKR's ~100 market-data lines) and sells the one whose pick has the smaller (ask - bid) / mid. The backtest engine's own `pick()` is unchanged (still data order).

Replay of the live runner with this rule against the backtest with the same rule: 179 of 180 sells identical (the one difference is the last week of data), 67 rolls in both, largest equity gap 2.4%. Live replay CAGR 32.87, Sharpe 1.76, max DD -10.78.

Caveats: only 2020-26 chain data exists, so the rule's edge is measured on the same period it was chosen on (two rules tried, chosen for liquidity reasons before the run); its edge is entirely in 2020-22.

## 2026-12-13: why the live replay's Sharpe (1.76) is below the backtest's (1.84) with the same trades

The two equity curves are equal to the dollar except on single days, e.g. 2020-09-08: backtest $1,536,819, live replay $1,499,886. The $36.9k gap is the premium of the 55 calls sold the next day (55 x $6.71 x 100). In `wheel()` (engine/experiments/wheel.py:138) the signal is read at day d's close and the option is sold at the next session f with f's quote, but the cash is added inside day d's loop, so d's equity already contains a premium that is only received at f, and the new short is marked against d's close. The +roll buyback (wheel.py:97) is booked the same way, a day early. Trades, sizing and final returns are unaffected (CAGR 32.66 vs 32.87); only the daily equity path is. Because the premium tends to land on the day the stock falls (calls are sold on down days), booking it a day early smooths the curve: daily return std 1.015% backtest against 1.068% replay; without the 10 largest return gaps the Sharpes are 1.81 and 1.75.

The replay books cash on the day it is received, so its numbers are the honest ones for the final wheel: CAGR 32.87, Sharpe 1.76, max DD -10.78 (fill 0.5, tighter-spread tie-break). Every other wheel() result carries the same early booking, so Sharpe comparisons between variants are fair, but absolute Sharpes are slightly flattering. Fix (not applied: the project folder has uncommitted edits to wheel.py): add the premium and the buyback cost to cash at f, not at d.

## 2026-12-13: live runner can transmit (`--live --max USD`), with guards

`engine/live/wheel_live.py` still drafts by default (parked orders, you transmit). `--live --max <USD>` transmits, with these guards against the risks of trading unattended:
1. +roll in two steps: the new put is sold only after the buyback has filled completely; otherwise the run stops and says so (no double short).
2. Timing: `--live` refuses to run outside 15:30-16:00 New York on weekdays (the backtest fills at the close).
3. Size: puts are capped at --max USD of strike notional on top of the USD cash balance + SGOV; CAD is ignored by design (USD only).
4. Bad data: nothing trades if the spot is more than 10% from the last completed close (no QQQ day in 2020-26 tripped it in the replay).
5. Fills: every order is a limit, starting at mid and stepping to the far side of the spread (bid for a sale, ask for a buyback) over 90 seconds; the rest is cancelled and the filled count is printed. Worst case is the market-order price, never worse. Backtest cost of filling at the bid instead of mid: CAGR 32.18 vs 32.70.
6. A file named STOP in the working folder stops every run (kill switch).
7. Alerts: scheduled with cron and MAILTO, every run's output, including a failed Gateway login, is mailed.

The replay now runs the `--live` path (fake fills at the limit): 179 of 180 sells identical, 67 rolls in both, same equity as before. Not yet run against IBKR: the next step is a paper-account run (port 4002) with `--dry`, then `--live` on paper.

## Pre-market gap roll: buy the short put back at the open after a gap down (2026-12-13), rejected

Question: with Cboe's 7:30-9:25 ET session for QQQ options, should the live wheel buy its short put back before the
open when QQQ gaps down, then sell the next put on that close? Script `engine/live/gapdown.py` re-runs the final wheel
(tighter-spread ties) with that branch added. There are no intraday option quotes, so the open price is Black-Scholes at
the open spot with the higher of the contract's IV at the prior close and at that close, plus twice the prior close's
spread (fill 0.5 = mid, 0 = ask).

| gap trigger (open vs prior close) | gap buybacks | CAGR | Sharpe | max DD | 2023+ CAGR |
|---|---|---|---|---|---|
| none (final wheel) | 0 | 32.66 | 1.84 | -10.78 | 29.51 |
| -0.5% | 189 | 8.22 | 1.00 | -14.65 | 12.43 |
| -0.5% and below the sale spot | 133 | 8.93 | 1.31 | -7.35 | 12.38 |
| -1% | 73 | 12.72 | 1.13 | -17.33 | 18.89 |
| -1.5% | 43 | 17.54 | 1.49 | -16.91 | 21.63 |
| -2% | 19 | 17.56 | 1.46 | -17.55 | 22.22 |
| -3% | 10 | 17.67 | 1.45 | -17.88 | 20.96 |

(fill at the ask instead of mid changes CAGR by under 0.5 points.) Every trigger loses badly, even ten buybacks in six
years. Why: gaps down mean-revert. The buyback locks in the loss at the low (2022-02-24 opened -3.2% and closed +3.4%),
and the wheel, now flat or on a fresh put, misses the rebound that the held put or assigned shares would have caught.
The worst relative day is 2025-04-09 (+12% tariff-pause rally): the base was assigned the day before and held the
shares; the gap variant was not. Keep trading only at the close (15:30-16:00 window); no pre-market action.

## Other pre-market actions: morning put sale, gap-down hedge (2026-12-13), rejected

Script `engine/live/morning.py`, same setup as the gap roll above (final wheel, tighter-spread ties; open prices are
Black-Scholes at the open spot with the contract's IV at that close, plus twice that close's spread; fill 0.5 = mid,
0 = ask, which moves CAGR by under 0.3 point).
Morning sale: a put due at the next close is sold at that session's open instead when the open is at least g below the
signal close; the strike is re-picked at the open (same expiration, delta at the open spot nearest 0.20).
Hedge: on an open gapping at least g below the prior close while a put is short, buy the same-expiration put about
off x open spot below the short strike (a put spread to expiry) instead of buying the short back.

| variant (fill mid) | events | CAGR | Sharpe | max DD | 2023+ CAGR |
|---|---|---|---|---|---|
| none (final wheel) | - | 32.66 | 1.84 | -10.78 | 29.51 |
| morning sale, every day | all | 29.85 | 1.68 | -13.75 | 28.98 |
| morning sale, open below signal close | | 30.64 | 1.73 | -13.35 | 29.15 |
| morning sale, gap >= 0.5% / 1% / 2% | | 32.49 / 32.52 / 32.70 | 1.82 / 1.83 / 1.84 | -10.77 | 29.30 / 29.30 / 29.56 |
| hedge, gap >= 1%, 2% below | 45 | 30.96 | 1.80 | -9.75 | 28.66 |
| hedge, gap >= 1%, 5% below | 45 | 31.04 | 1.76 | -11.64 | 28.85 |
| hedge, gap >= 2%, 2% below | 9 | 31.83 | 1.85 | -12.22 | 30.34 |
| hedge, gap >= 3%, 2% below | 7 | 32.18 | 1.86 | -12.24 | 30.19 |

Selling at the open is worse than at the close (likely, not measured: QQQ drifts up from open to close, so the close sells a lower strike
risk for less premium given up; on down opens the rebound helps the close sale too). Gap-only morning sales are too rare
to matter. Hedges cost about 1-2 CAGR points; the 1% / 2% version trims max DD by one point, the rare-trigger ones gain
0.01-0.02 Sharpe on 7-9 events with a deeper DD: noise. Nothing beats close-only trading; no pre-market actions.

## Pre-market actions: sensitivity to the IV at the open (2026-12-13)

The morning prices above are Black-Scholes with the contract's IV at that day's close; the IV at the open is the one
unknown input. `engine/live/morning.py` now re-runs with that IV x 0.8 and x 1.2 (fill mid):

| variant | IV x 0.8 | IV x 1.0 | IV x 1.2 |
|---|---|---|---|
| none (final wheel) | | 32.66 / 1.84 / -10.78 | |
| morning sale, every day | 25.95 / 1.49 / -16.51 | 29.85 / 1.68 / -13.75 | **34.59 / 1.89 / -12.98** |
| morning sale, gap >= 1% | 31.84 / 1.80 / -10.80 | 32.52 / 1.83 / -10.77 | 33.09 / 1.86 / -10.80 |
| hedge, gap >= 1%, 2% below | 32.24 / **1.88 / -8.98** | 30.96 / 1.80 / -9.75 | 29.36 / 1.71 / -11.54 |
| hedge, gap >= 3%, 2% below | 32.68 / 1.90 / -11.75 | 32.18 / 1.86 / -12.24 | 31.72 / 1.82 / -12.72 |
| gap buyback, gap >= 2% | 18.99 / 1.57 / -17.37 | 17.56 / 1.46 / -17.55 | 15.96 / 1.32 / -18.32 |

(CAGR % / Sharpe / max DD %.) The gap buyback loses under every IV: rejected for good. The morning sale and the hedge
flip with the IV assumption: selling every morning wins if the open's IV is about 20% above the close's (morning IV is
often higher than the close's, before the intraday decay, but not measured here), the 1% hedge wins if it is 20% below.
Undecided without real intraday option quotes; the close stays the rule until they are checked.

## Pre-market actions on real 09:35 option quotes (2026-12-14), all rejected

The IV sensitivity above left the morning sale and the hedge undecided, so `engine/live/morning_real.py` re-runs them
on real ThetaData QQQ option quotes at 09:35 ET (1-minute quote history; 09:35 skips the opening rotation, and no
pre-market option quotes exist before Cboe's Oct 2026 session). 09:35 spot = put-call parity; the morning put is the
same expiration's put whose delta at that spot (IV from its 09:35 mid) is nearest 0.20. 201 chains, cached in
engine/live/state/q935/. The ThetaData session is single-login: another login of the same account invalidates it
("Invalid session ID"), so the script logs in again and retries.

| variant | events | CAGR mid | Sharpe mid | max DD mid | CAGR at far side | 2023+ CAGR mid |
|---|---|---|---|---|---|---|
| none (final wheel) | - | 32.66 | 1.84 | -10.78 | - | 29.51 |
| morning sale, every day | | 26.61 | 1.41 | -15.85 | 26.46 | 27.21 |
| morning sale, open below signal close | | 25.90 | 1.55 | -13.37 | 25.65 | 23.54 |
| morning sale, gap >= 1% | | 32.79 | 1.85 | -10.78 | 32.53 | 29.36 |
| hedge, gap >= 1%, 2% below | 46 | 30.53 | 1.76 | -10.62 | 30.45 | 28.21 |
| hedge, gap >= 1%, 5% below | 46 | 31.09 | 1.78 | -12.04 | 31.01 | 28.46 |
| hedge, gap >= 3%, 2% below | 7 | 32.27 | 1.84 | -11.90 | 32.15 | 30.05 |
| gap buyback, gap >= 1% | 74 | 12.55 | 1.12 | -17.51 | 12.02 | 18.35 |
| gap buyback, gap >= 2% | 19 | 17.93 | 1.49 | -17.62 | 17.33 | 21.97 |
| gap buyback, gap >= 3% | 10 | 17.99 | 1.47 | -17.57 | 17.58 | 20.59 |

Real quotes settle it: the morning IV is not rich enough. Selling every morning loses 6 CAGR points and 0.43 Sharpe
(worse than the Black-Scholes x1.0 estimate); the gap >= 1% morning sale is +0.13 CAGR / +0.01 Sharpe at mid and
-0.13 at the far side: noise. Hedges cost 0.4-2 CAGR points; the best trims max DD by 0.16 point. The gap buyback loses as
before. Trade only at the close (15:30-16:00); no pre-market or opening actions in the live script.

## Pre-market actions priced at the real pre-market QQQ price (2026-12-14, rejected)

`engine/live/morning_pm.py`, log `engine/live/state/morning_pm.log`. Same variants as the 09:35 study, but done at 08:00
or 09:00 ET inside Cboe's 7:30-9:25 options session. History has no pre-market option quotes, so each option is
Black-Scholes at QQQ's real pre-market last trade (Polygon 1-minute bars, unadjusted; 201,545 bars over 1,706 days;
the open where none traded) with that contract's IV at 09:35 (ThetaData) and its 09:35 spread x1 or x2. The gap trigger
compares the pre-market price with the prior close. ThetaData's stock bars are refused on the FREE stock tier, hence Polygon.
Base (close only): CAGR 32.66, Sharpe 1.84, max DD -10.78.

- Morning sale every day: 29.14 / 1.48 / -16.53 at 08:00, 27.86 / 1.46 / -15.85 at 09:00 (mid). Worse.
- Morning sale when pre-market is at or below the signal close: 30.74 / 1.62 (08:00), 27.18 / 1.48 (09:00). Worse.
- Morning sale only when pre-market is 1% or more below the signal close: 32.75 / 1.84 / -10.75 (08:00) and
  33.00 / 1.85 / -10.75 (09:00) at mid; at the far side of a 2x spread 32.39 / 1.82 and 32.68 / 1.83. Equal to the
  base within noise; not worth the extra step.
- Hedge (buy the put 2% of spot below the short strike) on a 1% pre-market gap: 30.49 / 1.74 / -11.92 at 08:00,
  30.49 / 1.75 / -9.76 at 09:00. The 09:00 version trims max DD by about 1 point but costs about 2.2 points of CAGR.
  3% trigger: 32.12-32.36, Sharpe 1.82-1.83. No gain.
- Gap buyback: 1% 9.65 (08:00) / 12.59 (09:00), 2% 18.48 / 16.09, 3% 18.53 / 21.19. Loses at every trigger and hour.

Conclusion unchanged: trade only at the close. IV at 09:35 stands in for the pre-market IV, which is usually higher
after a gap down; that would favour the morning sale a little and hurt the buyback and hedge more.

## 2026-12-14: new ideas on the final wheel, all rejected

Final wheel as live (QQQ, 7-day options, 0.20-delta puts, 0.50-delta calls on down+intra, +roll, exp_same, mega-cap
earnings skip, tighter-spread ties), mid fills, $1M start, 2020-03 to 2026-12. Base: CAGR 32.66, Sharpe 1.84,
max DD -10.78 (2020-22 37.09, 2023+ 29.51), 15 assignments, 160 puts.

**Rescue roll** (`engine/experiments/wheel_ideas3.py`): a put in the money at its expiry close is bought back at
intrinsic + 0.02 and next week's put at the same strike is sold on that close, instead of taking assignment, while the
close is within x of the strike. x 2%: 25.72 / 1.59 / -11.08; 5%: 24.50 / 1.64 / -14.45; 10%: 18.25 / 1.49; always:
14.68 / 1.33 / -14.13. Assignment is the wheel's edge: the shares plus the call rule catch the rebound, while a put
rolled at the same strike only collects time value.

**Put delta by realized-vol rank** (same script; 20-day vol above its 1-year median = high): high 0.25 / low 0.15:
28.72 / 1.62; 0.30 / 0.20: 27.75 / 1.45 / -21.55; 0.15 / 0.25: 21.83 / 1.48; 0.20 / 0.15: 30.32 / 1.72 / -11.97;
0.25 / 0.20: 27.88 / 1.57. A flat 0.20 is best.

**Higher put delta in deep dips** (same script; QQQ x below its 252-day high): 10% / 0.30: 29.28 / 1.53; 10% / 0.40:
31.58 / 1.46; 15% / 0.40: 30.97 / 1.54; 20% / 0.30: 30.93 / 1.72; 20% / 0.40: 33.18 / 1.70 / -10.79 (2020-22 30.73,
2023+ 34.94); 20% / 0.50: 32.51 / 1.66. The best gains 0.5 point of CAGR for a lower Sharpe and a worse first half.

**Put entry by the signal day's shape** (`engine/experiments/wheel_ideas4.py`; new put only on days passing the filter):
red day 20.41 / 1.19; down close 24.58 / 1.36; not after a +1% day 27.20 / 1.50; not after +1.5% 27.35 / 1.49;
RSI(2) < 50 24.51 / 1.37; RSI(2) < 70 28.26 / 1.52; close below 5-day mean 24.61 / 1.37; all with max DD -17.45.
Waiting breaks the resale at the expiry close (105-145 puts instead of 160) and misses the rallies' premium.

**Far calls on assigned shares between call signals** (`engine/experiments/wheel_ideas5.py`): call delta 0.05 off
signal: 21.63 / 1.30 / -17.85; 0.10: 17.09 / 1.21; 0.15: 18.11 / 1.35. The shares get called away in rebounds, which
is where the held shares earn.

## 2026-12-14: margin on the final wheel reaches 40% CAGR (`engine/experiments/wheel_lev.py`)

The final wheel (QQQ, 7-day, 0.20-delta puts, 0.50-delta calls on down+intra, +roll, exp_same, mega-cap earnings skip,
tighter-spread ties), mid fills, $208,623 start, 2020-03 to 2026-12. Puts sized on lev x cash; negative cash pays the
T-bill rate + borrow. No margin calls modelled. Yearly returns are 2020 (from March), 2021, ..., 2026.

| lev | borrow | CAGR | Sharpe | max DD | 2020-22 | 2023+ | yearly % |
|---|---|---|---|---|---|---|---|
| 1.00 | +1% | 31.42 | 1.84 | -10.45 | 35.46 | 28.53 | 59 18 27 27 12 36 39 |
| 1.10 | +1% | 34.75 | 1.84 | -11.52 | 39.51 | 31.36 | 64 20 30 30 12 40 43 |
| 1.20 | +1% | 37.71 | 1.82 | -12.19 | 42.82 | 34.07 | 70 21 33 33 13 44 47 |
| 1.25 | +1% | 39.43 | 1.81 | -12.95 | 45.15 | 35.38 | 75 22 35 34 13 45 50 |
| **1.30** | **+1%** | **40.51** | **1.81** | **-13.37** | **46.30** | **36.42** | 76 24 36 35 13 47 51 |
| 1.30 | +1.5% | 40.48 | 1.81 | -13.42 | 46.26 | 36.39 | |
| 1.40 | +1% | 44.39 | 1.79 | -14.68 | 51.39 | 39.47 | 86 25 39 38 14 51 55 |
| 1.50 | +1% | 47.16 | 1.79 | -15.66 | 55.02 | 41.66 | 92 27 42 40 15 54 59 |
| 1.50 | +1.5% | 47.09 | 1.78 | -15.76 | 54.95 | 41.59 | |

- Leverage costs almost no Sharpe (1.84 to 1.81 at 1.30x). The borrow rate barely matters, because the account
  borrows only while assigned shares are held, and that happens about 15 times in 7 years.
- The 2020 start (March bottom) flatters. From 2021, compounding the yearly returns gives about 34% at 1.30x and
  about 39% at 1.50x. 40% from 2021 on needs about 1.5x.
- Needs a margin account: a registered (TFSA / RRSP) account cannot do it. At 1.30x an assignment leaves 1.3x equity
  in QQQ and -0.3x cash, well inside Reg-T. A gap through the strikes in that state loses 1.3x the move.

## 2026-12-14: wheel on other underlyings, SPY DD benchmark, triple DD on single names (`wheel_etfs.py`, `wheel_spy_dd.py`, `wheel_triple_dd.py`)
Best wheel (down+intra +roll, 7-day, 0.20 puts, 0.50 calls), $208,623, 2020-03 to 2026-12. CAGR / Sharpe / max DD.

- ETFs: QQQ 28.5/1.54/-14 (buy-hold 17.4); XLK 8.7/0.53/-33 (bh 19.5); SMH 12.1/0.55/-38 (bh 31.1); IWM 11.1/0.74/-25. XLG, OEF: no option chains in ThetaData (T-bills only). MAGS (2023-11+): 8.4/1.12/-12 vs bh 25.9 (QQQ same span 23.5/1.51).
- Realized vol 2020-03+: QQQ 25.2, IWM 25.9, XLK 28.5, SPY 20.1, XLG 21.3, AAPL 30.8, MSFT 30.3, NVDA 53.5, TSLA 63.2. IWM has QQQ's vol but a third of its wheel result: vol is not why QQQ works.
- SPY DD score benchmark (vs itself it is 0): own 8.4/0.95/-11; **RSP 14.3/1.15/-14**; TLT 10.0/1.01; IWM 8.8/0.78; ACWI 8.4/0.81; QQQ 5.0/0.51. RSP is the right reference for SPY; still below SPY hold (~15.8) and the QQQ wheel.
- Triple DD on Mag 7 (calls when stock vs QQQ red, AND/OR QQQ vs SPY red), avg over 7 names: stock vs QQQ only 13.4/0.67/-37; either red 13.8/0.72/-33; both red 18.6/0.75/-41 (TSLA 22.9, its 2020-22 alone 39.8). Best single-name variant is "both red", far below the QQQ wheel.
- QQQ/SPY switching (`wheel_switch.py`): every rule loses CAGR vs QQQ always (vol-ratio switch 26.9/1.63/-16, 113 switches).
- Verdict: stay on the QQQ wheel. Use RSP as the DD reference if SPY is ever wheeled.
### 2026-12-14: same ratio study, signals on the raw price ratio (`RAW=1 experiments/trend_ratio.py`)
Signals from split-adjusted closes without dividends (the XLE/SPY line a chart shows); P&L still total return.
Default (dividend-adjusted ratio) numbers above reproduce unchanged.
- Switch, mean 2021+ IR vs SPY: hold -0.11; TSMOM -0.27 (was -0.31), SMA -0.22, Donchian -0.16, MACD -0.16 (was
  -0.09). Rule beats holding the ETF on 39/28/56/33% of ETFs (TSMOM/SMA/Donchian/MACD).
- Books 2007+ (SPY 10% / 0.60 / -55%): SMA 50/200x 11% / 0.71 / -40% IR -0.02, SMA 250 11% / 0.73 / -39%,
  TSMOM 189-252d 10% / 0.70 / -43%; 2021+ best SMA 50/200x 13% / 0.86 IR +0.05, TSMOM 252d IR +0.01, Donchian
  20/10 IR +0.03, RS top-1 15% / 0.56 / -48% IR +0.21. Every 2007+ IR still <= 0.
Conclusion: raw vs adjusted ratio changes IRs by a few hundredths; conclusion unchanged, no edge. Slow books keep
SPY's return with a ~15-point smaller drawdown.

## UUUU vs uranium pairs trade (2026-12-14): no edge

`engine/experiments/uuuu_uranium_pair.py`. Is UUUU (Energy Fuels) arbitrageable against uranium? There is no hard
arbitrage (UUUU is a miner + rare-earth processor, not a claim on U3O8), so this tests the statistical version.
Rolling 252d OLS of UUUU daily returns on two hedges, residual from trailing betas (no lookahead). Signal: z of the
last L residual days; trade sign x the z when |z| > k, next close. Costs: 10 bps per UUUU change + 3%/yr borrow
when short UUUU. Grid sign {reversion, momentum} x L x k, pick in-sample (pre-2023), score 2023+.

Daily return correlation with UUUU, 2023-2026: U.UN (physical uranium, USD) 0.47-0.56, URNM 0.79-0.88,
REMX 0.30-0.72, MP 0.32-0.78. In 2026 rare earths (MP 0.78) are as tied to it as physical uranium is, or more.

| hedge | R2 | residual vol | picked (IS IR) | OOS IR | grid OOS IR median | grid share > 0 |
|---|---|---|---|---|---|---|
| U.UN + REMX (2011+) | 0.05 | 69%/yr | momentum L3 k1.5 (0.89) | -0.19 | -0.12 | 44% |
| URNM + REMX (2020+) | 0.69 | 42%/yr | momentum L20 k1.0 (0.84) | -0.10 | -0.18 | 25% |

- Physical uranium barely hedges UUUU (R2 0.05): the stock is not "uranium plus noise".
- Against URNM the hedge works (R2 0.69), but the residual has no usable reversion or momentum (lag-1 autocorr -0.08
  only, gone after costs). In-sample winners flip negative out of sample.
- SPUT discount-to-NAV not tested: Sprott publishes only the current NAV, no free daily history.

## 2026-12-14: 40% CAGR without margin: QQQ final wheel + a TQQQ wheel sleeve (`engine/experiments/wheel_mix.py`)

Cash-secured only, no borrowing. TQQQ wheel = the final wheel's rules (QQQ's down+intra call signal, mega-cap earnings
skip, 7-day, +roll, exp_same) on TQQQ. $208,623 start, mid fills, 2020-03 to 2026-12. "2021+" = CAGR from 2021-01.

| variant | CAGR | Sharpe | max DD | 2020-22 | 2023+ | 2021+ |
|---|---|---|---|---|---|---|
| QQQ final wheel | 31.42 | 1.84 | -10.45 | 35.46 | 28.53 | 26.36 |
| TQQQ put 0.10 / call 0.50 | 43.05 | 1.00 | -45.40 | 58.33 | 32.88 | 32.20 |
| TQQQ put 0.10 / call 0.30 | 52.17 | 1.05 | -45.40 | 75.78 | 37.03 | 35.51 |
| TQQQ put 0.15 / call 0.50 | 38.59 | 0.92 | -49.26 | 46.65 | 33.00 | 28.86 |
| TQQQ put 0.15 / call 0.30 | 56.43 | 1.09 | -49.26 | 71.12 | 47.34 | 42.10 |
| TQQQ put 0.20 / call 0.50 | 43.08 | 0.93 | -52.21 | 22.15 | 60.37 | 33.03 |
| TQQQ put 0.20 / call 0.30 | 36.46 | 0.82 | -55.32 | 17.82 | 52.55 | |
| TQQQ put 0.25 / call 0.50 | 42.56 | 0.93 | -53.53 | 17.35 | 64.04 | 31.91 |
| TQQQ put 0.25 / call 0.30 | 32.20 | 0.77 | -65.00 | 7.13 | 54.72 | 18.73 |
| 80% QQQ / 20% TQQQ (0.15 / 0.30), never rebalanced | 38.84 | 1.40 | -20.29 | 43.95 | 35.44 | 31.91 |
| same, rebalanced each January | 36.88 | 1.54 | -14.54 | 43.03 | 32.69 | 29.78 |
| **70% / 30%, never rebalanced** | **41.83** | **1.30** | **-24.20** | 47.87 | 37.91 | 33.94 |
| 70% / 30%, rebalanced each January | 39.50 | 1.43 | -18.79 | 46.72 | 34.68 | 31.43 |
| 60% / 40%, never rebalanced | 44.49 | 1.24 | -27.00 | 51.60 | 39.94 | 35.64 |
| **60% / 40%, rebalanced each January** | **42.07** | **1.34** | **-23.18** | 50.34 | 36.62 | 33.05 |
| 50% / 50%, never rebalanced | 46.91 | 1.20 | -29.11 | 55.18 | 41.65 | 37.10 |
| 50% / 50%, rebalanced each January | 44.58 | 1.27 | -27.56 | 53.92 | 38.51 | 34.63 |

- 40% without margin is reachable with a 30-40% TQQQ sleeve, at about twice the drawdown (-19 to -24) and a Sharpe of
  1.30-1.43, against 1.30x margin on QQQ alone: 40.51 / 1.81 / -13.37. Margin is the better way to 40%.
- The TQQQ sleeve's settings were picked in sample (best Sharpe), and neighbouring deltas swing from 32% to 56% CAGR
  with -45% to -65% drawdowns. The sleeve's result is fragile; treat the mixes as an upper estimate.
- From 2021 no mix here reaches 40% (best 37.10 at 50 / 50).

### 2026-12-14: seasonality, SPY/QQQ calendar effects and sector month-of-year rotation (`experiments/seasonality.py`)

yfinance total-return closes, SPY 1993+, QQQ 1999+, 9 SPDR sectors 1999+. SPY by calendar month: Nov +2.29% (t 3.1),
Apr +2.00% (t 2.5), Jul +1.42% (t 2.2), Sep -0.47% (t -0.6, only negative month); month-mean correlation 1993-2009 vs
2010+ 0.35, so only Nov/Apr strong and Sep weak are stable. Halloween (Nov-Apr vs May-Oct): SPY 14.7% vs 8.9%/yr, diff
t 0.9; QQQ 13.6% vs 13.2%, none; 2010+ May-Oct still 12% (SPY) / 19% (QQQ), so selling in May costs return.
Turn of month (last + first 3 days): SPY 8.1 vs 3.8 bps/day, QQQ 10.9 vs 4.0 (19% of days carry 33-39% of return),
weaker 2010+ (7.7 vs 5.1, 10.8 vs 6.6); the one effect that persists, but every day is still positive, so no exit rule.
Sectors, excess vs SPY by month: 3 of 108 cells |t|>2 (chance ~5); cell correlation 1999-2012 vs 2013+ -0.14.
Tradeable test, hold top-k sectors by prior-years same-month excess, scored 2010+: top 1 -5.8%/yr (IR -0.40), top 3
-4.5%/yr (t -2.3); the bottom picks beat SPY: seasonal sector patterns reverse. No edge; nothing changes the wheel.

### Single-stock techniques: puts only / IV-RV filter / put spread (2026-12-14): none beats the QQQ wheel
engine/experiments/wheel_stocks.py, 10 names, final wheel vs (1) puts only, hold shares or sell on down50, (2) sell only when 30d IV / 20d RV > 1.0 or 1.2 and skip own earnings, (3) 10% put spread, 1+2+3. All 2020-03..2026-12 (cagr / sharpe / max dd).
| name | final wheel | best other | buy-hold |
|---|---|---|---|
| QQQ | 31.31 / 1.83 / -9.56 | put spread 30.76 / 1.78 / -10.64 | 17.40 / 0.76 / -35.62 |
| AAPL | 5.26 / 0.43 / -25.87 | puts only hold 17.07 / 0.72 / -33.21 | 25.03 / 0.88 / -33.43 |
| MSFT | 12.72 / 0.71 / -17.45 | puts only hold 16.17 / 0.65 / -37.32 | 14.81 / 0.61 / -37.56 |
| NVDA | 17.85 / 0.69 / -34.07 | puts only hold 55.28 / 1.10 / -65.52 | 53.86 / 1.07 / -66.36 |
| AMZN | 7.31 / 0.55 / -17.25 | IV/RV > 1.2 7.64 / 0.94 / -13.06 | 15.06 / 0.57 / -56.15 |
| META | 2.34 / 0.22 / -34.59 | puts only hold 16.10 / 0.58 / -72.20 | 20.34 / 0.64 / -76.74 |
| GOOGL | 18.38 / 1.04 / -25.66 | IV/RV > 1.0 21.12 / 1.30 / -13.73 | 22.18 / 0.77 / -44.32 |
| AVGO | 33.39 / 1.11 / -29.13 | 1+2+3 6.09 / 1.41 / -5.17 | 44.92 / 1.05 / -41.48 |
| AMD | 11.86 / 0.53 / -51.39 | puts only hold 41.14 / 0.89 / -64.75 | 38.04 / 0.84 / -65.45 |
| TSLA | -2.08 / 0.07 / -58.24 | puts only hold 34.87 / 0.80 / -72.67 | 33.44 / 0.77 / -73.63 |
- IV/RV medians 1.02-1.14 (QQQ 1.16): single-stock options carry less premium than QQQ's, and the wheel caps the trend that makes these names worth owning.
- "Puts only, hold shares" = buy-hold with a small put premium on top: same return, same drawdown. Down50 exit cuts dd but kills return. IV/RV filter helps GOOGL / AMZN Sharpe only; inconsistent across names. Put spread never helps.
- No single-stock technique is consistent; stay with the QQQ wheel.

### Long straddles around earnings (2026-12-14): refuted, earnings vol is overpriced
engine/experiments/straddle.py, ATM straddle at the ask, out at the bid, 9 names + QQQ control. Return on premium n / mean / median / win.
- Run-up (buy 5 sessions before, sell day before report): 252 / -3.3% / -6.6% / 33%.
- Through the report: 252 / -7.7% / -25.4% / 37%. Both: -4.1% / -20.4%.
- Always-on monthly control: 825 / +2.3% / -14.5% / 39%, book swings +92% to -83% by year (lottery, no edge).
- Consistent with the wheel: selling premium is the edge, buying it loses.

### Wheel idle cash in QQQ overnight (2026-12-14): refuted, idle nights are the bad nights
engine/experiments/wheel_overnight.py. On days with no assigned shares (53%), add w x QQQ close->open return on top of the wheel (margin account; costs per side).
| overlay | all | IS | OOS |
|---|---|---|---|
| final wheel | 31.31 / 1.83 / -9.56 | 33.20 / 1.91 / -9.11 | 29.66 / 1.76 / -9.56 |
| + 0.5x overnight, 1 bp/side | 27.18 / 1.46 / -16.77 | 28.18 / 1.45 / -16.77 | 26.65 / 1.50 / -16.66 |
| + 1.0x overnight, 1 bp/side | 22.70 / 1.07 / -26.76 | 22.75 / 1.02 / -26.76 | 23.37 / 1.18 / -24.91 |
| + 0.5x intraday (control), 1 bp/side | 25.71 / 1.36 / -18.67 | 27.70 / 1.41 / -18.67 | 23.90 / 1.33 / -14.31 |
- QQQ overnight averages +5.0 bp, but -2.3 bp on the wheel's idle nights vs +13.1 bp on nights it holds shares: idle = after the down+intra exit, so the wheel already owns the good overnights.

### Pre-ex-dividend run-up book (2026-12-14): small real excess, dilutes the wheel
engine/experiments/div_runup.py. 36 payers held close E-11 -> close before ex, equal weight, 10 bps a side, avg 5.7 names.
| book | all | IS | OOS |
|---|---|---|---|
| div run-up book | 20.76 / 0.97 / -24.55 | 23.94 / 0.99 / -24.55 | 16.64 / 0.95 / -18.20 |
| equal weight same 36 (control) | 16.71 / 0.91 / -27.69 | 16.59 / 0.80 / -27.69 | 16.83 / 1.22 / -16.30 |
| 20% run-up + 80% wheel | 29.51 / 1.77 / -10.39 | 31.71 / 1.80 / -9.57 | 27.28 / 1.77 / -10.39 |
- Excess over the control ~+4 pt/yr, IR 0.64 all, 0.89 IS, 0.38 OOS (fading). Corr 0.53 to the wheel: lowers CAGR and Sharpe in the mix. Not adopted.

### Laddered wheel / start-date sensitivity (2026-12-14): no ladder benefit; Sharpe 1.83 is near the lucky end
engine/experiments/wheel_ladder.py, $10M (rounding-free), 5 tranches whose first put waits 0..4 sessions.
| tranche / ladder | all | IS | OOS |
|---|---|---|---|
| start +0 | 32.37 / 1.82 / -10.09 | 34.36 / 1.89 / -9.68 | 30.63 / 1.75 / -10.09 |
| start +1 | 30.18 / 1.58 / -17.63 | 30.47 / 1.50 / -17.63 | 30.61 / 1.75 / -10.09 |
| start +2 | 31.03 / 1.64 / -13.84 | 31.99 / 1.60 / -13.84 | 30.59 / 1.75 / -10.08 |
| start +3 | 30.81 / 1.63 / -15.12 | 31.62 / 1.58 / -15.12 | 30.56 / 1.75 / -10.07 |
| start +4 | 33.05 / 1.85 / -10.10 | 35.57 / 1.95 / -9.70 | 30.64 / 1.75 / -10.10 |
| ladder of 5 | 31.52 / 1.72 / -11.40 | 32.84 / 1.72 / -11.40 | 30.61 / 1.75 / -10.09 |
- Tranches lock onto the same expiry cycle (identical OOS): a ladder does not diversify; laddering would need different expiry weekdays forced.
- Robustness warning: 2020-23 path depends on the start day. Median tranche 31.0 / 1.64 / -15.1; quote ~31 / 1.65-1.75 / -11..-17 as the honest range, not 1.83 / -9.6.

### 2026-12-14: six new option ideas (`gex_regime.py`, `weekend_theta.py`, `dispersion.py`, `panic_putwrite.py`, `vix_etp.py`, `event_straddles.py`)

All at bid/ask (sell at bid, buy at ask), settled at intrinsic unless stated, SPY/QQQ ThetaData EOD chains 2020-03..2026-12. IS <=2023, OOS 2024+. None beats QQQ buy-hold or the wheel.

1. Dealer GEX (OI x BS gamma x 100 x S^2 x 1%, calls +, puts -, <= 60 DTE, / 20d $vol). A real vol signal: next-day |ret| SPY 1.02% when GEX<0 vs 0.56% when GEX>0, QQQ 1.37 vs 0.79; Q1 -> Q5 monotonic. Trading it (1-3DTE, else 7DTE, non-overlapping, % of spot per trade): sell QQQ straddle every day -0.011 (t -0.3); only GEX>0 +0.071 (t 2.2; IS +0.127, OOS +0.030 t 0.8); QQQ 0.20 strangle GEX>0 +0.039 (OOS +0.003); SPY straddle GEX>0 +0.047 (OOS +0.052 t 1.8). Buying vol when GEX<0: t < 1.3, the higher vol is priced. Edge small, QQQ gone OOS. Candidate only as a short-put entry filter on the wheel (untested).
2. Weekend theta (sell at one close, buy back next close, delta-hedged at entry). At mid real: gap>1d +0.03..+0.055% of spot, t 2-4; 1-day gaps ~0. At quotes +0.02% (t <= 1.6), at most +1.4%/yr at 1x notional, below T-bills, naked tail risk. No edge.
3. Dispersion, monthly ~30 DTE short QQQ ATM straddle vs long ATM straddles on top-10 names, equal vega, 61 trades: mid +0.26% of QQQ spot (t 0.9), at quotes -0.04 (11 spreads cost 0.6%); reverse -0.56; top-tercile implied corr (n 5) -0.78. No edge.
4. Short VIX ETP, filter VIX < 50d avg and VIX < VIX3M (on 59% of days), 2019-06+. CAGR/Sharpe/DD: short VXX always 4.2/0.45/-88; filtered 18.0/0.63/-56 (IS 34.5/0.94/-45, OOS -3.7/0.06/-56); SVXY filtered 10.6/0.60/-32 (OOS 1.1). VXX bear call 0.30/0.10 30DTE: filtered +1.6% of risk (t 1.6; IS +4.0, OOS -2.7), always -1.8. No edge, OOS negative (Aug 2024, Apr 2025).
5. FOMC/CPI one-night ATM straddle (close before -> event close), % of premium: QQQ FOMC mid +2.9 (t 0.6), long -1.1, short -7.2; CPI mid +0.1; SPY similar; control nights mid ~0. Events fairly priced; IS/OOS signs flip. No edge. Dates hardcoded (FRED/BLS unreachable), no 2026 CPI.
6. Panic put-write, 30DTE cash-secured, T-bills when idle. CAGR/Sharpe/DD all: SPY buy-hold 14.6/0.76/-29; SPY 0.20d always 8.2/0.84/-17; 0.30d VIX>30 6.1/0.70/-20 (invested 23% of days, mostly T-bill yield); SPY -10% trigger 2.8/0.33/-21 (sells into falls). QQQ the same picture. No edge beyond the always-on put-write = beta.

- Buy-back rule after a crash (2026-12-14, backend/buyback_rule_study.py, on UUUU's "when can I buy back in"): setup close
  >= 50% below its 252-session high; 12 uranium/rare-earth names + ETFs, EODHD daily 2007-2026, one trade per 63 sessions.
  12m mean / median / share up, all names: any setup day +31% / -1% / 44% (n 216); early (green DD + RSI x up SMA14, 3d)
  +31% / -2% / 44% (n 101); safe50 (+ close > SMA50) +7% / -14% / 40%; safeW (+ weekly DD green) +10% / -10% / 44%.
  Avg deepest drop in the 6 months after entry -28..-34% for every rule. Parked exit (red DD + RSI x down) wins 29-32%.
  UUUU alone (since 2007): early n 22, 12m median -21%, 9/21 up, parked exit -1% avg, 3/22 wins; any day 12m median -20%.
  Means are carried by a few rebounds (2010, 2020). VERDICT: DD/RSI timing adds nothing after a crash; confirmation entries
  are worse. Don't use it to time buy-backs in uranium/rare-earth names.
## 2026-12-14 — Flagship capacity fixes (COST_LAB=flagship + COST_EXEC / COST_CAP / COST_MINDVOL / COST_BREADTH)

Same cost model as the entry above: half-spread + square-root impact, σd 3%. Net CAGR / Sharpe by AUM:
| Variant | $1M | $5M | $10M | $50M | $100M | $500M |
|---|---|---|---|---|---|---|
| baseline (1-day fill) | 53.4% / 1.40 | 42.0 / 1.17 | 33.9 / 1.00 | 4.2 / 0.28 | -14.0 / -0.25 | -63.5 / -2.27 |
| work orders over 3 days | 57.5 / 1.47 | 50.7 / 1.34 | 45.7 / 1.25 | 26.3 / 0.83 | 13.4 / 0.52 | -29.2 / -0.76 |
| work orders over 5 days | 58.8 / 1.50 | 53.4 / 1.40 | 49.5 / 1.32 | 33.9 / 1.00 | 23.2 / 0.76 | -14.0 / -0.25 |
| cap position at 5% of ADV, excess in the sector ETF | 54.3 / 1.42 | 35.7 / 1.15 | 28.3 / 1.04 | 20.6 / 0.93 | 19.2 / 0.91 | 18.8 / 0.90 |
| min $vol $20M (gross 43.0% / 1.17) | 34.7 / 1.00 | 27.6 / 0.85 | 22.5 / 0.74 | 3.0 / 0.25 | -9.7 / -0.11 | -49.4 / -1.62 |
| 3 picks/sector (gross 50.3% / 1.31) | 40.4 / 1.12 | 31.8 / 0.94 | 25.8 / 0.81 | 2.8 / 0.24 | -11.9 / -0.18 | -55.3 / -1.88 |
| all four combined (gross 36.2% / 1.04) | 31.5 / 0.94 | 26.3 / 0.88 | 20.6 / 0.78 | 17.3 / 0.77 | 17.8 / 0.82 | 19.2 / 0.90 |

- Multi-day execution is the biggest lever: with 5 days, $10M keeps a 1.32 Sharpe and $50M ≈ SPY+. Caveat: the model doesn't charge for the price drifting while an order is worked, so these rows are optimistic.
- The ADV cap keeps a Sharpe of about 0.9 at any size, because large books become a sector-ETF book. Book check: the trace reproduces the engine total exactly (17,538%). The same weights held in the sector ETFs give 433% (no ETF-nan months). That is far above the equal-weight ETF-only result (78%), so the conviction weighting and the stock filters also pick better ETFs. ETF trading cost is ignored.
- Raising min $vol to $20M and holding 3 picks/sector both cut the gross edge more than they save in costs. Rejected.
- Practical plan: about $1–5M runs the flagship as-is with orders worked over 3–5 days. Beyond that, add the 5% ADV cap with ETF overflow.

## 2026-12-14: triple DD as a swing signal on shares (`engine/experiments/swing_triple_dd.py`)
Hold a Mag 7 name while its DD score vs QQQ is green AND QQQ's vs SPY is green, else T-bills. Signal at d's close, traded at d+1's close, 5 bp per side, 2020-03 to 2026-12. Equal-weight basket of the 7 (idle slots in T-bills). CAGR / Sharpe / max DD / % time invested.

| signal | basket | avg per name |
|---|---|---|
| both green | 18.2 / 1.17 / -15.2 / 31% | 16.6 / 0.69 / -30.5 |
| stock vs QQQ green | 18.3 / 0.97 / -27.5 / 54% | 15.3 / 0.52 / -44.0 |
| QQQ vs SPY green | 27.3 / 1.12 / -25.0 / 56% | 24.9 / 0.86 / -35.5 |
| buy-hold | 31.3 / 1.02 / -49.5 | 26.4 / 0.76 / -55.5 |

QQQ buy-hold 17.4 / 0.76 / -35.6; QQQ wheel 28.5 / 1.54 / -13.6.
- The QQQ-vs-SPY leg does the work; the stock-vs-QQQ leg adds nothing alone and halves CAGR when combined, cutting DD to -15.
- Caveat: the Mag 7 is a hindsight list (their 2020-26 run is known), so buy-hold and every variant are flattered.
- Verdict: no swing edge over the QQQ wheel (Sharpe 1.17 vs 1.54, CAGR 18 vs 28.5). The "QQQ vs SPY green" filter is a drawdown cut, not alpha.
### 2026-12-14 (batch 2): GEX on the wheel, pinning, OPEX week, hedged VRP leads (`wheel_gex.py`, `pinning.py`, `opex_week.py`, `hedged_vrp.py`)

1. GEX on the final QQQ wheel (31.31 / 1.83 / -9.56; IS 33.20 / 1.91, OOS 29.66 / 1.76). No put when QQQ GEX < 0: 8.66 / 0.82 / -13.69; SPY GEX: 5.52 / 0.62; put 0.10d when GEX < 0: 16.12 / 1.41 / -9.14; put 0.30d when GEX > 0: 29.46 / 1.69 / -12.61; lev 1.2 when GEX > 0: 32.07 / 1.82 / -10.81 (leverage, not edge); skip bottom quintile: 24.19 / 1.47. GEX < 0 on 57% of sessions and those are the richest puts: the wheel earns its return there. Not adopted. `gex_regime.py` refactored to expose `gex_series(bt, tk)`.
2. Pinning / max pain, 12 tickers (SPY QQQ IWM + 9 megacaps), weekly expiries 2020-26, entry Mon/Wed of expiry week: expiry close is no nearer the max-pain / max-OI strike than the mirror strike (index -0.10 / -0.16, singles +0.003 / -0.004 % of spot). Call fly at max-OI, 1% wings: mid ~0 = mirror fly; at quotes -0.18..-0.32 (t -24..-40). No edge.
3. OPEX week, Polygon bars 2017-2026: SPY week returns OPEX week -0.24 (t -1.0), week after +0.42, others +0.38; 2017-19 opposite sign. Short 7DTE 0.20d put (% of spot per trade): SPY always +0.100 (t 2.5), OPEX week -0.031, week after +0.201 (IS +0.182, OOS +0.225); QQQ always +0.160, OPEX week -0.035 (OOS -0.265), week after +0.277. Week-after vs others t ~1.2. Lead: skip OPEX-week puts on the wheel.
4. Delta-hedged VRP (~30 DTE, daily hedge, 1 bp per hedge, sell at bid), 13 ETFs: IWM straddle monthly net +0.26% of spot (t 1.77; IS t 0.5, OOS t 2.3), first of 13 on t; mean net across ETFs -0.2..-0.75; sector SPDRs deeply negative after spreads. Best of many, not an edge.
5. Skew top tercile (expanding, 2020-09+): hedged short 25d put SPY +0.26 (t 2.3; IS +0.31 t 3.7, OOS +0.17 t 0.6), QQQ +0.23 (t 1.5; OOS +0.15); all-days ~0; risk reversal fails OOS. Lead: richer put skew = better put sale; test on the wheel.

### 2026-12-14: OPEX-week and skew filters on the final QQQ wheel (`wheel_opex_skew.py`)
Base 31.31 / 1.83 / -9.56 (IS 33.20 / 1.91 / -9.11, OOS 29.66 / 1.76 / -9.56). Cells all | IS <=2023 | OOS 2024+ | 2022.
| | all | IS | OOS | 2022 |
|---|---|---|---|---|
| no put covering OPEX (28% of sessions) | 17.04 / 1.31 / -14.10 | 17.34 / 1.54 / -8.25 | 17.31 / 1.16 / -14.10 | +17.6 |
| put 0.10d covering OPEX | 24.46 / 1.77 / -9.71 | 21.18 / 1.91 / -7.60 | 29.62 / 1.76 / -9.71 | +26.0 |
| put 0.30d week after OPEX | 31.02 / 1.79 / -10.51 | 32.80 / 1.87 / -9.26 | 29.52 / 1.72 / -10.51 | +24.6 |
| skew top tercile 0.30d, bottom 0.10d | 27.43 / 1.56 / -17.69 | 27.50 / 1.57 / -17.69 | 28.13 / 1.58 / -12.12 | +14.1 |
| skew top lev 1.2, bottom 0.10d | 29.60 / 1.75 / -10.54 | 28.95 / 1.74 / -10.54 | 31.22 / 1.81 / -9.56 | +19.6 |
| skew bottom tercile: no put | 23.26 / 1.44 / -17.02 | 20.66 / 1.30 / -17.02 | 27.48 / 1.66 / -11.95 | -4.3 |
| OPEX 0.10d + skew lev (picked after seeing rows) | 24.21 / 1.78 / -9.80 | 19.57 / 1.91 / -7.26 | 31.33 / 1.82 / -9.80 | +21.3 |
- The per-trade OPEX-week result does not carry to the wheel: a skipped put is idle cash and delays the cycle. Cutting puts when skew is cheap (45% of days) hurts. None better in both halves; the wheel stays as is.

### When to use margin vs SGOV on the final wheel (2026-12-14): no timing rule beats constant leverage
engine/experiments/wheel_margin.py. Puts sized on 1.5x cash when a condition holds, 1.0x (rest in T-bills) otherwise, vs constant leverage. all | IS | OOS.
| rule | all | IS | OOS |
|---|---|---|---|
| constant 1.0x | 31.31 / 1.83 / -9.56 | 33.20 / 1.91 / -9.11 | 29.66 / 1.76 / -9.56 |
| constant 1.2x | 37.27 / 1.80 / -12.28 | 39.58 / 1.88 / -11.24 | 35.26 / 1.73 / -12.28 |
| constant 1.3x | 40.37 / 1.79 / -13.71 | 42.98 / 1.89 / -11.94 | 38.09 / 1.71 / -13.71 |
| constant 1.4x | 43.32 / 1.78 / -14.83 | 46.29 / 1.88 / -13.05 | 40.67 / 1.69 / -14.83 |
| constant 1.5x | 46.99 / 1.77 / -16.05 | 50.67 / 1.86 / -13.57 | 43.58 / 1.68 / -16.05 |
| 1.5x when VIX > 20 | 43.33 / 1.74 / -14.40 | 46.12 / 1.81 / -12.26 | 40.64 / 1.66 / -14.40 |
| 1.5x when QQQ < 200d SMA | 38.18 / 1.75 / -13.27 | 37.70 / 1.84 / -12.29 | 39.66 / 1.69 / -13.27 |
| 1.5x after a down week (5d < -2%) | 38.25 / 1.70 / -14.44 | 41.07 / 1.81 / -10.98 | 35.49 / 1.59 / -14.44 |
| 1.5x when QQQ > 10% off 52w high | 36.99 / 1.75 / -13.26 | 38.42 / 1.87 / -12.26 | 35.94 / 1.64 / -13.26 |
| 1.5x unless down+intra signal | 45.72 / 1.78 / -15.68 | 48.65 / 1.89 / -11.81 | 43.21 / 1.68 / -15.68 |
| 1.5x when VIX/VIX3M < 1 | 40.52 / 1.83 / -13.63 | 44.10 / 1.94 / -13.63 | 37.15 / 1.74 / -12.47 |
| 1.5x when QQQ > 200d SMA | 36.22 / 1.83 / -13.79 | 39.31 / 1.97 / -13.79 | 33.45 / 1.70 / -12.59 |
| 1.5x when QQQ within 5% of 52w high | 35.31 / 1.82 / -13.86 | 38.27 / 1.92 / -13.86 | 32.69 / 1.73 / -11.79 |
- Matched on max drawdown, every rule is at or below the constant line: VIX > 20 = constant 1.4x (43.3 / -14.4 vs 43.3 / -14.8); fear-time rules (below 200d, down week, off highs) earn per day of margin but carry the drawdown of a bigger constant lever; calm-time rules (above 200d, near highs, contango) cut return more than drawdown.
- Answer: no good time. If margin, use a constant level picked by the drawdown accepted (1.2x ~ -12%, 1.5x ~ -16%, before the start-date sensitivity of wheel_ladder.py, which adds several points); otherwise 1.0x with the rest in SGOV.

## 2026-12-14: each ETF timed alone by its DD score vs SPY (`engine/experiments/swing_etf_dd.py`)
Hold the ETF while its DD score (isortino vs SPY) is green, else T-bills. Signal at d's close, traded at d+1's close, 5 bp per side, 2020-03 to 2026-12. Green-timed vs buy-hold, CAGR / Sharpe / max DD:
- Helps: QQQ 19.1/1.00/-22 vs 17.4/0.76/-36; XLK 20.2/0.95/-25 vs 19.5/0.77/-34; XLF 14.6/1.00/-20 vs 10.3/0.53/-37; IWM 9.7/0.64/-32 vs 8.6/0.45/-34; XLY, XLRE about even on CAGR with smaller DD.
- Hurts: XLV -7.5 CAGR, XLP -8.0, XLU -6.7, XLB -9.7, XLI -6.7, XLE -6.3, DIA -7.4, SMH -2.6 (28.5 vs 31.1). Defensives and cyclicals lose 6-10 pts a year.
- Equal-weight basket of the 15: 9.3/0.92/-11.8 vs 12.8/0.71/-31.0 (Sharpe up, CAGR -3.5).
- Invested ~47-62% of the time. CAGR better on 6 of 15, Sharpe better on 9 of 15.
- Verdict: a drawdown cut on growth/tech ETFs, not an edge; for others it removes return. No use next to the QQQ wheel (28.5/1.54/-14).

## 2026-12-14: four more option ideas on the Mag 7 (`engine/experiments/mag7_options.py`), all refuted
ThetaData EOD closing bid/ask, 2020-2026, sell at the bid / buy at the ask, IS < 2024, OOS 2024+.
1. **Option signals as a stock picker (xsec)**: weekly, rank the 7 by put skew (25d put IV - ATM IV), ATM call-put IV
   spread (Cremers-Weinbaum) and IV/RV; next week's return (d+1 to d+6 close, no costs) vs equal weight.
   Lowest skew: +0.47%/wk vs EW (t 1.8), IS +0.67 (t 2.1) but OOS +0.19 (t 0.4); top-bottom OOS +0.10 (t 0.2).
   Call-put spread -0.06 (t -0.3); IV/RV +0.01 (t 0.05). The skew effect fades out of sample.
2. **Cross-sectional VRP (vrp)**: daily-hedged short ATM ~30 DTE straddle, weekly entries, 1 bp hedge cost.
   All names -0.32% of spot per trade (t -2.5; mid -0.08), every name negative. Highest IV/RV -0.27, lowest -0.27,
   IV/RV > 1.2 -0.24; no-earnings windows -0.30. Single-name vol is not overpriced, even before the spread.
3. **Calendars by term structure (cal)**: short ~30d / long ~58d ATM straddle, held 10 sessions, split by next report.
   Every bucket loses ~1% of spot per trade at bid/ask (t -2 to -16); mid ~0. Inverted with no report:
   mid +0.09, net -1.06. Back-month single-name spreads eat it.
4. **Covered calls gated by IV rank (cc)**: shares + 25d ~30 DTE call, cycle returns, mean of 7 names:
   buy-hold 23.0 / 0.72 / -49; always sell 15.8 / 0.68 / -44; IV rank > 0.5 22.3 / 0.77 / -45; > 0.7 23.3 / 0.77 / -47;
   > 0.9 23.5 / 0.74 / -49. Gating only removes the always-sell drag; no gain over holding (and far below the QQQ wheel).
   (cycle CAGR per name 2020-09+: NVDA 49, TSLA 27, AAPL/GOOGL 23; Mag 7 is a hindsight list.)
Verdict: none tradable. Only lead: low put skew picks the next-week winner in-sample, gone in 2024+. Wheel unchanged.

## 2026-12-14: always-invested DD rotation, QQQ / SPY / sectors (`engine/experiments/rotate_dd.py`)
Universe QQQ + 11 SPDR sectors, DD score vs SPY. Hold the top 1 or top 3 green by score (equal weight); when fewer are green, the rest goes to QQQ or SPY (never T-bills). Daily or weekly (Friday) rebalance, signal at d's close traded at d+1's close, 5 bp per side, 2020-03 to 2026-12. CAGR / Sharpe / max DD / trades per year:
- top 1: daily 6.4/0.38/-26 (60/yr), weekly 9.1/0.48/-32 (31/yr), same with either fallback.
- top 3: daily 12.4/0.67/-24 (105/yr); weekly 17.2/0.86/-25 (QQQ fallback), 17.5/0.87/-25 (SPY fallback), 42/yr.
- QQQ buy-hold 17.4/0.76/-36; SPY 13.0/0.71/-29.
- Verdict: best (top 3 weekly) ties QQQ buy-hold on CAGR with a smaller DD, ~10 pts below the QQQ wheel (28.5/1.54/-14). Top 1 loses badly: too much whipsaw. No edge.
- RSI added to the rotation (weekly; top 1 / top 3, QQQ fallback): skip RSI(14)>70: 13.1/0.63/-30 / 16.4/0.84/-25; green DD, lowest RSI(14): 4.1/0.29/-51 / 7.2/0.43/-29; DD + DD-RSI above its signal: 6.4/0.38/-33 / 13.5/0.71/-25. Plain DD 9.1 / 17.2. Daily is worse in every case. Only the RSI>70 skip helps top 1 (9.1 -> 13.1), still below SPY hold; nothing beats QQQ buy-hold (17.4). Refuted.
- Heikin Ashi added (eligible only if HA trend up: `weekly_ha` n=4 or `weighted_ha` n=10 > 0 on adjusted OHLC; weekly rebalance, top 1 / top 3): weekly HA 16.2/0.73/-33 / 16.2/0.82/-25; daily HA 15.1/0.71/-22 / 17.0/0.87/-22; + skip RSI>70 with weekly HA 16.1/0.74/-27 / 14.2/0.74/-26; with daily HA top 3 16.2/0.84/-23. HA fixes top 1 whipsaw (9.1 to 15-16) and trims DD ~3 pts on top 3, but no CAGR gain: best (DD + daily HA top 3 weekly 17.0/0.87/-22) still ties QQQ buy-hold (17.4/0.76/-36), ~11 pts below the QQQ wheel. Daily rebalance worse in every case. No edge.
- HA as the ranking (pick highest HA trend; weekly rebalance, top 1 / top 3): green DD ranked by weekly HA 13.2/0.65/-29 / 14.1/0.76/-25; by daily HA 14.7/0.72/-28 / 12.3/0.68/-29. HA alone, no DD: weekly HA 11.6/0.57/-31 / 14.9/0.74/-29 (weekly HA has few distinct values, ties send 34-78% to the QQQ fallback); daily HA 16.6/0.77/-30 / **18.6/0.94/-21** (2020-22 14.6, 2023+ 21.8 vs QQQ 7.6 / 25.3). Best rotation so far: daily HA top 3 weekly beats QQQ buy-hold by 1.2 CAGR with 14 pts less DD, all from 2020-22; lags QQQ since 2023; still ~10 pts below the QQQ wheel. Daily rebalance of daily HA collapses (5-8 CAGR): whipsaw. Not an edge over the wheel.
- Earlier entry for daily-HA top 3 (rotate_ha.py; CAGR/Sharpe/DD): lookback n=3/5/7/10/15 on Fridays 16.1/14.1/16.8/18.6/15.6; same n=10 rebalanced on Mon/Tue/Wed/Thu instead of Fri 12.3/6.8/5.8/11.8 (mean of 5 weekdays ~11); every 1/2/3 days 7.9/11.0/12.5; daily with a hold-until-out-of-top-K buffer (K=4/5/6) 8.1/10.9/12.2; executing at the next open instead of next close 15.1 (Fri). Every earlier entry is worse, and the 18.6 depends on the Friday rebalance day: weekday luck, not an edge. Retract the 'best rotation' note: daily HA top 3 is ~11 CAGR on a typical rebalance day, below QQQ buy-hold.
- Staggered (5 sleeves, one rebalancing per weekday) daily-HA top 3: n=5 9.4/0.55/-27, n=10 11.0/0.63/-26 vs QQQ buy-hold 17.2/0.76/-36. Confirms the Friday 18.5 was rebalance-day luck. HA sector rotation closed.
- Rotation as a crash brake for the QQQ wheel (wheel_rot_brake.py; new puts only while the gate is on; CAGR/Sharpe/DD/2022 DD/% days puts on): base 28.5/1.54/-13.6/-10.8/100; QQQ daily HA > 0 17.7/1.35/-13.0/-8.2/64; QQQ in HA top 3 of 12 14.9/1.41/-10.2/-5.6/26; top 6 26.5/1.54/-14.2/-12.0/52; **QQQ DD vs SPY green 27.3/1.63/-14.7/-5.1/56**; DD vs RSP green 22.2/1.42/-14.6/-10.0/60; HA > 0 or DD vs SPY green 27.1/1.58/-13.4/-8.9/79. Only DD-vs-SPY lifts Sharpe (1.63) and halves the 2022 DD, at -1.2 CAGR and no better max DD (2020 crash is not caught). Candidate for a leverage-matched test against the weekly HA put gate.
- Refuted on the final wheel (wheel_dd_gate_final.py; earnings skip, exp_same): DD-vs-SPY put gate lev 1.0/1.25/1.5 = 24.6/1.57/-13.8, 30.3/1.53/-18.2, 35.8/1.50/-22.3 vs final wheel at the same max DD (lev 1.33/1.67/2.02) 41.7/1.78/-13.7, 52.4/1.76/-18.0, 63.0/1.75/-22.1. Final unlevered 31.3/1.83/-9.6: the gate even raises max DD (-13.8) and 2021 drops to 3.1% (final 1.0x 2021 ~20%). Earlier Sharpe gain was only vs the old base without the earnings skip. Do not propose it again; final wheel ungated stays.

## 2026-12-14 — Flagship per-pick factor scan + momentum pick tests (no change)
591 of 618 trace picks scored at formation. Rank IC with next-month return (H1 / H2):
6m momentum +0.16 (stable both halves; quintiles monotonic, r6m > +50% picks avg +12.6% vs ~+2.5%, median +7.5% vs +1.1%, H1 +11.6% / H2 +13.4%);
vol63 +0.11 and max21 +0.12 (H1 only); beta, size, liquidity, P/B, 52w-high distance weak.
Trace what-ifs (net of trace cost): skip r6m < -40% ≈ base (1.67); stricter cuts much worse (r6m < 0: Sharpe 1.14). Overweight r6m > 50% x2: +24,892% but Sharpe 1.63, DD -29%; all tilts lower Sharpe (fat-tail winners MVST, BBBY, MU).
Engine (new TOP5 env): pick 6m-momentum leader among sector's 5 cheapest P/B: +6,470% / 1.31 / DD -28.8%; laggard: +2,541% / 1.04. Cheapest P/B stays.
Verdict: momentum is real per pick but only usable as leverage on winners, not as a selector or filter.

## 2026-12-14 — Engine: SPY pullback half-size + leverage (margin 6%/yr applied after)
New `spy200="pullback"`: half exposure when month-end SPY < SMA50 but >= SMA200 (below 200d = rebound months, full). Env SPY200 / LEV.
| arm | total | CAGR | Sharpe | DD | halves | worst mo |
| base | +20,507% | 69% | 1.68 | -25% | +1,639% / +1,085% | -13% |
| pullback | +18,890% | 68% | **1.76** | **-18%** | +1,418% / +1,151% | -9% |
| 1.25x plain | +55,998% | 86% | 1.65 | -32% | | -17% |
| pullback + 1.25x | +52,893% | 85% | 1.73 | -23% | +2,491% / +1,945% | -11% |
| pullback + 1.5x | +140,099% | 104% | 1.71 | -28% | | -14% |
Pullback + 1.25x: more return than base at lower DD. Live Dec-31 book would be 0.5x (SPY below 50d, above 200d). Awaiting user decision.

## 2026-12-14 — Flagship adopts SPY pullback half-size rule (no leverage)
User chose "rule only, no leverage". Flagship (`CONFIG=flagship`, LIVE_PICK `_base`) adds `spy200="pullback"`:
half size when month-end SPY < SMA50 but >= SMA200; full otherwise (below 200d = rebound months, stay full).
Rebuilt trace: **+18,890%, CAGR 67.5%, Sharpe 1.76, DD -18.4%, t 5.62** (pre-rule +20,507% / 1.68 / -25%).
Pre-rule book kept as `CONFIG=flagship_nopull`. Live print + forward ledger now record `exposure`.
Dec-31 live book: exposure 1.0 (SPY 705 on 2026-12-11 is below SMA200 733, so not a pullback; Oct/Nov books were 0.5).

## 2026-12-14 — Knob sweep on flagship; adopt SI <= 20% + mktcap >= $100M; insider no edge
One-knob A/Bs via new `KW` env hook (base +18,890% / Sharpe 1.76 / DD -18.4%, halves 1.76 / 1.75):
| arm | total | Sharpe | DD | halves |
|---|---|---|---|---|
| exclude_si_pct 0.15 | +20,270% | 1.79 | -20.5% | 1.92 / 1.65 |
| exclude_si_pct 0.20 | +25,648% | 1.89 | -18.6% | 1.98 / 1.80 |
| exclude_si_pct 0.25 | +23,924% | 1.86 | -18.6% | 1.90 / 1.80 |
| small_min 5e7 / 1e8 / 1.5e8 | +19,772 / +22,248 / +21,252% | 1.78 / 1.80 / 1.78 | -18.4% | ~1.78 both |
| **SI 0.20 + small_min 1e8 (ADOPTED)** | **+26,994%** | **1.92** | -18.6% | 1.96 / 1.86 |
| min_price 1 | +15,125% | 1.70 | -18.4% | |
| top_n 13 | +5,809% | 1.64 | -25.3% | |
| min_dvol 1e7 | +7,289% | 1.51 | -30.3% | |
| ban_first_loss | +8,085% | 1.40 | -24.1% | |
| small_max 1e9 | +5,563% | 1.37 | -30.4% | |
| pb_ceiling 1.0 | +141% | 0.40 | -76.8% | |
SI rule swaps 38 picks over 2018-2026: dropped avg -0.3%/mo, replacements +2.6% (drops BBBY 2020-06 +166% and still wins).
Rebuilt flagship: +26,994%, CAGR 73.5%, Sharpe 1.92, t 6.11, reconciled. Pre-rule = `CONFIG=flagship_nosi`.
Caveat: names with no SI data pass the filter (stale SI = silent no-op live).
Insider (SEC Form 345, loaded 13,562 rows 2020-2026Q1 for 254 pick tickers): net-buy picks n=17 +7.8%, net-sell n=141 +6.0%,
no trades n=192 +5.4%, all +5.7%; flips between halves -> no edge.
Late arms (run on the NEW flagship, base Sharpe 1.92, DD -18.6%): top_n 7 +38,157% but Sharpe 1.79, DD -29.0% (halves 1.80 / 1.77) -> reject;
rebal 2 +3,305%, Sharpe 1.25, DD -24.0% -> reject. Monthly rebalance, 10 sectors stay.
SI 0.30 + $100M floor (new-flagship neighbor): +28,868%, Sharpe 1.90, DD -18.6%, halves 1.89 / 1.90 -> plateau confirmed; keep 0.20 (1.92).

## 2026-12-14 — Filling stock-less sleeves (Qatar, India, Bonds, Natural Gas): no gain
Base flagship +26,994% / Sharpe 1.92 / DD -18.6%. Empty slots (QAT, INDA, TLT, UNG have no mapped stocks) stay cash.
- proxy_etf (hold the skipped ETF): all +1,523% / 1.42; foreign +4,063% / 1.52; bond +14,370% / 1.90 / DD -17.9%; commodity +8,507% / 1.63.
- thin_fill next: identical to base (only applies to large-cap-only skips).
- SLEEVE_ADD (new hook, stock candidates for UNG/INDA): gas producers (EQT AR RRC CTRA CNX EXE CRK GPOR SD SWN CHK) +18,900% / 1.81 / DD -16.2%,
  40 added picks avg -0.7%/mo; India ADRs (IBN HDB INFY WIT RDY MMYT SIFY AZRE WNS TTM VEDL) +25,100% / 1.91 / DD -17.7%, 12 picks avg +3.1%;
  both +17,825% / 1.81. Survivor-biased lists and still no gain. Not adopted; cash in empty slots stays.
## 2026-12-14 — 40% CAGR without leverage: QQQ wheel + stock-picking flagship, two accounts (`experiments/wheel_flag_mix.py`)
TQQQ was rejected as leverage, so the extra return has to come from concentration instead. The source is the small-cap
flagship (long-only, cash account, no margin). Its monthly_net is taken from `.data/studies/flagship_history_adaptive.json`
(survivorship-corrected, 2026-12-13), minus 0.6%/month for trading costs (the COST_LAB model gives about 6-7 CAGR points
at $0.1-1M). The wheel is the final QQQ wheel from $208,623 with mid fills. Common window: 2020-04 to 2026-11, 80 months.
| flagship share | CAGR | Sharpe | max DD (monthly) | 2021+ CAGR |
|---|---|---|---|---|
| 0% (wheel only) | 30.8% | 2.09 | -6.8% | 26.2% |
| 30%, rebalanced monthly | 41.1% | 2.05 | -11.1% | 33.0% |
| 50%, rebalanced monthly | 47.1% | 1.73 | -21.3% | 36.7% |
| 50%, never rebalanced | 48.2% | 1.47 | -31.5% | 37.3% |
| 70%, rebalanced monthly | 52.4% | 1.50 | -33.0% | 39.5% |
| 100% flagship | 58.5% | 1.29 | -48.0% | 42.0% |
At 30-50% flagship, the mix clears 40% over the full window with no leverage. Measured 2021+ only, it reaches about 40%
only at 70%+ flagship. The adaptive config understates the deployed flagship (core + max_dil 0.30 + RSI>70 skip: 61.9%
gross, out-of-sample 2021+ Sharpe 1.57, net 53-60% at $0.1-1M per the COST_LAB table), but its monthly series is not
saved in .data/studies, so it was not mixed here. The flagship_history_core.json file dates from before the
survivorship fix (2026-09) and is not used. Risk: the flagship is concentrated in about 10 small caps. Its drawdown
(-48% here, -26 to -34% for the deployed config) is what replaces leverage, and capacity is about $1M.

### 2026-12-14: pre-market actions at 07:30 ET (`live/morning_pm.py`, HOURS=7.5)
Same Black-Scholes model as the 8h/9h runs: QQQ's real pre-market price at 07:30 (Polygon; 1,619 of 1,706 days had a
trade by then, the others use the prior close, not the open, to avoid look-ahead) and each contract's 09:35 IV.
Base (all at the close) 32.66 / 1.84 / -10.78.
| 07:30 action | CAGR | Sharpe | max DD |
|---|---|---|---|
| sell the put pre-market every day | 29.8-30.0 | 1.51 | -16.4 to -16.6 |
| sell pre-market only when below the prior close | 32.8-33.1 | 1.83-1.85 | -10.8 |
| sell pre-market only on a gap of 1% or more | 32.6-33.0 | 1.83-1.85 | -10.8 |
| hedge on a 1% gap (put 2% below) | 30.3-30.7 | 1.72-1.75 | -12.1 to -12.2 |
| hedge on a 3% gap | 32.3-32.4 | 1.81-1.83 | -11.0 to -11.1 |
| buy the put back on a 1-3% gap | 14.1-19.8 | 1.18-1.52 | -17.1 to -17.9 |
Ranges cover mid and far-side fills, and 1x and 2x the 09:35 spread. 07:30 is no better than 8h or 9h. The best
variant gains at most +0.5 CAGR with the same Sharpe, which is within noise. Keep everything at the close.

### 2026-12-14: sell the put at the earnings IV peak instead of skipping the window (`experiments/wheel_earn_iv.py`)
Idea: keep the mega-cap earnings skip, but allow the put on the session k before a report (k = 0 = the report day's
close; most mega caps report after the close), when IV should be highest. QQQ's 7-day ATM put IV barely rises: median
0.219 on report days, 0.215 at 1-2 sessions before, against 0.204 on other days (about +1 vol point). One mega-cap report
moves QQQ's IV very little. Final wheel from $208,623, mid fills (CAGR / Sharpe / max DD / 2020-22 / 2023+):
| variant | result |
|---|---|
| earnings skip (final) | 31.42 / 1.84 / -10.45 / 35.46 / 28.53 |
| no skip | 29.06 / 1.57 / -13.17 / 29.61 / 28.63 |
| skip, but sell on the report day | 30.44 / 1.81 / -8.59 / 32.71 / 28.58 |
| skip, but sell 1 session before | 29.11 / 1.69 / -11.02 / 31.26 / 27.54 |
| skip, but sell 2 sessions before | 33.72 / 1.88 / -10.67 / 41.31 / 28.44 |
| skip, but sell the report day at 0.10 delta | 30.42 / 1.76 / -13.85 / 31.49 / 29.42 |
| skip, but sell on NVDA's report day only | 31.33 / 1.83 / -8.80 / 35.06 / 28.66 |
Rejected. The results don't follow a pattern: k = 0 and 1 lose, k = 2 wins, and all of k = 2's gain comes from
2020-22 (2023+ is unchanged at 28.4), which looks like noise. The extra premium is about 1 vol point, too small to pay for
the gap risk. Keep the full 10-day skip.

### 2026-12-14: something better than cash in the earnings skip window (`experiments/wheel_skip_fill.py`)
Final wheel from $208,623, mid fills (CAGR / Sharpe / max DD / 2020-22 / 2023+, assignments):
| in the window | result | assigned |
|---|---|---|
| cash (final skip) | 31.42 / 1.84 / -10.45 / 35.46 / 28.53 | 15 |
| put expiring on the next report day (before the after-close report), 0.20 / 0.15 / 0.10 delta | 30.40 / 1.55 / -16.57; 29.38 / 1.58 / -16.80; 30.00 / 1.64 / -13.73 | 25 / 21 / 19 |
| 0.20 put + long put 3% / 5% / 8% lower (spread over the report) | 28.06 / 1.53; 28.48 / 1.54; 28.64 / 1.55 / -13.38 | 19 |
| pre-report put, cash-settled at expiry (as XND), 0.20 / 0.10 delta | 28.06 / 1.66 / -11.55; 29.31 / 1.75 / -10.67 | 15 (+16 / +5 settled) |
| no skip, cash-settled in the window | 28.47 / 1.61 / -13.59 / 26.08 / 29.97 | 17 (+6) |
All rejected. Even puts that expire before the report, and puts that settle in cash with no share assignment, lose. The
weeks before mega-cap reports are simply bad for short QQQ puts: the losses come in the run-up, not only from the gap on
the report. With the earlier SPY/IWM/XLV/GLD puts (2026-12-13), every short-put use of the window has now failed.
Cash stays.

### 2026-12-14: long QQQ straddle in the mega-cap earnings window (`engine/reports/qqq_earn_straddle.py`)
Every session 2020-03 on, ~7-day ATM QQQ straddle, edge = |close at expiry - strike| - premium, % spot per trade (1701
trades, 522 in the window). Long straddle in the window: -0.07 at ask, -0.04 at mid (t -0.5); 2023+: -0.01 at ask,
+0.015 at mid (t 0.17), win rate 39%. Other weeks: -0.17 at ask. Short ATM put at bid, 2023+: -0.05 in the window vs
+0.28 outside, so the put side is underpriced in the window, but the call side is overpriced by about as much and the
straddle nets zero. A long put alone would only break even after the spread. Refuted: the window is worth skipping,
not worth buying. Monthly wheel losses for reference: 14 of 81 months (17%), mean losing month -2.5%, worst -5.0%.
Short straddle at bid (same trades): window +0.01% per trade (t 0.14), 2023+ -0.04% (t -0.47); other weeks +0.09%
(t 1.7), 2023+ -0.02%. Worst single week -7.3% of spot in the window, 5th percentile -3.2%. Selling both sides in the
window has no edge either and adds gap risk on both sides. Refuted.
Sell the call at bid + buy the put at ask (risk reversal, a synthetic short QQQ) to exploit the "cheap put / rich call":
window -0.22% per trade (t -1.6), 2023+ +0.02% (t 0.13); other weeks -0.42% (t -4.6). The put-vs-call gap is not a
mispricing (put-call parity holds); it is only QQQ's drift: mean 7-day return in the window +0.24% (2023+ +0.05%) vs
+0.43% (2023+ +0.67%) in other weeks. A weaker drift in report weeks is a short-put reason to skip, not a short trade.
Refuted.

### 2026-12-14: our price-only techniques on futures and bonds (`engine/experiments/futures_bonds.py`)
Futures proxied by their ETFs (Yahoo `=F` series are unadjusted front months: every roll is a fake return), excess
return = ETF minus T-bill, Sharpe on excess returns (a long/cash switch parked in T-bills otherwise looks better: the
first run, on total-return Sharpe, showed a false +0.2..0.3 trend edge on bonds). Universe 2002+: bonds SHY IEI IEF TLT
TIP LQD HYG EMB, commodities GLD SLV USO UNG DBA DBB DBC, FX UUP FXE FXY. Walk-forward split 2016.
- A trend 4-way (TSMOM/SMA/Donchian/MACD, best parameter pre-2016, scored 2016+), timed minus buy-hold Sharpe: bonds
  -0.01..+0.07, and -0.07..-0.25 without 2022 (the whole bond "edge" is the 2022 rate shock); commodities -0.07..-0.11;
  FX +0.07..+0.18 (+0.01..+0.10 without 2022). Max DD about halved everywhere (bonds -10..-14% vs -23%), as on equities.
- A+ Heikin Ashi (`indicators.weighted_ha` > 0, daily n 1/3/5/10/20, weekly `weekly_ha` n 1/2/4/8), same walk-forward:
  timed minus buy-hold Sharpe 2016+ bonds -0.03 (-0.21 without 2022), commodities -0.11, FX -0.00 (-0.11); grid
  median -0.19 / -0.06 / -0.21. Chosen parameter unstable (d1..w8 across assets). Worst of the 5 trend rules on bonds
  and FX. Refuted.
- B multi-asset TSMOM book (sign of 252d return, 10% vol per asset): excess Sharpe 0.24 all (0.34 pre / 0.10 post),
  long-only 0.29, risk-parity buy-hold 0.19, 60/40 0.61. Corr to SPY -0.15, +4.5% in 2008, +12% in 2022, but 50% SPY +
  50% TSMOM = Sharpe 0.59, DD -29% vs 60/40 0.61 / -31%. Only the commodity sleeve earned (0.71 pre, 0.18 post).
- C cross-sectional 12-1m momentum, top 3 monthly, inverse-vol: all 0.28 pre / 0.56 post vs equal-weight 0.21 / 0.17;
  bonds 0.38 / 0.08 vs 0.53 / -0.01 (worse pre); commodities 0.02 / 0.61 vs -0.01 / 0.53. CAGR 4.8%, DD -25%. Only the
  mixed universe holds up out of sample and its absolute Sharpe is half the 60/40.
- D seasonality: 14 of 216 month cells |t| > 2 (chance ~10), first/second half correlation 0.16. Turn-of-month: only
  EMB t 2.3 (1 of 18). No edge.
- E RSI(10) < 30 / > 70, 21d forward excess return vs all days, one signal per 21 sessions: no |t| > 2 in 36 cells
  (largest LQD < 30 t -1.7). No edge.
- F DD score long/cash (flagship isortino vs SPY, and own dd_stock): Sharpe post-2016 bonds -0.19 / -0.23 vs -0.02
  buy-hold, commodities 0.17 / 0.17 vs 0.28, FX -0.33 / -0.42 vs -0.23. Lower DD, lower Sharpe. No edge.
- G flagship-style rotation (top 3 by DD score, green only else T-bills, equal weight, optional RSI(14) > 70 skip),
  excess Sharpe pre / post-2016: isortino month-end 0.37 / 0.19 (RSI skip 0.51 / 0.19, DD -28..-32%), weekly 0.27 /
  -0.16 (DD -51%); own dd_stock month-end 0.32 / 0.07, weekly 0.42 / -0.12. Equal-weight inverse-vol 0.21 / 0.17 (DD
  -16%), XS momentum top 3 0.28 / 0.55. Month-end isortino ties equal weight out of sample with twice the DD; weekly
  loses. The RSI skip helps before 2016 only. Refuted.
- Options: GLD wheel already done (below buy-hold, above). TLT/bond ETF chains not fetched (Theta terminal down). Real
  futures options: no data.
Verdict: no technique beats buy-hold or 60/40 on futures and bonds once Sharpe is measured on excess returns. Trend's
only gain is DD control (as on equities); the TSMOM book is a crisis hedge with near-zero Sharpe since 2016. Nothing
for the flagship.
### 2026-12-14: QQQ 0.20-delta 7-day put sold after a down day (`engine/reports/put_after_down.py`)
Every session 2020-03 on, put sold at the close at bid, edge = bid - payoff at expiry, % strike, by that day's QQQ move:
day < -1%: premium 0.54, edge +0.29 (n 331; 2023+ +0.21, n 162); -1..0%: +0.11; 0..+1%: +0.11; > +1%: +0.14
(2023+ +0.08 / +0.12 / +0.14). Expiry ITM rate about the same (13-18%) in every bucket: the gain is the richer premium
(IV jumps on down days), not fewer losses. Trades overlap (daily sales, 7-day hold), so the printed t values (2.7-5.8)
overstate significance by about 2x. Not tested: whether waiting for a down day to open a new put beats selling every
time the wheel is flat (cash days cost the premium).

### 2026-12-14: put delta moved by market state (`engine/experiments/wheel_delta_cond.py`)
Final wheel (rerun today: 31.31 / 1.83 / -9.56; IS <= 2023 33.20 / 1.91; OOS 2024+ 29.66 / 1.76), put delta 0.20 except
when a condition holds at the close, then 0.10, 0.30 or 0.40. Conditions: day < -1% / -2%, 5-day < -3% / -5%, 10-day < -5%,
off the all-time high > 5% / 10% / 20%, within 2% of the high. Best rows (all | OOS):
- day < -1% -> 0.30: 32.28 / 1.81 / -10.11 | 30.12 / 1.74 (+1 CAGR, lower Sharpe, deeper DD)
- off ATH > 20% -> 0.40: 32.38 / 1.71 / -10.72 | 29.85 / 1.76
- within 2% of the high -> 0.10: 30.15 / 1.84 / -8.79 | 29.06 / 1.82 (DD -0.8 for -1.2 CAGR)
- day < -2% -> 0.10 or 0.30: within 0.2 of the final wheel
Everything else loses: 5-/10-day drops and off-ATH > 5-10% cost 2-14 CAGR at 0.10 or 3-7 DD points at 0.30-0.40.
The richer down-day premium (put_after_down.py) does not survive in the wheel (likely cause, not measured: a 0.30 put sold
after a drop gets assigned more in the follow-through). Refuted: no state-based put delta beats the fixed 0.20 on Sharpe; together
with the RSI, IV rank, IV/RV and regime tests, the put delta stays fixed.

### 2026-12-14: put expiry grid, 3 DTE included (`engine/experiments/wheel_dte.py`, `wheel_dte_put.py`, `wheel_dte_starts.py`)
Final wheel with other expiries (all | IS <= 2023 | OOS 2024+, CAGR / Sharpe / max DD):
- puts and calls both moved: 2 DTE 21.80 / 1.14 / -21.94; 3 DTE 19.36 / 1.04 / -17.42; 4 DTE 25.40 / 1.31 / -15.22;
  5 DTE 16.87 / 1.00; 7 DTE (final) 31.27 / 1.83 / -10.57; 10 DTE 14.32 / 1.09; 14 DTE 20.39 / 1.24.
  3 DTE with 0.15 / 0.25 delta, 3 DTE only after a -1% day / near the high / > 10% off the high, and shorter skip
  windows (3 DTE with 5 days, 5 DTE with 7 days): all 16-28 CAGR with Sharpe 0.9-1.6. Refuted.
- puts moved, calls kept at 7: 3d 21.52, 5d 17.84, 6d 21.41, 7d 31.27, 8d 13.32, 9d 10.77, 10d 15.61, 14d 15.89 (OOS
  2024+: 20.5 / 23.0 / 18.8 / 29.6 / 17.5 / 12.6 / 21.7 / 12.4).
- restarted from 10 start dates 2020-03..2024-09: 7 DTE beats 5/6/8/9 DTE by about 7-15 CAGR from every start.
Warning, not a result: 7 DTE is a sharp, isolated peak. Neighbouring expiries trade puts with nearly the same premium
(0.39% / 0.43% / 0.46% of strike for 6 / 7 / 8 DTE, 70-80% of sales at the target DTE) yet earn 10-18 points less.
No bug found in pick/expiry handling. With only about 15 assignments in 6.8 years, which rallies are held in shares
decides the result, and paths from different start dates converge after the first assignment, so the start-date
test is not independent. Treat 31% as the lucky end: the neighbours (13-25%, median about 17%) are a more honest
expectation for the wheel; it still beats QQQ on drawdown in most rows.

### 2026-12-14: tranches with mixed put expiries or deltas (`engine/experiments/wheel_mix.py`)
3 equal tranches, calls 7 DTE, summed. $10M (rounding-free) | $208,623 (1 contract per ~$69.5k tranche), all years:
- single 7 DTE 0.20: 32.39 / 1.82 / -11.07 | 31.27 / 1.83 / -10.57
- DTE 6/7/8: 24.25 / 1.61 / -12.56 | 21.30 / 1.66 / -10.94; 5/7/9: 22.48 / 1.52 | 19.55 / 1.57; 4/7/10: 24.69 / 1.60 | 21.63 / 1.64
- DTE 7/14/21: 23.46 / 1.66 / -9.66 | 20.29 / 1.72 / -7.97 (OOS 2024+ Sharpe 1.86 | 1.99, lowest DD)
- delta 0.15/0.20/0.25: 26.77 / 1.72 / -13.87 | 22.98 / 1.75 / -12.45; 0.10/0.20/0.30: 25.62 / 1.67 | 21.96 / 1.69
- DTE 6/7/8 x delta 0.25/0.20/0.15: 23.72 / 1.63 | 20.80 / 1.71 / -10.23
A mix is the average of its tranches: no diversification gain on CAGR or Sharpe, only less reliance on the single
7-DTE path, at the cost of 8-11 CAGR if that path is real. At $208,623 contract rounding (1 contract of ~$61k per
$69.5k tranche) costs another 1-4 points. Refuted as an improvement; kept as the honest range (about 20-27%).

### 2026-12-14: put sale weekday and expiry-weekday spreads (`engine/experiments/wheel_weekday.py`)
New puts only on one weekday (7 DTE, so they expire on that weekday), all | OOS 2024+: any day (final) 31.27 / 1.83 /
-10.57 | 29.64; Mon 21.49 / 1.37 | 25.20; Tue 11.40 / 0.81 | 9.23; Wed 18.35 / 1.20 | 16.56; Thu 12.62 / 0.95 | 8.65;
Fri 20.28 / 1.30 / -17.03 | 13.45. Every fixed weekday loses: after an assignment, call-away or roll the money waits in
cash until that weekday. (Tue/Thu had no expiries before late 2022, so their pre-2023 runs use 6/8-day puts.) The
final wheel's cycle lands on Friday expiries for about half its puts anyway (76 of 160).
0.20-delta put 6-8 days out, 2023+, spread by expiry weekday (median % of mid / mean cents / median volume): Fri 2.11 /
8.3 / 1811; Mon 2.27 / 10.5 / 442; Tue 2.43 / 11.2 / 298; Wed 2.57 / 13.0 / 338; Thu 2.51 / 10.3 / 331. The regular
Friday weekly is the most liquid (4x the volume, ~0.3-0.5 pt tighter): prefer it when it is within a day of 7 DTE,
but do not wait days for it. Already close to the live tie rule (tighter spread wins between equally near expiries).

### 2026-12-14: does a QQQ drop predict the next week? (`engine/reports/qqq_after_drop.py`)
QQQ adjusted closes 2016-12..2026-12 (2504 days), forward 5-session return after a state at the close vs all days
(+0.38% mean, 11.0% of weeks down > 3%, 17.3% touch -3% at some close):
- after drops the mean next week is higher, not lower: day < -1% +0.60, day < -2% +0.75, 5d < -5% +1.39, 10d < -10%
  +3.11, RSI < 30 +3.70 (t +2.7, n 31, never down > 3%). Only RSI < 30 is significant; the rest |t| <= 1.2.
- what changes is the spread of outcomes: weeks down > 3% rise to 14-17% after a down day, 19% when > 10-20% off the
  high, 23% below the 200d SMA (stdev 4.4 vs 2.9); near the high / RSI > 70: 6-7%, stdev 2.1.
So drops predict more volatility, not more decline. The put premium already rises with that volatility (put_after_down.py:
0.54% vs 0.35-0.45% of strike after a > 1% drop), which is why no drop-based delta or skip rule beat the fixed wheel.
Short-term continuation (momentum) does not show up at a 1-week horizon on QQQ in this sample.

### 2026-12-14: put expiry weekday (`engine/experiments/wheel_expday.py`)
Sell whenever the wheel would, but only puts expiring on one weekday, nearest 7 days (calls unchanged). All | 2023+ |
OOS 2024+: any expiry (final) 31.27 / 1.83 | 28.55 / 1.87 | 29.64 / 1.76; Mon 15.68 | 22.06 / 1.59 | 23.71; Tue 10.23 |
17.19 / 1.26 | 16.30; Wed 9.68 | 12.22 / 1.10 | 9.30; Thu 12.16 | 21.64 / 1.66 | 20.95; Fri 21.64 / 1.37 | 19.04 / 1.41
| 18.58. (Tue/Thu had no expiries before late 2022; read 2023+.) Every fixed expiry weekday loses 7-16 CAGR in 2023+,
the Friday weekly included despite its tighter spread. Same pattern as the DTE grid: the exact 7-day cycle wins and
small changes to it cost a lot, so part of it is path luck. Keep "the expiry nearest 7 days, tighter spread on ties".

### 2026-12-14: put delta or margin only after a down day/week (`engine/experiments/wheel_drop_lev.py`)
All years cagr / sharpe / max dd. Base 31.31 / 1.83 / -9.56; constant lev 1.25 39.09 / 1.79 / -12.95, lev 1.5 46.99 /
1.77 / -16.05. Delta after a down day: best day < -1% -> 0.25 32.01 / 1.83 / -9.90 (OOS 2024+ 30.38 vs 29.66), 0.30
32.28 / 1.81 / -10.11; 0.35 always hurts (DD -15%); 5-day-drop triggers lose (5d < -3% -> 0.25: 28.93 / 1.69). Margin only
after a down day: day < -1% lev 1.5 34.23 / 1.85 / -11.38, lev 2.0 37.15 / 1.88 / -14.16 (OOS 39.65 / 1.80 vs constant
1.25 36.64 / 1.71); day < -0.5% lev 2.0 43.59 / 1.58 / -19.16; 5d < -3% lev 1.5 38.13 / 1.69 / -14.66; day < -2% does
nothing. At matched drawdown constant leverage earns as much or more (interpolating base/1.25: DD -11.4 ~ 35.5%, DD -14.2
~ 42%, vs 34.2 / 37.2 conditional). Sharpe gains are 0.02-0.05, noise. Conclusion: neither drop-conditioned delta nor
drop-conditioned margin beats fixed 0.20 / fixed sizing; leverage is a risk dial, not timed (same as margin-timing study).

### 2026-12-14: put on SPY instead of QQQ in some conditions (`engine/experiments/wheel_spy_cond.py`)
Final QQQ wheel; when flat, the next put goes on SPY on the condition's days (wheel `switch=`). All | IS <=2023 | OOS
2024+, cagr / sharpe / max dd: final 31.31 / 1.83 / -9.56 | 33.20 / 1.91 | 29.66 / 1.76; SPY during the Mag-7 earnings
skip (instead of cash) 26.89 / 1.55 / -13.37 | OOS 25.58 / 1.53; SPY after a QQQ day < -1% 25.05 / 1.58 / -13.17 | OOS
25.36; after 5d < -3% 26.52 / 1.67 / -10.60 | OOS 25.55; QQQ > 10% off its high 23.59 / 1.54 / -13.17 | OOS 25.12. Every
SPY condition loses 4-8 CAGR and Sharpe, in and out of sample; the earnings-skip cash is worth more than SPY premium.
Consistent with the QQQ-only finding. Stay QQQ only.

### 2026-12-14: dynamic put delta by the trailing 1/2/3/5/10/21-session move (`engine/experiments/wheel_delta_dyn.py`)
Thresholds are expanding quantiles of past n-day QQQ moves (no look-ahead); continuous rule delta = clip(0.20 - k*z,
0.10, 0.30), z = n-day move / trailing 1y std. All years cagr / sharpe / max dd (OOS 2024+ in brackets); fixed 0.20 =
31.31 / 1.83 / -9.56 (29.66 / 1.76).
- n=1: worst 10% (today < -1.7%) -> 0.30 31.38 / 1.80 / -9.78 (29.05); worst 20% (< -0.9%) -> 0.25 29.33 / 1.70, -> 0.30
  30.19 / 1.72 (29.53); best 20% -> 0.15 23.11 / 1.68; continuous k 0.03 / 0.05 23.82 / 21.82.
- n=2: best 20% -> 0.15 31.45 / 1.85 / -9.47 (29.35), the only row above fixed, by 0.14 CAGR; worst-move raises 28.8-28.9
  (two with DD -15.7); continuous 28.14 / 26.16.
- n=5: worst 20% -> 0.25 31.20 / 1.80 (29.79); worst 10% / 20% -> 0.30 28.91 / 29.53 with DD -15.8 / -15.4; best 20% ->
  0.15 29.30 (26.49); continuous 27.18 / 27.23.
- n=10: worst 10% -> 0.30 29.78 / 1.64 (29.87); best 20% -> 0.15 28.04; continuous 25.23 / 27.00.
- n=21: worst moves -> 0.25 / 0.30 28.15 / 28.72 (DD -11.8 / -15.1); best 20% -> 0.15 31.26 / 1.82; continuous 27.46 / 24.79.
Every variant is within noise of fixed 0.20 or worse; no rule wins OOS by more than 0.3 CAGR; the continuous rule always
loses 3-10 CAGR. The earlier "day < -1% -> 0.30" (32.28) does not survive neighbouring thresholds (< -0.9% top-20%:
30.19, < -1.7% top-10%: 31.38): an isolated point, not a signal. Keep fixed 0.20.

### 2026-12-14: assignment cycles, calls below cost basis, fill quality (`engine/reports/wheel_assign_cycles.py`)
Final wheel, 2020-03..2026-12: 16 assignment cycles (put assigned -> shares -> called away), per share P&L = call strike
- put strike + put premium + call premiums (rolls ignored). 11 win, 5 lose; 6 were called away below the cost basis (one
still +0.29% thanks to call premium). The losses are small: -1.79% (2025-03), -1.50% (2021-11), -1.06%, -0.93%, -0.45%;
sum -25.05 $/sh vs +576.57 $/sh of gains; mean cycle +10.11%. Biggest cycles +56% (2020-03), +33% (2025-04), +26%
(2026-03). The real cost of the covered call is capped upside: at call-away QQQ closed above the strike in every cycle,
0.66-18.24 $/sh, 147.46 $/sh in total. Refusing calls below basis (hold_under) is far worse: 22.97 / 1.15 / -33.71 vs
31.31 / 1.83 / -9.56 (OOS 2024+ 29.76 / 1.60 / -16.78 vs 29.66 / 1.76 / -9.56). Fill quality barely matters at QQQ's
spread: mid 31.47 / 1.84, 25% toward ask 31.37, 10% / 25% below bid 31.28 / 31.24.

### 2026-12-14: put delta by volatility state, call delta by drops (`engine/experiments/wheel_vol_delta.py`)
Top / bottom 20% by expanding past quantiles; all years cagr / sharpe / max dd, OOS 2024+ in brackets; final 31.31 /
1.83 / -9.56 (29.66 / 1.76).
- QQQ 20d realized vol: top 20% -> 0.15 23.04 / 1.70 (29.57); -> 0.25 30.27 / 1.73 / -11.65; bottom 20% -> 0.15 31.26 /
  1.83; -> 0.25 31.35 / 1.83 / -9.49 (29.78).
- VIX / realized vol (variance premium): top 20% -> 0.15 27.19 / 1.65 (20.48); -> 0.25 31.35 / 1.83 / -9.42 (29.72);
  bottom 20% -> 0.15 29.08; -> 0.25 30.25 / 1.74 / -12.06.
- VVIX: top 20% -> 0.15 20.85 / 1.57 (21.22); -> 0.25 31.19 / 1.78 / -11.31 (30.19).
- Call delta (default 0.50): after day < -1% -> 0.30 27.73 / 1.53 / -14.48, -> 0.70 28.34 / 1.74; 5d < -3% -> 0.70 28.51
  / 1.74; after up days nothing changes (calls are only sold on down+intra days).
Best rows gain 0.04-0.5 CAGR, noise; lower delta in high vol always costs a lot. Keep fixed 0.20 / 0.50.

### 2026-12-14: the final wheel on TLT (`engine/experiments/wheel_tlt.py`)
Same rules on TLT (no earnings skip), 2020-03..2026-12, all | OOS 2024+, cagr / sharpe / max dd: TLT wheel put 0.20 1.46
/ 0.22 / -15.26 | 2.43 / 0.40; put 0.30 -2.62 / -0.24 / -31.78; TLT buy and hold -8.93 / -0.49 / -55.06; QQQ final
31.31 / 1.83 / -9.56. Daily-return correlation with the QQQ wheel 0.05. Mixes: 50/50 15.85 / 1.69 / -5.97, 80/20 25.00
/ 1.83 / -7.96: same Sharpe as QQQ alone, so the TLT sleeve only acts like holding less QQQ wheel (cash would do the
same). TLT's 2020-23 bond crash makes the sample hostile, but the premium is too thin anyway. No TLT wheel.

### 2026-12-14: synthetic wheel back to 1999, dot-com and 2008 (`engine/experiments/wheel_synth_crash.py`)
Black-Scholes on total-return QQQ, IV = VXN (VIX-scaled before 2001) x m, simplified rules (7-day 0.20 put on all cash,
0.50 call every week or only on down days, no rolls / earnings skip). To match the real final wheel's 31.31% on
2020-03..2026, m must be 1.37 (calls weekly) / 1.42 (calls on down days): the simplified sim earns far less than the real
wheel at fair BS prices, so applying m to the dot-com era (VXN 50-90%) inflates premiums; the CAGRs below are optimistic,
the drawdowns are the useful part. cagr / sharpe / max dd, wheel | QQQ:
- calls weekly, m 1.366: 1999-2026 26.44 / 1.78 / -43.81 | 10.16 / 0.49 / -82.96; dot-com 2000-03..2002-10 23.05 / 0.87 /
  -41.19 | -49.07; 2000-03..2006 29.15 / 1.49 / -41.19; GFC 2007-10..2009-03 16.33 / 0.80 / -17.08 | -42.72; 2003-2019
  25.34 / 2.41 / -16.76; 2022 29.48 / 1.80 / -5.87 | -33.54.
- calls on down days, m 1.422: 1999-2026 30.63 / 2.21 / -35.62; dot-com 44.19 / 1.39 / -35.68; 2007-10..2012 37.19 /
  2.63 / -18.35; 2003-2019 27.79 / 2.90 / -18.35; 2022 24.69 / 1.88 / -7.76.
- fair prices, calls weekly: m 1.0 1999-2026 7.92 / 0.58 / -59.91; m 0.8 -2.19 / -0.06 / -73.04.
Read: a dot-com-style multi-year crash takes the cash-secured wheel to roughly -35% to -45% even with rich premium (vs
-9.6% in 2020-26), and to -60% if premium is only fair; 2008 costs about -17%. The 2020-26 drawdown understates the
tail. No margin: a deeper drawdown is a loss, not a wipe-out.

### 2026-12-14: Canadian account and tax notes (web research, not tax advice)
IBKR Canada's TFSA page lists covered calls, long options and protective puts, not short puts; an old IBKR rep forum reply
said cash-secured puts are fine. Ask IBKR before using a registered account. Taxable account: CRA presumes naked option
writing is income (100% inclusion) but accepts capital treatment (50%) if reported that way consistently. Expired put
premium is a capital gain in the year written; an assigned put's premium lowers the shares' ACB (reverses the earlier
gain). Rough after-tax at a ~53% top Ontario rate, gains taxed yearly: ~23% (capital) or ~15% (income) from 31%.
Sources: interactivebrokers.ca TFSA page, wealthsimple.com options tax guide, activeacb.ca.

### 2026-12-14: also selling covered calls on up days (`engine/experiments/wheel_call_updays.py`)
down+intra (close < EMA50, short-term Sortino < 0, close < open) is true on 9% of days. Adding calls on other days, all |
OOS 2024+, cagr / sharpe / max dd: final 31.31 / 1.83 / -9.56 | 29.66 / 1.76; + any up day at 0.50 / 0.30 / 0.20 delta
15.71 / 1.37, 15.90 / 1.23, 16.45 / 1.20; + up day > 1% at 0.50 / 0.30 / 0.20 16.39 / 1.47 / -9.02 (18.27), 19.75 / 1.53
(22.00), 20.28 / 1.52 (20.33); + every day at 0.50 / 0.30 / 0.20 13.71 / 1.41, 15.90 / 1.40, 16.12 / 1.29. Every extra
call day costs 11-17 CAGR: calls sold in uptrends get the shares called away before the rebound. Keep down+intra only.

## 2026-12-14 — Fundamentals quality_gate on flagship ("test it all"): all refuted
Each arm keeps the better half of candidates on one factor (`KW='{"quality_gate":...}'`). Base flagship +26,994%, Sharpe 1.92, halves 1.96/1.86, DD -18.6%.

| Gate | Total | Sharpe | Halves | DD |
|---|---|---|---|---|
| -sh_g12 (buyback yield) | +20,426% | 1.81 | 1.97 / 1.63 | -23.2% |
| fcf_margin | +18,421% | 1.80 | 1.99 / 1.60 | -20.2% |
| fscore (Piotroski 0-9) | +15,924% | 1.77 | 1.97 / 1.56 | -23.5% |
| net_cash | +16,673% | 1.71 | 1.86 / 1.54 | -26.5% |
| -asset_g | +14,537% | 1.69 | 1.93 / 1.44 | -20.7% |
| -accruals | +13,367% | 1.65 | 1.88 / 1.40 | -30.8% |
| current_ratio | +13,258% | 1.64 | 1.85 / 1.43 | -23.9% |
| accruals | +12,157% | 1.61 | 1.83 / 1.38 | -20.7% |
| altman (no RE term) | +10,409% | 1.60 | 1.77 / 1.41 | -32.0% |

Every gate loses in the second half (1.38-1.63 vs 1.86); first-half bumps (fcf 1.99, fscore/buyback 1.97) are noise. Halving the pool hurts more than any quality tilt helps. Untestable: dividend yield, full Altman Z (no retained earnings/dividends), EV/EBITDA (no D&A). Note: KW suffix strips "-", so `x` and `-x` share a trace file.

## 2026-12-14 — Soft fundamentals on flagship: refuted
Follow-up to the 50% quality_gate test. Base +26,994%, Sharpe 1.92, halves 1.96/1.86, DD -18.6%.
`qg_cut=0.2` = drop only the worst 20% of sleeve candidates on the factor (no-data names kept); `qsize=x` = half weight when the pick is below the universe median.

| Arm | Total | Sharpe | Halves | DD |
|---|---|---|---|---|
| cut 20% F-score | +21,163% | 1.86 | 2.12 / 1.59 | -24.4% |
| cut 20% buyback (-sh_g12) | +20,697% | 1.82 | 1.98 / 1.65 | -19.9% |
| cut 20% FCF margin | +17,117% | 1.80 | 2.03 / 1.54 | -22.7% |
| half-size low FCF margin | +20,463% | 1.87 | 1.95 / 1.78 | -21.4% |
| half-size low F-score | +17,185% | 1.87 | 1.93 / 1.80 | -14.2% |
| half-size high share growth | +15,852% | 1.79 | 1.81 / 1.78 | -18.3% |

Cuts still fail the second half (1.54-1.65). Half-sizing is closer but below base in both halves; F-score sizing lowers DD to -14.2% at a large return cost (de-risking, not edge). Tie-break not tested: picks come from ~10 sector rankers with no common score. Fundamentals closed for the flagship.

## 2026-12-15 — Is the flagship curve-fit? Five checks
Base: +26,994%, CAGR 73.5%, Sharpe 1.92, halves 1.96/1.86, DD -18.6%.

1. **Walk-forward over the 90 saved variant traces** (choose on 2016-2020 Sharpe, score 2021-2026): best in-sample variant (rebal 2, IS 2.48) gets OOS 1.34; top-5 by IS get OOS 1.34-1.76. Flagship IS 2.04 (rank 9/90), OOS 1.82 (rank 10). corr(IS, OOS) across variants 0.56; median OOS 1.51. An honest in-sample choice would have landed ~1.3-1.7, not 1.82.
2. **Deflated Sharpe** (Bailey/López de Prado, monthly, skew 1.28 kurt 5.7): hurdle 0.77 ann at N=90 trials, 0.89 at N=300; DSR prob 1.00. Passes, but only counts trials inside this family.
3. **Random-pick placebo** (`placebo_seed`: same sleeves, filters, timing, sizing; random eligible name; 56% of picks still coincide, small pools): 5 seeds Sharpe 1.24/1.26/1.39/1.42/1.55 (mean 1.37), CAGR 43-58%, DD -25% to -40%. The ranker adds ~+0.5 Sharpe over random; all 5 seeds below base. Most return comes from sector rotation + filters, which were themselves tuned on this data.
4. **Costs** (`cost_bps` on turnover): 50 bps Sharpe 1.59, CAGR 56.8%, halves 1.66/1.51, DD -24%; 100 bps Sharpe 1.26, CAGR 41.6%, DD -29.6%.
5. **Forward ledger**: empty; first book (2026-12-31) freezes after its formation date. No live evidence yet.

Read: real edge likely, headline inflated. Realistic expectation ~Sharpe 1.2-1.5 after costs and selection bias, not 1.92.

## 2026-12-15 — Sit out downturns? Refuted (user: "market is in a downturn, better not to buy")
Base flagship (pullback half only): +26,994%, CAGR 73.5%, Sharpe 1.92, halves 1.96/1.86, DD -18.6%.

| spy200 mode | Total | CAGR | Sharpe | Halves | DD |
|---|---|---|---|---|---|
| pullback_half (pullback half + below 200d half) | +10,888% | 58.8% | 1.87 | 1.98 / 1.75 | -18.6% |
| half (below 200d half) | +13,127% | 61.7% | 1.80 | 1.95 / 1.64 | -21.0% |
| sma50_cash (SPY < 50d cash) | +5,066% | 47.4% | 1.63 | 1.69 / 1.56 | -16.3% |
| pullback_cash (pullback half + below 200d cash) | +3,936% | 43.9% | 1.54 | 1.70 / 1.36 | -24.1% |
| cash (below 200d cash) | +4,759% | 46.5% | 1.48 | 1.68 / 1.26 | -24.8% |

Cash below 200d even deepens DD (-24.8%): worst months come in uptrends, and the rebound months are skipped.
Regime splits of the base trace (month-end SPY state at formation): below ~200/300/400/500d avg months average +8.1/+7.0/+7.3/+6.9% vs +5.1-5.5% above. Monthly floor pivots: below S2 +7.6% (n=7), above R1 +3.6% (n=48); quarterly: below S2 +29.4% (n=2), S2-S1 +9.2% (n=10), above R1 +3.7% (n=77). Value picks rebound out of selloffs; stay invested.
### 2026-12-14: Heikin Ashi on QQQ shares and the QQQ wheel (`engine/experiments/wheel_ha.py`)
HA = `indicators.weighted_ha` > 0 (daily n 1/3/5/10/20) or `weekly_ha` (n 1/2/4/8); green = > 0, red = < 0.
- QQQ shares long/cash (Yahoo 1999+, excess Sharpe, best parameter pre-2016 scored 2016+): HA d20 0.76 post vs
  buy-hold 0.75, DD -30% vs -35%; TSMOM 0.73, 50/200 0.73, MACD>0 0.76 (DD -20%). Grid median 0.62, d1 0.32. Same
  story as the other trend rules: no return edge, some DD control, MACD/SMA do it better.
- Best QQQ wheel (`down+intra`, 7 DTE, 0.20-delta puts, 0.50-delta calls, roll), 2020-03 on, CAGR / Sharpe / DD /
  2020-22 / 2023+: base 28.5 / 1.54 / -13.6 / 28.2 / 28.6.
  - Calls on HA red instead of down+intra: 10.1-12.1 / 0.80-0.98 (calls too often, shares called away). Calls on
    down+intra AND HA red: 26.8-27.2 / 1.39-1.47. All worse.
  - Puts only on HA green: 11.0-18.4 / 1.02-1.35. Worse.
  - Puts only on HA red: d3 23.5 / 1.39, d10 20.4 / 1.31, w1 18.9 / 1.28, w4 25.1 / 1.65 / -8.5 (2020-22 29.7, 2023+
    21.7). w4 is the lone cell above base on Sharpe and DD, with lower CAGR, worse 2023+, and its neighbours all below
    base: noise, not adopted.
Weekly grid on the wheel (puts only on weekly HA red, `weekly_ha` n): w1 18.9 / 1.28 / -9.9, w2 identical, w3 21.1 /
1.34 / -10.1, w4 25.1 / 1.65 / -8.5, w6 25.4 / 1.65 / -8.8, w8 20.7 / 1.36 / -10.5. Calls gated on weekly red, or puts
on weekly green: all below base for every n. So w4-w6 is a 2-cell plateau, not a lone cell.
Levered to the base's drawdown (puts on lev x cash, margin at T-bill + 1%):
| puts on weekly HA red | CAGR / Sharpe / DD / 2020-22 / 2023+ |
|---|---|
| w4, lev 1.25 / 1.5 | 30.8 / 1.61 / -10.5 / 37.1 / 26.2; 36.6 / 1.59 / -12.9 / 44.9 / 30.6 |
| w6, lev 1.25 / 1.5 | 31.1 / 1.62 / -10.8 / 37.1 / 26.7; 36.9 / 1.60 / -12.9 / 44.9 / 31.2 |
| base, lev 1 | 28.5 / 1.54 / -13.6 / 28.2 / 28.6 |
At matched DD (-12.9 vs -13.6) the weekly-red put gate x1.5 beats the base by +8 CAGR, and in both halves (2023+ 30.6-31.2
vs 28.6). CANDIDATE, not adopted: one 2020-26 sample (no options before 2020, no walk-forward), w1-w3 and w8 below base,
margin needed, and 2023+ unlevered is 6 points under base (the gain comes from leverage on fewer, better-timed puts).
Shares and the call side: refuted.

### 2026-12-14: checks on the weekly HA put gate (`engine/experiments/wheel_ha_check.py`, `wheel_synth_crash.py` tail)
Fair leverage, QQQ wheel 2020-03 on (CAGR / Sharpe / DD / 2020-22 / 2023+):
| puts filter | lev 1.0 | lev 1.5 |
|---|---|---|
| none (base) | 28.5 / 1.54 / -13.6 / 28.2 / 28.6 | 41.7 / 1.48 / -21.3 / 42.9 / 40.8 |
| weekly HA w4 red | 25.1 / 1.65 / -8.5 / 29.7 / 21.7 | 36.6 / 1.59 / -12.9 / 44.9 / 30.6 |
| weekly HA w6 red | 25.4 / 1.65 / -8.8 / 29.7 / 22.3 | 36.9 / 1.60 / -12.9 / 44.9 / 31.2 |
| last weekly candle red | 25.8 / 1.54 / -10.2 / 26.3 / 25.2 | 37.5 / 1.48 / -15.4 / 39.5 / 35.7 |
| RSI14 < 50 | 22.5 / 1.37 / -12.4 | 32.6 / 1.31 / -19.5 |
| below EMA50 | 22.3 / 1.33 / -12.0 | 31.6 / 1.26 / -19.3 |
| daily HA d3 red | 23.5 / 1.39 / -19.4 | 33.3 / 1.32 / -29.0 |
| isortino < 0 | 12.4 / 0.99 / -11.6 | 16.7 / 0.89 / -18.8 |
Placebo, random whole weeks with the same 34% red share, lev 1.5, 10 seeds: Sharpe median 1.13, max 1.28, CAGR 13-25.
So the HA gate is not just "fewer puts + leverage": it beats the base at equal leverage on Sharpe and DD (-12.9 vs -21.3
at 1.5x) and every random gate. Plain last-week-red keeps the CAGR but not the DD cut.
Year by year % (base 1x, base 1.5x, w4 1x, w4 1.5x, w6 1.5x): 2020 59.9 / 94.1 / 55.5 / 85.8 / 85.8; 2021 18.0 / 29.3 /
8.9 / 14.3 / 14.3; 2022 8.5 / 11.6 / 23.6 / 35.1 / 35.1; 2023 39.1 / 57.8 / 10.4 / 13.3 / 13.3; 2024 12.7 / 16.5 / 8.7 /
10.8 / 14.5; 2025 30.9 / 44.3 / 36.5 / 55.3 / 55.3; 2026 31.0 / 44.6 / 32.6 / 47.2 / 45.2. Gate wins 2022/2025/2026,
loses big in steady bulls (2021, 2023: 13 vs 58 levered). Lumpy: a few years carry it.
Other wheels (2020-03 on): SPY none 15.8 / 0.89 / -25.1, gate w4 or w6 16.2 / 0.92 / -24.8 (lev 1.5: 18.8 / 0.87 vs
20.3 / 0.90): tiny plus. IWM none 11.1 / 0.74 / -25.4, gate 2.4 / 0.27 / -25.4: kills it. Not a general rule.
Synthetic BS wheel 1999+ (calls on down days, m 1.422, gate from Yahoo weekly HA): no gate 30.6 / 2.21 / -35.6, w4 red
14.2 / 1.42 / -27.4, w6 13.4 / 1.35; at 1.5x 47.3 / 2.12 / -50.8 vs w4 20.6 / 1.34 / -39.4. Worse in every era (dot-com
44.2 vs 37.7, GFC 29.9 vs 17.2, 2003-19 27.8 vs 10.6). But the synth also says 2020-26 gate 14.2 vs real 25.1, so the
simplified sim (no rolls, fixed 5-session puts, no intraday leg) does not reproduce the gate; weak evidence, not a refute.
Verdict: stays CANDIDATE, not adopted. Real-chain evidence (placebo, equal leverage) favours it; IWM, the long synthetic
and the 2021/2023 years argue against. Needs margin. TLT wheel already done (1.5% CAGR, no).
Flagship pick filter `wha_skip` (skip picks whose weekly HA n4 is red at formation, `KW='{"wha_skip": true}'`):
+3,474%, 43.9%/yr, Sharpe 1.27 (halves 1.42 / 1.15), DD -22.7%, 118 months vs flagship +26,994%, 73.5%, 1.92 (1.98 / 1.88),
-18.6%. Refuted: the cheap value picks are often in red weekly trends and those are the winners.
### 2026-12-14: mega-cap news jumps, do they run to +30-40% in 60 sessions? (`engine/experiments/mega_news.py`)
Universe: common stocks >= $50B on each year's first session, 2017-2026 (Polygon point in time, 259 names; grouped
daily is 403 before ~2016-12). Jump = close beats SPY by >= 5%, stock-specific (<= 3 names that day: the 2020 rebound
out), 1644 jumps. Type from the company's 8-Ks filed that day or the day before: earnings (2.02) 479, deal
(1.01/2.01/3.02) 18, other 8-K 83, none 1064 (outside news; also foreign filers with no 8-K: PDD, BABA). Entry at the
jump-day close, 60 sessions. Raw: touch +30% 20% of jumps vs 8.5% any day, but touch -20% 29% vs 15%: jumps come
from volatile names. Minus the same stock's any-day average (touch30 / touch40 / stop20 / ret_60): earnings -4.0 /
-2.6 / -1.2 / +0.1 pp; deal +6.6 / +3.1 / +5.9 / +1.6 (n 18); other 8-K +4.0 / +3.2 / -1.7 / +0.8; none +2.6 / +2.9 /
+3.4 / +1.0. Down >= 20% from the 52w high first: earnings ret_60 +3.2 pp (n 148, t ~2), other 8-K +5.9 pp (n 45,
t ~2), deal -14 pp (n 7), none +0.4 pp. Verdict: no edge. After the news day the odds of +30% are the stock's
normal odds; the big turnarounds (INTC 2025-08, STX 2026-02, TSLA 2020-06) can't be told apart from the jumps
that faded. Weak lead only: beaten-down mega cap + earnings jump, ~+3 pp over 60 sessions (multiple tests, t ~2).
Not done: order-book news inside earnings releases (needs the text), splitting outside news by source.

### 2026-12-14: how big a move counts: put days by size, flat days, call signal thresholds (`engine/experiments/wheel_day_size.py`)
Close-to-close QQQ move buckets; all | OOS 2024+, cagr / sharpe / max dd; final 31.31 / 1.83 / -9.56 | 29.66 / 1.76.
- New puts only on: down > 1% 16.76 / 1.08 / -17.43; down 0.25-1% 12.53 / 1.40; flat |move| <= 0.25% (18% of days) 10.20 /
  0.96 / -13.95; up 0.25-1% 8.40 / 0.81; up > 1% 15.90 / 1.25; any up day 18.31 / 1.20; any down day 24.46 / 1.34.
- New puts on every day except: flat 28.69 / 1.69 / -15.10 | 26.05 / 1.56; down > 1% 28.72 / 1.60; up > 1% 27.59 / 1.49 |
  29.51 / 1.78.
Every restriction loses: a skipped day is a week of no premium, and no bucket is better enough to pay for that. Flat days
are not worse than others (excluding them costs 2.6 CAGR).
- Call signal leg close < open with a minimum size: > 0.25% identical to the final (31.31), > 0.50% 31.24 / 1.82, > 1% 30.63
  / 1.74 / -15.89 (OOS 24.86). So tiny red days already don't matter (the EMA50 + Sortino trend legs carry it); a 1% bar
  hurts. Dropping a leg: EMA50 + close < open 15.42 / 1.35; Sortino + close < open 23.02 / 1.62; all three legs needed.

## 2026-12-15 — Reddit strategies round 1 (daily bars, intraday ORB, top market cap, r/LETFs)

Reddit itself is blocked here; posts were pulled through pullpush.io / arctic-shift. Judged against the live final wheel
31.31% CAGR / Sharpe 1.83 / DD -9.56%.

**IBS mean reversion** (`experiments/reddit_daily.py`, r/Daytrading 1rktyiu "70% win rate": close below the 10-day high
minus 2.5 x average range and IBS < 0.3, exit above yesterday's high; plus plain IBS < 0.2 for one day), SPY QQQ IWM DIA
from 2010. Sharpe at or below buy-hold at the same exposure in most halves and not stable: QQQ IBS<0.2 1.20 vs 1.14
before 2021 but 0.61 vs 0.64 after; SPY Reddit rule 0.18 before 2021, 0.86 after; IWM -5.9% CAGR before 2021. Refuted.

**EMA200 break swing** (same file, 1l7m5x2), 60 large caps: forward excess -0.36% at 10 days (t -1.8), -0.30% at 20 days.
Refuted.

**5-minute opening-range breakout** (`experiments/orb.py`, 1o2o1f4 / Zarattini-Aziz): QQQ at 1 bp a side -2.7% CAGR
(Sharpe 0.05); SPY negative. Cost-free QQQ Sharpe 0.63, correlation 0 with QQQ; at 0.25 bp 10.7% CAGR, Sharpe 0.48,
DD -42% (0.60 before 2021, 0.40 after). A real gross edge on QQQ that costs eat; below buy-hold net. Lead only.

**Hold the #1 market-cap stock** (`experiments/top_mcap.py`, r/wallstreetbets 1f5l4c6), 8 mega caps, Polygon shares
(constant before ~2022, so 2021+ only is trusted): confirm 1 day 2.7% CAGR / Sharpe 0.24, confirm 5 days 5.4% / 0.33,
vs QQQ 12.8% / 0.64 and equal-weight mega caps 25.7% / 0.92 (2021+). Refuted.

**r/LETFs favourites** (`experiments/letf_reddit.py`, from 2017-10, no dividends):

| strategy | all CAGR / Sharpe / DD | <2021 | 2021+ |
|---|---|---|---|
| QQQ > SMA200 -> TQQQ else BIL | 31.5 / 0.79 / -54.9 | 46.4 / 0.96 | 25.1 / 0.71 / -54.2 |
| QQQ > SMA200 -> QLD else BIL | 24.7 / 0.81 / -40.3 | 33.8 / 0.96 | 20.6 / 0.74 |
| Vote-K=2 QLD/ZROZ (1t7q8or) | 20.7 / 0.66 / -58.5 | 32.0 / 0.83 | 15.5 / 0.56 |
| HFEA 55/45 UPRO/TMF | 7.8 / 0.39 / -71.4 | 35.8 / 1.12 | -4.5 / 0.04 |
| 9Sig (simplified) | 28.3 / 0.77 / -66.1 | 54.5 / 1.19 | 16.5 / 0.56 |
| QQQ buy-hold | 17.2 / 0.79 / -35.6 | 26.3 / 1.05 | 12.8 / 0.64 |

The SMA200 rule keeps TQQQ's CAGR with a smaller drawdown than holding it, but at Sharpe 0.8 and DD -55% it is far
behind the wheel (1.83 / -9.6%). The 426-config "Vote-K=2" winner is below plain SMA200 QLD: data-mined. HFEA broke in
2022. Refuted as replacements.

## 2026-12-15 — Reddit mass test: 90 rule configs x 99 tickers = 12,375 strategies (`experiments/reddit_mass.py`)

The rules Reddit's stock and futures traders post most: close > SMA, SMA / EMA / MACD crosses, Donchian, Supertrend,
ADX+DI, Keltner and Bollinger breakouts, TSMOM, near 52-week high, RSI / Connors RSI2 / stochastic / Williams %R / CCI
dips, IBS, down streaks, n-day lows, SMA dips, big down / up days, capitulation volume, inside-day and prior-high
breaks, each with a parameter grid. Trend rules also long/short. 40 ETFs (indices, sectors, countries, and the
futures proxies GLD SLV USO UNG DBA DBC CPER TLT IEF SHY UUP FXE FXY) and 60 large caps. Polygon has no futures and
daily bars start 2016-12, so in-sample = 2017-2021, out-of-sample = 2022+. Signal at the close, next close-to-close,
1 bp per unit traded, cash earns 0. Score = Sharpe minus the same ticker's buy-hold Sharpe.

- Share beating buy-hold Sharpe: 18% in-sample, 36% out-of-sample. Rank correlation IS vs OOS excess +0.19.
- Top 20 / 100 / 500 by in-sample excess: OOS excess -0.20 / -0.18 / -0.22, OOS CAGR -7.6% / -1.7% / -0.5%.
  100 random picks: -0.18 (95% band -0.28..-0.09). **Picking on the past is no better than picking at random.**
  The in-sample top is mostly COIN (listed 2021, a few months of in-sample) and EWZ: noise.
- No family is positive in both halves on its median. Long/short trend versions are the worst everywhere
  (median OOS excess -0.3 to -0.7).
- Equal-weight books of one rule over a whole group (125 configs per group): the only books that hold up OOS are the
  short-term dip buys. ETF group buy-hold OOS Sharpe 0.49 / 4.9% CAGR / DD -16%: IBS < 0.1 0.76, IBS < 0.2 0.77,
  Williams %R(2) 0.90, but only 2-5% CAGR (in the market 10-30% of days). Stock group buy-hold OOS 0.74 / 14.2% /
  DD -32%: IBS < 0.2 0.91 / 8% / DD -9%. Better Sharpe, much lower CAGR; at 2x it is ~16% CAGR at DD ~-18%, still
  far below the wheel (31.3% / -9.6%). Lead only: short-term reversal on a basket, not on a single name.

## 2026-12-15 — Reddit "copy the crowd" ETFs, total return (`experiments/reddit_etfs.py`)

CAGR / Sharpe / DD over each ETF's life (2017+), dividends reinvested, vs SPY / QQQ on the same window:
NANC (Democrat congress trades) 16.7 / 0.98 / -21 vs SPY 15.8 / 1.04, QQQ 21.0 / 1.02; KRUZ (Republican) 10.9 / 0.85;
BUZZ (social-media sentiment) 3.0 / 0.26 / -57 vs QQQ 14.1 / 0.69; GURU (hedge fund 13F) 10.9 / 0.61; FFTY (IBD 50 /
CANSLIM) 2.4 / 0.23 / -59; SPMO 17.6 / 0.88 and MTUM 14.1 / 0.70 vs QQQ 19.0 / 0.87; AVUV 13.3 / 0.59 / -49 (from 2019-09, QQQ 18.9 / 0.82); SCHD 12.5 / 0.78;
ARKK 13.9 / 0.52 / -81; SMH 29.0 / 0.91 / -45 (a sector bet picked with hindsight). None beats QQQ: SPMO ties on Sharpe (0.88 vs 0.87) with lower CAGR;
the crowd-following ones (BUZZ, FFTY) are the worst. Refuted.

### 2026-12-15: "underdog on top" / "super star fall" earnings options, refuted (`experiments/underdog_superstar.py`)
User idea: buy a call on a liquid, less-known small/mid cap whose last earnings reaction was very bad; buy a put on a
famous mega cap whose last reaction was strongly positive. Reaction = close before the report to close of the report
session. 40 retail small/mid caps (SNAP ETSY RDDT PINS ROKU HOOD SOFI UPST AFRM CVNA ...) and 18 mega caps (Mag 7 + AMD
NFLX AVGO ORCL PLTR CRM ADBE MU COST LLY UNH); today's names, so survivorship + hindsight flatter it. Options: ThetaData
EOD, nearest expiry >= reaction day (<= 30 DTE), buy at closing ask before the report, sell at closing bid of the
reaction day; % of premium per trade.
- Stock only: last reaction does not predict the next. Underdogs after <= -10%: next +0.62% mean, 50.4% up, +10% 26.4%
  vs -10% 25.6% (all underdogs 23.0 / 23.5). Stars after >= +5%: next -0.13%, 43.9% up (all stars 47.3%). After >= +10%:
  38.1% up but n 63, mean +0.18%.
- Calls on underdogs after <= -10% (n 236): ATM -10.9% per trade (median -64%, win 30.5%, 2x 15%, 5x 2.1%), 5% OTM
  -14.1% (5x 3.0%). Positive only in 2020 (+74 / +98); 2021-26 every year negative. All underdog calls: -8.8%.
- Puts on stars after >= +5% (n 118): ATM -8.8% (win 39.8%, 5x 0%), 5% OTM -20.4%. Positive only 2025 (+11 / +15).
- Opposite sides on the same signals are also negative (underdog puts -21.8%, star calls -12.2%): the options price the
  move; neither the size nor the prior reaction finds the direction. A 50% book of 1x-10x winners would need 5x hits
  ~10% of the time; actual 2-3% (calls), 0-2% (puts).
No trade. Consistent with the earnings straddle result (buy -0.79% of spot per report).
### Near-low + vol + green DD on BIOTECH single stocks (2026-12-15), `backend/biotech_near_low.py`
Universe: XBI N-PORT rosters 2019-26 (328) + delisted biotech (165); 355 with >= 3y daily history (107 delisted); 51 dropped
for unadjusted reverse splits (a day > +400%). Entry t+1, 12m hold, dead name exits at last close, cooldown 63d.
- Full sample (survivor-biased: roster names back-tested to 2003): baseline vs SPY +8.7 (median 12m -3.9%).
  Near low +31.4 t 2.1, median -13.8%, 29% of trades -50% or worse: lottery, a few huge winners.
- Green DD adds nothing: near low + green DD +28.1 (less than near low alone); placebo p 0.92 (vol >= 35%), 0.92 (50%),
  0.80 (70%), 0.54 (100%). Vol cut raises the mean but also the median loss and the death rate (vol >= 100%: died 24%, median -22%).
- Point in time (name in XBI's roster at entry, 2019-09+): baseline +0.9; near low +15.2 t 0.9 (drop best 5: 0.0);
  + green DD +7.5 t 0.5 (placebo p 0.84); + vol >= 70% + green DD -8.2.
- Verdict: no edge. The full-sample near-low "edge" is survivorship plus a few lottery winners; DD timing adds nothing on biotech.
## 2026-12-15: morning call sale (09:35) on the final QQQ wheel

`CALLS=1 python engine/live/morning_real.py`: sell the 0.50-delta call (or put, or both) at the real 09:35 quote the morning after the signal day, instead of at the close. Every day, fill 0.5 / 0.0.

| open at | CAGR | Sharpe | max DD |
|---|---|---|---|
| close (final wheel) | 32.65 | 1.84 | -10.78 |
| 09:35 put | 26.60 | 1.41 | -15.85 |
| 09:35 call | 29.06 | 1.71 | -10.95 |
| 09:35 put + call | 23.99 | 1.31 | -15.85 |

Fill 0.0 is the same within 0.1. Refuted: a morning call costs 3.6 CAGR (2020-22: 28.7 vs 37.1). The down-day close is the better moment for both legs.
### 2026-12-14: mega-cap earnings with strong revenue growth (ORCL-style "revenue +30%"), +30% within 60 sessions? (`engine/experiments/mega_news.py`, rewritten; the 8-K jump version is in git history)
$50B+ universe as above, 2017-2026, 5125 releases. Revenue = EODHD quarterly totalRevenue of the quarter reported,
YoY growth and acceleration; reaction = reaction-day return minus SPY; entry = reaction-day close; vs own = minus the
same stock's any-day average. Baseline any day: touch30 8.4%, ret_60 +2.9%. Growth >= 30% (n 664): touch30 15.1%
raw but -3.5 pp vs own, stop20 +2.5 pp, ret_60 -1.6 pp. Growth 20-30% (512): -0.1 / -0.6 pp. Growth >= 20% with
reaction >= +5% (264): touch30 15.5% raw, -5.2 pp vs own, ret_60 -2.8 pp; + accelerating 5pp+ (99): -6.1 / -1.5 pp.
High growth only marks volatile names; the news is priced on the day. Contrarian lead instead: down >= 20% from the
52w high with revenue falling (n 312): touch30 22.1% (+13 pp vs own), ret_60 +7.6% (+6.0 pp); ex-2020 n 227, touch30
16%, ret_60 +5.8% (2022 +3%, 2023 +3%, 2024 +5%, 2025 +11%). Not in the data: guidance, segment growth (cloud),
RPO/backlog, revenue vs estimate (the surprise, which is what the ORCL-type jump reacts to).
Rerun with 2020 left out of events and baseline (user: ignore the rebound), 4590 releases, baseline touch30 7.3%:
growth >= 30% (594) -3.2 pp touch30 / -1.6 pp ret_60 vs own; growth >= 20% + reaction >= +5% (242) -5.0 / -2.6 pp.
Down >= 20% first: growth >= 30% (198) -1.7 / -1.8 pp with stop20 +9.8 pp; growth 20-30% (121) +8.1 / +3.6 pp;
revenue falling (227) touch30 16.3% (+7.9 pp vs own), stop20 -4.9 pp, ret_60 +5.8% (+5.2 pp). Verdict unchanged:
strong growth at the report is no buy signal; beaten-down + falling revenue stays the only lead (many cuts tested).

## 2026-12-15 What drives a mega-cap +30% in 60 sessions: market, sector or the stock itself? (`experiments/mega_30_drivers.py`)
Episodes: 567 cases where a $50B+ stock gained 30% or more close-to-close within 60 sessions, across 173 tickers. Overlapping windows count once; 2020 is out. The data effectively starts in 2019 because XLC only exists from 2018-06 and each beta needs the 252 sessions before the episode. The log return is split into three parts:
- market: beta × SPY;
- sector: beta × the SPY-residual return of the best-correlated sector ETF (SPDR or SMH);
- own: the rest.

| part | episodes mean | median share of the gain | any 60-session window |
|---|---|---|---|
| total | +30.1% | 100% | +0.9% |
| market | +9.5% | 28% | +2.5% |
| sector | +4.6% | 11% | -0.1% |
| own | +16.0% | 56% | -1.5% |

- SPY over an episode: median +7.2%. SPY ≥ +10% in only 27% of episodes. The market part is at least half the gain in 23% of episodes; the stock's own part is at least half in 56%.
- 93% of windows contain an earnings day, but earnings days carry only about 12% of the gain. The 3 best days carry a median 66%, so the moves are jumpy, mostly on news other than earnings.
- Sector: SMH (semis) has 135 of the 567 episodes, with a large sector part (+8.6%). For XLE, the sector part dominates (oil). Elsewhere the stock's own part leads.
- Most episodes: NVDA 13, TSLA 11, AMD 10, LRCX 10, AMAT/ASML/AVGO/MU/NFLX 9. These are high-beta names, so beta × SPY turns a +7% market into about +10-12%.
- Verdict: not just SPY. A +30% in a mega cap is roughly 1/3 market (high beta in an up market), 1/6 sector (mostly semis), and 1/2 stock-specific jumps concentrated in a few days, which earnings explain only partly. Hypothesis for later: those jump days are the news days (analyst calls, AI deals, index adds); not tested here because news text is needed.

## 2026-12-15 Residual momentum on $50B+ stocks (`experiments/mega_resid_mom.py`): refuted; raw momentum is the by-product
Each month-end, $50B+ stocks are ranked by 12-1 momentum (the 252 sessions before the month-end minus the last 21). The residual score strips out the market (SPY) and the sector (the best-correlated SPDR or SMH, net of SPY) and divides the summed residuals by their std (Blitz). Hold the top N equal weight for the month, with 10 bps per side on turnover. Period 2018-01 to 2026-12.

| book | CAGR | ex-2020 CAGR | vol | max DD | Sharpe |
|---|---|---|---|---|---|
| residual top 5 | 12% | 14.0% | 25% | -34% | 0.59 |
| residual top 10 | 6% | 6.6% | 23% | -34% | 0.36 |
| residual top 20 | 6% | 7.3% | 22% | -33% | 0.40 |
| raw momentum top 5 | 32% | 37.2% | 42% | -55% | 0.88 |
| raw momentum top 10 | 20% | 22.6% | 36% | -51% | 0.68 |
| raw momentum top 20 | 15% | 17.0% | 30% | -41% | 0.62 |
| equal-weight universe | 10% | 10.8% | 20% | -34% | 0.56 |
| SPY | 11% | 12.8% | 19% | -34% | 0.65 |
| QQQ | 17% | 19.1% | 24% | -36% | 0.76 |

- Residual momentum is below SPY at every N, so the stock-specific part of past winners doesn't persist.
- Raw momentum works, but it is a high-beta bet (beta 1.36-1.44) that rides the market and sector parts. Top 5 at 32% CAGR is near the QQQ wheel (31.31%) but with a -55% drawdown against the wheel's roughly -14%. It was +148% (top 10) and +181% (top 5) in 2020.
- Caveats: survivorship (mega caps that later vanished have no bars and count 0% for the rest of that month); top-N choice is a multiple-testing risk; there are no taxes.
- Verdict: no new trade. Raw mega-cap momentum is QQQ with more beta and a worse drawdown.

## 2026-12-15 Contrarian lead check: mega caps down 20%+ that report falling revenue (`experiments/mega_contrarian.py`)
Question: is the earlier lead (16% reach +30% in 60 sessions, against about 7% on any day) only "beaten-down stocks are volatile"? Data: $50B+ stocks, ex-2020.

| group | n | touch30 | stop20 | ret_60 |
|---|---|---|---|---|
| any day | 289k | 7.4% | 13.9% | +2.2% |
| any day down ≥20%, vol matched | 54k | 11.7% | 21.5% | +2.4% |
| earnings down ≥20%, revenue growing | 896 | 13.7% | 26.0% | +2.1% |
| **earnings down ≥20%, revenue falling** | 227 (89 tickers) | 16.3% | **13.2%** | +5.8% |
| earnings down ≥30%, revenue falling | 119 | 23.5% | 16.8% | +7.0% |
| earnings not down, revenue falling | 583 | 2.7% | 6.3% | +1.8% |

- It is not only volatility. The upside rises with the depth of the drawdown (12.8 → 16.3 → 20.2 → 23.5% for down 15/20/25/30%). The -20% odds fall back to the any-day level (13%), while beaten-down stocks with growing revenue keep high downside (26%). Stop20 against the vol-matched placebo: 13.2% vs 21.5%, about 3.7 standard errors before clustering. Touch30: 16.3% vs 11.7%, only about 1.9 standard errors.
- Weak spots:
  - Years are uneven: 2018 0%, 2023 8%, 2024 5% touch30. The signal is mostly 2022 (n 62) and 2025.
  - The +30% hits are concentrated: 37 hits from 24 tickers (COIN 4, TSLA 4, NVDA 3).
  - The lead was found among about 20 cuts, so this is partly the same sample that found it.
- Subsets: the 10 biggest by cap had 8 events (5 hits); the 10 most volatile from the prior year had 27 events, 48% touch30 and +14% ret_60. Both are too small to trust.
- Book: buy at the reaction-day close, hold 60 sessions, 5 slots × 20%, about 60% invested on average. 2017-11 to 2026-12: CAGR 16%, vol 18%, max DD -19%, Sharpe 0.91, beta 0.50, alpha +10%/yr against SPY (12%, -34%) and QQQ (17%, -36%).
- Verdict: the first lead to survive a placebo, mainly as lower downside, not a bigger upside. As a standalone book it is below the wheel (31.31%). Untested: whether it adds to the wheel as a sleeve (correlation with the wheel, leverage to fill idle cash), and a true out-of-sample period.

## 2026-12-15 Contrarian: deeper drawdowns × indicators, and as an add-on to the final wheel (`mega_contrarian.py`, `wheel_contrarian_addon.py`)
Depth × indicator. Events are mega-cap earnings with revenue falling; touch30 / stop20 within 60 sessions; ex-2020. The placebo is any day at the same depth.

| depth | placebo touch30/stop20 | signal n | touch30/stop20 | best indicator cut |
|---|---|---|---|---|
| 30% | 21.3 / 32.0 | 119 | 23.5 / 16.8 | reaction ≤ 0: n 57, 29.8 / 14.0 |
| 40% | 29.6 / 38.7 | 51 | 39.2 / 21.6 | reaction ≤ 0: n 24, 50.0 / 20.8 |
| 50% | 36.9 / 45.1 | 19 (9 tickers) | 57.9 / 31.6 | n < 13 |
| 60% | 43.5 / 53.0 | 5 (2 tickers) | — | — |
| 70% | 48.6 / 55.6 | 3 (1 ticker) | — | — |

- Deeper drawdowns raise touch30, but the placebo rises with them (it's volatility). The signal's edge stays the same shape as at 20%: the -20% odds stay well below the placebo's.
- Indicators:
  - A negative reaction-day return beats a positive one at every depth (contrarian again).
  - RSI < 30 and "decline slowing" have n ≤ 17.
  - RSI ≥ 50 and above the 50-day SMA are worse than no filter.
  - Below 50% depth there are fewer than 20 events from a handful of tickers, so they can't be used.
- Books (5 slots, 60 sessions, 2017-11+):
  - d20: 16% CAGR, DD -19%;
  - d30: 9%, -23%;
  - d40: 7%, -15%.
  Deeper means fewer trades and more idle cash (invested 60/43/23%).

Add-on to the final wheel (earnings skip, exp_same, lev 1 = 31.29% CAGR, DD -9.56%, from 2020-03). The book's daily correlation with the wheel is +0.28 to +0.31. Overlay on margin pays the T-bill rate + 1% on the invested share. Compared at about the same max DD, plain wheel leverage wins every time:

| | CAGR | max DD | Sharpe |
|---|---|---|---|
| wheel + 0.25 × d20 | 35.60 | -12.87 | 1.81 |
| wheel lev 1.2 | 37.25 | -12.28 | 1.80 |
| wheel + 0.5 × d20 | 39.72 | -17.23 | 1.72 |
| wheel lev 1.4 | 43.29 | -14.83 | 1.78 |
| wheel + 0.25 × d40 | 33.38 | -10.61 | 1.78 |
| wheel lev 1.1 | 34.58 | -11.00 | 1.81 |

Mixes without margin (0.8/0.2, 0.6/0.4) lower CAGR to 21-29%. Verdict: refuted as an add-on. It doesn't clear the bar of 2-3 CAGR points without more drawdown, so no paper trade. Caveats: 2020 events are missing from the book (mega_news excludes them), and the overlay ignores the margin limits of a real account.
## 2026-12-15 — Pivot points on the final wheel and QQQ shares (no edge)
- wheel_pivots.py: classic floor pivots P=(H+L+C)/3, S1/R1, from the previous day / week / month (adjusted bars). Final wheel 1.0x (earnings skip) 31.3/1.83/-9.6.
- Put gates (puts only above P / below P / on an S1 bounce): daily 20.1/1.30/-15.0, 24.6/1.37/-17.4, 20.7/1.22/-17.4; weekly 13.9/1.11/-13.9, 28.2/1.77/-9.3, 15.7/1.24/-14.7; monthly 10.9/1.23/-11.7, 26.0/1.50/-17.4, 7.1/1.23/-7.4. All lose CAGR and Sharpe; best (weekly below P) is a weaker copy of always-on.
- Call gates (calls only below P / also above R1): daily 30.1/1.74/-16.0, 16.4/1.47/-9.2; weekly 31.2/1.82/-9.6 (= base, the call rule already implies it), 19.4/1.54/-9.6; monthly 28.5/1.64/-16.6, 22.7/1.59/-9.4.
- QQQ shares above P, else T-bills: daily 2.9/0.25/-33, weekly 7.4/0.51/-30, monthly 14.4/0.96/-32 vs buy-hold 17.2/0.76/-36.
- Verdict: no edge. Pivots add nothing to the final wheel; selling puts at support (S1 bounce) is worse than selling every day.
### 2026-12-14: Heikin-Ashi candles in the wheel (`engine/experiments/wheel_heikin.py`)
HA on adjusted QQQ OHLC (red on 40% of days); trend = close < EMA50 & short-term Sortino < 0. All | IS <=2023 | OOS 2024+,
cagr / sharpe / max dd; final 31.31 / 1.83 / -9.56 | 29.66 / 1.76 OOS.
- Calls: trend & HA red (instead of close < open) 29.07 / 1.73 / -12.35 (OOS 27.69); down+intra & HA red 31.28 / 1.81 /
  -9.60 (29.73); down+intra or (trend & HA red) 29.17 / 1.75 / -12.18 (27.56); trend & 2+ red HA in a row 31.86 / 1.73 /
  -13.79, IS 36.22 but OOS 27.12 / 1.59; 3+ in a row 25.36 / 1.39; HA red alone 14.20 / 1.44.
- Puts: skip on HA red 12.18 / 1.14; skip on HA green 21.63 / 1.26; skip on 3+ red in a row 17.42 / 1.34.
No HA variant beats the plain close < open leg out of sample; as a put filter it only removes sale days. No change.

## Weekly Heikin-Ashi in the final wheel (2026-12-14)

`engine/experiments/wheel_heikin_weekly.py`. Heikin-Ashi candles built from weekly adjusted QQQ OHLC (each week ends on
its last session). A week's colour is known at its last close and applies until the next week closes, so there is no
look-ahead. The weekly candle is red on 34% of days. Columns are all / IS <= 2023 / OOS 2024+, as CAGR / Sharpe / max DD.

| variant | all | IS | OOS |
|---|---|---|---|
| final (down+intra) | 31.31 / 1.83 / -9.56 | 33.20 / 1.91 / -9.11 | 29.66 / 1.76 / -9.56 |
| calls: trend & weekly HA red | 22.70 / 1.40 / -12.20 | 25.38 / 1.52 / -11.69 | 20.00 / 1.27 / -12.20 |
| calls: down+intra & weekly HA red | 26.72 / 1.57 / -13.43 | 28.86 / 1.67 / -13.43 | 24.72 / 1.48 / -9.83 |
| calls: down+intra & weekly HA green | 27.51 / 1.25 / -24.65 | 34.13 / 1.42 / -24.65 | 20.06 / 1.03 / -20.52 |
| calls: down+intra or (trend & weekly HA red) | 25.43 / 1.57 / -12.97 | 29.65 / 1.78 / -8.64 | 20.82 / 1.33 / -12.97 |
| calls: trend & 2+ red weekly HA in a row | 21.89 / 1.28 / -13.95 | 22.43 / 1.31 / -12.03 | 21.92 / 1.27 / -13.95 |
| calls: weekly HA red only | 11.60 / 1.03 / -16.15 | 10.22 / 1.11 / -9.70 | 13.66 / 1.02 / -16.15 |
| puts: skip on weekly HA red | 12.55 / 1.26 / -15.34 | 15.29 / 1.46 / -15.34 | 9.67 / 1.04 / -8.53 |
| puts: skip on weekly HA green | 19.60 / 1.39 / -10.02 | 16.15 / 1.18 / -9.61 | 24.28 / 1.67 / -10.02 |
| puts: skip on 2+ red weekly HA in a row | 12.52 / 1.25 / -15.41 | 15.12 / 1.42 / -15.41 | 9.79 / 1.06 / -8.49 |

Conclusion: the weekly candle is worse than the daily one. Every variant loses to the final wheel in all three periods.
Filtering the call signal by the weekly colour either way costs 4-5 CAGR, because the weekly colour lags the daily
down+intra signal. As a put filter it only removes premium weeks. No change to the strategy.

## 2026-12-14: seven more wheel checks (tail hedge, time of day, longer Heikin-Ashi, live parity; 3 already refuted)

Final wheel = QQQ 0.20-delta 7-day puts, 0.50-delta calls on down+intra, +roll, exp_same, mega-cap earnings skip,
$208,627. Columns: all / IS <= 2023 / OOS 2024+, as CAGR / Sharpe / max DD.

Already in this log, not rerun: take profit (2026-12-12, costs 5-9 CAGR), split tranches by strike or expiry (2026-12-14
`wheel_mix.py`, costs 8-11 CAGR), 2-5 DTE puts (2026-12-14 `wheel_dte.py`, 16-25 CAGR).

### Tail hedge on real chains (`engine/experiments/wheel_tail_hedge.py`)
Wing = each put also buys the same-expiry put frac below its strike. Overlay = on each month's first session buy QQQ
puts otm below spot with about dte days left, hedge ratio x wheel equity of notional, at the ask, marked at the bid,
sold at the bid a month later; its P&L is added to the wheel's equity. Last two numbers: drawdown in 2020-03..04 and
in 2022.

| variant | all | IS | OOS | DD 2020-03/04, 2022 |
|---|---|---|---|---|
| final, no hedge | 31.31 / 1.83 / -9.56 | 33.20 / 1.91 / -9.11 | 29.66 / 1.76 / -9.56 | -6.33, -9.11 |
| wing 5% | 29.87 / 1.78 / -10.85 | 30.40 / 1.79 / -10.85 | 29.97 / 1.81 / -8.34 | -6.80, -10.85 |
| wing 10% | 30.76 / 1.78 / -10.64 | 32.12 / 1.84 / -9.46 | 29.77 / 1.73 / -10.64 | -7.14, -9.46 |
| wing 15% | 31.04 / 1.80 / -10.24 | 32.76 / 1.87 / -9.25 | 29.62 / 1.74 / -10.24 | -6.97, -9.25 |
| overlay 5% OTM 30d x0.5 | 29.24 / 1.86 / -9.10 | 30.74 / 1.92 / -7.90 | 28.13 / 1.82 / -9.10 | -6.53, -7.90 |
| overlay 5% OTM 30d x1.0 | 26.87 / 1.63 / -10.10 | 27.97 / 1.61 / -10.10 | 26.32 / 1.71 / -9.60 | -9.68, -9.77 |
| overlay 10% OTM 30d x0.5 | 29.90 / 1.81 / -9.12 | 30.65 / 1.86 / -9.11 | 29.76 / 1.80 / -9.12 | -5.70, -9.11 |
| overlay 10% OTM 30d x1.0 | 28.37 / 1.70 / -10.35 | 27.90 / 1.66 / -10.35 | 29.88 / 1.80 / -9.71 | -8.19, -10.35 |
| overlay 10% OTM 90d x0.5 | 29.81 / 1.90 / -8.86 | 30.78 / 1.99 / -8.07 | 29.39 / 1.83 / -8.86 | -4.48, -8.07 |
| overlay 10% OTM 90d x1.0 | 28.17 / 1.83 / -8.83 | 28.18 / 1.87 / -8.83 | 29.05 / 1.83 / -8.57 | -4.36, -8.72 |
| overlay 20% OTM 90d x0.5 | 30.65 / 1.86 / -9.19 | 32.03 / 1.94 / -9.19 | 29.67 / 1.79 / -9.13 | -4.92, -9.19 |
| overlay 20% OTM 90d x1.0 | 29.96 / 1.85 / -9.63 | 30.81 / 1.93 / -9.63 | 29.68 / 1.80 / -8.92 | -4.83, -9.63 |

Hedge cost over 2020-2026: 10% OTM 90d x0.5
-$99,801 in total, +$1,617 in 2020-03..04 and -$545 in 2022; 5% OTM 30d x1.0 -$277,500 in total, +$33,670 in 2022.
On real data no hedge beats the bare wheel: wings make drawdowns worse (the short put is still assigned), and the
overlays cost 0.7-4.4 CAGR to shave at most 2 points off a ~10% drawdown. 2020-2026 never had a slow, deep crash.

### Tail hedge on the synthetic 1999+ wheel (`engine/experiments/wheel_synth_hedge.py`)
Same overlay on the Black-Scholes wheel from `wheel_synth_crash.py` (calls on down days, m 1.422): monthly 90-day
puts, priced at VXN x h, with h = 1.011 calibrated so 2020-03..2026 costs what the real 10% OTM 90d x0.5 overlay cost
(-1.5 CAGR). Columns: none / 10% OTM x0.5 / 10% OTM x1.0 / 20% OTM x1.0.

- m 1.422, 1999-03..2026: 30.65 / 2.21 / -35.61; 29.89 / 2.55 / -25.32; 28.77 / 2.36 / -14.90; 31.04 / 2.61 / -27.22
- m 1.422, dot-com 2000-03..2002-12: 50.64 / 1.63 / -30.92; 60.69 / 2.21 / -21.35; 69.60 / 2.52 / -14.08; 58.13 / 2.13 / -23.86
- m 1.422, GFC 2007-10..2009-06: 32.24 / 1.79 / -18.35; 34.14 / 2.24 / -9.87; 35.02 / 1.96 / -8.53; 34.65 / 2.23 / -7.41
- m 1.422, 2020-03..2026: 31.32 / 2.67 / -10.53; 29.82 / 3.06 / -7.15; 28.00 / 2.60 / -4.90; 31.48 / 3.29 / -8.26
- m 1.0 (fair prices), 1999-03..2026: 9.06 / 0.66 / -60.32; 8.66 / 0.77 / -48.57; 7.93 / 0.80 / -37.52; 9.65 / 0.86 / -47.53
- m 1.0, dot-com: -11.03 / -0.23 / -58.82; -4.55 / -0.07 / -46.95; 1.32 / 0.17 / -35.70; -5.94 / -0.14 / -46.34
- m 1.0, GFC: -0.21 / 0.09 / -24.18; 1.80 / 0.19 / -13.86; 3.04 / 0.29 / -9.50; 2.39 / 0.24 / -11.90
- m 1.0, 2020-03..2026: 11.92 / 0.96 / -15.37; 10.80 / 1.11 / -12.89; 9.40 / 1.02 / -11.49; 12.17 / 1.21 / -13.58

Plausible, the first hedge with a case: in a slow multi-year crash a 10% OTM 90-day put overlay at 1x notional cuts
the synthetic dot-com drawdown from -31% to -14% (m 1.422) or from -59% to -36% (fair prices), for about 1.5-3.3 CAGR
in calm years. Caveats: Black-Scholes at one vol (no skew), so the 20% OTM rows are too cheap and not to be trusted;
one calibration point; the synthetic wheel is simplified (no rolls, no earnings skip). Not adopted: it is insurance,
not edge. If wanted, 10% OTM 90d x0.5 costs about 1.5 CAGR and cut the synthetic 1999-2026 drawdown from -36% to -25%.

### Time of day for the wheel's puts (`engine/reports/wheel_tod.py`, ThetaData 5-minute quotes)
For each of the final wheel's 158 puts, the same contract's bid at 5-minute marks of its fill session vs the EOD bid
the backtest sold at (same strike and expiry, so the gap is the whole timing effect). Median / mean gap, share above
EOD, mean gap in cents per share.

| mark | next session (94 puts) | expiry day (64 puts) |
|---|---|---|
| 09:45 | +28.1% / +33.1%, 71%, 49.9c | +28.2% / +34.2%, 73%, 54.6c |
| 10:00 | +26.4% / +26.6%, 70%, 37.7c | +19.0% / +24.0%, 66%, 34.6c |
| 10:30 | +34.9% / +27.4%, 73%, 38.4c | +23.5% / +24.9%, 67%, 41.3c |
| 11:00 | +20.0% / +22.9%, 72%, 29.1c | +27.2% / +27.6%, 70%, 45.5c |
| 12:00 | +15.7% / +17.8%, 72%, 22.3c | +17.2% / +21.6%, 70%, 36.8c |
| 13:00 | +16.5% / +17.4%, 69%, 23.8c | +9.2% / +14.7%, 67%, 24.4c |
| 14:00 | +9.0% / +11.5%, 68%, 15.5c | +5.1% / +13.0%, 66%, 19.6c |
| 15:00 | +4.0% / +6.1%, 60%, 9.5c | +6.4% / +10.5%, 64%, 14.3c |
| 15:30 | +4.2% / +5.8%, 64%, 8.8c | +3.6% / +8.8%, 64%, 13.0c |
| 15:45 | +4.4% / +5.4%, 62%, 7.5c | +2.2% / +7.1%, 53%, 10.5c |
| 15:55 | +3.8% / +3.5%, 65%, 4.7c | +1.3% / +2.4%, 56%, 3.1c |

Plausible: a 7-day put loses a large share of its value within one session (theta plus the intraday drift), so the
same contract sold at 09:45-11:00 brings about 20-28% more premium (median) than at the close. Much larger than the
stock book's +3% (2026-12-11), because these puts are 7-day. Even 15:55 is +4% over the EOD bid, so the EOD quote is a
bit low and the backtest is slightly conservative. Caveats: "next session" puts can really be sold in the morning (the
decision is the previous close); on "expiry day" the old put is still open until the close, so a morning sale means
buying back the old one first (cheap if far OTM, but it can still finish ITM) or holding two puts for a few hours.
Selling in the morning also takes a full session more of short-put exposure, so part of the gap is just more premium
for more risk; a strike picked at the morning spot (0.20 delta then) was not simulated, nor the effect on CAGR.
Practical rule: fill puts between 09:45 and 11:00 New York time on next-session days instead of 15:30-16:00.

### Longer Heikin-Ashi candles (`engine/experiments/wheel_heikin_long.py`)
Monthly completed candle (red on 21% of days), week-to-date and month-to-date unfinished candle (red on 34% / 25%).

| variant | all | IS | OOS |
|---|---|---|---|
| final | 31.31 / 1.83 / -9.56 | 33.20 / 1.91 / -9.11 | 29.66 / 1.76 / -9.56 |
| calls: down+intra & monthly red | 26.61 / 1.27 / -22.49 | 35.20 / 1.69 / -15.18 | 16.92 / 0.83 / -22.49 |
| calls: down+intra & monthly green | 31.39 / 1.69 / -10.91 | 33.44 / 1.67 / -10.91 | 29.53 / 1.77 / -9.43 |
| calls: trend & monthly red | 20.47 / 1.02 / -25.03 | 29.15 / 1.38 / -25.03 | 10.65 / 0.60 / -20.25 |
| puts: skip on monthly red | 20.59 / 1.37 / -13.67 | 22.12 / 1.47 / -13.67 | 19.33 / 1.29 / -9.78 |
| puts: skip on monthly green | 10.76 / 1.21 / -8.93 | 9.34 / 1.22 / -7.51 | 12.65 / 1.23 / -8.93 |
| calls: down+intra & week-to-date red | 30.16 / 1.76 / -9.43 | 31.27 / 1.78 / -9.43 | 29.50 / 1.77 / -9.30 |
| calls: down+intra & week-to-date green | 24.89 / 1.21 / -21.74 | 31.65 / 1.53 / -15.89 | 17.25 / 0.87 / -21.74 |
| calls: trend & week-to-date red | 24.23 / 1.49 / -12.58 | 27.61 / 1.65 / -9.40 | 20.68 / 1.32 / -12.58 |
| puts: skip on week-to-date red | 15.88 / 1.30 / -13.61 | 16.55 / 1.58 / -12.14 | 15.69 / 1.11 / -13.61 |
| puts: skip on week-to-date green | 23.40 / 1.59 / -8.76 | 22.07 / 1.54 / -8.64 | 25.92 / 1.70 / -8.76 |
| calls: down+intra & month-to-date red | 26.77 / 1.40 / -19.93 | 32.81 / 1.65 / | 20.03 / 1.11 / -19.93 |
| calls: down+intra & month-to-date green | 26.52 / 1.30 / -27.25 | 24.46 / 1.13 / -27.25 | 30.00 / 1.63 / -16.71 |
| calls: trend & month-to-date red | 22.68 / 1.23 / -20.20 | 30.79 / 1.66 / -14.79 | 13.51 / 0.76 / -20.20 |
| puts: skip on month-to-date red | 14.47 / 1.02 / -18.52 | 18.45 / 1.08 / -18.52 | 10.08 / 1.07 / -8.22 |
| puts: skip on month-to-date green | 20.60 / 1.38 / -10.49 | 17.27 / 1.16 / -10.49 | 25.11 / 1.67 / -8.71 |

Refuted: nothing beats the final wheel. The closest rows (monthly green, week-to-date red) match it within noise with
a worse Sharpe or drawdown. Heikin-Ashi at any length (daily, weekly, monthly, unfinished) adds nothing.

### Live script parity (`engine/reports/wheel_live_parity.py`)
`wheel_live.earnings_soon` (EODHD calendar) vs the backtest's `earnings_block` on the last 260 sessions: 82 skip days
each, 0 mismatches. 2026-12-15: no mega-cap earnings in the window (put allowed); down+intra was False on 2026-12-11.
The call signal's parity is already covered by `engine/tests/test_wheel_live.py`. Not covered: the IBKR order path
(needs a paper Gateway).

## 2026-12-15: time of day for the wheel's puts, tested several ways (engine/reports/wheel_tod2.py)

ThetaData 5-minute QQQ chains for every session 2020-03..2026-12 (1,680 sessions). At each mark the 0.20-delta 7-day put is
re-picked from the same expiry with spot from put-call parity, so a morning sale is compared at equal risk, not on the same strike.

(1) Sell the re-picked put at the mark's bid, hold to expiry, minus the close sale (EOD surface), mean % of strike per trade:
09:45 +0.0224 (t 1.82), 10:00 +0.0049 (t 0.42), 10:30 +0.0286 (t 2.65), 11:00 +0.0333 (t 3.21), 12:00 +0.0312 (t 3.23),
14:00 +0.0169 (t 2.29), 15:30 +0.0140 (t 2.55), 15:45 +0.0114 (t 2.32). The close sale itself averages +0.1500% (t 6.80).
After a down day the 11:00 sale gains +0.0558% (t 3.22, n 750), after an up day +0.0151% (t 1.21, n 930).
So mid-morning is a little better on average, about 0.03% of strike per week (about $18 per contract at a 610 strike).

(2) The user's idea, sell in the morning and buy back at 15:55: with bid in and ask out it loses at every mark
(09:45 -0.0058% t -0.80, 10:00 -0.0221% t -3.11, 15:45 -0.0092% t -6.52). Mid-to-mid it would make +0.0122% at 09:45 (t 1.74),
which the spread eats. By condition (09:45, bid/ask): years 2020-2026 between -0.0255% and +0.0232%; gap down < -0.5% -0.0344%
(t -1.79); Monday +0.0317% (t 2.28), Thursday -0.0552% (t -2.80); previous day down +0.0117% (t 1.06), mid-to-mid +0.0337% (t 3.1).
Nothing survives the spread except Monday, which is one of about 20 slices tested, so it is treated as noise. Not adopted.

(3) The final wheel's own 157 puts (99 next-session, 58 expiry-day). Same contract in the morning: +$0.48 per share (09:45,
next-session), the gap earlier seen in wheel_tod.py. Re-picked at 0.20 delta and held to expiry, the morning sale loses on
average (09:45 mean -$0.134, median +$0.150, a few big losers), and on expiry days buying the old put back at the morning
ask costs $0.609 on average at 09:45. Compounded into the wheel (approximate, strike paths after a different fill not simulated):
close (backtest) 31.29 / 1.83 / -9.56; 09:45 all puts 29.21 / 1.70 / -12.09; 11:00 30.91 / 1.80 / -11.20;
14:00 32.76 / 1.90 / -10.90; 15:30 32.33 / 1.89 / -9.85; 15:45 32.77 / 1.91 / -9.30.

Verdict: the same-contract morning premium is mostly the put being closer to the money, not free money. Once the 0.20-delta
strike is re-picked, timing differences are a few hundredths of a percent of strike and the two samples disagree (all sessions
favour 10:30-12:00, the wheel's own puts favour 14:00-15:45). Rule kept: sell in the last half hour (15:30-15:45), re-picking
the 0.20-delta strike at that moment; on expiry days let the old put expire first. The intraday round trip is refuted.

## 2026-12-15: weekly Heikin-Ashi put gate on the final wheel (engine/experiments/wheel_ha_gate_final.py)

The gate from wheel_ha_check.py (branch deck/rotation-4zb-83c8: puts only while ind.weekly_ha(n) <= 0, 36.6% CAGR at 1.5x
against a 28.5% base without the earnings skip), re-run on the final wheel (earnings skip, exp_same, 0.20 delta, 7 days,
down+intra calls). The gate is red on 36% (n4) / 35% (n6) of sessions. The fair comparison is the final wheel levered to the
same max drawdown (leverage found by bisection). All / IS <= 2023 / OOS 2024+, CAGR / Sharpe / max DD:

| run | all | IS <= 2023 | OOS 2024+ |
|---|---|---|---|
| gate n4 lev 1.5 | 34.07 / 1.54 / -12.94 | 31.00 / 1.43 / -11.85 | 38.24 / 1.69 / -12.94 |
| final at same DD (lev 1.23) | 38.61 / 1.79 / -12.48 | 41.48 / 1.87 / -11.33 | 35.94 / 1.72 / -12.48 |
| gate n6 lev 1.5 | 34.31 / 1.55 / -13.16 | 31.00 / 1.43 / -11.85 | 38.81 / 1.71 / -13.16 |
| final at same DD (lev 1.28) | 39.96 / 1.80 / -13.12 | 42.90 / 1.89 / -11.75 | 37.26 / 1.71 / -13.12 |
| gate n4 lev 1.0 | 23.39 / 1.60 / -8.54 | | 26.22 / 1.78 / -8.43 |
| final at same DD (lev 0.88) | 27.98 / 1.83 / -8.32 | | 26.75 / 1.78 / -8.32 |
| final lev 1.0 | 31.29 / 1.83 / -9.56 | | 29.62 / 1.76 / -9.56 |
| final lev 1.25 | 39.06 / 1.79 / -12.95 | | 36.59 / 1.71 / -12.95 |
| final lev 1.5 | 46.96 / 1.77 / -16.05 | | 43.52 / 1.68 / -16.05 |

Yearly % 2020..2026, gate n6 lev 1.5: 85.8 13.2 20.0 9.2 9.3 57.0 52.6; final at same DD (lev 1.28): 74.9 23.2 35.4 34.5 15.7 45.9 50.8.

Verdict: refuted. At equal drawdown the gate gives up 4.5-5.6 CAGR points and about 0.25 Sharpe over the whole period. It is
ahead only in OOS 2024+ (+1.5 to +2.3 points at 1.5x), driven by 2025-2026, while it trails badly in 2021-2024. The earlier
"candidate" result came from a base without the earnings skip. If more return is wanted, plain leverage on the final wheel
is the better lever (1.25x: 39.06 / 1.79 / -12.95).

## 2026-12-15: crash rules by distance from the all-time high (wheel_lev_ath.py, wheel_synth_crash_rules.py)

User questions: lever only when QQQ is about 30% below its all-time high? Stop selling calls (just hold) in a 30-50% crash?

Real chains, final wheel 2020-03..2026, puts on L x cash while QQQ is X below its high (all / IS <= 2023 / OOS 2024+ for the
constant rows; "frontier" = constant leverage with the same average, interpolated):
- constant 1.0x 31.29 / 1.83 / -9.56; 1.3x 40.35 / 1.79 / -13.71; 1.5x 46.96 / 1.77 / -16.05; 2.0x 62.40 / 1.75 / -21.81.
- 1.5x when >= 10% below (29.3% of days, avg 1.15x): 40.81 / 1.72 / -13.31, about the same as constant 1.3x (40.35 / -13.71).
- 2.0x when >= 10% below: 50.09 / 1.64 / -17.65, below constant leverage interpolated at that drawdown (about 51).
- 1.5x when >= 30% below (4.3% of days, all in 2022): 32.46 / 1.83 / -9.65 vs 31.29 / -9.56; 2.0x: 33.57 / 1.80 / -9.76.
  A 1-2 point gain from a single episode (the 2022 low); OOS 2024+ unchanged (29.68 vs 29.62).

Synthetic 1999+ wheel (Black-Scholes at VXN x 1.422, calls on down days, no skew), cagr / sharpe / max dd for
1999-2026 | dot-com 2000-03..2006 | GFC 2007-10..2012 | 2020-03..2026. QQQ was >= 30% below its 2000 high on 49% of days
since 2000 (it stayed under it until about 2015), so an all-time-high rule is on for most of 2001-2015.
- wheel: 30.66 / 2.21 / -35.61 | 39.72 / 1.87 / -35.67 | 37.21 / 2.63 / -18.35 | 31.36 / 2.67 / -10.53
- no calls when 30% down: 12.55 / 0.73 / -71.96 | -8.87 / -0.18 / -71.99 | 5.76 / 0.35 / -50.85 | 33.24 / 2.44 / -10.53
- no calls when 40% down: 12.55 / 0.71 / -74.08 | -9.00 / -0.16 / -74.11 | 7.64 / 0.42 / -50.85 | 31.36 / 2.67 / -10.53
- no calls when 50% down: 14.62 / 0.78 / -69.51 | -5.89 / -0.04 / -69.54 | 13.57 / 0.64 / -50.85 | 31.36 / 2.67 / -10.53
- no calls + buy shares when flat, 50% down: 15.22 / 0.81 / -69.51 | -5.89 / -0.04 / -69.54 | 14.12 / 0.66 / -53.40 | 31.36 / 2.67 / -10.53
- buy and hold QQQ: 10.22 / 0.50 / -82.96 | -13.15 / -0.22 / -82.96 | 4.14 / 0.29 / -53.40 | 18.05 / 0.79 / -35.12
- puts x1.5 when 30% down: 40.67 / 2.15 / -44.22 | 64.47 / 2.06 / -44.27 | 59.61 / 2.57 / -27.18 | 32.08 / 2.70 / -10.53
- puts x2.0 when 30% down: 51.27 / 2.06 / -52.08 | 93.04 / 2.14 / -52.12 | 85.20 / 2.50 / -35.76 | 32.79 / 2.73 / -10.53
- puts x1.5 when 10% down: 41.92 / 2.09 / -46.26; x2.0: 53.93 / 1.99 / -55.68
- puts x1.2 always: 37.11 / 2.17 / -42.04; x1.3: 40.44 / 2.15 / -45.07; x1.5: 47.29 / 2.12 / -50.78

Verdict: stopping calls in a crash is the worst idea tested here. The weekly call premium is what carries the wheel through a
long bear market; holding the shares without calls turns the dot-com era from +39.7% to -6..-9% a year and doubles the max
drawdown to about -70%. Levering only after a fall is about the same as constant leverage at the same drawdown
(1.5x at 30% down 40.67 / -44.22 vs constant 1.3x 40.44 / -45.07; 2.0x at 30% down is about 2.5 points ahead of the
constant line, a small edge on one synthetic history). On real 2020+ data the 30% rule fired only in 2022. Not adopted;
the earlier verdict stands: leverage is a constant risk dial, keep selling calls through crashes.

## 2026-12-15: what to sell on the days the wheel sells no call (engine/experiments/wheel_call_tiers.py)

Final wheel; only the call rule changes. All / IS <= 2023 / OOS 2024+, CAGR / Sharpe / max DD:

| call rule | all | IS <= 2023 | OOS 2024+ |
|---|---|---|---|
| final: 0.50 on down+intra, else none | 31.29 / 1.83 / -9.56 | 33.20 / 1.91 / -9.11 | 29.62 / 1.76 / -9.56 |
| else 0.05 delta every day | 20.44 / 1.28 / -18.05 | 23.88 / 1.33 / -18.05 | 16.33 / 1.23 / -17.30 |
| else 0.10 | 16.22 / 1.20 / -13.84 | 17.60 / 1.25 / -9.40 | 14.65 / 1.15 / -13.84 |
| else 0.15 | 17.21 / 1.32 / -14.11 | 21.06 / 1.54 / -7.64 | 12.55 / 1.02 / -14.11 |
| else 0.20 | 16.11 / 1.29 / -14.36 | | |
| else 0.05 on red days only | 23.85 / 1.45 / -16.42 | | |
| else 0.10 on red days only | 21.50 / 1.52 / -9.20 | | |
| 0.50 on 3 legs, 0.30 on 2 legs | 16.19 / 1.36 / -11.34 | 17.57 / 1.42 / -6.77 | 14.51 / 1.29 / -11.34 |
| 0.50 on 3 legs, 0.40 on 2 legs | 13.45 / 1.23 / -14.15 | 13.69 / 1.45 / -6.33 | 13.33 / 1.05 / -14.15 |
| EMA20 instead of EMA50 | 28.09 / 1.76 / -9.61 | 27.85 / 1.70 / -8.98 | 29.19 / 1.88 / -9.61 |
| EMA30 | 29.91 / 1.78 / -10.92 | 29.62 / 1.74 / -9.18 | 31.04 / 1.88 / -10.92 |
| EMA75 | 24.76 / 1.52 / -9.55 | 22.52 / 1.41 / -8.29 | 28.50 / 1.70 / -9.55 |
| EMA100 | 21.08 / 1.30 / -18.41 | 20.80 / 1.30 / -11.97 | 22.14 / 1.33 / -18.41 |
| down day (close < previous) instead of red | 31.29 / 1.83 / -9.56 | 33.20 / 1.91 / -9.11 | 29.62 / 1.76 / -9.56 |
| red or down day | 31.29 / 1.83 / -9.56 | 33.20 / 1.91 / -9.11 | 29.62 / 1.76 / -9.56 |
| residual DD score < 0.1 | 25.02 / 1.58 / -9.63 | 27.82 / 1.73 / -8.64 | 21.72 / 1.41 / -9.63 |
| residual DD score < 0.25 | 15.08 / 1.23 / -9.59 | 17.13 / 1.41 / -7.44 | 12.69 / 1.02 / -9.59 |
| residual DD score < -0.1 | 25.27 / 1.43 / -20.89 | 26.33 / 1.48 / -17.61 | 24.62 / 1.40 / -20.89 |
| residual DD score < -0.25 | 18.69 / 0.89 / -35.36 | 20.60 / 0.94 / -35.36 | 16.91 / 0.85 / -21.64 |
| red & EMA50 & (DD score < 0 or below SMA200) | 15.85 / 1.34 / -9.15 | 18.21 / 1.62 / -9.15 | 13.46 / 1.08 / -8.05 |

Verdict: the "no call" days are the wheel's edge, not a gap. Any call on those days (even 0.05 delta) costs 10-15 CAGR points:
the shares get called away in rallies and an open weekly call blocks the 0.50 call when the signal comes. Every leg variant
loses or ties; EMA30 is ahead only OOS (+1.4) and behind IS (-3.6). Down day instead of red day gives the same result.
Final call rule unchanged.

## 2026-12-15: faster re-entry after a call-away (engine/experiments/wheel_reentry.py)
The final wheel lagged QQQ in 2024 (+11.5% vs +24.8%) and in Aug-Sep 2026 because it sat in cash selling 0.20-delta puts
after a call-away while QQQ rallied (2024: May +0.8 vs +6.2 after the 04-29 call-away, Sep +0.1 vs +2.5 and Nov +1.3 vs
+5.4 after the 09-16 call-away). June 2026 was not a miss (-0.2 vs -0.3). Tested a higher put delta when flat
(all / IS <=2023 / OOS 2024+, CAGR / Sharpe / max DD):
- final 0.20: 31.29 / 1.83 / -9.56; 2024 +11.5, 2026 +38.9.
- Higher delta while QQQ is above its EMA50 with residual DD score > 0 (43% of sessions): 0.30 31.23 / 1.78 / -9.73;
  0.40 29.21 / 1.52 / -16.67; 0.50 31.95 / 1.61 / -16.82; 0.65 29.18 / 1.46 / -17.94; 0.80 27.45 / 1.39 / -17.68.
- Higher delta for N sessions after a call-away: 0.40 x5 32.69 / 1.78 / -13.19 (OOS 29.48 / 1.73 / -12.14);
  0.40 x10 32.35 / 1.75 / -13.92; 0.40 x21 29.12 / 1.59 / -13.92; 0.65 x5 30.13 / 1.55 / -21.68; 0.65 x10 26.70 / 1.37 /
  -21.01 (2024 +22.2); 0.65 x21 24.24 / 1.28 / -18.76.
Verdict: refuted. The best (0.40 for 5 sessions) adds 1.4 CAGR points for 3.6 more points of drawdown; constant 1.3x
leverage on the final wheel gives 40.35 / 1.79 / -13.71. Catching 2024's rally costs more in the years it reverses.
The July 2024 peak give-back (assigned 452 on 05-31, held with no call through the rally, 459 call sold 07-25 after the
drop, called away 08-01) is the same trade-off: calls in uptrends (call tiers, EMA20/30) all lost.

## 2026-12-15: roll check on the final wheel
Early close of a put (QQQ under its sale price, put cheaper than the premium received: buy back, sell a new lower put)
vs holding every put to expiry (all / OOS 2024+, CAGR / Sharpe / max DD): roll 31.29 / 1.83 / -9.56 | 29.62 / 1.76 /
-9.56 (63 rolls, 16 assignments); no roll 26.21 / 1.41 / -17.10 | 19.06 / 1.26 / -11.89 (20 assignments). Keep the roll.
The earnings-skip chart (qqq_chart.py earn) now draws the running peak and the lowest close since it.

## 2026-12-15: idle stretches of the final wheel (engine/experiments/wheel_idle_stretches.py)
What weekly options sold back to back in the stretches where the final wheel sells nothing would have added, per share as %
of QQQ at the stretch start, held to expiry (the call-away or assignment path they would cause is not simulated).
- Holding shares with no call (681 sessions, 10 stretches of 5+ days): total C0.10 -5.38, C0.20 -25.99, C0.30 -40.99.
  Calls only paid in the short flat/down stretches (2021-11, 2024-12, 2026-01: +0.2 to +1.3 each) and in two rallies at
  0.10 delta (2020-03..09 +1.33 while QQQ +58.4; 2025-04..11 +1.72 while QQQ +29.5); they lost in 2023-09..2024-04
  (QQQ +16.8: C0.10 -2.67) and 2026-03..07 (QQQ +26.4: C0.10 -5.72, C0.20 -5.80).
- Flat cash during the earnings skip (215 sessions, 23 stretches): 0.20 puts total -8.55, worst 2025-02-20..27 -4.50
  and 2022-08-18..25 -3.10. The skip is confirmed.
Verdict: no idle stretch is worth filling as a rule; the only gains are small and not predictable from inside the stretch.
Follow-up, same script, longer calls and bull put spreads (totals, same units):
- Held shares, calls 30/60/90-day: C0.10 -23.53 / -36.12 / -34.51, C0.20 -38.93 / -54.70 / -52.81, all worse than 7-day.
  The cached EOD chains stop at 60 DTE (data.chain_eod max_dte=60), so "90-day" is really the longest listed <= 60 days and
  180/365-day calls found no quotes (untested; needs a longer chain download).
- Held shares, bull put spread (short 0.20 put, long 0.10 put, 7-day): +12.08 over 10 stretches, gains track QQQ's move
  (+3.24 in 2020-03..09, +3.43 in 2025-04..11, +3.65 in 2026-03..07, -0.84 in 2026-01). The stretch moves add to +141.6%,
  so 0.1x extra shares would make about +14: the spread is about 0.1 extra beta, not an edge; constant leverage on the
  whole wheel is the cleaner way to take it.
- Flat cash in the earnings skip: bull put spread 7-day -8.05, 30-day -6.82, vs naked 0.20 put -8.55. Skip confirmed.

## 2026-12-15: bull put spreads while holding shares with no call (engine/experiments/wheel_held_spread.py)
Spreads sold back to back only while the final wheel holds shares and the call signal is off, P&L compounded into the
final wheel's equity at expiry, against the final wheel's constant-leverage frontier at the same max DD (1.0 31.29/-9.56,
1.1 34.58/-11.00, 1.2 37.25/-12.28, 1.3 40.35/-13.71, 1.5 46.96/-16.05, 2.0 62.40/-21.81). 84 variants (gate held or
held + QQQ above EMA50; 7/14/30 days; short/long delta 0.20/0.10, 0.30/0.10, 0.30/0.15, 0.40/0.20, 0.50/0.30, 0.20/0.05,
naked 0.30; 1 or 2 per 100 shares). Only 9 of 84 beat leverage at the same DD. Best (all | IS | OOS, CAGR/Sharpe/DD, edge):
- 7d 0.20/0.05 x2: 38.85/2.09/-11.77 | 41.20/2.20/-11.77 | 36.66/1.98/-10.69, +2.66 CAGR pts vs leverage.
- 7d 0.20/0.05 x1: 35.05/1.98/-10.43 | 37.17/2.07/-10.43 | 33.14/1.90/-9.04, +1.77.
- 7d naked 0.30 put x2: 44.89/2.17/-14.61 | 49.21/2.37/-14.61 | 40.31/1.95/-12.67, +2.17; x1 38.03/2.06/-11.86, +1.66.
- 30d 0.40/0.20 x2 +2.23 and 30d 0.50/0.30 x1 +2.00, but weak OOS (33.81 and 29.97).
For reference, the final wheel at lev 1.08 (same DD as the first spread test) is OOS 32.13/1.74/-10.60.
The 7-day short-put variants hold up IS and OOS; the EMA50 gate hurts; 0.20/0.10 x1 is -0.40 (long leg too expensive).
Candidate, not adopted: 9 of 84 is close to what selection alone gives, the spread's own assignment is treated as
cash-settled at intrinsic, and the naked put needs margin on top of fully invested shares.

## 2026-12-15: other option structures while holding shares with no call (engine/experiments/wheel_held_collar.py)
Same setup as wheel_held_spread.py (overlay on held-without-call stretches, edge = CAGR pts vs the final wheel's constant
leverage at the same max DD, frontier 0.5..1.5: 0.5 15.92/-5.00, 0.8 25.34/-7.61, 1.0 31.29/-9.56, 1.3 40.35/-13.71).
- Collar (buy put, sell call, same expiry), 7d and 30d, put/call deltas 0.10/0.10, 0.20/0.10, 0.20/0.20, 0.30/0.20 and
  put only 0.10/0.20: all lose, -3.96 (30d put 0.10 only) to -22.56 (30d 0.30/0.20); 7d 0.10/0.10 26.37/1.58/-9.68, -5.19.
  Collars do not even lower max DD (the wheel's worst DD is not in these stretches).
- Bull call (debit, buy/sell delta): 7d 0.50/0.25 +1.60 (36.20/1.97/-11.02, OOS 33.82/1.86/-10.53); 30d 0.30/0.10 +0.94;
  7d 0.30/0.10 -0.45; 30d 0.50/0.25 -1.28.
- Bear call (credit, buy/sell): 7d 0.05/0.20 -1.33, 30d -3.49; 7d 0.10/0.30 -1.82, 30d -2.49.
- Bear put (debit, buy/sell): 7d 0.40/0.15 -7.83, 30d -10.82; 0.20/0.05 7d -6.13, 30d -5.85.
- Calendars (sell 7d, buy ~30d same strike, far leg sold at the near expiry): put 0.20 -1.53, put 0.50 -5.09, call 0.50
  -4.31, call 0.20 -1.95.
- Call ratio (buy 1, sell 2): 7d 0.50/0.25 -1.67, 30d -6.83; 7d 0.30/0.10 +0.33.
- Diagonal / poor man's covered call needs long-dated calls; the cached chains stop at 60 DTE, untested.
Verdict: bullish structures (bull put spread +2.66 x2, bull call +1.60) are the only ones that beat leverage, i.e. extra
long exposure during held stretches sold as short premium; hedges and call sales lose. Bull put 7d 0.20/0.05 x2 stays the
candidate.

## 2026-12-15 Overlay grid: every structure x situation x gate on the final wheel, then daily mark-to-market
Scripts: `engine/experiments/wheel_overlay_grid.py`, `wheel_overlay_mtm.py`, `wheel_overlay_mtm_check.py`.
Grid: 19 structures (short/long puts and calls, the four verticals, collar, risk reversal, strangle, straddle, iron condor,
call fly, call/put ratios) x 7/30 DTE x size 1/2 x 6 situations from the final wheel's log (held no call, put open, call
open, cash no option, earnings skip, every day) x 34 gates (EMA50, isortino, down+intra, up/down day, RSI 30/70, RV,
put-call wing skew, ATM put vs call IV, MACD, Bollinger, VXN level, VIX term structure, IV rank, weekly Heikin-Ashi,
daily pivot, Chaikin A/D accumulation, 60d beta, asymmetric up/down beta). 12,812 variants, P&L compounded into the final
wheel's equity; edge = CAGR points vs the final wheel at the constant leverage (0.5..2.5) with the same max DD.
Skew facts: 0.20 put IV - 0.20 call IV averages 5.66 vol points; ATM put - call IV averages 0.26, put above on 53% of days.
- Expiry-booked: 2,530 variants with edge > 0, 2,207 also positive 2024+; top was risk reversal 30d every day beta low x2 +24.12.
- Daily mark-to-market (each leg at mid every session) of the top 15: every 30-day winner dies (risk reversal beta low
  -27.98, short put 0.20 30d beta low -37.08, strangle VIX backwardation -37.25); expiry booking hid in-trade losses from DD.
- Survivors, all 7-day x2 while holding shares with no call open (marked: CAGR/Sharpe/DD, edge, IS <=2023, OOS 2024+):
  - short put 0.20, ATM put IV > call IV: 45.44/2.21/-8.97, +16.12, IS +17.44, OOS +16.26 (n 102). Same on all held days
    42.97/1.98/-11.30 +7.76; 30 random-day placebos at the gate's rate mean -5.94, 95th +6.95, p 0.00.
  - bull put 0.20/0.05, same gate: 41.37/2.08/-9.01, +11.91, IS +13.54, OOS +11.59. All days +2.48; placebo mean -7.81, 95th +3.83, p 0.00.
  - risk reversal 0.20/0.20, EMA50 down: +10.03; all days +10.29, so the gate adds nothing, it is extra beta.
Caveats: the gate was picked out of 12,812 on the full period, so the 2024+ split is not a true holdout; 30 placebos only
bound p at about 0.03; 2 naked puts on top of held shares is about 3x QQQ for a week and the sample has no 2000/2008 crash;
margin not checked. Verdict: candidate (short put or bull put x2, held no call, ATM put IV > call IV), not adopted.

### 2026-12-14: RSI(14) cross down through 70, by count in the last ~90 days (`backend/rsi70_cross_count.py`)

Event = RSI(14) closes below 70 after a close >= 70; bucket = how many such crosses the name had in the trailing 63
sessions, this one included. 6,437 stocks incl. delisted, 2014-06..now, $5 / $5M floors; dem = minus EW universe;
control = every 10th day (its dem is negative too, so compare to control, not 0). t = monthly panel on dem.

| stocks, 3mo | n | raw% | P(up) | dem% | P(beat EW) |
|---|---|---|---|---|---|
| 1st | 24,322 | 1.56 | 53.9 | -3.98 | 39.6 |
| 2nd | 22,050 | 2.18 | 54.7 | -3.20 | 40.7 |
| 3rd | 16,835 | 2.52 | 54.8 | -2.70 | 41.0 |
| 4th | 11,001 | 2.72 | 55.3 | -2.12 | 42.5 |
| 5th+ | 12,430 | 2.41 | 54.9 | -1.84 | 43.3 |
| control | 452,120 | 2.66 | 55.3 | -3.30 | 40.6 |

1mo same order (dem 1st -1.63, 2nd -1.21, 3rd -1.05, 4th -0.77, 5th+ -0.91, control -1.01); 1w flat. Odds do rise
with the count, but only from below average back to average: the 1st cross is the weak one (-0.7pp/3mo vs control),
2nd/3rd = control, 4th/5th+ +1.2-1.5pp dem/3mo and +2-3pp P(beat) over a random day, raw P(up) no better than
control. SPY/QQQ: 25-38 events per bucket, noise (2nd cross 1mo P(up) 86% on n 29; 5th+ worst). No tradable edge;
at most "don't buy the first fade from overbought".

### 2026-12-14: same RSI 70 cross count, big runs: P(best close within 3mo/6mo >= +30% / +40%) (`backend/rsi70_cross_big.py`)

Same events and universe. exp = rate of random days (every 10th) of names in the same 63d realized-vol bin, weighted to
the events' vol mix (high-vol names run +30% far more often, so raw rates mislead); lift = P / exp.

| cross | 6mo P(+30%) | exp | lift | 6mo P(+40%) | exp | lift |
|---|---|---|---|---|---|---|
| 1st | 25.1 | 27.6 | 0.91 | 16.8 | 18.4 | 0.91 |
| 2nd | 25.4 | 26.4 | 0.96 | 17.2 | 17.3 | 1.00 |
| 3rd | 25.4 | 25.4 | 1.00 | 17.3 | 16.5 | 1.05 |
| 4th | 26.7 | 24.7 | 1.08 | 18.7 | 15.9 | 1.17 |
| 5th+ | 27.2 | 23.7 | 1.15 | 19.2 | 15.2 | 1.26 |

All random days: 27.1 / 17.9. 3mo same shape (+40%: 1st 0.87, 5th+ 1.25 lift, 8.9% vs exp 7.1%). Repeated fades from
overbought (4th/5th+) give ~1.2x the vol-matched odds of a +40% run; 1st cross 0.9x. Still only 1 in 5 hits +40% in
6mo, and mean 3mo return vs market was only +1.2-1.5pp over random days, so no stand-alone trade; maybe a tilt.

### 2026-12-14: RSI 70 cross count + a dip within a week (`backend/rsi70_cross_dd.py`)

After the Nth RSI(14) cross below 70, buy the first close within 5 sessions that is >= 10/15/20% under the 63d high.
exp = first-time dips of the same depth on any day (no RSI rule), same 63d-vol bin, weighted to the events' vol mix.
P(best close within 6mo >= +40%), actual / exp / lift:

| cross | DD 10% | DD 15% | DD 20% |
|---|---|---|---|
| 1st | 32.9 / 34.7 / 0.95 | 37.6 / 39.3 / 0.96 | 40.6 / 40.9 / 0.99 |
| 2nd | 34.9 / 34.1 / 1.02 | 37.3 / 39.3 / 0.95 | 39.1 / 41.0 / 0.96 |
| 3rd | 35.1 / 33.6 / 1.04 | 37.2 / 38.5 / 0.97 | 40.1 / 41.0 / 0.98 |
| 4th | 37.3 / 33.3 / 1.12 | 43.4 / 38.7 / 1.12 | 40.5 / 40.8 / 0.99 |
| 5th+ | 36.6 / 32.7 / 1.12 | 41.1 / 37.6 / 1.09 | 41.0 / 40.3 / 1.02 |

Plain dips, all vols: 21.7 / 25.5 / 29.0. 3mo +40% lift for 4th/5th+ at DD 10%: 1.26 / 1.24 (25% vs 20%); n 350-1,800
per 4th/5th+ cell. The raw 35-43% odds come from the names being high-vol (a same-vol plain dip does as well); adding
the dip does not raise the cross-count lift (1.1-1.25x, same as without it) and at DD 20% it is gone. No edge over a
vol-matched dip buy.

### 2026-12-15: RSI 70 cross count as a real trade: TP +30% / stop -20% / 126-session exit (`backend/rsi70_cross_trade.py`)

Buy the cross-day close; sell the first close >= +30% or <= -20%, else after 126 sessions; no costs. exp = random days
(every 10th) of the same 63d-vol bin in the same split. Mean trade return % (actual / exp / diff):

| split | 1st | 2nd | 3rd | 4th | 5th+ |
|---|---|---|---|---|---|
| all | 3.15 / 3.73 / -0.57 | 3.40 / 3.69 / -0.30 | 3.56 / 3.67 / -0.12 | 4.90 / 3.66 / +1.25 | 4.51 / 3.63 / +0.88 |
| SPY > SMA200 | 3.29 / 3.46 / -0.17 | 3.47 / 3.47 / 0.00 | 3.68 / 3.48 / +0.20 | 5.02 / 3.47 / +1.54 | 4.60 / 3.46 / +1.14 |
| SPY < SMA200 | 2.13 / 4.83 / -2.71 | 2.62 / 4.60 / -1.98 | 1.85 / 4.49 / -2.64 | 2.75 / 4.21 / -1.47 | 2.50 / 4.26 / -1.76 |
| stock < SMA200 | 0.31 / 3.23 / -2.92 | 0.31 / 3.23 / -2.92 | -0.70 / 3.17 / -3.88 | 0.88 (n 112) | 7.84 (n 32) |
| before 2020 | 1.44 / 2.23 / -0.79 | 1.66 / 2.32 / -0.66 | 2.10 / 2.42 / -0.32 | 4.76 / 2.45 / +2.31 | 3.84 / 2.46 / +1.39 |
| 2020+ | 3.94 / 4.41 / -0.47 | 4.24 / 4.37 / -0.13 | 4.30 / 4.34 / -0.04 | 4.98 / 4.32 / +0.66 | 4.86 / 4.27 / +0.59 |

n: 4th/5th+ 9,859 / 11,242 all, 9,369 / 10,759 with SPY > SMA200. Stock > SMA200 split: 4th +0.76, 5th+ +0.37.
P(TP +30%) 4th/5th+ 24.6 / 25.1 vs exp 22.5 / 21.6; win% 56.6 / 56.8 vs 55.1 / 55.5. Holds in both eras but halves
after 2020 (+2.3 to +0.7pp). Best cell: 4th cross, SPY > SMA200: +1.5pp per 6-month trade over a vol-matched random
buy, ~+3pp/yr before costs; no stand-alone strategy. Clear avoid: the 1st-3rd cross when SPY or the stock is under its
SMA200 (-2 to -4pp per trade).

### 2026-12-15: RSI 70 fade veto in the flagship: refuted

Knob `rsi70_veto` (formation month-end): skip a pick whose highest RSI(14) cross below 70 in the last 21 sessions was
the 1st-3rd in 63 sessions; "trend" = only if the stock < SMA200 or SPY < SMA200, "any" = always. Flagship
(`FLAGSHIP_TRACE=1 CONFIG=flagship KW='{"rsi70_veto": ...}'`), 122 months:

| book | total | CAGR | Sharpe | DD | t |
|---|---|---|---|---|---|
| flagship (base, reproduced) | 26,994% | 73.5 | 1.92 | -18.6 | 6.11 |
| veto "trend" | 19,407% | 68.0 | 1.72 | -26.0 | 5.50 |
| veto "any" | 9,910% | 57.3 | 1.52 | -22.7 | 4.85 |

Both worse on every line, DD included: the flagship's picks that just faded from overbought are its winners
(momentum + cheap P/B), not the stock-wide average. Knob reverted, not kept. The RSI 70 cross-count study ends here:
4th/5th+ tilt +0.6-0.7pp/trade since 2020, no stand-alone trade, no flagship veto.

## 2026-12-15: 10 put-gate conditions on the final QQQ wheel, refuted
`engine/experiments/wheel_gates10.py`. New puts only when the condition holds vs only when it does not; read at the close, warm-up days keep puts. [all | IS <=2023 | OOS 2024+] CAGR / Sharpe / max DD.

| gate | yes side | NOT side |
|---|---|---|
| final (no gate) | 31.29 / 1.83 / -9.56 \| 33.20 / 1.91 / -9.11 \| 29.62 / 1.76 / -9.56 | |
| MACD hist > 0 (50% of days) | 13.41 / 1.22 / -12.84 | 21.56 / 1.66 / -9.41 |
| close > upper BB(20,2) (5%) | 3.53 / 2.11 / -3.72 | 31.37 / 1.84 / -9.13 (IS 33.06 / 1.90, OOS 29.99 / 1.81) |
| close < lower BB (5%) | 10.98 / 1.05 / -9.73 | 30.26 / 1.75 / -10.58 |
| VXN > 1y median (42%) | 21.43 / 1.44 / -9.91 | 18.39 / 1.54 / -8.64 |
| VIX > VIX3M (7%) | 15.09 / 1.29 / -8.64 | 19.19 / 1.50 / -11.62 |
| put IV rank > 0.5 (43%) | 23.45 / 1.50 / -10.38 | 18.16 / 1.45 / -9.27 |
| weekly HA green (64%) | 9.16 / 0.91 / -16.50 | 23.39 / 1.60 / -8.54 |
| close > floor pivot (56%) | 20.11 / 1.30 / -14.98 | 24.61 / 1.37 / -17.43 |
| Chaikin A/D > EMA20 (70%) | 15.44 / 1.21 / -13.30 | 18.28 / 1.25 / -17.43 |
| QQQ 60d beta to SPY > 1y median (57%) | 15.99 / 1.56 / -9.64 | 18.01 / 1.34 / -10.86 |
| asym beta 120d > 1y median (48%) | 19.67 / 1.40 / -10.66 | 17.99 / 1.21 / -13.14 |

No gate beats selling puts every day: fewer puts lose more premium than the gate saves. The only tie is skipping the 5% of days above the upper band (Sharpe 1.84 vs 1.83, IS slightly worse): noise. VXN / IV rank high side wins OOS but loses IS. Weekly HA red was already tested with 1.5x leverage (memory: wheel weekly HA put gate). Do not re-propose these gates.

## 2026-12-15: when to buy back the short put; event IV spike then crush roll
`engine/experiments/wheel_buyback_tod.py`: the 57 final-wheel rolls that have 5-minute quotes (of 63). The closed put's ask at each mark vs 15:55: median +56% at 09:45, +27% at 12:00, +2% at 15:30. Its mid IV is 7% above the 15:55 value at the open and falls all day. Buying back alone is cheapest at the close.

Rolling both legs at a mark vs 15:55, net credit in $/share:
- Same two contracts: +0.17 to +0.21 from 09:35 to 11:00 (t up to 3.6, about +35-50 bp/yr). The new strike was picked at the close, so this uses close information.
- New put re-picked at 0.20 delta at the mark and held to expiry: mean +0.08 to +0.24, but median below 0 and only 30-39% better before 15:00. t is at most 1.6. No edge, same as the morning put-sale illusion.
- IV-dip rule (roll at the first mark where IV is k% under its 09:45 value): +0.12 at k 5%, +0.02 at 10%, 0 at 15-20%.

`engine/experiments/wheel_ivcrush_roll.py`, with a new `wheel(sig_same=)` knob: roll_sig closes and re-sells at the same close. IV is the ATM 7-DTE put IV. Spike = yesterday's IV >= s x its prior 20d median; crush = today's IV <= (1-k) x yesterday's. On crush days, buy back the put if it is in profit and roll. [all | IS | OOS] CAGR / Sharpe / DD:

| rule | result |
|---|---|
| final | 31.29 / 1.83 / -9.56 \| 33.20 / 1.91 / -9.11 \| 29.62 / 1.76 / -9.56 |
| spike 1.15x, crush 10%, same close | 31.93 / 1.83 / -9.51 \| 33.67 / 1.91 / -8.64 \| 30.45 / 1.76 / -9.51 |
| spike 1.15x, crush 15%, same close | 31.95 / 1.83 / -9.66 \| 34.16 / 1.93 / -8.64 \| 29.88 / 1.74 / -9.66 |
| spike 1.0x (any day), crush 10-15%, same close | 29.25-31.02, Sharpe 1.66-1.73, DD -13 to -14 |
| spike 1.3x, crush 10-15%, same close | 31.14-31.22 / 1.80-1.81 |
| any rule at the next close | 29.2-31.0, DD up to -16.4 |
| crush 25% | 31.34 / 1.82 (32-48 days, ~= final) |

The day after a spike close, with a put held (113 sessions, 26 ending in a 15%+ crush), the held put's IV vs the prior close at 09:45 / 12:00 / 15:55 is:
- all sessions: 1.06 / 1.03 / 1.01
- crush days: 1.01 / 0.96 / 0.95

The crush builds through the day; it does not land at the open. The ask on crush days is 1.86x the 15:55 ask at 09:45 and 1.23x at 12:00, so the close is still the cheapest buyback. Verdict: +0.6 CAGR at spike 1.15x only. The neighbours (1.0x, 1.3x, the next close) are flat or worse, so this is a fragile grid point, not adopted. Watch only.

### Re-picked roll timing at other expiries (2026-12-15)
`wheel_buyback_tod.py`: the new put is re-picked at 0.20 delta at each mark in the expiry nearest 7 / 14 / 21 / 30 DTE and held to expiry, vs the same at 15:55.
- At every DTE, the median is below 0 before 15:00, and the roll beats 15:55 only 29-50% of the time.
- 30 DTE has the best mean (+0.30 to +0.40 $/sh at 10:30-12:00, t 1.6-1.9) but a negative median, so a few big days carry it.
- 15:30-15:45 is about equal to 15:55. No expiry makes rolling earlier in the day pay.

## 2026-12-15: Friday put delta by the week's move or weekly candle, refuted
`engine/experiments/wheel_friday_delta.py`. Only at the week's last close, the delta is 0.10 / 0.15 / 0.25 / 0.30 for one bucket; every other day stays at 0.20. Buckets:
- week's % move: < -3, -3..-1, -1..+1, +1..+3, > +3
- weekly candle at 16:00: green, red, doji, hammer, shooting star, green or red marubozu

Final: 31.29 / 1.83 / -9.56.
- Best cells: doji at 0.30 (31.41 / 1.77) and red week at 0.25 (31.38 / 1.83 / -9.23). Both are +0.1 CAGR: noise.
- Lower delta after down weeks hurts badly: red at 0.10 gives 18.16, < -3% at 0.10 gives 24.26. The premium after a down week is the wheel's income.
- 0.30 after green / up weeks lifts DD to -16.
- Hammer / shooting star / marubozu move nothing (8-40 weeks).

Keep a fixed 0.20.
### 2026-12-15: upside vs downside beta (`backend/updown_beta_study.py`)

Question: are there stocks that rise with SPY but don't fall with it (high b_up, low b_dn), and can we hold them?
Daily candle universe (2,826 names, price >= $5, 63d median $vol >= $5M, ~1,530/month), month-end sorts on trailing 252d
b_up (SPY up days), b_dn (SPY down days), asym = b_up - b_dn; equal-weight quintiles held 1 month, 2016-11..2026-11.
Names with a daily move > 50% in the window dropped (unadjusted splits gave b_up ~300); forward month clipped 1/99 pct.
- Persistence, Spearman trailing vs next 252d: beta +0.67, b_up +0.44, b_dn +0.49, asym +0.03 (57% of months > 0).
  The asymmetry is noise: beta persists, the up/down gap does not.
- cagr / sharpe / maxdd / up-capture / down-capture (SPY 14.0 / 0.93 / -23.9 / 100 / 100; EW all 9.9 / 0.59 / -30.9):
  asym Q1 (lowest) 11.6 / 0.59 / -37.5 / 112 / 128; Q2 12.3 / 0.72; Q3 10.6 / 0.68; Q4 8.9 / 0.57;
  Q5 (highest) 5.4 / 0.36 / -35.9 / 93 / 133. Top-asym names fall MORE than SPY next month (down-capture 133) and
  earn least: the gap mean-reverts. Top-third b_up + bottom-third b_dn (85 names/mo) 8.1 / 0.49 / -32.2 / 90 / 110.
- Low b_dn alone (Q1) 7.5 / 0.60 / -21.9, down-capture 66 but up-capture 61: it is just low beta.
Verdict: no edge. A stock-level "up with SPY, not down" profile can't be picked from history; it only exists bought
as convexity (calls, put-protected stock), at a price. Not tested: options version (already covered by tail-hedge work).
Follow-up, "it could be accumulation" (same script, section 3): if a high up/down gap is buying support it should pay
over 3-12 months and line up with volume. A/D = 63-session change of the accumulation/distribution line / 63d avg volume.
Forward excess vs the equal-weight universe, % (t over dates, overlapping): asym Q5 x3 -0.69 (t -2.9), x12 -0.87;
asym63 (63d window) Q5 x3 -0.22, x12 +0.12: the gap alone stays useless at any horizon. A/D alone carries it:
ad Q5 x3 +0.74 (t 3.2), x12 +1.41; ad Q1 x3 -1.34 (t -5.6), x12 -3.30 (distribution is the stronger side).
asym Q5 & ad Q1 x12 -5.03 (t -5.5): a stock holding up while volume distributes is the worst cell.
Monthly-held EW (cagr / sharpe / maxdd / upcap / dncap): ad Q5 13.1 / 0.81 / -24.7 / 96 / 96; asym63 Q5 & ad Q5 (~54
names) 18.6 / 0.95 / -29.4 / 118 / 102, 3m vs EW +1.52 (t 2.2 on 40 non-overlapping quarters). That cell was picked after
looking at 8; halves: 2016..2021-06 28.1 / 1.39 vs SPY 18.1 / 1.17, 2021-07..2026 10.9 / 0.60 vs SPY 10.6 / 0.73;
69% of names replaced monthly, before costs. Verdict: accumulation is real but it is the A/D volume signal, not the
beta asymmetry; the combo only ties SPY in the recent half and is far below the flagship (Sharpe 1.92). No trade.

### 2026-12-15: QQQ A/D (and OBV) on the final wheel (`engine/experiments/wheel_ad_gate.py`)

Final wheel (earnings skip, exp_same, lev 1, 2020-03..2026) 31.29 / 1.83 / -9.56 (cagr / sharpe / max dd). Flow = line
change over n sessions / (avg volume x n), prior session. IS <= 2023 / OOS 2024+.
- Put gate (no new put while distributing), 8 variants (A/D, OBV x 21/63 sessions x "< 0" / own-1y pct < 20%):
  7.45-21.16 CAGR, none better on DD than the final. ad63 < 0 21.16 / 1.42 / -10.43; obv63 1y pct 18.17 / 1.47 / -8.64.
- Rule switches (user: "use it to switch call, put rules"), dist = flow < 0:
  calls also when dist: ad21 12.90, ad63 20.72; calls only when dist (sig & dist): ad21 26.44 / -17.40, ad63 20.58 / -27.53;
  put delta .10 dist / .20: ad21 21.63, ad63 25.36; put delta .20 dist / .30: ad21 29.56 / -14.02, ad63 29.30 / -17.89;
  call delta .50 dist / .30 (otherwise): ad21 **32.60 / 1.74 / -14.58** (IS 34.12, OOS 31.41 vs 29.62), ad63 28.63 / 1.59.
- Controls for ad21 call .50/.30: call .30 always 28.80 / 1.59 / -13.70; reversed (.30 dist / .50) 27.83 / 1.68;
  random 21-session blocks with the same .50 share, 5 seeds, 26.43-28.59. So the A/D timing beats its placebo by ~4 CAGR,
  but vs the final it is +1.3 CAGR for -5 pts DD and -0.09 Sharpe, best of 10 switches, and +13 of it is 2020 alone
  (71.6 vs 58.3; 2022 19.5 vs 26.6). At matched DD the final with leverage (lev 1.23: 38.61 / -12.48) is far ahead.
Verdict: no change to the live wheel. Weak lead only: "call delta .30 unless QQQ ad21 < 0" if re-tested out of sample.
### 2026-12-15: Fed-official hawkish / dovish headlines and QQQ (`engine/experiments/fed_speak.py`)
Trigger: Musalem 2026-12-14 05:35 ET "a few more rate increases" (CNBC). That headline is not in the Polygon feed; QQQ
that day -1.37% close-to-close (open 641.58, close 631.80), after -3.23% / +1.26% on 12-10 / 12-11, so the move sits
in an AI-capex + hike-fear week, not on one speech. Data: every Polygon news headline 2021-06..2026-12 (~6k/week),
kept when it names a Fed official + "Fed"/FOMC + a hawk word (hike, tighten, higher for longer, more work...) or dove
word (cut, pause, patient...), one event per official/day; 269 events, 61 with a named official (rest are generic "the
Fed's rate hike" commentary). Event day = first close after publication.
- Event day QQQ return, hawk minus all days: -0.01pp (t -0.06). Named hawk and dove groups: no sign difference.
- Intraday, publication to +60 min / to close (in-session only): hawk +0.17% to close (n 72, t 1.6), named hawk +0.22%
  (n 13); dove +0.15%. No sell-off after hawkish headlines.
- +5d after hawk: +0.62pp over base (t 2.2), but overlapping windows, 2022-23 bear-rally clustering, and headline regex
  mislabels ("no rush to cut" = dove bucket), so not a signal.
Fed speakers' headlines carry no tradable QQQ effect; the market reacts to CPI/FOMC/data, speakers mostly repeat the
dots. No wheel change.
- 30/60/90 days (21/42/63 sessions), excess over all-days mean (base +1.1 / +2.3 / +3.6%): hawk all -0.15 / -1.15 / -1.21pp
  (n 148, t -0.3 / -1.4 / -1.2); hawk named +1.0 / +1.1 / +2.6pp (n 30, t < 1.4). Dove all +1.3 / +1.3 / +2.4pp (t 2.6 /
  2.1 / 3.4) but events cluster (Jan-Feb 2024 rally); keeping only events >= window apart: hawk +1.0 / +0.2 / -0.3pp,
  dove +0.6 / +0.2 / -0.1pp, all t < 0.9 (n 14-31). No 1-3 month effect either.

## 2026-12-15: held-no-call extra put, bug-fixed rerun, walk-forward, costs, gap shock, bootstrap; Sortino and VWAP gates

Candidate from the overlay grid: while the final wheel holds QQQ shares with no call open, sell extra 7-day puts, k per
100 shares of equity, marked daily at mid, ITM legs bought back at the ask, losses financed at T-bill + 1.5%, Reg T margin.
Edge = CAGR points over the constant-leverage frontier (0.5-2.5x final wheel) at the same max drawdown.
Scripts: wheel_gated_put_check.py, wheel_exdiv_check.py, wheel_spread_rr_check.py, wheel_skew_delta.py, smile_ratios.py,
wheel_synth_crash_gated.py, wheel_overlay_walkforward.py, wheel_extra_put_real.py, wheel_sortino14.py, wheel_vwap.py.

Bugs fixed before the rerun (all results below are on fixed code): ex-dates read from Polygon's dividend list (adj_close is
split-only), stop exits no longer re-enter the same day, forced re-entry requires held-no-call, entry-day margin counted,
skew terciles use expanding quantiles (no look-ahead), stale marks floored at intrinsic, crash sim marks time value.

- The ATM put IV > call IV gate is mostly a dividend artefact: it fires 82% of the time when an ex-date falls within 9 days
  vs 50% otherwise (gap +2.21 vs +0.08 vol points), but per-trade profit is not from those weeks (+0.318% n 11 vs +0.353%
  n 91; ex-date weeks are 13% of gate days). Thresholds are unstable (> +0.25 pts x2 +5.79, > +0.5 +10.51, > +1 -7.97).
- Gated put 0.20 x2: 45.42 / 2.21 / -8.97, edge +16.11 (IS +17.43, OOS +16.23); x3 52.95 / 2.34 / -9.36, +22.32;
  > +0.5 pts at x3 49.95 / -11.52, +14.29. Bull put 0.20/0.05 x2 +11.89. 3-30 day expiries all negative IS or overall;
  rolls: out +12.06, wheel +0.36, take-50% -12.51; stop 3% +10.03. Margin max 0.45-0.92, never a call in sample.
- Skew/delta: fixed 0.20 best; every-day puts earn most in the lowest gap quintile, calls lose in every quintile.
- Synthetic 1999-2026 (VXN x calibrated m 1.422 x 2020+ smile ratios): wheel 30.64 / -35.61, put 0.20 x2 every day
  34.44 / -36.29, put 0.10 x2 32.72 / -32.16; 14-30 day versions blow up (dot-com 14d DD -70%).
- Walk-forward (96 variants, pick best edge to year N-1, trade year N, 2021+ stitched): 37.25 / 2.02 / -12.02, edge +6.34
  vs plain wheel 26.31 / -9.56 over the same years. Picks: 0.30 put in 2021 and 2023 (both lost, -3.98 / -5.07), 0.20 put
  7d no roll 2022, 2024-26 (+6.89 / +6.92 / +20.79 / +28.19). IS (<=2023) pick = 0.20 put 7d, OOS edge +16.23, rank 5 of 97.
- Every held-no-call day (no gate), real chains: put 0.10 x2 38.02 / 1.99 / -8.82 edge +9.19 (IS +11.83, OOS +7.60);
  0.15 x2 +6.31; 0.20 x2 42.94 / -11.31 +7.74; x3 versions +5.05 to +8.42.
- Costs ($0.65 per contract per leg, fills 25/50% of the spread past bid/ask): -0.1 to -0.6 edge. Not a problem.
- Overnight gap shock with the extra puts open (shares + puts at intrinsic): -10% gap loses 30% of equity at x2 (40% at
  x3) and puts maintenance at 1.15-1.19x equity (1.90 at x3) = margin call; -20% gap loses 60% (x2). Plain 1.0x loses 10%.
- 21-day block bootstrap, 2,000 paths, CAGR p5/p50/p95 | P(DD < -20%): plain 1.0x 22.2/31.7/42.9 | 0%; 1.3x 28.0/40.9/56.3
  | 6%; 1.5x 32.4/47.7/66.4 | 17%; put 0.10 x2 27.2/38.6/51.8 | 1%; put 0.20 x2 29.8/43.4/59.4 | 4%; put 0.20 x3
  33.6/49.5/68.4 | 13%.
Verdict: the extra put beats plain leverage by a few CAGR points honestly picked (+6 walk-forward, +2 to +4 synthetic), the
IV gate is not trustworthy, and the gap risk is a margin call on a -10% night. Candidate for paper trading only, not live.

Sortino / RSI of Sortino (user idea): rolling 14-day Sortino of QQQ, crossings of 0 and its 14-day mean, RSI(14) of the
Sortino (crossings of 50, 30 up, 70 down, its own 14-day mean), as put gates / extra call triggers on the final wheel and as
a QQQ in/out switch. Final wheel 31.29 / 1.83 / -9.56. Every gate loses 9-28 CAGR: best puts only RSI(Sortino) < 50 21.48 /
-15.31, Sortino < 0 21.06 / -9.14, calls also on Sortino down-cross of 0 22.70 / -10.46. RSI(Sortino) never fell below 32.7
since 2019, so the 30 up-cross never fires. QQQ switch: all below buy-hold 17.15% (best Sortino > 0, 11.26 / -28.81).

VWAP (user idea): close vs session VWAP (5-min bars), rolling 14-day VWAP, weekly and monthly anchored VWAP, crossings up and
down, same gates. Every gate loses: best session VWAP puts 5d after up-cross 28.25 / -17.35, weekly anchored same 28.37 /
-17.21; weekly anchored calls on down-cross 19.79 / 1.77 / -7.64 (Sharpe below the wheel, so worse than de-levering). QQQ
switch: all below buy-hold (best monthly anchored 12.18 / -26.01). Note: daily bars start 2019-01, the "from 2000" timing
rows cover 2019 on. No wheel change from either.
## 2026-12-15: news-day gaps across all US stocks (fade, follow, bounce), refuted
Goal: a news-driven stock trade with 100% CAGR. Data: Polygon grouped daily 2017+ (every ticker that traded, delisted
included, unadjusted; ticker-days within 10 days of a split dropped), letters-only tickers.
- `gap_news`: 8,799 gap >= 20% days on >= 3x volume. Gap up: open->close -0.85% (median -1.32%), 5-day -0.97%. Gap down
  open->close -2.3%, but the volume filter uses the full day's volume (not known at the open): look-ahead, the
  continuation is an illusion (see gap_short). $20+ stocks closing in the bottom 20% of the range: next day +1.2-1.6%.
- `gap_bounce` (buy a big down day on heavy volume closing at its low at the close, sell next close, 10 bps/side;
  324-cell grid, pick on 2017-2021): IS-best Sharpe 0.47, OOS CAGR -43%; median cell IS Sharpe -0.19, OOS -0.86.
- `gap_short` (short gap-downs open->close, no look-ahead, 20 bps/side; 192 cells): median cell -0.3%/trade, IS Sharpe
  0.38, OOS -0.53. IS-best cell ($5+, $1M+, gap 20%, top 3) IS CAGR 108% / Sharpe 1.37, OOS 3.5% with DD -97%; years
  swing -85% to +701%. The short's worst intraday point: median +8% above the open, 90th pct +27%: unholdable.
- `orb_news` (opening-range breakout on the 10 biggest liquid gappers a day, Zarattini-Aziz "stocks in play" style:
  09:30 5-min bar direction, stop entry at its high/low, stop 0.1 ATR(14), exit at the close, 1% risk, 5 bps/side +
  $0.005/share; executed on 1-minute bars, 2018+): 18,555 trades, gross -0.13%/trade, net -0.28%, 10% win, 89%
  stopped; CAGR -90% IS and -94% OOS. On 5-minute execution it looked even worse (-99.9%), half of it a fill bug (stop
  on the entry bar filled at that bar's open) and half the 5-min bar not resolving entry vs stop. By opening-bar volume
  share (the paper's selector, proxied by first-bar dollar volume / median daily dollar volume): the top quintile is
  the worst (gross -0.27% IS / -0.32% OOS); no quintile is positive after costs. Refuted.

## 2026-12-15 - Flagship: skip names with weak volume flow (A/D, OBV), refuted

`backend/survivorship_smallcap_study.py` kwarg `ad_skip=(measure, q)`: each month skip picks in the universe's bottom q
on volume flow (ad3 = A/D line 3-month change / (63d avg volume x 63); ad1 = 1-month A/D; obv3 = 3-month OBV, same
scale; no data = keep). `FLAGSHIP_TRACE=1 KW='{"ad_skip": ["obv3", 0.2]}'`.

| run | total | annual | Sharpe | max DD | t |
|---|---|---|---|---|---|
| flagship (no skip) | +26,994% | 73.5% | **1.92** | -18.6% | 6.11 |
| ad3 bottom 10% | +19,636% | 68.2% | 1.80 | -18.6% | 5.73 |
| ad3 bottom 20% | +12,160% | 60.5% | 1.60 | -27.7% | 5.09 |
| ad1 bottom 20% | +12,380% | 60.8% | 1.64 | -23.6% | 5.21 |
| obv3 bottom 20% | +31,402% | 76.1% | 1.90 | -25.6% | 6.07 |

None beats the flagship on Sharpe (user prefers Sharpe). obv3 adds +2.6 annual at -7pp DD, best of 4, likely luck. No change.

## 2026-12-15 — Reddit intraday setups on QQQ / SPY 5-minute bars (`experiments/intraday_reddit.py`)

2017-2026, 1x, 1 bp a side, per-trade mean / t, columns <2021 | 2021+. Gap fade (fade a >0.25 / 0.5 / 1% gap at the
open, out at the prior close or the close), gap and go, first-30-minute continuation, last-30-minute momentum
(Gao et al.: prior close -> 10:00 sign, traded 15:30-15:55), lunch fade, power hour (always / only on up days),
prior-day high / low break. Nothing has |t| > 1.5 with a positive mean in both halves: gap fade QQQ 0.25% -5.4bp /
-2.1bp, 0.5% -8.8 / -0.9; gap and go -3 to +15bp, t < 1.3 and changing sign; PDH break QQQ +2.3 / +5.6bp (t 0.5 / 1.2),
SPY -5.4 / +0.7. Last-30-minute momentum is significantly negative from 2021 (QQQ -3.4bp t -4.4, SPY -2.8 t -4.3) but
that is mostly the 2 bp cost: the reversed trade nets ~-0.6bp. Power hour always -2.3 to -2.9bp. Refuted.
(A first run showed gap fade at 100% wins: the gap-fill target test had the sides swapped; fixed.)

## 2026-12-15 — Reddit pairs trading (r/algotrading), 18 classic pairs (`experiments/pairs_reddit.py`)
z-score of log(A/B) over 60 days. Short the spread at z > 2 and long at z < -2, out at |z| < 0.5; also 1.5/0 and 2.5/0.5.
Dollar-neutral, half the book per leg, 1 bp a side. IS 2017-2021 | OOS 2022+. Pairs: KO/PEP, XOM/CVX, V/MA, HD/LOW,
GLD/GDX, GLD/SLV, JPM/BAC, MSFT/AAPL, GOOGL/META, UNH/CVS, WMT/COST, MCD/YUM, SPY/QQQ, XLE/USO, EWA/EWC, T/VZ, UPS/FDX,
MS/GS. Equal-weight books: 2/0.5 IS Sharpe 0.47 / 0.9% CAGR, OOS 0.25 / 0.5%; 1.5/0 IS 0.86 / 2.1%, OOS -0.19 / -0.5%;
2.5/0.5 OOS 0.39 / 0.6%. Correlation to SPY 0.1-0.15. KO/PEP, the textbook pair, has an OOS Sharpe of -0.6 to -1.0.
Only MS/GS and MCD/YUM are positive in both periods across all three settings, at 2-5% CAGR. Returns are around 1% a
year on gross 1x, so even at 5x leverage this is nowhere near the wheel. Refuted.

## 2026-12-15 — Reddit call / put walls (r/Daytrading 1domoxh, user link) on SPY / QQQ / IWM (`experiments/walls.py`)
Call wall = the strike with the most call OI, put wall = the strike with the most put OI. Expiries up to 30 DTE, strikes
within 10% of the prior close, OI known at the open (ThetaData). 2020-2026, 1747 days; IS <= 2023 | OOS 2024+.
(a) "Walls hold a majority of the time": once price trades through a wall, the close stays back behind it 41-58% of the
time vs 45-55% at a placebo level the same distance away (call walls SPY 45% vs 47%, QQQ 43% vs 45%, IWM 51% vs 48%;
put walls SPY 56% vs 50% on only 68 days, QQQ 49% vs 50%, IWM 58% vs 55%).
(b) "Walls bound the range": the close lands inside [put wall, call wall] SPY 82% vs placebo 80%, QQQ 67% vs 66%.
The walls sit about +1.5% and -4.5% from the open, so the range is wide by construction.
(c) "Walls shifting up is bullish": the sign is backwards. Open-to-close return for s > 0 minus s < 0 is SPY -0.06%,
QQQ -0.19%, IWM -0.10%; over 5 days -0.19 / -0.36 / -0.14%. Going flat when the walls shift down: SPY 9.8% CAGR / Sharpe
0.65 vs buy-hold 12.0% / 0.69; QQQ 5.7% / 0.37 vs 17.1% / 0.77. Only IWM is higher (8.6% vs 6.9%), and only in IS
(OOS 2.6% vs 10.2%). Long only when the walls shift up loses money everywhere. Refuted: walls carry no information beyond
distance.

## 2026-12-15 — Reddit stock-picking factors, cross-sectional and point-in-time (`experiments/stock_factors.py`)
Each January, the top 500 US stocks by dollar volume on the year's first session, delisted names included (4957
ticker-years), held that year only. Factors: momentum 12-1 / 6-1 / 3-1, 1-week and 1-month reversal, 52-week-high
proximity, SMA200 distance, 60-day volatility (low and high), max daily return, RSI(14), IBS, 20-day volume surge.
Long the top or bottom decile or quintile, or the decile spread. Rebalanced weekly or monthly, 10 bp a side: 156 books.
Score = Sharpe of the excess over the equal-weight universe (IS 2017-2021 Sharpe 0.73 / 13.0% CAGR; OOS 2022+ 0.26 / 3.3%).
IS-vs-OOS rank correlation +0.65, so factor ranks persist better than the timing rules in the mass test. Only 35% of
books have a positive OOS excess. The best IS books do not carry over: vol-surge spread 0.58 -> 0.40, IBS-low spread
0.58 -> 0.27, 1-week reversal bottom decile IS 22.6% CAGR -> OOS 5.5%. The best OOS long-only book is the 12-1 momentum
top decile, weekly, at 15.6% CAGR / Sharpe 0.57, and it lagged the universe IS. The best OOS book overall is the
12-1 momentum decile spread, weekly: 22.8% / Sharpe 0.69, but only -1.7% / 0.11 IS, so you could not have picked it. Sharpe
stays under 0.7 everywhere.
Behind QQQ, and far behind the wheel (31% / 1.83). Refuted as a strategy. Momentum and reversal exist, but they are small.

## 2026-12-15 — Reddit 0DTE SPY credit spreads, iron condors and the long-option scalp (`experiments/zerodte.py --every 5`)
SPY same-day expiries from 2021 (Mon/Wed/Fri before 2022-11-14), every 5th session, 5-minute NBBO. Short strike at
|delta| 0.05 / 0.10 / 0.20, $1 wide, entered 10:00 / 12:00 / 15:00. Exits: hold to the close, take profit at 25% / 50%,
stop at 2x credit, both, and the r/options "breakeven IC". Sold at the bid and bought at the ask, with 'mid' as the
cost-free reference. Return per trade on risk (width - credit). IS <= 2023 | OOS 2024+.
- 10:00 entries lose: condor hold -1.8 / -3.0 / -5.6% per trade, puts -2.0 / -2.9% at 0.10 / 0.20. At mid they are
  about flat, so the bid/ask spread is the whole loss.
- Take-profit makes things worse (r/thetagang's "take 50%": 10:00 condor 0.10 -4.5%). Stop at 2x and the breakeven IC
  lose heavily (-2 to -4% per trade, t down to -22): stops sell the noise.
- Long ATM 0DTE scalp at 10:00 (+20% / -50% / 30 min, r/options 1n8dxub): calls -8.0% per trade (t -3.7), puts -0.2%.
  Refuted.
- 15:00 entries are the only positive group. Put 0.05: +1.21% per trade, t 9.7, 99% win, worst -9%, but only 93 trades,
  because many days had no fillable strike. IS +1.33% / OOS +1.12%. Put 0.20: +2.23% (t 1.4) hold, +2.01% (t 2.4) with
  a 2x stop. Condor 0.20: +3.7% (t 1.4). These are last-hour short-gamma trades, and a fat-tail loss may simply not
  have shown up in 93-253 samples. This is the same short-put premium the wheel already earns. LEAD only; rerun on
  every day before any use.
**Every-day rerun (`--every 1`, 1,250-1,300 trades per variant, rows in engine/.cache/zerodte_SPY.parquet):**
- 10:00 still loses (condor 0.10 -0.9% per trade). The long ATM scalp: calls -3.2% (t -3.2), puts -2.4%. Refuted.
- 15:00 0.05-delta put: +0.4%, no longer special; the every-5th-day sample was luck.
- **15:00 entry, 0.20-delta, held to the close.** Call spread +2.86% per trade (t 4.1), put spread +2.2% (t 2.6). Iron
  condor +5.06% (t 4.8), with a positive mean every year 2021-2026 (1.1 / 4.5 / 4.8 / 4.7 / 4.8 / 8.5%). These use
  bid/ask fills. 6.8% of trades are full losses, so the tail is sampled, 2022 included. Correlation to QQQ +0.05.
- Sized as a book risking f of equity a day, before commission: f 2% 23.2% CAGR / DD -13.4%; f 5% 64% / -31%.
- The catch is commission. On $1-wide SPY spreads with a ~$0.17 credit, 4 legs at $0.25 a leg cut the trade to +3.9%
  (f 2%: 17.0% CAGR), and at $0.65 a leg to +1.9% (t 1.8, 7.9% CAGR). On SPX 10-wide spreads, commission per dollar
  of risk is about 10x smaller, but SPX data is not tested here.
- Stops (sl2x) and take-profits remove most of the edge, and so do 10:00 / 12:00 entries.
**LEAD, the strongest of the Reddit round: last-hour 0DTE 0.20-delta iron condor, held to the close.** Not adopted.
Next: test on SPX/XSP quotes with real commissions and as a sleeve next to the wheel (daily returns, matched DD).

## 2026-12-15: held-no-call extra put, wing / vol-scaled variants, synthetic crash run; Sortino windows

Scripts: `engine/experiments/wheel_extra_put_wing.py`, `wheel_synth_crash_wing.py`, `wheel_sortino_windows.py`.
`wheel_gated_put_check.path` now also takes k as a function of the entry day (vol scaling).

**Wings and vol scaling on the no-gate extra put (held shares, no call open), fee $0.65/leg, slip 0.25 of the spread.**
Edge is CAGR points over the constant-leverage frontier at equal max drawdown; gap shock is a one-night QQQ drop on
every day an extra put is open, with maintenance / equity after it (above 1.0 = margin call).
- Naked put 0.10 x2: 37.82 / 1.98 / -8.83, edge +8.96 (IS +11.60, OOS +7.39); gap -10% costs 30.0% of equity,
  maintenance 1.15 (margin call); gap -20% costs 60.0%, maintenance 2.36.
- Naked put 0.20 x2: 42.67 / 1.97 / -11.36, edge +7.36; gap -10% maintenance 1.19.
- Bull put 0.10/0.02 x2: 35.48 / 1.90 / -8.89, edge +6.43 (IS +9.11, OOS +4.91); gap -10% costs 24.7%, maintenance
  0.55; gap -20% costs 41.5%, maintenance 0.71. The only variant that survives a -20% gap without a margin call.
- Bull put 0.10/0.02 x3: edge +4.31, gap -20% maintenance 1.09. Bull put 0.20/0.02 x2: edge +4.36 (IS +1.30).
  Bull put 0.20/0.05 x2: edge +1.78 (IS -2.37). 0.20/0.05 x3: +0.27.
- Vol-scaled k (base x clip(expanding median 20d RV / 20d RV, 0.5, 1.5)): put 0.10 x2 +4.92, put 0.20 x2 +1.43,
  bull put 0.20/0.02 x3 -7.84. Scaling up in calm markets makes the gap losses worse (40% at -10%). Refuted.

**Synthetic crash run (QQQ 1999-2026 with modelled option prices, smile from smile.json, calibrated m 1.422).**
Shortcut: no 0.02-delta smile ratio exists, so P0.02 is extrapolated from P0.05 and P0.10 (ratio 1.449).
cagr / sharpe / max dd | max maintenance / equity:
- 1999-2026: wheel only 30.64 / 2.21 / -35.61 | 0.27; put 0.10 x2 32.72 / 2.26 / -32.16 | 0.69; put 0.20 x2
  34.44 / 2.23 / -36.29 | 0.83; bull put 0.10/0.02 x2 32.34 / 2.25 / -32.79 | 0.53; x3 33.20 / 2.26 / -31.34 | 0.67;
  bull put 0.20/0.02 x2 34.07 / 2.22 / -36.89 | 0.68.
- Dot-com 2000-03..2002-10: wheel 44.22 / -35.67; put 0.10 x2 51.84 / -31.68; bull put 0.10/0.02 x2 50.45 / -32.41.
- 2008 (2007-10..2009-03): wheel 29.91 / -18.35; put 0.10 x2 32.15 / -17.31; put 0.20 x2 26.90 / -18.19;
  bull put 0.10/0.02 x2 31.75 / -17.49.
- 2020-03..2026: wheel 31.31 / -10.53; put 0.10 x2 32.85 / -10.16; bull put 0.10/0.02 x2 32.57 / -10.17.
In the synthetic crashes the 0.10 extra put adds about 2 CAGR points and slightly lowers drawdown; 0.20 loses in 2008.
Daily synthetic bars do not model overnight gaps, so the gap-shock test above stays the binding risk.

**Result.** Best risk-adjusted candidate: bull put 0.10/0.02 x2 on held-no-call days. Lower edge than the naked put
(+6.43 vs +8.96) but no margin call even on a -20% gap. Candidate only, not adopted; needs the user's confirmation.

**Sortino windows on the wheel (2020+).** Final wheel 31.29 / 1.83 / -9.56. RSI(Sortino14) bands 40/60 and 35/65 and
raw Sortino 7/21/42/63 vs 0, as put gates or extra call triggers: all lose at equal drawdown. Best rows: 35/65 puts only
outside the band 28.79 / 1.76 / -11.69; Sortino21 calls also on a down-cross of 0 31.54 / 1.92 / -11.46, below the
1.1x frontier point 34.58 / -11.00. Refuted, and it is the tail of a long gate search, so multiple testing applies.
## 2026-12-16 - Flagship by company size: big companies in the same sectors, weak

Question (user): we buy micro/small caps with good P/B in the top-acceleration sectors; how do the big companies in
those sectors do under the same rules? Runs: `FLAGSHIP_TRACE=1 KW='{"small_min": 2e9, "small_max": 1e10}'` and
`KW='{"small_min": 1e10, "small_max": 1e14}'` (only the size band changes). Sectors with nobody in the band fall back to
the whole sleeve, so "in band" = monthly book rebuilt from the trace's in-band picks only (weight-renormalized x exposure;
the rebuild of all picks reproduces the given perf).

| book | annual | Sharpe | max DD |
|---|---|---|---|
| flagship as deployed | 73.5% | **1.92** | -18.6% |
| flagship's own picks $100M-2B | 79.2% | 1.54 | -33.3% |
| flagship's own picks > $2B (310 of 625 picks = fallback sleeves) | 29.1% | 0.99 | -28.6% |
| flagship's own picks $2-10B | 13.4% | 0.56 | -50.8% |
| flagship's own picks > $10B | 16.8% | 0.73 | -22.3% |
| rules forced to $2-10B (given / in band) | 45.5 / 35.5% | 1.24 / 1.01 | -21.7 / -31.8% |
| rules forced to > $10B (given / in band) | 33.9 / 23.9% | 1.21 / 0.99 | -28.7 / -28.9% |
| SPY same period | ~14.0% | | |

The edge is small-cap stock selection; large caps barely beat SPY. Half the flagship is already large-cap fallback and
that half lifts Sharpe 1.54 -> 1.92 (diversifier), so keep it. Mid-cap fallback picks are weakest but that is a
post-hoc slice; no change.

- EDGAR 8-K/13D news events (`engine/reports/news_turnaround/events.csv`, 13,957 events 2025-01..2026-09: activist
  13D, buyback, FDA approval, primary endpoint, new CEO, strategic alternatives): 60-day mean return -3.8% to +3.4%
  per type (medians around 0, win 38-53%), split by whether the stock was down before. No event type is a trade, and
  less than two years of data means no in/out-of-sample split.
Verdict for the "news stock trade at 100% CAGR" goal: nothing tested gets there out of sample; the only 100%+ number
(gap_short IS 108%) collapsed to 3.5% CAGR with a -97% drawdown on 2022+.


### 2026-12-15: academic calendar effects (`engine/experiments/calendar_academic.py`)

Sources: Quantpedia (pre-holiday #0083, FOMC meeting effect, "FOMC drift occurs in periods of high uncertainty",
overnight anomaly), Lucca & Moench pre-FOMC drift, NBER w24748. SPY / QQQ daily 2017-2026, 1 bp a side.
- Overnight drift (close to next open, every night): QQQ 7.0% CAGR / Sharpe 0.54 / DD -31.4% (<=2021 11.5%,
  2022+ 2.5%); SPY 3.8% (7.4% then 0.2%). Intraday (open to close) about 0. The drift is fading.
- FOMC day (close t-1 to close t, 55 scheduled meetings 2020+): QQQ +0.35% vs +0.07% other days (t 1.2). When the
  20-day realised vol is above its 1-year median (VIX stand-in): +0.69% (t 1.6, n 29, positive 2020-2025, 2026 -0.46%);
  low vol about 0. SPY the same shape, weaker (t 1.0). Matches Martello & Ribeiro but too few events.
- Pre-holiday (last session before a weekday holiday, n 94): QQQ +0.14% vs +0.08% (t 0.6), SPY t 1.1.
Verdict: no edge worth a trade. FOMC-day-in-high-vol is a watch item only.

### 2026-12-15: volume batch (`engine/experiments/volume_batch.py`)

User: "we don't experiment enough with volume". Before this: A/D and OBV wheel gates, cross-sectional A/D, 5d/60d
volume surge, capitulation volume, put/call volume.
**A. Market volume breadth** from Polygon grouped daily (all common stocks, close >= $5), 2017-2026, 2,509 days:
- Lowry 90% down day (up volume <= 10%, n 60) and 90% up day (n 35): SPY/QQQ forward 5/20/60d no different from all
  days (|t| < 1). Second 90% up day within 3 months of a 90% down day: the same.
- Zweig breadth thrust (10-day EMA of advancers share from < 0.40 to > 0.615 within 10 days): only 5 signals,
  QQQ +1.96% 5d / +11.3% 60d. Too few to use.
- 10-day up-volume ratio quintiles: flat across quintiles.
**B. Cross-sectional** (top 500 by dollar volume each January, delisted included, 10 bp a side, excess Sharpe vs EW;
IS 2017-2021 | OOS 2022+; IS-vs-OOS rank corr +0.64):
- High-volume return premium (Gervais, Kaniel & Mingelgrin; 5d vs 50d volume), and the "quiet" version (small 5d
  price change): long legs lose to EW; the decile spread (hvp_quiet 21d) +0.55 / +0.66 excess Sharpe, 7-9% CAGR long/short.
- Price-volume correlation (-corr 10d, Kakushadze alpha style): IS spread 1.20, OOS 0.29. Fades.
- OBV 63d trend: top decile loses to EW in both halves. Amihud illiquidity: bottom (most liquid) slightly positive OOS.
- Lee & Swaminathan low-turnover momentum: OOS top +0.69 excess vs plain 12-1 momentum +0.62; IS -0.11 vs -0.08.
  It is momentum, volume adds nothing.
- Volume dry-up leaders (above SMA50 > SMA200, within 10% of 52w high, 10d/50d volume < 0.6), 20-day hold: -0.28 /
  -0.02 excess. Breakouts to a 52-week high on 2x volume, 20-day hold: -0.38 / -0.44.
Verdict: no volume factor beats EW or momentum. Nothing for the wheel.

### 2026-12-15: intraday VWAP and relative volume, QQQ / SPY (`engine/experiments/vwap_batch.py`)

5-minute bars with volume 2017-2026 (2,481 days), 1 bp a side; IS <= 2021 | OOS 2022+.
- Trend side of VWAP at 10:30 / 12:00 / 15:00, held to the close: about 0 (-1.5 to +0.5 bp). Refuted.
- Fade a VWAP stretch (|z| > 1.5 / 2 at 12:00 / 14:00): -3 to -6 bp (t -2.4): stretches continue a little. Refuted.
- ORB-30 with relative volume > 1.5 / 2 (Zarattini & Aziz "stocks in play" filter on an index): noise, n small.
- **Lead: close below the session VWAP, then overnight.** QQQ +10.5 bp (t 3.6, n 1,041; 10.7 / 10.4 in the two halves)
  vs +1.2 above VWAP; SPY +8.8 (t 3.8) vs -0.1. Controls: it is not just a down day or low IBS. Down day alone +5.5,
  IBS < 0.5 alone +8.4; below VWAP with IBS >= 0.5 still +10.5 (QQQ) / +15.8 (SPY); low IBS above VWAP -17.7 / +5.8.
  QQQ by close/VWAP quintile, furthest below first: +15.5 / +6.4 / +2.2 / +2.6 / -1.1 bp.
  Books net of 2 bp a round trip: QQQ overnight only below VWAP 8.9% CAGR / Sharpe 0.92 / DD -15.6% in 42% of nights,
  vs every night 7.1% / 0.55 / -32.2%, IBS < 0.5 6.3% / 0.67. SPY 7.5% / 0.93 / -12.9%.
  Next: signal at 15:50 (tradable MOC) and as an overlay on the wheel (`vwap_overnight_wheel.py`).

## 2026-12-15: extra put / bull put by wheel state

Script: `engine/experiments/wheel_extra_put_states.py` (fee $0.65/leg, slip 0.25, edge vs the leverage frontier at equal
DD, IS <= 2023 / OOS 2024+). State shares of sessions: held no call 40%, wheel put open 40%, call open 7%.
- Wheel put open (cash): put 0.10 x2 35.27 / 1.71 / -14.89, edge -8.20; bull put 0.10/0.02 x2 32.12 / 1.61 / -16.56,
  edge -16.12. Stacking a second put on the wheel's own put just doubles the same bet. Refuted.
- Call open on held shares: put 0.10 x2 33.14 / 1.90 / -8.52, edge +5.23 (IS +6.23, OOS +3.63); bull put 0.10/0.02 x2
  32.65 / 1.87 / -8.79, edge +3.93 (IS +5.68, OOS +2.66).
- Every day: put 0.10 x2 43.71 / 1.84 / -15.80, edge -2.50; bull put 0.10/0.02 x2 37.97 / 1.71 / -16.48, edge -10.08.
- All held days (with or without a call open): put 0.10 x2 39.39 / 2.03 / -8.83, edge +10.53 (IS +13.24, OOS +8.89),
  gap -10% costs 30.0% and a margin call (maintenance 1.15); **bull put 0.10/0.02 x2 36.61 / 1.93 / -8.89, edge +7.55
  (IS +10.33, OOS +5.93), gap -10% costs 24.7% (maintenance 0.55), gap -20% costs 41.5% (maintenance 0.71), no margin call.**
Best candidate now: bull put 0.10/0.02 x2 on every day the wheel holds shares. Not adopted; needs the user's confirmation.

## 2026-12-15: days to expiry of the held-day extra put

Script: `engine/experiments/wheel_extra_put_dte.py` (all held days, fee 0.65, slip 0.25; before late 2022 the shortest
QQQ expiries are weekly, so pick() takes the nearest listed one). cagr / sharpe / dd, edge (IS / OOS):
- 2d: put 0.10 x2 37.91 / 2.01 / -14.11, edge -3.49 (+11.81 / -4.09); bull put 0.10/0.02 x2 35.48 / 1.92 / -12.84, -2.98.
- 4d: put 0.10 x2 37.75 / 1.94 / -13.66, edge -2.50; bull put 35.33 / 1.86 / -13.69, -4.98.
- 7d: put 0.10 x2 39.39 / 2.03 / -8.83, edge +10.53; bull put 36.61 / 1.93 / -8.89, +7.55.
- 14d: put 0.10 x2 37.49 / 1.89 / -12.81, edge -0.91 (IS -7.20, OOS +8.90); bull put 35.35 / 1.84 / -12.51, -2.41.
Only 7 days beats the frontier at equal drawdown; every other expiry has a max DD of -12.5 to -14%, so the +7.55 edge
rests on one drawdown episode and is fragile. Sharpe stays above the wheel's 1.83 at every expiry (1.84-2.03), which is
the more robust part of the result. Keep 7 days; treat the candidate's edge as smaller than measured.

## 2026-12-15: paired bootstrap of the held-day extra put

Script: `engine/experiments/wheel_extra_put_boot.py`. 21-day blocks, 2,000 paths, the same blocks for every series
(all held days, 7d, fee 0.65, slip 0.25). Sharpe p5 / p50 / p95 | CAGR p50 | max DD p50 / p5:
- wheel 1.0x 1.39 / 1.88 / 2.42 | 31.7 | -11.1 / -15.9
- wheel 1.2x 1.37 / 1.85 / 2.39 | 37.8 | -13.2 / -19.0
- put 0.10 x2 1.59 / 2.07 / 2.60 | 39.9 | -11.1 / -15.9
- bull put 0.10/0.02 x2 1.50 / 1.98 / 2.52 | 37.1 | -11.4 / -16.3
P(Sharpe above the wheel's): put 0.10 x2 100%, bull put 96%. Against wheel 1.2x: put 0.10 x2 higher CAGR in 92% of paths and
shallower max DD in 89%; bull put higher CAGR in 31%, shallower DD in 87%.
The Sharpe gain does not hinge on the single realised drawdown. Limits: only 2020+ history is resampled, and resampled daily
returns ignore overnight gaps, which is where the naked put fails (margin call at -10%). Sharpe-first, the bull put
0.10/0.02 x2 on all held days remains the candidate: about +0.10 Sharpe in the median path, same DD as the wheel.

## 2026-12-15: Bitcoin weekend move vs Monday QQQ

Script: `engine/experiments/btc_weekend_qqq.py`. Polygon crypto daily bars (X:BTCUSD, UTC days) start 2024-12, so 104
weekends only (2024-12-23 on); split in halves instead of IS/OOS. Weekend BTC sd 2.54%.
- Friday close to Monday open (not tradable, QQQ is shut): corr +0.446, t +5.04; bottom quintile -0.68%, top +1.05%.
  Both halves agree (t +3.81 / +3.32): the weekend news BTC prices is simply priced into QQQ at the open.
- Monday open to close (tradable): corr -0.217, t -2.24, small reversal; first half t -2.09, second half t -1.01;
  quintile means +0.37% (q1) vs +0.19% (q5), a spread too small to trade after costs.
- Monday close to Friday close: corr -0.027, t -0.27; halves flip sign (-0.169 / +0.151).
No tradable edge, and the wheel sells at the close anyway. Refuted; sample too short to revisit until more crypto history.

## 2026-12-15: the wheel seen from a CAD account, USD hedged or not

Script: `engine/experiments/wheel_cad.py` (USDCAD daily from the tv cache, 2020-03 on: 1.3384 to 1.4380). Daily corr of
QQQ and USDCAD -0.100, so the US dollar barely cushions QQQ selloffs for a CAD holder. cagr / sharpe / max dd:
- Final wheel: USD (hedged, no carry) 31.29 / 1.83 / -9.56; hedged with a flat -1%/yr carry 29.98 / 1.76 / -10.24;
  CAD unhedged 32.69 / 1.79 / -11.30.
- Held-day bull put 0.10/0.02 x2: USD 36.61 / 1.93 / -8.89; hedged -1%/yr 35.24 / 1.87 / -8.91; CAD unhedged
  38.07 / 1.91 / -10.69.
Unhedged adds FX noise (DD 1.7-1.8 points deeper) but, once a realistic hedge carry is charged, keeps a slightly higher
Sharpe and the USD's 7% rise over the window. No case for an FX hedge; judge the wheel in USD and accept USDCAD swings.
Shortcut: the hedge carry is a flat -1%/yr, not the daily CA-US rate gap.

## 2026-12-15: Reddit lead (15:00 0DTE SPY condor) as a sleeve next to the wheel

Script: `engine/experiments/wheel_condor_sleeve.py` (rows from zerodte.py's every-day run: 1,258 condors 2021-01-04 to
2026-12-14, +5.06% per trade on risk before commission, corr with the wheel's day return +0.034). Equity return = wheel
+ f x condor return; commission = 4 legs x fee over ~$83 risk per $1-wide condor (shortcut: fixed risk). fee 0.065
stands in for SPX 10-wide spreads (about 10x less commission per $ of risk; no SPX data tested). cagr / sharpe / dd,
edge vs the wheel frontier (IS <= 2023 / OOS 2024+):
- fee 0: f 0.5% 37.55 / 2.09 / -10.47 edge +4.19 (IS -0.39, OOS +11.46); f 1% 44.01 / 2.29 / -11.83 +7.70 (-2.22 /
  +21.23); f 2% 57.53 / 2.51 / -14.57 +14.93 (-6.41 / +36.79).
- fee 0.065 (SPX-like): f 0.5% 37.15 / 2.08 / -10.54 +3.63 (-0.91 / +10.82); f 1% 43.17 / 2.26 / -11.97 +6.58
  (-3.43 / +19.89); f 2% 55.71 / 2.45 / -14.83 +12.42 (-8.87 / +33.24).
- fee 0.25: f 0.5% +2.06, f 1% +3.42, f 2% +5.12 (IS -2.37 / -6.28 / -15.97).
- fee 0.65 (IBKR on SPY): f 0.5% 33.61 / 1.91 / -11.16 edge -1.29; f 1% -3.32; f 2% 40.24 / 1.89 / -17.47, -10.28.
Sharpe rises a lot (uncorrelated sleeve), but the IS edge is negative in every row: 2021-2023 condor losses deepen the
drawdown, and the whole gain is 2024+. On SPY at real IBKR commission it loses. Still a LEAD only for SPX/XSP with real
quotes and fees; not adopted. Next would be pulling SPX 0DTE chains (Polygon I:SPX options), if the data plan covers them.

## 2026-12-15: the 0DTE condor lead on real SPXW quotes, refuted

The Reddit 0DTE lead (sell a 0.20-delta condor on SPY at 15:00 and hold it to the close, +5.06% per trade on SPY) failed as a wheel sleeve because SPY commissions ate it. SPX costs far less commission per dollar of risk, so `engine/experiments/zerodte_spx.py` reruns the trade on SPXW with ThetaData 5-minute quotes, selling at the bid and buying at the ask. It covers 1,343 days from 2021: Mon/Wed/Fri until 2022-05, every day after. Spreads are 5 and 10 points wide; puts, calls and condors; deltas 0.10 and 0.20. Settlement uses the SPX parity spot at 15:55 scaled by SPY's close over its 15:55 bar open, because the data plan has no SPX index bars.

Every variant loses, even with zero commission:
- 5-wide condor 0.20: -2.87% per trade (t -2.0).
- 10-wide condor 0.20: -0.95% (t -0.8).
- 10-wide put 0.10: -0.18% (t -0.4).
- 10-wide call 0.20: -0.41% (t -0.5).

IS and OOS are both negative in every row. Commission of $0.65 to $1.30 a leg makes each row worse by 0.1 to 1.3 points.

The likely reason SPY looked good and SPX does not: SPXW bid/ask spreads are wide relative to the credit of a 5- or 10-point spread at 15:00. SPY's penny spreads cost much less relative to a $1 width. The premium seller's edge does not survive SPX quotes, and SPY's fees kill the SPY version. The 0DTE lead is closed. Rows are cached in `engine/.cache/zerodte_SPXW.parquet`.
## 2026-12-15: earnings-announcement premium on all liquid US stocks, refuted
`engine/experiments/earn_premium.py`. Frazzini-Lamont: stocks earn more around scheduled earnings. Universe: 5,812
Polygon grouped tickers whose median dollar volume reached $20M (delisted included), 4,418 with EODHD report dates,
$5+ and $20M+ at entry. Buy at the close 2 sessions before the reaction day (report day if before the open, else the
next session), sell at the reaction-day close, 10 bps per side, equal weight. 58,314 trades: gross +0.03% per trade
(median +0.05%, win 50%), i.e. no premium beyond normal drift; the book is about 49 names always invested with half
turning over daily, so costs make it CAGR -42% (2017-2021) and -26% (2022+). Refuted.

## 2026-12-15: ORB on "stocks in play" with the paper's own selection (Zarattini, Barbon & Aziz 2024), refuted
`engine/experiments/orb_rvol.py` (reuses `orb_news.trade`). Each session: prior close > $5, 14-day average volume >= 1M
shares, ATR(14) > $0.50, opening 5-minute volume >= 100% of its 14-day average (from one Polygon 5-minute call per
ticker-year, 31,781 ticker-years, delisted included), top 20 by that ratio. 5-min opening range, stop entry, stop 10%
ATR, exit at the close, 1% risk, at most 4x / 20 per name, 2018+. Execution on 1-minute bars; a minute that touches
both the entry and the stop is replayed on Polygon 1-second bars (a second touching both still counts as stopped).
- 36,477 trades: gross +0.067%/trade, win 13%, 86% stopped; net of 5 bps/side + $0.005/share -0.073%: CAGR -50%
  (2018-2021) and -45% (2022+).
- Fill resolution matters most: on 1-minute bars with "touching both = stopped" gross is -0.12%; letting the entry
  minute never stop out gives +0.14% (the optimistic bound); seconds land at +0.067%.
- Paper-style costs ($0.0035/share commission only, zero slippage on stop orders): +0.039%/trade, CAGR +27% / Sharpe
  0.95 / DD -49% (2018-2021) and +35% / 1.10 / -39% (2022+). With 1 bp slippage per side: +8% / +15%; with 2 bp: about
  zero. The paper's Sharpe ~2.8 does not reproduce; nowhere near 100% CAGR, and the edge is smaller than realistic
  breakout slippage.

### 2026-12-15: weekly reversal conditioned on volume growth (`volume_batch.py`, `VB_ONLY=rev5`)

Cooper (1999) and Conrad, Hameed & Niden (1994): short-term reversal is stronger when volume did not grow. Top 500
universe, 5-day return reversal, split by 5-day / prior 5-day volume against the cross-sectional median, weekly
decile books, 10 bp a side, excess Sharpe vs the equal-weight universe [IS 2017-2021 | OOS 2022+]:
- plain rev5 long losers: -0.29 | +0.18 (spread +0.37 | +0.55, driven by the short leg of past winners).
- losers on LOW volume growth (the paper's case): -0.99 | +0.18; spread -0.29 | +0.45.
- losers on HIGH volume growth: +0.18 | -0.02; spread +0.71 | +0.51.
The paper's sign does not hold in large caps 2017-2026, and no long leg beats the universe in both halves.
Verdict: no edge.

### 2026-12-15: earnings announcement premium by past announcement volume (`engine/experiments/ann_premium_volume.py`)

Frazzini & Lamont (2007), Barber et al. (2013): stocks earn a premium around scheduled earnings, mostly in names whose
past announcements drew high abnormal volume. Top 500 universe, EODHD report dates, 12,483 events with 4 prior
announcements. Return minus the equal-weight universe, 20 bp a round trip [IS 2017-2021 | OOS 2022+]:
- pre window (close R-6 to R-1): all -34 bp (t -4.9) | -3 bp; high past-volume tercile -35 | -12; low -48 | -5.
- full window (to the reaction close): all -59 | -35; high -80 | -66.
- daily book of open pre windows: IS 3.4% CAGR vs universe 13.3% (excess Sharpe -0.30), OOS 3.4% vs 3.7% (+0.21).
Even gross of the 20 bp cost the premium is about zero or negative in large caps 2017-2026; the volume split does
not rescue it. Verdict: no edge.

### 2026-12-15: FINRA daily short volume (`volume_batch.py`, `VB_ONLY=svr VB_IS_START=2018-09`)

New volume source: FINRA Reg SHO consolidated daily short-sale volume files (cdn.finra.org, CNMSshvol, available from
2018-08; off-exchange TRF prints only), 2,104 days downloaded to engine/.cache/finra. Ratio = short / total, 5-day sums.
- Cross-section, top 500 (Boehmer, Jones & Zhang; Wang, Yan & Zheng 2020): high short ratio does predict lower returns,
  weekly decile spread (high minus low) excess Sharpe -1.25 IS 2018-09..2021 | -0.51 OOS 2022+. But it is all in the
  short leg: the low-ratio long decile is -0.32 | -0.04 vs the equal-weight universe. Abnormal ratio (minus 60d mean):
  spreads about 0.
- Market timing, SqueezeMetrics DIX idea (high short share = market makers selling into buyers = bullish): DIX proxy
  over the top 500 (1d and 5d mean) and the QQQ / SPY own ratios, SPY/QQQ forward 5/20/60d by quintile: not monotonic,
  no reliable side. QQQ own ratio lowest quintile +4.7% at 20d vs ~+1% others, overlapping windows, one regime.
Verdict: no long-only edge; the short-leg signal does not help a long-only wheel book.

### 2026-12-15: Market Profile / volume profile rules (`engine/experiments/volume_profile.py`)

Dalton "Mind Over Markets" / Steidlmayer. Prior-session volume profile from 5-min bars (typical price, 0.05% bins),
POC and 70% value area. QQQ / SPY 2017-2026, net 2 bp, mean per trade [all | <=2021 | 2022+]:
- 80% rule (open outside the value area, two 30-min closes back inside, trade to the far edge): QQQ -2.0 bp (t -1.1,
  n 574), SPY +0.5. No edge on either side.
- Initiative (open outside, no re-entry by 10:30, follow to the close): QQQ -2.3 bp, SPY -4.2 (OOS -6 to -8). A first
  version showed +12 bp t 3.9: it skipped days that re-entered later in the session (look-ahead). Gap-not-filled-by-10:30
  control: QQQ +2.1 (t 0.9), SPY -1.6.
- POC magnet from 10:00: -1.3 / -1.5 bp.
- Overnight after a close below the day's own POC: QQQ +7.3 bp (t 2.8) but +13.2 then +1.7 (2022+); SPY +4.2 / +1.5.
  Weaker and less stable than the close-below-VWAP version.
Verdict: no edge.

### 2026-12-15: classic volume indicators as SPY / QQQ timing (`engine/experiments/volume_indicators.py`)

Book indicators (Fosback NVI / PVI, Dormeier VPCI, Klinger oscillator, Arms Ease of Movement, Chaikin Money Flow, Quong
MFI, Elder Force Index) on daily bars 2016-12..2026 (the earliest data.bars history). State signals: long the next
day when on, cash otherwise. [all | <=2021 | 2022+].
- Buy-and-hold: SPY 12.0% / Shp 0.71 / DD -34.1%; QQQ 18.1% / 0.84 / -35.6%.
- NVI > its 255-day EMA: on 99-100% of days, so it is buy-and-hold (QQQ 17.6% / 0.82). Fosback's "bull market" filter
  never switched off in this sample.
- PVI > EMA255: on 8-9% of days; QQQ 2.6% CAGR, Shp 0.72. Klinger > signal: SPY 4.3% / 0.41, QQQ 2.3% / 0.23; next-day
  mean is lower when on. EMV14 > 0: SPY 7.2% / 0.73 (Shp 1.24 <=2021, 0.27 2022+), QQQ 7.8% / 0.61. VPCI > 0 and
  CMF20 > 0: worse; CMF on days earn 1-3 bp vs 14-19 bp off (t -2.1), i.e. money-flow "accumulation" is followed by
  weaker days (mean reversion).
- Events, 5-day forward return vs every-5th-day baseline (SPY +0.26%, QQQ +0.38%): MFI14 < 30 +0.76% / +0.71% (t vs
  all +1.0 / +0.7, n 58 / 66); MFI14 < 20 n 13-16, t < 1; Elder FI2 < 0 in an uptrend (close > EMA22) +0.26% / +0.39%,
  same as baseline.
Verdict: no edge. No state signal beats buy-and-hold on Sharpe in the OOS half; the MFI < 30 dip is the same weak
oversold tilt already seen with RSI and does not reach t 2.

### 2026-12-15: VPIN flow toxicity on QQQ (`engine/experiments/vpin_wheel.py`)

Easley, López de Prado & O'Hara 2012 ("Flow toxicity and liquidity in a high-frequency world"). QQQ 5-min bars
2017-2026, bulk volume classification (buy share = Phi(5-min log return / trailing 780-bar std)), volume buckets of
1/50 of the prior 20-day average daily volume, VPIN = mean |buy - sell| / volume over the last 50 buckets, read at the
close and ranked against its own past 252 sessions.
- Next 5 sessions by VPIN rank quintile: mean |daily return| 0.87% (Q1) rising to 1.24% (Q5), so it does forecast
  volatility, but weaker than today's |return| (corr +0.20 vs +0.42). Next-5d return is highest in Q5 (+0.61%, +0.82%
  non-overlapping vs +0.09..0.39% elsewhere): toxic days are followed by rebounds, not declines.
- Final wheel, new puts only when VPIN rank < 0.8: 27.29 / 1.48 / -15.72 vs final 31.29 / 1.83 / -9.56; < 0.5:
  18.22 / 1.10; the opposite sides are worse too. Skipping puts on high-VPIN days throws away the richest premium.
Verdict: no edge. VPIN is a weaker volatility forecaster than plain realized volatility; as a put gate it hurts.

### 2026-12-15: market-wide Amihud illiquidity and dollar volume as SPY / QQQ timing (`engine/experiments/amihud_market.py`)

Amihud 2002 time-series design. Polygon grouped daily 2016-06..2026, each day the 500 names with the largest prior-day
dollar volume: ILLIQ = median |return| / dollar volume, DV = their total dollar volume; monthly log mean, level and
innovation (minus the prior-12-month mean). 108-119 months; terciles cut on <= 2021.
- Same month (Amihud's "illiquidity shock lowers prices"): confirmed. ILLIQ innovation high tercile SPY -0.17% vs
  +2.51% low (slope t -3.1), QQQ -0.08% vs +3.31% (t -2.6). Not tradable: it is contemporaneous.
- Next month (expected illiquidity premium): ILLIQ level slope t +2.4 (SPY) / +2.7 (QQQ) <= 2021, but -0.3 / -0.2 in
  2022+; high tercile +1.74% / +2.35% vs ~+0.9% / +1.4% is mostly the 2020 rebound. ILLIQ innovation, DV level, DV
  innovation: |t| <= 1.7 in either half, signs flip.
Verdict: no edge. The predictive half of Amihud's result does not survive out of sample.

### 2026-12-15: overnight after a close below VWAP, made tradable next to the wheel (`engine/experiments/vwap_overnight_wheel.py`)

The vwap_batch.py overnight lead (long QQQ close to open after a close below session VWAP) with the signal read before
the closing-auction cutoff: 15:50 (NYSE MOC cutoff, last price of the 15:45 bar) and 15:55 (Nasdaq MOC cutoff, last
price of the 15:50 bar; QQQ lists on Nasdaq), official close as the look-ahead reference. 2 bp a round trip plus one
night of margin. Overlay = k x QQQ notional per $1 of wheel equity on signal nights. [all 2020-03+ | IS | OOS 2024+].
- Alone, QQQ 2020-03+: close signal 11.45% / Shp 1.05, 15:55 10.35% / 0.96, 15:50 6.44% / 0.61. The edge decays fast
  in the last 10 minutes; SPY the same (9.95 / 4.27 at the close / 15:50).
- Plain wheel leverage (the bar): x1.15 35.78 / 1.80 / -11.49; x1.25 38.82 / 1.78 / -12.76; x1.4 43.44 / 1.76 / -14.66.
- Wheel + 0.5 x QQQ (15:50): 34.19 / 1.69 / -14.46, loses to x1.15 on every metric.
- Wheel + 0.5 x QQQ (15:55): 36.68 / 1.82 / -14.14 (OOS 35.54 / 1.81). Slightly better CAGR and Sharpe than x1.15
  but DD -14.1 vs -11.5; at matched DD x1.4 gives 43.44 / 1.76. 1.0x: 41.87 / 1.72 / -20.13. SPY overlays are worse.
Verdict: not adopted. It ties plain leverage on CAGR-per-Sharpe and only at a deeper drawdown, and the 15:55 version
needs the order in within seconds of the 15:50 bar closing (the Nasdaq MOC cutoff is 15:55:00), so the backtest is an
upper bound.

### 2026-12-15: volume-based post-earnings drift (`engine/experiments/ann_premium_volume.py`, last table)

Garfinkel & Sokobin 2006 / Gervais et al.: high abnormal volume at the announcement (R-1..R+1 vs R-60..R-11) should
lead to positive drift, more so after a positive reaction. Same top-500 events, drift close R+1 to R+61 minus the
equal-weight universe, 20 bp, terciles cut on <= 2021 events. Every cell is negative (the event sample lags the
universe by about 1-2% a quarter) and there is no volume ordering: up reaction low / mid / high volume
-135 / -44 / -165 bp IS, -229 / -131 / -197 OOS; down reaction -190 / -120 / -138 IS, -117 / -142 / -101 OOS.
Verdict: no edge; high announcement volume does not mark a drift.

### 2026-12-15: Wyckoff / O'Neil volume events on SPY and QQQ (`engine/experiments/volume_events.py`)

Daily bars 2017-2026, forward 5 / 20 sessions after the close, non-overlapping, vs an every-h-th-day baseline.
- Capitulation (down > 2% on volume > 2x the 50-day average): QQQ 5d +1.75% vs +0.37% (t +2.0, n 30, both halves
  positive), but 20d +1.00% vs +1.48% and SPY 5d -0.00% (n 18). A short bounce after a big down day, the same
  reversal the wheel already sells puts into; no extra volume information.
- Low-volume pullback in an uptrend ("healthy pullback"): 20d -0.36% SPY / -1.48% QQQ vs +1.00% / +1.48%, t -1.4 / -1.8.
  The opposite of the book claim.
- Distribution cluster (>= 5 IBD distribution days in 25): 20d +1.38% / +2.26%, i.e. slightly bullish, not bearish.
- Follow-through day: 20d +2.28% / +2.36% vs baseline, t +1.3 / +0.8.
Verdict: no edge; the book volume rules either do nothing or point the wrong way in 2017-2026.

### 2026-12-15: "tug of war" overnight vs intraday momentum, top 500 (`volume_batch.py`, `VB_ONLY=tow`)

Lou, Polk & Skouras 2019 (JFE): a stock's past overnight returns persist, its intraday returns reverse. Factors from
adjusted open / close: past 21d and 252d summed overnight log returns, minus the past 21d intraday return (reversal),
and overnight minus intraday 21d. Decile / quintile, weekly / monthly rebalance, 10 bp, excess Sharpe vs the
equal-weight universe [IS 2017-2021 | OOS 2022+].
- Overnight 21d, monthly decile: long-short spread +0.37 | +0.22, the paper's direction in both halves. But the long
  leg alone is +0.07 | -0.08 vs the universe; the spread comes from the short side. 252d: spread +0.32 | -0.08.
- Intraday 21d reversal: wrong sign, spread -0.31 | -0.65 (intraday returns continue in large caps here).
- Overnight minus intraday: spread +0.16 | -0.27.
Verdict: no long-only edge; the one paper-consistent result (overnight momentum) needs the short leg.

### 2026-12-15: cross-asset lead-lag into SPY / QQQ (`engine/experiments/lead_lag.py`, `tlt_lead.py`)

Quantpedia "oil predicts equity returns" (Driesprong, Jacobsen & Maat 2008), Hong, Torous & Valkanov 2007 (industries
lead the market: retail, metals, petroleum, real estate) and the copper / gold ratio. ETF proxies 2017-2026: USO, XLE,
XME, XRT, IYR, CPER / GLD, TLT. Next-month and next-week SPY / QQQ return regressed on this period's predictor return,
slope t [all | <=2021 | 2022+], plus a timing book signed from the <=2021 fit.
- Monthly: no predictor has the same significant sign in both halves. Oil (USO) t -0.4 | -0.9 | +0.5 for SPY: the
  Driesprong effect is absent. XLE -3.1 only in 2022+; IYR -1.1 | -2.1; copper / gold -0.4 | -1.1.
- Weekly (Friday weeks): TLT +2.5 | +1.8 for SPY, +1.9 | +1.9 for QQQ, the one consistent-looking result.
  `tlt_lead.py` checks it with total returns (dividends added) across week anchors and 1/2/4-week lookbacks: <= 2021
  it is about zero for Monday-Thursday anchors (t -0.9..+0.9, one -3.3) and only the Friday anchor is positive; 2022+ it
  is positive for every anchor (t +1..+2.7). Daily lag 1: +5.9 <= 2021 (2020), -1.3 / -0.9 in 2022+.
Verdict: no edge. The TLT lead is the 2022+ positive stock-bond correlation regime, not a stable lead; anchor-dependent
in the first half, so no wheel overlay was run.

### 2026-12-15: 0DTE 15:00 condor on SPXW and XSP at IBKR commissions (`engine/experiments/zerodte.py`)

Retest of the Reddit lead (SPY 15:00 0.20-delta 0DTE iron condor, +5.1% per trade, t 4.8 before fees) on cash-settled
index options at Interactive Brokers rates (SPX about $1.25 per contract with exchange fees, XSP about $0.60), bid/ask
fills, 5-minute chains. SPXW 10-wide 2017-2026 (n 1282), XSP 1-wide 2023-04..2026 (n 959).
- SPXW 15:00 condor 0.20 hold: -1.65% per trade, t -1.4; tp50 -2.78%; tp50+sl2x -3.61%. Only a mid fill is positive
  (+0.99%, t +0.8). No SPXW configuration (any entry time, delta, exit, calls, puts or condors) has a positive mean at
  bid/ask.
- XSP 15:00 condor 0.20 hold: -6.99% per trade, t -5.5; the 1-wide spread and the wide XSP bid/ask eat the credit.
- Fee sensitivity not run: cutting SPX fees from $1.25 to $0.70 adds about 0.6% per trade on a 10-wide condor, still
  negative.
Verdict: refuted. The SPY result came from SPY's tighter quotes and penny strikes and does not carry over to the index
products. The wheel-sleeve test was skipped.

## 2026-12-15: overnight news sentiment per stock (Polygon news insights), refuted
`engine/experiments/news_sent.py`. Every Polygon news article 2021-06..2026-11 with its tickers (2.0M article-tickers);
Polygon's per-ticker `insights` sentiment exists only from late 2024 (0% in 2021-2023, 20% in 2024, 100% 2025+). Per
ticker and session: articles from the prior 16:00 to 09:25 ET, net = #positive - #negative; $5+, $10M+ median dollar
volume. Trade the open in the direction of net, exit at the close or the next close, 10 bps per side. 78,020 signals
(2024-2026): net per trade -0.15% to -0.33% by year and side (gross about 0 either way); top-10-a-day book CAGR -28%
(day 0) / -27% (day 1). Fading the sentiment is no better (the gross is about zero). No edge.

## 2026-12-15 — news on the flagship's picks (Polygon ticker news, 2021-07+), refuted
- `backend/flagship_theme_event.py` event_veto rerun with dense Polygon headlines (`news_tk_*`, 18 MB, every pick ticker) instead of sparse core_newsitem: CAGR 76.7% → 77.8%, Sharpe 1.88 → 1.90, DD -21.0% → -20.1% over the full trace. Only ~10 vetoes, about half of them wrong-name matches (Rio2 / SAGA tagged RIO, ABNB "credit card fraud" tips). This is noise, not an edge. Not adopted.
- `engine/experiments/flagship_news_tilt.py`: 337 picks in 63 months, 71% with news in the 30 days before formation. Excess over the month basket by tercile:
  - article count: +1.6% (t 0.9), -0.1%, -1.7% (t -1.1). Low attention is slightly better, but the spread has t about 1.4.
  - net insight sentiment: +0.3%, -0.6%, +0.2%. Flat.
  - negative-article count: +1.5%, -1.4%, -0.4%. Non-monotone.
  - None is significant over 63 months. No tilt was adopted, and 100% CAGR is not reached through news on the picks.
- Name-matched headlines: a pick's news is kept only when the headline names the company (first significant word of `company`), which cut 156k headlines to 35k. Only 2 real vetoes remain (ABSI offering, PAA notes), and both beat SPY. The veto now gives CAGR 76.5% against 76.7%. The earlier +1.1 came from wrong-name matches. Dead.
- `engine/experiments/flagship_8k.py` checks 8-K items in the 30 days before formation, from EDGAR submissions:
  - Coverage: 500 of the 625 picks have a current CIK; 46% of those filed an 8-K in the window.
  - No item separates picks. Excess over the month basket ranges from -3.7% (2.03, n 16, t -1.2) to +1.6% (9.01, n 202, t 1.1).
  - Preset distress veto (1.03 / 2.06 / 3.01 / 3.02 / 4.01 / 4.02, 9 picks): CAGR 75.5% against 75.7%, Sharpe 1.88 against 1.87.
  - Delisted picks have no CIK and drop out, so distress filings are undercounted.
  - Refuted.
- Trace note: pick `weight` is relative (e.g. 1,1,1,1,4). The month share is weight / sum × exposure.
- News-timed leverage (`flagship_news_tilt.py`, 2021-07..2026-10, 63 months, borrow 6%/yr):
  - Rule: lever the flagship in months when its picks' mean Polygon article count (30 days before formation) is below the trailing 12-month median. 32 of 63 months qualify.
  - Results:
    - 2x in those months (mean leverage 1.51): **CAGR 100.5%**, Sharpe 1.62, DD -30.7%.
    - Constant 1.51x: 86.2%, Sharpe 1.61, DD -30.4%.
    - 1.5x timed: 78.8% against 71.8% constant.
    - Unlevered baseline over this window: 57.6%, Sharpe 1.68, DD -20.2%.
  - Basket mean in low-news months is +5.9% against +2.7% in the rest (t 1.46). Placebo of random month sets: p 0.077. The sign holds at 6 / 12 / 24-month lookbacks.
  - Caveats:
    - The rule was chosen after seeing the tercile result (low-attention picks better).
    - There is no out-of-sample period: Polygon news effectively starts 2021-06, and EODHD news before 2021 is too sparse (AMD: 5 articles in Jan 2017 against 331 in Jan 2022).
    - Sharpe is below the unlevered flagship. Most of the CAGR comes from leverage; timing adds about +14 CAGR over constant leverage.
    - Possible confound: low news count = smaller or less-covered picks.
  - Verdict: in-sample hit of 100% CAGR, not significant, not adopted. Paper-track it forward from 2026-12.
- Out-of-sample check of news-timed leverage, with the picks' 8-K count (30 days before formation, EDGAR) as the news-flow measure, because there is no news data before 2021 (`flagship_8k.py`):
  - **2016-08..2021-06:** low-news months earn +6.0%, other months +6.5% (t -0.20, placebo p 0.57).
  - **2021-07+, same measure:** +3.4% against +5.3% (t -0.85), the opposite sign. Timed 2x gives 72.8% CAGR against 86.2% for constant leverage.
  - So the Polygon low-attention result does not replicate on a second news-flow measure in either period.
  - Verdict: the 100.5% in-sample hit is noise or specific to that one measure. Refuted, and no paper tracking is needed.
- Coverage fix: delisted and renamed picks now get their company ID (CIK) from Polygon's ticker record live at the pick date; non-US symbols still have none. Item counts grow, e.g. 9.01 goes from 202 to 240 filings.
  - Items: still none significant (largest |t| 1.75, item 1.02, n 5). Distress veto unchanged (9 picks, 75.5% against 75.7%).
  - News-timed leverage with 8-K counts:
    - 2016-08..2021-06: low-news months +4.9% against +7.3% (t -0.94, placebo p 0.81). Timed 2x 136.3% against constant 148.3%.
    - 2021-07+: +3.0% against +5.9% (t -1.27). Timed 2x 70.9% against constant 88.1%.
  - Wider coverage makes the low-news effect, if anything, reversed. Refuted.

## 2026-12-15 — insider cluster buying, market-wide (SEC Form 345 bulk data), refuted
- `engine/experiments/insider_cluster.py`. The signal is at least 3 distinct insiders buying on the open market (code P) within 30 days, worth $100k+ in total. Settings were fixed before looking.
- Trades: buy at the next open after the filing, hold 21 sessions; price >= $3 and dollar volume >= $1M; 0.25% cost per side. The book has 10 slots.
- Sample: 148k purchase filings give 3,389 tradable events in 1,789 tickers.
- Returns: +0.97% gross per trade (median +0.89%). Yearly means swing between -2.1% (2022) and +3.5% (2023).
- Book against SPY:

| Period | Book CAGR | Sharpe | DD | SPY CAGR | SPY Sharpe |
|---|---|---|---|---|---|
| 2017-2020 | +10.5% | 0.48 | -46% | +13.5% | 0.73 |
| 2021+ | -1.6% | 0.08 | -61% | +11.3% | 0.72 |

- The published cluster-buy edge does not survive costs on this universe since 2017. Refuted.
- Grid of 36 cells: cluster 2/3/4 × an officer among the buyers or not × all stocks or small ones ($1-10M dollar volume) × hold 5/21/63 days. Ranked on 2017-2020 Sharpe only.
  - Best in-sample cell (cluster 2, officer, small, 63 days): 24% CAGR, Sharpe 0.82 in sample. From 2021: **2.1% CAGR, Sharpe 0.22, DD -62%**.
  - Best 2021+ cell of all 36, picked after the fact (cluster 2, small, 21 days): 17% CAGR, Sharpe 0.76. That is about SPY (11.3%, Sharpe 0.72), and the same cell lost 1% a year in sample.
  - Insider role and small caps add nothing. Refuted.

## 2026-12-15: VVIX gates on the wheel's puts, refuted

`engine/experiments/wheel_vvix_gate.py` reuses the frame of `wheel_gates10.py`. The final QQQ wheel opens new puts only when a VVIX condition holds, or only when it does not, read at the close. VVIX is CBOE's volatility of VIX, taken from TradingView (`CBOE:VVIX`) because CBOE's own CSV timed out. Its timestamps had to be normalised to the date, or no day would have matched.

Results, CAGR / Sharpe / max DD over all years (final wheel 31.29 / 1.83 / -9.56):

| Gate | When it holds | When it does not |
|---|---|---|
| VVIX above its 1y median (42% of days) | 22.13 / 1.57 / -8.64 | 22.75 / 1.40 / -15.43 |
| VVIX/VIX above its 1y median | 14.97 / 1.22 | 22.93 / 1.52 |
| VVIX above 110 | 15.43 / 1.36 | 17.86 / 1.35 |
| VVIX up over 5 days | 22.32 / 1.50 | 13.70 / 1.38 |

No gate comes near the ungated wheel on CAGR or Sharpe. The only shallower drawdown, -8.64% for VVIX above its median, costs 9 CAGR points, far more than lower leverage would cost for the same drawdown. Refuted.
## 2026-12-15 Insider conviction buys (Form 4, purchase vs holdings), refuted
`engine/experiments/insider_conviction.py`. One insider's open-market buy ($100k+) that is >= R of their holdings after
the trade; one event per ticker per 90 days; K=10 book, 0.25% per side. 12 cells (R 0.2/0.5/0.8 x all/small x hold
21/63) ranked on 2017-2020 Sharpe. IS-best (R 0.2, all, 63d): 18% CAGR Sharpe 0.74 in sample, 2021+ 2% CAGR Sharpe
0.22 DD -66%. No cell beats SPY 2021+ (11.3%, 0.72); best OOS Sharpe 0.33. Refuted.

## 2026-12-15 Insider selling veto on the flagship, refuted
`engine/experiments/insider_sell_veto.py`. Rule fixed before looking: a pick with 2+ distinct insiders selling (Form 4
code S) $1M+ in the 90 days to formation is swapped for SPY that month. Sold picks: 2016-2020 excess +0.50% (t 0.27,
55 picks), 2021+ -1.58% (t -1.24, 87 picks); sign flips. Veto CAGR 67.3% vs 75.7% baseline (82.4 vs 98.3 in
2016-2020, 52.1 vs 55.7 in 2021+), Sharpe 1.74 vs 1.87. Refuted. 10b5-1 flag only exists 2023+, not tested.

## 2026-12-15 Reference: flagship at constant leverage (no news signal)
Monthly basket x L, borrow 6%/yr on L-1. L 1.35: all 104.4% CAGR Sharpe 1.83 DD -28.6% (2016-2020 139.4%, 2021+
74.5%). L 1.5: all 117.4%, Sharpe 1.81, DD -31.7% (2021+ 82.8%). 100% CAGR over the full history needs only ~1.3x
leverage; no news signal tested so far beats constant leverage out of sample, so 100% is a leverage choice, not news.

## 2026-12-15 Discretionary (non-10b5-1) insider sales veto on the flagship, refuted
`insider_sell_veto.py`, second part. Form 4 10b5-1 box exists from 2023-04 (about half of sales flagged). Same rule
(2+ sellers, $1M+, 90 days) counting only sales without a plan. 2023-04..2024 (in sample): 10 flagged picks, excess
-0.27% (t -0.06); veto 68.8% vs 70.4% CAGR. 2025+: 12 picks, -4.72% (t -1.08); veto 100.5% vs 105.8% baseline.
All-sales veto 2025+: flagged excess -6.91% (t -2.23) but sign was + in 2023-24 (+1.34%), and the veto still lowers
CAGR. Refuted: too few picks, sign unstable.

## 2026-12-15 Aggregate insider sentiment timing the flagship's leverage, refuted
`engine/experiments/insider_agg_lev.py`. Ratio = Form 4 buy filings / (buy + sell) in the prior 90 days; 1.5x when
above its expanding median, else 1x; vs constant leverage at the same mean. 2017-2020: basket +9.87%/month when on vs
+3.00% off (t 2.21), timed 141.8% vs const 1.24x 123.7% (Sharpe 1.90 vs 1.96). 2021+: +4.33% vs +4.62% (t -0.13),
timed 64.2% vs const 1.15x 63.8%. In-sample edge gone out of sample. Refuted.
Grid (`insider_agg_lev grid`, 16 cells: lookback 30/60/90/180 x median expanding/24m x 1.5/2.0x, ranked on 2017-2020
CAGR gain over constant leverage at the same mean): IS-best (90d, expanding, 2x) 191.5% in sample (+38.8 pts over
constant), 2021+ 72.3% CAGR, +0.2 pts over constant, Sharpe 1.66 (1x flagship 1.74). No cell reaches 100% 2021+
(best after the fact 94.9%, 60d/24m/2x, +18.9 over constant). Refuted.

## 2026-12-15 Activist stakes (initial SC 13D), refuted
`engine/experiments/activist_13d.py`. EDGAR full-index form.idx, initial SC 13D only, subject CIK -> ticker via Form 345
issuer records (nearest within 365 days); 6,658 events with a ticker. Buy next open, K=10 book, 0.25%/side. 6 cells
ranked on 2017-2020 Sharpe: IS-best (small, 63d) 22% CAGR Sharpe 0.82 in sample, 2021+ -9% CAGR Sharpe -0.25 DD -56%.
Best 2021+ cell (all, 63d) 12% / 0.52, below SPY (11.3% / 0.72 Sharpe). Refuted. Caveat: a filer that is itself a
Form 345 issuer (corporate acquirer) can map as a subject; not cleaned.

## 2026-12-15 Combo leverage (low 8-K count AND high insider buy ratio), refuted
`insider_agg_lev combo`. 2x only when both fixed rules are on, else 1x. 2017-2020: on 17% of months, basket +6.70% vs
+6.21% off; 118.4% vs const 1.17x 115.3%. 2021+: on 19%, basket +1.92% vs +5.13% off (wrong way); 57.6% vs const
1.19x 65.7%, Sharpe 1.55 vs 1.71. Refuted.

## 2026-12-15: implied correlation and VIX9D gates on the wheel's puts, refuted

`engine/experiments/wheel_cor_gate.py` uses the same frame as the VVIX test, with TradingView series from 2019. Results, CAGR / Sharpe / max DD over all years (final wheel 31.29 / 1.83 / -9.56):

| Puts only when | Result |
|---|---|
| COR1M above its 1y median | 23.27 / 1.56 / -8.91 |
| COR3M above its 1y median | 24.30 / 1.59 / -8.88 |
| COR1M up over 5 days | 25.47 / 1.66 / -11.04 |
| VIX9D above VIX | 22.69 / 1.53 / -12.90 |
| VIX9D/VIX above its 1y median | 26.11 / 1.63 / -9.06 |

The complements are worse still: 13.7 to 17.4 CAGR. Refuted.

After VVIX, the ten gates of `wheel_gates10`, Sortino/VWAP, pivots and HA, the pattern is clear: any gate that removes some put sales loses more CAGR than it saves in drawdown, because the put premium is the engine. Further ideas should add to the wheel (sleeves, extra legs) rather than gate it.

## 2026-12-15: wheel plus gold (GLD) mix, marginal, not adopted

`engine/experiments/wheel_gold_mix.py` mixes the final wheel with GLD, rebalanced daily, borrowing anything above 1.0 at T-bill + 1.5%. Edge is CAGR minus the wheel's own leverage frontier at equal max DD. The OOS edge column compares against the full-period frontier, so only the full-period edge is reliable. Daily correlation of the wheel with GLD is +0.139.

Results, CAGR / Sharpe / max DD (wheel alone 31.29 / 1.83 / -9.56):

| Mix | Result | Edge |
|---|---|---|
| 0.9 wheel + 0.1 GLD | 29.61 / 1.87 / -8.40 | +2.42 |
| 0.8 + 0.2 | 27.88 / 1.89 / -8.54 | +0.22 |
| 1.0 + 0.1 | 32.45 / 1.84 / -9.31 | +2.05 |
| 1.0 + 0.2 | 33.57 / 1.83 / -10.35 | +0.63 |
| 1.0 + 0.5 | 36.68 / 1.71 / -13.73 | -3.56 |
| 1.2 + 0.4 | 41.56 / 1.75 / -14.20 | +0.27 |

The best Sharpe gain is +0.06, from the 80/20 mix. The +2 edges at 10% gold rest on shaving one drawdown episode by about a point. The 2020-2026 sample also includes gold's large 2024-2025 rally, which flatters any gold holding. The gain is too small and too sample-dependent to adopt; the held-day bull put remains the stronger add-on (Sharpe 1.93, edge +7.55).

## 2026-12-15: IPO lockup expiry short, refuted

`engine/experiments/ipo_lockup.py` uses Polygon's IPO calendar: 1,087 US common-stock IPOs on NASDAQ/NYSE, 2019-06 to 2026-05, offer price at least $4 and not $10 (SPACs excluded). The event is the first session on or after listing + 180 days, the usual lockup length. It measures abnormal return vs IWM, with listing + 150 and + 210 days as placebos and a price of at least $3. No borrow cost is charged.

Mean abnormal returns (a short earns the negative of these):

| Event | [-5,+5] | [0,+5] | [0,+20] |
|---|---|---|---|
| Day 180 | +0.84% (t +0.9) | +0.98% (t +1.3) | -0.77% (t -0.9) |
| Day 150 placebo | -2.31% (t -2.9) | -1.62% (t -2.7) | -3.95% (t -4.5) |
| Day 210 placebo | -1.29% (t -2.8) | -0.30% (t -0.9) | -1.74% (t -2.1) |

There is no lockup effect; if anything, day 180 is better than the days around it. What shows up instead is the known general underperformance of young IPOs against small caps. On days 150 to 170 it averages -3.95% in IS (t -4.8), but only -2.94% (t -1.4) in OOS 2024+. Recent IPOs are often hard to borrow, with fees of 10-50%+ a year, which would eat a 20-day -3% drift. The lockup short is refuted; generic IPO-drift shorting was not pursued because of the borrow cost and the weak OOS result (the same failure mode as the auditor-resignation shorts).
## 2026-12-15 Spin-offs (Form 10-12B), refuted
`engine/experiments/spinoff.py`. 196 initial 10-12B filings, 104 matched to a new listing (Form 345 issuer CIK ->
ticker, first trading session after the filing), 81 pass the filters. Delay 2 cells empty (20-session dollar-volume
filter needs 10 sessions of history; a pre-registration bug, left as is). Delay 21: 2017-2020 all three holds ~0% CAGR
(Sharpe -0.04..0.09); IS-best (63d) 2021+ 2% CAGR Sharpe 0.27. 252d hold 2021+ 23% CAGR Sharpe 1.09 DD -32%, but it
made -1% in sample, so it is not a pick. Small sample. Refuted.

## 2026-12-15 Insider-buy tilt on the flagship's picks, refuted
`insider_sell_veto tilt`. Picks with any open-market insider buy (Form 4 code P) in the 90 days to formation get double
weight, exposure unchanged. 2016-2020: 17 picks, excess +9.00% (t 1.10), tilt 103.4% vs 98.3% CAGR (Sharpe 1.96 vs
2.03). 2021+: 27 picks, -0.54% (t -0.17), tilt 54.4% vs 55.7%. Refuted.

## 2026-12-15 Late-filing notices (NT 10-K / NT 10-Q), refuted
`engine/experiments/late_filing.py`. 24,705 notices, 11,944 events with a ticker, 1,112 pass $3 / $1M filters. Short
book (K=10, 0.25%/side, borrow 5%/yr): every cell loses in 2017-2020 (-9..-14% CAGR); IS-best (all, 63d) 2021+ 10%
CAGR Sharpe 0.45, below SPY. The short works only after 2021, so it can't be picked honestly. Flagship veto: 2 of
625 picks had a notice, no effect (55.8% vs 55.7% 2021+). Refuted.

## 2026-12-15 Dividend cuts, raises and initiations on large caps, refuted
`dividend_events.py`. Universe: each year's top 500 US stocks by dollar volume, 2017-2026, delisted names included.
Polygon only has ex-dates, so the event is the ex-date and this tests the post-announcement drift. Abnormal return vs
SPY from the ex-date close. Cuts (n 90) drift down but weakly: +60 -1.99% (t -1.1), +120 -2.06% (t -0.8), IS +0.64% at
+120 against OOS -6.12% (t -1.7). Raises (n 286): +20 IS +1.22% (t 2.4) flips to OOS -1.61% (t -1.4); nothing at
+60/+120. Initiations (n 29): IS +1% (n 11), OOS -9.9% at +60 and -13.5% at +120 (t -4.0, n 16), the opposite sign of
the literature and too few names to trade. No stable drift in any bucket. Refuted.
## 2026-12-15 Issuer tender offers (SC TO-I), refuted
`activist_13d "SC TO-I"`. 4,958 index rows, 1,137 events with a ticker, 337 pass filters. All 6 cells lose in
2017-2020 (-3..-5% CAGR, Sharpe -0.09..-1.30); IS-best (all, 63d) 2021+ -2% CAGR Sharpe 0.00. Refuted. Unchecked guess:
many TO-I filers are closed-end funds or odd-lot offers rather than operating-company buybacks.

## 2026-12-15 Takeover targets (SC 14D9) and proxy fights (PREC14A), refuted
`activist_13d "SC 14D9"`: 629 index rows, 409 events with a ticker, 235 pass filters. All 6 cells lose in 2017-2020
(Sharpe -0.49..-1.46); IS-best (all, 63d) 2021+ +2% CAGR Sharpe 0.31. Price already near the offer, nothing left.
`activist_13d PREC14A`: 1,566 index rows, 605 events, 310 pass. IS-best (small, 63d) 2017-2020 +7% CAGR Sharpe 0.67,
2021+ -3% CAGR Sharpe -0.18 DD -38%. Refuted. SPY 2021+ 11.3% / 0.72.

## 2026-12-16: wheel ideas batch 15, list 5 items 11-20 (`engine/experiments/wheel_ideas_batch15.py`)

Base wheel 32.63 / 1.83 / -10.78. Standalone per-trade tests on QQQ/GLD chains, mid fills, $0.65/contract.

| # | idea | result | verdict |
|---|------|--------|---------|
| 11 | keep 3% OTM 30d protective put after call-away until next put sale | 7 cycles, hold loses 0.20% of QQQ (47% of the put's value, t -3.1) | refuted, sell at once |
| 12 | whole-book stress sizing of new puts | repeat (wheel-ten-ideas / batch6: CAGR +2..+7, Sharpe 1.72-1.75 vs 1.83) | not re-run |
| 13 | jobs report: QQQ 0.20d put bought prior close, sold report-day close | report days +1.9%/$ debit t 0.12 vs other Thu-Fri -11.6% t -2.4; spread -0.9% vs -2.6%; years flip | no edge (fairly priced insurance); MNQ untestable (no chains); payroll dates = first Friday + known exceptions (shortcut) |
| 14 | GLD ATM/+5% call spread vs QQQ ATM/-5% put spread when QQQ and TLT 20d both down, ~30d | GLD +44.9%/$ t 2.8 vs QQQ -33.2%/$ t -2.6; other Fridays GLD +20.6% / QQQ -12.9%; 2020 GLD -100% | GLD wins = gold boom drift (2023-25), not a crash hedge (corr -0.09); not adopted |
| 15 | weekly put spanning a mega-cap report, closed day before release | 53 clusters: +0.00% per $ strike, premium left at exit 103%; held through -0.08%; put expiring before -0.11% | refuted, keep earnings skip |
| 16 | call spread long ~-2% / short the covered-call strike, same expiry | 20 cycles +35%/$ debit t 3.6; QQQ down to expiry -59% | lead only: n 20, long-delta beta after dips, same as leverage |
| 17 | flat weeks: 0.20d put financed by short 0.20d / long 0.10d bear call spread | financed -0.09% vs plain -0.07% per $ QQQ; QQQ +2% weeks -1.12% vs -0.46% | refuted |
| 18 | long 7d ATM call funded by 14d ATM/+3% short call spread, closed day before 7d expiry | debit 0.03% vs 1.25%, P&L +0.03% vs +0.07% per $ QQQ, both t<1 | no edge |
| 19 | 7d ATM/+2% call spread: take at natural bid >= 80% width vs hold | take -2.69%/$ debit vs hold, t -2.1, every year negative | refuted, hold |
| 20 | SMART vs direct routing | no fill data in backtest | untestable |
## 2026-12-16 Ten ideas on the final QQQ wheel (`wheel_ten.py`, `wheel_earn_hedge.py`, `qqq_overnight_condor.py`)
Baseline final wheel 31.28 / 1.83 / -9.56 (CAGR / Sharpe / max DD; IS ≤2023 33.20 / 1.91, OOS 2024+ 29.59 / 1.76).
Edge = CAGR minus the plain wheel at the constant leverage with the same max DD. 2026 chain data ends 2026-12-12.

| # | idea | best variant | all | IS Sharpe | OOS Sharpe | edge | verdict |
|---|------|--------------|-----|-----------|------------|------|---------|
| 1 | live put notional cap (`ncap`) | quarterly = equity | 30.88 / 1.82 / -9.79 | 1.89 | 1.76 | -0.93 | fixed $210k 18.68 / 1.67 (edge -9.52), $420k 25.48 (edge -4.31): a fixed cap just shrinks the book; review quarterly |
| 2 | strike from the empirical 5d move quantile | RV-scaled p 0.15 (delta 0.21) | 28.35 / 1.68 / -9.84 | 1.71 | 1.68 | -3.57 | refuted; raw p 0.15-0.25 edge -19..-24. Final wheel ITM 17.1% of 158 (2022 26%, 2025 33%) |
| 3 | bull put spread + ATM/+4% call spread, no assignment | naked put cash settled + call spread 0/4% | 14.15 / 0.95 / -17.32 | 0.77 | 1.27 | -32.78 | refuted; every variant 9-14% CAGR. Assignment + covered calls is where the wheel earns |
| 4 | partial profit on the monthly 5% OTM 30d x0.5 crash put | sell 50% at 3x (17 times) | 30.24 / 1.90 / -8.33 | 1.95 | 1.89 | +2.89 | **lead**, see grid below |
| 5 | debit put spread when the short put hits 0.50 delta | long at strike, short 3% lower x0.5 (15 times) | 30.95 / 1.79 / -10.18 | 1.88 | 1.72 | -1.73 | refuted; hedge P&L -$22k, 2022 alone -$11.6k (whipsaws) |
| 6 | mega-cap straddle 5 sessions before earnings, exit before report | k=5, executable fills | -4.04%/trade (t -2.17) | IS -5.38% | OOS -2.20% | | refuted; mid-to-mid +2-3%, bid/ask eats it; TSLA -11.4% |
| 7 | hedge reporter with own put spread vs QQQ put spread, same debit | QQQ spread | -9.5% on debit vs reporter -21% (t -3.46) | | | | QQQ spread offsets 9% of report-day losses vs 1%; insurance only, reporter spread refuted |
| 8 | overnight QQQ condor (0.20 short / 0.05 wings, 5-min NBBO) vs intraday | overnight 15:55→09:35 | -0.76% of risk/trade (t -5.9, n 498) | | | | refuted; mid +0.25% (t 2.2) < spread 1.0%; intraday 09:45→15:55 -1.25% (mid -0.19%); 15:50 open costs 2x 15:55; cached sample only, 2023+ n≈80, expiry ~8d after entry; live fetch ~112 s/session, full 2023+ ~31 h; with all worktree caches merged 2023+ n 131: overnight -1.55% (t -2.7, mid -0.20), only 2023 ≈0 |
| 9 | partial assignment, separate lots | not run | | | | | covered by the 2026-12-14 ladder test: lots lock onto the same expiry and a single strike is assigned all or none |
| 10 | no new call in the last 3 / first 3 sessions of the month | defer | 29.97 / 1.76 / -14.51 | 1.78 | 1.77 | -12.46 | refuted; calls only in that window 29.27 / 1.48 / -20.20 |

Idea 4 grid (GRID=1; all / IS Sharpe / OOS Sharpe / edge):

| overlay | all | IS | OOS | edge |
|---------|-----|----|-----|------|
| 5% OTM, hold | 29.21 / 1.85 / -9.10 | 1.92 | 1.82 | -0.55 |
| 5% OTM, 50% at 1.5x (35) | 30.19 / 1.87 / -8.65 | 1.92 | 1.85 | +1.94 |
| 5% OTM, 50% at 2x (27) | 30.23 / 1.89 / -8.76 | 1.94 | 1.86 | +1.62 |
| 5% OTM, 50% at 2.5x (22) | 30.42 / 1.90 / -9.16 | 1.95 | 1.88 | +0.48 |
| 5% OTM, 50% at 3x (17) | 30.24 / 1.90 / -8.33 | 1.95 | 1.89 | +2.89 |
| 5% OTM, 50% at 4x (7) | 29.71 / 1.87 / -9.29 | 1.93 | 1.84 | -0.68 |
| 5% OTM, 50% at 5x (5) | 29.51 / 1.86 / -9.26 | 1.94 | 1.81 | -0.77 |
| 5% OTM, 33% at 3x | 29.94 / 1.89 / -8.64 | 1.94 | 1.87 | +1.72 |
| 5% OTM, 67% at 3x | 30.59 / 1.91 / -9.03 | 1.95 | 1.91 | +1.10 |
| 5% OTM, 100% at 2x | 31.26 / 1.87 / -10.18 | 1.91 | 1.87 | -1.41 |
| 3% OTM, hold | 29.24 / 1.86 / -7.91 | 1.91 | 1.85 | +3.06 |
| 3% OTM, 50% at 3x (15) | 30.25 / 1.91 / -7.97 | 1.95 | 1.91 | +3.91 |
| 10% OTM, hold | 29.86 / 1.81 / -9.12 | 1.86 | 1.80 | +0.06 |
| 10% OTM, 50% at 3x (15) | 30.45 / 1.84 / -9.37 | 1.90 | 1.80 | -0.18 |

Selling part of the crash put at 1.5-3x lifts Sharpe in both halves at every 5%/3% OTM setting (1.87-1.91 vs 1.83),
costs ~1 CAGR. Most of the DD edge comes from the near-ATM put itself (3% OTM hold +3.06); the take adds ~+0.9.
Only 15-35 takes, mostly 2020/2022, so the DD edge rests on a few crashes. Best: 3% OTM 30d x0.5, sell 50% at 3x,
30.25 / 1.91 / -7.97, edge +3.91. Lead, not live (needs confirmation).

Selective buying (SEL=1): the 3% OTM put, 50% sold at 3x, bought only in months where a gate holds at the first close.
The always-on version is 30.25 / 1.91 / -7.97 (IS Sharpe 1.95, OOS 1.91), edge +3.91.

| buy only when | months | all | IS Sharpe | OOS Sharpe | edge |
|---------------|--------|-----|-----------|------------|------|
| VXN below 1y median (cheap) | 40 | 30.68 / 1.80 / -9.60 | 1.88 | 1.74 | -0.69 |
| VXN above 1y median | 42 | 30.86 / 1.93 / -11.23 | 1.97 | 1.93 | -4.16 |
| QQQ below 200d SMA | 17 | 31.43 / 1.93 / -9.24 | 1.99 | 1.89 | +1.24 |
| QQQ above 200d SMA | 65 | 30.09 / 1.79 / -11.99 | 1.85 | 1.76 | -6.53 |
| QQQ within 3% of ATH | 32 | 31.24 / 1.87 / -9.37 | 1.92 | 1.85 | +0.60 |
| QQQ more than 3% below ATH | 50 | 30.29 / 1.85 / -11.13 | 1.93 | 1.80 | -4.54 |
| net liquidity 4w down | 37 | 30.75 / 1.80 / -10.13 | 1.82 | 1.82 | -1.82 |
| net liquidity 4w not down | 45 | 30.79 / 1.93 / -8.40 | 2.03 | 1.83 | +3.25 |

No gate beats always-on. The Sharpe gains are +0.02 at most (1.93 vs 1.91) and come with a worse DD and lower edge.
The liquidity gate is IS-heavy (OOS 1.83 vs 1.91). Below-200d SMA buys only 17 months and saves the cost, but loses
the DD cut. Insurance works because nobody knows which month the crash starts; buy every month.
FRED timed out in the container: the cache was built from curl'd CSVs (WALCL/RRPONTSYD/WTREGEN_202612.parquet).

OTM sweep (OTM=1): monthly 30d put x0.5, hold vs sell 50% at 3x (all CAGR / Sharpe / DD; IS / OOS Sharpe; edge).

| OTM | hold | IS / OOS | edge | 50% at 3x | IS / OOS | edge |
|-----|------|----------|------|-----------|----------|------|
| 0% | 29.33 / 1.95 / -8.26 | 2.01 / 1.93 | +2.17 | 30.36 / **2.00** / -8.27 | 2.05 / 1.98 | +3.17 |
| 1% | 29.24 / 1.93 / -7.93 | 2.00 / 1.88 | +2.99 | 30.51 / 1.98 / -7.93 | 2.03 / 1.96 | +4.28 |
| 2% | 29.44 / 1.89 / -7.70 | 1.91 / 1.90 | +3.86 | 30.50 / 1.94 / **-7.69** | 1.96 / 1.96 | **+4.93** |
| 3% | 29.24 / 1.86 / -7.91 | 1.91 / 1.85 | +3.06 | 30.25 / 1.91 / -7.97 | 1.95 / 1.91 | +3.91 |
| 4% | 29.24 / 1.85 / -8.59 | 1.89 / 1.84 | +1.18 | 30.29 / 1.91 / -8.00 | 1.94 / 1.91 | +3.86 |
| 5% | 29.21 / 1.85 / -9.10 | 1.92 / 1.82 | -0.55 | 30.24 / 1.90 / -8.33 | 1.95 / 1.89 | +2.89 |
| 7% | 29.36 / 1.83 / -9.33 | 1.89 / 1.79 | -1.14 | 30.27 / 1.87 / -8.58 | 1.93 / 1.85 | +2.23 |
| 10% | 29.86 / 1.81 / -9.12 | 1.86 / 1.80 | +0.06 | 30.45 / 1.84 / -9.37 | 1.90 / 1.80 | -0.18 |

Sharpe rises smoothly as the strike moves toward ATM, in both halves; the take beats hold at every OTM up to 7%.
Best Sharpe: ATM 2.00 (OOS 1.98). Best edge / DD: 2% OTM 30.50 / 1.94 / -7.69, edge +4.93. Cost stays ~0.8-1 CAGR
everywhere. 14-17 takes per variant, mostly 2020/2022. Lead: 0-2% OTM, sell half at 3x; walk-forward still untested.
Lead picked (user): 2% OTM, sell half at 3x — 30.50 / 1.94 / -7.69, edge +4.93.

Lead 1-2% OTM, sell half at 3x: robustness (all CAGR / Sharpe / DD; edge vs plain wheel at equal DD).
- Size (SIZE=1): x0.5 is the sweet spot; x0.25 Sharpe 1.91 edge +1.5, x0.75 1.91 / -0.7, x1.0 1.78-1.79 edge -4..-6.
  Take level: 2% at 2.5x 30.61 / 1.95 / -7.35 edge +6.42 (21 takes), 2x +3.7, 4x +3.6, 5x +4.3 (4-6 takes). Share
  sold 33-67% all +4.2..+4.4; selling 100% at 3x loses the DD cut (-9.73, edge -0.1). Plateau, not a spike.
- Fills (FILL=1): buy at mid +0.2 edge; selling 5% under the bid 2% edge +3.94, 10% under +2.21 (1% OTM +0.19):
  2% survives bad crash fills, 1% does not.
- Walk-forward (WF=1, yearly best-Sharpe of 0/1/2/3/5% x hold/2x/3x/4x on all prior years, 2021+): picks 0%/3x
  every year except 2022 (5%, chosen on 2020-21 only). WF 24.86 / 1.83 / -8.56 vs fixed 2% 26.08 / 1.93 / -7.69
  vs plain wheel 26.29 / 1.78 / -9.56. Picking adds nothing; take always wins the pick, the fixed 2% beats the WF.
- Synthetic 1999+ wheel (wheel_crash_put_synth.py, BS at VXN x0.856 calibrated to the real 2% cost): full
  30.65 / 2.21 / -35.61 -> 2% hold 30.14 / 2.64 / -14.72, 2% half at 3x 30.79 / 2.55 / -18.85. Dot-com DD -30.9
  -> -13.7 hold / -16.2 take; GFC -18.4 -> -7.5 / -11.6. In long crashes holding beats the take (the put keeps paying).
Verdict: 2% OTM 30d x0.5 monthly put is the lead (Sharpe 1.83 -> 1.93-1.95 real, DD halved in synthetic crashes).
Take half at 2.5-3x adds CAGR on real chains but gives back DD in long bear markets; keep it 33-50%.
- Synthetic by start date (none | 2% hold | 2% half at 3x): 2020-01-02 28.63/2.22/-17.58 | 28.37/2.73/-8.48 | 29.21/2.62/-9.90; 2020-03-02 31.32/2.67/-10.53 | 29.48/3.01/-5.38 | 29.17/2.83/-6.59; 2021-01-04 29.40/2.84/-10.53 | 29.04/3.04/-8.30 | 29.66/3.15/-6.38. Starting before COVID, the put costs nothing and halves DD.
## 2026-12-15 Reverse-split drift: strong, but not tradable here
`reverse_split.py`. All US reverse splits since 2017 from Polygon's market-wide splits feed, ETFs dropped (7,708
splits; 2,655 with clean bars, mostly delisted names). Abnormal return vs IWM on adj_close from the execution close:
+20 -11.80% (t -13.4), +60 -21.42%, +120 -31.13% (t -20.5), +250 -40.29% (median -66%). It holds in both halves
(IS <=2021 +20 -8.56% t -4.6, +120 -14.29%; OOS 2022+ +20 -12.53%, +120 -35.60% t -21.2) and in every bucket: ratio
>= 1:10 is worst (+120 -34.78%), pre-split price >= $1 still drifts (+120 -16.55%, t -5.0). Names that delist inside
the horizon drop out, so the true drift is if anything larger. A short book is the obvious trade, but these are
penny / compliance names: hard to borrow (often 50-300% a year, frequently no locate) and rarely optionable, so the
gross number cannot be captured at this account size with any confidence. `reverse_split_veto.py`: as a flagship veto
it is a no-op; 37 of 625 picks ever had a reverse split, none in the 90/180/365 days before formation (the flagship's
price and size filters already exclude them). Baseline unchanged (2016-2020 98.3% Sharpe 2.03, 2021+ 55.7% Sharpe
1.74). Kept as a fact (never hold a stock long after a reverse split), not a strategy.

## 2026-12-15 Reverse-split drift via puts or borrow, refuted
`reverse_split_puts.py`. Of 2,369 reverse splits 2020+, 336 had ThetaData put quotes. auditor_scan.put_trade buys the
~180 DTE (min 60) put nearest the money at the ask on the first quote after the split and holds it to expiry: mean
-36%, median -70%, win 25% (t -6.9); IS <=2021 n 57 -39%, OOS 2022+ n 279 -35%. Median ask is 37.9% of spot at 156 DTE:
the market prices the drift into the puts. The optionable subset also drifts far less (raw short over the same window
+5% mean vs the -31% abnormal of the whole set): the drift lives in names with no options. Borrow today (IBKR file, 378
names that split in the last 180 days): 87% listed, fee median 73.1% a year, p75 205.2%, 49% of listed above 50%. At a
73% fee a 120-day short pays about 24% in borrow against a 31% mean abnormal drop with fat right tails, before
locate failures and recalls. Not worth running. Closed.

## 2026-12-15 Month-end pension rebalancing flow, refuted
`rebalance_flow.py`. Signal at the close 5 sessions before each month's last session: SPY minus AGG return month to date
(when stocks beat bonds, balanced funds should sell stocks into the month end, most at quarter ends). 119 month ends
2017-01..2026-11 (Polygon bars start 2017). Into the month end (T-5 to T), top minus bottom tercile: IS <=2021 SPY
-1.73% (t -1.9, corr -0.36), QQQ -1.67% (t -1.6); OOS 2022+ SPY -0.61% (t -0.9), QQQ -0.88% (t -1.0). Quarter ends,
where the flow is largest, flip: IS corr -0.72 but OOS +0.15 / +0.22 (hi-lo +0.33% / +0.52%). The first 3 sessions of
the next month show no reversal (|t| <= 0.8). Right sign on plain month ends but never t 2, and the wrong sign where the
theory is strongest: this is generic short-term reversal, already tested. Refuted.

## 2026-12-15 Variance-risk-premium put gate on the final wheel, refuted
`wheel_vrp_gate.py`. VRP = VXN (FRED VXNCLS) minus QQQ 20-day realized vol, read at the close; new puts only when the
condition holds vs only when it does not. Final 31.29 / 1.83 / -9.56. VRP > 0 (75% of days) 15.59 / 1.57 / -9.86;
VRP > 1y median 19.70 / 1.57 / -8.64 (NOT 22.72 / 1.45); VXN/RV20 > 1y median 19.71 / 1.56 / -8.64; VRP up over 5d
15.56 / 1.25 / -14.55. Every gate halves CAGR for at most a 1-point DD gain and lower Sharpe; same as every put gate
before it. Refuted.

## 2026-12-15: Crisis diversifiers next to the final wheel (engine/experiments/wheel_diversifiers.py)

Final QQQ wheel mixed daily with TLT, IEF, DBMF, KMLM, BTAL, TAIL or GLD (total return), weights 0.9/0.1, 0.8/0.2,
1.0/0.1, 1.0/0.2, 1.0/0.3, borrowing above 1.0 at T-bill + 1.5%. Window 2021+ (KMLM inception), edge = CAGR minus the
wheel's own leverage frontier on the same window at equal max DD. Wheel alone 2021+: 26.31% / Sharpe 1.78 / -9.56%.

- TLT (corr +0.08, own -7.3%/yr): edges -3.5 to -14.5. IEF: -0.9 to -7.5. Bonds lost in the 2022 rate shock.
- DBMF (corr +0.09, +9.5%/yr): edges -2.6 to -7.7, Sharpe up to 1.87 but DD worse. KMLM (corr -0.11): edges -1.8 to
  -5.6, IS Sharpe up to 2.15 but OOS at most 1.78.
- TAIL (corr -0.50, -8.5%/yr): edges -0.1 to -4.7.
- GLD: 0.9/0.1 edge +2.04, 1.0/0.1 +1.60, larger weights fade to -0.54; same as the earlier gold test.
- BTAL (anti-beta, corr -0.48, own -3.5%/yr): the only consistent positive edge. 0.9/0.1 23.41% / 1.89 / -7.61%
  (edge +2.81; IS 1.98, OOS 1.88); 0.8/0.2 20.48% / 1.97 / -6.51% (edge +3.01; IS 2.02, OOS 1.98); 1.0/0.2 24.90% /
  1.87 / -8.25% (edge +2.43).

Caveats: short window, 35 combinations tested, BTAL loses money on its own and relies on its negative correlation.
Follow-up below re-runs BTAL and GLD from 2020-03 with levered mixes. No live change.

Follow-up from 2020-03 (the wheel's full window, DV_START=2020-03-02): BTAL does not hold up. The corr is -0.38 and
BTAL's own return is -6.1%/yr. 0.9/0.1 keeps edge +2.38 (27.47% / 1.88 / -7.80%), but 0.8/0.2 flips from +3.01 to
-4.05 and 1.0/0.2 from +2.43 to -2.21. Every levered wheel + BTAL (+ GLD) mix from 1.2x to 1.5x has a negative
edge, -2.5 to -5.2. GLD repeats: 0.9/0.1 edge +2.42 (29.61% / 1.87 / -8.40%), 1.0/0.1 +2.05, larger weights fade.
Verdict: BTAL is a 2021+ artefact (it helped in 2022 and hurt in the 2020 rebound). No diversifier beats plain wheel
leverage except a small GLD sleeve, which is already known and not adopted.

## 2026-12-15: S&P 500 additions drift (engine/experiments/index_inclusion.py)

Wikipedia dropped its "Selected changes" table, so only additions are testable, from the constituents table's
"Date added" column (current members only, survivorship flatters). 155 additions 2017+, 137 with bars. Abnormal
return vs SPY around the effective date: -5..0 -0.98% (t -0.6), +20 -0.82% (t -1.0), +60 +1.87% (t +0.8), +120
+3.75% (t +0.8). IS <= 2021: -2.81 / -0.51 / +0.38 / +0.38; OOS 2022+: +0.72 / -1.11 / +3.41 / +7.34, none with |t| > 1.5.
Verdict: no inclusion effect left, neither the run-up nor the post-inclusion reversal. Deletions untested (no data).

## 2026-12-15: Frog-in-the-pan as a flagship veto (engine/experiments/fip_veto.py)

Information discreteness ID = sign(12-1 return) x (% down days - % up days) per flagship pick at formation (517 of
625 picks have 150+ sessions). Mean pick month return by ID tercile: continuous 4.38%, mid 4.29%, discrete 5.25%
(2016-2020: 4.66 / 5.68 / 8.19; 2021+: 4.24 / 3.41 / 3.99). The flagship's jumpy picks are its best, the opposite of
the frog-in-the-pan premise. Vetoing them into SPY: top ID tercile (169 vetoed) Sharpe 1.87 to 1.71 (2016-2020 2.03 to
1.87, 2021+ 1.74 to 1.59), CAGR 75.7% to 57.2%, DD -21.0% to -16.0%; ID > 0 (123 vetoed) Sharpe 1.77, both halves
lower. Refuted; FIP stays a standalone-book result only. (Baseline here is the monthly basket from flagship_history,
Sharpe 1.87, not the 1.92 daily figure.)

## 2026-12-15: Jade lizard on the final wheel (engine/experiments/wheel_jade_lizard.py)

A 7d OTM QQQ bear call spread sold back to back next to the wheel's put, on cash days only or every day, short/long
call deltas 0.10/0.05, 0.15/0.05, 0.20/0.10, 0.30/0.15, 1 or 2 spreads per 100 shares, P&L compounded into the final
wheel (frame of wheel_held_spread). Final wheel 31.29% / 1.83 / -9.56%.
- Cash days (156-157 spreads): edges -3.31 to +0.11, best 0.15/0.05 x1 31.40% / 1.82 / -9.39% (+0.11), 0.10/0.05 x1
  31.33 / 1.83 / -9.21 (+0.04). Sharpe never above 1.83. (Variants with DD below the wheel's are compared with the 1.0x
  frontier floor, so their small edge is slightly understated, not enough to matter.)
- Every day (283-286 spreads): edges -1.49 to -17.71; the calls on held days double up the short-call exposure.
Verdict: refuted. Selling calls against QQQ's drift earns nothing net; the wheel's put already holds the premium.

## 2026-12-15: Inverse-volatility sizing inside the flagship basket (engine/experiments/flagship_invvol.py)

Each month's pick weights rescaled by 60-session daily vol before formation (538 of 625 picks with history, the rest
get the month's median; median vol 2.9%/day), monthly exposure and conviction multiplier kept. Rebuilt baseline from
flagship_history (sum w x ret) tracks basket_ret at corr 0.976 and reproduces Sharpe 1.92 / DD -18.6%.
- Baseline 72.6% / Sharpe 1.92 / -18.6% (2016-2020 2.04, 2021+ 1.82).
- 1/vol 63.2% / 1.84 / -13.0% (1.96, 1.74). 1/sqrt(vol) 67.1% / 1.89 / -15.2% (2.01, 1.79). 1/vol capped at 0.5-2x the
  original weight 64.9% / 1.88 / -13.2% (1.97, 1.82).
Verdict: refuted on Sharpe, no variant beats the baseline in either half; the high-vol picks carry the return. Only
upside is a lower max DD (-13% vs -18.6%), a single-event statistic, not enough to trade the Sharpe for.

## 2026-12-15: Flagship picks reporting earnings in the holding month (engine/experiments/flagship_earnings.py)

EODHD report dates for 590 of 625 picks; 197 report inside the month. Mean month return: reporters 5.07%, non-reporters
4.00%, unknown 4.94% (2016-2020: 4.91 vs 5.24; 2021+: 5.16 vs 3.15), so the sign flips between halves. Vetoes into SPY
against the monthly baseline Sharpe 1.87 (2016-2020 2.03, 2021+ 1.74): reporters 1.65 (1.87, 1.47); reporters with a
negative last surprise (64 picks) 1.79 (2.08, 1.56); non-reporters 1.34 (1.37, 1.31). Refuted: holding through
earnings neither helps nor hurts reliably, and every veto loses Sharpe overall.

## 2026-12-15: Flagship picks in their second month (engine/experiments/flagship_hold2.py)

Month-2 return (next formation to the one after, adj_close) for 535 of 625 picks: month 1 4.86%, month 2 1.89%, excess
vs SPY +0.82% (t +1.1); 2016-2020 +0.69% (t +0.6), 2021+ +0.90% (t +1.0). A 2-month overlapping book (half this month's
basket, half last month's picks) drops Sharpe 1.87 to 1.63 (2016-2020 2.03 to 1.82, 2021+ 1.74 to 1.46), CAGR 75.7% to
48.0%. Refuted: the flagship's edge is a one-month effect; keep the monthly rebalance.

## 2026-12-15: Flagship entry delay on the current book (engine/experiments/flagship_entry_delay.py)

Each pick of the current flagship history (core + max_dil + RSI/SI/small skips + SPY pullback half) bought k sessions
after the formation close and held to the next formation (adj_close, 538 of 625 picks with bars; the rest keep the
history ret at every k, which flatters the delayed arms). k = 0 rebuilt from bars matches the history (corr 0.998,
mean 4.58% vs 4.66%).

| entry | pick mean / month | excess vs SPY | all CAGR / Sharpe / DD | 2016-2020 Sharpe | 2021+ Sharpe |
|---|---|---|---|---|---|
| k = 0 (formation close) | 4.58% | 3.61% | 70.7% / 1.87 / -19.9% | 1.97 | 1.78 |
| k = 1 | 3.92% | 3.15% | 61.0% / 1.64 / -23.3% | 1.73 | 1.57 |
| k = 2 | 3.12% | 2.48% | 48.9% / 1.46 / -27.2% | 1.58 | 1.35 |
| k = 3 | 2.91% | 2.41% | 46.3% / 1.38 / -28.4% | 1.54 | 1.23 |
| k = 5 | 2.61% | 2.30% | 42.3% / 1.34 / -27.1% | 1.50 | 1.20 |

The 2026-12-13 test on the older book (rebal_timing_score) lost little at +1 (Sharpe 1.55 vs 1.53); the current book
loses 0.23 Sharpe per day of delay at first, both halves, so the newer skips pick names that run in the first
sessions. Live implication: the published Sharpe assumes buying at the month-end close the signal is computed on.
Next-day fills should expect about 1.64 before costs; to keep the backtest, form the book from near-close prices and
send market-on-close orders on the last session of the month. Not changed live.

## 2026-12-15: Flagship pullback months, idle half in SPY/QQQ (engine/experiments/flagship_idle_half.py)

17 of 122 months run at exposure 0.5. Book = exposure x basket_ret + (1 - exposure) x X. Pullback months average basket
3.08%, SPY 0.72%, QQQ 0.75%. Idle in cash (official) 72.6% / Sharpe 1.92 / DD -18.6%; SPY 73.3% / 1.91 / -15.7%; QQQ
73.4% / 1.91 / -15.6%; full basket (no pullback rule) 75.7% / 1.87 / -21.0%. Halves: cash 2.04 / 1.82, SPY 2.03 / 1.80,
QQQ 2.03 / 1.81. A tie on Sharpe (+0.7-0.8 CAGR, lower DD, Sharpe -0.01); keep cash, which also earns T-bill live.

Frame note: flagship_history's basket_ret is the unscaled basket; the official 1.92 applies exposure. The 2026-12-15
veto tests (fip_veto, flagship_earnings, reverse_split_veto) used the unscaled basket_ret (Sharpe 1.87) as the
baseline and scaled the vetoed picks by exposure; this touches only the 17 pullback months, and every veto there lost
0.08-0.53 Sharpe, so the verdicts stand. flagship_invvol and flagship_entry_delay rebuild sum(w x ret) with exposure
and are exact.

## 2026-12-15: Flagship intra-month stop-loss per pick (engine/experiments/flagship_stop.py)

Exit a pick at the first close at or below -s from the entry close (fixed) or from its running peak (trailing), cash
until the next formation. 538 of 625 picks have bars (rebuilt return corr 0.998 with history). [all | 2016-2020 | 2021+]
CAGR / monthly Sharpe / max DD: no stop 70.7 / 1.87 / -19.9 | 1.97 | 1.78. Fixed 10% 53.9 / 1.48 / -27.6; trail 10%
44.8 / 1.44 / -20.3; fixed 15% 58.2 / 1.56; trail 15% 52.3 / 1.48; fixed 20% 66.8 / 1.76 / -22.2; trail 20% 63.4 /
1.67; fixed 25% 67.7 / 1.77 / -19.9; trail 25% 65.9 / 1.72. Every stop lowers Sharpe in both halves and none lowers
max DD: stopped picks rebound within the month. Refuted; hold to the next formation. Close-only fills (gaps through the
stop would be worse).

## 2026-12-15: Flagship intra-month take-profit per pick (engine/experiments/flagship_takeprofit.py) - CANDIDATE

Exit a pick at the first close at or above +s from the entry close, cash until the next formation, proceeds not
reinvested; TP_LEV levers the take-profit books with 5%/yr borrow. [all | 2016-2020 | 2021+] CAGR / monthly Sharpe /
max DD (monthly). Base 70.7 / 1.87 / -19.9 | 89.2 / 1.97 / -9.2 | 56.1 / 1.78 / -19.9.
Unlevered: tp 8% 42.8 / 1.95 / -14.5; tp 10% 50.6 / 2.11 / -12.5 (2.46 | 1.83); tp 12% 56.1 / 2.11 / -12.0 (2.43 |
1.85); tp 15% 57.8 / 2.08 / -12.3 (2.42 | 1.82); tp 20% 61.2 / 2.01 / -12.6 (2.25 | 1.82); tp 25% 63.2 / 1.89 / -18.6;
tp 40% 76.0 / 1.83; tp 60% 70.1 / 1.89. At 1.5x: tp 10% 77.0 / 2.03 / -18.9; tp 12% 86.2 / 2.03 / -18.2 (2021+ 67.8 /
1.78 / -18.2); tp 15% 89.1 / 2.01 / -19.6; tp 20% 94.5 / 1.95 / -20.0. At 1.3x: tp 12% 73.8 / 2.06 / -15.7.
A plateau from 10% to 20%: capping in-month spikes cuts DD from -19.9 to about -12 and lifts Sharpe 1.87 to 2.0-2.1,
so 1.5x leverage gives about +15 CAGR at equal DD. But the gain is mostly 2016-2020; 2021+ Sharpe is only level
(1.82-1.85 vs 1.78) while 2021+ DD falls -19.9 to -12. Close-to-close trigger and fill; monthly DD only; leverage on
small caps may be limited. Not adopted; next check fills with an intraday limit order at +s.

### Limit-fill check (engine/experiments/flagship_tp_limit.py)

A resting limit sell at +s (fill at the open if it gaps over, else at the limit on the session high) triggers more
often (tp 12% on 33.3% of picks vs 27.5%) and sells intraday spikes that close higher. Unlevered [all | 2016-2020 |
2021+]: tp 10% 41.8 / 1.96 / -13.9 (2.28 | 1.70); tp 12% 47.4 / 2.01 / -13.0 (2.39 | 1.71); tp 15% 52.0 / 2.02 /
-13.8 (2.46 | 1.68); tp 20% 59.0 / 2.05 / -14.1 (2.34 | 1.82); base 1.87 (1.97 | 1.78). At 1.5x tp 20% 90.9 / 1.98 /
-22.1. At 10-15% the 2021+ Sharpe falls below the base; only tp 20% stays level (1.82): the gain is 2016-2020. Verdict: weak. Only the close-triggered version (decided near the close) holds
2021+ Sharpe level, with lower DD; not adopted. A DD reducer at best, not a Sharpe edge in recent years.

## 2026-12-15: Flagship equity-curve gate (engine/experiments/flagship_equity_curve.py)

Next month's exposure x0.5 or x0 when the official book's own trailing 1/3/6-month return is below 0, or its equity is
below its 6/10-month average (state known at formation); plus the reverse. [all | 2016-2020 | 2021+] CAGR / monthly
Sharpe / max DD: official 72.6 / 1.92 / -18.6 | 2.04 | 1.82. Best: past 6m < 0 x0.5 70.6 / 1.90 / -15.1; equity < 10m
avg x0.5 70.4 / 1.89 / -15.1; past 3m < 0 x0.5 68.1 / 1.88 / -11.0 (1.78 2021+); past 1m < 0 x0.5 59.9 / 1.84. Every
x0 version and every reverse version is worse. No gate raises Sharpe in either half; past 3m x0.5 is a DD reducer
(-18.6 to -11.0) at Sharpe -0.04. Refuted.

## 2026-12-15: Flagship picks hedged with their sector ETF (engine/experiments/flagship_sector_hedge.py)

Each pick paired with a short of its own sector ETF (same-month etf_ret from flagship_history), h = 0.25/0.5/1, and a
SPY hedge for reference; borrow ignored. Pick corr with own ETF +0.43, with SPY +0.23. [all | 2016-2020 | 2021+] CAGR /
monthly Sharpe / max DD: official 72.6 / 1.92 / -18.6 | 2.04 | 1.82. ETF h 0.25 66.6 / 1.93 / -17.0 (2.04 | 1.85);
h 0.5 60.4 / 1.90 / -15.5; h 1 47.9 / 1.67 / -15.2. SPY h 0.25 67.7 / 1.90 / -19.5; h 0.5 1.86; h 1 1.69 / -22.5.
The sector carries part of the alpha (the picks come from the top-accelerating sectors), so hedging it gives up return
as fast as risk. Best is a tie (1.93 vs 1.92, before borrow on thin ETFs). Refuted.

## 2026-12-15: The flagship's sector ranking traded as ETFs (engine/experiments/flagship_sector_etfs.py)

Equal-weight top-k sector ETFs by the flagship's all_sectors rank, same-month etf_ret. [all | 2016-2020 | 2021+] CAGR /
monthly Sharpe / max DD: top 1 -13.6 / -0.17 / -89.3; top 3 -5.3 / -0.13 / -58.6; top 5 1.7 / 0.19 / -36.2; top 10
4.5 / 0.35 / -27.5; SPY 13.9 / 0.95. As a 20% sleeve next to the official book (72.6 / 1.92 / -18.6): top 10 57.1 /
1.83 / -15.9, top 5 1.82, top 3 1.79, top 1 1.76; 30% sleeves worse. The acceleration ranking has no value at the ETF
level (top-1 ETF loses money); the edge is entirely in the stock selection inside the sectors. Refuted.

## 2026-12-15: Flagship exposure by the month's pick count (engine/experiments/flagship_pick_count.py)

Official book by pick count: 1-3 picks 37 months mean +8.04% std 11.01% Sharpe 2.53 (halves +7.69 / +8.46); 4-5 picks
32 months +2.92% / 6.06% / 1.67; 6-7 picks 33 months +3.24% / 8.56% / 1.31; 8+ picks 20 months +6.04% / 9.50% / 2.20.
U-shape, but scaling exposure on it lowers Sharpe (official 72.6 / 1.92 / -18.6): x0.5 when <= 3 picks 52.4 / 1.83;
x1.5 when >= 6 86.0 / 1.82 / -24.1; inverse x0.5 when >= 6 57.0 / 1.84 / -13.6; x1.5 when <= 3 92.0 / 1.83 / -20.0;
x2 when <= 3 111.7 / 1.73 / -21.3; x1.5 when <= 3 and x0.75 at 4-7 84.3 / 1.77 / -16.2. The few-pick months earn more
but are more volatile, so equal exposure is already near the best mix. Refuted.

## 2026-12-15: Flagship holding days (engine/experiments/flagship_hold_days.py)

Each pick sold at the close k sessions after formation, cash until the next formation. [all | 2016-2020 | 2021+] CAGR
/ monthly Sharpe / max DD: full month 70.7 / 1.87 / -19.9 | 1.97 | 1.78; exit day 3 19.9 / 1.23 / -20.7; day 5 23.6 /
1.33 / -16.8; day 10 39.5 / 1.54 / -22.1; day 15 58.6 / 1.61 / -20.5 (2021+ 1.38). The return accrues across the
whole month and the late weeks carry the best risk-adjusted part; early exit loses everywhere. Refuted.

## 2026-12-15: Flagship buy-the-dip add-on per pick - CANDIDATE (engine/experiments/flagship_dip_add.py, flagship_dip_limit.py)

When a pick first falls -d from its entry close, add a x its original weight and hold to the next formation (the mirror
of the refuted stop-loss). [all | 2016-2020 | 2021+] CAGR / monthly Sharpe / max DD (monthly); base 70.7 / 1.87 /
-19.9 | 1.97 | 1.78.
- Close trigger, no borrow (flagship_dip_add): d 10% +0.5 80.2 / 1.99 / -17.3 (2.15 | 1.86); 10% +1 89.5 / 2.05 / -20.0
  (2.28 | 1.86); 15% +0.5 77.7 / 1.95; 20% +0.5 73.1 / 1.91; 30% +1 75.7 / 1.95.
- With 5%/yr borrow on the added weight, close trigger vs a resting limit buy at -d (fill at the open if it gaps below,
  else at the limit on the low), flagship_dip_limit: close 10% +0.5 79.7 / 1.98 / -17.4 (2.14 | 1.85); limit 10% +0.5
  82.4 / 1.99 / -19.6 (2.11 | 1.88); limit 12% +0.5 83.1 / 2.00 / -17.4 (2.13 | 1.89); limit 12% +1 95.4 / 2.04 / -22.7
  (2.22 | 1.89); limit 15% +0.5 78.9 / 1.97 / -18.2; limit 8% +0.5 1.83 and +1 1.73 (too many fills).
Sharpe up +0.1 in both halves on a plateau 10-15%, after borrow and with realistic limit fills; adds fire on 23-30% of
picks. Consistent with the stop result: picks mean-revert inside the month. Caveats: 87 of 625 picks have no bars
(mostly delisted) and keep their history return with no add, so adds into names that went to zero are missing; DD is
month-end only; adds raise gross exposure (about +0.15 on average). Not adopted; next check the add's effect on the
delisted picks and intra-month DD.

Delisted / no-bar check: 57 of 625 picks are delisted, mean month return +5.1%, worst -24.8% (acquisitions, not
blow-ups). The 87 no-bar picks now get the add when the history mae (worst in-month drop) reaches -d, filled at -d:
close 10% +0.5 78.8 / 1.96 / -17.4 (2.10 | 1.84); limit 10% +0.5 81.5 / 1.96 / -19.6 (2.07 | 1.86); limit 12% +0.5
82.6 / 1.99 / -17.7 (2.10 | 1.89); limit 12% +1 94.3 / 2.01 / -23.3 (2.17 | 1.88); limit 15% +0.5 78.7 / 1.96 / -18.2.
Still about +0.1 Sharpe in both halves. Next: daily intra-month DD.

## Flagship dip add-on, daily intra-month equity (2026-12-15) — REFUTED as an upgrade

`flagship_dip_daily.py` marks each month's book every session: picks follow their adj_close path, cash stays flat, and the add is bought at the limit fill on the first session whose low reaches -d (borrow ignored here). Picks without bars, or with gaps in their bars, stay flat and book their monthly return on the last day. CAGR matches the monthly frame (70.1 vs 70.7), so the chaining is right. Format: CAGR / daily Sharpe (annualised) / daily max DD, for all | 2016-2020 | 2021+.

- No add: 70.1 / 1.63 / -30.6 | 90.3 / 1.92 / -30.6 | 56.9 / 1.41 / -26.5
- Limit 12% +0.5: 82.8 / 1.62 / -37.3 | 104.2 / 1.80 / -37.3 | 68.8 / 1.47 / -28.8
- Limit 10% +0.5: 82.3 / 1.60 / -37.3 | 103.1 / 1.78 / -37.3 | 68.6 / 1.45 / -29.6
- Limit 12% +1: 95.6 / 1.56 / -44.0 | 118.5 / 1.67 / -44.0 | 80.6 / 1.48 / -32.5

At daily resolution the add-on's Sharpe gain disappears: 1.62 vs 1.63 overall, worse in 2016-2020 and only +0.06 in 2021+. The daily max DD gets deeper (-37.3% vs -30.6%). The +0.12 monthly Sharpe came from month-end sampling hiding the intra-month dip that the add-on doubles into. This is effectively leverage bought at the worst moment, so it is not adopted.

Side finding that matters for going live: the official flagship's real intra-month max DD is about -30.6% (2016-2020), not the -18.6% month-end figure, and its daily Sharpe is about 1.63, not 1.92. Monthly numbers understate the flagship's path risk.

## Flagship daily vol target (2026-12-15) — REFUTED

`flagship_voltarget_daily.py` takes the daily flagship book (flagship_dip_daily frame, no add), whose realised vol is 0.37. It scales exposure each day by target / trailing 20-session realised vol, using the value known at yesterday's close. Costs: 5%/yr borrow above 1x and 0.1% per unit of exposure change. Format: CAGR / daily Sharpe / daily max DD, for all | 2016-2020 | 2021+.

- Base: 70.1 / 1.63 / -30.6 | 90.4 / 1.92 / -30.6 | 56.9 / 1.41 / -26.5
- Target 0.25, cap 1.0: 45.1 / 1.58 / -23.7
- Target 0.25, cap 1.5: 47.8 / 1.48 / -27.5
- Target 0.35, cap 1.0: 56.0 / 1.64 / -24.2 | 67.0 / 1.93 / -24.2 | 48.5 / 1.45 / -24.0
- Target 0.35, cap 1.5: 64.5 / 1.53 / -33.9
- Target 0.45, cap 1.0: 61.7 / 1.65 / -27.2 | 75.6 / 1.98 / -27.2 | 52.4 / 1.44 / -24.1
- Target 0.45, cap 1.5: 77.3 / 1.57 / -35.7

The best variant gains only +0.02 Sharpe for 8-14 points of CAGR, which is no better than simply holding less. Levering up in calm periods (cap 1.5) hurts. The flagship's vol is not predictive enough to time, the same verdict as the vol-managed QQQ test.

## Flagship daily SPY/QQQ crash breaker (2026-12-15) — REFUTED

`flagship_crash_breaker.py` takes the daily flagship book and moves it to cash for the rest of the calendar month once SPY's (or QQQ's) close is X% below its 20-session high. The decision is made at that close and applied from the next session, with a 0.1% cost per exit. Format: CAGR / daily Sharpe / daily max DD, for all | 2016-2020 | 2021+.

- Base: 70.1 / 1.63 / -30.6 | 90.4 / 1.92 / -30.6 | 56.9 / 1.41 / -26.5
- SPY 5%: 44.3 / 1.44 / -22.8; SPY 8%: 50.2 / 1.48 / -28.6; SPY 10%: 56.2 / 1.58 / -24.0
- SPY 15%: 62.9 / 1.62 / -26.5 | 71.7 / 2.01 / -19.3 | 56.9 / 1.41 / -26.5
- QQQ 5%: 39.8 / 1.42 / -26.8; QQQ 8%: 48.9 / 1.54 / -22.8; QQQ 10%: 48.5 / 1.48 / -27.5
- QQQ 15%: 64.9 / 1.65 / -26.5 | 87.0 / 2.09 / -22.0 | 50.6 / 1.36 / -26.5

Every breaker cuts the March 2020 drawdown, so 2016-2020 Sharpe rises to about 2.0. In 2021+, however, every variant is equal or worse (Sharpe 1.06-1.41 vs 1.41), and overall Sharpe never beats 1.65 vs 1.63. The flagship recovers fast after index sell-offs, so being out costs more than the drawdowns it avoids. This is the same verdict as the monthly equity-curve gate.

## Flagship take-profit at daily resolution (2026-12-15) — REFUTED (fragile)

`flagship_tp_daily.py` takes the daily flagship book and sells each pick at the close of the first session that closes at or above +s since formation (0.1% cost). The proceeds sit in cash to month end. Format: CAGR / daily Sharpe / daily max DD, for all | 2016-2020 | 2021+.

- No take-profit: 70.1 / 1.63 / -30.6 | 90.3 / 1.92 / -30.6 | 56.9 / 1.41 / -26.5
- 12%: 54.8 / 1.66 / -28.3; 15%: 56.7 / 1.64 / -28.3; 20%: 60.2 / 1.65 / -29.1; 25%: 62.2 / 1.67 / -28.5
- 30%: 65.8 / 1.69 / -28.5 | 81.9 / 1.91 / -28.5 | 55.1 / 1.52 / -25.1
- 40%: 75.1 / 1.79 / -28.4 | 91.0 / 1.97 / -28.4 | 64.5 / 1.66 / -25.2
- 50%: 73.9 / 1.76 / -28.4 | 89.8 / 1.94 / -28.4 | 63.4 / 1.62 / -25.2

TP 40% looked like a win on all three measures, so `flagship_tp_hits.py` lists every trigger. There are 35 hits, 21 of which gained. The summed weight × (sell − end) is +0.384, split +0.012 in 2016-2020 and +0.371 in 2021+.

Three high-weight picks explain more than all of it:
- 2025-12 PLG (w 0.5): +0.169
- 2025-12 SVM (w 0.5): +0.129
- 2025-04 NXT (w 0.8): +0.095

Without them the sum is negative. Selling winners early also cost MVST 2024-11 (-0.145) and OSTK 2020-06 (-0.133). The edge rests on two months, so it is not adopted. This matches the earlier monthly take-profit verdict (weak, 2021+ only).

## Wheel + flagship mix at daily resolution (2026-12-15) — CONFIRMED

`wheel_flag_mix_daily.py` combines the final QQQ wheel's daily equity (wheel_flag_mix settings, $208,623, mid fills, from 2020-03-02) with the daily flagship book (flagship_dip_daily frame, no add), using daily-rebalanced weights. This rechecks the 2026-12-14 monthly two-account mix, because monthly marks hid about 10 points of the flagship's drawdown. Daily correlation between the two is 0.39 (monthly 0.50). Format: CAGR / daily Sharpe / daily max DD, for 2020-03+ | to 2022 | 2023+.

| Wheel / flagship | All | To 2022 | 2023+ |
|---|---|---|---|
| 100 / 0 | 31.3 / 1.84 / -10.5 | 35.7 / 1.82 / -10.5 | 28.4 / 1.88 / -9.3 |
| 90 / 10 | 36.6 / 2.04 / -11.3 | 41.6 / 2.00 / -11.3 | 33.2 / 2.11 / -10.5 |
| 80 / 20 | 41.9 / 2.12 / -12.3 | 47.6 / 2.07 / -12.3 | 38.0 / 2.20 / -12.1 |
| 70 / 30 | 47.1 / 2.11 / -13.6 | 53.5 / 2.07 / -13.4 | 42.9 / 2.18 / -13.6 |
| 60 / 40 | 52.4 / 2.06 / -15.4 | 59.4 / 2.03 / -15.4 | 47.7 / 2.11 / -15.1 |
| 50 / 50 | 57.6 / 1.99 / -17.7 | 65.4 / 1.98 / -17.7 | 52.4 / 2.03 / -16.7 |
| 0 / 100 | 82.6 / 1.69 / -28.3 | 93.8 / 1.72 / -28.3 | 75.3 / 1.68 / -26.5 |

The mix survives daily marking. Sharpe peaks at 80/20 to 70/30 (2.11-2.12 vs 1.84 for the wheel alone), with the same ranking in both halves. 80/20 adds about 10.6 points of CAGR for about 1.8 points of extra daily DD.

Caveats:
- Daily rebalancing is assumed; two separate accounts would drift between rebalances.
- The flagship book is the bars-rebuilt frame, with no-bar picks kept flat in the month.
- The flagship's 2020-03+ window starts right at the March 2020 low, so its standalone DD here (-28.3%) is close to the full-history -30.6%.

No live change without the user's confirmation.

## Wheel + flagship mix, rebalance frequency (2026-12-15)

`wheel_flag_rebal.py` uses the same daily books as wheel_flag_mix_daily. Each sleeve compounds on its own inside a period and is reset to the target weights at period start; no trading cost is charged. Format: CAGR / daily Sharpe / daily max DD, for 2020-03+ | to 2022 | 2023+.

- 80/20 daily: 41.9 / 2.12 / -12.3 | 47.6 / 2.07 / -12.3 | 38.0 / 2.20 / -12.1
- 80/20 monthly: 41.3 / 2.08 / -12.6; quarterly: 41.7 / 2.10 / -12.7
- 80/20 yearly: 43.2 / 2.13 / -12.8 | 50.0 / 2.13 / -12.5 | 38.6 / 2.15 / -12.8
- 80/20 never: 52.2 / 1.93 / -17.2
- 70/30 daily: 47.1 / 2.11 / -13.6; monthly: 46.3 / 2.07 / -14.2; quarterly: 46.9 / 2.07 / -14.4
- 70/30 yearly: 48.7 / 2.09 / -14.6
- 70/30 never: 58.5 / 1.87 / -19.6

Monthly, quarterly and yearly rebalancing all land within 0.05 Sharpe of daily. Yearly is the best and also the cheapest: letting the flagship run during the year adds 1.3-1.6 points of CAGR. Never rebalancing lets the flagship grow to dominate the account, so Sharpe falls to 1.87-1.93 and DD to -17..-20%.

Live: rebalance the two accounts once a year (or when the flagship drifts far from target).

## Wheel + flagship mix, band rebalance (2026-12-15) — tie with yearly

`wheel_flag_band.py` resets both sleeves to target at the close where the flagship weight leaves target ± b, and compares that with yearly rebalancing. Format: CAGR / daily Sharpe / daily max DD, for 2020-03+ | to 2022 | 2023+.

- 80/20 yearly: 43.2 / 2.13 / -12.8
- 80/20 ±5% (10 rebalances): 42.2 / 2.13 / -12.4
- 80/20 ±10% (4): 42.6 / 2.12 / -13.3
- 80/20 ±15% (3): 43.8 / 2.14 / -12.7 | 48.9 / 2.09 / -12.7 | 40.4 / 2.22 / -11.3
- 70/30 yearly: 48.7 / 2.09 / -14.6
- 70/30 ±5% (12): 46.9 / 2.11 / -13.6
- 70/30 ±10% (5): 47.5 / 2.09 / -14.0
- 70/30 ±15% (3): 48.5 / 2.06 / -14.2

All are within ±0.02 Sharpe of yearly, which is noise. Yearly rebalancing stays, as the simplest option.

## Wheel + flagship + GLD three-way mix (2026-12-15) — REFUTED

`wheel_flag_gold.py` uses the daily books from wheel_flag_rebal plus GLD adjusted close, with yearly rebalancing. Daily correlation of GLD is 0.13 with the wheel and 0.29 with the flagship. Weights are wheel / flagship / GLD. Format: CAGR / daily Sharpe / daily max DD, for 2020-03+ | to 2022 | 2023+.

- 80/20/0: 43.2 / 2.13 / -12.8 | 50.0 / 2.13 / -12.5 | 38.6 / 2.15 / -12.8
- 70/20/10: 41.5 / 2.14 / -11.8 | 46.7 / 2.11 / -11.8 | 37.9 / 2.19 / -10.7
- 65/20/15: 40.6 / 2.14 / -11.4
- 60/20/20: 39.7 / 2.12 / -11.4
- 70/30/0: 48.7 / 2.09 / -14.6
- 60/30/10: 46.9 / 2.09 / -13.3
- 55/30/15: 46.0 / 2.08 / -13.5

Gold leaves Sharpe flat (+0.01 at most) and costs 1.7-3.5 points of CAGR for about 1-1.4 points less DD, even though the 2023+ gold boom flatters it. With the flagship already in the mix, gold adds nothing. Not adopted.

## Wheel + flagship mix, flagship idle cash into the wheel (2026-12-15) — too small

`wheel_flag_cash.py` lets the flagship sleeve's idle cash (1 − exposure, as a share of the sleeve at the previous close) earn the wheel's daily return instead of 0, with yearly rebalancing. The average idle share is 0.06, and it exceeds 0.3 on 12% of days. Format: CAGR / daily Sharpe / daily max DD, for 2020-03+ | to 2022 | 2023+.

- 80/20: 43.2 / 2.13 / -12.8 vs with cash in the wheel 43.6 / 2.13 / -12.7
- 70/30: 48.7 / 2.09 / -14.6 vs 49.3 / 2.10 / -14.3
- Flagship alone: 82.6 / 1.69 / -28.3 vs 84.5 / 1.71 / -28.3

The gain is +0.4-0.6 CAGR with Sharpe flat. It is not worth moving money between two accounts; parking the idle flagship cash in SGOV is enough.

## Wheel + flagship mix, block bootstrap of the Sharpe gain (2026-12-15) — 80/20 robust

`wheel_flag_boot.py` runs a moving-block bootstrap (20-session blocks, 2000 draws, seed 0) on the paired daily returns of the wheel and the flagship (2020-03+). Both books are resampled on the same days, which keeps their correlation. It compares the daily Sharpe of the daily-rebalanced mix with the wheel alone.

- 80/20: actual gain +0.28, bootstrap median +0.31, 5th percentile +0.08, P(gain > 0) 0.986
- 70/30: actual gain +0.27, median +0.31, 5th percentile -0.01, P 0.947
- 50/50: actual gain +0.15, median +0.19, 5th percentile -0.25, P 0.750
- Flagship alone vs wheel: median -0.13, P(> 0) 0.361

The 80/20 diversification gain is robust to resampling the path. 70/30 is borderline at 5%, and heavier flagship weights are not reliable. This supports 80/20 as the Sharpe-first split. It only covers 2020-03+, one regime with no deep bear in the flagship's history beyond 2022.

## Flagship short-term run-up veto / tilt (2026-12-15) — REFUTED both ways

`flagship_runup_veto.py` computes each pick's return over the 5 and 21 sessions before formation (544 of 625 picks have bars), on top of the official flagship's existing RSI > 70 skip. Excess return is measured vs SPY over the holding month. The veto threshold is the 80th percentile of past picks only.

Quintiles:
- r5: q1 +4.16% (t 2.8), q2 +3.03%, q3 +3.25%, q4 -0.74%, q5 +7.99% (t 2.8; halves +13.55 / +5.88)
- r21: q1 +3.73%, q2 +1.98%, q3 +1.39%, q4 +1.54%, q5 +9.08% (t 3.2; halves +12.12 / +7.29)

So short-term reversal does not exist inside the flagship: the runners are its best picks. The books below use the monthly frame, as CAGR / monthly Sharpe / max DD, for all | 2016-2020 | 2021+.

- Official: 72.6 / 1.92 / -18.6 | 93.1 / 2.04 / -8.6 | 56.7 / 1.82 / -18.6
- Veto top r5 (25% of picks): 72.3 / 1.71 / -19.3
- Veto top r21 (19%): 56.6 / 1.60 / -18.9
- Tilt top r5 ×1.5 / ×2 / ×3: Sharpe 1.85 / 1.78 / 1.68
- Tilt top r21 ×1.5 / ×2 / ×3: 75.2 / 1.88 / -18.6, then 77.1 / 1.83, then 79.8 / 1.73 / -19.8

Vetoing the runners loses their outsized return. Overweighting them adds CAGR, but concentration raises volatility more, so Sharpe falls in both halves. Equal official weights stay.

## Flagship 52-week-high proximity (2026-12-15) — REFUTED

`flagship_52wk_high.py` measures each pick's close at formation divided by its highest close over the prior 252 sessions (George-Hwang); 483 of 625 picks have a full year of bars. Excess return is measured vs SPY over the holding month. Quintiles, from farthest to nearest the high: +4.34%, +1.43%, +7.04% (t 3.9), +0.93%, +3.05%. There is no order. The books below use the monthly frame, with thresholds from past picks only, as CAGR / monthly Sharpe / max DD, for all | 2016-2020 | 2021+.

- Official: 72.6 / 1.92 / -18.6
- Veto near high (13% of picks): 71.5 / 1.82 / -32.1
- Near high ×1.5 / ×2: Sharpe 1.88 / 1.84
- Veto far from high (20%): 54.5 / 1.52 / -27.0
- Far from high ×1.5: 74.9 / 1.90 / -18.9
- Far from high ×2: 76.5 / 1.85 / -19.1

Every variant is below the official 1.92. The 52-week-high effect does not work inside the flagship's picks.

## Flagship sector cap (2026-12-15) — no-op

`flagship_sector_cap.py` was meant to cap picks per sector ETF. However, the flagship already holds at most one pick per sector ETF in all 122 months, and every pick in a month has the same weight. So capping at 1-3 per sector returns the official book unchanged (72.6 / 1.92 / -18.6). The "top-sector share" split is just 1 / pick count, which repeats flagship_pick_count: months with 1-2 picks have the highest mean. Nothing to adopt.

## Flagship credit-spread gate (2026-12-15) — REFUTED both ways

`flagship_credit_gate.py` halves flagship exposure at formation according to credit stress. The signals are known at the formation close:
- Moody's BAA-10y spread (FRED BAA10Y, curl'd because FRED times out from the container; the ICE HY OAS on FRED now has only about 3 years) above its 63-session mean, up over 3 months, or up more than 0.25 over 3 months
- HYG/IEF price ratio below its 63- or 126-session mean

Monthly frame, official book (exposure × basket_ret). Format: CAGR / monthly Sharpe / max DD.

The flagship does better in stress months, not worse. Mean monthly return when the signal is on vs off:

| Signal | On | Off |
|---|---|---|
| BAA up 3m | +8.30% | +3.32% |
| BAA up > 0.25 | +14.45% | +3.95% |
| HYG/IEF < 126d mean | +8.08% | +3.18% |

- Official: 72.6 / 1.92 / -18.6
- Half exposure when stressed: Sharpe 1.79-1.92. The best is "BAA up > 0.25" at 59.8 / 1.92 / -18.6, which only gives up CAGR.
- Half exposure unless stressed (the mirror): 43.8-56.1 CAGR, Sharpe 1.66-1.80, DD -9.6..-14.3

Neither direction beats the official book on Sharpe. Stress months carry higher returns but also higher volatility, so the flagship is fine left alone through credit cycles. This adds to the list of refuted macro gates on the flagship (equity curve, crash breaker, vol target).

## Flagship by calendar month (2026-12-15) — no seasonality

`flagship_month_of_year.py` averages the official monthly return (exposure × basket_ret), and its excess over SPY, by the calendar month held. There are 9-11 months per calendar month; the overall mean is +5.07% raw and +3.88% excess.

- Every calendar month has a positive mean excess, from +1.93% (November) to +5.64% (April), with t between 1.0 and 2.2.
- Every month is positive in both halves (2016-2020 / 2021+); the lowest half-mean is +0.87% (June 2021+).
- January (+3.09%) and December (+4.42%) are ordinary: there is no small-cap January effect or tax-loss rebound beyond the average.

No month is weak enough to skip or strong enough to overweight, so the flagship runs all year.

## 2026-12-15 Flagship picks as calls instead of shares (modelled), refuted

Idea: buy 1-month ATM calls on the flagship picks for convexity on the runners. The cached option chains cover only 65 large caps, so the small-cap picks have no real quotes; this is a modelled upper bound. Premium is Black-Scholes ATM with IV = m x the pick's realised 60-session vol at formation, T = holding days / 252, r = 0; payoff max(month return, 0). A budget b of each pick's weight buys calls, the rest stays in cash (`engine/experiments/flagship_calls_model.py`). 531 of 625 picks have the vol; median realised vol 46%, median premium 5.3% of spot at IV = RV.

Official shares 72.6 / 1.92 / -18.6 (CAGR / monthly Sharpe / max DD). At IV = RV (no vol premium, no spread, an optimistic case) mean call return is +32% but the book is 48.9 / 1.29 / -33.6 at b 0.1, 91.4 / 1.24 / -56.5 at b 0.2, 128.4 / 1.22 / -72.8 at b 0.3; the 2021+ half has Sharpe 1.00-1.01 for every budget. At IV = 1.2 x RV Sharpe falls to 0.69-0.79 and DD to -44..-90; at 1.5 x RV the CAGR goes negative. Small-cap implied vol is normally above realised, so the real case is closer to the 1.2-1.5 rows. The flagship's edge is a mean drift with 56% hit rate, not a fat right tail, so calls only lever up the volatility. Refuted; shares stay.

## 2026-12-15 Wheel + flagship mix with a time-varying flagship weight, no edge

Idea: instead of a fixed 80/20 mix, set the flagship sleeve weight each month from data to the previous month end (`engine/experiments/wheel_flag_momo.py`, same daily frames as wheel_flag_rebal, monthly rebalance, 2020-03+). Variants: sleeve momentum (flagship 30% when its trailing 63/126/252-session return beat the wheel's, else 10%), flagship absolute momentum (30% when its trailing return > 0, else 10%), and inverse-vol risk parity.

Fixed 20% monthly: 41.3 / 2.08 / -12.6 (CAGR / daily Sharpe / daily max DD; halves to 2022 2.05, 2023+ 2.15). Sleeve momentum 43.6-44.6 / 2.07-2.11 / -12.7..-14.2; absolute momentum 44.3-44.9 / 2.06-2.10 / -12.7..-14.2; inverse vol 44.3-44.6 / 2.10 / -13.1..-13.5. Inverse vol puts on average 25-27% in the flagship (range 4-44% at 63 sessions), so the extra CAGR is mostly a larger average flagship share; the earlier fixed 70/30 daily mix already had Sharpe 2.11. No variant raises Sharpe beyond noise in both halves, and DD gets slightly worse. Keep the fixed 80/20 yearly-rebalanced recommendation.

## 2026-12-15 Weekly short-term reversal on large caps, refuted

Idea: Lehmann (1990) weekly reversal. Each Friday close buy the n worst prior-week returns among the 57 single stocks with cached option chains (survivor-biased list of today's large caps, ETFs dropped), equal weight, hold one week, 10 bp per side on turnover; winners as the mirror (`engine/experiments/weekly_reversal_large.py`, 2015+, 522 weeks).

Equal weight of all 57: 21.6 / 1.11 / -32.0 (CAGR / weekly Sharpe / weekly max DD). Losers 3/5/10: 21.1 / 0.70 / -52.0, 17.3 / 0.65 / -44.3, 15.3 / 0.64 / -39.5; excess vs equal weight +4.9, +0.2, -3.1 %/yr with |t| <= 0.7, and the 2021+ half is worse (Sharpe 0.50-0.52). Winners 3/5/10 have Sharpe 0.89-1.00 with excess t up to +1.7 (winners 3, driven by 2021+), still below equal weight on Sharpe. No reversal in large caps after costs, nothing near the wheel's 1.83. Refuted.

## 2026-12-15 Wheel + flagship 80/20 yearly rebalance: anchor month sensitivity, robust

Question: does the yearly-rebalanced 80/20 mix depend on which month the rebalance falls in (rebalance timing luck)? `engine/experiments/wheel_flag_anchor.py` rebalances at the end of each of the 12 months in turn; same daily frames as wheel_flag_rebal, 2020-03+.

Daily rebalance 41.9 / 2.12 / -12.3 (CAGR / daily Sharpe / daily max DD); wheel only 31.3 / 1.84 / -10.5. Yearly anchors from January to December: CAGR 42.6-44.9, Sharpe 2.10-2.14, DD -12.8..-13.6; every anchor has Sharpe >= 2.07 in both halves (to 2022, 2023+). The spread across anchors (0.04 Sharpe, 2.3 CAGR) is small next to the +0.27 Sharpe gain over the wheel alone, so the recommendation does not hinge on the rebalance month; any fixed month works (December fits a tax-year review).

## 2026-12-15 Wheel + flagship mix: flagship share grid, 20% is the Sharpe peak

`engine/experiments/wheel_flag_grid.py`: flagship share 10-40% in 5-point steps, yearly rebalance at December end, same daily frames as wheel_flag_rebal, 2020-03+. Wheel only 31.3 / 1.84 / -10.5 (CAGR / daily Sharpe / daily max DD). Flagship 10%: 37.4 / 2.07 / -11.4; 15%: 40.3 / 2.11 / -11.9; 20%: 43.2 / 2.13 / -12.8; 25%: 46.0 / 2.12 / -13.7; 30%: 48.7 / 2.09 / -14.6; 35%: 51.4 / 2.06 / -15.4; 40%: 54.0 / 2.03 / -16.2. Sharpe peaks at 20% and is flat from 15% to 25% in both halves; each extra 5 points of flagship adds about 2.7 CAGR and costs about 0.9 DD. With Sharpe first, 80/20 stays the recommendation; 75/25 is the higher-CAGR option at nearly the same Sharpe.

## 2026-12-15 Wheel + flagship 80/20: how much flagship edge decay it survives

`engine/experiments/wheel_flag_haircut.py` takes an annual drag d (d / 252 a session) off the flagship's daily returns and reruns the 80/20 mix (yearly December rebalance, daily frames as wheel_flag_rebal, 2020-03+). Wheel only 31.3 / 1.84 / -10.5 (CAGR / daily Sharpe / daily max DD); flagship alone over this window 82.6 / 1.69 / -28.3.

Drag 10%: flagship 65.3 / 1.45, mix 39.7 / 2.00 / -13.1. Drag 20%: flagship 49.6 / 1.20, mix 36.5 / 1.88 / -13.5. Drag 30%: flagship 35.4 / 0.96, mix 33.6 / 1.77 / -14.3. Drag 40%: flagship 22.6 / 0.71, mix 30.9 / 1.66. Drag 50%: flagship 11.0 / 0.47, mix 28.5 / 1.56. The mix keeps a higher Sharpe than the wheel alone as long as the flagship loses no more than about 20 points of annual return (flagship still near 50% CAGR, Sharpe 1.2), and a higher CAGR up to about 30 points; both halves agree. Live rule of thumb: if the live flagship sleeve runs below roughly 50% CAGR / Sharpe 1.2 over a meaningful sample, the 20% sleeve no longer earns its place on a Sharpe basis.

## 2026-12-15 Flagship sleeve hedged with short IWM: candidate, gain concentrated before 2023

Idea: the flagship's month return has beta 0.74 to IWM and 0.98 to SPY (correlation 0.47 to both, 2016-12+ since index bars start 2016-12-19). Short h x month exposure of the index next to the picks, 0.5%/yr short cost.

Flagship alone, monthly frame 2016-12+ (`engine/experiments/flagship_beta_hedge.py`): unhedged 72.5 / 1.92 / -18.6 (CAGR / monthly Sharpe / max DD). IWM h 0.25/0.5/0.75/1.0: 69.9 / 1.98 / -15.9, 67.1 / 2.00 / -14.0, 63.9 / 1.96 / -14.6, 60.5 / 1.87 / -16.7; h 0.5 is better in both halves (2.16 vs 2.07, 1.87 vs 1.82). SPY hedges lower Sharpe (1.73-1.92) and deepen DD: the picks are small caps, so IWM is the right hedge.

Inside the wheel mix, daily frames 2020-03+, yearly December rebalance (`engine/experiments/wheel_flag_hedge.py`): unhedged 80/20 43.2 / 2.13 / -12.8 (daily Sharpe / daily DD). IWM h 0.25: 42.6 / 2.19 / -11.9; h 0.5: 41.9 / 2.26 / -11.0; h 0.75: 41.0 / 2.32 / -10.1; h 1.0: 40.1 / 2.36 / -9.6. SPY h 1.0 reaches 2.30. The hedge lowers the sleeve's correlation with the long-QQQ wheel, so it helps the mix more than the sleeve alone (the sleeve alone at h 1.0 is only 1.71).

Share grid with the hedge (`engine/experiments/wheel_flag_hedge_grid.py`): 70/30 h 0.5: 46.8 / 2.26 / -11.9, beating the unhedged 80/20 on CAGR, Sharpe and DD at once; 60/40 h 0.5: 51.5 / 2.20 / -13.1; 70/30 h 1.0: 44.2 / 2.36 / -10.7; 60/40 h 1.0: 48.1 / 2.26 / -11.9; 50/50 h 1.0: 52.0 / 2.14 / -13.1. Caveat: by half the gain sits in 2020-2022 (70/30 h 0.5 Sharpe 2.39 vs 2.13 unhedged 80/20) and nearly vanishes in 2023+ (2.16 vs 2.15; 70/30 h 1.0 also 2.15), so the 2022 bear market (short IWM paid) does most of the work. The monthly 2016-2020 sample also improves, which supports a real diversification effect rather than one lucky year. Candidate, not adopted: worth considering as 70/30 with a 50% IWM hedge on the flagship sleeve (needs a short IWM or IWM puts in the margin account); needs the user's confirmation.

## 2026-12-15 IWM-hedged flagship sleeve: block bootstrap

`engine/experiments/wheel_flag_hedge_boot.py`: moving-block bootstrap (20-session blocks, 2000 draws, seed 0) of the daily Sharpe gain over the unhedged 80/20, daily rebalance, 2020-03+. 80/20 h 0.5: gain +0.14 (2023+ only +0.06), bootstrap median +0.12, 5th percentile +0.05, P(gain > 0) 0.998. 80/20 h 1.0: +0.27 (2023+ +0.09), median +0.22, 5th +0.06, P 0.990. 70/30 h 0.5: +0.18 (2023+ +0.05), median +0.16, 5th +0.02, P 0.969. 70/30 h 1.0: +0.32 (2023+ +0.06), median +0.26, 5th +0.03, P 0.965. With daily rebalance the 2023+ gain stays positive but small; with yearly rebalance it was a tie. Block resampling cannot remove the dependence on the 2022 bear market, so P is an upper bound on confidence. The safest form is 80/20 with h 0.5 (highest P, smallest change); 70/30 h 0.5 trades a little certainty for +3.6 CAGR. Still a candidate pending the user's confirmation.

## 2026-12-15 Flagship picks hedged with their own sector ETF, worse than IWM

`engine/experiments/flagship_sector_hedge.py`: each pick hedged with a short of its own sector ETF (the pick's etf field, 63 ETFs, all 608 picks since 2016-12 hedgeable), h x weight x exposure, 0.5%/yr short cost; monthly frame vs the IWM hedge. The sector hedge correlates more with the basket (0.58 vs 0.48) but scores lower at every h: h 0.25 67.5 / 1.95 / -16.7 vs IWM 69.9 / 1.98 / -15.9; h 0.5 62.3 / 1.95 / -15.2 vs 67.1 / 2.00 / -14.0; h 1.0 51.3 / 1.74 / -15.3 vs 60.5 / 1.87 / -16.7 (CAGR / monthly Sharpe / max DD; unhedged 72.5 / 1.92 / -18.6). The flagship picks one stock from each strong sector ETF, so shorting that ETF also shorts the sector momentum the strategy earns. IWM stays the better hedge.

## 2026-12-15 IWM hedge on the flagship sleeve only below the IWM 200/100-day SMA, refuted

`engine/experiments/wheel_flag_hedge_trend.py`: 80/20 mix (yearly December rebalance, daily frames 2020-03+), short IWM on the flagship sleeve only while IWM closed below its 200- or 100-session SMA the day before (on 36% / 40% of sessions) vs always. Always h 0.5: 41.9 / 2.26 / -11.0; always h 1.0: 40.1 / 2.36 / -9.6 (CAGR / daily Sharpe / daily DD). SMA200 h 0.5: 42.8 / 2.22 / -12.0; h 1.0: 42.0 / 2.31 / -11.5. SMA100 h 0.5: 42.6 / 2.21 / -11.8; h 1.0: 41.6 / 2.28 / -11.1. The gate recovers 1-2 points of CAGR but lowers Sharpe and deepens DD in both halves; the hedge works as a constant beta offset, not as a timing tool. Keep it unconditional if adopted.

## 2026-12-15 Flagship sleeve hedged with IWM puts instead of a short, no better

`engine/experiments/flagship_iwm_puts.py`: at each formation date buy the IWM put with the nearest expiration on or after the month end, strike nearest 1.00 or 0.95 x spot, at the ask; at month end take intrinsic if it expires that day, else the bid (cached EOD chain, 81 months 2020+, all priced). Mean put P&L -0.64%/month of notional ATM and -0.59% 5% OTM, vs -0.79% for a short IWM (IWM's mean month return). Monthly frame 2020+: unhedged 83.5 / 1.98 / -18.6 (CAGR / monthly Sharpe / max DD). h 0.5: short 76.7 / 2.08 / -14.0, ATM put 77.7 / 2.02 / -18.1, 5% OTM put 78.4 / 1.96 / -19.9. h 1.0: short 68.5 / 1.96 / -16.7, ATM put 71.5 / 1.99 / -19.2, OTM put 73.2 / 1.91 / -21.3. The flagship's drawdowns are not IWM crashes the puts would catch, so puts cost carry without cutting DD; the short is the better hedge where a hedge helps. In the 2023+ half even the short lowers the sleeve's own Sharpe (h 0.5 1.97 vs 2.08), in line with the earlier caveat that the hedge gain is a 2020-2022 effect.

## 2026-12-15 Rolling-beta IWM hedge on the flagship sleeve, no better than fixed

`engine/experiments/wheel_flag_hedge_beta.py`: hedge ratio = trailing 126- or 252-session beta of the flagship daily book to IWM (shifted a day, clipped 0..1.5, 0.74 before enough history) x scale 0.5 or 1.0, inside the 80/20 mix (yearly December rebalance, daily frames 2020-03+). The rolling beta averages 0.78 (126, range 0.32-1.23) and 0.79 (252, range 0.53-1.00). Fixed h 0.5: 41.9 / 2.26 / -11.0; fixed h 1.0: 40.1 / 2.36 / -9.6 (CAGR / daily Sharpe / daily DD). Beta 126 x0.5: 42.1 / 2.23 / -11.9; x1.0: 40.7 / 2.31 / -10.9. Beta 252 x0.5: 42.1 / 2.22 / -11.8; x1.0: 40.8 / 2.31 / -10.7. Estimating the beta adds noise and loses to a fixed ratio at about the same average hedge size. A fixed hedge ratio stays the form to use if the hedge is adopted.

## 2026-12-15 IWM-hedged 80/20 levered to the unhedged drawdown: +8.8 CAGR at equal DD

`engine/experiments/wheel_flag_hedge_lev.py`: the hedged 80/20 mix (short IWM h x exposure on the flagship sleeve, yearly December rebalance, daily frames 2020-03+) levered L x daily, 5%/yr on the borrowed L-1. Reference: unhedged 80/20 43.2 / 2.13 / -12.8 (CAGR / daily Sharpe / daily DD; 2023+ 38.6 / 2.15 / -12.8); wheel x1.2 36.9 / 1.79 / -12.8. h 0.5: x1.1 46.0 / 2.23 / -12.2, x1.2 50.1 / 2.21 / -13.4. h 1.0: x1.2 48.0 / 2.31 / -11.4, x1.3 52.0 / 2.29 / -12.4, x1.4 56.2 / 2.27 / -13.3. At matched DD (about -12.5) the h 1.0 x1.3 book adds +8.8 CAGR over the unhedged mix, and the 2023+ half still gains (43.6 / 2.14 / -12.4 vs 38.6 / 2.15 / -12.8), so the hedge's value survives the period where its Sharpe edge vanished: it buys DD room that leverage turns into CAGR. Practical cost: gross exposure grows (1.3 x 80% wheel puts + 1.3 x 20% picks + 26% short IWM); margin loan and IWM borrow at 5% and 0.5% are assumptions. Best candidate so far for highest CAGR at the current DD; needs the user's confirmation.

Margin-rate sensitivity for the h 1.0 x1.3 book (same script): 5% 52.0 / 2.29 / -12.4; 7% 51.1 / 2.26 / -12.4; 9% 50.2 / 2.22 / -12.5 (2023+ 43.6, 42.7, 41.9 CAGR vs the unhedged 80/20's 38.6). Each 2 points of margin rate costs about 0.9 CAGR; even at 9% the book keeps +7.0 CAGR at equal DD over the unhedged mix.

## 2026-12-15 Tail check of the levered IWM-hedged mix

`engine/experiments/wheel_flag_hedge_tail.py` (frames as wheel_flag_hedge_lev, 2020-03+): worst 1-, 5- and 21-session returns and worst calendar month. Wheel only: 1d -5.8% (2025-04-04), 5d -8.3%, 21d -7.1%, month -5.0%. Unhedged 80/20: -6.7%, -10.1%, -9.1%, -5.1%. Hedged h 1.0 x1.0: -5.8%, -7.8%, -7.6%, -4.4%. Hedged h 1.0 x1.3 (the CAGR candidate): -7.5%, -10.1%, -10.0% (2024-08-08), -5.8%. Hedged h 0.5 x1.2: -7.5%, -10.8%, -9.8%, -5.7%. The levered hedged book's tails match the unhedged 80/20 within about one point (worst day 0.8 points deeper), consistent with the equal max DD; the April 2025 tariff gap is the worst day for every book. These are backtest tails with the wheel's modelled option marks; a gap larger than April 2025 (the synthetic dot-com check gave the wheel -35..-60%) would scale roughly with the 1.3 leverage.

## 2026-12-15 Hedge instrument for the flagship sleeve: IWM vs IWC vs QQQ

`engine/experiments/wheel_flag_hedge_ix.py` (80/20 mix, yearly December rebalance, daily frames 2020-03+, 0.5%/yr short cost): unhedged 43.2 / 2.13 / -12.8 (CAGR / daily Sharpe / daily DD). IWM h 0.5 41.9 / 2.26 / -11.0, h 1.0 40.1 / 2.36 / -9.6. IWC (micro caps) h 0.5 41.5 / 2.25 / -10.9, h 1.0 39.4 / 2.34 / -9.9. QQQ h 0.5 40.5 / 2.23 / -11.1, h 1.0 37.8 / 2.33 / -9.5. IWM is best or tied on every measure; IWC adds nothing and is far less liquid to short; QQQ costs 1.4-2.3 more CAGR (it carries the same factor the wheel already holds). IWM stays the hedge.

## 2026-12-15 Flagship alone, IWM-hedged and levered to its own drawdown

`engine/experiments/flagship_hedge_lev.py`, monthly frame 2016-12+, short IWM h x exposure (0.5%/yr), then L x with 5%/yr on the borrowed L-1. Unhedged 72.5 / 1.92 / -18.6 (CAGR / monthly Sharpe / max DD; 2021+ 56.7 / 1.82). h 0.5: x1.0 67.1 / 2.00 / -14.0; x1.2 81.5 / 1.97 / -17.0; x1.3 89.0 / 1.96 / -18.5 (2021+ 69.5 / 1.83); x1.5 104.6 / 1.94 / -21.5. h 1.0: x1.0 60.5 / 1.87 / -16.7; x1.3 79.4 / 1.83 / -21.7. At equal monthly DD, h 0.5 x1.3 adds +16.5 CAGR (+12.8 in 2021+); a full hedge lowers the flagship's own Sharpe and does not pay. Caveat: the monthly frame hides intra-month drawdowns (daily flagship DD about -30.6%), so the levered book's real DD would be deeper by roughly the same 1.3 factor. For the flagship as a stand-alone account: half hedge plus 1.3x is a candidate; inside the wheel mix the full hedge at 1.3x remains the better form.

## 2026-12-15 Flagship alone, IWM-hedged and levered, daily frame

`engine/experiments/flagship_hedge_lev_daily.py` repeats the previous test on the daily flagship book (2020-03+, so intra-month drawdowns count). Unhedged 82.6 / 1.69 / -28.3 (CAGR / daily Sharpe / daily max DD; to 2022 93.8 / 1.72; 2023+ 75.3 / 1.68 / -26.5). Plain leverage x1.3: 108.8 / 1.66 / -35.7. h 0.5: x1.0 77.2 / 1.79 / -21.7; x1.3 102.2 / 1.76 / -27.9 (to 2022 131.6 / 2.00; 2023+ 83.9 / 1.57 / -27.9); x1.4 110.8 / 1.75 / -29.9. h 1.0: x1.0 69.3 / 1.71 / -23.0; x1.3 90.9 / 1.68 / -29.8 (2023+ 67.4 / 1.38). Over the full window the half hedge at 1.3x gives +19.6 CAGR at equal daily DD, which confirms the monthly result. But the whole Sharpe gain is 2020-2022: in 2023+ the hedged books have lower Sharpe than the unhedged flagship (h 0.5 1.57-1.61, h 1.0 1.37-1.41 vs 1.68), i.e. in the recent small-cap-lagging regime the IWM short has been a drag on risk-adjusted return, and the 2023+ CAGR gain of h 0.5 x1.3 (+8.6) comes with 1.4 points deeper DD. Verdict: the stand-alone flagship hedge is regime-dependent; not a clear improvement for live. Inside the 80/20 mix the hedge was a tie on Sharpe in 2023+ as well.

## 2026-12-15 Flagship intra-month stop-loss: no edge

`engine/experiments/flagship_month_stop.py`, daily flagship book 2020-03+. Within each holding month, once the month-to-date return (fixed stop) or the drawdown from the month's running high (trailing stop) reaches -s, the sleeve goes to cash from the next day until the next monthly rebalance (exit at the next close, no costs). No stop: 82.6 / 1.69 / -28.3 (CAGR / daily Sharpe / daily max DD; 2023+ 75.3 / 1.68). Fixed: 5% 55.1 / 1.49 / -30.0; 8% 70.0 / 1.65 / -24.7; 10% 73.6 / 1.70 / -24.6; 15% 67.1 / 1.58 / -31.0. Trailing: 5% 42.6 / 1.41 / -23.5; 8% 61.7 / 1.63 / -27.5; 10% 66.7 / 1.67 / -29.9; 15% 68.8 / 1.64 / -26.5. Every stop costs 9 to 40 points of CAGR; the best (fixed 10%) only ties on Sharpe (1.70 vs 1.69) and loses in 2023+ (1.60 vs 1.68). Losing flagship months recover within the month often enough that cutting them hurts. Refuted; keep holding picks to month end.

## 2026-12-15 Flagship intra-month take-profit: small-sample artefact

`engine/experiments/flagship_month_tp.py`, the mirror of the stop test: once the month-to-date gain reaches +t the sleeve goes to cash until the next rebalance. No rule 82.6 / 1.69 / -28.3. t 5% 53.1 / 1.63; 10% 65.1 / 1.67; 15% 78.0 / 1.81 / -28.3 (2023+ 75.9 / 1.88); 20% 84.2 / 1.81 (2023+ 82.6 / 1.93); 30% 89.5 / 1.85 (2023+ 90.6 / 2.01). The per-month list shows why: 30% fires in only 5 months, and its gain comes from two (2024-12, -11.7% after the hit; 2026-01, -13.7%), while 2020-04 lost +10.5% by exiting. At 15% (18 months) the return after the hit is 7 up and 11 down, but the mean is still about +1.3%, so the exit costs CAGR and only cuts variance; 2020 months were positive after the hit and later ones mostly small negatives. With 5 to 18 events and signs that change by period, this is noise, not a rule. Not adopted.

## 2026-12-15 80/20 wheel/flagship mix: drift-band rebalancing, a tie

`engine/experiments/wheel_flag_band.py` rebalances the 80/20 mix back to target only when the flagship weight drifts more than b points from 20%, instead of on a calendar (daily frame 2020-03+, CAGR / daily Sharpe / daily max DD). Yearly (current candidate) 43.2 / 2.13 / -12.8; monthly 41.3 / 2.08 / -12.6; never rebalanced 52.2 / 1.93 / -17.2 (the flagship grows to dominate). Band 3pt 41.7 / 2.11 / -12.4 (20 rebalances); 5pt 42.2 / 2.13 / -12.4 (10); 10pt 42.6 / 2.12 / -13.3 (4); 15pt 43.8 / 2.14 / -12.7 (3). All bands sit within 1.5 CAGR and 0.02 Sharpe of yearly; 2023+ the 5pt and 15pt bands are a bit better on Sharpe (2.23, 2.22 vs 2.15) but by noise-sized margins with 3 to 10 events. Verdict: tie. Yearly rebalancing stays, being simplest; a 15pt band is an acceptable equivalent that trades less.

## 2026-12-15 Flagship on/off by its own track record: no edge

`engine/experiments/flagship_self_momo.py` switches the flagship sleeve to cash for a month when its own monthly equity curve (exposure-scaled basket, history from 2016-08) is weak at the month start: trailing 3/6/12-month return <= 0, equity below its 10-month SMA, or last month negative. Daily frame 2020-03+, flagship alone and in the 80/20 yearly mix (CAGR / daily Sharpe / daily max DD). Always on: flagship 82.6 / 1.69 / -28.3, mix 43.2 / 2.13 / -12.8. Trail 3m: 73.3 / 1.61, mix 41.6 / 2.11. Trail 6m: 77.2 / 1.64 / -30.6, mix 42.3 / 2.11. Trail 12m: 77.4 / 1.68, mix 42.3 / 2.14. Equity > 10m SMA: 80.3 / 1.70 / -30.6, mix 42.8 / 2.15. Last month > 0: 56.0 / 1.63, mix 37.0 / 2.13 (2023+ mix 2.28 / -7.5 but the 2020-2022 half drops to 2.03, sign flips across halves). No filter beats always-on in CAGR, and Sharpe moves stay within ±0.02 except where the halves disagree. The flagship has no exploitable strategy-level momentum. Refuted.

## 2026-12-15 Flagship pick concentration: the given weights are right

`engine/experiments/flagship_concentration.py` re-weights the flagship picks inside each month (monthly frame, 122 months from 2016-08, about 5.1 picks per month; given weights reproduce the official basket exactly). CAGR / monthly Sharpe / max DD, all | to 2020 | 2021+. Given weights 73.5 / 1.92 / -18.6 (2021+ 61.0 / 1.82). Equal weight 66.9 / 1.78 / -20.8. Cap each pick at 15% of the basket 67.0 / 1.80 / -19.7. Top 3 by weight 69.1 / 1.71 / -28.4. Top 5 by weight 78.0 / 1.94 / -22.4 (2021+ 67.7 / 1.84; it only drops the sixth-plus picks in larger months, so it adds concentration and 3.8 points of DD for a 0.02 Sharpe tie). Drop the top-weight pick 56.2 / 1.48 / -32.9. The engine's weights carry information: flattening them or removing the top pick hurts clearly, and concentrating further adds drawdown rather than Sharpe. Keep the given weights.

## 2026-12-15 Flagship month-of-year seasonality: none

`engine/experiments/flagship_month_of_year.py` groups the 122 monthly flagship returns (exposure-scaled) by holding month. Every calendar month has positive mean excess over SPY, +2.5% (November) to +6.0% (May), t 1.1 to 2.3 with 9 to 11 observations each, so there is no weak month to skip. The month means of the first half (to 2021-06) and second half correlate -0.36, i.e. the ranking reverses. Skipping the first half's two worst months (August, March) in the second half: 45.7 / 1.45 / -22.6 vs always 58.7 / 1.73 / -17.9. Refuted, consistent with the earlier market seasonality result.

## 2026-12-15 Flagship per-pick stop-loss: no edge

`engine/experiments/flagship_pick_stop.py` uses each pick's monthly maximum adverse excursion (`mae`, present on all 625 picks; median -4.7%, 10th percentile -17.5%): if a pick's MAE reaches -X it books -X (optionally minus 2% slippage), else its month return. This is optimistic (no gaps through the stop). CAGR / monthly Sharpe / max DD, all | to 2020 | 2021+. No stop 73.5 / 1.92 / -18.6. X 8%: 69.5 / 1.86 / -16.9 (33% of picks stopped), with 2% slip 58.0 / 1.58. X 10%: 67.4 / 1.80 / -22.5. X 15%: 66.2 / 1.74 / -20.7. X 20%: 71.6 / 1.87 / -20.7 (2021+ 62.8 / 1.87 vs 61.0 / 1.82, 6% hit), with slip 69.7 / 1.82. X 25%: 71.2 / 1.84 / -18.6. Every stop lowers full-sample CAGR and Sharpe even with perfect fills; the only 2021+ uptick (20% stop, +0.05 Sharpe) vanishes with slippage. Flagship picks that dip mid-month recover too often. Refuted, consistent with the sleeve-level stop.

## 2026-12-15 Flagship per-pick dip add: no edge

`engine/experiments/flagship_pick_add.py`, the mirror of the per-pick stop: when a pick's MAE reaches -X mid-month, double the position at exactly -X (on 5%/yr margin; optional 2% slippage), the add earning (1+ret)/(1-X)-1 to month end. This assumes the pick is bought at its -X touch, which is optimistic. No add 73.5 / 1.92 / -18.6 (2021+ 61.0 / 1.82). X 8%: 73.2 / 1.71 / -29.8. X 10%: 76.3 / 1.79 / -26.5. X 15%: 79.1 / 1.86 / -23.4. X 20%: 74.9 / 1.91 / -19.4. X 25%: 75.8 / 1.95 / -18.6 (4% of picks; with slip 74.7 / 1.93). Gains come only from the 2020 half (to 2020 Sharpe 2.14-2.17 vs 2.04); 2021+ every add lowers Sharpe (1.49-1.78 vs 1.82). The 25% add is a +0.01 to +0.03 Sharpe tie on 25 events driven by 2020. Refuted: dips neither persist (stop fails) nor reliably revert (add fails) after 2020.

## 2026-12-15 Flagship exposure scaling: current 0.5/1.0 is the best of the simple forms

`engine/experiments/flagship_exposure_check.py`. The flagship's exposure is 0.5 in 17 of 122 months and 1.0 otherwise; the basket averages +3.08%/month in half-exposure months vs +5.64% in full ones, so the switch does pick weaker months (but they are still positive). CAGR / monthly Sharpe / max DD, all | to 2020 | 2021+, cash at 0%. Given exposure 73.5 / 1.92 / -18.6 (2021+ 61.0 / 1.82). Always 1.0: 76.7 / 1.87 / -21.0 (2021+ 63.0 / 1.74). Exposure squared (0.25 in weak months): 71.6 / 1.90 / -17.5. Binary, cash in weak months: 69.5 / 1.86 / -16.3. Removing the switch gives +3.2 CAGR for -0.05 Sharpe and 2.4 points deeper DD; going further to cash costs both. The existing half-exposure rule is the Sharpe optimum among these; keep it.

## 2026-12-15 Flagship freed half in weak months: SPY vs T-bill, a wash

`engine/experiments/flagship_exposure_spy.py`. In the 17 half-exposure months SPY averaged +0.72% (up 59% of months). Putting the freed half in SPY: 74.2 / 1.91 / -15.7 vs cash 73.5 / 1.92 / -18.6 (DD shallower by luck of timing, Sharpe -0.01); in a 4% T-bill 74.0 / 1.93 / -18.5. Differences are within noise; in live the idle half simply sits in the account's cash/SGOV. Nothing to change.

## 2026-12-15 Flagship sector attribution: no stable bad sector

`engine/experiments/flagship_sector_attr.py` averages each pick's excess over SPY by its sector ETF in the first half (to 2021-06) and second half. Sector means correlate only +0.26 across halves, and many second-half sectors (HYDR, PSIL, MSOS, TINY, UFO ...) never appeared in the first half. Dropping the first half's worst sectors (with at least 5 picks) in the second half: all sectors 60.5 / 1.76 / -17.9; drop XLU 55.7 / 1.66 / -17.9; drop XLU, SLX, LIT 53.0 / 1.55 / -15.8. Sector exclusions lose out of sample; the engine's sector rotation should stay unconstrained.

## 2026-12-15 Flagship pick count: few-pick months are the strongest, weak lead

`engine/experiments/flagship_pick_count.py` buckets months by number of picks. Months with 3 or fewer picks have the highest mean return in both halves: first half 7.69% (excess over SPY 6.06%, n 20), second half (2021-07+) 8.46% (excess 7.25%, n 17), against 0.9-6.4% for other buckets; the 8+ bucket is also strong in the second half (6.43%) so the relation is not monotonic (correlation of pick count with excess -0.13 and -0.11). Out of sample 2021-07+ (CAGR / monthly Sharpe / max DD, 5%/yr margin on leverage): as is 60.5 / 1.76 / -17.9; half exposure when 3 or fewer picks 42.4 / 1.59; half when 7+ picks 48.3 / 1.62; 1.3x when 3 or fewer picks 71.2 / 1.76 / -18.7; 1.5x 78.4 / 1.75 / -19.2; uniform 1.1x (similar average leverage to 1.3x-on-few, about 1.08) 66.7 / 1.75 / -19.7. Levering the few-pick months beats uniform leverage by about 4.5 CAGR with less DD, but Sharpe does not improve and the evidence is 17-20 months per half. Lead only, not adopted; recheck as more months accrue.

## 2026-12-15 Flagship after SPY down months: sign flips, no edge

`engine/experiments/flagship_prior_spy.py` splits flagship months by the prior month's SPY return tercile. First half (to 2021-06): after the weakest SPY months the flagship averaged 8.56% (n 15) vs 4.7-5.4% otherwise; second half: 3.55% (n 26) vs 4.7-5.3%, i.e. reversed. Correlation of prior SPY with flagship return -0.15 then +0.20. Prior-month flagship autocorrelation +0.19 / +0.13 (already tested as self-momentum, no usable edge). Out of sample 2021-07+ with first-half terciles: 1.3x after a weak SPY month 66.2 / 1.66 / -18.2, 0.7x 53.5 / 1.81 / -17.8, vs as is 60.5 / 1.76 / -17.9. The de-risking variant's +0.05 Sharpe is the reversed relation, not a stable rule. Refuted.

## 2026-12-15 Pick-count leverage in the daily 80/20 mix: just leverage

`engine/experiments/wheel_flag_pickcount.py` applies the pick-count lead on the daily frame (2020-03+; 26% of days are in months with 3 or fewer picks). Flagship alone: as is 82.6 / 1.69 / -28.3; 1.3x when 3 or fewer picks 95.1 / 1.69 / -30.7 (2023+ 87.0 / 1.65 vs 75.3 / 1.68). 80/20 yearly mix: as is 43.2 / 2.13 / -12.8; flagship 1.3x when 3 or fewer picks 46.3 / 2.13 / -13.8 (2023+ Sharpe 2.12 vs 2.15); uniform 1.1x flagship 45.4 / 2.12 / -13.5. On daily data the conditional rule is indistinguishable from plain leverage: Sharpe unchanged, small CAGR gain bought with DD. The monthly lead does not survive; closed.

## 2026-12-15 IWM hedge only in the flagship's weak (half-exposure) months: no

`engine/experiments/flagship_hedge_regime.py`, monthly 2016-12+ (118 months, 16 at half exposure; IWM averaged +0.68%/month in those vs +0.73% otherwise, so the exposure switch does not flag weak small-cap months). No hedge 72.5 / 1.92 / -18.6. h 0.5: always 67.1 / 2.00 / -14.0; only half-exposure months 72.1 / 1.92 / -19.5; only full-exposure months 67.4 / 1.99 / -13.0. h 1.0: always 60.5 / 1.87 / -16.7; only half-exposure 71.7 / 1.92 / -20.4; only full-exposure 61.2 / 1.87 / -16.7. Hedging only in weak months does nothing (and deepens DD); the hedge's benefit comes from the full-exposure months, so a regime-conditional hedge adds nothing over always-on.

## 2026-12-15 Gold as a third sleeve next to wheel + flagship: tie

`engine/experiments/wheel_flag_gold.py`, daily 2020-03+, yearly rebalance (CAGR / daily Sharpe / daily max DD). 80/20 wheel/flagship 43.2 / 2.13 / -12.8 (2023+ 38.6 / 2.15). 70/20/10 with GLD 41.5 / 2.14 / -11.8 (2023+ 37.9 / 2.19); 65/20/15 40.6 / 2.14 / -11.4; 75/15/10 38.6 / 2.14 / -11.2; 90/0/10 29.7 / 1.89 / -9.6. Once the flagship is in the mix, gold adds +0.01 Sharpe for -1.7 CAGR; the 2023+ gain (+0.04) coincides with the gold boom that already flattered the wheel+GLD test. Diversification from gold is largely redundant with the flagship's. Not adopted.

## 2026-12-15 Flagship as a margin overlay on a full wheel: worse than levering the 80/20

`engine/experiments/wheel_flag_overlay.py` keeps 100% in the wheel and adds b of flagship on 5%/yr margin (yearly reset), against levering the 80/20 mix uniformly. 80/20 43.2 / 2.13 / -12.8; x1.1 47.4 / 2.10 / -14.2; x1.2 51.8 / 2.08 / -15.5; x1.3 56.2 / 2.06 / -16.9. Overlay: +10 39.8 / 2.02 / -12.5; +20 47.8 / 2.06 / -14.6; +25 51.7 / 2.05 / -15.9; +30 55.5 / 2.03 / -17.1. At matched DD the overlay trails uniform leverage by about 0.5 CAGR and 0.03 Sharpe (e.g. +25 vs x1.2: 51.7 / 2.05 / -15.9 vs 51.8 / 2.08 / -15.5), because the overlay is wheel-heavy (100/25 = 80/20 levered but with less rebalancing benefit and margin on a higher base). If leverage is wanted, lever the 80/20 mix (or the IWM-hedged version, 52.0 / 2.29 / -12.4 at 1.3x), not a flagship overlay.

## 2026-12-15 Drawdown de-levering of the hedged 80/20 mix: no edge

`engine/experiments/wheel_flag_ddlev.py`, IWM h 1.0 hedged 80/20 mix, daily 2020-03+: leverage hi normally, 1.0 while the levered book is more than th below its peak (decided at the close for the next day, 5%/yr margin). Constant: x1.0 40.1 / 2.36 / -9.6; x1.3 52.0 / 2.29 / -12.4; x1.4 56.2 / 2.27 / -13.3. Rules: x1.3 / 3% 46.0 / 2.30 / -10.8; x1.4 / 3% 47.3 / 2.26 / -11.0; x1.3 / 5% 47.8 / 2.28 / -12.6; x1.4 / 5% 50.6 / 2.27 / -11.9; x1.3 / 8% 50.4 / 2.28 / -11.8; x1.4 / 8% 53.5 / 2.26 / -12.7. All rules sit on or below the constant-leverage line (e.g. x1.4 / 8% vs constant x1.3: +1.5 CAGR for -0.3 DD and -0.03 Sharpe; x1.3 / 3% at -10.8 DD gives 46.0 where constant ~x1.15 would give about the same). Same conclusion as the earlier margin-timing work: constant leverage is as good as any drawdown rule.

## 2026-12-15 Flagship hedge instrument round 2: IJH, RSP, IWO vs IWM

`engine/experiments/wheel_flag_hedge_ix2.py` (same frame as wheel_flag_hedge_ix, daily 2020-03+, 80/20 yearly, short h x exposure of the index on the flagship sleeve, 0.5%/yr borrow). IWM h 1.0 40.1 / 2.36 / -9.6 (2023+ 34.0 / 2.23). IJH (mid caps) h 1.0 40.1 / 2.34 / -10.0. RSP (equal-weight S&P) h 1.0 40.1 / 2.28 / -11.0. IWO (Russell 2000 growth) h 1.0 40.0 / 2.42 / -9.2 (to 2022 2.62, 2023+ 33.6 / 2.26); h 0.5 41.8 / 2.28 / -10.8. IWO edges IWM by +0.06 Sharpe and 0.4 points of DD at the same CAGR, mostly in 2020-2022 (+0.08), +0.03 in 2023+. The flagship's small-cap growth tilt makes the growth index a slightly closer hedge, but the margin is small and IWM is far more liquid with cheaper, more reliable borrow. IWM stays the reference; IWO is an acceptable alternative if the hedge is ever implemented.

## 2026-12-15 Flagship hedge instrument round 3: ARKK and XBI

`engine/experiments/wheel_flag_hedge_ix3.py`, same frame. IWM h 1.0 40.1 / 2.36 / -9.6 (2023+ 34.0 / 2.23). ARKK h 1.0 39.6 / 2.43 / -7.9, but to 2022 55.7 / 2.80 and 2023+ only 29.3 / 2.13 (below unhedged 2.15); h 0.5 41.3 / 2.37 / -10.0, 2023+ 2.21. XBI h 1.0 38.1 / 2.19 / -10.5 (2023+ 1.97); h 0.5 40.8 / 2.20. ARKK's headline lead is the 2021-2022 ARKK collapse (a one-off short windfall); in 2023+ it is worse than IWM and costs 4.7 CAGR. XBI is worse throughout. IWM stays.

## Flagship hedged with short IWM calls (2026-12-15)

`engine/experiments/flagship_iwm_calls.py`. Instead of shorting IWM against the flagship sleeve, sell an IWM call at each formation date (nearest expiration on or after the month end, strike nearest m x spot, filled at the bid), and at month end pay intrinsic if it expires that day, else buy it back at the ask. Notional h x exposure. Monthly frame 2020+ (81 months, cached IWM chains start 2020), results as CAGR / monthly Sharpe / monthly max DD for 2020+ | to 2022 | 2023+.

- No hedge: 83.5 / 1.98 / -18.6 | 97.7 / 1.91 / -18.6 | 81.4 / 2.08 / -12.2.
- Short IWM h 0.5: 76.7 / 2.08 / -14.0 | 96.6 / 2.21 | 69.8 / 1.97. Short IWM h 1.0: 68.5 / 1.96 / -16.7 | 92.9 / 2.32 | 57.8 / 1.68.
- Short ATM call h 0.5: 83.6 / 2.09 / -14.4 | 103.1 / 2.12 | 77.4 / 2.08 / -11.2. Short ATM call h 1.0: 83.2 / 2.14 / -14.1 | 108.0 / 2.31 | 72.9 / 2.00 / -14.1.
- 5% OTM calls are weaker (h 0.5: 2.00; h 1.0: 2.00).
- Mean P&L of the short call is -0.09%/month of notional (ATM) vs -0.79% for the short IWM, so the call keeps CAGR at the unhedged level while cutting the monthly DD from -18.6% to about -14%.

Verdict: a modest lead on this monthly frame. The ATM call hedge beats the short IWM on full-period Sharpe and CAGR, but since 2023 the h 1.0 version is below no hedge (2.00 vs 2.08) and h 0.5 only ties it, so the gain again comes from 2020-22. The call only offsets the premium in a crash, so it is closer to a cheap partial hedge than a real one. Not tested in the daily 80/20 mix (it would need daily option marks), not adopted.

## Flagship hedged with an IWM collar (2026-12-15)

`engine/experiments/flagship_iwm_collar.py`. Same monthly 2020+ frame as the short-call hedge, but the short ATM IWM call (at the bid) is paired with a long IWM put at 0.95 or 0.90 x spot (at the ask), same expiration rule, closed at month end at intrinsic or the far side of the quote. Mean leg P&L per month of notional: short ATM call -0.09%, put 0.95 -0.59%, put 0.90 -0.43%.

- No hedge: 83.5 / 1.98 / -18.6; since 2023 Sharpe 2.08.
- Short ATM call h 0.5: 83.6 / 2.09 / -14.4 (2023+ 2.08); h 1.0: 83.2 / 2.14 / -14.1 (2023+ 2.00).
- Collar 0.95 h 0.5: 78.4 / 2.06 / -15.4 (2023+ 1.98); collar 0.90 h 0.5: 79.9 / 2.06 / -15.5 (2023+ 2.03).
- Collar 0.95 h 1.0: 72.4 / 2.01 / -15.0 (2023+ 1.77); collar 0.90 h 1.0: 75.7 / 2.04 / -14.4 (2023+ 1.89).

Verdict: no edge. The bought put costs 0.4-0.6% a month and does not lower the drawdown beyond what the short call alone already does, so every collar is below the short call on CAGR, Sharpe and DD. Closed.

## Flagship hedged with short QQQ calls (2026-12-15)

`engine/experiments/flagship_qqq_calls.py`, the short-call hedge with QQQ in place of IWM (same monthly 2020+ frame, sell at the bid, close at intrinsic or the ask). Mean short-call P&L per month of notional: ATM -0.58%, 5% OTM -0.31% (short QQQ -1.47%), so QQQ calls cost far more than IWM calls (-0.09%).

- No hedge: 83.5 / 1.98 / -18.6 (2023+ Sharpe 2.08).
- Short QQQ h 0.5: 70.6 / 1.98 / -21.7; h 1.0: 57.2 / 1.78 / -27.1.
- Short ATM QQQ call h 0.5: 78.9 / 2.04 / -20.6 (2023+ 2.04); h 1.0: 73.7 / 2.03 / -23.3 (2023+ 1.92).
- Short 5% OTM QQQ call h 0.5: 81.3 / 2.01 / -18.7; h 1.0: 78.9 / 2.01 / -18.8.

Verdict: no edge. QQQ is a worse hedge than IWM for the flagship (the drawdown gets deeper, not shallower), and every QQQ call variant is below the IWM ATM call hedge (2.14 / -14.1). Closed.

## Short IWM call hedge in the daily 80/20 mix (2026-12-15)

`engine/experiments/wheel_flag_callhedge.py`. The ATM short IWM call hedge from flagship_iwm_calls (monthly P&L) put into the daily 80/20 wheel/flagship mix, yearly December rebalance, levered x1.0 and x1.3 at 5%/yr. Shortcut: there are no daily option marks, so each month's call P&L is booked on the month's last session; the hedge leg's intra-month moves are not seen. Results are CAGR / daily Sharpe / daily max DD for 2020-03+ | to 2022 | 2023+.

- 80/20 unhedged: 43.2 / 2.13 / -12.8 | 50.0 / 2.13 | 38.6 / 2.15.
- Short IWM h 1.0 x1.0: 40.1 / 2.36 / -9.6 (2023+ 2.23); x1.3: 52.0 / 2.29 / -12.4 (2023+ 2.14).
- ATM call h 1.0 x1.0: 42.2 / 2.06 / -11.7 (2023+ 2.07); x1.3: 54.7 / 2.00 / -15.4.
- ATM call h 0.5 x1.0: 42.7 / 2.10 / -12.3; x1.3: 55.5 / 2.04 / -16.1. Short IWM h 0.5 x1.0: 41.9 / 2.26 / -11.0.

Verdict: no edge in the daily mix. The call hedge's monthly Sharpe gain does not carry over: on daily returns it is below even the unhedged 80/20 (2.06-2.10 vs 2.13), while the short IWM h 1.0 stays best (2.36). The month-end booking adds lumpiness that may cost some of the daily Sharpe, but the drawdown is also deeper than the short IWM at every leverage. Short IWM h 1.0 stays the hedge candidate; call hedge closed.

## Beta-sized IWM hedge in the daily 80/20 mix (2026-12-15)

`engine/experiments/wheel_flag_betahedge.py`. Instead of a fixed short IWM h 1.0 on the flagship sleeve, size the short by the sleeve's rolling beta to IWM (60 or 120 sessions, known at the prior close, clipped 0..2). The beta averages 0.78 (60d) and 0.80 (120d), lower since 2023 (0.73-0.74) than in 2020-22 (0.86-0.88). Results are CAGR / daily Sharpe / daily max DD for 2020-03+ | to 2022 | 2023+.

- 80/20 unhedged: 43.2 / 2.13 / -12.8.
- Fixed h 1.0 x1.0: 40.1 / 2.36 / -9.6 (2023+ 2.23); x1.3: 52.0 / 2.29 / -12.4.
- Beta 60d x1.0: 40.9 / 2.35 / -11.1 (2023+ 2.21); x1.3: 53.2 / 2.27 / -14.6.
- Beta 120d x1.0: 40.5 / 2.33 / -10.9 (2023+ 2.17); x1.3: 52.6 / 2.26 / -14.4.

Verdict: no edge. The beta-sized hedge is just a smaller hedge on average; Sharpe ties or trails the fixed h 1.0 and the drawdown is 1.3-2.2 points deeper. Fixed h 1.0 stays.

## Hedged mix: flagship share vs leverage (2026-12-15)

`engine/experiments/wheel_flag_hedge_share.py`. With the flagship sleeve hedged by short IWM h 1.0, sweep the flagship share from 10% to 50% unlevered (yearly December rebalance) and compare with the hedged 80/20 levered x1.3 at 5%/yr. Results are CAGR / daily Sharpe / daily max DD for 2020-03+ | to 2022 | 2023+.

- 80/20 unhedged: 43.2 / 2.13 / -12.8 | 50.0 / 2.13 | 38.6 / 2.15.
- Hedged 90/10: 35.8 / 2.19 / -9.5 (2023+ 2.15).
- Hedged 80/20: 40.1 / 2.36 / -9.6 (2023+ 2.23).
- Hedged 70/30: 44.2 / 2.36 / -10.7 | 55.7 / 2.62 | 36.6 / 2.15.
- Hedged 60/40: 48.1 / 2.26 / -11.9 (2023+ 2.01).
- Hedged 50/50: 52.0 / 2.14 / -13.1 | 67.9 / 2.49 | 41.7 / 1.87.
- Hedged 80/20 x1.3: 52.0 / 2.29 / -12.4 | 64.9 / 2.47 | 43.6 / 2.14.

Verdict: leverage beats a bigger flagship share. 50/50 gets the same CAGR as the hedged 80/20 x1.3 (52.0) with lower Sharpe (2.14 vs 2.29), a deeper drawdown and a much weaker 2023+ (1.87 vs 2.14). 70/30 ties 80/20 on full-period Sharpe only through 2020-22 and is worse since 2023. Hedged 80/20 (x1.0 or x1.3) stays the candidate.

## Hedged 80/20 rebalance frequency (2026-12-15)

`engine/experiments/wheel_flag_hedge_rebal.py`. The hedged 80/20 (flagship short IWM h 1.0) rebalanced monthly, quarterly, yearly (December) or never, x1.0 and x1.3 at 5%/yr. Results are CAGR / daily Sharpe / daily max DD for 2020-03+ | to 2022 | 2023+.

- Monthly x1.0: 39.1 / 2.34 / -9.7; x1.3: 50.7 / 2.26 / -12.6.
- Quarterly x1.0: 39.0 / 2.32 / -9.7; x1.3: 50.5 / 2.24 / -12.6.
- Yearly x1.0: 40.1 / 2.36 / -9.6; x1.3: 52.0 / 2.29 / -12.4.
- Never x1.0: 45.1 / 2.13 / -13.9 (2023+ 1.87); x1.3: 58.8 / 2.07 / -17.9.

Verdict: yearly stays. More frequent rebalancing costs about 1 point of CAGR and a little Sharpe (it trims the faster-growing flagship sleeve), and never rebalancing lets the flagship drift to a much larger share, which lowers Sharpe and deepens the drawdown. Same conclusion as the earlier unhedged band test.

## Hedged 80/20 yearly rebalance month (2026-12-15)

`engine/experiments/wheel_flag_hedge_rebalmo.py`. Robustness check of the December yearly rebalance: the hedged 80/20 (flagship short IWM h 1.0) rebalanced yearly at the end of March, June, September or December, x1.0 and x1.3 at 5%/yr. Results are CAGR / daily Sharpe / daily max DD, 2020-03+.

- March x1.0: 40.1 / 2.33 / -9.8; x1.3: 52.1 / 2.26 / -12.6.
- June x1.0: 39.7 / 2.33 / -9.7; x1.3: 51.5 / 2.26 / -12.6.
- September x1.0: 40.1 / 2.36 / -9.4; x1.3: 52.1 / 2.28 / -12.1.
- December x1.0: 40.1 / 2.36 / -9.6; x1.3: 52.0 / 2.29 / -12.4.

Verdict: robust. Every anniversary month lands within 0.03 Sharpe and 0.6 points of CAGR, so the December choice is not a fitted artefact. December stays (simplest operationally, year-end).

## Hedged 80/20: hedge size and IWM short cost (2026-12-15)

`engine/experiments/wheel_flag_hedge_cost.py`. Hedged 80/20 unlevered, yearly December rebalance, short IWM h 1.0 / 1.25 / 1.5 on the flagship sleeve, with the short's borrow plus financing cost at 0.5%, 2% or 5% a year. Results are CAGR / daily Sharpe / daily max DD for 2020-03+ | to 2022 | 2023+.

- 80/20 unhedged: 43.2 / 2.13 / -12.8 (2023+ 2.15).
- h 1.0: cost 0.5% 40.1 / 2.36 / -9.6; 2% 39.6 / 2.34; 5% 38.7 / 2.30 (2023+ 2.23 / 2.21 / 2.17).
- h 1.25: cost 0.5% 39.1 / 2.40 / -9.9; 2% 38.5 / 2.37; 5% 37.4 / 2.32 (2023+ 2.22 / 2.20 / 2.15).
- h 1.5: cost 0.5% 38.0 / 2.41 / -10.3; 2% 37.3 / 2.38; 5% 36.0 / 2.32 (2023+ 2.21 / 2.18 / 2.12).

Verdict: the hedge survives realistic costs. Even at 5% a year the h 1.0 hedge keeps Sharpe 2.30 vs 2.13 unhedged and 2023+ 2.17 vs 2.15; each 1.5 points of cost takes about 0.3 points of CAGR. Larger hedges add full-period Sharpe only through 2020-22 (h 1.5 to 2022: 2.67) while the drawdown and 2023+ Sharpe get slightly worse, so h 1.0 stays.

## Hedged 80/20 with each pick's sector ETF short (2026-12-15)

`engine/experiments/wheel_flag_hedge_sector.py`. Instead of short IWM h 1.0, each flagship pick is hedged by shorting its own sector ETF (the pick's etf field: USO, XBI, SLV, TAN, URA, JETS, COPX, XLE, ...) at its weight x exposure, 0.5%/yr cost; also a 50/50 blend of IWM and sector hedges. Yearly December rebalance, x1.0 / x1.3 at 5%/yr. Every pick had ETF bars. The sector hedge correlates 0.63 with the IWM hedge.

Two bugs fixed before the result: the first run read pick weights as fractions, but in flagship_history.json they are raw units summing to 1-15 per month, which made the hedge 5-15x too large (DD -62%); weights are now divided by the month's sum. ETF daily moves beyond +/-50% are treated as bar errors and set to 0 (TINY +29x on 2021-10-27, PSIL +99%, MSOS +54%).

Results are CAGR / daily Sharpe / daily max DD for 2020-03+ | to 2022 | 2023+:
- 80/20 unhedged: 43.2 / 2.13 / -12.8 | 50.0 / 2.13 | 38.6 / 2.15.
- IWM h 1.0 x1.0: 40.1 / 2.36 / -9.6 (2023+ 2.23); x1.3: 52.0 / 2.29 / -12.4.
- Sector ETF x1.0: 36.8 / 2.20 / -10.1 (2023+ 2.21); x1.3: 47.5 / 2.12 / -13.4.
- 50/50 IWM+sector x1.0: 38.5 / 2.32 / -9.6 (2023+ 2.26); x1.3: 49.9 / 2.24 / -12.8.

Verdict: no edge. The sector hedge takes out part of the flagship's own theme premium (the picks are chosen for their sector strength), so it costs 3.3 points of CAGR for less Sharpe than IWM. The blend only ties IWM since 2023 (2.26 vs 2.23) and loses on the full period. IWM h 1.0 stays.

## Audit: raw pick weights in older flagship scripts (2026-12-15)

After the sector-hedge run showed that pick weights in flagship_history.json are raw units (summing to 1-15 a month), every flagship_*.py and wheel_flag_*.py that reads "weight" was checked for normalisation. All of them divide by the month's sum: the daily-path scripts via `q.w / q.groupby("date").w.transform("sum")`, flagship_concentration via `w / w.sum()`. The only script without it, flagship_news_tilt.py, stores the weight but never uses it (its tests use the equal-weight basket). No earlier result is affected.

The same check on fip_veto.py, late_filing.py, reverse_split_veto.py and insider_sell_veto.py (other readers of flagship_history.json): all normalise by the month's weight sum. Audit clean.

## Hedged 80/20: lever the wheel only vs the whole book (2026-12-15)

`engine/experiments/wheel_flag_wheellev.py`. Hedged 80/20 (flagship short IWM h 1.0, yearly December rebalance) with leverage applied only to the wheel sleeve (wheel x L, 5%/yr on the borrowed part, flagship unlevered) vs levering the whole book x1.3. Results are CAGR / daily Sharpe / daily max DD for 2020-03+ | to 2022 | 2023+.

- Hedged 80/20 x1.0: 40.1 / 2.36 / -9.6 (2023+ 2.23).
- Whole book x1.3: 52.0 / 2.29 / -12.4 (2023+ 2.14).
- Wheel x1.3: 46.7 / 2.24 / -11.5; x1.4: 49.0 / 2.21 / -12.3; x1.5: 51.3 / 2.17 / -13.2 (2023+ 2.09); x1.6: 53.6 / 2.14 / -14.2.

Verdict: no edge. At equal CAGR (about 52) the whole-book lever has higher Sharpe (2.29 vs about 2.16) and a smaller drawdown (-12.4 vs about -13.5), because the hedged flagship sleeve has the better risk-adjusted return and deserves its share of the leverage. Whole-book leverage stays.

## Hedged 80/20: lever the flagship sleeve only (2026-12-15)

`engine/experiments/wheel_flag_flaglev.py`. The reverse of the wheel-only test: leverage only the hedged flagship sleeve (x L, 5%/yr on the borrowed part), wheel unlevered, 80/20 yearly December rebalance. Results are CAGR / daily Sharpe / daily max DD for 2020-03+ | to 2022 | 2023+.

- Hedged 80/20 x1.0: 40.1 / 2.36 / -9.6 (2023+ 2.23).
- Whole book x1.3: 52.0 / 2.29 / -12.4 | 64.9 / 2.47 | 43.6 / 2.14.
- Flagship x1.5: 49.4 / 2.29 / -11.3 | 64.4 / 2.56 | 39.7 / 2.08.
- Flagship x2.0: 60.2 / 2.13 / -14.0 (2023+ 1.87); x2.5: 71.7 / 1.97 / -17.6 (2023+ 1.69); x3.0: 83.4 / 1.83 / -22.7 (2023+ 1.53).

Verdict: no edge. Flagship x1.5 sits on the same full-period Sharpe as whole-book x1.3 (2.29) with 2.6 less CAGR and a 1.1-point smaller drawdown, but it is weaker since 2023 (2.08 vs 2.14); higher flagship leverage drops Sharpe fast. Whole-book leverage stays.

## Bootstrap of the hedged 80/20 Sharpe gain (2026-12-15)

`engine/experiments/wheel_flag_hedge_boot.py`. Daily returns 2020-03+ of the wheel, the unhedged 80/20, the hedged 80/20 (short IWM h 1.0) and the hedged x1.3, resampled together in paired 21-session blocks 2000 times. Full-sample daily Sharpe: unhedged 2.13, hedged 2.37, hedged x1.3 2.29, wheel 1.84.

- Hedged minus unhedged: mean +0.19, 5-95% [+0.02, +0.37], below zero in 2.6% of resamples.
- Hedged x1.3 minus unhedged: mean +0.11, 5-95% [-0.06, +0.29], below zero in 14.3%.
- Unhedged 80/20 minus wheel: mean +0.32, 5-95% [+0.05, +0.60], below zero in 2.3%.
- Hedged 80/20 minus wheel: below zero in 0.2%.

Verdict: the mix over the wheel alone and the IWM hedge over the unhedged mix are both reasonably firm on this sample (about 97-98% of resamples). The levered x1.3 version's Sharpe gain over the unhedged mix is not (86%); its case rests on CAGR at a similar drawdown. Caveat: the bootstrap only resamples the 2020-03+ history, so it does not cover regime change (the hedge gain is larger in 2020-22) or the choices made while picking these variants.

## Wheel put delta inside the hedged 80/20 (2026-12-15)

`engine/experiments/wheel_flag_delta.py`. The wheel sleeve run at put delta 0.15 / 0.20 / 0.25 / 0.30 (all other live rules unchanged), alone and inside the hedged 80/20 (flagship short IWM h 1.0, yearly December rebalance). Results are CAGR / daily Sharpe / daily max DD for 2020-03+ | to 2022 | 2023+.

- 0.15: alone 16.2 / 1.25 / -14.5; hedged 80/20 28.5 / 1.97 / -10.8.
- 0.20: alone 31.3 / 1.84 / -10.5; hedged 80/20 40.1 / 2.36 / -9.6.
- 0.25: alone 27.6 / 1.60 / -16.8; hedged 80/20 37.2 / 2.17 / -11.5.
- 0.30: alone 24.9 / 1.33 / -21.4; hedged 80/20 35.0 / 1.93 / -15.1.

Verdict: 0.20 stays, inside the mix too; the flagship's diversification does not make a more aggressive wheel pay. Note the sharp peak at 0.20 (0.15 alone earns only 16.2%): the wheel's result is sensitive to this one parameter, a fragility to keep in mind, though it matches the earlier finding that fixed 0.20 beats every dynamic-delta rule.

## 2026-12-15: wheel put delta fine grid and capital sweep (wheel_flag_delta_fine.py, wheel_flag_cap.py)

Fine grid of the live wheel put delta, 2020-03+ daily, alone (CAGR / Sharpe / DD) and in the hedged 80/20 (IWM h 1.0, yearly):
0.17 23.1 / 1.44 / -13.4, mix 33.4 / 2.04; 0.18 22.9 / 1.42 / -13.6, mix 33.3 / 2.02; 0.19 22.2 / 1.39 / -13.7, mix 32.7 / 2.00;
0.20 31.3 / 1.84 / -10.5, mix 40.1 / 2.36; 0.21 29.7 / 1.64 / -20.6, mix 38.8 / 2.20; 0.22 28.9 / 1.62 / -20.7, mix 38.3 / 2.19;
0.23 29.8 / 1.71 / -17.0, mix 39.0 / 2.26. 2023+ CAGR alone: 17.9 / 19.7 / 18.4 / 28.4 / 28.7 / 28.1 / 28.6.
0.20 is a knife-edge peak on the full period: neighbours average about 26 CAGR / Sharpe 1.6, and DD jumps to -17..-21 above 0.20.
The 2023+ half is flat from 0.20 to 0.23, the gap comes from 2020-2022 (and below 0.20 from both halves).

Capital sweep at 0.20 (150k / 190k / 208,623 / 230k / 300k / 500k / 1M): alone 31.3-32.6 CAGR, Sharpe 1.84 everywhere, DD -10.2..-10.8; hedged mix 40.1-41.1 / 2.35-2.36.
So the spike is not integer-contract path dependence. wheel.py has no hardcoded 0.20 for puts (pick band pd_ +-0.1), so the cause is the delta itself picking strikes that happened to dodge 2020-2022 assignments.
Verdict: keep 0.20 (nothing better nearby), but plan live expectations on the neighbour average, about 26-28% CAGR / Sharpe 1.6-1.7 / DD up to -20%, not 31.3 / 1.84 / -10.5.

## 2026-12-15: why put delta 0.20 wins (wheel_delta_why.py)

Yearly wheel returns, 2020-03+, delta 0.19 / 0.20 / 0.21:
2020 +58.4 / +58.8 / +59.1; 2021 +17.8 / +17.6 / +18.0; 2022 +6.3 / +26.8 / +14.8; 2023 +24.2 / +27.4 / +28.1; 2024 +11.4 / +11.6 / +11.7; 2025 +35.8 / +35.9 / +34.3; 2026 +4.4 / +38.7 / +40.8.
Five years are identical within 1-3 points. The whole gap sits in a few months.
0.20 vs 0.19: 2026-04 +14.9 vs +1.2, 2026-05 +10.1 vs +1.2, 2022-11 +8.1 vs +1.4, 2026-10 +0.5 vs -4.0, 2022-01 -2.9 vs -6.8. The top 5 months are 74% of the log gap.
0.20 vs 0.21: 2022-04 +0.3 vs -8.9 and 2022-01 -2.9 vs -7.2. The top 5 months are 197% of the log gap (other months favour 0.21).
Reading: in those months one delta held assigned shares into a big rally (or sat in cash through a drop) and the neighbour did not. It is state luck (shares vs cash at a turning point), not a better strike.
Verdict: 0.20 has no structural edge over 0.19-0.21. Keep it (nothing better), but treat the 2022 and 2026 margins as luck. Live expectation stays about 26-28% CAGR.

## 2026-12-15: put delta tranche ensemble (wheel_delta_tranche.py)

Idea: split the 208,623 wheel capital into tranches at neighbouring put deltas (each its own contracts, equity summed) to average out the assignment-state luck found in wheel_delta_why.
2020-03+ CAGR / Sharpe / DD, alone and in the hedged 80/20 (IWM h 1.0, yearly):
0.20 single 31.3 / 1.84 / -10.5, mix 40.1 / 2.36; 0.20 x3 tranches (same delta, 1/3 capital each) 28.7 / 1.86 / -10.2, mix 38.1 / 2.39;
0.19/0.20/0.21 tranches 25.2 / 1.70 / -13.5, mix 35.2 / 2.27; 0.18-0.22 x5 tranches 24.1 / 1.70 / -11.2, mix 34.3 / 2.27;
0.18/0.19/0.21/0.22 without 0.20 21.1 / 1.60 / -14.4, mix 32.0 / 2.21.
Splitting at the same delta already costs 2.6 CAGR (a ~70k tranche holds only about one QQQ contract, so idle cash). Mixing deltas lands near the neighbour average, as expected.
Verdict: no gain. The ensemble just shows the unlucky-path wheel is about 21-25% CAGR / Sharpe 1.6-1.7 alone, 32-35% / 2.2-2.3 in the hedged mix. Keep the single 0.20 wheel; use those figures as the conservative live expectation.

## 2026-12-15: trade logs behind the put delta 0.20 peak (wheel_delta_trades.py)

Trade logs of the 0.19 / 0.20 / 0.21 wheels in the months that decide their gap:
- 2026-03/04 (0.20 +14.9 / +10.1 vs 0.19 +1.2 / +1.2): on 2026-03-20 0.19 sold the 562 put, 0.20 and 0.21 the 563. 0.20/0.21 were assigned 2026-03-27 and held shares through the April-May rally. 0.19 rolled on 2026-03-30 and kept rolling puts (545, 559, 566, 618) in cash until 2026-06-05.
- 2022-11 (0.20 +8.1 vs 0.19 +1.4): 0.20 and 0.21 assigned 2022-11-07, called away 2022-11-18 after the CPI rally; 0.19 only rolled.
- 2022-04 (0.20 +0.3 vs 0.21 -8.9): 0.21 was assigned 2022-04-06 and held into the drop; 0.19 and 0.20 rolled every time.
- 2022-01: 0.19 assigned 2022-01-05 and 0.21 2022-01-07 near the top; 0.20 rolled until 2022-01-21, assigned lower.
Same day, same VIX, strikes $1 apart (562 vs 563), no round-number pattern. The swing is whether the expiring put is rolled or assigned right before a turn, and it cuts both ways (helped 0.20 in 2026-03 and 2022-11, would have hurt in 2022-04).
Verdict: no shared cause to exploit. The 0.20 peak is roll-vs-assignment luck; conservative expectation from wheel_delta_tranche stands.

## 2026-12-15: knife-edge check of the other live wheel knobs (wheel_knob_edges.py)

One knob at a time around the live wheel (put delta 0.20, dte 7, call delta 0.50, fill 0.5), 2020-03+ CAGR / Sharpe / DD | 2023+:
live 31.3 / 1.84 / -10.5 | 28.4 / 1.88.
Call delta: 0.40 26.3 / 1.61, 0.45 27.6 / 1.66, 0.55 29.7 / 1.78, 0.60 29.2 / 1.77 (2023+ 23.9 / 23.9 / 28.5 / 28.0). Smooth, 0.50-0.60 a plateau.
Fill: 0.3 / 0.4 / 0.6 all 31.3-31.4 / 1.83-1.85. Insensitive.
Put DTE: 5 17.1 / 1.02 / -19.5, 6 19.1 / 1.10 / -19.7, 8 14.8 / 1.20 / -10.8, 9 9.9 / 0.87 / -15.4 (2023+ 21.5 / 19.7 / 19.1 / 13.0 vs 28.4).
DTE is a far sharper edge than put delta: one day either side costs 12-16 CAGR, and in 2023+ (daily QQQ expiries) still 7-9 points.
pick() takes the expiry nearest the target DTE, so dte 7 sells the same weekday one week out and every roll stays on that weekly cycle; other DTEs shift the expiry weekday and the roll/assignment calendar.
Verdict: call delta and fill are robust. DTE 7 is either a real weekly-cycle effect or another path artefact like the 0.20 put delta; this test cannot tell which. Next: check whether the DTE gap is the expiry weekday (Friday vs other days) or roll timing.

## 2026-12-15: what put DTE 6 / 7 / 8 actually sell (wheel_dte_expiry.py)

Logged put sales, 2020-03..2022 | 2023+ (puts sold, rolled, assigned, called away; expiry weekday mix):
- dte 6: 80 / 27 / 11 / 10, expiry Fri 31 Wed 24 Mon 17 | 92 / 23 / 8 / 8, expiry Mon 41 Tue 18 Fri 4.
- dte 7 (live): 76 / 37 / 7 / 7, expiry Fri 43 Mon 14 Wed 13 | 84 / 30 / 8 / 8, expiry Fri 33, the rest spread evenly.
- dte 8: 100 / 47 / 7 / 7, expiry Fri 68 Wed 18 | 93 / 32 / 9 / 8, expiry Fri 54.
Real days out match the target (median 6 / 7 / 8). Assignment counts are nearly the same (7-11 per period), and DTE 8 sells more Friday expiries than DTE 7 yet earns 14.8 vs 31.3 CAGR, so it is not a Friday-expiry effect.
The whole wheel result rests on about 15 assignments over 6.8 years; which ~15 days you happen to be assigned on decides the CAGR. DTE, like put delta 0.20, mainly reshuffles those days.
Verdict: the DTE 7 peak is the same path luck as the 0.20 put delta, not a weekly-cycle edge. Keep the live setting (no better neighbour) and keep the conservative live expectation (about 20-25% CAGR alone).

## 2026-12-15: hedged 80/20 at put DTE 5-9 (wheel_flag_dte.py)

Wheel alone vs hedged 80/20 (IWM h 1.0, yearly), 2020-03+ CAGR / Sharpe / DD:
dte 5 17.1 / 1.02 / -19.5 vs 28.9 / 1.71 / -13.1; dte 6 19.1 / 1.10 / -19.7 vs 30.3 / 1.76 / -11.8;
dte 7 31.3 / 1.84 / -10.5 vs 40.1 / 2.36 / -9.6; dte 8 14.8 / 1.20 / -10.8 vs 27.7 / 1.94 / -10.9; dte 9 9.9 / 0.87 / -15.4 vs 23.8 / 1.75 / -10.5.
Sharpe gain from the mix: +0.69 / +0.66 / +0.52 / +0.74 / +0.88, and +11 to +14 CAGR everywhere. 2023+ mix Sharpe 1.74-2.23.
The flagship sleeve helps more when the wheel is off its lucky path, so the 80/20 case does not depend on the DTE 7 / delta 0.20 luck.
Verdict: hedged 80/20 is robust across wheel paths; unlucky-path expectation for it is about 28-30% CAGR / Sharpe 1.7-1.9 (vs 40.1 / 2.36 on the live path). Strengthens it as the candidate for the user.

## 2026-12-15: unhedged vs hedged 80/20 at put DTE 5-9 (wheel_flag_dte_unh.py)

2020-03+ CAGR / Sharpe / DD, unhedged vs hedged (IWM h 1.0), yearly rebalance:
dte 5 31.6 / 1.54 / -18.1 vs 28.9 / 1.71 / -13.1; dte 6 33.1 / 1.60 / -18.1 vs 30.3 / 1.76 / -11.8; dte 7 43.2 / 2.13 / -12.8 vs 40.1 / 2.36 / -9.6;
dte 8 31.0 / 1.86 / -12.9 vs 27.7 / 1.94 / -10.9; dte 9 26.9 / 1.67 / -14.4 vs 23.8 / 1.75 / -10.5.
Hedge Sharpe gain +0.17 / +0.16 / +0.23 / +0.08 / +0.08, CAGR cost about 3 points, DD 2-6 points better on every path.
2023+ only: Sharpe gain +0.04 / 0.00 / +0.08 / -0.01 / -0.04 (unhedged 1.90 / 1.84 / 2.15 / 1.91 / 1.78). The hedge pays in 2020-2022 (small-cap drawdown) and is about neutral since.
Verdict: the IWM hedge is path-robust as DD control (never worse DD, Sharpe never lower over the full period), but its Sharpe gain is a 2020-2022 effect; DTE 7 is its best case. Unhedged 80/20 off-path: about 27-33% CAGR / Sharpe 1.5-1.9.

## 2026-12-15: trend-gated IWM hedge on the 80/20 (wheel_flag_hedge_trend.py)

Hedge the flagship sleeve (h 1.0) only when IWM is in a downtrend (signal at prior close). 2020-03+ CAGR / Sharpe / DD | 2023+:
unhedged 43.2 / 2.13 / -12.8 | 38.6 / 2.15; always hedged 40.1 / 2.36 / -9.6 | 34.0 / 2.23;
IWM < SMA50 (41% on) 41.8 / 2.27 / -10.3 | 36.2 / 2.18; < SMA100 (40%) 41.6 / 2.28 / -11.1 | 36.5 / 2.19;
< SMA200 (36%) 42.0 / 2.31 / -11.5 | 36.8 / 2.18; 63d return < 0 (41%) 41.7 / 2.28 / -10.2 | 36.6 / 2.18.
A static half hedge (IWM h 0.5, earlier run) gave 41.9 / 2.26 / -11.0 | 36.4 / 2.21: the trend gates land on the same line, about half the cost for about half the benefit.
Verdict: no timing edge; trend-gated hedge = static half hedge. Pick the hedge ratio, not a signal (matches the trend-indicator memory).

## 2026-12-15: IWM hedge ratio grid and VIX-gated hedge on the 80/20 (wheel_flag_hedge_vix.py)

2020-03+ CAGR / Sharpe / DD | 2023+:
unhedged 43.2 / 2.13 / -12.8 | 38.6 / 2.15; h 0.5 41.9 / 2.26 / -11.0; h 0.6 41.5 / 2.28 / -10.7; h 0.7 41.2 / 2.30 / -10.3;
h 0.8 40.8 / 2.33 / -9.9; h 0.9 40.5 / 2.35 / -9.5; h 1.0 40.1 / 2.36 / -9.6 | 34.0 / 2.23. 2023+ Sharpe 2.21-2.23 for every h.
A smooth line: each 0.1 of hedge costs about 0.3-0.4 CAGR and buys about 0.02-0.03 Sharpe and 0.3-0.4 DD. No interior optimum; h 0.9-1.0 is the Sharpe top.
VIX-gated h 1.0 (VIX at prior close): > 20 (42% on) 38.6 / 2.20 / -11.7; > 25 (20% on) 41.5 / 2.27 / -11.9; > 30 (9% on) 42.6 / 2.24 / -12.6.
All below the static line at the same CAGR (VIX > 20 is worse than h 1.0 on every number): the hedge arrives after the small-cap drop and stays on into the rebound.
Verdict: no gate beats a static ratio. Hedge ratio is a pure risk dial; h 1.0 stays the Sharpe-first choice.

## 2026-12-15: flagship hedged with long IWM puts (flagship_iwm_puts.py)

Monthly frame 2020+, flagship sleeve alone, long IWM puts bought at the ask (strike 1.00 / 0.95 / 0.90 x spot, nearest expiry on or after month end), notional h x exposure.
Average put P&L per month: ATM -0.64%, 0.95 -0.59%, 0.90 -0.43% of notional.
CAGR / monthly Sharpe / monthly DD | 2023+: no hedge 83.5 / 1.98 / -18.6 | 81.4 / 2.08.
h 0.5: short IWM 76.7 / 2.08 / -14.0; put 1.00 77.7 / 2.02 / -18.1; 0.95 78.4 / 1.96 / -19.9; 0.90 79.9 / 1.95 / -20.3.
h 1.0: short 68.5 / 1.96 / -16.7; put 1.00 71.5 / 1.99 / -19.2; 0.95 73.2 / 1.91 / -21.3; 0.90 76.2 / 1.91 / -21.9.
h 1.5: short 59.1 / 1.65 / -20.9; put 1.00 65.0 / 1.87 / -22.7; 0.95 67.9 / 1.84 / -23.0; 0.90 72.6 / 1.86 / -23.4.
Puts do not lower the flagship drawdown at all (OTM puts make it deeper): its bad months are stock-specific or slow, not IWM crashes, so the puts just bleed premium. The short-IWM hedge is the only one that cuts DD.
Verdict: refuted; keep the short IWM hedge.

## 2026-12-15: flagship hedged with IWM put spreads (flagship_iwm_putspread.py)

Monthly frame 2020+, flagship alone, buy put m1 at ask / sell put m2 at bid, nearest expiry on or after month end. Spread P&L per month: 1.00/0.90 -0.25%, 0.95/0.85 -0.40%, 1.00/0.80 -0.52% of notional.
CAGR / monthly Sharpe / monthly DD | 2023+: no hedge 83.5 / 1.98 / -18.6 | 81.4 / 2.08.
h 0.5: short IWM 76.7 / 2.08 / -14.0 | 69.8 / 1.97; spread 1.00/0.90 81.1 / 2.05 / -16.5 | 78.4 / 2.09; 0.95/0.85 79.9 / 1.97 / -19.1; 1.00/0.80 78.8 / 2.03 / -17.7.
h 1.0: short 68.5 / 1.96 / -16.7 | 57.8 / 1.68; spread 1.00/0.90 78.3 / 2.08 / -16.4 | 75.2 / 2.06; 0.95/0.85 76.2 / 1.95 / -19.6; 1.00/0.80 73.6 / 2.01 / -18.4.
h 1.5: short 59.1 / 1.65 / -20.9; spread 1.00/0.90 75.2 / 2.06 / -17.9 | 71.9 / 2.00.
The ATM/0.90 spread is the cheapest put structure and the only one near short IWM: at h 1.0 it matches short h 0.5 on Sharpe (2.08) with +1.6 CAGR but a deeper DD (-16.4 vs -14.0); 2023+ it keeps the unhedged Sharpe (2.06 vs 2.08) where short IWM drops to 1.68-1.97.
Gain over no hedge is small (+0.10 Sharpe, DD -18.6 to -16.4). Lead only: needs the daily 80/20 mix test against the IWM h 1.0 short (2.36) before it means anything.

## 2026-12-15: IWM ATM/0.90 put spread hedge in the daily 80/20 (wheel_flag_putspread.py)

Spread P&L from flagship_iwm_putspread booked on each month's last session (shortcut: no daily option marks). 2020-03+ CAGR / daily Sharpe / DD | 2023+:
unhedged 80/20 43.2 / 2.13 / -12.8 (earlier runs); short IWM h 0.5 41.9 / 2.26 / -11.0 | 36.4 / 2.21; h 1.0 40.1 / 2.36 / -9.6 | 34.0 / 2.23;
put spread h 0.5 42.3 / 2.09 / -12.4 | 37.8 / 2.12; h 1.0 41.3 / 2.05 / -12.4 | 36.9 / 2.09; h 1.5 40.4 / 2.00 / -12.5; h 2.0 39.5 / 1.95 / -12.6.
In the daily mix the spread lowers Sharpe below the unhedged 80/20 (2.05-2.09 vs 2.13) and barely moves DD, even with month-end booking flattering it. The monthly-frame lead was the monthly Sharpe of the flagship alone, gone once the wheel is next to it.
Verdict: refuted; short IWM h 1.0 stays the hedge. Option-based flagship hedges (calls, collars, puts, put spreads) all closed.

## 2026-12-15: feasibility of hedging flagship picks with their own puts (flagship_pick_options.py)

Random 15 of the 2023+ flagship picks (a 40 sample timed out on chain fetches), ~ATM put on the entry date, nearest expiry after the month end:
11 had quotes, 1 no chain (DRUG), 3 no puts that day (LAC, FHN, IPI; their entry date fell on a weekend, so partly a lookup artefact).
Relative bid/ask spread of the ATM put: median 0.34 of mid, p75 0.95 (VFF 2.00, MSEX 1.92, GHRS 1.47); only RIO 0.07 and NXT 0.09 are tight.
Ask price median 10.3% of spot for about one month (GHRS 34%, BLDP 25%).
Buying 10% of spot per month in puts, a third of it lost to the spread, eats most of the flagship monthly edge before any payoff.
Verdict: infeasible, not backtested further. Flagship hedging stays the short IWM h 1.0.

## 2026-12-15: drift-band rebalancing of the hedged 80/20 (wheel_flag_band.py)

Rebalance to 80/20 only when the wheel weight drifts more than a band from 0.80 (checked at each close). 2020-03+ CAGR / Sharpe / DD | 2023+:
yearly 40.1 / 2.36 / -9.6 | 34.0 / 2.23; never 45.1 / 2.13 / -13.9 | 40.4 / 1.87 (flagship drifts to a large weight);
band 0.03 (15 rebalances) 39.3 / 2.36 / -9.7 | 34.1 / 2.28; 0.05 (6) 39.2 / 2.34 / -9.7; 0.10 (3) 39.9 / 2.36 / -9.4; 0.15 (2) 40.6 / 2.36 / -10.0 | 34.8 / 2.22.
Every band lands within 0.02 Sharpe and 1 CAGR of yearly; the only difference is that "never" lets the flagship grow and loses Sharpe.
Verdict: no gain; keep the yearly rebalance (simplest, same result). A 0.10-0.15 band is an equal alternative if a calendar date is inconvenient.

## 2026-12-15 Rebalance trading cost on hedged 80/20 (wheel_flag_band_cost.py)

The hedged 80/20 mix (wheel + IWM h 1.0 hedged flagship) charged c times the traded notional on each rebalance (traded = 2 x |wheel value - 80% of book|), for yearly rebalancing and drift bands 0.03 / 0.10, c = 0 / 0.1% / 0.5% / 1%. Over 2020-03+, yearly (6 rebalances) goes from 40.1 / 2.36 / -9.6 at zero cost to 39.9 / 2.36 / -9.6 at 1%; band 0.03 (15 rebalances) goes from 39.3 / 2.36 to 39.1 / 2.35; band 0.10 (3 rebalances) goes from 39.9 / 2.36 to 39.8 / 2.35. Even a 1% cost takes at most 0.2 CAGR. Rebalance costs are negligible; yearly stays the choice. Flagship internal turnover is not part of this test.

## 2026-12-15 Flagship monthly turnover cost (wheel_flag_turnover_cost.py)

The daily flagship path in the mix frame has no trading costs. Turnover from the pick weights (sum of |weight change| across tickers, both sides, including the first month's entry) is 1.56 of the book per month on average (median 1.50), so the flagship trades about 150% of its book each month. A cost c times the turnover was charged on the first session after each month-end rebalance (2020-03+, CAGR / daily Sharpe / daily max DD):

- Hedged flagship alone: 69.3 / 1.71 / -23.0 at zero cost, 66.3 / 1.63 at 0.1%, 61.9 / 1.50 at 0.25%, 54.7 / 1.25 at 0.5%, 41.2 / 0.75 / -26.6 at 1%.
- Hedged 80/20 yearly: 40.1 / 2.36 / -9.6 at zero cost, 39.3 / 2.32 at 0.1%, 38.1 / 2.24 at 0.25%, 36.3 / 2.11 at 0.5%, 32.8 / 1.79 / -9.8 at 1%.
- Wheel alone: 31.3 / 1.84 / -10.5.

Each 0.1% of cost per traded dollar costs the flagship about 1.8% per year (1.56 x 12). The mix beats the wheel on Sharpe up to about 0.5% cost per side and loses at 1%. For the flagship's small/mid-cap picks a realistic all-in cost (half spread plus slippage, IBKR fees tiny) is probably 0.1-0.3%, which keeps the mix at about 38-39 / 2.2-2.3. Execution quality of the flagship matters: use limit orders or MOC, never market orders in thin names. The rebalance cost between sleeves (previous test) is negligible by comparison.

## 2026-12-15 Flagship pick spreads estimated from daily bars (flagship_spread_est.py)

No quote history for the picks, so the bid/ask spread was estimated with the Abdi-Ranaldo (2017) close-high-low estimator over the 21 sessions before each rebalance, for every pick whose weight changed (948 pick trades, 245 tickers, 117 months). The median estimated spread is 0.27%; the mean is 0.75%, and the turnover-weighted mean is 0.76%. Crossing half the spread then costs about 0.38% per traded dollar on a turnover-weighted basis (about 0.14% for the median pick). By year, the turnover-weighted half spread runs 0.32-0.53% from 2022 to 2026 (0.39% in 2026). The estimator is noisy on single names and can overstate spreads of volatile small caps, so take 0.38% as a cautious upper-side number.

Liquidity is not a problem: the median pick trades $30.3M a day (10th percentile $6.56M); a $60k flagship sleeve (20% of 300k) trades a median 0.025% of a day's volume (90th percentile 0.168%), so market impact is nil.

Plugged into the turnover-cost test (0.25% cost: 38.1 / 2.24; 0.5%: 36.3 / 2.11), a 0.38% cost puts the hedged 80/20 yearly mix at roughly 37 CAGR / 2.17 Sharpe if every trade crosses the spread, still well above the wheel alone (31.3 / 1.84). Limit orders at the mid or MOC orders can cut that further. Realistic expectation for the mix after costs: about 37-39 CAGR, Sharpe 2.2.

## 2026-12-15 IWM short re-hedge cost on top of pick cost (wheel_flag_iwm_cost.py)

Pick cost fixed at the estimated 0.38% per traded dollar, plus a cost on the IWM short: either only the change in exposure each month ("delta") or a full close and reopen (2 x exposure, "full"), at 0.05% or 0.2% per traded dollar (2020-03+, CAGR / daily Sharpe / daily max DD):

- 80/20 yearly, no costs: 40.1 / 2.36 / -9.6.
- Pick cost only: 37.1 / 2.17 / -9.5 (flagship alone 58.1 / 1.37 / -24.4).
- Plus IWM 0.05% on exposure change: 37.1 / 2.17 / -9.5 (unchanged).
- Plus IWM 0.05% full close/reopen each month: 36.7 / 2.14 / -9.5.
- Plus IWM 0.2% full close/reopen (very pessimistic): 35.4 / 2.04 / -9.5; 2023+ 30.6 / 2.06 vs wheel alone 28.4 / 1.88.

Adjusting the IWM short only by the exposure change costs nothing measurable; even the worst case keeps the mix above the wheel alone on Sharpe in both halves. Realistic all-in expectation for the hedged 80/20 yearly: about 37 CAGR, Sharpe 2.15-2.2, DD about -9.5. Adjust the hedge by the delta, do not close and reopen it.

## 2026-12-15 IWM borrow fee sweep (wheel_flag_borrow.py)

With pick cost 0.38% and IWM delta re-hedge 0.05%, the IWM borrow fee was swept from the assumed 0.5%/yr up to 5%/yr (2020-03+ | 2023+, CAGR / daily Sharpe / daily max DD) for the hedged 80/20 yearly mix:

- 0.5%: 37.1 / 2.17 / -9.5 | 31.9 / 2.12
- 1%: 37.0 / 2.17 / -9.5 | 31.7 / 2.11
- 2%: 36.7 / 2.15 / -9.5 | 31.5 / 2.10
- 5%: 35.9 / 2.11 / -9.5 | 30.7 / 2.06

Wheel alone: 31.3 / 1.84 | 28.4 / 1.88. Even at a 5% borrow fee (IWM is normally general collateral, well under 1%) the mix stays clearly ahead on Sharpe. Borrow cost is not a risk to the plan. The wheel's option fill sensitivity was checked earlier (knob edges: fill insensitive), so the cost picture is complete.

## 2026-12-15 Flagship: trade only entries/exits (wheel_flag_keepw.py)

Idea: cut flagship turnover by leaving retained picks at their drifted weight and only trading new picks and exits. Only 1.12 picks per month carry over (mean weight change 0.096 each), so turnover drops just from 1.56 to 1.45 of the book per month. With pick cost 0.38%, IWM delta re-hedge 0.05% and borrow 0.5%, the hedged 80/20 yearly mix goes from 37.1 / 2.17 / -9.5 (full rebalance) to 37.3 / 2.19 / -9.5 (2023+ 32.0 / 2.13), before the return effect of the drifted weights, which was ignored. A gain of 0.2 CAGR is noise; the flagship's turnover is almost all real pick changes, so there is little to cut. Not adopted.

## 2026-12-15 Wheel weight sweep after all-in costs (wheel_flag_wsweep_cost.py)

With pick cost 0.38%, IWM delta re-hedge 0.05% and borrow 0.5%, hedged mix yearly rebalanced, wheel weight swept (2020-03+ | 2023+, CAGR / daily Sharpe / daily max DD):

- 0.60: 42.6 / 2.00 / -11.8 | 35.0 / 1.86
- 0.70: 39.9 / 2.12 / -10.6 | 33.5 / 2.02
- 0.75: 38.5 / 2.16 / -10.1 | 32.7 / 2.08
- 0.80: 37.1 / 2.17 / -9.5 | 31.9 / 2.12
- 0.85: 35.7 / 2.15 / -9.3 | 31.0 / 2.12
- 0.90: 34.3 / 2.08 / -9.6 | 30.2 / 2.09
- 0.95: 32.8 / 1.98 / -10.0 | 29.3 / 2.00
- wheel alone: 31.3 / 1.84 / -10.5 | 28.4 / 1.88

Costs do not move the optimum: Sharpe peaks at 0.80 (2.17) with a flat top from 0.75 to 0.85; 2023+ peaks at 0.80-0.85. 80/20 stays the choice; 75/25 trades 0.01 Sharpe for +1.4 CAGR.

## 2026-12-15 Flagship drifted weights, return effect included (wheel_flag_drift.py, placebo wheel_flag_drift_placebo.py)

The entries/exits-only test above ignored the return effect. Here retained picks keep their drifted weight (last weight x (1 + pick return) / (1 + basket return)), and new picks share the remaining exposure in their target proportions. If retained weight exceeds a month's exposure (exposure is 0.5 or 1.0), it is scaled down to fit. The first run had no cap, so new picks got negative weights when exposure fell; that bug was fixed. Costs: pick 0.38% on entries/exits only, IWM delta re-hedge 0.05%, borrow 0.5%. Results 2020-03+ | 2023+ (CAGR / daily Sharpe / daily max DD):

- Drifted weights: flagship hedged 47.8 / 1.19 / -29.6 | 37.0 / 1.08; 80/20 yearly 35.3 / 2.11 / -9.5 | 30.7 / 2.05.
- Placebo (same code, retained picks get their target weight): flagship 58.8 / 1.39 / -24.4; 80/20 yearly 37.3 / 2.19 / -9.5 | 32.0 / 2.13. This reproduces the earlier entries/exits row, so the code is sound.

Letting retained picks drift costs the flagship about 11 CAGR and the mix 2 CAGR and 0.08 Sharpe, far more than the 0.2 CAGR of cost it saves. Resetting every pick to its target weight each month is worth it: always rebalance the flagship fully to target.

## 2026-12-15 Drifted flagship weights only when exposure is unchanged (wheel_flag_drift_sameexpo.py)

Follow-up on why drift costs so much: retained picks drift only in months where exposure stays the same (0.5 or 1.0); when exposure changes they reset to target. Same costs as above. Results 2020-03+ | to 2022 | 2023+ (CAGR / daily Sharpe / daily max DD):

- Flagship hedged: 52.1 / 1.28 / -26.2 | 65.1 / 1.35 | 43.5 / 1.22 / -24.4 (full drift 47.8 / 1.19, target placebo 58.8 / 1.39 | 83.7 / 1.62 | 43.3 / 1.22).
- 80/20 yearly: 36.1 / 2.14 / -9.5 | 42.3 / 2.19 | 31.9 / 2.12 (placebo 37.3 / 2.19 | 45.3 / 2.28 | 32.0 / 2.13).

Exposure-change months explain about 4 of the 11 CAGR lost by full drift. From 2023 on, drift in same-exposure months equals the target-weight book (43.5 vs 43.3), so the rest of the gap sits entirely in 2020-2022, where a few retained picks carried the result. The drift penalty is a path effect of a few names, not a structural property of target weights. Rebalancing to target stays the rule because it costs only 0.2 CAGR, not because target weighting has a proven edge.

## 2026-12-15 Which picks make up the drift gap (flagship_drift_attr.py)

Gap per pick = (target weight - drifted weight) x month return, under the same-exposure drift rule. Summed by year (month return points): 2016 0.068, 2017 0.189, 2018 0.057, 2019 0.006, 2020 0.580, 2021 0.036, 2022 -0.216, 2023 0.017, 2024 0.003, 2025 0.076, 2026 -0.127. The 2020-2022 total is 0.400, and one pick is all of it: HL in 2020-03-31 (the only pick that month, target weight 1.000, drifted weight 0.057 after the crash shrank its prior weight, then +44.5%) gives 0.420. Next largest: RXRX 2022-07 -0.115 and ENVX 2022-06 -0.101 (drift held more of winners). The drift penalty is one month: a single-pick month after the COVID crash. Target vs drift has no systematic sign (2022 and 2026 favour drift). Rebalancing to target remains the rule because it is cheap and simple, not because of an edge.

## 2026-12-15 Daily check of the HL month (wheel_flag_drift_nohl.py)

Daily simulation of the same-exposure drift rule, but with the 2020-03-31 month reset to target weights (HL at 1.0). Results 2020-03+ | to 2022 | 2023+ (CAGR / daily Sharpe / daily max DD):

- Flagship hedged: 66.2 / 1.47 / -24.4 | 104.4 / 1.78 | 43.5 / 1.22 (target placebo 58.8 / 1.39 | 83.7 / 1.62 | 43.3 / 1.22).
- 80/20 yearly: 39.1 / 2.23 / -9.5 | 49.9 / 2.38 | 31.9 / 2.12 (target 37.3 / 2.19 | 45.3 / 2.28 | 32.0 / 2.13).

The daily simulation confirms the monthly attribution: HL 2020-03 is the whole penalty. Without that month, drift is ahead of target by 7 CAGR on the flagship, all in 2020-2022 (letting winners such as RXRX and ENVX run), and equal from 2023. Removing one month after the fact is selection, so this is not a reason to switch to drift: with HL drift loses 11 CAGR, without it wins 7, and from 2023 the two are equal. Target vs drift is a coin flip driven by a few months; keep target rebalancing (simpler, matches the official flagship).

## 2026-12-15 Per-pick weight cap on the flagship (wheel_flag_cap50.py, wheel_flag_cap33.py)

The HL 2020-03 month showed how concentrated the flagship can be. Picks per month (months: count): 1: 3, 2: 16, 3: 18, 4: 11, 5: 21, 6: 11, 7: 22, 8: 13, 9: 7. Test: cap each pick's weight at 0.50 or 0.33 of the sleeve, excess to cash. Frame = the target-weight placebo (pick cost 0.38% on entries/exits, IWM delta re-hedge 0.05%, borrow 0.5%). Results 2020-03+ | to 2022 | 2023+ (CAGR / daily Sharpe / daily max DD):

- No cap: flagship 58.8 / 1.39 / -24.4 | 83.7 / 1.62 | 43.3 / 1.22; 80/20 yearly 37.3 / 2.19 / -9.5 | 45.3 / 2.28 | 32.0 / 2.13.
- Cap 0.50: flagship 54.1 / 1.34 / -24.4 | 73.0 / 1.51 | 42.1 / 1.20; 80/20 36.3 / 2.17 / -9.5 | 43.1 / 2.24 | 31.7 / 2.12.
- Cap 0.33: flagship 52.7 / 1.32 / -24.4 | 70.5 / 1.47 | 41.2 / 1.20; 80/20 35.9 / 2.17 / -9.5 | 42.5 / 2.23 | 31.5 / 2.12.

Capping concentration lowers CAGR and Sharpe with no drawdown gain (max DD unchanged at -24.4), in both halves. The few-pick months are not where the flagship's risk lives. Keep uncapped weights. Inside the 80/20 mix a 20% sleeve fully in one name is 20% of the book in one stock; a cap is a judgment call on single-name risk, not on backtest numbers.

## 2026-12-15 Per-pick cap with the excess spread to the other picks (wheel_flag_capr50.py, wheel_flag_capr33.py)

Same as the cap test, but the excess above the cap goes pro rata to the uncapped picks (cash only when all picks are at the cap, e.g. one-pick months). Results 2020-03+ | to 2022 | 2023+ (CAGR / daily Sharpe / daily max DD):

- Cap 0.50 redistributed: flagship 52.9 / 1.31 / -24.4 | 73.8 / 1.52 | 39.6 / 1.15; 80/20 yearly 36.0 / 2.16 / -9.5 | 43.2 / 2.25 | 31.1 / 2.10.
- Cap 0.33 redistributed: flagship 52.4 / 1.31 / -24.4 | 72.4 / 1.49 | 39.7 / 1.17; 80/20 yearly 35.9 / 2.17 / -9.4 | 43.0 / 2.25 | 31.1 / 2.11.
- No cap (reference): flagship 58.8 / 1.39 / -24.4 | 83.7 / 1.62 | 43.3 / 1.22; 80/20 37.3 / 2.19 / -9.5 | 45.3 / 2.28 | 32.0 / 2.13.

Redistribution is no better than cash, and slightly worse from 2023 on (flagship 39.6-39.7 vs 41.2-42.1 with excess to cash). The flagship's own weights carry information: the high-weight picks earn more. Keep uncapped target weights. Weight caps are closed.

## 2026-12-15 Do higher-weighted flagship picks earn more? (flagship_weight_buckets.py)

625 picks (622 in months with 2+ picks). Relative weight = weight x picks in month; quantiles 10/50/90% = 0.62 / 1.00 / 1.00, so most months are equal weight and only some picks are underweighted. Excess return over SPY per pick-month by relative-weight tercile (ties split by order, so mid and high are both mostly weight 1.0):

- low: n 208, mean 0.6%, median -0.4%, t 0.58
- mid: n 207, mean 5.2%, median 1.1%, t 3.62
- high: n 207, mean 4.1%, median 1.6%, t 2.98

By half (mean excess low / mid / high): 2016-20 -0.8% / 7.2% / 4.6%; 2021+ 2.0% / 1.8% / 4.0%. Within-month rank correlation of weight and excess return: mean 0.183, t 2.21, over 42 months where weights vary. Books: target-weight mean month 5.29% (76.7%/yr compounded), equal-weight 4.90% (68.9%/yr).

The underweighted picks are the weak ones (about zero excess return), and the weighting adds about 8 points a year over equal weight. That is why caps and redistribution hurt. The weights carry information, though t is only about 2 on 42 months. Keep the flagship's target weights.

## 2026-12-15 Drop the underweighted flagship picks (wheel_flag_droplow_cash.py, wheel_flag_droplow_redis.py)

Follow-up to the weight buckets: drop the picks with relative weight < 1 (178 of 625) and either leave their weight in cash or spread it pro rata to the other picks. Frame = target-weight placebo with all-in costs (pick 0.38%, IWM delta re-hedge 0.05%, borrow 0.5%). The IWM hedge stays sized to the month's exposure, so the cash variant is slightly over-hedged. Results 2020-03+ | to 2022 | 2023+ (CAGR / daily Sharpe / daily max DD):

- Keep all (reference): flagship 58.8 / 1.39 / -24.4 | 83.7 / 1.62 | 43.3 / 1.22; 80/20 yearly 37.3 / 2.19 / -9.5 | 45.3 / 2.28 | 32.0 / 2.13.
- Drop, to cash: flagship 63.9 / 1.37 / -24.4 | 84.5 / 1.52 / -22.1 | 50.7 / 1.27; 80/20 38.2 / 2.18 / -9.7 | 45.4 / 2.23 | 33.4 / 2.15.
- Drop, redistributed: flagship 62.5 / 1.33 / -26.3 | 78.6 / 1.42 | 52.1 / 1.27; 80/20 38.0 / 2.16 / -9.5 | 44.6 / 2.18 | 33.6 / 2.15.

Dropping the weak picks adds about 1 CAGR to the mix and 5 to the flagship, but Sharpe is flat (2.18 vs 2.19) and the 2020-2022 Sharpe falls; the gain is all 2023+ (+1.4 CAGR, +0.02 Sharpe). Under Sharpe-first it is not worth changing the flagship's rules. Small lead only: revisit if 2027 again shows underweighted picks near zero.

## 2026-12-15 Drop underweighted picks, IWM hedge sized to invested weight (wheel_flag_droplow_hedge.py)

Same as the drop-to-cash variant, but the IWM short is sized to the weight actually invested, not to the month's exposure. Results 2020-03+ | to 2022 | 2023+ (CAGR / daily Sharpe / daily max DD): flagship 64.2 / 1.38 / -24.4 | 83.7 / 1.51 | 51.7 / 1.28; 80/20 yearly 38.3 / 2.18 / -9.5 | 45.3 / 2.22 | 33.5 / 2.16. Against the over-hedged version (mix 38.2 / 2.18 / -9.7) and keep-all (37.3 / 2.19 / -9.5) nothing changes: the over-hedge was not hiding anything. Dropping underweighted picks stays a small CAGR-only lead with flat Sharpe; not adopted.

## 2026-12-15 Flagship conviction weight multiplier (wheel_flag_conv{1,15,3,4,6,8}.py)

How the flagship underweights: picks flagged `conviction` (A/D divergence) get weight 4.0, all others 1.0 (577 normal, 48 conviction picks). So the "underweighted" picks of the weight-bucket test are the non-conviction picks in months that also hold a conviction pick. Multiplier sweep in the target-weight frame with all-in costs (pick 0.38%, IWM delta re-hedge 0.05%, borrow 0.5%). Results 2020-03+ | to 2022 | 2023+ (CAGR / daily Sharpe / daily max DD):

| multiplier | flagship hedged | 80/20 yearly |
|---|---|---|
| 1.0 (equal) | 55.9 / 1.36 / -24.4 / 88.9 / 36.1 | 36.8 / 2.17 / -9.5 / 46.2 / 30.5 |
| 1.5 | 56.6 / 1.37 / 87.4 / 37.9 | 36.9 / 2.18 / 45.9 / 30.9 |
| 3.0 | 58.1 / 1.39 / 84.7 / 41.7 | 37.2 / 2.19 / 45.5 / 31.7 |
| 4.0 (official) | 58.8 / 1.39 / 83.7 / 43.3 | 37.3 / 2.19 / 45.3 / 32.0 |
| 6.0 | 59.8 / 1.39 / 82.4 / 45.5 | 37.5 / 2.19 / 45.1 / 32.4 |
| 8.0 | 60.4 / 1.39 / 81.7 / 46.8 | 37.6 / 2.19 / 45.0 / 32.7 |

(flagship columns after the first row: CAGR / Sharpe / to-2022 CAGR / 2023+ CAGR; 4.0 reproduces the placebo.) A stronger conviction weight raises CAGR smoothly but Sharpe is flat at 1.39 / 2.19 from 3x up: the conviction picks help in 2023+ and hurt in 2020-2022 (to-2022 CAGR falls from 88.9 at 1x to 81.7 at 8x). The signal only works from 2023 on, so it is a sign-flipping tilt, not a robust edge. Keep the official 4x; do not raise it. Dropping non-conviction picks (previous test) is the same tilt taken to the limit.

## 2026-12-15 Conviction flag over the full history (flagship_conviction_years.py)

Excess return over SPY per pick-month, conviction (A/D divergence, 4x weight) vs normal picks, 2016+:

- 2016-19: conviction n 17, mean 3.8%, median 7.0% | normal n 171, mean 0.9%, median -0.7% | diff +2.9%, t 1.16
- 2020-22: conviction n 16, mean 3.1%, median 1.5% | normal n 169, mean 6.4%, median 2.3% | diff -3.3%, t -1.19
- 2023+: conviction n 15, mean 5.7%, median 0.9% | normal n 237, mean 2.8%, median 0.1% | diff +3.0%, t 0.91
- all: conviction n 48, mean 4.2%, median 3.2% | normal n 577, mean 3.3%, median 0.5% | diff +0.9%, t 0.55

Conviction picks beat normal picks in 2 of 3 periods (2016-19 and 2023+), lost in 2020-22, and the full-history difference is +0.9%/month with t 0.55 on only 48 picks. 2025 has a single conviction pick at +33.3%. Medians are better for conviction picks (3.2% vs 0.5%), but the evidence is weak. The 4x weight is neither proven nor refuted; keep it as is (it is the official rule) and do not raise it. The weight-bucket finding (underweighted picks near zero) is mostly the normal picks in conviction months, not proof that conviction is skill.

## 2026-12-15 Continuous A/D-into-weakness score on flagship picks (flagship_ad_score.py)

The conviction flag (backend/flagship_doc_build.py:1072) marks "names accumulating into weakness (A/D divergence)": price down while the accumulation/distribution line rises. A proxy over the 63 sessions before each rebalance (A/D flow = CLV x volume, divided by mean volume; price change from adjusted closes) reproduces the flag closely: 86% of conviction picks have A/D > 0 with price < 0, against 2% of normal picks (534 picks with bars). Mean within-month score (A/D rank minus price rank) is 0.28 for conviction and -0.02 for normal picks.

Does the score predict pick excess return over SPY? Within-month rank correlation (months with 3+ picks): 2016-19 -0.105 (t -0.88, 19 months), 2020-22 -0.067 (t -0.59, 26), 2023+ -0.014 (t -0.18, 35), all -0.053 (t -0.93, 80). Excess by within-month score tercile, low / mid / high: mean 3.9% / 4.2% / 1.9%, median 1.3% / 0.5% / 0.1%. Raw divergence (A/D > 0, price < 0): n 47, mean 3.4%, median 1.1%, vs the rest n 487, mean 3.5%, median 0.8%.

The A/D divergence has no predictive power on the picks; if anything the sign is slightly negative. This agrees with the earlier A/D/OBV skip tests (refuted) and the conviction-flag history (t 0.55). The 4x conviction weight is a coin flip that has paid off since 2023. Candidate simplification for the user: equal weights (1x) gave flagship 55.9 / 1.36 vs 58.8 / 1.39 at 4x, mix 36.8 / 2.17 vs 37.3 / 2.19, so dropping it costs little and removes a rule without evidence. Not changed: the flagship is official and the 4x has not hurt.

## 2026-12-15: A/D divergence score, window sweep (flagship_ad_window.py)

The 63-session A/D divergence proxy had no predictive power on flagship picks. This test checks whether a different window does: 21, 42, 126 and 252 sessions, with the same score (within-month A/D rank minus price-change rank) and the same within-month rank correlation with excess return over SPY.

| window | picks | conv score vs normal | raw div share conv / normal | all: rank corr, t, months | 2023+: rank corr, t, months |
|---|---|---|---|---|---|
| 21 | 543 | 0.14 vs -0.01 | 0.32 / 0.11 | -0.081, t -1.53, 79 | -0.097, t -1.29, 37 |
| 42 | 538 | 0.21 vs -0.02 | 0.43 / 0.08 | -0.056, t -1.07, 82 | 0.003, t 0.05, 38 |
| 126 | 528 | 0.22 vs -0.02 | 0.42 / 0.06 | 0.037, t 0.73, 81 | 0.085, t 1.36, 35 |
| 252 | 486 | 0.14 vs -0.01 | 0.33 / 0.07 | -0.015, t -0.29, 74 | -0.003, t -0.04, 37 |

Raw divergence (A/D > 0, price < 0) mean excess vs the rest: 21d 1.0% vs 3.8%, 42d 0.5% vs 3.9%, 126d 1.1% vs 3.8%, 252d 8.8% (median -0.5%, outlier driven) vs 2.8%.

Conclusion: no window gives the A/D divergence score predictive power (best is 126 sessions, t 0.73; no |t| reaches 2). Every window separates conviction picks from normal ones, so the flag tracks some A/D divergence, but the divergence itself does not predict excess return. The finding from the 63-session test stands: the 4x conviction weight is not backed by the A/D signal. Nothing changed.

## 2026-12-15: The flagship's exact A/D conviction rule

The conviction rule appears in `backend/speculative_sector_study.py:84-99` and, identically, in `backend/arima_study.py:127`. It builds a daily A/D line (close location value times volume, cumulative), samples it at month-ends, and flags a name as accumulating when the 3-month A/D change is above zero and the 3-month price return is below zero. That is a binary flag on a window of about 63 sessions, the same window and the same raw "A/D > 0 and price < 0" condition as the 63-session proxy in `flagship_ad_score.py`. That explains why the proxy matched 86% of the conviction picks.

No new run is needed. The exact rule has already been tested in two ways: conviction picks against normal picks from 2016 on (+0.9%/month, t 0.55), and the conviction multiplier sweep (Sharpe flat from 3x). The window sweep shows that no other window does better. Conclusion: the 4x conviction weight has no statistical backing; keep it, since removing it changes the mix only from 37.3 to 36.8 CAGR, with Sharpe unchanged.

## 2026-12-15: Exact conviction rule rebuilt, raw vs split-adjusted closes (flagship_ad_exact.py)

The backend's candle loader (`seq_fundamental_study.load_candles`) cannot be read: the file is 0 bytes in the repo. So the price basis was tested from the data. I rebuilt the exact rule (month-end A/D line from close location value times volume; 3-month A/D change > 0 and 3-month price return < 0) twice, once with raw closes and once with split-adjusted closes.

- 534 picks with bars, 43 of them conviction picks. The raw and adjusted flags differ on only 2 picks.
- Raw close: flags 100% of conviction picks and 1% of normal ones, agreement 99.1%.
- Adjusted close: flags 100% of conviction picks and 1% of normal ones, agreement 99.4%. This is slightly the better match, so the backend most likely uses adjusted closes; the choice barely matters.
- Predictive power of the exact flag (flagged vs rest, excess return over SPY per month):
  - Raw, all: 3.1% (n 48) vs 3.6% (n 486), t -0.28. Raw, 2023+: 4.0% vs 2.7%, t 0.42.
  - Adjusted, all: 3.4% (n 46) vs 3.5% (n 488), t -0.11. Adjusted, 2023+: 4.2% vs 2.7%, t 0.45.

Conclusion: the rebuild reproduces the conviction flag almost exactly, and the flag does not predict excess return in any period (|t| < 0.5). This closes the A/D conviction thread. The 4x weight stays only because removing it barely changes the mix (37.3 to 36.8 CAGR, Sharpe unchanged).

## 2026-12-15: Flagship picks without price bars (flagship_nobars.py)

The earlier "about 90 picks missing" was wrong. Only 39 of the 625 picks (6.2%) have no bars in the engine cache: 16 of 270 tickers. They are 12 TSX names (CCO, CS, EFR, ERO, FM, HBM, IVN, LSPD, LUN, MDA, NXE, WFG) and 4 renamed or delisted `_old` tickers (AD, ETH, LMNX, XONE). The rest of the gap in the A/D tests (534 to 543 picks used) came from the history-length requirement, not from missing bars.

- Missing share by year ranges from 3% to 13%, with no trend.
- Picks with bars: n 586, conviction share 0.08, mean excess 3.4%/month, median 0.8%, median daily volume $32.3M, median cap $2.03B, weight share 0.94.
- Picks without bars: n 39, conviction share 0.05, mean excess 2.6%/month, median 0.9%, median daily volume $10.8M, median cap $1.90B, weight share 0.06.
- Difference in mean excess: t -0.28.

The empty `backend/seq_fundamental_study.py` has been empty since the baseline commit (2026-08-10); 90 backend `.py` files are empty. It was not wiped by recent work.

Conclusion: dropping these picks does not bias the A/D tests (same returns). The one exposure is cost: the 0.38% half-spread estimate excluded them, and they are a third as liquid and mostly TSX names. At a 6% weight share, even a doubled spread on them adds about 0.02% per trade to the book average, which is negligible.

## 2026-12-15: Spreads on the TSX flagship picks (flagship_spread_tsx.py)

The 12 TSX picks have no Polygon bars, so the 0.38% half-spread estimate left them out. I reran the same Abdi-Ranaldo estimator (21 sessions before each trade, weighted by turnover) on EODHD daily bars for those names. Prices and dollar volume are in CAD.

- 57 pick trades, 12 tickers, 46 months.
- Full spread: median 0.41%, mean 0.67%, turnover-weighted mean 0.60%.
- Half spread (cost per traded dollar), turnover-weighted: 0.30%, below the 0.38% for the US picks.
- Daily dollar volume: median CAD 13.2M, 10th percentile CAD 6.88M.
- Trade size as a share of day volume: median 0.057% for a $60k sleeve, 0.188% for $200k (90th percentile 0.413%).
- By year the half spread ranges from 0.00% (2016, n 2) to 0.58% (2019, n 2). It never exceeds 0.6%.

Conclusion: the TSX names are no more expensive to trade than the US picks, so the all-in 0.38% cost assumption stands and the 80/20 mix estimate (37.1 / 2.17 / -9.5) is unchanged.

## 2026-12-15: Held-shares bull put on 15:30-15:55 quotes (wheel_held_spread_1545.py)

The current best wheel candidate is the bull put 0.10/0.02 x2 on every day the wheel holds shares. Its backtest already uses real ThetaData closing bid/ask quotes, not modelled prices. This test reprices the same 142 spreads (same strikes and expiry) at the 5-minute NBBO at 15:30, 15:45 and 15:55 ET, which is when we would actually sell. The short leg fills at the bid and the long leg at the ask, each worse by 0.25 of its spread.

- Backtest on closing quotes: 36.61% CAGR / Sharpe 1.93 / DD -8.89, 142 spreads. The closing credit averages $0.525/share (median $0.469), worth 5.25% of equity per year.
- 15:30: credit $0.575, +$0.050 vs close (median +$0.033); equity effect +0.51%/yr.
- 15:45: credit $0.563, +$0.038 (median +$0.024); +0.37%/yr.
- 15:55: credit $0.540, +$0.015 (median +$0.010); +0.17%/yr.
- The credit is zero or negative on only 1% of spreads at each time.

Conclusion: real intraday quotes give slightly more credit than the closing quote, so the backtest is, if anything, conservative by about 0.4 CAGR at 15:45. The candidate survives the real-quote check. Caveat: the strikes were picked by delta at the close; at 15:45 the same delta can land on a neighbouring strike. Still not adopted; it needs the user's confirmation.

## 2026-12-15: Held-shares bull put, strikes re-picked by delta at 15:30-15:55 (wheel_held_spread_repick.py)

This follows up the fill-time check. There, the close-picked strikes were kept; here, both strikes are picked again by delta on the 5-minute NBBO (0.10 short, 0.02 long, Black-Scholes delta from the mid implied volatility at the 5-minute QQQ spot). The expiry is the same, the spread is held to expiry and settled at intrinsic, with slip 0.25 of each leg's spread. Per-spread P&L is compared with the close-picked spread over the same 142 trades.

- Backtest on closing quotes: 36.61 / 1.93 / -8.89. The close pick makes +$0.423/share per spread on average, worth +4.25% of equity per year.
- 15:30: n 141, same strikes as the close pick on 21%; P&L +$0.456 vs +$0.424 (diff +$0.032, median +$0.020); equity +4.48%/yr vs +4.22%/yr.
- 15:45: n 141, same strikes 18%; P&L +$0.452 vs +$0.424 (diff +$0.028, median +$0.023); +4.44%/yr vs +4.22%/yr.
- 15:55: n 140, same strikes 31%; P&L +$0.431 vs +$0.427 (diff +$0.004); +4.24%/yr vs +4.23%/yr.

Conclusion: re-picking by delta at 15:45 changes the strikes on most days but not the result. The spread earns about 0.2 percentage points a year more than the close-quote backtest. The candidate (bull put 0.10/0.02 x2 on held days) holds up on executable intraday quotes. It is not adopted and needs the user's confirmation.

## 2026-12-15: held-shares bull put re-picked at 15:45, marked to market daily

Script: `engine/experiments/wheel_held_spread_1545_mtm.py`. The bull put 0.10/0.02 x2 on held days, with strikes re-picked by delta on the 15:45 NBBO, is now marked at the closing mid every day through expiry, not only priced at entry and expiry. The same loop is rebuilt with the close-picked strikes as the reference. Expiry settles at intrinsic. Fees are 0.65 per contract per leg at entry and per ITM leg at expiry; slip 0.25. No loan interest on losses, in either version.

- The rebuild reproduces path(): close version 36.63 / 1.94 / -8.90 (path() 36.61 / 1.93 / -8.89). Edge +7.54, IS +10.13, OOS +5.94.
- 15:45 re-pick: 36.91 / 1.95 / -8.85. Edge +7.99, IS +9.14, OOS +6.51. Only 1 of 142 entries lacked a 15:45 quote and used the close trade.
- Plain wheel on the same frame: 31.29 / 1.83 / -9.56.

Verdict: selling at 15:45 adds about +0.3 CAGR and +0.01 Sharpe with the same drawdown. The OOS half gains, the IS half loses a little. The candidate holds with daily marks; it is still not adopted and needs the user's confirmation.

## 2026-12-15: held-shares bull put, early exits

Script: `engine/experiments/wheel_held_spread_exits.py`. The bull put 0.10/0.02 x2 on all held days (fee 0.65, slip 0.25) is tested with path()'s early exits. take50 closes once the short put's mid is half its entry bid, and a new spread can then be sold. stopN closes both legs once QQQ closes N% under the entry close, then sits out until the old expiry.

- Plain wheel: 31.29 / 1.83 / -9.56.
- Hold to expiry: 36.61 / 1.93 / -8.89, edge +7.55 (IS +10.33, OOS +5.93), 142 spreads.
- take50: 35.87 / 1.75 / -15.11, edge -8.26 (IS -14.15, OOS -9.89), 362 spreads. Re-selling after the profit take adds risk and almost doubles the drawdown.
- stop2: 32.62 / 1.80 / -12.39, edge -4.86 (IS -10.70, OOS +3.69).
- stop3: 34.11 / 1.85 / -11.23, edge -0.94 (IS -4.50, OOS +4.61).
- stop5: identical to holding to expiry; it never triggered.

Verdict: no early exit helps. Stops sell after the drop and miss the bounce; take50 trades more and raises the drawdown. Hold to expiry stays.

## 2026-12-15: held-shares bull put, target DTE

Script: `engine/experiments/wheel_held_spread_dte.py`. The bull put 0.10/0.02 x2 on all held days (fee 0.65, slip 0.25) is run with the target DTE varied from 3 to 14. Plain wheel: 31.29 / 1.83 / -9.56.

| DTE | CAGR / Sharpe / DD | edge | IS | OOS | spreads |
|---|---|---|---|---|---|
| 3 | 36.00 / 1.91 / -13.75 | -4.45 | +7.36 | -5.16 | 227 |
| 7 | 36.61 / 1.93 / -8.89 | +7.55 | +10.33 | +5.93 | 142 |
| 8 | 37.14 / 1.99 / -10.94 | +2.70 | +10.38 | +2.30 | 119 |
| 9 | 36.53 / 1.93 / -11.23 | +1.49 | +10.32 | +0.43 | 110 |
| 10 | 37.51 / 1.98 / -8.49 | +9.70 | +10.20 | +8.81 | 102 |
| 11 | 34.84 / 1.79 / -13.97 | -6.19 | -7.03 | -6.60 | 89 |
| 12 | 36.03 / 1.88 / -13.97 | -4.99 | +10.32 | -6.10 | 89 |
| 14 | 35.35 / 1.84 / -12.51 | -2.41 | -8.50 | +7.32 | 80 |

Verdict: CAGR is flat at 35-37.5 across DTEs. The edge swings with which single loss lands in the drawdown, so it is noise. DTE 10 is an island: 9 and 11 are far worse. Keep 7 DTE, matching the wheel's puts.

## 2026-12-15: held-shares bull put and the earnings block

Script: `engine/experiments/wheel_held_spread_earn.py`. The wheel sells no new put inside its mega-cap earnings block. This test applies the same block to the bull put 0.10/0.02 x2 on held days (fee 0.65, slip 0.25). 255 of the 807 held days fall in the block. Plain wheel: 31.29 / 1.83 / -9.56.

- All held days: 36.61 / 1.93 / -8.89, edge +7.55 (IS +10.33, OOS +5.93), 142 spreads.
- Skip the earnings block: 34.76 / 1.88 / -8.86, edge +5.79 (IS +8.71, OOS +3.85), 106 spreads.
- Earnings block only: 31.84 / 1.77 / -17.69, edge -19.21 (IS +3.27, OOS -19.11), 60 spreads.

Verdict: skipping the block gives up 1.85 CAGR with the same drawdown, so the spread keeps selling through earnings. Its premium there is still positive on net. The earnings-only run alone has a -17.69 drawdown, worse than all held days together. A possible cause, not verified: dropping days changes which days a new spread starts on, so one bad trade can land in a different week. If so, that sensitivity would also explain the jumpy DTE table.

## 2026-12-15: held-shares bull put, fragility to which days start a spread

Script: `engine/experiments/wheel_held_spread_subsample.py`. Same bull put 0.10/0.02 x2 (fee 0.65, slip 0.25), but each of 12 seeded draws drops a random 10% of held days. That changes which days start a spread (135-140 spreads vs 142). Plain wheel: 31.29 / 1.83 / -9.56; full candidate: 36.61 / 1.93 / -8.89, edge +7.55.

- CAGR is stable: 34.58 to 37.20 in every draw, always above the plain wheel.
- Sharpe ranges from 1.81 to 1.97; median about 1.94.
- Drawdown is not stable. Nine draws stay between -8.43 and -10.72. Three reach -14.76 to -16.38 (seeds 5, 6, 8), with edge -13.23, -6.80 and -7.70.
- Edge is therefore positive in 9 of 12 draws (+1.44 to +9.51) and negative in 3.

Verdict: the +3 to +6 CAGR from the spread is robust. The -8.89 drawdown of the headline run is partly luck in entry timing: about one path in four has a -15% to -16% drawdown, worse than the plain wheel's -9.56. This supports the earlier guess about the earnings-only and DTE tables, where single entries swung the drawdown. Live expectations for the candidate: drawdown about -9 to -16, not -8.9.

## 2026-12-15: held-shares bull put, size vs the bad-draw drawdown

Script: `engine/experiments/wheel_held_spread_size.py`. The bull put 0.10/0.02 (fee 0.65, slip 0.25) at size k = 1 / 1.5 / 2 per 100 shares of equity. It runs on all held days and on the three 10%-dropped masks that hit -15% drawdowns (seeds 5, 6, 8). Plain wheel: 31.29 / 1.83 / -9.56.

| mask | k 1 | k 1.5 | k 2 |
|---|---|---|---|
| all held | 33.94 / 1.89 / -8.78, edge +5.26 | 35.27 / 1.91 / -8.49, edge +7.45 | 36.61 / 1.93 / -8.89, edge +7.55 |
| seed 5 | 32.94 / 1.84 / -13.00, edge -5.88 | 33.76 / 1.83 / -14.70, edge -9.19 | 34.58 / 1.83 / -16.38, edge -13.23 |
| seed 6 | 33.83 / 1.86 / -11.71, edge -2.23 | 35.11 / 1.87 / -13.25, edge -4.25 | 36.38 / 1.88 / -14.79, edge -6.80 |
| seed 8 | 33.37 / 1.83 / -11.65, edge -2.56 | 34.39 / 1.82 / -13.15, edge -4.75 | 35.41 / 1.81 / -14.76, edge -7.70 |

Verdict: smaller size does not remove the tail. Even at k 1 the bad draws reach -11.7 to -13.0, worse than the plain wheel's -9.56; each step of 0.5 in k adds about 1.5 points of drawdown. On the bad draws, Sharpe is 1.81 to 1.88, roughly flat against the plain wheel's 1.83, and the edge is negative at every size. The spread adds CAGR (+1.6 to +5.3) at every size, but it is a CAGR-for-tail trade, not a Sharpe gain. Under the Sharpe-first preference it stays a candidate only.

## 2026-12-15: held-shares bull put, narrower wing

Script: `engine/experiments/wheel_held_spread_width.py`. The long leg moves from 0.02 to 0.05 delta, which caps each spread's loss, at size k 2 and 3 (fee 0.65, slip 0.25). It runs on all held days and on the three bad 10%-dropped masks (seeds 5, 6, 8). Plain wheel: 31.29 / 1.83 / -9.56. Reference 0.10/0.02 k 2: all 36.61 / 1.93 / -8.89, bad draws -14.76 to -16.38.

| mask | 0.10/0.05 k 2 | 0.10/0.05 k 3 |
|---|---|---|
| all held | 34.24 / 1.87 / -8.59, edge +6.16 | 35.72 / 1.89 / -9.53, edge +4.55 |
| seed 5 | 33.19 / 1.82 / -12.87, edge -5.34 | 34.13 / 1.81 / -14.51, edge -8.32 |
| seed 6 | 34.03 / 1.85 / -13.78, edge -6.51 | 35.39 / 1.84 / -16.29, edge -12.18 |
| seed 8 | 33.09 / 1.79 / -13.77, edge -7.42 | 33.96 / 1.76 / -16.28, edge -13.58 |

Verdict: the narrower wing is worse than the 0.02 wing at every matched point. At k 2 it gives up 2.4 CAGR and the bad draws still reach -12.9 to -13.8. At k 3 it matches the 0.02 wing's tail with less CAGR. A capped wing barely changes the bad-draw drawdowns, which suggests they are not single-spread blowups. Possible causes, not verified here: the 0.02 wing rarely pays out while the 0.05 wing costs premium every week, and spread losses land in the same weeks as the shares fall. Keep 0.10/0.02.

## 2026-12-16: held-shares bull put, where the drawdown comes from

Script: `engine/experiments/wheel_held_spread_tail.py`. For the bull put 0.10/0.02 x2 it computes each spread's expiry P&L at intrinsic, with entry at the close bid/ask and slip 0.25. It counts how often each leg ends ITM. Inside the candidate's max-drawdown window it compares the candidate with the plain wheel and sums the spreads expiring there. Masks: all held days, and bad draw seed 5.

- All held days, 36.61 / 1.93 / -8.89: 142 spreads, short leg ITM at expiry 4 times, long 0.02 leg ITM 0 times. Worst spreads -3.22%, -2.55% and -0.35% of equity. Max-drawdown window 2024-04-11 to 2024-04-19: candidate -8.89%, plain wheel -5.74% over the same days. One spread expired in the window, at -3.22%.
- Seed 5, 34.58 / 1.83 / -16.38: 139 spreads, short ITM 5, long ITM 0. Worst spreads -6.64%, -3.22% and -2.86%. Max-drawdown window 2024-07-10 to 2025-04-08, the plain wheel's own max-drawdown window: candidate -16.38%, plain wheel -9.56%. 11 spreads expired in it, summing -7.43% of equity.

Verdict on the two guesses from the narrower-wing entry:
- The 0.02 wing never ended in the money at expiry, in either mask. It acts only as a margin cap and a mark-to-market buffer. This is consistent with the 0.05 wing just costing more premium.
- The spread losses do pile into the wheel's own drawdowns. In seed 5 they add -7.4% on top of the wheel's -9.6% during the 2024-07 to 2025-04 fall. Most of that comes from one spread at -6.6%. So the bad-draw tail is mostly one bad spread in a falling market: the drawdown depends on whether a spread is open in that crash week.
- This partly contradicts the earlier reading that the bad draws are "not single-spread blowups". Why the 0.05 wing barely helped that draw was not checked.

## 2026-12-16: held-shares bull put, skipped while the wheel is in drawdown

Script: `engine/experiments/wheel_held_spread_ddgate.py`. The bull put 0.10/0.02 x2 (fee 0.65, slip 0.25) is not sold while the plain wheel's equity is more than 3% or 5% under its running peak at that close. The tail study showed the bad draw's loss came from spreads inside the wheel's own drawdown. Runs on all held days and the bad masks (seeds 5, 6, 8). Plain wheel: 31.29 / 1.83 / -9.56. Ungated reference: all 36.61 / 1.93 / -8.89, edge +7.55; seeds 5/6/8 DD -16.38 / -14.79 / -14.76.

| mask | skip DD > 3% | skip DD > 5% |
|---|---|---|
| all held | 35.83 / 1.92 / -8.88, edge +6.79 (IS +7.12, OOS +5.60) | 36.19 / 1.93 / -8.88, edge +7.15 (IS +8.54, OOS +6.09) |
| seed 5 | 36.48 / 1.95 / -8.78, edge +7.79 | 36.52 / 1.92 / -10.88, edge +2.23 |
| seed 6 | 34.32 / 1.81 / -14.55, edge -8.25 | 34.80 / 1.82 / -14.55, edge -7.77 |
| seed 8 | 33.88 / 1.76 / -14.55, edge -8.69 | 35.37 / 1.82 / -14.55, edge -7.20 |

Verdict: the gate fixes only the draw it was built from (seed 5, the 2024-07 to 2025-04 fall). Seeds 6 and 8 still reach -14.55 with negative IS edge, so their tail sits in a different episode, which the gate does not catch. That episode was not identified here. On all held days the gate costs 0.4 to 0.8 CAGR for no drawdown change. Not adopted. The gate is fitted to one observed episode, so the seed 5 improvement is not evidence.

## 2026-12-16: held-shares bull put, the drawdown behind bad draws 6 and 8

Script: `engine/experiments/wheel_held_spread_tail.py`, rerun on the bad masks seeds 6 and 8. The seed loop now reads (6, 8); the earlier entry used (None, 5).

- Seed 6, 36.38 / 1.88 / -14.79: 139 spreads, short ITM 3, long 0.02 leg ITM 0. Worst spread -5.98% of equity; the next worst are about 0. Max-drawdown window 2020-09-02 to 2020-09-23: candidate -14.79%, plain wheel -8.64% over the same days. 2 spreads expired in the window, summing -5.67%.
- Seed 8, 35.41 / 1.81 / -14.76: 137 spreads, short ITM 5, long ITM 0. Worst spreads -5.98%, -2.21% and -1.45%. Window 2020-09-02 to 2020-09-17: candidate -14.76%, plain wheel -8.24%. 1 spread expired in it, at -5.98%.

Verdict: the second episode is the September 2020 tech selloff, which started from the 2020-09-02 top. In both draws one spread lost -5.98% of equity on top of the wheel's own -8.2% to -8.6%. The full mask happens not to hold that spread then. Together with seed 5 (one -6.6% spread, 2025-04), every bad draw is the same shape: one spread at about -6% of equity opened just before a fast drop, stacked on the wheel's own fall. At k 2, that is the per-trade worst case seen; the 0.02 wing never pays at expiry. The drawdown gate missed 2020-09; the check below (wheel_held_spread_worst) confirms the wheel was at a new peak when that spread was sold. A live adopter should expect a roughly -6% spread loss in a sharp selloff, landing in the same days as the wheel's own drop.

## 2026-12-16: held-shares bull put, the worst trades themselves

Script: `engine/experiments/wheel_held_spread_worst.py`. It lists the two worst spreads in bad masks seeds 5 and 8, with the plain wheel's drawdown at entry and QQQ's 5-day move into entry.

- Seed 5, -6.64%: entry 2024-07-31 at spot 471.07, short 451 / long 434, credit 0.59, expiry 2024-08-07 at 434.77. Wheel drawdown at entry -7.06%; QQQ +1.66% over the prior 5 days.
- Seed 5, -3.22%: entry 2024-04-11 at 445.37, short 431 / long 412, credit 0.42, expiry 2024-04-18 at 423.41. Wheel DD -0.21%; QQQ +2.30% over 5 days.
- Seed 8, -5.98%: entry 2020-09-01 at 299.92, short 280 / long 258, credit 0.57, expiry 2020-09-11 at 270.45. Wheel DD 0.00%, a new peak; QQQ +4.92% over 5 days.
- Seed 8, -2.21%: entry 2026-07-22 at 705.35, short 670 / long 655, credit 0.49, expiry 2026-07-29 at 661.73. Wheel DD -5.22%; QQQ -1.73% over 5 days.

Verdict: the wheel-drawdown gate's behaviour is now explained. It blocked the 2024-07-31 spread (wheel already -7%), which is why it fixed seed 5. It could not block 2020-09-01, sold at a new wheel peak. Three of the four worst entries followed a QQQ rise over 5 days, the largest +4.92%. Four trades are far too few to build a gate on that, so no run-up gate is proposed. The two largest losses are QQQ falls of 7.7% and 9.8% to expiry through short strikes 4.3% and 6.6% out of the money; the two smaller ones are falls of 4.9% and 6.2% through strikes 3.2% and 5.0% out. Credits of 0.42 to 0.59 cannot cover such moves.

## 2026-12-16: held-shares bull put sized by realized vol

Script: `engine/experiments/wheel_held_spread_volsize.py`. The bull put 0.10/0.02 (fee 0.65, slip 0.25) is sized at entry by QQQ's 20-day realized vol relative to its expanding median (no look-ahead), clipped to k 0.5-4. "Low vol big": k = 2 x median / RV. "High vol big": k = 2 x RV / median. Runs on all held days and bad masks seeds 5, 6, 8. Plain wheel: 31.29 / 1.83 / -9.56. Fixed k 2 reference: all 36.61 / 1.93 / -8.89 (edge +7.55); seeds 5/6/8 34.58 / 1.83 / -16.38, 36.38 / 1.88 / -14.79 and 35.41 / 1.81 / -14.76 (from wheel_held_spread_subsample).

| mask | low vol big | high vol big |
|---|---|---|
| all held | 36.47 / 1.90 / -10.83, edge +2.29 (IS +11.16, OOS +0.70) | 37.16 / 1.95 / -8.43, edge +9.52 (IS +10.19, OOS +8.14) |
| seed 5 | 34.55 / 1.79 / -15.91, edge -12.00 | 34.92 / 1.85 / -17.08, edge -14.65 |
| seed 6 | 36.70 / 1.84 / -16.99, edge -12.64 | 36.73 / 1.91 / -13.25, edge -2.61 |
| seed 8 | 35.49 / 1.76 / -16.90, edge -13.63 | 35.81 / 1.85 / -13.34, edge -3.74 |

Verdict: "low vol big" is worse everywhere; whether the worst spreads (2020-09-01, 2024-07-31) were sold at low realized vol was not checked. "High vol big" is a small, consistent improvement over fixed k 2. Sharpe is up 0.02 to 0.04 on all four masks, and CAGR up 0.3 to 0.6. Drawdown improves on all held days and seeds 6 and 8 (-13.3 vs -14.8), but is worse on seed 5 (-17.08 vs -16.38). This is a lead for the candidate's sizing, not a fix for the tail: seed 5 still shows a -17% path. Not adopted; the candidate itself still needs the user's confirmation.

## 2026-12-16: realized-vol sizing of the held bull put, the other 9 random draws

Script: `engine/experiments/wheel_held_spread_volsize.py`, second run. Only "high vol big" (k = 2 x RV / expanding median, clipped 0.5-4) runs, on seeds 0-4, 7, 9, 10 and 11; the first run covered all held days and seeds 5, 6, 8. Each row is high vol big, then in brackets fixed k 2 for the same seed (from wheel_held_spread_subsample).

- Seed 0: 37.09 / 1.93 / -8.81, edge +8.28 (fixed 37.20 / 1.94 / -9.12, +7.38)
- Seed 1: 37.02 / 1.94 / -8.43, edge +9.38 (36.72 / 1.93 / -8.89, +7.66)
- Seed 2: 35.92 / 1.89 / -9.83, edge +4.01 (35.38 / 1.86 / -10.72, +1.44)
- Seed 3: 36.49 / 1.90 / -8.81, edge +7.68 (36.19 / 1.88 / -9.12, +6.37)
- Seed 4: 36.96 / 1.95 / -9.12, edge +7.15 (36.64 / 1.94 / -9.35, +6.05)
- Seed 7: 36.88 / 1.94 / -9.02, edge +7.39 (36.84 / 1.94 / -9.26, +6.56)
- Seed 9: 37.00 / 1.95 / -9.02, edge +7.51 (37.11 / 1.97 / -9.26, +6.83)
- Seed 10: 37.38 / 1.97 / -8.43, edge +9.74 (37.15 / 1.97 / -8.43, +9.51)
- Seed 11: 37.25 / 1.96 / -8.43, edge +9.62 (36.82 / 1.95 / -8.89, +7.77)

Verdict: on these 9 draws the edge is higher in all 9, and the drawdown is lower or equal in all 9. Sharpe is up in 5, equal in 2 and down 0.01-0.02 in 2. Across all 13 masks, high vol big beats fixed k 2 on edge in 12; the exception is seed 5 (-17.08 vs -16.38). The gain is small: Sharpe about +0.01 to +0.04, drawdown about 0.2 to 1.5 points better. A consistent but modest refinement, which would replace k 2 if the candidate is ever adopted. Not adopted; the candidate still needs the user's confirmation.

## 2026-12-16: final wheel with put leverage set by realized vol

Script: `engine/experiments/wheel_lev_rv.py`. The final wheel's put leverage (`lev` Series) is set each day by QQQ's 20-day realized vol relative to its expanding median, either the ratio ("high vol more") or its inverse ("low vol more"), clipped to 1.0-1.5x, 0.75-1.5x or 1.0-2.0x. It is compared with constant leverage at the same average, interpolated on the frontier. Columns: all | IS to 2023 | OOS 2024+, CAGR / Sharpe / max DD.

Constant leverage: 1.0x 31.28 / 1.83 / -9.56; 1.1x 34.56 / 1.81 / -11.00; 1.2x 37.22 / 1.80 / -12.28; 1.3x 40.32 / 1.79 / -13.71; 1.5x 46.93 / 1.77 / -16.05; 2.0x 62.36 / 1.75 / -21.81.

| rule | avg lev | all | IS | OOS | frontier at avg |
|---|---|---|---|---|---|
| high vol more 1.0-1.5 | 1.18 | 39.81 / 1.70 / -12.50 | 44.29 / 1.76 / -12.11 | 35.03 / 1.66 / -12.50 | 36.56 / 1.80 / -11.96 |
| high vol more 0.75-1.5 | 1.09 | 38.09 / 1.68 / -12.19 | 42.14 / 1.72 / -11.99 | 33.71 / 1.65 / -12.19 | 34.18 / 1.81 / -10.84 |
| high vol more 1.0-2.0 | 1.24 | 44.08 / 1.64 / -15.35 | 51.27 / 1.67 / -15.35 | 36.07 / 1.67 / -12.79 | 38.60 / 1.79 / -12.91 |
| low vol more 1.0-1.5 | 1.14 | 33.64 / 1.81 / -12.08 | 35.95 / 1.91 / -11.17 | 31.60 / 1.73 / -12.08 | 35.56 / 1.80 / -11.49 |
| low vol more 0.75-1.5 | 1.04 | 28.33 / 1.85 / -10.10 | 29.53 / 1.96 / -9.72 | 27.63 / 1.76 / -10.10 | 32.44 / 1.82 / -10.07 |
| low vol more 1.0-2.0 | 1.16 | 33.62 / 1.81 / -12.12 | 35.92 / 1.90 / -11.31 | 31.61 / 1.73 / -12.12 | 36.26 / 1.80 / -11.82 |

Verdict: refuted on Sharpe. "High vol more" beats the frontier's CAGR by 3.3 to 5.5 points, but Sharpe falls to 1.64-1.70 (frontier 1.79-1.81) and the drawdown is deeper. The CAGR gain is mostly IS (2020-2022). OOS, high vol more 1.0-1.5 makes 35.03 at Sharpe 1.66, against constant 1.2x OOS 35.16 at 1.73. "Low vol more" loses 2 to 4 CAGR against the frontier at about the same Sharpe. Unlike the held spread, the wheel's own puts gain nothing from vol sizing under the Sharpe-first rule.

## 2026-12-16: box-spread financing for the leveraged wheel

Script: `engine/experiments/wheel_box_borrow.py`. The final wheel at 1.0/1.2/1.5/2.0x put leverage, with the negative cash balance charged at the rate plus 1.5% or 1.0% (IBKR-style margin) or plus 0.4% (an SPX box-spread loan, before box commissions). Columns: all | IS to 2023 | OOS 2024+, CAGR / Sharpe / max DD.

| lev | +1.5% | +1.0% | box +0.4% |
|---|---|---|---|
| 1.0x | 31.28 / 1.83 / -9.56 | 31.28 / 1.83 / -9.56 | 31.28 / 1.83 / -9.56 |
| 1.2x | 37.20 / 1.80 / -12.31 | 37.22 / 1.80 / -12.28 | 37.26 / 1.80 / -12.24 |
| 1.5x | 46.87 / 1.76 / -16.16 | 46.93 / 1.77 / -16.05 | 47.01 / 1.77 / -16.01 |
| 2.0x | 62.06 / 1.74 / -21.95 | 62.36 / 1.75 / -21.81 | 62.74 / 1.75 / -21.81 |

OOS at 2.0x: 56.62 / 56.93 / 57.44.

Verdict: no use. At 1.0x the borrow rate changes nothing, so the wheel never goes into negative cash. At 1.5x, box financing adds 0.14 CAGR over +1.5% margin, and at 2.0x it adds 0.68. Sharpe moves by at most 0.01. A likely reason is that leverage here is mostly put margin, and cash goes negative only after assignment above 1.0x; this is not verified. Box financing is not worth the extra trades at the leverage the wheel runs.

## 2026-12-16: held-shares spread by QQQ day direction

Script: `engine/experiments/wheel_held_spread_updown.py`. Bull put 0.10/0.02 on held days, sold only after QQQ down days (close below the prior close), only after up days, or sized 3 / 1 per 100 shares by day direction (and the reverse). Edge = CAGR minus the constant-leverage frontier at the same max DD. Plain wheel 31.29 / 1.83 / -9.56.

| rule | CAGR / Sharpe / DD | edge all | IS | OOS |
|---|---|---|---|---|
| all held days, 2 per 100 | 36.61 / 1.93 / -8.89 | +7.55 | +10.33 | +5.93 |
| down days only, 2 | 35.53 / 1.93 / -9.80 | +3.69 | +2.50 | +3.89 |
| up days only, 2 | 35.11 / 1.85 / -16.86 | -13.91 | +8.74 | -14.15 |
| down 3 / up 1 | 36.27 / 1.94 / -8.43 | +8.64 | +9.66 | +7.01 |
| down 1 / up 3 | 36.92 / 1.91 / -10.43 | +3.65 | +10.93 | +2.49 |

Down days are the better day to sell. Up-day-only selling carries a -16.86 drawdown, and its edge turns negative OOS (IS +8.74, OOS -14.15). Selling 3 after down days and 1 after up days beats fixed 2 on edge (+8.64 vs +7.55) and on OOS edge (+7.01 vs +5.93), with Sharpe 1.94 vs 1.93 and DD -8.43 vs -8.89. Its IS edge is lower (9.66 vs 10.33). This is a small gain, chosen after looking at the data. Candidate refinement, same footing as the vol sizing; not adopted.

## 2026-12-16: held-spread day-direction tilt, other splits and subsample check

Script: `engine/experiments/wheel_held_spread_updown2.py`. Same bull put 0.10/0.02 on held days. Plain wheel 31.29 / 1.83 / -9.56; fixed 2 per 100 shares 36.61 / 1.93 / -8.89, edge +7.55 (OOS +5.93); down 3 / up 1 36.27 / 1.94 / -8.43, edge +8.64 (OOS +7.01).

| rule | CAGR / Sharpe / DD | edge | IS | OOS |
|---|---|---|---|---|
| down 2.5 / up 1.5 | 36.44 / 1.94 / -8.43 | +8.81 | +9.99 | +6.95 |
| down 4 / up 0 | 35.91 / 1.94 / -8.70 | +7.47 | +8.96 | +7.11 |
| down 3 / up 0.5 | 35.51 / 1.93 / -8.43 | +7.88 | +8.69 | +6.46 |
| down 3 / up 1 x vol ratio | 36.73 / 1.96 / -8.43 | +9.09 | +9.50 | +8.03 |

Twelve subsamples, each dropping a random 10% of held days (seeds 0-11). Edge, fixed 2 vs down 3 / up 1:

| seed | fixed 2 | tilt |
|---|---|---|
| 0 | +7.38 (DD -9.12) | +3.11 (DD -10.35) |
| 1 | +7.66 | +8.88 |
| 2 | +1.44 | +0.53 |
| 3 | +6.37 | +2.66 (DD -10.35) |
| 4 | +6.05 | +7.91 |
| 5 | -13.23 (DD -16.38) | -8.30 (DD -14.67) |
| 6 | -6.80 (DD -14.79) | +0.53 (DD -11.71) |
| 7 | +6.56 | +1.82 (DD -10.78) |
| 8 | -7.70 (DD -14.76) | -0.76 (DD -11.65) |
| 9 | +6.83 | +2.33 (DD -10.78) |
| 10 | +9.51 | +9.33 |
| 11 | +7.77 | +8.86 |

Verdict: the tilt is not robust. It wins in 6 of 12 subsamples and loses in 6. It softens the three bad draws (5, 6, 8: DD -14.7/-11.7/-11.7 vs -16.4/-14.8/-14.8). But in four ordinary draws (0, 3, 7, 9), it creates a new -10.4 to -10.8 drawdown, and edge falls by 4 to 5 points. On all held days it looks better only because of which days are in the sample. Splits 2.5/1.5 to 4/0 all land at edge +7.5 to +8.8, so no split stands out. Keep fixed 2 per 100 shares as the reference. The day-direction tilt is not a refinement to adopt. Up-day-only selling stays bad (previous entry).

## 2026-12-16: higher wheel put delta while vol is falling (user idea)

Script: `engine/experiments/wheel_delta_volfall.py`. Final wheel; put delta 0.25 or 0.30 on "vol falling" days, 0.20 otherwise. The reverse rule is the control. Edge = CAGR minus constant leverage at the same max DD (1.0x 31.28 / 1.83 / -9.56). Columns: all | IS to 2023 | OOS 2024+.

| falling = | rule | delta | all | edge | IS | OOS |
|---|---|---|---|---|---|---|
| RV20 < 5d ago (49% of days) | falling | 0.25 | 30.15 / 1.76 / -12.43 | -7.40 | 31.47 / 1.81 / -12.43 | 29.20 / 1.73 / -9.51 |
| | falling | 0.30 | 28.80 / 1.64 / -14.06 | -12.53 | 31.85 / 1.76 / -14.06 | 25.66 / 1.51 / -12.27 |
| | rising | 0.25 | 30.37 / 1.75 / -11.48 | -5.18 | 32.47 / 1.82 / -9.48 | 28.48 / 1.70 / -11.48 |
| | rising | 0.30 | 27.71 / 1.47 / -15.95 | -18.93 | 28.68 / 1.44 / -15.95 | 27.20 / 1.57 / -12.29 |
| RV5 < RV20 (58% of days) | falling | 0.25 | 29.94 / 1.72 / -12.38 | -7.50 | 31.60 / 1.78 / -12.38 | 28.56 / 1.68 / -11.32 |
| | falling | 0.30 | 27.52 / 1.55 / -14.25 | -14.33 | 31.19 / 1.71 / -14.25 | 23.63 / 1.37 / -11.88 |
| | rising | 0.25 | 31.19 / 1.80 / -9.79 | -0.61 | 32.70 / 1.87 / -9.30 | 30.04 / 1.76 / -9.79 |
| | rising | 0.30 | 29.93 / 1.58 / -15.46 | -15.35 | 32.20 / 1.62 / -15.46 | 27.81 / 1.57 / -11.92 |

Verdict: refuted. A higher delta while vol falls lowers CAGR and Sharpe and deepens the drawdown, and it gets worse from 0.25 to 0.30. The control loses too, so the higher delta itself hurts, whatever the vol direction. This matches the earlier dynamic-delta studies. A stricter "clearly falling" definition with deltas up to 0.50 follows below.

## 2026-12-16: held-spread sizing rules on the 12 subsamples

Script: `engine/experiments/wheel_held_spread_tiltfix.py`. Bull put 0.10/0.02 on held days, 12 subsample masks (seeds 0-11, 10% of held days dropped). Each rule is counted by how many seeds it beats fixed 2 per 100 shares on edge (all / IS / OOS), with mean and worst edge.

| rule | wins all / IS / OOS | mean edge all / IS / OOS | worst |
|---|---|---|---|
| fixed 2 | - | +2.65 / +5.22 / +4.15 | -13.23 |
| down 3 / up 1 x vol ratio | 6 / 5 / 5 | +3.31 / +7.75 / +3.09 | -7.37 |
| down 2.5 / up 1.5 | 7 / 5 / 5 | +3.02 / +6.54 / +3.72 | -10.79 |
| QQQ < -1% day: 3, else 2 | 12 / 12 / 12 | +3.47 / +5.72 / +4.94 | -11.59 |
| 5d down 3 / up 1 | 6 / 2 / 5 | +3.06 / +5.83 / +3.47 | -7.17 |
| 2 x vol ratio | 11 / 5 / 11 | +4.15 / +6.45 / +5.13 | -14.65 |

"Big down day 3, else 2" beats fixed 2 in every seed, in both halves. By seed: 8.56, 8.18, 1.96, 7.51, 7.47, -11.59, -6.20, 7.02, -7.14, 7.48, 10.09, 8.27. The gain is small (mean +0.82 edge), and the three bad draws (5, 6, 8) stay bad, with DD -16.0 / -14.8 / -14.8. Caveats: it is the best of five rules tried, and the 12 subsamples share 90% of their days, so they are not independent tests. Candidate refinement; it needs the user's confirmation like the spread itself.

## 2026-12-16: wheel put delta up to 0.50 when vol is clearly falling (user idea)

Script: `engine/experiments/wheel_delta_volfall2.py`. Final wheel, with put delta 0.30 / 0.40 / 0.50 on "clearly falling" days and 0.20 otherwise. Definitions use close data only. A: RV20 at least 20% below its value 10 days ago. B: A and RV5 < RV20. C: VXN at least 15% below 10 days ago. D: VXN below its 20-day mean and VIX < VIX3M. E: Bollinger(20, 2) width at least 20% below 10 days ago. Constant 1.0x 31.28 / 1.83 / -9.56. Edge = CAGR minus constant leverage at the same max DD.

| def (days on) | delta | all | edge | IS | OOS |
|---|---|---|---|---|---|
| A (18%) | 0.30 | 30.92 / 1.79 / -9.89 | -1.11 | 32.98 / 1.87 / -9.20 | 29.07 / 1.71 / -9.89 |
| | 0.40 | 31.00 / 1.75 / -9.59 | -0.34 | 33.41 / 1.82 / -8.87 | 28.70 / 1.69 / -9.59 |
| | 0.50 | 31.22 / 1.73 / -10.32 | -1.78 | 33.30 / 1.79 / -8.64 | 29.33 / 1.68 / -10.32 |
| B (13%) | 0.30 | 30.86 / 1.78 / -10.21 | -1.90 | 32.86 / 1.86 / -9.14 | 29.08 / 1.71 / -10.21 |
| | 0.40 | 30.96 / 1.74 / -10.06 | -1.44 | 33.36 / 1.81 / -8.87 | 28.68 / 1.69 / -10.06 |
| | 0.50 | 31.17 / 1.72 / -10.46 | -2.14 | 33.25 / 1.79 / -8.64 | 29.30 / 1.67 / -10.46 |
| C (13%) | 0.30 | 29.33 / 1.71 / -9.88 | -2.68 | 31.27 / 1.78 / -9.88 | 27.60 / 1.66 / -9.09 |
| | 0.40 | 27.71 / 1.59 / -14.43 | -14.64 | 28.14 / 1.58 / -14.43 | 27.91 / 1.65 / -9.19 |
| | 0.50 | 27.86 / 1.59 / -12.17 | -9.14 | 28.67 / 1.60 / -12.17 | 27.57 / 1.63 / -9.15 |
| D (52%) | 0.30 | 28.78 / 1.66 / -12.11 | -8.10 | 32.57 / 1.83 / -10.63 | 24.76 / 1.47 / -12.11 |
| | 0.40 | 29.49 / 1.46 / -17.98 | -22.61 | 35.87 / 1.62 / -17.98 | 22.36 / 1.27 / -12.96 |
| | 0.50 | 29.50 / 1.44 / -18.61 | -24.27 | 35.33 / 1.57 / -18.61 | 23.02 / 1.28 / -13.23 |
| E (31%) | 0.30 | 30.04 / 1.73 / -9.96 | -2.14 | 31.16 / 1.74 / -9.87 | 29.37 / 1.75 / -9.96 |
| | 0.40 | 27.01 / 1.46 / -14.72 | -16.17 | 27.85 / 1.42 / -14.72 | 26.69 / 1.55 / -10.84 |
| | 0.50 | 29.83 / 1.52 / -13.63 | -10.33 | 32.88 / 1.56 / -13.63 | 26.73 / 1.51 / -12.34 |

Verdict: refuted. None of the 15 variants beats the 0.20 wheel on CAGR (best 31.22 vs 31.28), and every Sharpe is lower (1.44-1.79 vs 1.83). The best edge is A at 0.40 (-0.34). The broad calm-market filter D is the worst, at -8 to -24. The likely reason is that a higher delta sells closer to the money and gets assigned more often; this is not verified. Falling-vol detection does not rescue a higher put delta.

## 2026-12-16: wheel put delta 0.10-1.00 when vol is clearly rising, and 0.70/1.00 when clearly falling (user ideas)

Scripts: `engine/experiments/wheel_delta_volrise.py` (mirror of `wheel_delta_volfall2.py`) and `engine/experiments/wheel_delta_volfall3.py` (0.70 / 1.00 on the falling definitions). Rising definitions, close data only. A: RV20 at least 20% above 10 days ago. B: A and RV5 > RV20. C: VXN at least 15% above 10 days ago. D: VXN above its 20-day mean and VIX > VIX3M. E: Bollinger width at least 20% above 10 days ago. Delta is 0.20 on all other days. Constant 1.0x 31.28 / 1.83 / -9.56. Edge = CAGR minus constant leverage at the same max DD. Columns: all CAGR / Sharpe / DD, edge, IS, OOS.

Vol clearly rising:

```
A RV20 +20% / 10d: on 21% of days
  0.10  21.73 / 1.55 / -11.97 edge -14.84 |  19.90 / 1.74 /  -9.49 |  24.90 / 1.47 / -11.97
  0.15  22.02 / 1.58 / -11.65 edge -13.90 |  20.18 / 1.77 /  -9.21 |  25.19 / 1.51 / -11.65
  0.30  27.79 / 1.49 / -15.81 edge -18.46 |  28.29 / 1.44 / -15.81 |  27.90 / 1.60 / -11.54
  0.50  21.32 / 1.12 / -17.84 edge -30.40 |  23.21 / 1.17 / -17.84 |  19.60 / 1.09 / -14.48
  0.70  22.66 / 1.14 / -19.90 edge -34.57 |  25.61 / 1.19 / -19.90 |  19.62 / 1.10 / -13.03
  1.00  20.61 / 1.18 / -18.91 edge -33.97 |  21.09 / 1.15 / -18.91 |  20.53 / 1.26 / -13.84
B A and RV5 > RV20: on 14% of days
  0.10  22.33 / 1.60 / -11.47 edge -13.20 |  20.98 / 1.82 /  -9.37 |  24.82 / 1.50 / -11.47
  0.15  22.77 / 1.62 / -11.46 edge -12.75 |  21.09 / 1.83 /  -9.29 |  25.71 / 1.54 / -11.46
  0.30  29.64 / 1.58 / -15.85 edge -16.74 |  29.29 / 1.49 / -15.85 |  30.85 / 1.77 /  -9.48
  0.50  23.42 / 1.25 / -17.08 edge -26.27 |  24.89 / 1.27 / -17.08 |  22.26 / 1.27 / -13.18
  0.70  24.62 / 1.27 / -19.90 edge -32.61 |  24.98 / 1.21 / -19.90 |  24.88 / 1.40 / -11.47
  1.00  20.09 / 1.19 / -17.50 edge -30.72 |  19.96 / 1.13 / -17.50 |  20.90 / 1.33 / -12.83
C VXN +15% / 10d: on 14% of days
  0.10  23.55 / 1.73 / -11.13 edge -11.28 |  20.95 / 1.83 /  -9.02 |  27.75 / 1.71 / -11.13
  0.15  24.09 / 1.74 / -10.56 edge -9.45 |  21.15 / 1.83 /  -9.19 |  28.76 / 1.74 / -10.56
  0.30  29.89 / 1.64 / -10.24 edge -2.93 |  29.82 / 1.59 /  -9.36 |  30.79 / 1.75 / -10.24
  0.50  23.30 / 1.23 / -17.08 edge -26.39 |  24.00 / 1.24 / -17.08 |  23.08 / 1.25 / -12.33
  0.70  23.00 / 1.20 / -19.90 edge -34.23 |  22.98 / 1.18 / -19.90 |  23.72 / 1.25 / -12.96
  1.00  22.25 / 1.29 / -15.97 edge -24.46 |  22.20 / 1.28 / -15.97 |  23.04 / 1.32 / -12.82
D VXN > 20d mean + backwardation: on 6% of days
  0.10  24.67 / 1.75 /  -9.22 edge -6.60 |  21.27 / 1.84 /  -9.20 |  29.99 / 1.77 /  -9.22
  0.15  24.31 / 1.76 /  -9.26 edge -6.97 |  21.23 / 1.85 /  -9.20 |  29.16 / 1.77 /  -9.26
  0.30  31.23 / 1.73 / -10.18 edge -1.46 |  32.64 / 1.75 /  -9.36 |  30.21 / 1.75 / -10.18
  0.50  26.53 / 1.45 / -17.08 edge -23.16 |  27.89 / 1.50 / -17.08 |  25.52 / 1.43 / -11.32
  0.70  27.51 / 1.45 / -19.90 edge -29.71 |  29.17 / 1.50 / -19.90 |  26.15 / 1.42 / -12.15
  1.00  25.58 / 1.55 / -15.97 edge -21.13 |  28.17 / 1.66 / -15.97 |  23.00 / 1.44 / -12.26
E BB width +20% / 10d: on 33% of days
  0.10  20.75 / 1.63 / -10.88 edge -13.52 |  22.39 / 2.07 /  -7.65 |  19.36 / 1.31 / -10.88
  0.15  19.75 / 1.49 / -11.75 edge -16.36 |  22.79 / 2.00 /  -8.31 |  16.59 / 1.10 / -11.75
  0.30  30.80 / 1.68 / -13.03 edge -8.06 |  32.20 / 1.70 / -13.03 |  29.79 / 1.70 / -10.40
  0.50  23.57 / 1.20 / -22.88 edge -38.79 |  24.75 / 1.19 / -22.88 |  22.77 / 1.25 / -16.07
  0.70  20.88 / 1.04 / -23.74 edge -41.48 |  18.98 / 0.90 / -23.74 |  24.12 / 1.35 / -12.71
  1.00  19.29 / 1.09 / -20.86 edge -40.51 |  19.56 / 1.02 / -20.86 |  19.58 / 1.26 / -14.95
```

Vol clearly falling, 0.70 and 1.00 (0.30-0.50 in the entry above):

```
A RV20 -20% / 10d: on 18% of days
  0.70  30.06 / 1.60 / -11.87 edge -6.31 |  33.76 / 1.75 / -11.76 |  26.14 / 1.44 / -11.87
  1.00  30.08 / 1.64 / -11.73 edge -5.99 |  33.89 / 1.77 / -11.73 |  25.93 / 1.50 / -10.63
B A and RV5 < RV20: on 13% of days
  0.70  29.61 / 1.59 / -12.13 edge -7.31 |  33.67 / 1.74 / -11.76 |  25.24 / 1.41 / -12.13
  1.00  29.57 / 1.62 / -11.73 edge -6.50 |  33.70 / 1.75 / -11.73 |  25.03 / 1.47 / -10.32
C VXN -15% / 10d: on 13% of days
  0.70  25.19 / 1.37 / -17.26 edge -24.98 |  26.65 / 1.42 / -17.26 |  24.01 / 1.34 / -12.22
  1.00  24.88 / 1.42 / -16.61 edge -23.55 |  25.22 / 1.40 / -16.61 |  25.07 / 1.47 /  -9.94
D VXN < 20d mean + contango: on 52% of days
  0.70  27.40 / 1.33 / -18.68 edge -26.58 |  30.86 / 1.39 / -18.67 |  23.77 / 1.29 / -18.68
  1.00  23.12 / 1.25 / -19.06 edge -31.87 |  28.74 / 1.38 / -19.06 |  16.79 / 1.10 / -17.34
E BB width -20% / 10d: on 31% of days
  0.70  26.99 / 1.36 / -18.05 edge -25.28 |  31.14 / 1.44 / -18.05 |  22.51 / 1.27 / -12.49
  1.00  22.72 / 1.32 / -18.46 edge -30.67 |  27.13 / 1.40 / -18.46 |  17.75 / 1.25 / -10.92
```

Verdict: all 40 variants are refuted. None beats the 0.20 wheel on CAGR or Sharpe. The closest is D rising at 0.30 (31.23 / 1.73, edge -1.46).

- Lower delta (0.10 / 0.15) while vol rises gives up 7 to 11 CAGR. Its IS Sharpe is sometimes higher (E 0.10: 2.07 IS), but OOS is worse (1.31). Selling further out exactly when premium is richest costs more than it saves.
- Deltas of 0.50 and above cut CAGR to 19-31 and Sharpe to 1.04-1.64, with drawdowns to -24%.
- The fixed 0.20 delta stays.

## 2026-12-16: QQQ wheel chart page with tabs, the final wheel on IWM, and why the earnings skip earns more

Chart page: `engine/reports/qqq_wheel.html` is now the main QQQ wheel page. It is self-contained and built by `engine/reports/tabs_html.py`. It has three tabs:

| Tab | CAGR | Sharpe | Max DD |
|---|---|---|---|
| Live wheel (earnings skip, $1M start, no cap) | 32.2% | 1.82 | -10.0% |
| + held-shares bull put spread 0.10/0.02 x2 (cap 208,627) | 36.6% | 1.93 | -8.9% |
| No earnings skip ($1M start) | 29.1% | 1.53 | -13.8% |

`qqq_chart.py spread` builds the spread tab.

IWM (`engine/experiments/wheel_iwm_final.py`): the live wheel rules, 2020-03 to now.

```
cagr / sharpe / max dd | sortino | per year
QQQ wheel earnings skip  31.28 / 1.83 /  -9.56 | 2.92 | 2020 +58 2021 +17 2022 +27 2023 +27 2024 +13 2025 +36 2026 +39
QQQ wheel no skip        28.43 / 1.54 / -13.59 | 2.34 | 2020 +58 2021 +18 2022 +8 2023 +39 2024 +15 2025 +31 2026 +31
QQQ buy-hold            16.99 / 0.75 / -35.62 | 1.07 | 2020 +45 2021 +29 2022 -34 2023 +55 2024 +27 2025 +20 2026 +2
IWM wheel earnings skip   6.64 / 0.52 / -25.39 | 0.68 | 2020 -3 2021 +10 2022 -4 2023 +1 2024 +10 2025 +7 2026 +26
IWM wheel no skip        10.84 / 0.73 / -25.39 | 0.99 | 2020 +19 2021 +30 2022 -10 2023 +3 2024 +10 2025 +16 2026 +12
IWM buy-hold             8.14 / 0.43 / -34.35 | 0.61 | 2020 +30 2021 +15 2022 -23 2023 +16 2024 +11 2025 +11 2026 +3
```

- IWM stays far below QQQ, as in the earlier test.
- The mega-cap earnings skip hurts IWM.

Why the earnings skip earns more on QQQ (`engine/experiments/wheel_earn_why.py`). These are the puts of the no-skip wheel, split by whether they were sold inside a skip window.

```
outside    n 127 premium 0.41% of strike | QQQ to expiry mean -0.01% median +0.19% sd 3.07 | assigned 9% rolled 42% | ITM depth mean 0.27% | premium - ITM +0.14%
in window  n  53 premium 0.40% of strike | QQQ to expiry mean -0.38% median -0.20% sd 3.20 | assigned 15% rolled 43% | ITM depth mean 0.45% | premium - ITM -0.05%
total log gap no-skip minus skip -14.8 pts
by year: 2020 -0.1 2021 +0.4 2022 -15.4 2023 +8.9 2024 +1.1 2025 -3.9 2026 -5.9
by state of the skip wheel: flat/put, no window -3.2 pts (629 days) | holds shares -10.4 pts (807 days) | in cash (window) -1.2 pts (272 days)
worst 21-day gap windows: 2022-05-24 -10.6, 2023-08-17 -7.7, 2022-11-14 -7.6, 2021-03-08 -6.9, 2022-09-19 -6.9
```

- Puts sold inside a window collect the same premium (0.40% vs 0.41%), but QQQ falls more before expiry (-0.38% vs -0.01%) and more of them are assigned (15% vs 9%). Their premium does not cover the loss at expiry (-0.05% vs +0.14%).
- The per-put gap is weak: t is about -0.9 (0.38 / (3.20 / sqrt 53)).
- Most of the total gap comes later. The no-skip wheel is assigned at different times and holds shares through drops (-10.4 of the -14.8 points). Only -1.2 points come from the skip wheel's cash days.
- 2022 alone gives -15.4 points, and 2023 gives +8.9 back.
- The skip's lead therefore rests largely on the 2022 path, plus 2025-26.

## 2026-12-16: three add-ons from a pasted review (`engine/experiments/wheel_pasted3.py`, `wheel_pasted3_calls.py`)

All rows are compared with the final wheel E0. Columns: CAGR / Sharpe / max DD, then the edge at matched drawdown (all / IS / OOS).

```
final wheel                         31.29/1.83/ -9.56 edge  +0.00 IS  -3.18 OOS  +1.67
(1) bull put spread while holding shares (daily mid marks, $0.65 + 0.25 spread slip per leg)
20/5 x1 held no call hold           34.82/1.86/-10.52 edge  +1.34 IS  -2.44 OOS  +3.09
20/5 x1 held no call take50         35.18/1.78/-15.05 edge  -8.76 IS -20.88 OOS  -5.95
20/5 x1 held no call stop3          33.60/1.82/-11.44 edge  -1.89 IS  -6.95 OOS  -0.01
20/5 x1 all held hold               36.15/1.90/-10.01 edge  +3.85 IS  +0.42 OOS  +5.55
20/5 x1 all held take50             35.37/1.76/-15.73 edge -10.63 IS -23.76 OOS  -7.39
20/5 x1 all held stop3              34.26/1.84/-10.97 edge  -0.23 IS  -4.43 OOS  +1.56
10/2 x2 all held (ours) hold        36.61/1.93/ -8.89 edge  +7.55 IS  +4.92 OOS  +8.38
10/2 x2 all held (ours) take50      35.87/1.75/-15.11 edge  -8.26 IS -20.50 OOS  -5.41
10/2 x2 all held (ours) stop3       34.11/1.85/-11.23 edge  -0.94 IS  -5.43 OOS  +0.90
20/5 x1 held no call, 12 subsamples: edge > 0 all 7 IS 1 OOS 9, mean -0.37, worst -5.75
(2) upside buy-back on covered calls (booked at expiry, shares taken as the whole equity)
long call +2% (21 calls, mean $-0.19/sh)  31.08/1.81/ -9.93 edge  -1.06 IS  -4.44 OOS  +0.64
long call +3% (21 calls, mean $-0.66/sh)  30.62/1.79/ -9.90 edge  -1.45 IS  -4.81 OOS  +0.25
overwrite 2/3 (21 calls, mean $+0.34/sh)  31.63/1.84/ -9.44 edge  +0.74 IS  -2.50 OOS  +2.25
(3) roll only for an executable net credit
roll as live (next session)         31.28/1.83/ -9.56 edge  -0.02 IS  -3.19 OOS  +1.65
roll combo same close               17.99/1.09/-14.49 edge -24.40 IS -35.52 OOS -21.83
no roll                             26.20/1.41/-17.10 edge -23.42 IS -38.46 OOS -19.65
after 3 passes: 61 rolls kept, 35 blocked
roll combo, lower strike + net credit  21.97/1.28/-12.78 edge -16.36 IS -23.52 OOS -14.23
```

1. **20/5-delta spread, one per 100 shares, held to expiry with daily marks.** It is weaker than our 0.10/0.02 x2: edge +1.34 on held-no-call days and +3.85 on all held days, vs +7.55. The 12 random-day subsamples of the 20/5 held-no-call version win only 7 of 12 (IS 1 of 12). The take-50% and 3%-stop exits lose for all three spreads. The 0.10/0.02 x2 held to expiry stays the candidate.
2. **Upside buy-back on covered calls.** Buying a call 2% or 3% above the sold strike loses: the extra call costs more than it pays (-$0.19 and -$0.66 per share over 21 calls). Writing calls on only 2 of 3 lots gains +0.74 edge and Sharpe 1.84 vs 1.83. With 21 calls that is within noise; not adopted.
3. **Net-credit roll.** Doing the roll as one combo at the signal close is far worse (17.99 CAGR) than the live roll, where the old put is bought back and the new put sold at the next session. Requiring a lower strike and a net credit blocks 35 of 96 rolls and lands at 21.97. Both are below the live roll and below no roll at matched DD. Refuted: keep the live roll.

The first run of part 2 printed nan: the session list has one day past the cached E0. That day is now dropped and part 2 was rerun.

## 2026-12-16: take profit + re-sell delta, and ADR (Average Day Range) on the wheel and standalone
`engine/experiments/wheel_take_adr.py`, live wheel (earnings skip, cap 208,627) 31.28/1.83/-9.56.
(1) Put take-profit, then re-sell at once at delta X (fixed point, 3 passes). Every cell loses, edge -13 to -34:
take 50% left 20.8-23.8 CAGR, Sharpe 1.13-1.31; take 25% left best re-sell 0.15 25.65/1.62/-13.71 (edge -14.7);
take 10% left re-sell 0.10/0.15 22.6-22.9/1.50/-12. Lower delta after the take does not rescue it.
(2) ADR20 = 20d mean (high-low)/close, QQQ mean 1.67%, high ADR (above 1y median) 42% of days.
Put delta by ADR regime: best low 0.20 / high 0.10 25.49/1.61/-9.91 edge -6.6; all others edge -7.5 to -22.7.
Skip put after range > 1.5/2.0/2.5 x ADR20: 30.05/1.76, 31.13/1.79, 31.26/1.82, edge -2.2 to -3.0.
Put only on range <= 1.0/1.5 x ADR20 days: 18.42/1.32, 23.26/1.65. All refuted.
(3) Standalone on 16 ETFs (bars only 2015+, so no IS split), 5d return minus unconditional 5d mean:
close in bottom 10% of range on a range > ADR20 day +0.37% (n 2500, 14/16 ETFs positive, 5 with t>2);
top 10% close -0.34% (n 2873, 4 t<-2); squeeze ADR5/ADR20<0.6 + close < prior low +1.27% (n 117);
squeeze + close > prior high +0.03%; range > 2x ADR20 down day +0.14%, up day -0.86% (n 546).
= short-term reversal, same family as RSI/BB bounce (books lost to crash clustering); no book/placebo test yet.
Calm-ADR timing (hold only when ADR20 < 1y median) OOS Sharpe: QQQ 0.99 vs B&H 0.84, XLK 0.99 vs 0.84, GLD 0.87 vs 0.77,
worse on 11 of 16 (EEM 0.03 vs 0.32, XLE -0.01 vs 0.29) = vol-managed, already refuted.

## 2026-12-16: intraday action, spread + leverage, macro event skips, event trades

Scripts: `wheel_intraday_move.py`, `wheel_spread_lev.py`, `wheel_macro_skip.py`, `event_trades.py`. Base = live wheel 31.28 / 1.83 / -9.56.

**Intraday action on a +/-X% QQQ move** (157 live puts with 5-min quotes, slip 0.25, $0.65/leg; P&L per share):
- Up 1% (n 71): take + re-sell intraday $0.818 vs at close $0.415 vs hold the old put $0.794.
- Up 1.5% (n 57): $0.719 vs $0.270 vs hold $1.412. Up 2% (n 43): $0.245 vs -$0.093 vs hold $1.553.
- Down roll intraday vs close: n 9/5/2, diff +$0.295 / -$0.122 / +$0.275: too few.
- Verdict: holding beats any intraday take; no intraday action.

**Bull put 0.10/0.02 x2 on held-no-call days at each wheel leverage** (first run used all held days: wrong mask, discarded):

| Lev | Wheel | + spread | Edge (IS / OOS) |
|---|---|---|---|
| 1.00 | 31.28 / 1.83 / -9.56 | 35.46 / 1.90 / -8.89 | +6.41 (+9.11 / +4.86) |
| 1.10 | 34.56 / 1.81 / -11.00 | 38.84 / 1.88 / -10.18 | +6.13 |
| 1.20 | 37.22 / 1.80 / -12.28 | 41.58 / 1.86 / -11.47 | +6.02 |
| 1.25 | 39.04 / 1.79 / -12.95 | 43.45 / 1.85 / -12.15 | +6.47 (+8.94 / +5.23) |
| 1.30 | 40.32 / 1.79 / -13.71 | 44.76 / 1.85 / -12.92 | +6.13 |
| 1.50 | 46.93 / 1.77 / -16.05 | 51.56 / 1.82 / -15.28 | +6.90 |

Overlay margin max 22% of equity. The spread adds about +4.2-4.6 CAGR, +0.06 Sharpe and slightly lower DD at every leverage. (Earlier 36.61 / 1.93 came from the older overlay path; this run is 35.46 / 1.90.) Still a candidate, not adopted.

**Macro event skips on the live wheel (EODHD 2020+), best variant per event:** FOMC 0.10 delta edge -7.13; CPI 0.10 delta -2.55; PPI skip next session -3.33; payrolls 0.10 delta -0.67; PCE skip next session -3.25; GDP skip next session -0.32; ISM 0.10 delta -10.71; jobless claims skip next session -7.42. Retail sales regex matched 0 dates. All lose.

Volatility, event day |ret| vs other days: FOMC 1.39% vs 1.11% (t +1.8), payrolls 1.30% (t +1.6), CPI 1.28% (t +1.1), PCE 1.17%, PPI 1.09%, GDP 1.09%. Puts with the event in their life, premium - ITM per strike vs not:
- FOMC: -0.14% vs +0.12% (25 puts, assigned 36% vs 14%).
- Payrolls: -0.18% vs +0.20% (50 puts).
- CPI +0.28%, PPI +0.26%, PCE +0.33%, GDP +0.29% (all better than without).
- FOMC and payrolls weeks move more and the extra premium (FOMC 0.53% vs 0.41%) doesn't cover it, but skipping them still loses (path effect, small n). ISM (re-run, wheel_macro_vol.py): |ret| 1.19% vs 1.11% (t +1.0), puts over ISM premium - ITM -0.11% vs +0.17% (53 puts, assigned 23% vs 14%). Jobless claims: |ret| 1.19% vs 1.10% (t +1.3); 150 of 157 puts span a claims day, so no usable contrast.

**Event trades standalone (QQQ 1999+, yfinance):**
- Mega-cap earnings window: +0.073% vs +0.042%/day out (t +0.73, placebo 0.25). By era: 1999-2008 +0.080 vs -0.039, 2009-19 +0.107 vs +0.068, 2020+ +0.001 vs +0.111. Weakness is 2020+ only; short in window / long out vs B&H: 1999-2008 -17.95 vs -5.19, 2009-19 -0.38 vs 20.36, 2020+ 17.13 / 0.75 vs 17.40 / 0.76.
- Option trades at window start (2020+), as reported in chat: 0.30 put +32.5% of premium (t 1.05); 0.40/0.20 bear put spread +50.8% (t 2.17, n 53, win 43%, median -41%; 2020 -69%, 2021 -29%, 2022-26 +64..+105%); QQQ to expiry -0.54%. Lead only; the 1999-2019 era split says the window is not weak, so likely 2022+ regime.
- FOMC decision day (calendar 2019+, 64 decisions): +0.288% vs +0.051% (t +1.11, placebo 0.13); day before t +0.37; 0.50-delta call t-1 to t +7.0% (t +0.81, n 52). No edge.

**Why the held-day bull put spread lowers max DD (wheel_spread_dd.py, 1.0x):** it doesn't protect. Wheel worst DD -9.56% runs 2024-07-10 to 2025-04-08 with shares held only 28% of days (held no call 14%); the spread earns +0.93% inside it, so that stretch becomes -8.72%. The spread's own worst DD is a different, short one: 2024-04-11 to 04-19, -8.89%, where the wheel lost -5.74% and the spread -3.33% more (100% held-no-call days). Spread P&L: +5.88%/yr when the wheel is at a high, +2.36% in 0-5% DD, +0.04% in >5% DD. Lower max DD = the worst wheel DD happened mostly in cash; the spread deepens held-share dips.

**Replace the covered call with the held-day bull put spread** (`wheel_spread_no_calls.py`, 1.0x, spread 0.10/0.02 x2, $0.65/leg, slip 0.25):
- Live wheel 31.28 / 1.83 / -9.56; + spread on held-no-call days 35.46 / 1.90 / -8.89, edge +6.41 (IS +9.11, OOS +4.86).
- No calls: 19.45 / 0.88 / -34.68 (edge -59.41); + spread every held day 23.83 / 0.90 / -36.06 (edge -55.04). Held 99% of days: without calls the shares are never called away, so the wheel turns into QQQ buy-and-hold after the first assignment.
- Verdict: refuted. The call is the exit that returns the wheel to cash puts; keep it, the spread only fits the gaps.

**Intraday +X% take split by days left and delta** (`wheel_intraday_move.py`, up moves, take + re-sell intraday minus hold the old put, per share):
- First session after the sale (6 calendar days left, mostly 4 sessions): up 1% n 56 -$0.215 (t -0.22); 1.5% n 34 -$1.442 (t -1.76); 2% n 21 -$2.716 (t -2.22). Hold.
- Later sessions: up 1% n 15 +$0.919 (t 6.74, win 93%); 1.5% n 25 +$0.455 (t 1.33); 2% n 24 +$0.136 (t 0.22). By sessions left at 1%: 2 left n 8 +$0.849 (t 3.63), 3 left n 19 +$0.314 (t 0.42), 4 left n 39 -$0.195.
- Old put delta at the trigger bar: no clear pattern (1% move: <=0.05 -$0.888, 0.05-0.10 -$0.102, 0.10-0.20 +$0.252, all |t| < 0.5).
- Verdict: next morning, hold. Late in the week (2 sessions left) on a +1% day, take + re-sell intraday is a lead: n 15, one action per put, not walk-forward tested.

**Late-week intraday take on an up day, investigated** (`wheel_intraday_late.py`; every session with 1-3 sessions left on a live put in profit; take + re-sell minus hold = take part + new-put part, per share):
- The earlier lead (2 left, +1%, n 8, +$0.849) collapses with every trigger counted: 2 left +1% n 42 +$0.076 (t 0.13). 1 left n 28 +$0.807 (t 1.25), 3 left n 41 +$0.511 (t 1.37): non-monotonic.
- All 1-3 left: +0.5% n 183 +$0.478 (t 2.34), +0.75% n 146 +$0.411 (t 1.66), +1% n 111 +$0.421 (t 1.35). Take part (buy back old vs hold to expiry) -$0.13..-$0.15: ~0 or negative. The whole gain is the new put (+$0.55..+$0.63), i.e. a second short put overlapping the wheel's next one = more exposure.
- IS (to 2023) +$0.055..+$0.237 vs OOS (2024+) +$0.958..+$1.142: the gain is a 2024+ bull-market level.
- Placebo (flat days, act 10:30) n 37: -$0.754 (new put -$0.400, t -0.60), too small to separate timing from exposure. 2022 negative at every threshold (-0.53..-0.91).
- Verdict: refuted. Buying back early never pays by itself; the gain is extra short-put exposure, which plain leverage already covers.
### 2026-12-15: market intraday momentum with a volume split (`engine/experiments/intraday_momentum.py`)

Gao, Han, Li & Zhou 2018 (JFE, "Market intraday momentum"): the first half-hour return (previous close to 10:00) and
the 15:00-15:30 return predict the last half-hour (15:30-16:00), more so on high-volume and high-volatility days.
SPY / QQQ 5-minute bars 2017-02..2026-12, about 2,455 full sessions; volume twist = first 30-minute volume over its
20-day average, in terciles. Book: position at 15:30 in the sign of r1, exit at the close, 1 bp round trip.
- The momentum sign is reversed here: slope of r13 on r1 t -7.2 (SPY), -4.2 (QQQ); r12 on r13 +3.7 / +4.4. The sign
  book loses: SPY -2.0 bp per day (t -3.2), worst on high first-30-minute volume (-4.3 bp) and |r1| > 0.5%.
- The slope is driven by a few large days (2020). The contrarian book is about zero on all days (SPY -0.0 bp, QQQ
  similar); filtered to |r1| > 0.5% it is +2.4 bp (t 1.8, +3.8 | +1.4 by half), about +2% a year at 1x notional;
  high first-30-minute volume +2.0% a year, 2022+ about zero.
Verdict: no edge. The paper's momentum does not hold on 2017-2026 ETF data; the reversal is too small and t < 2.
- Follow-up, same script: Baltussen, Da, Lammers & Martens 2021 (dealer gamma hedging) and Cheng & Madhavan 2009
  (leveraged-ETF rebalancing) predict the last half-hour follows the day so far (previous close to 15:30). It does
  not: SPY sign book -1.2 bp per day (t -1.9), |day| > 1% -3.5 bp, > 2% -5.5 bp; QQQ similar. Only the 15:00-15:30
  return with |r12| > 0.3% continues: SPY +6.6 bp (t 1.6, n 256), QQQ +5.2 bp (t 1.6, n 356), positive in both
  halves but about +2% a year at 1x notional before slippage beyond 1 bp. Too small and t < 2; no edge.

### 2026-12-15: frog in the pan, momentum by information discreteness (`volume_batch.py`, `VB_ONLY=fip,mom`)

Da, Gurun & Warachka 2014 (RFS): 12-1 momentum built from many small moves persists, momentum from a few jumps does
not. ID = sign(12-1 return) x (% negative days - % positive days) over t-252..t-21; continuous = ID below the
cross-sectional median. Top 500 universe, decile / quintile books, 10 bp a side, IS 2017-2021 | OOS 2022+.
EW universe Sharpe 0.73 / 13.0% | 0.26 / 3.3%.
- Top decile weekly: continuous momentum Sharpe 0.68 / 18.1% CAGR | 0.59 / 17.0% (excess Sharpe +0.38 | +0.62);
  plain 12-1 momentum 0.42 / 8.3% | 0.57 / 15.6%; discrete momentum 0.18 / 1.2% | 0.48 / 11.6%.
- The continuous-minus-discrete split is positive in both halves for every q / rebalance (top-decile weekly spread
  long-short excess +0.24 | +0.81). The ID sort alone (fip_neg_id) is negative OOS.
Verdict: the effect replicates and improves momentum, mostly in the first half; but the long-only book is Sharpe
0.6-0.7 at 17-18% CAGR, far below the QQQ wheel (31% / 1.83), so not adopted. A possible flagship momentum filter;
not tested.

## 2026-12-15 FOMC cycle (Cieslak, Morse & Vissing-Jorgensen 2019) and volatility / volume-managed exposure (Moreira & Muir 2017)
Script: engine/experiments/fomc_volmanaged.py, SPY / QQQ daily 2017-2026, 1 bp per unit traded, [all | <=2021 | 2022+].
- FOMC even weeks (trading days -1..3, 9..13, 19..23, 29..33 around scheduled meetings, 52% of days in): reversed here.
  QQQ even weeks CAGR 5.8% Sharpe 0.42 vs odd weeks 11.3% / 0.76 (buy-and-hold 18.4% / 0.85); SPY 2.4% / 0.24 vs
  9.0% / 0.75. Same sign in both halves. The paper's 1994-2016 pattern does not hold after 2017. Refuted.
- Vol-managed (weight = c / last month's realised variance, expanding mean 1, cap 2) replicates on QQQ: Sharpe 0.99
  vs 0.85, DD -21.6% vs -35.6% at the same 18.4% CAGR; 2022+ 0.78 vs 0.51. SPY: Sharpe 0.63 vs 0.72, worse.
- Volume twist (1 / last month's volume relative to its 1-year mean): no gain (QQQ 0.91, SPY 0.73, 2022+ below
  buy-and-hold); vol x volume 0.96 / 0.55, below vol alone. Volume adds nothing to the variance signal.
- Verdict: vol-managed QQQ Sharpe ~1.0 is far below the final wheel (1.83); leverage timing on the wheel was already
  refuted (margin timing entry). No edge for us.

## 2026-12-15 Short-interest index (Rapach, Ringgenberg & Zhou 2016)
Script: engine/experiments/short_interest_index.py. Polygon short interest (copied from .data/short_interest_polygon.jsonl,
~2,400 stocks, 215 settlements 2018-01..2026-12), signal dated 8 trading days after settlement (FINRA publication lag).
Index = cross-section median days to cover, or aggregate SI / aggregate ADV (a volume-scaled measure); deviation from its
trailing mean. Next half-month / month / 3-month SPY and QQQ return; slope t [all | <=2021 | 2022+].
- Sign as in the paper (high SI, lower returns) only up to 2021: SI/ADV 3-month t -5.1 (SPY), -4.2 (QQQ), but the
  3-month windows overlap so t is inflated, and 2018-2021 is mostly the 2020 crash. 2022+ the slope is -0.2..+1.4,
  never significant.
- Timing book (long when the index is below its trailing mean, else cash): QQQ CAGR 11.1% Sharpe 0.84 vs
  buy-and-hold 19.5% / 0.98; 2022+ Sharpe 0.19 vs 0.59. Days to cover is worse (QQQ 6.9% / 0.53).
- Verdict: refuted. It does not survive out of sample and is far below the wheel.

## 2026-12-15 Hurst exponent regime switch (Peters 1994, Mandelbrot; Quantpedia "Hurst exponent" trend/reversion filter)
Script: engine/experiments/hurst_regime.py, SPY / QQQ daily 2017-2026, rolling Hurst (aggregated-variance slope) over
60 / 120 / 250 days, terciles from the trailing distribution. Books: 20-day momentum long/cash, the same only in each H
tercile, and a switch (momentum when H is high, 5-day reversal when H is low).
- Daily H averages 0.40-0.45 (mild mean reversion) with a small spread; it barely moves at W 250.
- Splitting momentum by H tercile gives no consistent gain. SPY W 250 high-H Sharpe 0.91 vs plain momentum 0.81, but
  QQQ W 250 high-H 0.84 vs 1.06, and W 60 / 120 have no monotone ordering.
- Switch book: QQQ Sharpe 0.65-0.76 vs momentum 1.06 and buy-and-hold 0.84; SPY 0.39-0.52 vs 0.81.
- Verdict: refuted. Hurst adds noise to a plain trend rule.

## 2026-12-15 Distance-method pairs trading (Gatev, Goetzmann & Rouwenhorst 2006) with a volume split
Script: engine/experiments/pairs_ggr.py. Universe: top 500 by dollar volume each January. 12-month formation, 20 pairs
with the smallest sum of squared normalized-price distances, 6-month trading. Open at a 2-sigma divergence, close when
the spread crosses zero, 10 bp a side per leg, committed capital. Legs need a daily volatility of at least 1% (this drops
the cash / bond ETFs that otherwise take every slot) and a formation return correlation below 0.95 (share-class twins).
The volume twist, from Engelberg, Gao & Jagannathan 2009 (news-driven divergences do not converge): the two legs'
relative volume over the 5 days before opening, split into terciles.
- Book 2018-12..2026-12: CAGR 0.8%, Sharpe 0.38. Up to 2021: 1.7% / 0.62. 2022+: 0.3% / 0.16. The same decay as Do & Faff 2010.
- Trades: 362, mean +0.36% net, hit 61% (gross +0.66%, 66%). Up to 2021 +0.72%, 2022+ +0.12%.
- Volume: the high-volume divergence tercile is the best (+0.66%, t 2.1), the low tercile +0.41%, the middle -0.01%.
  It is not monotone and has the opposite sign to the news hypothesis, so it is noise.
- Verdict: the anomaly replicates weakly and is nearly gone after 2022. Refuted for us.

## 2026-12-15 Dash for cash (Etula, Rinne, Suominen & Vaittinen 2020)
Script: engine/experiments/dash_for_cash.py, SPY / QQQ daily 2017-2026. Day 0 is the last trading day of the month.
Mean bp per day [all | <=2021 | 2022+]:
- Dash window -7..-4: SPY +0.6 (t 0.1), QQQ +0.0 (t 0.0). This is below the average day (SPY +5.2, QQQ +7.8) but not
  negative as in the paper, and the halves disagree (QQQ +3.4 / -3.4).
- Turn -3..+3: SPY +9.0 (t 2.4), QQQ +11.9 (t 2.4). This is the known turn-of-month effect, already tested.
- Cash on -7..-4: SPY Sharpe 0.76 vs 0.72 (CAGR 11.9 vs 12.1), QQQ 0.92 vs 0.85 (18.6 vs 18.4); 2022+ QQQ 0.63 vs 0.51.
  A small Sharpe gain from dropping 4 near-zero days out of about 21. The individual days are noise (|t| < 1.3).
- Verdict: weak at best. Turn-of-month gates on the wheel's puts were already refuted (wheel turn-of-month table), and
  these 4 days sit inside the 7-day put window. Not adopted.

## 2026-12-15 CV of volume (Chordia, Subrahmanyam & Anshuman 2001) and volume-return dynamics (Llorente et al. 2002)
Factors added to engine/experiments/volume_batch.py (VB_ONLY=cvvol,llorente). Top 500, decile / quintile books, 10 bp a
side, IS 2017-2021 | OOS 2022+. Equal-weight universe: IS Sharpe 0.73, OOS 0.26 (3.3% CAGR). Log: engine/.cache/vb_cv_llorente.log.
- cvvol_neg (low 1-year CV of volume, skip a month): OOS top-decile Sharpe 0.36-0.42, excess Sharpe 0.02-0.18. The
  spread is about 0 (0.04-0.12 IS). A low-volatility tilt at best.
- llorente_b (rolling slope of r(t+1) on r(t) x log volume surprise; high = speculative continuation stocks): OOS spread
  excess Sharpe 0.18-0.61, but it comes from the bottom leg (excess -0.2..-0.84). The top leg has excess Sharpe about 0
  and CAGR 2.7-6.5%. The IS spread is -0.05..+0.40 and has the wrong sign at q 0.1 / monthly.
- llorente_pred (slope x this week's return x volume surprise): weekly OOS spread -0.49..-0.63; monthly OOS +0.43..+0.49
  with IS +0.37..+0.42, but the top leg's excess is -0.07..-0.22.
- Verdict: no long-only edge. The only consistent spreads need shorting the bottom leg, and they are far below the wheel.

## 2026-12-15 Pastor & Stambaugh 2003 liquidity: per-stock order-flow gamma and liquidity beta
Factors in engine/experiments/volume_batch.py (VB_ONLY=ps_), top 500, 10 bp a side, IS 2017-2021 | OOS 2022+. Log:
engine/.cache/vb_ps.log. Gamma per stock-month from re(t+1) = a + b r(t) + g sign(re(t)) dollar volume(t), with returns
in excess of the equal-weight universe. Market liquidity = cross-section median gamma; the shock = its monthly change.
Liquidity beta = 24-month slope on the shock. Shortcuts: median not cap-weighted, raw change not the AR(2) residual.
- ps_gamma_illiq (most negative gamma, "illiquid", long): the spread has the wrong sign everywhere (IS -0.84..+0.06,
  OOS -0.37..-1.08 excess Sharpe). Illiquid-by-gamma large caps underperform.
- ps_liq_beta (high liquidity beta, long): IS spread -0.21..-0.29 (wrong sign), OOS +0.07..+0.20. The sign flips
  between halves.
- Verdict: refuted in the top-500 universe. The liquidity premium in PS is a small-cap / pre-2000 effect.

## 2026-12-15 O/S ratio, option volume over stock volume (Johnson & So 2012), index-level timing
Script: engine/experiments/os_ratio.py. QQQ / SPY option volume (DTE <= 60, cached chain_eod 2020-2026) x 100 over
share volume, as a ratio to its trailing 60-day mean. The cross-section version needs single-stock chains, which are not
cached (only SPY / QQQ).
- Slope of the next 5 / 20-day return on O/S, overlap-adjusted t: QQQ -0.2 / -0.2 (halves -0.4..+0.3); SPY -0.8 at 20d.
  Quintiles are not monotone: QQQ 20d +2.22 +1.83 +1.73 +0.33 +1.77%, so the top quintile is not the worst.
- Cash in the top O/S quintile: QQQ Sharpe 0.43 vs 0.74 buy-and-hold; SPY 0.64 vs 0.65.
- Verdict: refuted at the index level.

## 2026-12-15 MAX effect (Bali, Cakici & Whitelaw 2011) with a volume split, and realized skewness (Amaya et al. 2015)
Factors in engine/experiments/volume_batch.py (VB_ONLY=max,rskew), top 500, 10 bp a side, IS 2017-2021 | OOS 2022+. Log:
engine/.cache/vb_max.log. max_neg = minus the largest daily return of the last 21 days; rskew_neg = minus 21-day
realized skewness. The volume split is MAX in months whose volume is above or below its 1-year mean.
- max_neg: the spread has the wrong sign in both halves (IS excess Sharpe -0.27..-0.34, OOS -0.10..-0.24). Low-MAX
  stocks lag (OOS top-leg excess -0.52..-0.55). Lottery-like large caps did better in 2017-2026.
- The volume split does not rescue it (high-volume MAX spread IS -0.29..+0.12, OOS -0.07..-0.17).
- rskew_neg: also reversed (IS -0.14..-0.31, OOS -0.35..-0.46).
- Verdict: refuted. Both anomalies run the other way in this universe and period.

## 2026-12-15 Industry momentum (Moskowitz & Grinblatt 1999) on stocks
Factors in engine/experiments/volume_batch.py (VB_ONLY=indmom). Log: engine/.cache/vb_indmom.log. Each stock scores its
industry's mean past return (6 months, or 12-1). Industry labels come from the 2026-07 fundamentals snapshot (565
tickers; .data/fundamentals/all_fundamentals.json copied to engine/.cache), so only stocks that survived to 2026 have
a label. That is survivorship bias, so a control runs plain stock 12-1 momentum on the same labelled stocks.
- indmom_12_1 top decile, weekly: IS CAGR 16.7% Sharpe 0.70 | OOS 23.8% / 0.81 (excess 0.93).
- Control (stock 12-1 momentum, labelled stocks only): IS 21.4% / 0.80 | OOS 21.2% / 0.70.
- indmom_6m is weaker (OOS top 0.38-0.50, IS spread -0.16..+0.34).
- Verdict: the high numbers are mostly the survivor universe. Industry over stock momentum: -0.10 Sharpe IS, +0.11
  OOS. No edge, and Sharpe < 1 is far below the wheel. A point-in-time industry map would be needed to say more.

## 2026-12-15: night and day beta (Hendershott, Livdan & Rosch 2020, JFE), refuted as a trade

Script: engine/experiments/night_day_beta.py. Top 500 universe as in volume_batch.py, 252-day beta on the equal-weight universe known at the prior close, 2018-2026.
- Overnight (close to open): the beta premium shows up. Fama-MacBeth slope +2.8 bp/day per unit beta, t 1.6 (<=2021 +4.6 bp t 1.7, 2022+ +1.3 bp t 0.6). The deciles rise from +0.0 to +7.7 bp/night, low to high beta.
- Intraday (open to close): slope -0.1 bp, t 0.0. No reversal in either half. Only the top decile is negative (-2.0 bp).
- Volume twist: split by SPY volume vs its 20-day mean. Overnight, using the prior day's volume, there is no difference (+2.2 vs +3.2 bp, both t < 2). Intraday, high-volume days give -15.6 bp t -4.1 and low-volume days +10.8 bp t +5.2. That split uses same-day volume, so it only says high-volume days are down days (beta times the market move). It is look-ahead and cannot be traded.
- Book, high-minus-low beta overnight: +7.7 bp/night gross, t 1.5, about 19%/yr gross, Sharpe gross 0.51. It turns over 4 sides a day, so it breaks even at 1.9 bp per side, before short borrow. Realistic open/close auction costs plus borrow eat it. The 2022+ half is t 0.6.
- Verdict: the overnight beta pattern replicates in direction but weakly, the intraday reversal does not, and nothing survives costs. The long leg is just market overnight drift levered by beta, which the wheel already holds. No edge vs the final wheel.

## 2026-12-15: liquidity shock (Bali, Peng, Shen & Tang 2014, RFS) in the top-500 cross-section, refuted

Factor liqu_shock in volume_batch.py (VB_ONLY=liqu). LIQU = -(the 21-day Amihud ILLIQ minus its mean over the prior 11 months) / its sd. The paper says a liquidity improvement predicts higher returns next month because investors underreact.
- Top decile or quintile (liquidity just improved), rebalanced every 5 or 21 days: IS Sharpe 0.48-0.58 vs the EW universe's 0.73. OOS 0.02-0.19 vs 0.26. Below the universe in both halves.
- Top-minus-bottom spread: IS Sharpe 0.00-0.17, OOS -0.16 to +0.20, and the sign flips with settings.
- Verdict: no edge. In large caps a falling Amihud measure mostly means the stock already went up on high volume, and nothing is left to underreact to.

## 2026-12-15: volume and serial correlation (Campbell, Grossman & Wang 1993, QJE), real on the index, no wheel gate

Scripts: engine/experiments/cgw_volume_reversal.py (SPY/QQQ daily, 2017-2026) and engine/experiments/wheel_cgw_gate.py (the final wheel). Model: r(t+1) = a + (b + c V(t)) r(t), with V = log volume minus its trailing 250-day mean.
- The effect replicates strongly. Next-day c t is -8.6 on SPY and -8.2 on QQQ, and it holds in both halves (QQQ <=2021 -6.6, 2022+ -3.4). High-volume days reverse the next day; low-volume days don't. At 5 days the effect is gone (t -1.2 to -1.4).
- QQQ timing, skipping only the day after an up day on high volume (21% of days): CAGR 22.7% / Sharpe 1.14 / DD -23.5%, vs buy-and-hold 18.3% / 0.84 / -35.6%. It beats buy-and-hold in both halves: 1.63 vs 1.20 up to 2021, 0.68 vs 0.51 from 2022. The skipped days average -7.6 bp. The day after a down day on high volume averages +30.9 bp; skipping those days is the worst book (Sharpe 0.22).
- As a wheel put gate (no new puts after an up day on high volume): 30.16% / 1.75 / -16.37 vs final 31.29 / 1.83 / -9.56. IS (<=2023) is 1.71 vs 1.91 with DD -16.4 vs -9.1. OOS (2024+) is 1.85 vs 1.76. The in-sample loss rules it out; the OOS gain is too small to trust. The other three day types all lose, the worst being no puts after a down day on high volume (Sharpe 1.44).
- Verdict: the strongest timing effect found in a while, and a share-holding QQQ book would use it (Sharpe +0.3 over buy-and-hold). The wheel already earns this reversal: it sells puts into the high-volume down days that bounce, and the gate just costs premium. Not adopted.
- Call side (same script): the wheel's call days are almost all high-volume days, so "no calls after a high-volume down day" removes most calls. It gives 29.49 / 1.50 / -20.86 and loses OOS (1.29). Calls only on those days give 1.38. Not selling the call when shares are held costs far more than the bounce it avoids. Refuted.
- Put delta 0.30 / 0.40 / 0.50 after a high-volume down day, 0.20 otherwise (sell a richer put into the expected bounce): 30.49 / 1.75 / -12.10, then 28.37 / 1.56, then lower, vs final 31.29 / 1.83 / -9.56. The bounce is too small (+31 bp) for the extra assignment risk. Refuted.

## 2026-12-15: market turnover as a sentiment indicator (Baker & Stein 2004), refuted (sign reversed)

Script: engine/experiments/market_turnover.py. Turnover proxy = log(21-day mean volume / prior 252-day mean volume). Two versions: the top-500 cross-section median, and SPY's own volume; the two correlate +0.86. Sampled at month ends 2018-2026 (108 months).
- The paper predicts high turnover, then low returns. Here the slope is positive. QQQ next 3 months t +3.0 on SPY volume. The cross-section median t is +1.5..+2.2 up to 2021 and about 0 from 2022. High-volume months are selloffs, and the market recovered from them (2018 Q4, 2020, 2022 lows). Volume measured against its own history is a fear gauge, not the sentiment measure Baker & Stein had in mind.
- The paper's book (QQQ in cash the month after turnover above its trailing 80th percentile, 21% of months): CAGR 14.0% / Sharpe 0.88 vs buy-and-hold 18.2% / 0.93. From 2022: 0.53 vs 0.64.
- The reverse use (more QQQ after high volume) is the same bounce the wheel already earns by selling puts into selloffs; see the CGW entry. No edge.

## 2026-12-15: Dormeier VPCI and VWMA crossovers ("Investing with Volume Analysis", 2011), refuted

Script: engine/experiments/vpci.py, SPY/QQQ daily 2017-2026, long or cash, 1 bp per unit traded.
- The VPCI filter (volume confirms the trend) on SMA crossovers hurts everywhere. QQQ SMA 5/20: Sharpe 0.88 alone vs 0.35 with VPCI > 0. SMA 10/50: 0.70 vs 0.32. SMA 50/200: 0.79 vs 0.23. SPY is the same. Dormeier claims the opposite.
- VWMA > SMA alone (volume-weighted price above plain price): Sharpe 0.36-0.41, negative up to 2021, about +1.0 from 2022 (QQQ). The sign flips between halves, and it is long only about a third of the time.
- "SMA 50/200 or VPCI > 0" on QQQ: Sharpe 0.85 vs 0.79 for SMA 50/200, and 0.85 vs 0.84 for buy-and-hold, with DD -28.6 vs -35.6. That is the same DD-only control the trend rules already gave; see the trend-indicator entries.
- Why: on the index, VWMA above SMA means the high-volume days were up days, and CGW 1993 (entry above) says those reverse. Volume-confirmed trend is the wrong sign at daily horizons. No edge.

## 2026-12-15: calm before the storm (Akbas 2016, JF), replicates weakly in the top 500, no long-only use

Script: engine/experiments/akbas_calm.py. Top 500 universe and earnings dates as in ann_premium_volume.py; 14,013 events. Pre-volume = log(mean volume R-11..R-2 / mean R-60..R-12), known at the close of R-2. Excess returns vs the EW universe.
- Event return (R-2 to R), calmest quintile: -35 bp (t -1.8) up to 2021 and -64 bp (t -2.2) from 2022. The other quintiles range from -5 to -36 bp, so all are negative. The same-day Q1-Q5 difference is -67 bp (t -1.2) and -130 bp (t -2.1).
- 20-day drift after (R to R+20): calm Q1 -73 bp (t -2.6) and -123 bp (t -3.2), the worst quintile in both halves. Loud Q5: -65 bp up to 2021, +43 bp from 2022.
- Controls: loud pre-volume comes with a falling price before the event (Q5 pre-return -103 / -77 bp), calm does not. Within pre-return terciles, the calm-minus-loud event gap is not stable: the sign changes by tercile and by half. That is the paper's direction, but it isn't clean.
- Use: the only long-only use is skipping calm names around earnings, worth about 50 bp per affected position vs the average. The wheel holds QQQ, not single names. The flagship is a small-cap monthly picker without this earnings-date coverage, so this is a lead for a flagship veto, untested there. As a short (calm names, R-2 to R+20): about -100 bp gross before 20 bp round trip plus borrow, on a negative baseline. No edge vs the wheel.

## 2026-12-15: intraday return periodicity (Heston, Korajczyk & Sadka 2010), refuted on SPY/QQQ

Script: engine/experiments/intraday_periodicity.py. 5-minute bars 2017-2026, 13 half-hour slots, full sessions only (about 2,476 days).
- Same slot on later days. SPY at lag 1 day: t +2.0, with +0.8 from 2022. QQQ at lag 1: t +0.1. At lag 10 the SPY slope is negative (t -2.8). The pattern is noise, not the paper's persistent positive autocorrelation at daily lags, which the paper found in single stocks.
- Mean of the same slot over the last 20 or 60 days: t -1.7 to -3.2. On the index the slot drift reverses rather than repeats.
- Volume twist (only when the lagged slot traded above its 20-day slot-volume mean): no difference.
- Book (each slot long/short by the sign of its 60-day mean): gross -2.4 bp/day on SPY and -3.7 bp/day on QQQ, before 12.7 bp/day of costs. Sharpe about -2.5 to -3.0.
- Verdict: no edge on the index. The cross-sectional version needs single-stock intraday bars, which aren't cached.

## 2026-12-15: order imbalance (Chordia, Roll & Subrahmanyam 2002) on SPY/QQQ, refuted

Script: engine/experiments/order_imbalance.py. Tick-rule OIB from 5-minute bars = sum of sign(close - open) x volume / total volume, for the whole day and the last hour. It correlates +0.48 to +0.53 with the day's return.
- Next overnight, next day and next intraday on OIB, alone or controlling for the day's return: every |t| < 2 on both SPY and QQQ, with signs that change between halves.
- Overnight holding only when OIB is in its trailing top half: better up to 2021 (SPY Sharpe 1.07 vs 0.38 for the bottom half), worse from 2022 (0.23 vs 0.42). QQQ is the same pattern. The sign flips between halves.
- Verdict: no edge. A bar tick rule is a crude proxy for the paper's trade-signed imbalance, but the result agrees with the earlier VWAP and FINRA short-volume tests: index-level daily flow measures carry no next-day signal here.

## 2026-12-15: Akbas calm-before-the-storm as a flagship veto (akbas_flagship_veto.py)

Lead from akbas_calm.py: in the top-500, stocks whose volume is calm before earnings do worst around and after the
report. Test on the flagship history (577 picks, 2016-08..2026-11): a pick with earnings inside the holding month and
calm formation-day volume (log 10-day / prior 50-day mean volume < -0.31, the Q1 cut) is swapped for SPY.
- 44 such picks, mean excess vs SPY +1.10% (t +0.4) vs +3.11% for the rest: weaker, not negative.
- Veto: 2016-2020 Sharpe 1.57 -> 1.52, CAGR 69.6% -> 65.4%; 2021+ Sharpe 1.25 -> 1.25, CAGR 48.5% -> 46.9%.
- Loud side (> +0.12 with earnings, 50 picks): +4.20% excess (t +1.4); vetoing it costs 2021+ Sharpe 1.25 -> 1.14.
- Calm, any month (117 picks): +3.46% excess (t +1.6); vetoing them costs 2021+ Sharpe 1.25 -> 1.03.
Verdict: refuted as a flagship veto (baseline here is the history file's basket, not the live flagship Sharpe 1.92;
the comparison is relative). The Akbas effect does not survive the flagship's own selection.

## 2026-12-15: Chen, Hong & Stein 2001 detrended turnover on flagship picks (chs_flagship.py)

[Chen, Hong & Stein 2001](https://www.sciencedirect.com/science/article/pii/S0304405X01000666): high detrended turnover
(6-month volume over the prior 18 months) forecasts negative skewness. On the flagship history picks (405 of 577 with
two years of volume), log 126-day / prior 378-day mean volume, quintiles over all picks (in-sample cuts):
- Excess vs SPY by quintile, low to high: -0.55%, +1.02%, +1.47%, +5.36% (t 2.8), +8.77% (t 2.2).
  2016-2020: +1.3 / +3.6 / +5.0 / +1.7 / +13.2%; 2021+: -1.2 / -0.5 / -1.0 / +7.3 / +7.7%.
- Next-month daily skew rises with turnover (+0.07 to +0.34): the opposite of CHS. Worst pick (-91%) is in Q5.
- CHS veto (dt > 0.3, 129 picks): 2021+ Sharpe 1.25 -> 0.59. Refuted.
- Reverse veto (dt < -0.26, 81 picks, swap for SPY): 2016-2020 Sharpe 1.57 -> 1.50, 2021+ 1.25 -> 1.49 (CAGR 48.5% ->
  56.5%, DD -39.4% -> -28.5%). dt < -0.05: 1.36 / 1.44.
Verdict: CHS refuted. The rising-volume tilt inside the flagship is a weak lead only: it fails the first half, the
cut comes from the same sample, and the baseline is the history basket, not the live flagship (Sharpe 1.92). Would
need an out-of-sample cut and the live flagship knob A/B before any use.

## 2026-12-15: bid-ask spread estimators from daily bars (volume_batch.py, VB_ONLY=spread)

Liquidity premium via spread proxies, top 500 by dollar volume, 21-day means, long the most illiquid (top) or the most
liquid (bottom) 10% / 20%, rebalanced every 5 or 21 days:
[Corwin & Schultz 2012](https://doi.org/10.1111/j.1540-6261.2012.01729.x) high-low spread,
[Abdi & Ranaldo 2017](https://doi.org/10.1093/rfs/hhx084) close-high-low spread, Roll 1984 serial covariance.
- EW universe: IS (2017-2021) Sharpe 0.73, OOS (2022+) 0.26.
- Illiquid (top) legs: IS Sharpe 0.25-0.58, OOS -0.11..+0.10. Liquid (bottom) legs: IS 0.39-0.69, OOS 0.04-0.34.
- No leg beats the universe in both periods. Within the top 500 the spread is mostly a volatility proxy, and the high-vol
  side loses, as with the other illiquidity factors (amihud, ps_gamma_illiq).
Verdict: refuted.

## 2026-12-15: market illiquidity timing, Amihud 2002 time series (market_illiq.py)

[Amihud 2002](https://doi.org/10.1016/S1386-4181(01)00024-6): an aggregate illiquidity shock lowers the same-month
return and raises the expected one. Market ILLIQ = monthly cross-section of |r| / deflated dollar volume, top 500
(2017-2026), and SPY's own Amihud. Shock = log ILLIQ minus its trailing 12-month mean. [all | <=2021 | 2022+]:
- Contemporaneous: corr with same-month SPY -0.33 (market), -0.22 (SPY). Matches the paper.
- Next-3-month slope t, market ILLIQ: SPY +1.8 | +2.7 | -1.3, QQQ +2.1 | +3.8 | -1.7. SPY Amihud: QQQ -0.2 | +3.6 | -2.4.
  The predictive sign holds to 2021 and flips from 2022.
- Book "long next month after shock > 0": QQQ Sharpe 0.58 vs buy-and-hold 0.83 (market ILLIQ); 0.63 vs 0.97 (SPY).
Verdict: refuted. The forecast is a 2020 V-shape artefact that reverses in 2022+.

## 2026-12-15: ETF flow reversal proxy, Brown, Davies & Ringgenberg 2021 (etf_flow_reversal.py)

[Brown, Davies & Ringgenberg 2021](https://doi.org/10.1093/rof/rfaa027): ETF share creation and redemption (non-fundamental
demand) predicts reversals. No creation data here, so the proxy is abnormal ETF volume signed by the 5-day return in
excess of SPY. 17 sector ETFs, weekly, long the 3 with the strongest outflow or inflow. [all | <=2021 | 2022+]:
- EW 17 ETFs: Sharpe 0.70 | 0.80 | 0.58. SPY: 0.71 | 0.89 | 0.52.
- Signed abnormal volume: outflow 3 0.41 | 0.62 | 0.21, inflow 3 0.50 | 0.42 | 0.59.
- Abnormal volume x excess return: outflow 0.43, inflow 0.53.
- Control, 5-day excess return alone: outflow (losers) 0.57, inflow (winners) 0.35. The short-term reversal is there,
  and adding volume makes it worse.
Verdict: refuted. Real creation/redemption data might differ (untested).

## 2026-12-15: closing price pressure, Bogousslavsky & Muravyev 2023 (close_pressure.py)

[Bogousslavsky & Muravyev 2023](https://doi.org/10.1016/j.jfineco.2023.04.008): heavy closing volume moves the close
temporarily, and the move reverts overnight. SPY / QQQ 5-minute bars 2017-2026. The signal is r_last = 15:30 -> 15:55
plus the 15:30-15:55 volume share vs its 20-day mean, so it is known before the market-on-close cutoff. The book goes
against r_last at the close and exits at the next open, 1 bp round trip. [all | <=2021 | 2022+]:
- Look-ahead trap: the first version used 15:30 -> 16:00, so the signal contained the entry price. It showed a
  fake overnight reversal (SPY slope t -8.2, high-volume book Sharpe 1.48).
- Clean slope t of the next overnight on r_last: SPY -6.4 | -6.7 | -1.5, QQQ -5.5 | -5.5 | -2.3. High closing volume
  does not strengthen it (SPY -6.2, QQQ -4.7).
- Book: SPY all days -0.0 bp (Sharpe -0.01), high closing volume +1.9 bp (0.39), high volume and |r_last| > 0.2%
  +9.3 bp (t 1.2, 2022+ +3.5 bp). QQQ all days +2.4 bp (0.45), high volume +0.3 bp, low volume +3.6 bp (0.73).
  The slope comes from a few big days (2020). The sign trade earns nothing, and volume adds nothing.
Verdict: refuted.

### 2026-12-15: volume lead-lag, high-volume stocks lead low-volume stocks (`engine/experiments/volume_leadlag.py`)
Source: [Chordia & Swaminathan 2000, JF "Trading volume and cross-autocorrelations in stock returns"](https://doi.org/10.1111/0022-1082.00221).
Top 500 by dollar volume, 2017-2026. Stocks are split into terciles by trailing 63-day dollar volume, and the
equal-weight portfolios are compounded over 5-day weeks (489 weeks).
- Slope t of next week's low-volume return on this week's high-volume return, controlling for the low-volume
  portfolio's own lag: -1.0 overall (<=2021 -1.1, 2022+ -0.1). The sign is the opposite of the paper's, and the
  correlation is -0.13.
- Book: holding the low-volume portfolio only after a high-volume up week gives CAGR 0.3%, Sharpe 0.09. Always
  holding it gives 7.3% / 0.45, and always holding the high-volume portfolio gives 9.6% / 0.57.
- Among large caps the lead-lag is gone. The paper used weekly CRSP data from 1963 to 1996, including small caps.
Verdict: refuted.

### 2026-12-15: option open-interest changes, index level (`engine/experiments/oi_change.py`)
Source: [Fodor, Krieger & Doran 2011, JBF "Do option open-interest changes foreshadow future equity returns?"](https://doi.org/10.1016/j.jbankfin.2010.10.008).
QQQ / SPY options with DTE <= 60, 2020-2026. Expiries make open-interest levels jump, so the signal is the call
share of open interest, C / (C + P), and its 5-day change. A version using the call share of option volume is run
for comparison. Columns are [all | <=2022 | 2023+].
- QQQ open interest: slope t of the next 5-day return on the change is -0.1 | +1.1 | -1.3. Long when the call share
  rises: Sharpe 0.70 | 0.60 | 0.82, vs buy-and-hold 0.74 | 0.38 | 1.15.
- SPY open interest: slope t -2.6 | -1.7 | -1.9, the opposite of the paper's sign; the t is inflated by overlapping
  windows. Long when the share rises: 0.47; long when it falls: 0.34. Buy-and-hold: 0.65.
- Call share of volume, long when it falls: QQQ 0.66, SPY 0.61. That is contrarian, and both are below buy-and-hold.
- The sign is inconsistent across ETFs and periods, and no book beats buy-and-hold.
Verdict: refuted.

### 2026-12-15: days to cover in the cross-section (`engine/experiments/dtc_cross.py`)
Source: [Hong, Li, Ni, Scheinkman & Yan 2016, "Days to cover and stock returns" (NBER w21166)](https://www.nber.org/papers/w21166).
Top 500 by dollar volume. FINRA short interest is reported twice a month (cached Polygon dump), and each settlement
is used 8 trading days later. Stocks are sorted into days-to-cover (DTC) quintiles, with equal-weight returns held to
the next signal date: 214 periods from 2018-01 to 2026-11, median 390 names. Results are per half-month,
[all | <=2021 | 2022+].
- Quintile means from low to high DTC: +0.40, +0.43, +0.49, +0.42, +0.24%. The equal-weight universe returns +0.40%.
- Low minus high DTC: +0.16% (t 1.1) | -0.10% (t -0.6) | +0.37% (t 1.7, Sharpe 0.75). The high-DTC quintile
  returns 0.00% in 2022+ against the universe's 0.29%.
- The low-DTC long leg over the universe: +0.00% | -0.09% | +0.08%. It adds nothing.
- Any effect sits only in the short leg and only since 2022. The sign is reversed before that, and borrow on
  high-DTC names eats it; the auditor-shorts study showed the same. The flagship already skips SI > 20%.
Verdict: refuted as a long signal. The high-DTC short leg in 2022+ is a weak lead only.

### 2026-12-15: Chen-Hong-Stein crash forecasting at the index level (`engine/experiments/chs_index.py`)
Source: [Chen, Hong & Stein 2001, JFE "Forecasting crashes"](https://www.sciencedirect.com/science/article/pii/S0304405X01000666), market-level section.
SPY / QQQ daily bars. Detrended volume dt = log(126-day mean / prior 252-day mean). Over the next 21 sessions the
test measures NCSKEW (positive means left-skewed, crash-prone), the worst drawdown, and P(return < -5%). Groups are
trailing dt terciles. Because the daily history starts in 2016-12, the blocks run 2019-06 to 2026-10: 89
non-overlapping 21-day blocks.
- Correlation of dt with next NCSKEW: SPY +0.03 (<=2021 +0.25, 2022+ -0.10), QQQ +0.05 (+0.21, -0.03). The
  paper's sign holds only before 2022, on about 30 blocks.
- Using the paper's condition, high dt after a 126-day return > 10%: NCSKEW +0.5 to +0.6 on 6-10 blocks, but the
  worst drawdown is only -2% and P(21-day < -5%) is 0%. The skew there comes from small moves, not crashes.
- QQQ 2022+: high dt P(21-day < -5%) 21% vs low dt 14%, on 19 vs 28 blocks. That is noise at this n.
- The sample is too small and the sign unstable; nothing here could gate the wheel's puts.
Verdict: refuted.

### 2026-12-15: liquidity and weekly reversal (`engine/experiments/acg_reversal.py`)
Source: [Avramov, Chordia & Goyal 2006, JF "Liquidity and autocorrelations in individual stock returns"](https://doi.org/10.1111/j.1540-6261.2006.01001.x).
Top 500, weekly from 2017, 501 weeks. Each week, last week's loser decile is formed within the most illiquid and the
most liquid Amihud terciles. Costs are 10 bp per side on the weekly turnover, about 0.2%/week. Figures are net, per
week, [all | <=2021 | 2022+].
- Equal-weight universe: +0.17% (Sharpe 0.51) | +0.26% | +0.08%.
- Plain loser decile: +0.09% (0.15) | +0.25% | -0.06%.
- Losers in the illiquid third: -0.04% (-0.06) | +0.26% | -0.35%. The paper's case is the worst.
- Losers in the liquid third: +0.14% (0.27) | +0.24% | +0.04%.
- Winners in the illiquid third: -0.26% (-0.45) | -0.03% | -0.50%. As a short leg this is about -0.2%/week against
  the universe before costs, but almost all of it comes after 2022, and shorting weekly is expensive.
- Before costs, illiquidity does not strengthen the reversal in this large-cap universe, and after 2021 weekly
  reversal is gone.
Verdict: refuted.

### 2026-12-15: leveraged-ETF volume as sentiment (`engine/experiments/levetf_sentiment.py`)
Sources: [Cheng & Madhavan 2009, "The dynamics of leveraged and inverse exchange-traded funds"](https://doi.org/10.3905/JOIM.2009.7.4.043),
plus the trader-lore "SQQQ/TQQQ volume ratio". Bear share = inverse 3x dollar volume / (bull + inverse), using
SQQQ/TQQQ for QQQ and SPXU/UPRO for SPY. The signal z is its z-score against the trailing 60 days. Data runs
2017-2026, columns [all | <=2021 | 2022+].
- QQQ: slope t of the next 5-day return on z is +0.7 | +1.2 | +0.2 (21-day: +0.7). Long 5 days after fear (z > 1):
  Sharpe 0.44. Long except after greed (z < -1): 0.53. Buy-and-hold: 0.84. Nothing for QQQ.
- SPY: slope t +4.3 | +3.3 | +2.9 for 5 days and +4.8 for 21 days. These windows overlap, so the true t is roughly
  half. Long after fear: 9.1% CAGR at Sharpe 0.67, in the market 44% of the time. Long after greed: 0.4% CAGR at
  0.09. Long except after greed: 11.2% CAGR, Sharpe 0.77 | 0.82 | 0.72, in 56%, vs buy-and-hold 12.1% at 0.71 |
  0.89 | 0.52.
- The SPY contrarian effect holds in both halves, but it does not exist on QQQ, which is what the wheel trades.
  SPY-based gates on the QQQ wheel have failed before.
Verdict: refuted for the wheel. The SPY-only contrarian read (UPRO/SPXU) is a weak lead and is not tradable here.
- VIX ETP version, UVXY / (SVXY + UVXY) for QQQ: slope t +3.5 | +2.6 | +2.4 (5-day, overlapping). Long 5 days after
  fear: 14.6% CAGR at Sharpe 0.89 | 0.79 | 1.01, in the market 40% of the time, vs buy-and-hold 0.84 | 1.20 | 0.51.
  Long after greed: 0.30. On SPY: fear 0.72 vs buy-and-hold 0.71.
- As a wheel put gate (`engine/experiments/wheel_levetf_gate.py`), [all | IS <=2023 | OOS 2024+] CAGR / Sharpe / DD,
  against the final wheel at 31.29 / 1.83 / -9.56:
  - UVXY no puts for 5 days after greed: 18.48 / 1.25 / -17.04.
  - UVXY puts only after fear: 21.34 / 1.49 / -10.21.
  - SQQQ no puts after greed: 25.14 / 1.58 / -9.91.
  - SQQQ puts only after fear: 23.26 / 1.61 / -9.27.
  - Every variant loses in both IS and OOS. Gating about half the put days throws away more premium than the
    timing saves.
Verdict on the gate: refuted. The UVXY fear read is a modest share-timing tilt on QQQ only.

### 2026-12-15: Smart Money Index (`engine/experiments/smart_money_index.py`)
Source: the Lynn Elgert / Don Hays Smart Money Index ([Quantpedia](https://quantpedia.com/)). The index is the
cumulative sum of the last-hour return (15:00 to 15:55) minus the first-30-minute return (open to 10:00). Data are
SPY / QQQ 5-minute bars 2017-2026, about 2,476 full days. Signal = 20-day change of the SMI. Columns are
[all | <=2021 | 2022+].
- SPY: slope t of the next 21-day return is +9.4 | +11.2 | -0.5. The windows overlap and the slope comes from 2020,
  and it is gone after 2021; the 5-day slope t is +1.7. QQQ: 5-day +2.9 | +0.9 | +3.4 and 21-day +6.6 | +10.3 |
  -0.6. The slopes come from a few large days, because the sign books below fail.
- Books from the close: long when the 20-day SMI change > 0 gives Sharpe 0.18 on SPY and 0.25 on QQQ. Long except
  during bearish divergence (price up, SMI down) gives 0.36 and 0.42. Buy-and-hold gives 0.71 and 0.83.
Verdict: refuted.

### 2026-12-15: variance risk premium as a market predictor (`engine/experiments/btz_vrp.py`)
Source: [Bollerslev, Tauchen & Zhou 2009, RFS "Expected stock returns and variance risk premia"](https://doi.org/10.1093/rfs/hhp008).
VRP = VIX²/12 (VXN for QQQ) minus realized variance, measured as the sum of squared 5-minute and overnight log returns
over 22 sessions. Monthly, non-overlapping, 2017-01 to 2026-12. Columns are [all | <=2021 | 2022+].
- SPY: slope t of the next 1-month return is -2.5 | -2.6 | -0.1, and of the 3-month return -2.3 | -2.1 | -1.0.
  The paper has a positive sign. Here the 2020 realized-variance spike makes VRP very negative just before the
  rebound.
- Books, long next month when VRP is above its trailing 24-month median: SPY Sharpe 0.44, below: 0.55, vs
  buy-and-hold 0.70. QQQ: 0.59 and 0.58 vs 0.83.
Verdict: refuted.

### 2026-12-15: Kalman-filter pairs (`engine/experiments/kalman_pairs.py`)
Source: [Chan 2013, "Algorithmic Trading: Winning Strategies and Their Rationale", ch. 3](https://www.wiley.com/en-us/Algorithmic+Trading%3A+Winning+Strategies+and+Their+Rationale-p-9781118460146).
The hedge ratio and intercept are a random walk updated by a Kalman filter, using the book's defaults: delta 1e-4,
Ve 1e-3. Enter at |z| > 1 on the forecast error and exit when it crosses 0. Daily data 2017-2026, which is all after
the book, so out of sample for its pairs. Costs are 2 bp per leg, and returns are measured on gross exposure.
Columns are [all | <=2021 | 2022+].
- EWA/EWC, the book's example: 2.6% CAGR, Sharpe 1.00 | 1.27 | 0.62, in a position only 5% of the time. With EWC
  as y: 4.3%, 1.16 | 1.47 | 0.79, in 29%.
- Sensitivity on EWA/EWC: delta 1e-5 to 1e-3, entry 0.5 to 2, Ve 1e-4 to 1e-2 all give Sharpe 0.44-1.17, mostly
  0.75-1.15. 2022+ is weaker at 0.33-0.90. The best CAGR is 4.5%.
- Other pairs fail. GDX/GLD 0.04 (2022+ -1.01), XLE/USO 0.14, QQQ/SPY -0.12, IWM/SPY -0.40, XLK/SMH 0.09,
  EWZ/EWW -0.18.
- This is the first published pair to hold up out of sample here, and it is robust to the parameters. But it is a
  single pair earning 3-4% a year on gross exposure, and decaying since 2022. As a sleeve next to the wheel
  (31% / 1.83) it would dilute CAGR. Earlier sleeve tests, such as the 0DTE condor, did not beat plain wheel
  leverage.
Verdict: real but too small; not adopted. Lead only: a single published ETF pair (Chan's EWA/EWC) is still mean-reverting.

## 2026-12-15 Chan buy-on-gap (engine/experiments/buy_on_gap.py)
Source: [Chan 2013, "Algorithmic Trading", ch. 4](https://www.wiley.com/en-us/Algorithmic+Trading%3A+Winning+Strategies+and+Their+Rationale-p-9781118460146).
At the open, buy the stocks whose open is below the previous day's low by more than 1 sd of their 90-day
close-to-close returns, provided the open is still above the 20-day moving average of closes. Take the 10 biggest
gaps, equal weight, and exit at that day's close. The universe is the top 500 by dollar volume, standing in for the
S&P 500. Cost is 5 bp per side. Columns are [all | <=2021 | 2022+].
- Chan's rule: 872 trading days, 2.3 names per day. Per trading day -8.1 bp (t -0.9) | -26.4 bp (t -2.7) |
  +8.7 bp (t +0.6). As a daily book: -9.7% CAGR, Sharpe -0.28.
- Without the MA filter: -20.5 bp (t -3.0) per trading day.
- The equal-weight universe from open to close earns about 0, so the book's loss is the gap itself continuing down.
Refuted. The book's 2007-era edge is gone, which matches the earlier news-gap fade results.

## 2026-12-15 Khandani-Lo linear cross-sectional reversal (engine/experiments/khandani_lo.py)
Sources: [Khandani & Lo 2011, "What happened to the quants in August 2007?"](https://doi.org/10.1016/j.finmar.2010.07.005),
Lehmann 1990, and Chan's open-to-close variant ("Algorithmic Trading", ch. 4).
Each day the book holds w_i = -(r_i - r_mkt) / sum |r_j - r_mkt|. It is dollar neutral with 1x gross exposure,
over the top 500 stocks by dollar volume. Cost is 5 bp per side of turnover. Columns are [all | <=2021 | 2022+].
- Close-to-close: gross 10.3% CAGR, Sharpe 0.63 | 0.70 | 0.58. Net of costs: -8.0% CAGR, Sharpe -0.38. Daily
  turnover eats the whole edge.
- Open-to-close (signal = last close to open, hold open to close): gross Sharpe 0.34 | -0.07 | 0.67. Net: -18.9%
  CAGR.
- Volume twist, restricting to stocks below or above their 20-day median relative volume: close-to-close low
  volume gives gross Sharpe 0.44 and high volume 0.66. Both are negative net of costs.
- Pitfall: a first run used today's full-day volume at the open and showed a gross Sharpe of 5.8. With yesterday's
  volume it is -0.01. This is the same look-ahead as in the news-gap study.
Refuted.

## 2026-12-15 Idiosyncratic volatility puzzle and salience theory (engine/experiments/ivol_salience.py)
Sources: [Ang, Hodrick, Xing & Zhang 2006, JF](https://doi.org/10.1111/j.1540-6261.2006.00836.x) and
[Cosemans & Frehen 2021, JFE "Salience theory and stock prices"](https://doi.org/10.1016/j.jfineco.2021.04.018).
Both are month-end quintile sorts on the top 500 stocks by dollar volume, using the equal-weight next-month return.
There are 119 months. Q1 is the low-signal quintile. Columns are [all | <=2021 | 2022+].
- IVOL (sd of the daily CAPM residual vs SPY): quintiles return +0.53, +0.73, +0.86, +0.75 and +0.54% per month.
  Q1-Q5 is 0.00% (t 0.0), and Q1 minus equal weight is -0.15% (t -0.9).
- Salience ST (d = 0.7): quintiles return +0.59, +0.69, +0.51, +0.87 and +0.74% per month. Q1-Q5 is -0.15%
  (t -0.4), with the sign the paper predicts reversed.
Both refuted among large caps. The papers' effects come from small and illiquid stocks.

## 2026-12-15 Post-split drift (engine/experiments/split_drift.py)
Sources: [Ikenberry, Rankine & Stice 1996, JFQA](https://doi.org/10.2307/2331397) and Desai & Jain 1997, JB.
The study uses Polygon's market-wide forward splits (ratio >= 1.5) of top-500 members from 2017 to 2026, which gives
91 events. The data has execution dates only, not announcement dates, so entry is at the close of the first
split-adjusted day. Abnormal return is measured against SPY and against the same prior-252-day-return decile. Split
stocks sit in decile 6.6 on average (4.5 is the mean), so they have run up. Columns are [all | <=2021 | 2022+].
- 21 days: -1.20% vs SPY (t -1.4), -0.74% vs the momentum decile (t -0.8).
- 63 days: -1.06% / -0.80%. At 126 and 252 days, t is between -0.4 and +0.3.
- Calendar-time 126-day book minus the matched decile: +0.10% per month (t 0.2), Sharpe 0.07 | 0.21 | -0.06.
Refuted. There is no drift after the ex-date among large caps.

## 2026-12-15 Momentum crashes: Daniel-Moskowitz and Barroso-Santa-Clara (engine/experiments/mom_crash.py)
Sources: [Daniel & Moskowitz 2016, JFE "Momentum crashes"](https://doi.org/10.1016/j.jfineco.2015.12.002) and
[Barroso & Santa-Clara 2015, JFE "Momentum has its moments"](https://doi.org/10.1016/j.jfineco.2014.11.010).
The base is 12-1 momentum on the top 500 stocks: long the top decile and short the bottom decile, monthly. Cost is
10 bp per side. SPY's 24-month return was negative in only 7% of the months. Columns are [all | <=2021 | 2022+].

| Book | CAGR | Sharpe (all, <=2021, 2022+) | Worst month |
|---|---|---|---|
| WML, plain | 4.5% | 0.31 / 0.18 / 0.40 | -23.6% |
| WML, vol-scaled to 12% (Barroso-Santa-Clara) | 4.5% | 0.40 | -7.6% |
| WML, off in bear states (Daniel-Moskowitz) | 4.4% | 0.30 | -23.6% |
| WML, dynamic mean/variance weight (Daniel-Moskowitz) | -4.4% | 0.12 | -34.0% |
| Winners, long-only | 10.1% | 0.45 | -25.0% |
| SPY | 12.1% | 0.71 | -20.4% |

Vol scaling does what the paper says: the worst month shrinks from -23.6% to -7.6%. But no momentum book comes near
SPY's Sharpe, let alone the wheel's. Refuted.

## 2026-12-15 Intra-industry lead-lag (engine/experiments/industry_leadlag.py)
Source: [Hou 2007, RFS "Industry information diffusion and the lead-lag effect in stock returns"](https://doi.org/10.1093/rfs/hhl046).
The theory is that big firms' weekly returns lead the small firms in the same industry. The test uses the top 500
stocks with industry labels from the all_fundamentals.json snapshot. Only 357 tickers are labelled, all current
names, which is a survivorship caveat. That leaves about 22 industries per week with at least 4 live stocks. Within
each industry, "big" is the top half by 60-day dollar volume. Each week the book goes long the small firms of the
top-quintile industries (ranked by the big firms' 5-day return) and short those of the bottom quintile. Cost is
5 bp per side. Columns are [all | <=2021 | 2022+].
- Big-firm lead: Fama-MacBeth slope t -1.2 | -0.2 | -1.4, the wrong sign. Book -22.4% CAGR, Sharpe -0.81.
- Control, the small firms' own industry return: slope t +0.3. Book Sharpe -0.67.
- Big minus small: slope t -0.7.
Refuted. Among large caps the "small" firms are big too, so there is no slow diffusion left to trade.

Also checked: fundamental anomalies (gross profitability, quality) cannot be tested. Polygon's
`/vX/reference/financials` returns 404 and `/stocks/financials/v1/*` returns 403 on this plan, and
all_fundamentals.json is a single 2026-07 snapshot.

## 2026-12-15 Keller VAA/DAA and Faber GTAA (engine/experiments/keller_taa.py)
Sources: [Faber 2007](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=962461),
[Keller & Keuning 2017, VAA](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3002624) and
[Keller & Keuning 2018, DAA](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3212862).
All rules rebalance monthly on ETFs, with a cost of 5 bp per side. Columns are [all 2017-2026 | <=2021 | 2022+].

| Rule | CAGR | Sharpe (all, <=2021, 2022+) | Max DD |
|---|---|---|---|
| Faber GTAA5 | 2.8% | 0.47 / 0.81 / 0.11 | -8.4% |
| VAA-G4 | 2.7% | 0.36 / 0.98 / -0.21 | -19.3% |
| VAA-G4, QQQ offensive | 7.8% | 0.75 / 0.96 / 0.54 | -18.8% |
| DAA-G12 | 3.8% | 0.59 / 0.90 / 0.30 | -16.5% |
| QQQ buy-and-hold | 18.2% | 0.96 / 1.50 / 0.54 | -33.1% |
| 60/40 SPY/IEF | 6.8% | 0.70 / 1.20 / 0.33 | -21.4% |

The published rules worked until 2021 and broke down in 2022+, when stocks and bonds fell together. None beats
QQQ's Sharpe, and all are far below the wheel's 1.83. Refuted.

## 2026-12-15 Paired switching and the lunar cycle (engine/experiments/paired_lunar.py)
Sources: [Maewal & Bock 2011, "Paired-switching for tactical portfolio allocation"](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1917044) and
[Yuan, Zheng & Zhu 2006, JEF "Are investors moonstruck?"](https://doi.org/10.1016/j.jempfin.2005.06.001).
Columns are [all 2017-2026 | <=2021 | 2022+].
- Paired switching: each quarter, hold whichever of the pair won last quarter. SPY/TLT gives -0.5% CAGR, Sharpe
  0.06; QQQ/TLT gives 3.2% CAGR, Sharpe 0.25; QQQ/IEF gives 4.7% CAGR, Sharpe 0.33. Holding QQQ alone gives 18.3%
  CAGR, Sharpe 0.84.
- Lunar cycle: the paper predicts higher returns in the ±7.4 days around the new moon. The data shows the opposite.
  SPY on new-moon days earns 3.9% CAGR (Sharpe 0.38) vs 7.9% (0.62) on full-moon days. QQQ earns 6.0% (0.46) vs
  11.5% (0.72).
Both refuted.

## 2026-12-15 Put ratio spread and jade lizard on 7-day QQQ, plus a ratio overlay on the wheel (engine/experiments/ratio_lizard.py, engine/experiments/wheel_ratio_overlay.py)
Sources: Natenberg, "Option Volatility and Pricing" (ratio spreads); Sinclair, "Positional Option Trading"; and the
tastytrade jade lizard.

**Stand-alone trades.** The harness is spreads_window.py: real closing bid/ask, non-overlapping 7-day trades, from
2020-03 on. P&L is in % of spot per trade; Sharpe is annualised at 52 trades a year.

| Structure | Trades | Win rate | Worst trade | Mean / Sharpe (all) | <=2021 | 2022+ |
|---|---|---|---|---|---|---|
| Put ratio, 1x0.30 long / 2x0.15 short (small debit) | 289 | 26% | -2.5% | +0.104% / 1.38 | 1.86 | 1.17 |
| Put ratio, 1x0.40 / 2x0.20 | 288 | 31% | -4.1% | +0.110% / 1.05 | 1.47 | 0.90 |
| Jade lizard, P0.20 + C0.20/0.10 | 285 | 69% | -8.0% | +0.057% / 0.42 | 1.74 | 0.10 |
| Short put 0.20 | 288 | 88% | -6.1% | +0.141% / 1.23 | 3.65 | 0.72 |
| Short strangle 0.20 | 285 | 70% | -7.8% | +0.071% / 0.45 | 1.59 | 0.12 |

The ratio spread pays on 2-6% weekly drops, about +0.9 to +1.3% of spot. The wheel's put loses in exactly those
weeks. The jade lizard and the strangle are worse than the plain short put, because the short call loses.

**Overlay on the final wheel.** k ratio spreads per 100 shares of wheel notional, back to back, P&L compounded at
expiry, using the wheel_held_spread.py overlay. "Edge" is the CAGR minus the wheel's CAGR at constant leverage with
the same max drawdown. The final wheel itself is 31.29 / 1.83 / -9.56; IS 33.20 / 1.91; OOS 29.62 / 1.76.
Columns are CAGR / Sharpe / max DD [all | IS <= 2023 | OOS 2024+].
- All days, 1x0.40/2x0.20, k 0.5: 34.23 / 1.95 / -9.37 | 37.55 / 2.10 | 30.82 / 1.78. Edge +2.94.
- All days, 1x0.40/2x0.20, k 1: 37.17 / 2.02 / -10.47 | 41.97 / 2.25 | 31.95 / 1.76. Edge +3.82.
- All days, 1x0.30/2x0.15: the best in-sample (k 2: IS Sharpe 2.48) but the worst out of sample (OOS 1.51, edge
  -17). Selecting on IS would have picked the wrong variant.
- Only on held-no-call days, 1x0.40/2x0.20, k 2: 34.35 / 1.93 / -9.48 | 36.63 / 2.02 | 32.24 / 1.86. Edge +3.06.
  This is the best OOS Sharpe.
- 1x0.25/2x0.10: edge between -2.4 and +2.5, OOS Sharpe 1.48-1.76.

**Caveat: crash tail.** Below the short strike the overlay is net short one extra put, on top of the wheel's own
short put. These are estimates from typical 7-day strike distances, not a simulation. With k 1, a -10% gap costs
about 6% of extra equity and a -20% gap about 16%, so a -20% gap would cost about 34% in total vs about 18% for the
plain wheel. The sample from 2020-03 has no such gap.

Verdict: a lead of the same kind as the held-shares bull put spread. Its edge (+3 to +4) is smaller than the bull
put spread's (+7.55), and its OOS Sharpe is no better at k 1. Not adopted, and no live change.

## 2026-12-15 NR7 breakout and turnaround Tuesday (engine/experiments/nr7_tuesday.py)
Sources: Crabel 1990, "Day Trading with Short Term Price Patterns and Opening Range Breakout"; Connors & Alvarez,
"Short Term Trading Strategies That Work". Data is SPY and QQQ, 2017-2026. Columns are [all | <=2021 | 2022+].

**NR7.** NR7 days are about 16% of days. The day after an NR7 has a *smaller* open-to-close move (SPY 0.54% vs
0.59%, QQQ 0.73% vs 0.81%), the opposite of the claim. A 30-minute opening range breakout after NR7 days loses: SPY
-0.6 bp (t -0.2), QQQ -1.7 bp (t -0.3). On all days the ORB is SPY +1.3 bp (t 0.8) and QQQ +3.8 bp (t 1.9), but
2022+ is t ~0 for SPY and t 0.9 for QQQ. Refuted.

**Turnaround Tuesday** (buy Monday's close after a down Monday, sell Tuesday's close):
- SPY: +25.5 bp per trade, t 2.6, n 188. That splits into +39.7 bp up to 2021 and +10.0 bp in 2022+ (t 0.9).
- QQQ: +28.0 bp, t 2.3. That splits into +44.2 bp up to 2021 and +11.1 bp in 2022+.
- The Tuesday after an up Monday earns about 0. The day after any down day gives QQQ +15 bp (t 3.1) and SPY +7.9 bp
  (t 2.0).
This is the well-known daily index reversal. It is decaying (2022+ t ~1). It is the same signal as the drop-based
wheel delta and margin timing tests, which were already refuted as wheel add-ons. As a stand-alone trade it is in
the market about 8% of days. Not adopted.

## 2026-12-15 Return seasonality (engine/experiments/return_seasonality.py)
Sources: [Heston & Sadka 2008, JFE "Seasonality in the cross-section of stock returns"](https://doi.org/10.1016/j.jfineco.2007.02.003)
and [Keloharju, Linnainmaa & Nyberg 2016, JF "Return seasonalities"](https://doi.org/10.1111/jofi.12398).
The universe is the top 500 stocks by dollar volume. Each signal is sorted into quintiles, and the table gives the
mean next-month Q5-Q1 return. Columns are [all | <=2021 | 2022+].
- Same month last year: +0.18% (t 0.3). It is -0.35% up to 2021 and +0.61% in 2022+.
- Same month, 5-year mean: -0.21% (t -0.3).
- Other months, 5-year mean: +0.38% (t 0.4), n 60.
- Same minus other: -0.41% (t -0.6), n 60.
Even with a 5-year fetch, the price history only reaches back to about 2016. So the 5-year signals start around 2021
(84 and 60 months), and the <=2021 column is empty for them. No signal anywhere. Refuted.

## 2026-12-15 Coskewness (engine/experiments/coskew.py)
Source: [Harvey & Siddique 2000, JF "Conditional skewness in asset pricing tests"](https://doi.org/10.1111/0022-1082.00247).
Standardised coskewness is computed against SPY from 252 daily CAPM residuals at each month end, over the same top-500
universe, with a quintile sort. Q1 is the most negative coskewness, which the paper says should earn the most.
- Quintile next-month means: +0.82 / +0.88 / +0.78 / +0.58 / +0.24%.
- Q1-Q5: +0.57% (t 1.7) overall, -0.03% up to 2021 and +1.08% (t 2.2) in 2022+.
- Long-only Q1-EW: +0.16% (t 0.8).
All of the spread comes from Q5 (high-coskew stocks) underperforming in 2022+, and nothing appears before 2022. It is
a stock long-short, not something the QQQ wheel can use, and the long-only leg earns nothing. Refuted.

## 2026-12-15 Macro timing from FRED (engine/experiments/macro_timing.py)
Each rule is out of the market (earning DTB3) when its macro condition trips, checked monthly. Sources:
- Growth-trend timing: unemployment above its 12-month mean *and* price below its 10-month SMA
  ([Philosophical Economics 2016](https://www.philosophicaleconomics.com/2016/01/gtt/)).
- Term spread: T10Y3M inverted ([Estrella & Mishkin 1998](https://doi.org/10.1162/003465398557320)).
- Credit spread: BAA10Y above its 12-month mean and rising ([Gilchrist & Zakrajsek 2012](https://doi.org/10.1257/aer.102.4.1692)).
- Financial conditions: NFCI > 0.

Bars start in 2016-12, so the sample holds one recession (2020). Columns are [all | <=2021 | 2022+]; Sharpe is excess
over T-bills.
- QQQ buy-and-hold: 18.2% / 0.84 / DD -33.
- 10-month SMA (control): 13.8 / 0.79 / -13.
- Growth-trend: 15.1 / 0.72 / -33. It whipsawed out in the 2020 rebound.
- Term spread > 0: 11.7 / 0.60. In 2022+ it was -0.7% CAGR, because the curve inverted through the 2023-24 rally.
- Credit spread: 15.9 / 0.84 / -35.
- NFCI <= 0: 15.8 / 0.75.
SPY is the same story: nothing beats buy-and-hold on Sharpe. This is consistent with Goyal & Welch's out-of-sample
failure of macro predictors. Refuted, and far below the wheel.

FRED timed out from the backend container again. I built the parquet cache from CSVs fetched with curl here.

## 2026-12-15 CFTC COT positioning in index futures (engine/experiments/cot_positioning.py)
Sources: [Wang 2003, JFM "Investor sentiment, market timing, and futures returns"](https://doi.org/10.1002/fut.10075)
and Briese's COT index.

**Data and method.** CFTC Traders in Financial Futures reports, 2010-07 to 2026-12 (856 weeks), curl'd from cftc.gov. The signals use positions from 2010, but returns are only measured from 2016-12, where the Polygon daily bars start. (The first run mapped the 2010-2016 weeks onto the first bar; the numbers below are from the corrected rerun.)
into engine/.cache/cot. E-mini S&P 500 positioning is tested against SPY, and E-mini Nasdaq-100 against QQQ. For each
trader group, the signal is net long / open interest, taken as a 52-week z-score and as a 3-year percentile (the COT
index). The signal is used from the Monday close after Friday's release. The slope t-stats below are given for the
next 1 week and 4 weeks, in the form [all | <=2021 | 2022+].

**Leveraged funds.**
- SPY: 1-week t +1.2; 4-week t +3.7 | +2.8 | +2.2. The 4-week windows overlap, so the effective t is about half.
- QQQ: 1-week t +0.1; 4-week t -0.1. It does not carry over.

**Dealers and asset managers.** Both flip sign between the halves:
- SPY asset managers, 4-week t: -4.1 up to 2021, +1.2 in 2022+.
- SPY dealers, 4-week t: +3.1 up to 2021, -2.0 in 2022+.

**Non-reportables.** Nothing.

**COT index books** (long when the index is < 20 or > 80, otherwise cash): every one has Sharpe 0.08-0.62, against
buy-and-hold at SPY 0.76 and QQQ 0.91. Several flip between the halves.

**Verdict.** Refuted. The one SPY leveraged-funds continuation hint does not show up on QQQ, and it could only be a
put gate, a family that is already exhausted.

## 2026-12-15 FINRA margin debt timing (engine/experiments/margin_debt.py)
Source: FINRA margin statistics, monthly 1997-01 to 2026-11, curl'd to engine/.cache/finra and parsed from the sheet
XML. This follows the "margin debt growth peaks before crashes" folklore and the leverage-sentiment idea of
[Rapach, Ringgenberg & Zhou 2016](https://doi.org/10.1016/j.jfineco.2016.03.004). Each figure is lagged one month
for the release delay. Returns run only from 2017, where the bars start. Columns are [all | <=2021 | 2022+].

**Slope t on QQQ:**
- 12-month growth of debit balances, next 3 months: -1.6 | -1.3 | -1.1. Signs are right, but none is significant.
- Leverage (debit / free credits), next 3 months: -1.8 | -4.7 | -0.0. All of it comes before 2022.
- SPY is weaker still.

**Books** (out of the market when 12-month growth > 40%, or when growth is in its trailing top decile):
- QQQ: Sharpe 0.73 / 0.75, against buy-and-hold at 0.84.
- SPY: 0.47 / 0.49, against 0.65.

Refuted.

The FRED-based macro timing above also only covers 2017+ for the same reason (Polygon daily bars start 2016-12).

## 2026-12-15 Echo momentum, betting against correlation, long-term reversal (engine/experiments/xs_batch3.py)
All three are tested on the top 500 stocks by dollar volume with monthly quintile sorts. Figures are the mean
next-month return; columns are [all | <=2021 | 2022+].

**Echo momentum** ([Novy-Marx 2012, JFE "Is momentum really momentum?"](https://doi.org/10.1016/j.jfineco.2011.05.003)).
The paper says the 12-7 month return predicts better than recent momentum.
- 12-7 return: Q5-Q1 +0.80% (t 1.3).
- Standard 12-2: +0.91% (t 1.4).
- Recent 6-2: +0.46% (t 0.9).
- All of it is 2022+; it is zero up to 2021.
12-7 is no better than 12-2, so the echo is not there. The momentum leg is the one already known (see mom_crash.py,
Sharpe 0.31).

**Betting against correlation** ([Asness, Frazzini, Gormsen & Pedersen 2020, JFE](https://doi.org/10.1016/j.jfineco.2019.07.009)).
Signal is the 1-year correlation with SPY. Low correlation does *worse*: Q1-Q5 -0.63% (t -1.2), with the same sign
in both halves.

**Long-term reversal** ([De Bondt & Thaler 1985, JF](https://doi.org/10.1111/j.1540-6261.1985.tb05004.x)).
Signal is the 36-13 month return, starting in 2019. Losers minus winners: +0.45% (t 0.8). Long-only Q1-EW: +0.35% (t 1.2).

Refuted. None of these is significant, and none reaches the wheel's level.

## 2026-12-15 Wikipedia page views (engine/experiments/wiki_views_moat.py)
Source: [Moat et al. 2013, Sci. Rep. "Quantifying Wikipedia usage patterns before stock market moves"](https://doi.org/10.1038/srep01801).
The rule: if a finance page's weekly views rise above their mean over the prior 3 weeks, sell for the next week;
otherwise buy. Daily English Wikipedia user views come from the Wikimedia REST API. The pages tested were Stock market
crash, Recession, Dow Jones Industrial Average, Bear market, Stock market, Margin call, plus Inflation and Nasdaq-100
as placebos. Positions are weekly, Friday close to Friday close, on SPY and QQQ from 2017. Columns are [all | <=2021 |
2022+].

**Results.**
- The sign hit rate is 48-55% for every page, the placebos included.
- Long/short books: at best QQQ "Stock market", 5.4% CAGR, Sharpe 0.36, against buy-and-hold at 17.9% / 0.89.
- Long-only books: Sharpe 1.2-1.56 up to 2021, which is the 2020 crash dodge. In 2022+ every page falls to -0.31..0.35,
  against buy-and-hold at 0.57.
- The "real" pages do no better than the placebo pages.

Refuted. This matches the published failures to replicate after 2013.

## Treasury auction cycle (2026-12-15)

Source: Lou, Yan & Zhang 2013, RFS, "Anticipated and repeated shocks in liquid markets". Dealers absorb new supply, so Treasuries fall before an auction and recover after it. The script is engine/experiments/treasury_auction.py.
- Auction dates come from the fiscaldata auctions_query API (Notes and Bonds, 2016-06 to 2026-12).
- 10-year auctions map to IEF, 30-year auctions to TLT, and 2/3/5/7-year notes to IEI.

Results, given as all | <=2021 | 2022+:
- **IEF, 178 auctions.** From d-5 to d-1 it returns -0.137% (t -2.6) | -0.081% (t -1.2) | -0.196% (t -2.4). The baseline for any 5-day window is -0.022%.
- **IEF post minus pre:** +0.18% (t 2.0). A book that is short before the auction and long after it has Sharpe 0.46 | 0.68 | 0.31 and earns +2.5% a year. Holding IEF has Sharpe -0.16.
- **TLT:** pre-auction -0.29% (t -2.2), but the book is 0.17 | 0.44 | -0.10.
- **IEI:** nothing (book -0.21).

The pre-auction dip in the 10-year replicates in both halves, but it is small: about 2.5% a year on a bond ETF and well below the wheel. It does not help the equity goal. TLT fades in 2022+. Not adopted.

## Gold/platinum ratio and lunar cycle (2026-12-15)

Script: engine/experiments/gold_platinum_lunar.py. All results are given as all | <=2021 | 2022+.

**Gold/platinum ratio** (Huang & Kilic 2019, JFE). The signal is log GLD/PPLT minus its trailing 12-month mean.
- Slope t for next-month SPY: +0.2 | +0.6 | -0.4. For QQQ: +0.4 | +1.2 | -0.6. The sign flips in 2022+.
- Holding QQQ only when the ratio is high has Sharpe 0.61, against 0.87 for buy-and-hold; in 2022+ it is 0.24.
- Refuted. Caveat: the ETF sample covers 2017+ only, while the paper uses the level of the ratio over a long history.

**Lunar cycle** (Yuan, Zheng & Zhu 2006). This compares the 15 days around the full moon with the 15 days around the new moon.
- The difference has t +0.2 for SPY and +0.1 for QQQ, with the wrong sign for the theory.
- Being long only in the new-moon half gives Sharpe 0.50 for SPY and 0.63 for QQQ, below holding (0.71 and 0.84). Refuted.

## Cross-asset time-series momentum and large-to-small lead-lag (2026-12-15)

Script: engine/experiments/cross_asset_tsmom.py. All results are given as all | <=2021 | 2022+.

**Cross-asset TSMOM** (Pitkäjärvi, Suominen & Vaittinen 2020, JFE). Past bond returns are supposed to predict stocks positively.
- The IEF 12-month return predicts QQQ's next 3 months with slope t +2.8 | +3.2 | +0.9. These are overlapping 3-month windows, so the t-stats are inflated, and the effect weakens in 2022+.
- For the next month, t is +1.5 | +1.5 | +0.4.
- Being long QQQ when the IEF 12-month return is above 0 gives Sharpe 0.90 | 1.20 | 0.58, against buy-and-hold at 0.87 | 1.17 | 0.64.
- The paper's combination (own sign plus bond sign) gives 0.88 and adds nothing.
- On SPY, every rule is below buy-and-hold.
- Refuted: the right direction, but no timing value after 2021.

**Lo & MacKinlay large-to-small lead-lag.** This regresses IWM's next-day return on today's SPY or QQQ return.
- The slope is negative: t -5.7 | -6.3 | -1.4. The relationship is index-level daily reversal, mostly from 2020, not a lead from large caps to small caps.
- Following yesterday's SPY sign on IWM from open to close returns -16% a year net.
- The reversal itself was already covered by the CGW and volume reversal studies, where it lost as a gate on the wheel. Refuted.

## Intermarket timing: Dow theory, dollar trend, copper/gold (2026-12-15)

Scripts: engine/experiments/intermarket.py and engine/experiments/dollar_regime.py.

**Signals tested on QQQ, 2017+** (signal at the close, 2 bp per switch; results are all | <=2021 | 2022+). Buy-and-hold has Sharpe 0.85 | 1.21 | 0.51.
- **Dow theory with DIA and IYT both above SMA200** (Brown, Goetzmann & Kumar 1998): 0.53. The 52-week-high confirmation version: 0.15. Refuted.
- **Copper/gold ratio above SMA200** (Gundlach): 0.48, and 0.04 in 2022+. Refuted.
- **Dollar (UUP) below SMA200** (Murphy, "Intermarket analysis"): 1.13 | 0.96 | 1.33, DD -19%, invested 46% of the time.
  - On SPY: 0.89 against 0.72.
  - It looked strong, so it was checked over a long history in dollar_regime.py.

**Long-history check of the dollar rule.** Nasdaq Composite price index from 1974, dollar from FRED DTWEXM spliced into DTWEXBGS. All values are Sharpe.

| rule | 1974-89 | 1990s | 2000s | 2010-16 | 2017-21 | 2022+ | all |
|---|---|---|---|---|---|---|---|
| buy-and-hold | 0.84 | 1.33 | -0.04 | 0.80 | 1.11 | 0.47 | 0.61 |
| USD < SMA200 | 0.91 | 1.31 | 0.31 | 0.17 | 1.05 | 1.25 | 0.74 |
| Nasdaq > SMA200 (control) | 1.32 | 1.37 | 0.10 | 0.51 | 1.13 | 0.71 | 0.84 |

- Other SMA lengths (50-300) and 3/6/12-month dollar momentum are all at or below the Nasdaq's own trend rule over 1974+.
- 2010-2016 fails for every variant.
- The 2022+ strength comes from a single episode, the 2022 dollar rally.
- Refuted: the dollar trend is a weaker cousin of plain trend following, which is itself only drawdown control (see the trend-indicator study).

## Senator stock trades (2026-12-15)

Sources: Ziobrowski et al. 2004 (senators beat the market) and Eggers & Hainmueller 2013 (no edge). Script: engine/experiments/congress_trades.py.

Data: the senate-stock-watcher aggregate JSON (a raw GitHub data file). It has 3,995 stock trades from 2017-01 to 2020-11 by 35 senators, so there is no 2022+ period. The house data bucket is closed.
- The file has no filing date. The tradable entry is therefore set conservatively at the transaction date + 45 days (the STOCK Act limit).
- Returns are in excess of SPY, with t-stats clustered by month.

Results:
- All buys: from the +45-day entry, +0.1% over 20 days to +0.3% over 120 days, all |t| < 0.3. From the trade day, -0.3% to -1.0%.
- Buys of $50k or more (n 204): -1.3% over 60 days and -1.7% over 120 days from the +45-day entry.
- Sales of $50k or more (n 289), from the +45-day entry: -3.6% over 60 days (t -1.7) and -5.3% over 120 days (t -2.1). From the trade day itself they show +6.2% over 20 days, which is inconsistent.
- No out-of-sample period, and the only near-significant result is a single cell on the sales side.

Refuted: senators' buys carry no information, which matches Eggers & Hainmueller.

## Daylight-saving weekend effect (2026-12-15)

Source: Kamstra, Kramer & Levi 2000, AER. Script: engine/experiments/dst_effect.py. Data: Nasdaq Composite from FRED, 1971 onward.

Results for the first session after a DST change, compared with other Mondays:
- Over all years the session averages -35 bp (t -1.8, n 112), against -4.9 bp for other Mondays. The hit rate is 53%, so a few large days drive the mean.
- By period, spring and fall combined: 1971-99 -39 bp, 2000-16 -29 bp, 2017+ -35 bp. The individual period t-stats are -0.7 to -1.2.

The sign is consistent but the effect is not significant. It occurs only twice a year, so the most it could be worth is about 0.7% a year, as skipping a put sale or hedging on those two days. Not adopted.

## Country ETF momentum and reversal (2026-12-15)

Sources: Asness, Moskowitz & Pedersen 2013; Richards 1997; Moskowitz, Ooi & Pedersen 2012 (TSMOM). Script: engine/experiments/country_etfs.py.

The universe is 28 country ETFs, rebalanced monthly from 2017 with costs of 5 bp per unit traded. Results are CAGR and Sharpe, given as all | <=2021 | 2022+.

| book | all | <=2021 | 2022+ |
|---|---|---|---|
| Equal weight, all countries | 2.0% / 0.20 | -0.02 | 0.42 |
| SPY | 10.7% / 0.70 | 0.76 | 0.65 |
| 12-1 momentum top 5 | 4.7% / 0.35 | 0.23 | 0.46 |
| 6-1 momentum top 5 | 0.20 | | |
| 1-month losers | 0.28 | | |
| 36-13 losers | 0.30 | | |
| TSMOM | 0.06 | | |

Every book is far below SPY, because US exceptionalism dominates the period. The momentum spread is small: top 5 at 0.35 against bottom 5 at 0.15. Refuted.

## Betting against beta and nominal price, top 500 stocks (2026-12-15)

Sources: Frazzini & Pedersen 2014 (JFE), "Betting against beta"; Birru & Wang 2016 (JFE), "Nominal price illusion". Script: engine/experiments/xs_batch4.py. Universe: top 500 by dollar volume, point in time, monthly quintiles, 2017 onward. Mean next-month return in % [all | <=2021 | 2022+].

- Beta is reversed. Quintiles from low to high beta: +0.16, +0.67, +0.64, +0.78, +1.21. Low minus high is -1.04% (t -1.0), so betting against beta loses in this sample.
- Nominal price: quintiles from low to high price: +0.30, +0.60, +0.68, +0.84, +0.99. Low minus high is -0.70% (t -1.9 | -1.6 | -1.1). The high-price quintile beats equal weight by +0.31% (t 2.0), but only t 0.7 in 2022+.

Low-priced stocks lag, so the next step was an A/B of a minimum price on the flagship (min_price 5 and 10). Neither factor is a standalone trade.

## Economic policy uncertainty and Nasdaq timing (2026-12-15)

Sources: Baker, Bloom & Davis 2016 (QJE), "Measuring economic policy uncertainty"; Pastor & Veronesi 2013, who argue that policy uncertainty carries a risk premium. Script: engine/experiments/epu_timing.py. Data: FRED USEPUINDXD (daily EPU) and EMVOVERALLEMV (equity market volatility tracker), with NASDAQCOM from 1986. Signals are lagged one month.

Slope t of the Nasdaq return on the signal [1986-2004 | 2005-16 | 2017+ | all], overlapping for 3m and 12m:

| signal | next 1m | next 3m | next 12m |
|---|---|---|---|
| EPU level (log) | +2.1, +0.7, +1.7, +2.5 | +3.1, +1.9, +2.8, +4.2 | +2.5, +4.1, +3.2, +5.5 |
| EPU shock | +1.6, -0.7, +2.2, +2.0 | +2.6, -0.2, +3.6, +3.5 | +1.4, -1.1, +6.5, +3.6 |
| EMV level | +1.8, +0.5, +2.4, +2.8 | +2.8, -0.3, +3.6, +3.7 | +2.2, +0.4, +2.9, +3.4 |

As a book, long Nasdaq next month when the log EPU level is above its expanding median, cash otherwise:
- All years: 9.1% CAGR at Sharpe 0.65, against buy-and-hold at 10.9% and 0.60.
- 2017+: 16.7% at 0.95, against 15.4% at 0.85. The bottom half earns -1.0% in that period.

High policy uncertainty predicts higher returns, as the risk-premium story says, and the EPU level is the steadiest of the three signals. As a timing book it only ties buy-and-hold on Sharpe and gives up CAGR. Next test: use it as a leverage modulator on the wheel (engine/experiments/epu_wheel_lev.py).

## EPU as a put-leverage switch on the final wheel (2026-12-15)

Script: engine/experiments/epu_wheel_lev.py. The final QQQ wheel sells puts at 1.5x when the lagged 30-day mean of daily EPU is high, and at 1.0x otherwise. Each rule is compared with constant leverage at the same average, following wheel_margin.py. Columns are CAGR / Sharpe / max DD.

| rule | avg lev | all | frontier at same avg | edge |
|---|---|---|---|---|
| above expanding median | 1.49x (on 96-99%) | 45.69 / 1.76 / -16.38 | 46.47 / 1.77 / -15.89 | -0.78 pt |
| above expanding 2/3 quantile | 1.42x | 44.73 / 1.75 / -14.83 | 44.03 / 1.78 / -15.07 | +0.70 pt |
| above rolling 3y median | 1.27x | 41.91 / 1.76 / -14.64 | 39.50 / 1.79 / -13.32 | +2.41 pt |
| below rolling 3y median (control) | 1.23x | 35.93 / 1.77 / -13.42 | 38.09 / 1.80 / -12.67 | -2.16 pt |

Because the EPU level trends upward, an expanding cut leaves the rule on almost all the time. The rolling 3-year median rule gains 2.4 points of CAGR over the frontier, and the opposite rule loses 2.2, so the sign agrees with the timing study. Even so, it has a lower Sharpe (1.76 against 1.79) and a deeper drawdown (-14.6 against -13.3) than constant leverage. Sharpe comes first, so this is refuted, and plain constant leverage stays the better way to add risk.

## Consumer sentiment and jobless claims as Nasdaq timing (2026-12-15)

Sources: Lemmon & Portniaguina 2006 (RFS), who find that high consumer confidence predicts low returns; Boyd, Hu & Jagannathan 2005 (JF), who find that rising unemployment is good news for stocks in expansions. Script: engine/experiments/sentiment_claims.py. Data: FRED UMCSENT, lagged one month, and ICSA, as a 4-week mean against a year earlier. Nasdaq from 1986. Books use rolling 36-month medians.

Slope t on the next 3 months [1986-2004 | 2005-16 | 2017+ | all]:
- Sentiment against its 36-month mean: -0.7, +1.9, +1.3, +0.6.
- Sentiment 3-month change: -2.9, +0.9, -0.1, -1.7.
- Claims against a year earlier: -1.0, -0.1, +5.3, +3.4.

Books, Sharpe [same periods], against buy-and-hold at 0.52, 0.58, 0.85, 0.60:
- Long only when claims are rising: 0.24, 0.22, 1.21, 0.43.
- Long only when sentiment fell over 3 months: 0.72, 0.43, 0.62, 0.62.

The sentiment signs flip between periods. The claims result exists only in 2017+, where the 2020 claims spike was followed by the rally. It is negative before 2017. Refuted.

## Calendar batch 2: payday, presidential cycle, January barometer (2026-12-15)

Scripts: engine/experiments/calendar_batch2.py (Nasdaq Composite from 1971) and engine/experiments/presidential_wheel.py.

- **Payday anomaly** (Ma & Pratt 2018). The days around the 15th are not different from other days: the monthly difference is +0.4 bp (t 0.1). Refuted.
- **January barometer** (Cooper, McConnell & Ovtchinnikov 2006). February to December returns +13.8% after an up January (n 37) against +2.7% after a down January (n 18). The difference is t 1.6 and appears in both halves. Weak.
- **Presidential cycle** (Stovall; Hensel & Ziemba). Mean Nasdaq return by year of the US presidential term: year 1 +13.8%, year 2 -0.5%, year 3 +30.5%, year 4 +10.3%. Year 3 beats the other years by +22.7% (t 3.2, n 13), and the pattern holds both before and after 2000.

Daily Nasdaq books, with cash at 0, Sharpe [1971-99 | 2000-16 | 2017+ | all]:

| book | 1971-99 | 2000-16 | 2017+ | all |
|---|---|---|---|---|
| buy-and-hold | 0.95 | 0.19 | 0.77 | 0.58 |
| cash in term year 2 | 1.10 | 0.19 | 1.17 | 0.69 |
| 1.5x in year 3, 0.5x in year 2 | 1.08 | 0.24 | 1.08 | 0.72 |

The 2017+ gain comes from 2018 and 2022 alone.

On the final wheel (2020-2026), puts at 1.5x in the chosen years, against constant leverage at the same average:

| rule | result | edge |
|---|---|---|
| year 3 | 33.40 / 1.84 / -11.02 | -0.30 pt |
| not year 2 | 41.76 / 1.73 / -16.06 | -0.25 pt |
| year 2 (control) | 36.37 / 1.81 / -12.32 | +0.63 pt |

The wheel does well in down years, so the cycle adds nothing to it, though the test has only 1-2 years per bucket. The cycle is real on the index but has a small n, and it is not adoptable on the wheel. Note that 2027 is a year 3.

Separate note: the flagship min_price A/B (5 and 10) could not run in this worktree. Under `deck-stack exec backend`, /app/.data is the worktree's empty, root-owned folder: the cached candles and reports are missing and studies.py cannot mkdir. This test is parked until it can run where the flagship data lives.

## NYC weather and Nasdaq returns (2026-12-15)

Sources: Saunders 1993 (AER); Hirshleifer & Shumway 2003 (JF), "Good day sunshine". Script: engine/experiments/nyc_weather.py. Data: NOAA GHCN-daily, Central Park raw CSV, deseasonalised. The return is the same-day Nasdaq return, so this is an upper bound on any tradable version.

| signal | 1971-99 | 2000-16 | 2017+ |
|---|---|---|---|
| dry day vs wet day | +11.7 bp (t 4.8) | +0.5 bp (t 0.1) | +0.8 bp (t 0.1) |
| sunshine % (data only to about 1977) | +10.2 bp (t 2.3) | n/a | n/a |

The effect is strong before publication and is gone since 2000. Refuted.

## Tax-loss selling and the turn of the year, top 500 (2026-12-15)

Sources: Reinganum 1983 (JFE); Grinblatt & Moskowitz 2004 (JFE). Script: engine/experiments/tax_loss_toy.py. Stocks are sorted into quintiles by YTD return at Dec 15. Each window compares the loser quintile with the winner quintile and with the equal-weight universe, from 2017 to 2025, with t taken over the 9 years:

| window | loser minus winner | loser minus EW |
|---|---|---|
| Dec 15 to year end | -0.53% (t -0.5) | -0.30% (t -0.4) |
| year end to Jan 15 | +0.84% (t 0.5) | +1.02% (t 1.0) |
| year end to Jan 31 | +0.48% (t 0.1) | +0.69% (t 0.3) |

The signs point the way the theory says, but individual years swing by ±5%. In large caps there is no tradable rebound. Refuted.

## Monetary regime, "don't fight the Fed" (2026-12-15)

Source: Jensen, Mercer & Johnson 1996 (JFE). Script: engine/experiments/fed_regime.py. The regime is the 6-month change in FEDFUNDS, with ±0.25 pt marking easing or tightening. Next-month Nasdaq return, mean % [1971-99 | 2000-16 | 2017+ | all]:

| regime | 1971-99 | 2000-16 | 2017+ | all |
|---|---|---|---|---|
| easing | +2.10 | -1.76 | +2.28 | +1.29 |
| tightening | +0.71 | -0.14 | +1.43 | +0.70 |

Book Sharpe for the full sample:
- Buy-and-hold: 0.58.
- Out when tightening: 0.56.
- Only when easing: 0.38.

The Fed cuts during crises (2001, 2008), so easing months lost in 2000-16. Refuted.

## Oil price changes predicting Nasdaq returns (2026-12-15)

Source: Driesprong, Jacobsen & Maat 2008 (JFE), "Striking oil". Script: engine/experiments/oil_predicts.py. Data: FRED WTISPLC, monthly, from 1971.

The slope t of next-month Nasdaq returns on the 1-month oil change is -2.4 in 1971-99, +1.2 in 2000-16 and -0.2 in 2017+. Over all years it is -0.8.

A book that steps out after an above-median oil rise has a Sharpe of 0.37-0.47 over all years, against 0.58 for buy-and-hold. The effect existed before publication and then flipped sign. Refuted.

## Strategy momentum on the wheel's own equity curve (2026-12-15, wheel_equity_mom.py)

Source: [Ehsani & Linnainmaa 2022](https://doi.org/10.1111/jofi.13131), "Factor momentum and the momentum factor": a strategy's own recent return predicts its next return. Rule: sell puts at 1.5x when the final wheel's own trailing k-day return (known the day before) is positive, else 1.0x. Each rule is compared with constant leverage at the same average (the frontier). Columns are all / IS ≤2023 / OOS 2024+.

| rule | avg lev | all | IS | OOS | edge vs frontier |
|---|---|---|---|---|---|
| constant 1.3x | 1.30 | 40.35 / 1.79 / -13.71 | 42.98 / 1.89 / -11.94 | 38.04 / 1.70 / -13.71 | |
| 5d > 0 | 1.39 | 42.99 / 1.80 / -15.83 | 43.94 / 1.95 / -13.56 | 42.99 / 1.68 / -15.83 | -0.03 |
| 10d > 0 | 1.40 | 41.95 / 1.77 / -17.12 | 42.41 / 1.93 / -12.35 | 42.58 / 1.65 / -17.12 | -1.39 |
| 15d > 0 | 1.41 | 40.34 / 1.83 / -13.75 | 43.94 / 1.95 / -13.75 | 36.95 / 1.73 / -13.31 | -3.21 |
| 21d > 0 | 1.41 | 40.32 / 1.84 / -13.39 | 44.24 / 1.97 / -12.60 | 36.52 / 1.72 / -13.39 | |
| 21d ≤ 0 (control) | 1.08 | 34.23 / 1.73 / -13.24 | 33.12 / 1.87 / -11.48 | 36.51 / 1.65 / -13.24 | +0.26 |

The first run also tested:
- equity > 50d SMA: edge -0.48.
- equity > 100d SMA: edge -1.46.
- 63d return above its median: edge -3.55.

Every CAGR edge is negative. The small Sharpe gain at 15/21 days (+0.05) does not appear at 5/10 days and costs CAGR out of sample. Refuted.

## Fed net liquidity and M2 growth vs the Nasdaq (2026-12-15, fed_liquidity.py)

Sources: the popular claim that net liquidity drives stocks (WALCL - TGA - reverse repo), and the older money-growth literature (Sprinkel 1964; Rozeff 1974 found it already priced). Data are FRED WALCL, WTREGEN, RRPONTSYD and M2SL (M2 lagged 1 extra month for publication). Nasdaq is NASDAQCOM.

Weekly slope t of the next 1/4/13-week Nasdaq return [2003-12 | 2013-19 | 2020+]:
- Net liquidity 4w change, next 4 weeks: -3.9 | +2.4 | +3.8.
- Net liquidity 13w change, next 13 weeks: -4.8 | +2.9 | +8.8.
- WALCL alone has the same sign pattern.

The sign flips after QE began: in 2003-12, liquidity growth predicted lower returns. Even so, a book that is long only when the 4w change is above its expanding median beats buy-and-hold on Sharpe in all three periods: 0.50 / 1.29 / 0.94 against 0.48 / 1.14 / 0.72 (all years 0.78 vs 0.69). The 13w book does not.

M2 growth predicts the wrong way: high M2 growth is followed by lower returns in 1972-94, and the sign is unstable after. M2 is refuted.

Net liquidity 4w is a weak lead. Next: test it as a put-leverage switch on the wheel (2020+ only).

### Net liquidity as a wheel put-leverage switch (2026-12-15, wheel_liq_lev.py, wheel_liq_lev2.py)

Rule: sell puts at 1.5x when the k-week log change of net liquidity (WALCL - TGA - RRP) is above its expanding median, else 1.0x. The Wednesday level is used from Friday. Results are compared with constant leverage at the same average. Columns are all / IS ≤2023 / OOS 2024+.

| rule | avg lev | all | IS | OOS | CAGR edge |
|---|---|---|---|---|---|
| constant 1.3x | 1.30 | 40.35 / 1.79 / -13.71 | 42.98 / 1.89 / -11.94 | 38.04 / 1.70 / -13.71 | |
| 2w > median | 1.24 | 41.24 / 1.71 / -16.12 | 44.83 / 1.79 / -12.60 | 37.89 / 1.63 / -16.12 | +2.80 |
| 4w > median | 1.23 | 44.28 / 1.78 / -14.17 | 47.61 / 1.92 / -10.95 | 41.27 / 1.66 / -14.17 | +6.07 |
| 4w > 0 | 1.26 | 44.43 / 1.79 / -14.09 | 47.66 / 1.92 / -10.95 | 41.54 / 1.67 / -14.09 | +5.19 |
| 6w > median | 1.22 | 43.30 / 1.77 / -13.16 | 45.81 / 1.87 / -11.88 | 41.34 / 1.69 / -13.16 | +5.29 |
| 8w > median | 1.21 | 41.97 / 1.77 / -14.02 | 44.20 / 1.88 / -11.15 | 39.95 / 1.66 / -14.02 | +4.43 |
| 13w > median | 1.20 | 41.81 / 1.77 / -13.32 | 43.70 / 1.85 / -11.73 | 40.24 / 1.69 / -13.32 | +4.43 |
| 4w, 1 extra week lag | 1.23 | 44.15 / 1.77 / -13.16 | | | |
| 4w, 2 extra weeks lag | 1.23 | 39.40 / 1.79 / -13.82 | 39.32 / 1.98 / -11.92 | 40.73 / 1.66 / -13.82 | +1.27 |
| 4w < median (control) | 1.27 | 33.77 / 1.75 / -12.09 | 35.82 / 1.77 / -12.09 | 31.93 / 1.76 / -11.93 | -5.61 |

The CAGR edge is real and robust: it holds in every window, holds in both halves, and the control is the mirror image. Sharpe never beats the frontier, though: it is 1.71-1.79 against about 1.80, and the OOS Sharpe is 1.66 against 1.70 for constant 1.3x. The leverage lands in the liquidity-up weeks, which raises CAGR but also volatility.

Verdict: CAGR-only candidate, not adopted (Sharpe first). The best CAGR version is 4w > median: +3.2 pt OOS CAGR over constant 1.3x at a lower average leverage.

## Baker-Wurgler investor sentiment vs Nasdaq (2026-12-15, bw_sentiment.py)

Source: [Baker & Wurgler 2006](https://doi.org/10.1111/j.1540-6261.2006.00885.x), JF. The claim is that high sentiment is followed by low returns. Data is Wurgler's public file (SENT and orthogonalized SENT^, monthly, ends 2018-12), and the Nasdaq series is NASDAQCOM.

Slope t of the next 12-month return [1972-94 | 1995-2018]:
- SENT: +1.6 | -7.1.
- SENT^: +1.8 | -7.7.

The negative sign appears only in 1995-2018, which is the dot-com bubble and its crash. Before that the sign is positive.

The book that is long in low-sentiment months loses to buy-and-hold in 1972-94: Sharpe 0.20 against 0.52. Over all years it is 0.50 against 0.53.

The data stops in 2018, so it can't be used live anyway. Refuted.

## Combination forecast of the equity premium (2026-12-15, combo_forecast.py)

Source: [Rapach, Strauss & Zhou 2010](https://doi.org/10.1093/rfs/hhp063), RFS. The method takes the mean of expanding-window single-predictor OLS forecasts, using the Goyal-Welch monthly predictors (dp, dy, ep, de, svar, b/m, ntis, tbl, lty, ltr, tms, dfy, dfr, infl), on the CRSP S&P 500 excess return. Data is Goyal's public file.

Out-of-sample R² against the historical mean [1965-94 | 1995-2009 | 2010+ | all]: +1.54% | -0.47% | -0.40% | +0.55%. The paper's positive R² comes from its own sample. After 1995 the forecast is worse than the plain historical mean.

Timing books (Campbell-Thompson weight, γ = 3, clipped 0-1.5) by excess Sharpe:
- Combination: 0.42.
- Historical mean: 0.38.
- Buy-and-hold: 0.45.

The in/out version is always in, because the combination forecast never goes below zero. Refuted.

## Capital gains overhang, top 500 (2026-12-15, xs_cgo.py)

Source: [Grinblatt & Han 2005](https://doi.org/10.1016/j.jfineco.2004.10.006), JFE. Under the disposition effect, stocks with large unrealized gains (price above a turnover-weighted reference price) keep rising, and the paper finds this subsumes momentum.

Shortcut: there are no share counts here, so daily turnover is taken as 0.4% × volume / its 1-year mean, which assumes 100% annual turnover for every stock. The test is a monthly quintile sort, running 2017-2026 over 110 months.

| signal | quintiles Q1..Q5 % / month | Q5-EW [all / ≤2021 / 2022+] |
|---|---|---|
| overhang | +0.32 +0.81 +0.58 +0.62 +1.12 | +0.43% t 1.3 / +0.41% t 1.1 / +0.45% t 0.8 |
| 12-2 momentum (control) | +0.18 +0.73 +0.61 +0.66 +1.09 | about the same |
| 52-week-high ratio (control) | +0.05 +0.85 +0.88 +0.84 +0.68 | +0.03% t 0.1 |

The overhang sort is the same as plain momentum, with t < 2, so it adds nothing over the momentum the flagship already uses. Refuted (flagship veto untestable here).

## Output gap / price-to-GDP timing (Cooper & Priestley 2009, Rangvid 2006), 2026-12-15
output_gap.py: real-time quadratic-trend gap of log INDPRO (lagged 1 month) predicts Nasdaq next-12m returns negatively
(slope t -4.0 1972-94 | -2.0 1995-2009 | -2.8 2010+ | -4.0 all), but the low-gap long book loses to buy-and-hold in 2 of 3
periods on Sharpe (0.64/0.25/0.79 vs 0.52/0.40/0.90; all 0.61 vs 0.57). Price/GDP: t -7.2/-6.2/-1.1, never below its
expanding median after 1995, so useless as a switch.
wheel_gap_lev.py (puts at 1.5x when gap low, else 1.0x): gap < 0 is on every day since 2020 (= constant 1.5x, edge 0);
gap < expanding median 46.36/1.76/-16.05 avg 1.45x edge +1.31; gap < 10y median 41.34/1.76/-13.57 avg 1.32x edge +0.45
(on 98% IS, 19% OOS). Sharpe at or below the frontier (1.77-1.79). Refuted.

## Excess CAPE yield / 1/CAPE / Fed model timing (Shiller-Black-Jivraj 2020, Asness 2003), 2026-12-15
cape_ecy.py, Goyal-Welch monthly data to 2024-12 (CRSP S&P VW). Next-12m excess return slope t [1927-64 | 1965-94 |
1995-2009 | 2010+ | all]: 1/CAPE +13.9/+5.4/+5.3/+5.0/+10.3, ECY +10.8/+4.2/+3.4/+5.7/+12.9, Fed model +6.5/+0.2/-0.3/+0.9/+8.1.
Long-when-above-expanding-median books (CAGR / excess Sharpe / DD), B&H +9.9% 0.46 | +9.9% 0.28 | +7.9% 0.34 | +14.3% 0.92 |
all +10.3% 0.44 -85: ECY 0.60 | 0.21 | -0.05 | 0.81 | 0.43 (DD -36), 1/CAPE out of the market all of 2010+, Fed model 0.45 all.
Valuation predicts long-horizon returns but a switch built on it loses to B&H in every period after 1964. Refuted, no
wheel lever test (signal below median almost all of 2010+, data end 2024).

## Relative T-bill rate / bill change / term spread timing (Campbell 1987, Ang-Bekaert 2007), 2026-12-15
rel_bill.py, Goyal-Welch monthly to 2024-12. Next-12m excess slope t [1927-64 | 1965-94 | 1995-2009 | 2010+ | all]: relative
bill (tbl - 12m mean) -1.3/-6.8/+4.7/-2.6/-3.0, bill 12m change -0.2/-6.9/+3.9/-1.9/-2.4. Long-when-below-median books, excess
Sharpe: relative bill 0.12/0.51/0.13/0.89/0.29, bill change 0.18/0.68/0.07/0.70/0.34, inverted term spread 0.22/0.53/0.20/0.62/0.31
vs B&H 0.46/0.28/0.34/0.92/0.44. Works only in the 1965-94 rate era (the papers' sample), sign flips 1995-2009. Refuted.

## Average stock correlation (Pollet & Wilson 2010), 2026-12-15
wheel_avgcorr.py: rho = var(EW return) / mean(stock vol)^2 over 63 sessions on the top 500 (2017+), previous close.
Next-month QQQ correlation 2022+: -0.00 (t 0.0). Wheel puts 1.5x when rho high: > expanding median 39.48/1.76/-13.16 avg
1.20x edge +2.23; > 1y median 41.00/1.69/-14.11 avg 1.23x edge +2.82; control (rho low) edge -1.86. Sharpe below the
constant-leverage frontier (~1.80). Refuted.

## Aggregate tail risk (Kelly & Jiang 2014), 2026-12-15
wheel_tailrisk.py: monthly Hill estimator on all top-500 daily returns below the pooled 5th percentile (2017+). Next-month
QQQ: corr -0.14 t -1.5 (2017-21 t -1.4, 2022+ t -0.6), the wrong sign. Wheel puts 1.5x the month after high tail risk: edge
-0.22 (Sharpe 1.75); the low-tail control +0.62 (1.76). Frontier Sharpe ~1.80. Refuted.

## Buyback blackout windows, 2026-12-15
wheel_blackout.py: calendar blackout = 14 days before a quarter end through 30 days after (51% open days). Open minus blackout
mean daily return, t: QQQ +0.4 (to 2019) / -0.2 (2020+), SPY +0.4 / -0.7; open-only books lose to B&H on Sharpe in every
case (QQQ 2020+ 0.45 vs 0.75). Wheel puts 1.5x in the open window: 37.54/1.70/-12.90 edge -1.43; the reverse (1.5x in the
blackout) 40.33/1.81/-13.12 edge +1.70 vs frontier 1.79, consistent with a t < 1 return gap. No effect. Refuted.
(data.bars history for QQQ/SPY starts later than 2000 in this cache, so "2000-2019" is the cached part only.)

## Jobs report (NFP) announcement premium (Savor & Wilson 2013), 2026-12-15
wheel_nfp.py: BLS rule dates (third Friday after the week of the 12th), bars from 2016-12. Release-day minus other-day
mean return t: QQQ -0.4 (<=2023 -0.1, 2024+ -0.5), SPY +0.2 (+0.9 / small). Wheel puts 1.5x the session before: edge -0.66
(Sharpe 1.83 at avg 1.02x); NFP week 34.97/1.73/-13.70 edge +0.01; control (other weeks) +0.35. No premium. Refuted.

## Cross-sectional return dispersion (Maio 2016, Stivers-Sun 2010), 2026-12-15
wheel_dispersion.py: std across the top 500 of 21-session returns, previous close. Next-month QQQ corr +0.04 t +0.4
(2017-21 +0.6, 2022+ -0.2). Wheel puts 1.5x when dispersion is low (the paper's good state): expanding median edge -1.20,
1y median edge -1.54 (Sharpe 1.73-1.75); the reverse control +1.65 at Sharpe 1.76 < frontier ~1.80. Refuted.

## VIX expiration cycle, 2026-12-15
wheel_vixexp.py: VIX expiry = Wednesday 30 days before next month's third Friday. QQQ mean daily return vs other days
[<=2023 (bars from 2016-12) | 2024+]: 5 sessions before +13.2 vs +6.4 bp t +0.8 | +10.7 vs +5.6 t +0.4 (VIX drifts -0.06/-0.09
per day, the claim holds weakly); expiry day t -1.1 | -1.4; 5 sessions after -5.7 vs +12.4 t -2.3 | +15.1 vs +4.2 t +0.9 (flips).
Wheel puts 1.5x the 5 sessions before expiry: 37.68/1.71/-11.94 avg 1.12x edge +2.61 but Sharpe below the frontier 1.81 and
the gain is in-sample (IS 43.33, OOS 31.80); 5 sessions after (control) edge -1.11. Refuted.

## Correlated stress reversal (Quantpedia 2025), 2026-12-15
wheel_stress_rev.py: stress day = QQQ 3-day < -3% with HYG 3-day < -1% or VIX 3-day > +25%; control = equity-only pullback.
QQQ next 5d after stress +0.25% vs +0.39% (t -0.3) <=2023, +1.59% vs +0.32% (t +1.3) 2024+; the equity-only pullback is the
stronger bounce IS (+2.44%, t +3.6) and fades 2024+ (t +0.4): the confirmation claim does not hold. Wheel puts 1.5x the 5
sessions after stress: 39.58/1.70/-13.27 avg 1.09x (IS 40.04/1.75, OOS 39.82/1.67) vs frontier 34.30/1.81/-10.88, CAGR edge
+5.29 in both halves but Sharpe 1.70 below the frontier and DD worse; control edge +0.02. Sharpe-first: refuted; CAGR-only
note next to the net-liquidity lever.

## Factor ETF momentum rotation (Quantpedia #1266), 2026-12-15
factor_etf_rotation.py: MTUM/VLUE/QUAL/USMV/SIZE/IWM/SPY, month-end top-1/top-2 by 3/6/12-month return, 2016+. Best top 1 by
12m 12.7% / 0.70 / -34.1 (<=2021 11.3 / 0.61, 2022+ 14.2 / 0.80) vs SPY 12.0 / 0.71, QQQ 18.2 / 0.84, equal weight 10.2 / 0.63;
other lookbacks at or below SPY. No edge over SPY and far below the wheel (Sharpe 1.83). Refuted.

## Overnight returns / daytime reversals (Akbas-Boehmer-Jiang-Koch 2022 JFE), 2026-12-15
xs_daytime_reversal.py: monthly frequency of positive-overnight-then-negative-day (NR) minus the reverse (PR), top 500 by dollar
volume, quintiles of next-month return 2017+. NR - PR: +0.58 +0.64 +0.66 +0.80 +0.60, Q5-Q1 +0.02% t +0.1 (<=2021 +0.39% t +1.1,
2022+ -0.35% t -0.7); NR alone and the 12-month average of NR - PR also |t| <= 1.5 with signs flipping between halves. The
paper's 1993-2017 effect is not there in large caps 2017+. Refuted.

## Price delay (Hou-Moskowitz 2005 RFS), 2026-12-15
xs_price_delay.py: D1 = 1 - R2(same-week market) / R2(+4 lagged weeks), 52 weekly returns, equal-weight top-500 market, quintile
sort of next-month returns 2017+: +0.68 +0.71 +0.72 +0.68 +0.58, Q5-Q1 -0.10% t -0.3 (both halves |t| <= 0.3). The delay premium
is a small-cap friction effect; absent in the top 500. Refuted.

## Vol-of-vol (Baltussen-van Bekkum-van der Grient 2018 JFQA), 2026-12-15
xs_volofvol.py: std/mean of 12 monthly realized vols (price-based; the paper uses option IV), top 500, 2017+: quintiles +0.72
+0.67 +0.80 +0.60 +0.56, Q1-Q5 +0.17% t +0.6 (<=2021 +0.41% t +0.8, 2022+ -0.05% t -0.1). Realized vol control: hump-shaped,
Q1-Q5 0.00%. Refuted.

## Overnight price jumps (Bahcivan-Dam-Gonenc 2025, SSRN 5648748), 2026-12-15
xs_overnight_jumps.py: jump = overnight return beyond 3 sd of the trailing 60-day overnight returns; month's jump sum, sorted
among stocks with a jump (zeros tie and empty the middle quintiles), top 500, 2017+: quintiles +0.75 +0.50 +0.42 +0.92 +0.73,
Q1-Q5 +0.01% t 0.0 (halves +0.31 t +0.4 / -0.29 t -0.3). Month's total overnight return as control also |t| <= 0.2. The
paper's contrarian effect is a broad-universe (9,283 stocks) result, absent in the top 500. Refuted.

## 52-week low proximity, 2026-12-15
xs_52wk_low.py: top 500, 2017+. Price / 52-week low quintiles +0.26 +0.35 +0.78 +0.75 +1.10, Q1-Q5 -0.84% t -1.3 (<=2021 -1.09
t -1.7, 2022+ -0.63 t -0.6); 52-week range position +0.21 +0.59 +0.70 +0.87 +0.91, Q1-Q5 -0.70% t -1.3, both halves same sign.
Monotonic and stable but t < 2 and it is the momentum effect seen through the low anchor; the flagship's 52-week-high veto/tilt
was already refuted and its picks are rarely near lows. Weak, no trade.

## Treasury quarterly refunding announcements (QRA), 2026-12-15
qra_event.py: refunding Wednesday = Jan/Apr/Jul/Oct 29th through the 4th of the next month, QQQ 2017+. QRA day <=2022 +78.7 bp
vs +5.3 (t +2.0, n 23, hit 70%), 2023+ -7.9 bp (t -0.5, n 16) once the QRA became a watched event; day before and 3 sessions
after |t| <= 0.9. Most QRA Wednesdays are FOMC decision days, so the pre-2023 number is the FOMC-day drift (already covered).
Refuted.

## Put/call ratio as put-writing switch (Pacific-Basin FJ 2025, Taiwan), 2026-12-15
wheel_pcr_lev.py: Cboe USI:PCC / USI:PCCE 5-day mean z vs previous 60 sessions (TradingView fetch, `deck-stack exec tv --
tv/tv_fetch.js USI:PCC D 2000`; the tv cache is per worktree). Wheel puts 1.5x while z > 1 (fear, 22% of days): 37.88 / 1.77 /
-14.65 avg 1.11x vs frontier 34.81 / 1.81 / -11.12, edge +3.07 (PCCE +3.18, z > 0.5 +1.98); IS 36.48 / 1.97 is at the IS
frontier, the gain is all 2024+ (40.96 / 1.66). Complacency control (z < -1) edge -2.39, so the sign is right, but Sharpe is
below the frontier and the edge is one regime. Sharpe-first: refuted; CAGR-only note next to net liquidity and stress reversal.

## Box manufacturing index (Quantpedia 2025, Belobrad), 2026-12-15
box_index.py: FRED IPN32221S (paperboard containers, NSA) and IPG3222S (converted paper), YoY of the 3-month mean, 1 month
late, Nasdaq Composite 1972+. Next-month slope t -1.7 / +0.2 / +0.7 [1972-94 | 1995-2009 | 2010+]; 12-month slope negative
(t -3.3 all, contrarian, a business-cycle valuation effect, not a lead). Long-when-growing books at or below buy-and-hold
in every period (2010+ Sharpe 0.84 vs 0.98). Refuted.

## 2026-12-15 Combined CAGR-only put levers + placebo check (wheel_combo_lev.py, wheel_lev_placebo.py)

Votes of the three CAGR-only levers (net liquidity 4w change > expanding median, 5 sessions after a QQQ/HYG/VIX stress day,
Cboe put/call 5d z > 1), puts 1.5x when on, vs constant leverage at the same signal-day average (frontier):
- any of 3: avg 1.32x, 44.97 / 1.78 / -15.06, frontier 41.06 / 1.79, edge +3.91.
- at least 2 of 3: avg 1.10x, 41.39 / 1.73 / -13.75 (IS 42.58/1.82, OOS 41.07/1.66), frontier 34.45 / 1.81, edge +6.94.
- all 3 (2-3% of days): 35.32 / 1.75 / -13.76, edge +3.67.
- stress or pcr: avg 1.16x, 41.45 / 1.71 / -14.54, edge +5.33.

Worry: lev only sizes puts at sale, assigned 1.5x lots persist, so the edge could be extra exposure, not timing. Placebo:
each signal circularly shifted by 6 random offsets (same on-share and clustering).
- net liquidity: real +6.07 vs placebo mean -1.56 (sd 1.86), 0/6 placebos >= real.
- stress reversal: real +5.29 vs -0.01 (sd 1.53), 0/6.
- put/call z > 1: real +3.07 vs +1.45 (sd 2.37), 2/6: noise, drop it.
- at least 2 of 3: real +6.94 vs -0.16 (sd 2.39), 0/6.
Verdict: the net-liquidity and stress CAGR edges are timing, not exposure. Still Sharpe below the frontier (1.70-1.78 vs
~1.81), so CAGR-only; not adopted (Sharpe first). PCR lever refuted.

## 2026-12-15 Applying the timing levers to the wheel, Sharpe first (wheel_lever_apply.py)

Signals: net liquidity, stress reversal, at least 2 of 3 (put/call dropped after the placebo), plus a September put cut
(september_effect.py: September is the worst S&P month in every period since 1927, mean -0.80% vs +1.12%, t -3.2, but
down in only 52% of years; since 2010 t -1.6; Q4 after a down September no worse since 1990). Put sizing hi when on, lo
when off; frontier = constant leverage at the same average (0.5x 15.92/2.00/-5.00 ... 1.0x 31.29/1.83/-9.56 ... 1.5x
46.96/1.77/-16.05).
- liq or stress, on 1.0x / off 0.7x: 30.00 / 1.84 / -8.65 (IS 1.94, OOS 1.76), Sharpe vs frontier +0.00, CAGR +2.43.
  Best of all variants: vs the live wheel -1.3 CAGR for +0.01 Sharpe and DD -8.65 vs -9.56. A tie.
- liq or stress, on 1.5x / off 1.0x: 44.59 / 1.78 / -14.01, Sharpe -0.01, CAGR +4.40.
- liq and stress, at least 2 of 3, stress only: Sharpe -0.04 to -0.17 vs frontier in every variant.
- Not September (cut puts in September): CAGR edge -0.5..+0.1, Sharpe -0.02..-0.04. September effect does not help the wheel.
Verdict: the levers give CAGR at a fixed average leverage but never Sharpe. No Sharpe-first application exists; not adopted.

## 2026-12-15 Options-flow post: breadth washout and bear-put patterns (breadth_washout.py)

Reddit r/options "I ran millions of backtests ... options flow" (2026): 8 patterns picked from ~700 million tried, claimed
+14.6%/signal, Sharpe 3.18 on OPRA quotes 2022-2026. Six patterns need proprietary flow / dark pool data (untestable here).
The two on public data, with the top 500 by dollar volume for breadth (share above the 50-day SMA, median 59%, < 28% on
11.6% of days since 2017) and first day of each episode only:
- Breadth washout (< 28%, long): next 5d QQQ +1.49% vs +0.38% all days, t +1.6, n 31. Only 2017-2021 (t +2.8, n 14,
  mostly 2018/2020 crashes); 2022+ +0.27 vs +0.25, t 0.0 (n 17), and 2022+ is the post's own sample. Next 10d t +0.8.
  Leaders (top-50 dollar volume) the same. Deeper washout (< 20%) weaker.
- Bear puts (QQQ < 50d, VIX > 20, breadth >= 28%): next 10d QQQ -0.39% vs +0.76%, t -1.1; 2022+ t -0.6. Right sign, not significant.
Verdict: refuted on the underlying; with ~700M patterns searched, the claimed stats are a multiple-testing artefact until
shown otherwise. Options would only lever the same direction.

## 2026-12-16 Real S&P deviation from exponential trend (trend_deviation.py)

Advisor Perspectives "Regression to Trend" chart (Nov 2026: real S&P +200% above trend, vs 1929 +77%, 2000 +101%).
Goyal-Welch monthly 1871-2024 (file ends 2024-12: +170% then, full-sample and real-time fit agree).
- Predicts long-horizon real returns: slope t next 1/5/10 years (overlapping, real-time trend) -7.5 / -15.1 / -24.6 all
  periods; overlap inflates t by about sqrt(h), so the 10-year t is about -2.2 after adjustment. Same sign every period.
- As a timer it loses: in stocks only below the expanding median 6.4% CAGR / excess Sharpe 0.29 vs buy-and-hold
  10.3% / 0.45; 1990+ 3.0% / 0.11 vs 11.0% / 0.61 (out of the market almost all of 1995-2026). Below +50%: 7.7% / 0.34.
  Below +100%: 10.0% / 0.45 (tie; 1990+ Sharpe 0.65 vs 0.61 but DD -50 either way).
Verdict: a valuation statement (low 10-year expected returns, like CAPE), not a timing signal; nothing for the wheel.

## 2026-12-16 "How to buy stocks near their lows" (Reddit post), refuted
`engine/experiments/xs_buy_lows.py`. Top 500 by dollar volume, 2017+, stocks down at least 30% from their 252-day high. First signal per stock per 60 sessions; excess return vs the equal-weight live universe; t from monthly means [all | 2017-21 | 2022+].
- Control (any day while fallen): 20d +0.03% (t -0.1), 60d -0.31% (t -1.1).
- 5 EMA crosses above 20 EMA: 20d +0.35% (t +0.4, n 1495); 60d -0.21%, and 2022+ t -2.7.
- Basing 5-15% above the 52-week low, no new low in 20 sessions: 20d +0.52% (t +0.6); 2017-21 +2.24% (t +1.2), 2022+ +0.12%; 60d -0.69% (t -2.0).
- Right side of the V (back above the level 10 sessions before the low): 20d -0.06%; 60d -1.78%, and 2022+ t -2.0.
- Waterfall (-25% in 20 sessions), first up day: 20d -2.25%, 60d -2.05%, win 42-43%.
- No entry beats buying the fallen stock on any day; the V and waterfall entries are worse. Fundamentals (4M, DCF) and sentiment (analyst cuts) not testable without the data.

## 2026-12-16 FINRA weekly dark-pool (ATS) and retail OTC volume, refuted
`engine/experiments/xs_darkpool.py`. Data: FINRA free API (otcMarket/weeklySummary, tier 1, ATS_W_SMBL and OTC_W_SMBL), 260 weeks from 2021-12-06; each week is used 18 days after it starts (publication lag). Shares are taken as a fraction of consolidated weekly volume. Top 500 by dollar volume, monthly quintile sort, next-month return [2022+ | 2022-23 | 2024+], 54-58 months.
- ATS share of volume: Q1-Q5 -0.16% (t -0.4); Q5-EW +0.02%.
- ATS abnormal volume (4 weeks / prior 26): Q1-Q5 -0.17% (t -0.5), and the halves flip sign (+0.48 / -0.52).
- Change in ATS share vs 3 months ago: Q5-EW +0.14% (t +0.9); 2022-23 t +1.4, 2024+ t +0.1.
- Retail OTC share: Q1-Q5 +0.10% (t +0.3).
- Change in retail share: Q1-Q5 +0.09% (t +0.4).
- 12-2 momentum control: Q5-Q1 +1.47% (t 1.5), so the sample can detect a known effect of that size.
- No dark-pool or retail-flow signal reaches |t| 1.6 overall. Paid "dark pool print" feeds (block-level, real-time) are a different product and remain untested; the free weekly aggregates carry no stock-selection edge here.

## 2026-12-16 Pocket pivot and Minervini VCP breakout, refuted
`engine/experiments/xs_pocket_vcp.py`. Top 500 by dollar volume, 2017+, first signal per stock per 20 sessions, excess vs the equal-weight live universe, t from monthly means [all | 2017-21 | 2022+]. Control = stocks in the trend template on any day.
- Control: 20d +0.18%, 60d +0.43%.
- Pocket pivot: 20d -0.15% (t -1.5; 2017-21 t -3.0), 60d -0.10%.
- Pocket pivot inside the trend template: 20d -0.04%, 60d +0.33%.
- VCP breakout on 1.5x volume (n 2650): 5d -0.01%, 20d +0.03%, 60d +0.71% (t +1.6; halves +0.62 / +0.94), only +0.28% over the control.
- Plain 20-day-high breakout in the template: 20d +0.30%, 60d +0.40%.
- Breakouts and volume pivots add nothing over owning the trend-template stock on any day, and the template itself barely beats the market.
## 2026-12-16 Era decay: do old-data signals still work in the retail era? (`engine/experiments/era_decay.py`)
User concern: 1990s-2016 backtests test a market with far fewer retail traders (zero commissions 2019-10, the 2020-21
retail boom, 0DTE 2022+). yfinance SPY 1993+, QQQ 1999+, IWM 2000+; eras A 1993-2008, B 2009-2019, C 2020-2026.
Signal-day excess next-day return vs the era's mean day, bp (t); C vs A+B Welch t.
- Short-term reversal (RSI2<10, 3 down days): SPY A +28.8 (t 3.1), B +5.6 (0.6), C +41.6 (2.9); QQQ A +50, B +8, C +35.
  Not decay, not a retail effect: C is 2020 (SPY RSI2 +149 bp in one year, autocorr -0.32). SPY 2021-26 without 2020:
  autocorr about -0.05, RSI2 excess +25 bp t 1.7; it tracks volatility (2008, 2020, 2022, 2025 strong; calm years ~0).
- No C-vs-A+B break reaches |t| 2 on any of 13 rows x 3 ETFs. Closest: Monday QQQ +17.6 bp (t 1.7), IWM +17.0 (1.6).
- Effects that faded after 2008 (before the retail boom): overnight-minus-intraday SPY +5.8 bp (t 3.0) -> +0.9 / +2.2;
  QQQ +12.3 (2.7) -> +2.1 / +2.4. IWM overnight still +9.5 (2.4) in C. 12m TSMOM timing beat B&H only in A
  (dSharpe +0.21..+0.39), negative in B and C. SMA200 mixed (+0.15..+0.19 in C, -0.06..-0.31 in B).
- Short-vol premium survives but QQQ VXN-RV shrinks: 5.1 -> 4.0 -> 2.7 vol pts (t 2.5, 77% of months > 0); SPY VIX-RV
  flat 3.0 / 4.4 / 3.5. RVX not on yfinance.
- Calendar (turn of month, Halloween) no edge in any era.
Takeaway: the risk is real for effects that died (overnight drift, 12m TSMOM): a 1993+ average flatters them. But no
signal shows a new retail-era edge hidden by old data; most "edges" in C come from the 2020 crash. Our live/research
core already avoids old data: QQQ wheel on 2020+ OPRA, flagship 2016-09+, judged 2021+. Their risk is the opposite:
one short regime, no 2000-02 or 2008 bear in sample (see the synthetic dot-com stress).
## 2026-12-15 Bollinger lower band + low RSI confluence, refuted
`engine/experiments/bb_rsi_confluence.py`. Signal: close < BB(20,2) lower band and RSI14 < 30 (also < 35, < 25), read at
the close; events 10+ sessions apart; excess = forward return minus the unconditional mean; placebo = random days.
TradingView daily closes (SPX 1947+, NDX 1985+, SPY 1993+, QQQ 1999+, IWM 2000+), halves split at each series' midpoint.
- Confluence adds nothing over RSI < 30 alone: RSI < 30 almost always sits under the lower band (QQQ 37 of 39 events).
- SPX 1947+: no bounce (5d +0.15% t 0.63, 20d +0.21% t 0.43). SPY/IWM: signs flip between halves.
- QQQ/NDX 5d bounce is real: QQQ +2.14% t 3.28 (n 37), NDX +1.38% t 1.98, but the 2nd half carries it (n 19-24,
  2020/2022 crash clusters); 20d fades.
- Final QQQ wheel, puts 1.5x for 10 sessions after a QQQ signal: 35.55% / Sharpe 1.74 / DD -11.0 (RSI<30) and 36.14 /
  1.74 (RSI<35) vs plain 1.15x 36.34 / 1.80 / -11.7 and final 31.29 / 1.83. Loses to plain leverage. OOS 2024+ 30.6 vs
  29.6 final, tiny.
- Top-10 US stocks (point in time) 20d minus SPY: confluence +1.38% t 1.39 (n 74) vs every top-10 day +0.66%; BB only
  +1.25%. Edge over the base < 1%, t < 1. Refuted.

## 2026-12-16 Bollinger lower band + low RSI, standalone dip buy (no options), refuted; breadth version weak
`engine/experiments/bb_rsi_standalone.py`, 2021+ only (columns all | 2021-2023 | 2024+, CAGR / Sharpe / DD), 10 bp a
side, idle cash earns 0. Top 500 by dollar volume each January, delisted included (2,987 ticker-years). SPY 10.8% /
0.69 / -25.4; equal-weight universe 5.5% / 0.38 / -31.6.
- Per trade it looks great: BB & RSI<30, exit close > SMA20: 4,744 trades +1.96% t 14.5 win 67%, 13 days. The book
  loses: 10 slots -4.7% / -0.08 / -36.5 (5 slots -4.2%, 20 slots +1.9%). Reason: the mean is carried by mass-signal
  capitulation days (up to 166 signals at once); slots are already full from the first falling knives of the selloff.
  Trades the 10-slot book takes average -0.1..+0.7%, whatever the ranking (lowest RSI, highest, random).
- Every variant below SPY: best stock book BB & RSI<25 exit after 5 days 1/max(10, n) per signal 9.1% / 0.52 / -23.9;
  RSI<30 and <35 books 1.2% down to -10%. BB only and RSI only both worse than the confluence; next-close entry -5.0%.
- Single index, all in on a signal: SPY BB & RSI<30 exit mid 4.9% / 0.71 / -6.3 in the market 4% (7 trades); QQQ 5.2%
  / 0.61; NDX 4.7% / 0.60. Sharpe ties buy and hold at a fraction of its CAGR; 6-9 trades, nothing to lever.
- Breadth trigger (weak lead): SPY for 10 sessions after >= 10% of the universe prints BB & RSI<30: 6.8% / 0.78 / -7.5,
  in the market 12% (32 days). 2021-2023 Sharpe 1.00 vs SPY 0.54; 2024+ 0.59 vs 0.86. Halves disagree; no placebo yet.

## 2026-12-16 Bollinger lower band + low RSI dip buy on the Mag 7 only, refuted
`engine/experiments/bb_rsi_mag7.py`. AAPL MSFT GOOGL AMZN NVDA META TSLA, 2021+, same rules as bb_rsi_standalone.py
(entry at signal close, 20 sessions max, 10 bp a side, cash earns 0). all | 2021-2023 | 2024+, CAGR / Sharpe / DD.
- Mag 7 equal weight buy and hold 22.2% / 0.83 / -49.5 (0.72 | 0.96); SPY 10.8% / 0.69 / -25.4.
- 7-slot book (1/7 each), best: BB & RSI<35 exit mid 7.2% / 0.67 / -11.9, 118 trades +2.45%/trade win 75%, in market 45%;
  BB & RSI<30 exit mid 5.0% / 0.68 / -7.5 (51 trades +3.84%). RSI<25: 21 trades, 2.8% / 0.64. No rule beats
  the equal-weight hold on Sharpe in either half except RSI<25 d10 2024+ (1.23 vs 0.96, 21 trades: noise).
- Per stock, all in on a signal: only 4-22 trades each. Beats its own hold on Sharpe: META RSI<35 (0.78 vs 0.56),
  AAPL RSI<35 (0.72 vs 0.69), TSLA RSI<30 (0.56 vs 0.42); NVDA loses (-2.5% vs 45.2%). Signs flip between halves.
- High win rate (70-90%) but too few, too small trades: lower DD only from being out of the market.
## 2026-12-15 IPO lockup expiry (424B4 + 173 days), refuted
`activist_13d 424B4 173 -1` (short, pre-registered per Field-Hanka 2001) and `... 1` (long). 5,780 final prospectuses,
4,144 issuers with a ticker, 1,418 pass filters (424B4 also covers some follow-ons and SPACs; not separated). Entry at
the first session after prospectus + 173 days (about a week before the usual 180-day lockup end), known in advance.
Short: every cell loses in 2017-2020 and 2021+ (IS-best all/21d: -3% then -28% CAGR, DD -88%), before any borrow fee.
Long: IS-best all/63d +26% CAGR Sharpe 0.97 in 2017-2020 (the 2020 IPO boom), 2021+ -1% CAGR Sharpe 0.15 DD -59%. Refuted.

## 2026-12-15 Form 144 (proposed insider sale) books, refuted
`activist_13d 144 0 -1 2024-12-31` (short) and `... 1` (long). Electronic Form 144 starts 2023-04, so settings are picked
on 2023-04..2024 and 2025+ is the check (short). 266,466 index rows, 22,763 events (one per ticker per 90 days), 19,459
pass filters. Short IS-best (small, 5d) +1% CAGR Sharpe 0.16, 2025+ +5% Sharpe 0.33 DD -39%. Long IS-best (all, 63d)
+10% / 0.55, 2025+ +14% / 0.65 DD -31%: a 10-slot long book of liquid stocks, market beta, SPY 2025+ 9.5% / 0.60. Refuted.

## 2026-12-15 S&P 500 adds and drops on the join date, refuted
`index_add`: Wikipedia "Selected changes" table (revision 1355685534), effective dates only (no announcement dates).
~190 adds and ~190 drops 2016-06+ with a price. 32 cells (added/removed x long/short x entry 2 sessions before / 1
after the effective date x hold 2/5/21/63). IS-best: short drops 2 sessions before, hold 5: 2017-2020 +4% CAGR Sharpe
0.68, 2021+ +2% / 0.60. Long adds after joining, 63d: +7% / 0.54 both periods (market beta, SPY 2021+ 11.3%).
Index effect gone, as Bennett-Stulz-Wang 2020 report. Refuted.

## 2026-12-15 Flagship pick veto on Polygon news sentiment, untestable (no in-sample data)
`flagship_sent_veto`: pick holds SPY when its Polygon `insights` net sentiment over the 30 days to formation is <= -N.
Planned split 2021-07..2023 in sample, 2024+ check, but flagship picks have no rated article before 2024 (0 of 142
picks 2021-2023; 16/72, 28/55, 37/68 in 2024/25/26), so nothing was chosen in sample. 2024+: net<=-1 vetoes 7 picks,
excess -11.4% t -1.85, CAGR 100.3% vs baseline 98.1% (Sharpe 2.34 vs 2.30, DD -17.9% vs -20.1%). The ~100% is the
flagship's own 2024+ return, not the veto (+2 points from 7 picks). Not a validated result; watch list only, needs
picks after 2026-12 as the real check.
Article-count variant (all Polygon articles, covered from 2021): month-relative tercile of the picks' 30-day article
count. IS excess by tercile (fewest..most) +0.9% / -0.6% / -0.1% per month, no pattern; veto the IS-worst (middle)
tercile: IS 16.8% vs 24.1% baseline, 2024+ 44.5% vs 98.1%. Refuted.

## 2026-12-15 Passive 5% stakes (SC 13G, long) and shelf registrations (S-3, short), refuted
`activist_13d "SC 13G"`: 111,249 index rows, 28,656 events, 16,467 pass. IS-best (small, 63d) 2017-2020 +5% CAGR Sharpe
0.30, 2021+ -3% / 0.01 DD -62%. `activist_13d S-3 0 -1`: 10,379 rows, 7,146 events, 2,481 pass. IS-best (all, 5d)
-1% / 0.04, 2021+ -9% / -0.22 DD -57%, before borrow. Refuted.

## 2026-12-15 Merger proxies (DEFM14A) and going-private (SC 13E3) longs, refuted
`activist_13d DEFM14A`: 2,451 rows, 1,342 pass. IS-best (all, 21d) 2017-2020 +2% CAGR Sharpe 0.21, 2021+ -3% / -0.15.
`activist_13d "SC 13E3"`: 127 pass; every cell loses in 2017-2020 and 2021+ (|CAGR| <= 1%). The deal spread is
already priced by the proxy date. Refuted.

## 2026-12-15 Third-party tender targets (SC TO-T) and change of control (SC 14F1), refuted
`activist_13d "SC TO-T"`: 1,117 rows, 381 pass. IS-best (small, 21d) 2017-2020 -0% CAGR Sharpe -0.03, 2021+ +0% / 0.12.
`activist_13d "SC 14F1"`: shell companies; 1 event passes the price/volume filters. Refuted / untradable.

## 2026-12-15 Standalone 8-K item books (all items, long and short), refuted
`eightk_items`: EDGAR submissions for 11,240 issuer CIKs (Form 345 records), every 8-K item with 300+ filings except
2.02/9.01, through `activist_13d.main` (6 cells per item and side, 2017-2020 choice, 2021+ check). Item with the
highest IS Sharpe (n >= 100): 5.01 change in control, short small 5d, IS +6% CAGR Sharpe 1.26 (103 events), 2021+ +2%
/ 0.51. Others: 1.02 long IS 0.82 -> 2021+ -3%; 5.03 long 0.82 -> +3%; 5.07 long 0.43 -> +9% (market beta). Best 2021+
of any item's IS-best cell (hindsight pick): 3.03 short small 63d +17% CAGR Sharpe 0.68, IS Sharpe 0.28. Refuted.

## 2026-12-15 Flagship 8-K item veto learned in sample, empty
`flagship_8k` (new block): veto items = 8-K items in the picks' prior 30 days with 10+ hits and pick excess t < -1.5
on 2016-2020. IS t-stats: 1.01 -0.73, 2.02 +1.29, 5.02 +1.55, 5.07 -0.57, 7.01 +0.37, 8.01 +0.96, 9.01 +1.82. No item
qualifies, so no veto to check. Refuted (no in-sample signal).
Tilt variant: items with IS t > +1.5 (5.02 officer change, 9.01 exhibits) get 2x weight, month exposure unchanged.
2016-2020 113.6% vs 98.3% (Sharpe 2.07 vs 2.03); 2021+ 56.8% vs 55.7%, Sharpe 1.74 both, DD -22.8% vs -21.0%;
1.5x 2021+ 84.6% vs 82.8%. 152/373 picks tilted. Same Sharpe, deeper DD: concentration, not news. Refuted.

## 2026-12-15 News-attention spikes (Polygon article count), refuted
`news_spike`: ticker-day with >= 5 articles and >= 3x / 10x its trailing 60-day daily average, one per ticker per 30
days, next-open entry, K-slot book, long and short, 24 cells chosen on 2021-07..2023, 2024+ check. IS-best (3x, small,
long, 63d) +20% CAGR Sharpe 0.74, 2024+ -4% / -0.05 DD -35%. Best 2024+ cells are near SPY (14.1% / 0.90). Refuted.
Headline keyword variant (`news_spike kw`): articles naming <= 2 tickers with a title matching one of 9 pre-set themes
(guidance up/cut, buyback, FDA approval, upgrade, downgrade, contract win, offering, probe/lawsuit). IS-best per theme,
2021-07..2023 -> 2024+: probe short small 63d +19% / 0.68 -> -26% / -0.91 DD -66%; upgrade long small 21d +11% -> -1%;
buyback long small 63d +8% -> +4%; offering short +5% -> -7%; all others <= +1% in 2024+. Refuted.

## Wikipedia page-view spikes (2026-12-15, `wiki_views`)
News attention from the Wikimedia pageviews API (daily user views, 2015-07+), 487 of today's S&P 500 members
(survivorship-biased, flatters longs). Event: views >= 3x / 5x the trailing 60-day mean and >= 1,000, one per ticker
per 30 days, next-open entry, insider_cluster K=10 book, 0.25% per side. 12 cells (mult x side x hold 5/21/63) ranked on
2017-2020 Sharpe. IS-best 5x long 63d: +13% CAGR Sharpe 0.81 -> 2021+ +12% / 0.66 DD -32%, vs SPY 2021+ 11.3% / 0.72:
beta on survivors. Shorts lose -13..-20% in both halves. Refuted.

## Senators' stock trades (2026-12-15, `congress`)
STOCK Act reports from senate-stock-watcher-data (GitHub JSON, trades 2012-06..2020-12; the house file is gone, S3
copies 403). No disclosure date: known = trade + 45 days. Purchases long / sales short, one per ticker per 30 days,
K=10 book, 0.25% per side; Polygon prices start 2016, so 2016-2018 picks, 2019-2021Q1 checks. Every cell loses in
sample (best long 63d -2% / -0.02); longs 2019+ +2..+15% vs SPY +22.8% / 0.96, shorts -22..-34%. Refuted.

## Flagship picks vs Wikipedia attention (2026-12-15, `flagship_wiki`)
Ticker -> English article via Wikidata P249 (delisted included), views 30d before formation / days 31-120. 304 of 625
picks covered. Month-relative terciles of excess: 2016-2020 low -1.7% / mid -4.8% / high +2.0%; 2021+ -0.8% / -1.1% /
-3.6% (high attention flips to worst). IS-chosen high-tercile 2x tilt 2021+ 46.8% Sharpe 1.58 vs baseline 55.7% / 1.74;
mid-tercile veto 55.0% / 1.81 DD -21.6 (non-monotonic tercile, noise). Refuted.

## Analyst rating news (2026-12-15, `analyst_ratings`)
Benzinga ratings via Polygon (/benzinga/v1/ratings works on our plan; earnings/guidance/news 403), 499,578 ratings
2015-10+. Pre-09:30 ET ratings trade that open, else next open. Types: upgrade, initiation at buy, price target +20%
(long), downgrade, target -20% (short); one per ticker per 30 days, K=10 book, 0.25% per side; 30 cells ranked on
2016-2020 Sharpe. IS-best initiation-at-buy small 21d +34% Sharpe 1.08 -> 2021+ -8% / -0.05 DD -64%; next pt_up20
small 5d +16% -> -8%. Best 2021+ cells (+13..+17%, Sharpe 0.65) only match SPY. Womack drift gone. Refuted.

## Flagship picks vs analyst rating news (2026-12-15, `flagship_ratings`)
Net rating news per pick in 30d before formation (upgrades + buy initiations + target raises - downgrades - target
cuts), 43% of picks have any. Tercile excess flat in both halves (|mean| <= 1.1%/month). IS-chosen veto (middle
tercile, ties at 0) 2021+ 24.9% / 1.23, tilt 52.9% / 1.68 vs baseline 55.7% / 1.74. Refuted.

## Headline keywords round 2 (2026-12-15, `news_spike kw2`)
Four more pre-set themes, same protocol (2021-07..2023 picks, 2024+ checks): short-seller report (named firms), CEO exit,
takeover target, big-tech AI deal. Few events (5-193). IS-best per theme -> 2024+: CEO exit short 21d +7% / 0.89 ->
-2%; short-seller long small 5d +3% -> 0%, short all 63d +19% / 0.65 -> +1%; takeover long small 63d +3% -> +1%; AI deal
long small 5d +1% -> -2%. vs SPY 2024+ 14.1%. Refuted.

## Flagship leverage by market-wide news volume (2026-12-15, `flagship_newsvol`)
Polygon distinct-article count in the formation month vs its trailing 6-month median; calm (below) or busy months get
H = 1.5/2x, else 1x, borrow 6%/yr; vs constant leverage at the same mean (calm share 39%, busy 52%). IS 2021-07..2023
pick: busy 2x Sharpe 0.98 vs const 1.52 0.79 -> 2024+ 138% / 2.01 DD -39% vs const 1.52 161% / 2.24 DD -31%: fails.
Hindsight: calm 2x 2024+ 175% / 2.17 DD -22% vs const 1.39 145% / 2.25 DD -28%, but it lost in sample (0.75 vs 0.80);
not adopted. Any leverage >= 1.2x clears 100% CAGR in 2024+ only because the flagship made 98% there, not from news.

## Late-filing notices and SEC comment letters, short (2026-12-15, `activist_13d "NT 10-K" 0 -1` etc.)
EDGAR form.idx, same pipeline (next open, K=10, 0.25% per side, no borrow fee), 2017-2020 picks, 2021+ checks.
NT 10-K (591 tradable): IS-best all 21d +12% / 0.66 -> +4% / 0.32. NT 10-Q (622): IS-best small 63d +4% / 0.27 ->
+14% / 0.59 (in-sample weak, 2021+ only matches SPY 11.3% / 0.72). UPLOAD comment letters (8,950): IS-best small 21d
+1% / 0.19 -> -5%. Refuted.

### Flagship headline-theme veto/tilt (2026-12-15) — refuted (no-op)
`flagship_kw`: Polygon titles naming a pick in the 30 days to formation, 13 pre-set themes (news_spike KW + KW2).
Rule fixed before looking: theme with 5+ in-sample hits (2021-07..2023) and excess t < -1.5 vetoes to SPY, t > 1.5 tilts 2x.
Hits too sparse: most themes 0-2 hits; upgrade 25 (t +0.6), downgrade 21 (t +0.5), buyback 5 (t -0.8). No theme qualified,
so veto = tilt = baseline (2024+ 98.1%, Sharpe 2.30). Headline themes carry no flagship filter.

### First news coverage after 90 days of silence (2026-12-15) — refuted
`news_first [side]`: ticker named in a Polygon article with none in the prior 90 days (27.9k events 2021-09+), next open,
activist_13d book/filters (now shared via `activist_13d.run`). Ranked on 2021-09..2023, checked 2024+ (SPY 14.1%, Sharpe 0.90).
Long: IS-best small 63d +8%/Sharpe 0.41 IS, OOS +18%/Sharpe 0.56, DD -31%; all others lower. Short: every cell loses both halves.

### EDGAR forms round 3: 10-K/A short, SC 13G / SC 14D9 / SC TO-T long (2026-12-15) — refuted
`activist_13d "<form>" 0 <side>`, ranked on 2017-2020, checked 2021+ (SPY 11.3%, Sharpe 0.72). IS-best cell's OOS:
10-K/A short small 5d +2%/Sh 0.27; SC 13G (passive 5% stake) small 63d -3%, DD -62%; SC 14D9 (target response to
tender) all 63d +2%; SC TO-T (third-party tender) small 21d 0%. Fix: filing/issuer dates cast to ns for merge_asof.

### GDELT daily news tone / volume (2026-12-15) — refuted
`gdelt_tone`: GDELT 1.0 raw daily event files 2016-09+ (3,736 days; the DOC API is rate-limited from here), article-weighted
AvgTone and article count, all and US-located. Chosen 2017-2020, checked 2021+.
A/B QQQ timing (20d tone/volume vs 250d median; 60d z-shock > 2 then 21d long): best IS Sharpe 1.07 < QQQ buy-hold 1.21;
OOS best 0.74 vs 0.65 with half the return. C flagship 2x by prior-month tone/volume: only US-volume-low ties constant
leverage IS (Sharpe 1.93 vs 1.92); 2021+ timed 81.6%/1.51/DD -41% vs constant 1.74x 96.1%/1.66/-36%. Other rules
lose to constant leverage at the same mean. News tone adds nothing over plain leverage.

### GDELT per-company news spikes (2026-12-15) — refuted
`gdelt_company [all|pos|neg] [side]`: today's S&P 500 names matched to GDELT 1.0 actor names (89 of 498 seen: mostly
mega caps), spike = articles >= 3x trailing 60d mean and >= 50, tone vs own 60d mean. IS-best cell, 2017-2020 -> 2021+
(SPY 11.3%, Sharpe 0.72): all long 21d +9%/0.50 -> -1%/0.02; positive-tone long 63d +5% -> +5%/0.38; negative-tone
short 63d -16% -> -18%; negative-tone long (contrarian) 63d +8%/0.43 -> +14%/0.84, DD -17% (SPY-like beta, survivor-biased
universe). No cell near 100%.

### Promotion news: GlobeNewswire release bursts, PennyStocks.com first mention (2026-12-16) — refuted
`news_pr_burst [gnw|penny] [side] [cut]` (Polygon news, activist_13d book). GNW burst (4+ releases in 30d after a quiet 60d):
long and short both lose or ~0 in both halves. PennyStocks first mention after 90d, short small 21d: 2021-09..2023 +105%,
Sharpe 1.97, but 2024+ +1% (feed nearly stops: 320 articles in 2024, none after). Re-split inside the feed's life
(rank 2021-09..2022, check 2023): IS +130..147% is the 2022 penny crash; 2023 +12..17%, Sharpe 0.62-0.97 vs SPY 16.2%/1.05,
before borrow fees (penny-stock borrow often 50%+/yr). Not a 100% edge.
Zacks "Strong Buy"/"Rank #1"/"Bull of the Day" first headline after 90d (`news_pr_burst zacks`, 1,830 events): long IS-best
all 21d +10%/0.50 -> 2024+ 0%/0.10 (SPY 14.1%/0.90); short loses everywhere. Refuted.

## 2026-12-16 Investing.com first mention long (news_pr_burst "Investing.com" + inv_check): lead, below goal
- Picked from a 10-cell publisher x side scan (multiple testing). All, hold 63: IS 2021-23 +5% Sharpe 0.30; OOS 2024+ +52.6% Sharpe 1.31.
- Feed gap 2024-04..06 then a 5,670-article burst in 2024-07 makes false "first after 90 days" events; feed ends 2026-07.
- Without 2024-07..09 events: OOS 2024+ +32% Sharpe 1.42 DD -23%; by year 2021 -15%, 2022 -20%, 2023 +24%, 2024 +23%, 2025 +16%, 2026 +1%.
- 2024+ beta 0.72, alpha +19.7%/yr, exposure 78%. Placebo (dates +-180d) 2024+ CAGR -8..+18% vs real 32%.
- Verdict: beats placebo but fades each year, loses 2021-22, far below flagship (98%/2.30) and the 100% goal. Not adopted.

## 2026-12-16 GDELT GKG organization news spikes, small caps included (gdelt_gkg): refuted
- GKG 1.0 daily orgs 2016-10..2026-12 matched by cleaned name to 10,809 Polygon common stocks (delisted included): 2,297 tickers matched.
- Spike = articles >= 3x trailing 60-day mean and >= 10; tone vs own 60-day mean; entry shifted 1 day (file lands next morning). IS 2017-2020 ranks, 2021+ checks.
- Good-tone spikes, long (9,181 events): IS-best all/63 IS +8% Sharpe 0.44, OOS 2021+ -2% Sharpe 0.01, DD -50%.
- Bad-tone spikes, long (13,543 events): IS-best small/63 IS +15% Sharpe 0.63, OOS -1% Sharpe 0.08; all/63 OOS +11% Sharpe 0.63 = SPY (11.1%/0.71).
- Verdict: no news-attention edge in small caps either; GDELT closed.

## 2026-12-16 8-K buyback announcements (buyback_8k): refuted
- EDGAR full-text search, 8-Ks with "new share/stock repurchase program", ticker from display name: 1,895 events 2016-10+.
- IS-best small/63: IS 2017-2020 +15% Sharpe 0.70, OOS 2021+ +14% Sharpe 0.74 DD -35% vs SPY 11.1%/0.71: beta, no drift edge.

## 2026-12-16 Investing.com first-mention lead at leverage (inv_check, gap events removed, 6%/yr margin)
- 1.5x: 2021-23 +0.1% DD -60%; 2024+ +44.7% Sharpe 1.32 DD -35%.
- 2x: 2021-23 -4.8% DD -72%; 2024+ +56.8% Sharpe 1.28 DD -46%.
- 3x: 2021-23 -17.7% DD -87%; 2024+ +78.2% Sharpe 1.23 DD -62%.
- Even 3x misses 100% and nearly wipes out in 2021-23. Refuted.

## 2026-12-16 8-K phrase batch, EDGAR full-text (buyback_8k [side] [phrase]): refuted
- Pre-registered 10 phrases x long/short x 6 cells: "received FDA approval", "special cash dividend", "record backlog", "raises full year guidance", "exploring strategic alternatives", "substantial doubt about", "Wells notice", "subpoena from the SEC", "material weakness", "workforce reduction". 18 of 20 runs returned (2 had too few events or dropped).
- Batch IS-best (2017-2020 Sharpe): "workforce reduction" long, small, 63 days: IS Sharpe 1.13, OOS 2021+ Sharpe 0.25 DD -48%.
- Best OOS cell anywhere (not selectable in advance): "raises full year guidance" long, small, 21 days: +6% Sharpe 1.32, below SPY's 11.1%.
- Verdict: no 8-K phrase edge.

## 2026-12-16 8-K phrase batch 2 + ATM-offering short lead (buyback_8k, atm_short)
- Batch 2 (pre-registered, long/short x 6 cells): "accelerated share repurchase", "modified Dutch auction", "resignation of the Chief Executive Officer", "Chief Financial Officer resigned", "minimum bid price requirement", "at-the-market offering", "met its primary endpoint", "did not meet its primary endpoint", "increase its quarterly dividend", "suspend its quarterly dividend". 14 of 20 runs returned.
- Batch IS-best: "suspend its quarterly dividend" long all/63, n = 7 events: OOS +1% Sharpe 0.75. Refuted (tiny n).
- Lead seen after OOS: "at-the-market offering" short, small/21, 954 events: IS 2017-20 +7% Sharpe 0.42, OOS 2021+ +45% Sharpe 1.28 DD -34%.
  - By year 1x: 2017 +11%, 2018 +3%, 2019 +10%, 2020 +4%, 2021 +14%, 2022 +121%, 2023 +36%, 2024 -8%, 2025 +93%, 2026 +53%.
  - Borrow (today's IBKR file, 28 recent events): median fee 1.4%/yr, 7% with no shares, 4% above 50%. At 1.4%: 2021+ +43%; at 20%: +19%; at 50%: -12%.
  - 2x (fee on both units): 2017-20 +6.5% DD -67%; 2021+ +80.4% Sharpe 1.23 DD -65%; 2024 -35%.
  - No untouched period: Polygon daily bars start 2016 (403 before). Post-hoc pick, weak 2017-20, 2022/2025 carry it; borrow history unknown. Lead only, paper-track; not 100%.

## 2026-12-16 Dilution phrase shorts, batch 3 (buyback_8k -1): refuted as a 100% path, mild family support
- Pre-registered short only: "registered direct offering", "warrant inducement", "equity purchase agreement", "convertible promissory note", "underwritten public offering", "pricing of public offering"; 4 of 6 returned.
- Batch IS-best: registered direct small/5: IS Sharpe 0.99, OOS 2021+ +3% Sharpe 0.32.
- Other registered direct cells OOS +13..+24% Sharpe 0.56-0.85, before borrow: dilution shorts lean positive 2021+ but far weaker than the ATM lead; ATM's 45% looks partly luck.

## 2026-12-16 8-K phrase batch 4: offering shorts rerun + good-news longs, refuted
- Rerun shorts: "underwritten public offering" (7567 events) every cell OOS 2021+ <= +4%; "pricing of public offering" OOS negative. Underwritten deals don't short like ATMs.
- Pre-registered longs: "breakthrough therapy designation", "approved the new drug application", "awarded a contract", "definitive agreement to be acquired", "exploring strategic alternatives".
- IS-best: "awarded a contract" small/63 (n 39): IS Sharpe 1.01, OOS -2% Sharpe -0.30. Best OOS: "breakthrough therapy" all/63: +12% Sharpe 0.50, DD -61% = biotech beta.

## 2026-12-16 Intraday news timing (news_intraday.py): refuted
- Polygon single-ticker articles 09:45-15:00 ET with insights sentiment; enter the 5-min bar open >= publish + 5 min, exit at the close, 0.1%/side, first 5 a day.
- Signals exist only 2024+ (2987 on 603 days; insights empty before), so no in-sample period: both directions lose ~0.2%/trade = costs.
- Follow -32.7% CAGR, fade -35.7%: by 5 min after publication the news is priced; no drift either way.

## 2026-12-16 Post-hoc lead combo (lead_combo.py): no 100% even as a ceiling
- Investing.com first-mention long (all/63) + ATM 8-K short (small/21, 20%/yr borrow), 50/50 daily, 2024+; daily corr -0.34.
- inv 1x +32.0% Sh 1.42 DD -23; atm 1x +15.3% Sh 0.58 DD -45 (2x +5.7%, 3x -25.8%: vol drag); 50/50 1x +27.3% Sh 1.42, 2x +47.3% DD -50, 3x +63.9% DD -68.
- Combo adds no Sharpe; best post-hoc 3x = 78% (inv alone) with DD -62%. Both legs post-hoc, so even this is an optimistic ceiling.

## 2026-12-16 8-K phrase batch 5 (pre-registered): refuted
- Shorts: "minimum bid price requirement", "clinical hold", "complete response letter", "Wells notice"; longs: "special cash dividend", "letter of intent", "positive topline", "record revenue" (no cells returned).
- IS-best: min bid price short all/21, IS Sharpe 1.50, OOS 2021+ +9% Sh 1.09, all/63 +17% Sh 1.17; but n = 28 events in 10 years ($3 price filter removes nearly all sub-$1 deficiency names), before borrow (reverse-split names: median ~73%). Too thin and borrow-bound.
- Everything else OOS <= +9%: biotech shorts (clinical hold, CRL) and Wells notice positive IS, negative 2021+.

## 2026-12-16 8-K phrase batch 6 (pre-registered): refuted
- Longs: three guidance-raise wordings; shorts: "lowers full year guidance", "material weakness", "should no longer be relied upon", "delisting determination". "record revenue" returned nothing again (twice).
- IS-best: "raises full year guidance" all/63 IS Sh 0.73, OOS 2021+ +4% Sh 0.30. "raised its full year" (n 10070) OOS -1%.
- Best OOS: material weakness / delisting determination shorts small/21 +12..+15% Sh 0.5-0.6, IS negative, before borrow.

## 2026-12-16 EDGAR form-type events (activist_13d forms, pre-registered): refuted
- Shorts: NT 10-K (5076 events), NT 10-Q (8791), UPLOAD comment letters (23785), S-3 shelf (7146); longs: SC 13G (28656), SC TO-T tender target.
- IS-best: NT 10-K short all/21 (n 591 after filters) IS Sh 0.66, OOS 2021+ +4% Sh 0.32.
- Best OOS: NT 10-Q short small/21 +16% Sh 0.87 but IS negative (-0.23 Sh), before borrow. Nothing else near.

## 2026-12-16 FDA original approvals (fda_approvals.py, openFDA drugsfda): refuted
- 8993 ORIG approvals 2016-10+, 273 matched to 66 tickers by exact sponsor name (mostly generics makers; small biotechs rarely match).
- Long: IS-best small/5 (n 24) IS Sh 0.82, OOS +0% Sh 0.10; all/63 OOS +8% Sh 0.7 = beta. Short: all cells negative IS. Approvals priced (PDUFA dates known).
- Looser match (first two name words, unique): 306 approvals / 75 tickers; same IS-best small/5 OOS +0%; all/63 OOS +10% Sh 0.87 (IS -0.01). Still refuted; openFDA ORIG approvals are mostly generics, so novel small-biotech approvals stay thin.

## 2026-12-16 Hype-PR 8-K shorts (pre-registered): refuted
- Shorts on "blockchain", "bitcoin treasury", "artificial intelligence", "strategic partnership", "memorandum of understanding", "non-binding".
- IS-best: blockchain small/63 (n 228) IS Sh 0.29, OOS 2021+ +14% Sh 0.59 DD -33%. Best OOS: blockchain all/21 +25% Sh 0.86, but IS Sh -0.22; before borrow (hype names are hard to borrow).
- Others IS Sh <= 0.18, OOS <= 0. Hype PRs don't short reliably on 8-K date.

## 2026-12-16 Management-change 8-K phrases (pre-registered): refuted
- Shorts: "resigned as Chief Executive Officer" / "...Financial Officer"; long: "appointed as Chief Executive Officer" (n 30205, boilerplate-heavy). "terminated for cause", "disagreement with the Company", "cooperation agreement" returned nothing.
- IS-best: CEO appointed long small/63 IS Sh 0.55, OOS 2021+ -8% Sh -0.11 DD -64%.
- Best OOS: CEO/CFO resignation shorts small/5 +11% Sh 0.57, IS -0.3..-0.35 Sh, DD -91..-97%: unusable.
## 2026-12-16: XND on leftover cash, XSP vs QQQ put-spread hedge, reused 35-45d hedge, QQQ vs XND quotes (`engine/experiments/xnd_xsp.py` -> `engine/reports/xnd_xsp.txt`)
Final QQQ wheel log (0.20-delta 7-day puts, +roll, earnings skip), fixed $208,623 balance, 158 put sales 2020-03..2026-12. Checks: 2026 has 22 sales, 15 leave >= $25k after whole-contract sizing; 27 puts finished in the money, SPX down over all 27, >= 2% down in 19; 41 of 45 non-overlapping 4-week windows hold >= 2 sales, median 3. Data: Theta terminal down (no password), so XND chains only for 2025 (cached); 2020-26 XND priced from QQQ bids scaled by NDX/100 / QQQ; NDX close from FRED NASDAQ100 (engine/reports/NASDAQ100.csv); XSP 2026 chain to 2026-12-12.
1. XND puts on the leftover (same expiry/moneyness, full strike collateral, $1/contract, one at a time): 54 trades, mean 1.3 contracts, P&L over T-bills $1,051 total, $19/trade t 0.63; wheel + sleeve 31.29 / 1.83 / -9.73 vs 31.28 / 1.83 / -9.56. Real 2025 XND quotes: 3 fills, -$1,040 vs proxy -$975; XND median bid/ask 200% of mid vs QQQ 2%. Refuted: the proxy (QQQ's spreads) is the best case and still ~0.
2. Put-spread hedge, long at short-strike moneyness (a=0) or 2% lower, short 5% lower, same expiry, notional matched, long at ask / short at bid. Payoff per $ premium: a=0 QQQ 0.82 vs XSP 0.50; a=0.02 QQQ 0.75 vs XSP 0.43. On 25 ITM puts with quotes the QQQ spread offsets 86% (a=0) / 35% of the $93,512 loss, XSP 55% / 30%; when SPX fell < 2% XSP offsets 0-3% (tech-only selloffs unhedged). XSP at mid would be cheap ($33k vs $105k executable): its EOD quotes are very wide. Refuted: XSP is not a cheaper hedge; both hedges return < $1 per $1.
3. Reused 35-45-day put (0.95 x short strike, n contracts, bought on a sale when none held, sold at bid on assignment or before it lapses) vs weekly same-expiry wing at 0.95 x strike: wing net cost $16,664 ($105/sale), recovers 10% of the $104,096 assignment loss; reused put bought 45x, premium $96,408, recovered $112,951 (net +$16,543), 108% of assignment loss. By year the reused put gains only in 2022 (+19.9k) and 2025 (+20.7k), loses 5-8k in 2021/23/24/26. Realized-flow overlay: wheel + reused 31.51 / 1.85 / -8.39 (2023+ 27.92), wheel + wing 31.03 / 1.78 / -9.99, wheel 31.28 / 1.83 / -9.56. Lead: crash insurance that paid in 2 of 7 years; cash-flow (not daily) marks; not adopted.
4. QQQ vs XND same exposure, 2025: 8 of 15 sales have an XND quote at the same expiry and strike; XND credit after fees lower on all 8 (QQQ $4,306 vs XND $2,583), spread/ask 42% vs 2%; switch rule never fires. Refuted (2025 only).

## 2026-12-16: QQQ wheel add-ons batch 10, 30 ideas (`engine/experiments/wheel_ideas_batch10b.py` -> `engine/reports/wheel_ideas_batch10b.txt`)
Base final wheel 32.63 / 1.83 / -10.78 (20-22 37.09, 23+ 29.45). Mid fills, no fees.
- 1 put premium / empirical downside forecast skip (q 0.1-0.3): 26.6-29.3, Sharpe 1.64-1.72; put-IV skip same or worse (1.65-1.82). Refuted.
- 2 credit-per-collateral target in 0.10-0.30 delta (p25/50/75 of base): 22.6-24.5, Sharpe 1.39-1.56. Refuted.
- 3 two-strike blend: pick |delta-0.20| mean 0.0056, strikes 0.0025 delta apart. Nothing to gain.
- 4 call only if credit >= x * forgone upside: 0.5x = base (never binds); 1.0x 32.66/1.74/-18.47; 1.5x 22.84/1.04 (shares stuck). Refuted.
- 5 Black-76 delta off parity forward: strike differs on 40% of puts, 31.82/1.79/-14.18. Refuted.
- 6 off-signal 0.05/0.10 call giving way to the 0.50 signal call: 28.85/1.77, 23.15/1.64. Refuted (matches line ~4122 tiers).
- 7 30d 3% OTM put hedge x0.5, bought with a put when none open: carry through assignment 33.07/2.08/-8.73, sell at assignment 33.75/2.02/-8.62. Gain is 20-22 (+4) only, 23+ -1..-2: same crash-put lead as before; carry beats sell on Sharpe. Lead, not adopted.
- 8 shallow ITM buy-back near expiry: never fires (ask < credit never true when ITM). No-op.
- 9 one-session delay after large call-away: 32.54/1.83, 3-5 events. Noise.
- 10 scratch put at breakeven after breach: 31.78/1.79, 3 events. Refuted (+roll already covers).
- 11 monthly put: naked 18.87/1.16; same-expiry wing 13.23; weekly wings 16.77. Refuted (monthly far below weekly anyway).
- 12 7d 0.50 call + 30d 0.20 put same day (standalone per $): call +0.48% t 2.05, put +0.38% t 1.70, both +0.86% t 2.38 n 81, put worst -8.5%. Just two long-beta legs, no funding edge.
- 13/29 breakout (126d high) 55-60d 0.50/0.25 call-spread sleeve 1-2%: hold 32.92-33.21 Sharpe 1.76-1.80; close at upper 1.72-1.78; uncap 33.45/1.81, 34.24/1.76. Plain lev 1.1 35.55/1.82/-11.75, 1.2 38.50/1.81/-12.73 beat all at equal DD. Refuted.
- 14 hedge budget 1-2%/yr weekly 3/8% put spread vs 45-60d 10% OTM put vs 50/50: 31.87-32.46, Sharpe 1.83 all. Refuted.
- 15 30/45d calls closed at 21d: shares never called away, 20.97-21.59 Sharpe 0.95-1.07. Refuted.
- 16 VIX call spreads: untestable (no VIX chains).
- 17 TLT 30d 0.50/0.25 call spread vs QQQ put spread after QQQ 10d <= -5%: yields falling n 8 TLT -0.30/-0.62 per $ debit vs QQQ +0.22/+0.12; yields rising n 26 TLT -0.10, QQQ -0.25/-0.33. Small n, TLT loses where it should win. Refuted.
- 18 hedge funded by 10/20% of positive monthly P&L vs same total as fixed monthly budget (30d 3% OTM put): profit-funded 31.86/1.86, 31.07/1.83; fixed 31.95/1.93/-8.98, 31.25/1.94/-8.72. Fixed beats profit-funded; fixed = crash-put lead again.
- 19 put between releases: CPI->FOMC expiring before FOMC +0.061%/trade t 0.86 vs weekly through FOMC +0.347% t 4.21 (n 18); FOMC->CPI before +0.021% t 0.27, through -0.14%. Holding through the 2nd release pays more. Refuted.
- 20 vega buckets: one front-week short at a time, +5 vol pts = 0.20% of equity mean, 0.24% max. Nothing to bucket.
- 21/22/23/25 midpoint peg / combo quotes / IBKR what-if / opening auction: untestable on EOD (mid fills already assumed; 09:35 tested before, loses).
- 24 ex-div early assignment: 28 ex-dates, 0 ITM short calls the day before. No-op.
- 26 choose call spread vs open put by loss/delta: 32.92/1.80 = hold sleeve. Refuted.
- 27 cut one lot after 60-session option P&L < -1..-3%: cap 100k 30.07-30.72/1.85-1.86 vs 30.89/1.86; cap 1M ~base. Refuted.
- 28 quarterly frozen lot ceiling (100k): 29.29/1.87/-9.62 vs 30.89/1.86/-9.62. Refuted (CAGR -1.6).
- 30 replacement put miss after buy-back: retry next session 25.11/1.37, skip to old expiry 21.17/1.26; QQQ +0.3-0.4% over missed sessions. Always refill same day (resting order); a miss costs ~7-11 CAGR.
Verdict: nothing adopted. Only lead = the known 30d 3% OTM x0.5 put hedge (Sharpe 2.0-2.1, DD -8.7, crash years only); carry it through assignment.
## 2026-12-16 All leads stacked on the live wheel (wheel_all_leads.py)
Live wheel (earnings skip) + A held-no-option-day bull put 0.10/0.02 x2 (no earnings skip) + D double calendar 0.15 delta 1%/wk + CPI legs (corrected missing-leg pricing, 68 events, rich = implied move > prior median, 24 events). Dollar P&L added on wheel equity. cagr/sharpe/dd all | IS <=2023 | OOS 2024+ | edge all/IS/OOS:
- live wheel 31.28/1.83/-9.56 | 33.20/1.91 | 29.59/1.76
- +A 35.46/1.90/-8.89 | edge +6.41 +9.11 +4.86
- +D mid 32.49/1.92/-9.54 edge +1.25 (IS -0.31); +D 25% fill 32.17/1.90 edge +0.48 (IS -1.10)
- +CPI straddle rich 31.11/1.81/-8.99 (Sharpe down); +CPI fly 3% x2 rich 30.92/1.78; all-event versions worse (fly all 30.34/1.71/-12.11)
- **A+D mid 36.48/1.98/-8.70, edge +8.04 +8.77 +6.49** (best); A+D 25% fill 36.21/1.95/-8.84 edge +7.33
- A+D mid + CPI straddle + fly rich 36.06/1.90/-9.61 edge +4.66: CPI legs cost Sharpe 0.08 and 3.4 edge. Drop CPI.
Verdict: candidate combo = live wheel + held spread + double calendar 1%; CPI legs refuted (consistent with missing-leg artefact finding). Not live without confirmation.
## 2026-12-16 Sector residual reversal / momentum (standalone), refuted
`sector_residual_reversal.py`: 9 original SPDR sectors, 60d beta vs SPY, L-day residual (L 1/5/20) z-scored by 60d
residual vol; buy the N most oversold (reversal) or strongest (momentum), long-only or beta-hedged with SPY, 5 bp/side,
2017-03 to now (Polygon start), IS < 2021-07. Daily (L1) loses everything (Sharpe -0.3..-2.7, costs). Best long-only
cells Sharpe 0.57 (momentum L5 top1) vs SPY 0.71 / equal-weight sectors 0.64; every hedged cell Sharpe < 0.25,
most negative. The "unusual relative strength z-score" idea has no edge; long cells are just beta.
## 2026-12-16: final QQQ wheel on USO (`experiments/wheel_uso.py`)
Same rules (down+intra calls, +roll, 0.20 put, 0.50 call), $208,623, 2020-06-01 on (after USO's 1:8 reverse split of
2020-04-29: from 2020-03 the split leaves an odd lot under 100 shares, the wheel can never sell a call and idles in cash
to -9.3% CAGR / DD -63.5%; artefact, not a result). CAGR / Sharpe / max DD, then 2021+ CAGR / Sharpe:
- QQQ 7d skip (live) 24.71 / 1.75 / -9.43, 2021+ 26.19 / 1.78. QQQ buy-hold 16.29 / 0.77 / -35.62.
- USO 7d skip 12.87 / 0.88 / -27.88; 7d no skip 14.38 / 0.83 / -27.98.
- USO 30d skip 12.09 / 1.02 / -14.16; 30d no skip 16.06 / 1.45 / -9.40, 2021+ 16.07 / 1.42.
- USO buy-hold 27.42 / 0.84 / -36.23 (2021-22 oil rally).
Refuted as a replacement: the 7d wheel on USO keeps half of buy-hold at 3x QQQ-wheel DD, Sharpe 0.88 vs 1.75. Best USO
cell (30d, no skip, Sharpe 1.45) is the best of four variants on one commodity bull run: weak, below QQQ wheel on every metric.
Same story as the other single-underlying wheels ([[wheel-qqq-only]]). Data: USO chains fetched from ThetaData 2020-2026.
## 2026-12-16 Reddit wheel on RKT/JETS/AAPL/CCL/PLTR, refuted (standalone)
`reddit_wheel5.py`. Post: "$8,200 premium in 3 months" wheeling these names. Plain wheel (0.25-delta 30 DTE put, 0.20-delta
call every day, bid/ask fills, T-bills on cash), each name alone 2021-01..2026-12, cagr / Sharpe / max DD vs buy-hold:
RKT 1.8/0.25/-58.9 vs -4.3/0.23/-84.9; JETS 4.9/0.31/-34.1 vs 4.5/0.30/-48.7; AAPL 11.5/0.61/-28.9 vs 17.0/0.71/-33.4;
CCL 7.8/0.39/-60.6 vs 5.7/0.37/-79.6; PLTR 17.8/0.59/-66.5 vs 40.8/0.84/-84.6. SPY B&H 11.1/0.71/-25.4.
2021-22 every name's wheel lost (RKT -24, CCL -22, PLTR -37 %/yr). Wheel cuts DD but no name beats SPY on Sharpe; premium
collected in a good 3 months says nothing. Refuted.
Same names on the final QQQ wheel rules (0.20 put 7 DTE + rolls, 0.5-delta calls on down+intra days, no puts 10d before own
earnings; JETS mega-cap block): RKT -5.0/-0.01/-65.2; JETS 1.5/0.17/-25.6; AAPL 9.4/0.63/-25.9; CCL 0.1/0.17/-67.5;
PLTR 28.3/0.85/-49.8 (2021-22 -6.8, 2023+ 50.8). Only PLTR improves (Sharpe 0.85 vs 0.59 plain, ~B&H 0.84 with DD -50 vs -85);
RKT/JETS/CCL worse than the plain wheel. Rules don't transfer to single names. Refuted.

## 2026-12-17 High-vol large caps: put rules with earnings skip and high-vol gate (standalone), refuted

`engine/experiments/hv_largecap.py`. Point-in-time universe: month-end market cap >= $50B (Polygon weighted shares on today's split basis x adj close) and 1y realized vol >= 40%; 62 names ever, ~22 per day in the book. Grid of 72 rules: put delta 0.20/0.30, 7/30 DTE, gate all / 20d RV > own 1y median / > own 1y top third, earnings skip 0/7/30 days, on assignment sell shares or wheel (0.20 calls). Book = equal weight over names in the universe. Daily marks, cash at T-bill rate.

| rule (delta, dte, gate, skip, assigned) | all CAGR/Sharpe/DD | 2021-23 | 2024+ |
|---|---|---|---|
| 0.20, 30, all, 30, sell (IS best) | 6.1 / 0.78 / -17.6 | 4.9 / 0.63 / -17.6 | 7.2 / 0.92 / -12.5 |
| 0.20, 30, all, 0, sell | 7.2 / 0.74 / -21.9 | 5.2 / 0.55 / -21.9 | 9.1 / 0.93 / -9.7 |
| 0.20, 7, RV top third, 30, sell | 3.7 / 0.95 / -8.9 | 2.1 / 0.54 / -6.3 | 5.3 / 1.38 / -8.9 |
| 0.30, 30, all, 7, sell | 10.6 / 0.78 / -26.5 | 4.7 / 0.38 / -26.5 | 16.9 / 1.23 / -13.3 |
| 0.30, 7, RV>median, 7, wheel (worst) | 0.4 / 0.12 / -40.1 | -8.2 / -0.38 / -40.1 | 10.0 / 0.59 / -27.0 |
| EW buy-hold same names | 11.2 / 0.48 / -60.1 | -2.1 / 0.12 / -60.1 | 26.5 / 0.85 / -33.5 |
| SPY buy-hold | 11.0 / 0.70 / -25.4 | 8.4 / 0.54 / -25.4 | 13.8 / 0.88 / -19.0 |

- IS-best rule ranks 27 of 72 out of sample; IS/OOS Sharpe rank corr 0.40.
- Selling assigned shares beats wheeling them in every pairing; wheeling holds the losers (DD -34..-40%).
- The high-vol gate only cuts exposure (low CAGR, low DD); the 2024+ Sharpe 1.38 is on 5.3% CAGR, IS 0.54. Earnings skip 0/7/30 days: no consistent effect. Rows ranked by IS Sharpe on raw returns; printed Sharpe is excess over T-bills.
- No rule beats SPY buy-hold on CAGR in either half; best Sharpe beats SPY only in 2024+. Refuted as a standalone strategy; cash-secured puts on high-vol large caps = low-beta equity, no edge.
## 2026-12-16 High-vol stock short strangles (20d RV 60-80%), lead: put-only sleeve
`engine/experiments/hivol_strangle.py` (DTE=7|30). Universe: the 99-ticker chain cache, stocks with >= 60 days in the
band (39 names; small caps add ~0 trades: no weeklies or spread > 10% of mid). Sell 0.20d put + 0.20d call at the bid
less $0.65, hold to expiry close; return on entry spot. Trades in `engine/.cache/hivol_strangle_{7,30}.csv`.
- 7 DTE, 646 strangles: mean +0.01%/trade, book 1x CAGR -3.2% Sharpe -0.02 DD -36.8%. Put leg +0.21% (t 2.4, both
  halves); call leg -0.20% (OOS t -2.1). Calls on 60-80% vol names lose: upside jumps.
- 30 DTE, 129 strangles: book CAGR -12.4% Sharpe -0.32 DD -65.2%. Refuted.
- Selection, 7 DTE put leg: ret20 <= -15% (beaten down): +0.70%/trade t 3.9, every year positive, ex-TSLA t 4.6, put
  book 7.4% / 1.29 / -10.1% (active 74 of 358 weeks). Put IV 80-100%: +1.07%/trade t 11.7, win 92%, worst -3.1%,
  every year +1%, ex-top-ticker t 9.8, put book 10.1% / 2.77 / -1.0% (62 weeks). Either rule: n 167, 15.8% / 2.42 /
  -10.1%. Non-monotonic (IV < 0.8 and > 1.0 buckets weak, worst -11..-20%): looks like a sweet spot, could be luck at
  n 71. IV/RV > 1.3 strong IS (+2.1%) but flips OOS.
Lead, not adopted: put-only weekly, 0.20d, on stocks in the band with put IV 0.8-1.0 or down >= 15% in 20d. Next:
widen the universe (more high-vol chains), test as standalone with real margin, check the IV sweet spot on new names.

Update 2026-12-16, out of sample by name: 60 new high-vol names from a bars screen (20d RV 0.6-0.8, close >= $5,
20d $ volume >= $50M, >= 150 band days; hivol_new.txt), chains fetched only on the band entry Fridays (entry_chain:
one ThetaData call per entry, ~20x faster than monthly chunks). Same rules, 7 DTE, puts only, idle weeks = cash:
- piv 0.8-1.0: pilot n 71 +1.07% t 11.7, book 10.0% / 2.75 / -1.0%; new n 322 -0.01% t -0.06, book -4.6% / -0.19 /
  -35.2%, worst -33%.
- ret20 <= -15%: pilot n 115 +0.70% t 3.9; new n 499 +0.22% t 1.8 (IS +0.59% t 5.1, OOS 2024+ -0.27% t -1.1), book
  -0.8% / 0.03 / -42.0%.
- either: pilot 16.1% / 2.46 / -10.1%; new n 695 +0.14% t 1.2, book -0.0% / 0.08 / -37.5%. Positive only 2022-23.
- all puts on new names: +0.10%/trade, book 4.6% / 0.42 / -28.5%. Strangle book all 99 names: -5.1% / -0.24 / -50.5%.
Verdict: refuted. The IV 0.8-1.0 sweet spot was luck on 39 names; the dip rule is a 2022-23 rebound effect that
reverses 2024+. Thin-name weeklies (CIEN, CLS, CRDO) mostly fail the spread filter, so the tradable set is the
retail/crypto names (COIN, MARA, NIO, SOFI, MRNA, HOOD) where puts get run over.

## 2026-12-16 Ten options-only tests on the final QQQ wheel (`wheel_ideas10`, `wheel_vix_hedge`, `earn_jump_fly`)
Final wheel, fixed $208,627, 2020-03..2026: 31.28 / 1.83 / -9.56 (CAGR / Sharpe / max DD), 158 puts. "Edge" = CAGR minus
plain leverage at the same max DD (frontier 0.6..1.6x). New `wheel()` hooks: `sess_dte`, callable `croll` + `cexit`, `boundary`.
1. Puts 5 sessions out (`sess_dte`): base puts already 5 sessions on 107/158 (29 of 131 7-day puts had 4). sess 5 28.13 / 1.63 /
   -10.91 (edge -6.2), sess 4 23.08, sess 6 13.85. Not a bug: leaving the Friday cycle changes assignment paths (2020-22, 2026
   lose). Refuted; keep 7 calendar days.
2. Deep-ITM call: close call + sell shares <= 1-3 sessions before expiry: only 0-12 trades fire; time value <= 0.1-0.2% of spot
   fires 0-1 times (edge 0.00); any-time-value variants lose (-0.25..-4.5). Refuted; let it be called away.
3. Bid size: untestable, EOD chains have no sizes and there is no fill history. Would need the runner to log bid size + fills.
4. Contract-count boundary (strike up to 1/2% lower for one more contract): 12-13 same-day entries get +1 lot; 29.74 / 1.75 /
   -9.85 and 30.95 / 1.79 / -10.32, edge -2.2 / -2.1. Refuted (it is leverage, worse than plain leverage).
5. Call premium floor (bid/spot >= expanding q25/q50 of prior calls): skips leave shares unhedged, DD -18.5 / -20.0, edge -20 / -27. Refuted.
6. Dividend-aware American (escrowed-dividend CRR) deltas: 9 of 158 put strikes move one strike (5 down, 4 up), 0 of 21 calls.
   Replay 27.35 / 1.67 / -9.40 (IS same, OOS 20.82): pure path sensitivity, shows the backtest's path noise is ~±3 CAGR.
   Research-vs-IBKR delta mismatch matters on ~6% of puts; no fix needed.
7. CPI/FOMC put spread while a weekly put is open (long at short strike or ATM, 3/5% wide, entry prior close, exit event close):
   CPI alone edge -0.3..-2.9; FOMC at short strike +1.2 (18 events, net -$754, 3 big down days carry it); both at short strike
   3% wide 31.42 / 1.84 / -9.22, edge +1.29 but net hedge P&L -$2,457. ATM versions lose at matched DD. Weak, small-n; not adopted.
8. Covered-call credit buys a put spread (same expiry, long 0.20-0.40 / short 0.05-0.15, budget 0.25-1x call credit): 0-21
   spreads, every variant loses (edge -1..-8; 0.30/0.10 cost $66k paid $2.3k). Refuted: the 50-delta call already caps the
   recovery, the protection rarely pays in 7 days.
9. VIX call spread vs QQQ put spread at the same $ during live-put weeks (budget 10/25% of put credit): VIX pays $0.33-0.51 per $,
   +$2.5k max in the 10 worst weeks (wheel lost $186.6k), edge -1.1..-4.0. QQQ 0.98/0.93x strike spread pays $0.80/$, DD -8.8,
   edge +2.0, but nearly all from April 2025 (+$41.6k); earlier weekly-wing study lost. VIX refuted; QQQ weak lead.
   Gap fix: 30 weeks had no VIX quote (vendor bid/ask 0 all day, 2020-11..2021 + a few later days; ThetaData refetch impossible,
   no password in .env). Filled 304 days from that day's last trade on traded strikes +- 5.3% median quoted half-spread, and
   settle on official VRO (tv CBOE:VRO, 84/88 settlement days; VIX open fallback; VRO vs open abs diff mean 0.59, max 3.11).
   Now 155/158 weeks: VIX pays $0.32-0.49 per $, edge -1.3..-4.5. Still refuted.
10. Earnings implied jump (adjacent expiries) iron fly on the 6 mega caps: implied 7.1% median, realized 0.72x implied, but
   4-leg spreads eat it: blanket -16.7%/trade on max risk (t -2.6); ratio > 1.2 -16.8%, > 1.5 -13.0%; ratio vs return corr 0.07;
   only 2021/2024/2025 positive; standalone book CAGR -0.5..-3.9%. Refuted.
Best result of the batch: none beats the final wheel; weak leads only #7 (FOMC spread at the short strike) and #9 QQQ spread,
both crash-event dependent.

## 2026-12-16 The three open leads stacked on the final wheel (`wheel_leads_combo`)
A = held-shares bull put 0.10/0.02 x2 (A3: 3 on QQQ < -1% days), daily marks, $0.65/leg, 25% slip; B = monthly 30d put 2%
OTM x0.5, half sold at 3x; C = net liquidity 4w up puts 1.5x else 1.0x, Cs = 1.0x / 0.7x. Edge vs constant leverage at same DD.
- A no longer survives on the current wheel: 34.86 / 1.84 / -16.10, OOS Sharpe 1.60, edge -12.2. The Aug 2024 week
  (2024-07-31 spread lost 3.3% of spot x2) gives a -16% DD to April 2025. IS still great (39.5 / 2.07). A3 same (-10.5). Dropped.
- B alone 30.63 / 1.95 / -7.69, edge +5.06 (reproduces the lead). C alone CAGR up, Sharpe down (as before); Cs 29.91 / 1.85 / -8.69 +1.5.
- Best: B + Cs 29.39 / 1.96 / -6.31, edge +8.56, IS 30.06 / 2.00, OOS 29.31 / 1.96. Plateau: OTM 0-3%, take 2-4x all
  Sharpe 1.93-2.02, edge +6.5..+8.4; 5% OTM +4.6. By year: wins 2022 (+8.4 pts, Sharpe 2.76 vs 1.58), 2025, 2026; loses
  calm years 2021 (-8.3), 2023 (-7.0), 2024 (-6.2). Insurance that pays in 3 of 7 years; CAGR -1.9 vs the wheel.
  Candidate if Sharpe first; adding A to it always hurts.
## 2026-12-16 Ten ideas on the final QQQ wheel
`engine/experiments/wheel_ten_checks.py <test>`. Final wheel 31.28 / 1.83 / -9.56 (IS 33.20 / 1.91, OOS 29.59 / 1.76), 158
puts, 21 calls, 63 rolls. Overlays are compared at the same max DD on the 1.0..2.0 leverage frontier ("edge" = CAGR pts).
1. `parity` CSP vs buy-write at the same strike, executable quotes + $0.01/share stock cost + dividends: CSP cheaper on
   71% of 158 sales, mean +$0.31/share (+7.4 bp of strike); at mids the gap is +$0.05 (parity holds, the gap is the call
   bid). 0 early-exercise risks. Picking the cheaper package each time: +0.49 pt/yr (46 buy-writes). Small; not adopted.
2. `spread` put spread on call days (21 sales): 3%/6% x1 32.39 / 1.86 / -8.95 edge +1.11, x2 33.50 / 1.89 / -9.28 edge
   +2.23 (IS and OOS both up, 1 loser); 5%/8% x2 edge +1.41, 0 losers; 2%/5% x2 edge -0.31. Same idea as the held-days
   bull put spread candidate; n 21: candidate, not adopted.
3. `fly` 2/5/8% put butterfly on every put: pays on 31 of 158, payoff 0.244% vs cost 0.299% of spot; x0.5 edge -2.34,
   x2 -18.43. Refuted.
4. `stress` put size = budget / stress loss (QQQ -5%, IV +8 pts; median 2.72% per $ secured): budget 3% / 4% / 5% edge
   +3.51 / +4.60 / +3.73 but Sharpe 1.72-1.75 vs 1.83 (more size when IV is low). CAGR-only, like RV leverage; not
   adopted.
5. `corr` hold-to-expiry put P&L vs COR1M / COR3M / VXN: R2 <= 0.002, |t| < 0.6. COR1M z leverage (a 0.25/0.5) edge
   -1.2..-15.0. Refuted.
6. NDXB: no ThetaData data. XND spread already refuted (xnd_xsp). Not testable.
7. NDX (AM) / NDXP (PM) monthlies exist on ThetaData, but one contract is ~$2M notional, ~10x the $208k account. Not
   tradable here.
8. `cad` USD/CAD call spread (BS at 1.1x RV21) on the wheel in CAD (32.73 / 1.84 / -10.93, corr -0.13): every hedge
   lowers Sharpe and deepens DD (h 1.0 ATM/+3% 32.51 / 1.80 / -11.63). Refuted.
9. `placebo` 100 random roll paths matched on days left x distance buckets (43 rolls avg): 25.22 / 1.39 / -15.79 vs
   +roll 31.28 / 1.83 / -9.56; p 0.010 CAGR, 0.000 Sharpe and DD. The roll signal is real.
10. `replay` each of 242 orders missed (signal off that day and the day before): median -0.01..-0.15 pts, 27 orders
   move CAGR > 1 pt. Worst: 2020-03-13 put -6.97, 2026-03-20 put -4.03, 2025-04-01 put -3.41, 2022-09 rolls -2.5.
   Fragility sits in crash re-entry puts; never skip those fills.

## 2026-12-16 Call-day put spread (#2) explored, refuted
`wheel_ten_checks spread2`. The call days are QQQ < EMA50, Sortino < 0, down day, shares held. Per-trade net % of spot (t):
- 7d 3%/6% on call sales: n 19, +0.268% (t 5.28), 95% win, IS +0.27 / OOS +0.27; x2 edge +1.90.
- Same trigger without the held condition: all signal days n 58, -0.024% (t -0.20); signal days while not held n 41,
  -0.177% (t -1.09; 2022 -5.8%); every day n 291, +0.013%. Every one of these loses at matched DD (edge -1.6..-31.5).
- 5%/8% 7d: call sales t 6.7 but edge only +1.23; 14d: call sales t 1.66 (3%/6%) / 0.62 (5%/8%), edge -2.5..-9.5.
The edge lives only in the ~17-19 held signal days; the signal itself has none and the held-days spread is already dead
(wheel-leads-combo). A subgroup cut on 19 trades that doesn't hold up at 14d: refuted.

## 2026-12-16 All leads stacked on the live wheel (wheel_all_leads.py)
Live wheel (earnings skip) + A held-no-option-day bull put 0.10/0.02 x2 (no earnings skip) + D double calendar 0.15 delta 1%/wk + CPI legs (corrected missing-leg pricing, 68 events, rich = implied move > prior median, 24 events). Dollar P&L added on wheel equity. cagr/sharpe/dd all | IS <=2023 | OOS 2024+ | edge all/IS/OOS:
- live wheel 31.28/1.83/-9.56 | 33.20/1.91 | 29.59/1.76
- +A 35.46/1.90/-8.89 | edge +6.41 +9.11 +4.86
- +D mid 32.49/1.92/-9.54 edge +1.25 (IS -0.31); +D 25% fill 32.17/1.90 edge +0.48 (IS -1.10)
- +CPI straddle rich 31.11/1.81/-8.99 (Sharpe down); +CPI fly 3% x2 rich 30.92/1.78; all-event versions worse (fly all 30.34/1.71/-12.11)
- **A+D mid 36.48/1.98/-8.70, edge +8.04 +8.77 +6.49** (best); A+D 25% fill 36.21/1.95/-8.84 edge +7.33
- A+D mid + CPI straddle + fly rich 36.06/1.90/-9.61 edge +4.66: CPI legs cost Sharpe 0.08 and 3.4 edge. Drop CPI.
Verdict: candidate combo = live wheel + held spread + double calendar 1%; CPI legs refuted (consistent with missing-leg artefact finding). Not live without confirmation.
## 2026-12-16: final wheel on SNDK (`engine/experiments/wheel_sndk.py`)

User asked to try our wheel on SNDK (new SanDisk, WDC spin-off, trading from 2025-02-24). Final wheel settings
(down+intra calls, roll, 0.20 put, 7 DTE, 0.50 call, $208,623), 2025-03-03 to 2026-12-15, real Theta EOD chains.
Earnings skip = the mega-cap window, not SNDK's own reports.

| | CAGR % | Sharpe | max DD % | end $ |
|---|---|---|---|---|
| QQQ wheel, earnings skip | 40.12 | 2.11 | -8.46 | 382,705 |
| QQQ wheel, no skip | 35.14 | 1.82 | -9.84 | 358,748 |
| QQQ buy-hold | 13.84 | 0.65 | -19.90 | 262,969 |
| SNDK wheel, earnings skip | 12.02 | 0.59 | -29.95 | 255,560 |
| SNDK wheel, no skip | 8.60 | 0.44 | -30.74 | 241,785 |
| SNDK buy-hold | 321.97 | 1.89 | -74.78 | 2,728,540 |

Refuted. SNDK ran ~14x (adj 6.08 to a 2026 peak, then -75% into 2026-11-25): the 0.50-delta calls cap the run and the
puts still eat the crash, so the wheel keeps 12% of a 322% move with 3.5x QQQ-wheel DD. Same story as the Mag 7 /
single-name wheels (2026-12-14): the wheel only works on QQQ. Under 2 years, one name, one bubble: anecdote only.

## 2026-12-16: Cboe put-write benchmarks PUT / WPUT / PUTR / WPTR (+ BXM) vs buy-hold (`engine/experiments/cboe_putwrite.py`)

User asked to investigate Cboe's systematic put-selling indices (cash-secured ATM puts, T-bill collateral): PUT
(monthly SPX), WPUT (weekly SPX), PUTR (monthly Russell 2000), WPTR (weekly Russell 2000), BXM buy-write as reference.
Index levels from cdn.cboe.com `*_History.csv` (saved in engine/.cache/cboe/, not committed), from the first year with
daily prints (PUT 2007, WPUT 2006, BXM 2003, PUTR 2001, WPTR 2011). Buy-hold = SPY / IWM total return (yfinance).
Excess Sharpe over ^IRX on weekly returns; beta / alpha from weekly excess returns vs the ETF. WPTR has two impossible
prints (-16% on 2024-09-06 and -17% on 2025-01-31 with IWM -1.9% / -0.9%); "WPTR fix" zeroes those two days.

| index | window | CAGR % | xSharpe | max DD % | B&H CAGR | B&H xSharpe | B&H DD | beta | alpha %/yr | alpha t |
|---|---|---|---|---|---|---|---|---|---|---|
| PUT | 2007-2026 | 6.93 | 0.49 | -37.1 | 10.30 | 0.55 | -55.2 | 0.59 | -0.01 | -0.01 |
| PUT | 2020-2026 | 8.57 | 0.50 | -28.9 | 13.16 | 0.60 | -33.7 | 0.56 | -0.22 | -0.10 |
| WPUT | 2006-2026 | 4.44 | 0.30 | -28.6 | 10.47 | 0.55 | -55.2 | 0.52 | -1.87 | -1.51 |
| WPUT | 2020-2026 | 2.72 | 0.05 | -25.6 | 13.16 | 0.60 | -33.7 | 0.56 | -5.80 | -2.62 |
| BXM | 2003-2026 | 6.41 | 0.44 | -40.1 | 10.85 | 0.58 | -55.2 | 0.62 | -1.04 | -0.97 |
| PUTR | 2001-2026 | 7.34 | 0.44 | -46.2 | 7.94 | 0.38 | -58.6 | 0.55 | 1.73 | 1.20 |
| PUTR | 2020-2026 | 6.74 | 0.32 | -39.0 | 8.02 | 0.32 | -41.1 | 0.51 | 0.75 | 0.24 |
| WPTR | 2011-2026 | -4.71 | -0.37 | -72.9 | 9.03 | 0.43 | -41.1 | 0.53 | -10.25 | -4.58 |
| WPTR fix | 2011-2026 | -2.54 | -0.25 | -61.2 | 9.03 | 0.43 | -41.1 | 0.51 | -8.06 | -4.55 |

(2009-19 and 2023+ rows in the script output: same picture; PUT 2009-19 alpha +0.41 t 0.30.)

Verdict: no edge. Systematic put selling is ~0.55 beta to the index at zero alpha (PUT, PUTR t 1.2) or negative alpha
(weekly: WPUT -1.9%/yr, WPTR -8%/yr, t -4.6). Lower DD than buy-hold only because of the lower beta, and excess Sharpe
is at or below buy-hold everywhere except Russell monthly (IWM itself is weak). Weekly ATM premium does not pay for the
gap risk; monthly is break-even. The "PUT beats the S&P at lower vol" story is a pre-2007 result.

## 2026-12-17: batch 10 idea 16, QQQ put vs VIX call spread chosen by VXN vs VIX (engine/experiments/wheel_vix_regime.py)
Monthly first session, same $ (cost of a 30d 3% OTM QQQ put on 0.5x notional): QQQ put or VIX call spread (~30d monthly,
long ~1.1x / short ~1.6x parity forward, mid marks, exit last session before VIX expiry). Regime by 10-session % change:
VXN up more than VIX = "nasdaq faster". 55 months hedged (VIX 2026 cache lost, ThetaData auth down; 2020-21 zero-bid gap skipped).
Base 32.61/1.83/-10.78. Per $ debit: both rise QQQ -0.54 VIX -0.40; nasdaq faster (n 8) QQQ -0.07 VIX -0.90; not rising
QQQ -0.26 VIX -0.13; VIX-QQQ |t| <= 1.2 everywhere.
- always QQQ put 31.38/1.90/-9.08 (known hedge-carry lead); always VIX spread 31.86/1.72/-15.06
- nasdaq faster -> QQQ else VIX 32.12/1.77/-14.88; nasdaq faster -> VIX else QQQ 31.10/1.85/-10.52
VXN up more than VIX = "nasdaq faster". 67 months hedged 2020-03..2026-12 (VIX 2026 refetched; 2020-21 zero-bid gap skipped).
Base 32.61/1.83/-10.78. Per $ debit: both rise (n 15) QQQ -0.54 VIX -0.40; nasdaq faster (n 13) QQQ +0.04 VIX -0.35;
not rising (n 39) QQQ -0.33 VIX -0.01; VIX-QQQ |t| <= 0.8 everywhere.
- always QQQ put 30.95/1.92/-7.59 (known hedge-carry lead); always VIX spread 32.50/1.76/-15.06
- nasdaq faster -> QQQ else VIX 32.59/1.79/-14.88; nasdaq faster -> VIX else QQQ 30.84/1.87/-10.72
Refuted: no switch beats always-QQQ; VIX spread raises DD. Earlier VIX-vs-QQQ spread test (wheel_vix_hedge.py) agrees.
## 2026-12-16: regime gates (RSI/Sortino/DD/MA) on wheel add-ons that worked "sometimes" (`engine/experiments/wheel_gate_{hedges,calls,misc,late_held}.py` -> `engine/reports/wheel_gate_*.txt`)

Final wheel 31.28 / 1.83 / -9.56 (H1 1.91, H2 1.76). Edge = CAGR vs constant leverage at the same DD. Gates use prior close.

| Add-on | Gate | Result | Placebo p | Verdict |
|---|---|---|---|---|
| Monthly 30d crash put 2% OTM, half at 3x | every month (ref) | 30.63 / 1.95 / -7.69, edge +5.06, IS/OOS 1.95/1.97 | - | lead stays |
| same | QQQ<200d / DD>10% (17-21 mo) | Sharpe 1.95-1.96, DD back to -9.2, edge +1.4..+1.7 | 0.02-0.03 | refuted (timing real, loses DD cut) |
| same | 50d / DD>5% / RSI<40; walk-forward | edge -2.2..-0.6; WF -5.4..-6.0 | 0.04-0.29 | refuted |
| Reused 35-45d put | always (ref) | 31.51 / 1.85 / -8.39, edge +4.00 | - | lead stays |
| same | QQQ<50d / 200d / DD>10% / RSI<40; WF | edge -0.1..+4.08; WF -3.02 | 0.01-0.09 | refuted |
| Call spread under covered call | QQQ>50d&200d, RSI 50-70 | n 2, edge +0.22 | 0.67 | refuted |
| Covered-call bull put 0.30/0.15 14d | same bull gate | n 10, edge +0.26 (ungated +2.33, n 26, all 4 eras +, OOS 1.89) | 0.35 | gate refuted; ungated conflicts with earlier refute, re-check |
| Jade lizard on cash days | RSI>70 or >3% above 20d | edge <= +0.31, n 49 | 0.08-0.24 | refuted |
| Earnings-window bear put spread | QQQ<200d / <50d | edge +1.2..+1.5 (ungated 1% overlay 36.46 / 2.00 / -9.12, +5.18, 2022+ only) | 0.41-0.59 | gate refuted; ungated lead, expiry-booked |
| RV 1.5x put leverage | high RV & >200d / & DD<10%, WF threshold | edge -2.75 / -3.71, dSharpe 0 | >=0.985 | refuted |
| IV crush roll 1.15x | QQQ>200d | edge +0.70 = ungated | (roll vs random 0.025) | gate changes nothing |
| Late-week take + re-sell, 200d | + RSI<70 / >50 / Sortino>0 / DD20<3% / >50d | all lose to 200d only (+1.85..+4.69 vs +5.46) | 0.40-1.00 | refuted; 200d-only overlay 34.77 / 1.99 / -8.97 edge +5.46 both halves (approx, no daily mark) |
| Held bull put 0.10/0.02, x3 trigger | day<-1% (now) | 37.15 / 1.95, edge +8.10, 12/12 vs fixed 2 | 0.156 | keep |
| same | DD20>=3% / >=5% | edge +8.76 / +8.34, 7/12 / 10/12 vs fixed; vs day<-1% only 6/12 / 7/12, worse worst case | 0.02 / 0.03 | refuted as replacement |
| same | RSI<40 / Sortino<0 | +7.97 (1/12 vs day<-1%) / +4.17 | 0.10 / 0.70 | refuted |

Verdict: no indicator gate (RSI, Sortino, DD, 50/200d) improves any add-on. Hedge gates time crashes (p 0.02) but cut
buy count and lose the DD protection; trend gates on call-side/beta add-ons leave too few trades. Ungated leads unchanged.
Era split pre-2020 impossible (real chains 2020+).

## 2026-12-16: Wheel ideas batch 16 (10 ideas + MNQ skew proxy), final QQQ wheel and standalone put-write (`engine/experiments/wheel_batch16a.py`, `wheel_batch16b.py`)

Base: final wheel 31.28 / 1.83 / -9.56 (158 puts); standalone weekly put-write (no calls, assigned shares sold next close) 9.10 / 1.09 / -11.71 (341 puts). Edge = CAGR over the same strategy at the constant leverage with the same max DD. Reports: `engine/reports/wheel_batch16a.txt`, `wheel_batch16a_item4.txt` (item 4 after the fix below), `wheel_batch16b.txt`.

Fix: `wheel(part=...)` never fired on expiry day because the EOD surface has no expiry-day rows; it now falls back to the raw `t.quote` ask.

1. Put stop at 2x/3x credit, raw vs IV-confirmed (re-priced at sale IV still >= m x credit). Wheel: all lose 14-23 CAGR edge (2x raw 12.13/1.46, IV-confirmed 10.85/1.33). IV-confirmed stops on the wheel (n 38) cost $1.61/sh vs holding (t -1.94): most recover. Standalone: 2x raw edge +3.18 (IS 2.04, OOS 1.54 Sharpe), IV-confirmed +0.93, 3x negative. IV confirmation adds nothing. Weak standalone lead only.
2. Put strike by implied miss size (mid / digital P(ITM)). Same-day small minus big miss -0.00015 of strike, t -0.23 (333 days). All choosers below base on wheel and standalone. Refuted.
3. Covered calls by upside budget at +10% vs fixed fraction. Wheel: all lose 9-35 edge (leftover shares stall between call signals). Standalone covered-call book: Sharpe 0.79-0.84 vs B&H 0.83, only CAGR traded for DD. Refuted.
4. Bull put spread closed between strikes on expiry day vs assignment. Event study 0.20/0.10: 122 expiries, close costs +$1.12/sh vs assign + sell next open (t 2.47), +0.12 vs next close (t 0.15); 0.30/0.15 +0.70 (t 1.33). Wheel: closing loses 21-31 CAGR (no assignment = no call legs). Standalone "close every ITM put on expiry day" 11.27 / 1.48 / -9.38, edge +3.98, IS 12.39/1.42, OOS 9.97/1.72, n 48: weak lead, conflicts with the per-expiry cost; wings lose to no wing.
5. Buy limit at the strike vs the put: wheel limit - put -0.00038/strike (t -0.42), standalone -0.00080 (t -1.47); weekly book put 12.99/2.40 vs limit 8.31/0.96. Put wins.
6. Outright 1-week call at the put strike, same dollar delta: call - put -0.00158 (t -1.79) wheel, -0.00149 (t -3.50) standalone. Put wins.
7. One net exit target for the covered-call position: wheel +1% edge -9.95, +2/3/5% never trigger. Standalone collar: target 2% 5.73/0.49 vs legs 5.61/0.48, 5% 6.41/0.52 but IS 8.34 OOS 4.16; noise. Refuted.
8. Stock-price floor on the resting put order: wheel -25 to -35 edge; standalone -2% +1.56 (IS 11.04/1.18, OOS 14.59/1.81), -1.5% -0.25, tighter negative. Non-monotonic, refuted.
9. QQQ put 10:05 vs 09:35 on VIX settlement Wednesdays (n 80) vs other Wednesdays (n 267, cached days only): delta-adjusted bid change -0.49 bp (t -2.06) vs +0.03; difference -0.52 bp t -1.71; IV -0.26 vs -0.13 pts. Selling at 09:35 on settlement days is ~0.5 bp of strike better, but the final wheel sold only 2 of 158 puts on settlement days. Immaterial.
10. USO leftover shares after the 1:8 reverse split: old rule stalls (-9.28 CAGR, 3 puts); sell residual and top up both 0.08 / 0.13 / -63.5 (267 puts); B&H 7.24. Either fix restarts the wheel; adopt either as a code rule, no P&L difference.
11. MNQ overnight skew warning. MNQ options data unavailable; proxy = QQQ 25-delta put - call IV at 09:35 minus the prior close (1,679 days). Wider skew predicts slightly HIGHER put P&L, not losses: +1.57 bp per pt (t 2.49) controlling for gap and ATM IV, +2.04 (t 2.72) with prior skew. Skip top 20% widening: wheel edge -19.30, standalone -1.94; top 10%: -0.60 / -0.43. No warning value; refuted.

Verdict: nothing adopted. Leads (standalone only, weak): close every ITM put on expiry day (+3.98 edge, n 48), 2x raw put stop (+3.18).

## 2026-12-16 Mega-cap shock days: does QQQ act differently? (`engine/experiments/mega_shock_qqq.py`)

Event: one of the 21 large Nasdaq-100 names (wheel_earn_weight BIG) closes >= 8% up or down in a session (splits undone,
back-to-back +-8% reversals masked as bad prints, e.g. NVDA 2026-11-20). 395 events 2019-2026, 148 on earnings.
Control: non-event days with the same QQQ day move (+-0.5%), matched per event. Standalone, QQQ forward returns.

| slice | n | QQQ d0 % | f5 % (ctrl) | t f5 | f7 % (ctrl) | 7d dip < -3% (ctrl) |
|---|---|---|---|---|---|---|
| all | 395 | +0.22 | +0.15 (+0.43) | -1.3 | +0.46 (+0.56) | 31% (25%) |
| up | 243 | +1.52 | +0.14 (+0.32) | -0.3 | +0.64 (+0.46) | 28% (26%) |
| down | 152 | -1.85 | +0.15 (+0.59) | -1.6 | +0.19 (+0.72) | 37% (24%) |
| down, no earnings | 84 | -2.46 | +0.04 (+0.64) | -1.5 | -0.10 (+0.71) | 43% (24%) |
| up, contrib >= 0.5% of QQQ | 38 | +1.98 | -0.02 (+0.35) | -0.5 | +0.29 (+0.64) | 26% (29%) |
| down, contrib <= -0.5% | 14 | -2.55 | -1.12 (+0.54) | -1.7 | -0.78 (+0.74) | 36% (27%) |
| NVDA up | 12 | +2.25 | -1.04 (+0.50) | -1.6 | +0.52 (+0.68) | 17% (25%) |
| NVDA down | 8 | -3.24 | -1.46 (+1.02) | -1.5 | -1.31 (+0.80) | 62% (23%) |
| down, QQQ day > -0.5% | 41 | +0.39 | -0.47 (+0.40) | -2.0 | -0.27 (+0.49) | 27% (20%) |
| all 2019-22 | 176 | | -0.03 (+0.38) | -0.7 | | 38% (25%) |
| all 2023+ | 219 | | +0.29 (+0.47) | -1.2 | | 26% (25%) |

No drift: every slice |t| < 2 except one of 13 (t -2.0, multiple testing). No momentum or reversal after up shocks
(the NVDA +10% case): QQQ f5 lags control, f7 matches. Only pattern: down shocks without earnings raise 7-session
drop risk (43% vs 24%) and RV (32 vs 28), but it is 2019-22 only (2023+ 26% vs 25%) and the 5-7d mean is not
significant. Verdict: no edge; nothing to do differently on a mega-cap 10% day. Not tested as a wheel rule.

## 2026-12-16 Mega-cap shock follow-ups (`engine/experiments/mega_shock_followup.py`, output `engine/reports/mega_shock_followup.txt`)

**1. The stock itself after its own >= 8% day** (564 name-days; excess over QQQ minus the stock's own average excess):

| slice | n | x1 % (t) | x5 % (t) | x10 % (t) | x20 % (t) |
|---|---|---|---|---|---|
| up, all | 343 | +0.44 (2.3) | +0.30 (0.8) | +1.05 (1.9) | +1.68 (1.9) |
| down, all | 221 | -0.39 (-2.0) | -0.27 (-0.6) | -0.95 (-1.5) | -1.21 (-1.4) |
| up on earnings | 89 | +0.77 (2.4) | +1.80 (3.4) | +2.74 (3.1) | +3.31 (3.0) |
| up on earnings 2019-22 | 34 | +0.36 (0.8) | +1.91 (2.2) | +2.40 (2.1) | +1.84 (1.4) |
| up on earnings 2023+ | 55 | +1.02 (2.3) | +1.73 (2.5) | +2.94 (2.3) | +4.22 (2.6) |
| placebo: earnings up 4-8% | 127 | | | -0.37 (-0.6) | |

Leave-one-name-out x10 t 2.6-3.4 (no single name carries it; PLTR 10 events +5.8, TSLA 6 +12.7, META 8 -2.5).
Book: buy at the shock-day close, hold 10 sessions, equal weight across open names, cash otherwise:
long 36.2% CAGR / Sharpe 1.35 / DD -22.7% (2019-22 23.5% / 1.07, 2023+ 50.5% / 1.60), in market 30%;
hedged with short QQQ 26.4% / 1.26 / -20.4%. QQQ B&H 19.3% / 0.85.
Caveat: the 21 names are today's large caps (survivorship: no point-in-time Nasdaq-100 roster before 2025 in
.data/nport_rosters.json); the own-average subtraction and the flat 4-8% placebo argue against pure hindsight, but
a point-in-time top-N-by-cap re-run is needed before trusting it. Overlapping events: t optimistic. Lead, not adopted.

**2. QQQ premium after a shock**: short ~7d ATM straddle at the shock close vs control days with the same QQQ move:
mid +0.13% vs +0.16% (t -0.9), 2023+ -0.10% vs +0.12%; VXN - next-21d RV +2.5 vs +3.3 all days. Implied vol is
not too high after a shock (rather too low). Refuted.

## Earnings up-gap >= 8% drift, point-in-time universe (2026-12-16): refuted
Follow-up to the mega-cap lead (+2.7%/10d t 3.1 on today's 21 large caps). `engine/experiments/earn_gap_drift.py`, output `engine/reports/earn_gap_drift.txt`.
Universe: all 5,812 Polygon tickers with 20d median dollar volume >= $20M, delisted included, price >= $5; EODHD report dates, reaction day = report date (BeforeMarket) else next session. 57,987 reactions 2017-02..2026-11. Excess vs SPY from the reaction close.

| slice | n | x10 vs SPY | t | x10 vs IWM |
|---|---|---|---|---|
| up >= 8% | 5,880 | -0.21% | -1.6 | +0.12% |
| up 4-8% (placebo) | 7,163 | -0.22% | -2.5 | +0.03% |
| flat -4..4% | 31,675 | -0.28% | -6.9 | -0.02% |
| down <= -8% | 6,110 | -0.66% | -5.0 | -0.31% |
| up >= 8% top 100 by dollar volume | 225 | +0.92% | +1.5 | +1.33% |
| up >= 8% top 101-500 | 1,093 | -0.09% | -0.3 | +0.20% |
| up >= 8% 2017-21 / 2022+ | 2,130 / 3,750 | -0.12 / -0.26% | -0.6 / -1.5 | |

- Date-clustered t on up >= 8% x10: -0.1. By year: only 2020 (+0.5) and 2022 (+1.1) positive; 2023-26 all negative.
- Books, 10 sessions, 10 bp/side: all up >= 8% -2.6% CAGR Sharpe 0.08 DD -65% (SPY 0.71); top 500 +8.2%/0.40/-48%, minus SPY -1.8%; 2022+ -0.2%. Entry one day later: same.
- Only the top-100 slice is positive (+0.9%/10d, t 1.5, n 225), both eras, but not significant and too thin to trade. The +2.7% on 21 names was survivorship: names picked because they became today's winners.
- Down <= -8% does drift down (-0.66%/10d, t -5) but mostly small-cap beta (vs IWM -0.31%); not tested as a short (borrow).

## 2026-12-17: late-week take on the best stack, daily marks (`engine/experiments/wheel_stack_late.py` -> `engine/reports/wheel_stack_late.txt`)

L in A+D+L+H already is the late-week take (QQQ +0.5% intraday, QQQ > 200d). Re-run with every leg marked to chain mid daily,
margin, close fills on the trigger day. Edge = CAGR vs constant-leverage frontier at the same DD. H1 <= 2023, H2 2024+.

| Variant | CAGR / Sharpe / DD | H1 / H2 Sharpe | Edge all/H1/H2 | Worst month | -20% gap | Short-put notional |
|---|---|---|---|---|---|---|
| Wheel alone | 31.26 / 1.83 / -9.56 | 1.91 / 1.76 | 0 | -5.0% | 26.5% | 1.03x |
| A+D+L+H, old expiry-booked | 35.83 / 2.17 / -7.47 | 2.24 / 2.13 | +11.12 / +18.11 / +8.37 | -6.4% | 52.9% | 2.90x |
| A+D+H daily marks (no L) | 34.49 / 2.02 / -8.01 | 2.09 / 1.99 | +8.03 / +9.12 / +6.81 | -6.8% | 35.6% | 1.03x |
| + L on top of next put | 35.17 / 2.08 / -7.77 | 2.15 / 2.06 | +9.39 / +12.25 / +7.57 | -6.6% | 52.9% | 2.90x |
| + L replacing next put | 34.57 / 2.02 / -7.95 | 2.09 / 1.99 | +8.27 / +10.54 / +6.87 | -6.7% | 41.1% | 1.98x |

Close fills cut takes 74 -> 46 (36 when replacing). Placebo (200 random late-week day sets): replacing p 0.44 Sharpe / 0.35 edge;
on top p 0.30 / 0.385. Replacing wins 3/12 subsamples on Sharpe.

Verdict: refuted. Replacing adds nothing (+0.24 edge, = random days). "On top" gain is a second short put: 2.90x notional,
-20% gap loss 52.9%. The 2.18 stack Sharpe was flattered by expiry booking of D and L; best stack with daily marks is
A+D+H 34.49 / 2.02 / -8.01, edge +8.03. Not modelled: L-put assignment cash-settled at intrinsic, margin interest.


## 2026-12-16 Wheel ideas batch 16: ten add-ons on the final QQQ wheel (`engine/experiments/wheel_ideas_batch16.py`)

Base: the final wheel, 32.63 / 1.83 / -10.78 (CAGR / Sharpe / DD), halves 37.1 / 29.5. `wheel.py` gains `ccancel` and records the sale day in the short.
HYG and SQQQ EOD chains for 2020-2026 were fetched this run.

| # | Idea | Result | Verdict |
|---|---|---|---|
| 1 | +roll signal with QQQ distributions since the sale added back to spot | 30.47 / 1.77 / -10.78, CAGR edge -2.16. Base had 67 rolls, adjusted 71. Only 4 dropped, all near the Sep ex-dates of 2022 and 2023; the 8 new ones are path changes | refuted: ex-div rolls are rare and not harmful |
| 2 | Cancel the unfilled covered call when the fill day breaks the signal day's high | 27.19 / 1.50 / -18.46, edge -5.44. Per event (n 19): kept upside 2.36% vs forgone premium 1.43%, net +0.93% t 1.64, but the path DD doubles | refuted |
| 3 | HYG 30d 0.25d-put minus ATM IV (252d z-score) as a warning on new 0.20d QQQ puts | Puts at z>1 earn more (+0.31%, n 27) than at z<=1 (+0.14%). OLS controlling for HYG 20d return and VIX: skew_z t -0.07, VIX t 3.30 | refuted: no warning; VIX carries everything |
| 4 | Covered call at >=0.75 delta: buy it back and keep 100(1-delta) shares vs hold | n 13, -0.22% per $ t -1.96, hit 31%; worse both when QQQ is up and when it is down | refuted |
| 5 | Covered call vs resting sell limit at the strike to expiry | The ATM limit is touched 100% of the time. CC minus limit +0.61% per $ t 2.45, hit 85% (premium 1.48%) | keep the covered call |
| 6 | 35-45d ~5% OTM put held over the held episode vs a fresh 7d put each week | Long put -3.44% per episode, weekly -2.84%, versus call credit of 2.26%. Long minus weekly -0.60% t -1.65 | refuted: either hedge costs more than the calls bring in |
| 7 | Cash weeks: QQQ 0.20d/-5% bull put spread vs SQQQ 0.20d/+15% bear call spread at equal loss at QQQ -10% | 171 weeks, QQQ +1.02% / SQQQ +0.90% per $ stress, Sharpe 0.41 / 0.42, corr 0.95. SQQQ minus QQQ -0.13% t -0.27 | tie; no reason to switch (cash-week spreads were already refuted) |
| 8 | Exercise an ITM protective put vs sell put at bid + shares at close (fees in) | Exercise is better in 44.5% of quotes. In buckets >=3% ITM with 1-7 DTE, and >=6% ITM with 8-21 DTE, it wins 59-69% at +2.5..+7.9 bp. Shallow or longer-dated puts carry time value: sell (-14..-153 bp) | execution rule only: exercise deep-ITM short-dated puts when bid < intrinsic. Few bp |
| 9 | Call-spread upper strike from past 5d follow-through vs fixed +2% at the same debit | Rebound (n 125): median minus fixed -5.05% per $ debit, t -1.23. Breakout (n 353): median -4.45% t -1.52, p75 -0.83% t -0.86 | refuted |
| 10 | Reprice only after an improved quote persists 2 snapshots vs every better mid (1-min, 45 days) | Credit vs 15:30 mid: -2.42% vs -2.61%, diff +0.19% t 0.55; fill 82% vs 80%; 46% of mid rises reverse next minute | noise; the live runner does not chase quotes anyway |

Nothing adopted. Limits: experiment wheel pays no dividends to shares (affects 1 only via path); n is small for 2, 4, 5, 6 (13-20 events).
- Rerun of the 3 empty phrases (they had timed out): "terminated for cause" 130k filings / 52k events (employment-agreement boilerplate), short every cell IS and OOS negative; "cooperation agreement" long IS Sh <= 0.27, OOS -3..-18%; "disagreement with the Company" short likewise no IS edge. Refuted.

## 2026-12-16 Management-change phrases, body-only (8-K text or EX-99 press release), refuted
Pre-registered: `buyback_8k "<side>" "<phrase>" body` keeps only efts hits in the 8-K itself or an EX-99 exhibit (drops contract exhibits). Same 6-cell book, ranked on 2017-2020 Sharpe, 2021+ check.
- short "terminated for cause" (32k filings): best IS Sharpe -0.15; boilerplate survives the filter.
- short "disagreement with the Company" (22k): best IS -0.38.
- short "resigned as Chief Executive Officer": no positive OOS cell.
- long "appointed as Chief Executive Officer": IS-best small/63 Sharpe 0.72, 2021+ CAGR -9% Sharpe -0.15.
- long "cooperation agreement" (activist settlement): IS-best small/21 Sharpe 0.53, 2021+ -13% Sharpe -0.64.
All refuted; body filter does not turn these phrases into an edge.
## 2026-12-16 Late-week intraday take, bull filter (wheel_intraday_late.py)
2022 lost at every trigger, so the take was re-tested with bull filters known at the prior close. Per share, take + re-sell minus hold:
- QQQ > 200d SMA (65% of rows), all rows: up 0.5% n 117 +$1.075 t 7.13 (IS +$0.984, OOS +$1.185); up 1% n 63 +$1.002 t 3.49. Every year positive (2023 weakest +$0.02..+$0.40).
- One row per put (first trigger, no overlap): up 0.5% 74 puts +$1.015 t 8.21 win 91% worst -$2.57 (IS t 4.49, OOS t 9.48); placebo (calm day, 10:30) 30 puts +$0.060 t 0.12.
- 50d > 200d: up 0.5% +$0.989 t 5.70, up 1% +$1.106 (one put worst -$11.25). QQQ > 50d weaker (+$0.626, 2022 still -1.22). DD from 52w high > -10%: +$0.877.
- Unfiltered (for contrast): up 0.5% +$0.478 t 2.34, 2022 -$0.91.
Verdict: lead. In a bull regime the up-move take beats the calm-day placebo, so it is timing, not just extra exposure. Filter chosen after seeing 2022 (mild hindsight; 3 of 4 standard filters agree). Next: equity-curve test on the live wheel vs leverage frontier before any live use.

## 2026-12-16 Combo realism checks: calendar missing leg, spread whole contracts (wheel_dcal_fix.py, wheel_spread_contracts.py)
- Double calendar: dcal_weeks dropped weeks whose long leg had no exit quote. Kept at intrinsic: only 1 of 264 weeks (2023-12-20, -100% of debit). Mean +4.23%/wk t 2.77 at mid (IS +2.37%, OOS +6.67%), +3.04% t 2.04 at 25% fill. +D mid 32.40/1.91/-9.54 edge +1.17 (IS -0.64); A+D mid 36.41/1.97/-8.77 edge +7.75 (IS +8.47, OOS +6.59); A+D 25% 36.14/1.95/-8.89 edge +7.09. Calendar P&L still booked at weekly exit, not marked daily.
- Held spread 0.10/0.02 x2, 123 spreads, width 4.57% of spot (max 10.30%), median 30.8 contracts at $208,627; worst-case loss x2 = 9% of equity median, 21% max (fits Reg T ~50% buying power next to fully paid shares).
  whole contracts x2 35.39/1.90/-8.81 edge +6.60; max loss capped at 10% equity 34.89/1.89/-8.81 edge +6.11 (IS +8.18, OOS +4.63); 15% cap 35.31/1.90 edge +6.53; 5% cap 33.33/1.86 edge +3.91.
Verdict: both legs survive the realism fixes; candidate combo = wheel + held spread (whole contracts, max loss 15% equity) + double calendar 1%/wk. Not live without confirmation.

## 2026-12-16 Full combo: wheel + held spread + calendar + late bull take + crash put (wheel_combo_full.py)
Live wheel 31.28/1.83/-9.56. Components (overlay $ on wheel equity): A held-no-option spread 0.10/0.02, whole contracts, max loss 15% eq;
S5/S0 share-week 0.20/0.05 spread / naked 0.20; D double calendar 0.15 1% mid (missing-leg fix); L late take up 0.5% Wed-Fri, QQQ > 200d,
first per put (74 takes, +$1.015/sh, $+109k; P&L booked at old expiry); H monthly 3% OTM 30d put x0.5 held.
| variant | all | IS <=2023 | OOS 2024+ | edge all/IS/OOS |
|---|---|---|---|---|
| A | 35.31/1.90/-8.81 | 37.92/2.00 | 33.03/1.81 | +6.53/+8.88/+4.97 |
| S5 | 35.45/1.86/-12.71 | | | -2.74/+3.88/-3.87 |
| S0 | 37.59/1.91/-14.54 | | | -4.94/+6.79/-6.39 |
| D | 32.40/1.91/-9.54 | | | +1.17/-0.64/+1.91 |
| L | 32.81/1.99/-8.64 | | | +4.59/+5.67/+3.10 |
| H | 29.36/1.87/-7.91 | | | +3.17/+5.03/+2.02 |
| A+D | 36.26/1.97/-8.77 | | | +7.60/+8.17/+6.53 |
| A+D+L | 37.51/2.10/-8.09 | | | +10.81/+13.75/+7.88 |
| **A+D+L+H** | **36.06/2.18/-7.47** | 38.81/2.24/-6.09 | 33.59/2.15/-7.47 | **+11.34/+18.11/+8.86** |
| A+D+H | 34.73/2.03/-7.94 | | | +8.45/+9.14/+7.44 |
| S5+D+L+H | 36.20/2.15/-10.88 | | | +1.91/+14.72/+0.27 |
Share-week spreads (S5/S0) lose OOS at matched DD: protective put does not rescue them. Best = A+D+L+H (Sharpe first), both halves.
Gap stress (worst instant intrinsic loss, % eq, H ignored, puts closed at roll/take/stop/assignment): live wheel -10% 18.0 / -20% 28.0;
A+D 25.6 / 36.6; A+D+L 36.1 / 77.2 (2021-03-25): L as modelled keeps its re-sold put a week past the old expiry while the wheel sells its
next put (two short puts at once). Live L should replace the next wheel put; untested. Page tab "Best combo" in reports/qqq_wheel.html.
Status: candidate, not in live.

### 2026-12-16 QQQ wheel page: combo tabs with every trade
- Tabs f8-f11: Best combo Sharpe = A+D+L+H 36.06/2.18/-7.47, CAGR = S0+D+L 39.60/2.10/-12.80, middle = A+D+L 37.51/2.10/-8.09,
  user pick wheel + spread + crash put = A+H 33.72/1.95/-8.30 (IS 35.93/2.03/-8.30, OOS 31.98/1.91/-8.11, edge vs leverage +6.44 / +7.01 / +5.36).
- Each combo tab lists every trade by date: the live wheel's own (sold P/C, rolled, expired, assigned, called away) + A/S spreads, L takes, D calendars, H crash-put buys;
  plus equity/stats of each part alone on the live wheel (wheel + A only 35.31/1.90/-8.81, + H only 29.36/1.87/-7.91, + D only 32.40/1.91/-9.54, + L only 32.81/1.99/-8.64).
- Overlay tabs f3-f7 (dcal, CPI straddle, CPI fly, share-week spread, crash put) now also carry the live wheel's trades (from the earn tab), equity column = that tab's main line.

## 2026-12-16 QQQ wheel page: Wheel + naked put tab
- Tab f12 of qqq_wheel.html (wheel_strangle.py naked): 0.20 7d naked put every share-phase week, mid fills, older base wheel 32.63/1.83/-10.78: 43.54/2.04/-10.78, 532 trades listed (wheel + naked puts). Realistic (fees+slip, live wheel, wheel_combo_full S0): 37.59/1.91/-14.54, edge -4.94. Not in live.
## 2026-12-16 Wheel ideas batch 16b: ten add-ons + identical-state replay, none adopted
`engine/experiments/wheel_ideas_batch16b.py` (`deck-stack exec backend -- python -m engine.experiments.wheel_ideas_batch16b
[trail tieup disagree upcall auction fund oil callearn gamma]`). Base = final QQQ wheel 32.63 CAGR / 1.83 Sharpe / -10.78% DD
(2020-03+), mid fills, add-on legs $0.65/contract. Item 10 (replay) is built in: the base run snapshots cash, shares, open
put/call and basis every session; each rule change is re-run for 40 sessions from the snapshot at every base put decision
(155 cycles) and compared with the base from the same state (log end-equity ratio; non-overlapping subset n 25 for the t).
- 1 trailing buyback (put ask fell to <= a x premium, then rebounds to >= b x; +roll still first): 0.60/0.80 resell
  25.40/1.51/-15.08 (9 events), wait to old expiry 19.20/1.55; 0.50/0.70 25.88/1.53; 0.70/0.85 26.35/1.70; 0.40/0.60
  30.60/1.63. Take at 0.60 at once 21.37/1.21. Replay: every variant loses (win 6-30% of differing cycles, -8..-96bp,
  overlapping t -1.4..-3.6). Holding beats both. Refuted.
- 2 size by assignment tie-up: only 7 of 160 puts led to shares held >= 20 sessions. Below 50d SMA: P(tie-up) 6.9% vs
  2.3% (both halves same sign, n 5 vs 2). x0.5 below SMA, x1.41 above (same mean exposure): 22.72/1.95/-10.78; x0.75:
  27.81/1.92. Placebo (x0.5 above SMA) 43.30/1.64/-15.27: it is exposure moved out of downtrends. Levered to base CAGR
  (x0.5 rule x1.5): 33.33/1.89/-15.41 vs base 32.63/1.83/-10.78: same CAGR, DD 4.6 pts worse; at equal DD 10 CAGR lower.
  Replay -70bp (t -3.3, non-overlap -0.7). 20d DD > 5% and RV versions weaker (RV = [[wheel-lev-rv]] repeat). Sharpe lead
  only, not adopted (DD worse at matched CAGR).
- 3 0.19 / 0.21 paper wheels disagree (one in shares, one flat) on 9.8% of sessions: x0 on disagreement 27.92/1.79 vs
  constant x0.887 29.06/1.85; x0.5 29.25/1.83 vs constant 30.83/1.84. Constant smaller size wins: disagreement carries no
  information. Replay non-overlap +0.2..+17bp t <= 0.5. Refuted. (Paper 0.19: 23.02/1.38, 0.21: 30.36/1.65 = path noise.)
- 4 7d 0.50/0.25 call spread after QQQ >= 1.5% days with 7d 3% OTM call IV up > 0.5 pt: +12%/$ t 0.65 n 35 (2020-22
  -2.8%, 2023+ +24.6%) vs IV flat -0.9%; >= 1.0%: +4.8% vs +2.5%, t 0.3. Overlay at 1% debit: Sharpe 1.79 / 1.73 < 1.83.
  Refuted.
- 5 closing-auction imbalance: Nasdaq NOII history not available free -> untestable. Proxy (same contract, so the P&L
  difference = sale price difference): selling at 15:55 beats the close +2.9% of premium t 3.7 (15:30 +6.9% t 4.1, known:
  [[wheel-crash-tail]]); after a 15:30-15:55 drop <= -0.25% (n 15) waiting to the close vs 15:55: +0.9% t 0.34. The stock
  move gives no reason to wait. Refuted.
- 6 QQQ 3%/10% 30d bear put spread 50% funded by 0.25-delta / 5%-lower put spreads on the 3 mega caps with the richest
  put IV vs QQQ (top third of the past ratio): per $ QQQ debit alone -13.9% t -0.44, package -7.0% t -0.30 (n 44); name
  spreads earn +7% rich vs +12% not rich: richness adds nothing. One-name -20% gap = up to 257% of the QQQ debit. Overlay
  at 1% debit: package 32.07/1.86/-8.66, QQQ alone 31.48/1.85/-9.41: +0.03 Sharpe, inside noise; the hedge itself is the
  known bear put spread lead ([[wheel-ideas-batch8-9]]). Not adopted.
- 7 oil + yields up (USO 20d >= +10%, TLT 20d <= -3%, 19 episodes): USO 0.40/0.15 30d call spread +3%/$ t 0.09, QQQ
  0.30/0.10 put spread -20%/$; wheel lost in only 3 episodes ($224k): USO offset 0%, QQQ 33%. Overlays 1.80 / 1.81 Sharpe.
  Refuted.
- 8 covered call spanning a mega-cap report (9 cases, 2 positive reactions): name call spread +14%/$, QQQ 2%-higher
  call +10%/$; on positive reactions they recover 16% / 12% of the call-away loss. Overlays tie base (32.63/1.83). Too few
  cases, refuted.
- 9 long 14d ATM straddle when 30d ATM IV in the bottom 20% of the past year (n 66): untouched -8.6%/$ t -1.1, hedged
  at the close with shares (band 0-0.20 delta, $0.01/share) -9.6..-10.3%/$ t -2.5..-2.7. Control (every 10th session):
  untouched +3.1%, hedged -3.6..-4.1%. Gamma scalping at EOD loses; low IV is not cheap enough. Refuted.
- 10 replay harness: confirms 1-3 (trail rules lose in 70-94% of differing cycles; no single cycle > 21% of the sum, so
  not one assignment). Reusable for later rule changes: `replay(label, kw, starts)`.
### 2026-12-16: batch 15 item 16 deeper (`engine/experiments/wheel_cbelow_deep.py`)

QQQ call debit spread, long ~S(1-a) / short ~S(1+b), held to expiry (exit at intrinsic, no skipped trades), no overlapping
entries, mid fills, $0.65/contract. a 2% / b 0 / 7d, per $ debit:

| trigger | n | mean | t | excess over delta-matched QQQ (t) | 2020-22 | 2023+ |
|---|---|---|---|---|---|---|
| dip = wheel call days (down+intra) | 58 | -5.2% | -0.58 | -1.2% (-0.13) | -5.9% | -4.2% |
| day < -1% | 152 | +6.0% | 1.15 | +1.3% (0.31) | +8.8% | +3.9% |
| day < -2% | 76 | +4.2% | 0.53 | -2.5% (-0.60) | +6.8% | +0.8% |
| 3d < -2% | 108 | +5.7% | 0.90 | -0.1% (-0.04) | -0.3% | +11.1% |
| 3d < -4% | 44 | -14.5% | -1.27 | -13.8% (-2.39) | -23.9% | +1.9% |
| any day | 271 | +3.2% | 0.87 | +0.2% (0.08) | +2.5% | +3.6% |
| non-dip days | 265 | +2.6% | 0.70 | -3.2% (-1.64) | -2.4% | +5.4% |

Random non-dip placebo (200 draws, same frequency): mean +0.2%, dip -5.2%, p 0.85. Grid a 1-5% x b 0-2% x 7/14/30d: dip
cells -9.9%..+5.2%, all |t| < 1, non-dip days better in most cells: no plateau. Overlay on base wheel: 1% per trade
32.00/1.78/-11.97 (lev 1.1 at same DD: CAGR -3.55, Sharpe 1.78 vs 1.82); 2% 31.32/1.71/-13.96 (lev 1.3: -10.31).
The batch-15 +35% (n 20) came only from cycles with shares held and short strike = live covered call; it does not
generalize. Refuted: what return there is = QQQ beta, plain wheel leverage is better.


## 2026-12-18 Wheel: no T-bill, margin for extra puts (`wheel_margin_no_tbill.py`)
User: skip T-bills, always use margin to sell extra puts. Live final wheel, puts sized on lev x cash; borrowed cash pays T-bill + 1%.
"no bill" = idle cash earns 0 (cash_free = all). Data pinned to the 2026-12-16 caches (ThetaData login fails).

| lev | T-bill CAGR / Sharpe / DD | no bill CAGR / Sharpe / DD |
|---|---|---|
| 1.00 | 31.26 / 1.83 / -9.56 | 29.31 / 1.72 / -11.87 |
| 1.25 | 39.02 / 1.79 / -12.95 | 36.75 / 1.71 / -14.88 |
| 1.50 | 46.91 / 1.77 / -16.05 | 44.66 / 1.70 / -18.15 |
| 1.75 | 54.19 / 1.76 / -18.84 | 51.76 / 1.70 / -20.99 |
| 2.00 | 62.32 / 1.75 / -21.81 | 59.85 / 1.69 / -23.96 |

Dropping the T-bill costs ~2-2.5 CAGR and ~2 DD pts at every leverage: pure drag, no upside (IBKR pays interest on idle cash anyway).
Leverage scales CAGR ~+7.8 per +0.25x, Sharpe slips 1.83 to 1.75; both halves same order (2.0x IS 68.09, OOS 56.84 / DD -21.81).
2.0x = "extra put with the money": backtest DD -22% but 2020-03 start; -20% gap ~ -40% equity + margin call.
## 2026-12-17: late-week take with 5-min trigger-bar fills (FILL=5m wheel_stack_late.py)
Question: does the late-week take (L) fail only because the daily test filled at the close? Re-run with fills at the 5-min bar
that hit +0.5%: buy back at that bar's ask, sell the new 0.20-delta put at that bar's bid. Placebo days act at 10:30.
Report engine/reports/wheel_stack_late_5m.txt.

| variant | CAGR/Shp/DD | edge | placebo p (Sharpe/edge) |
|---|---|---|---|
| A+D+H daily (base) | 34.49/2.02/-8.01 | +8.03 | |
| + L replace, 5-min fills | 34.61/2.03/-7.96 | +8.29 | 0.385 / 0.350 |
| + L overlap, 5-min fills | 35.18/2.09/-7.79 | +9.35 | 0.325 / 0.445 |
| (close fills, earlier) replace / overlap | 34.57/2.02 / 35.17/2.08 | +8.27 / +9.39 | 0.44 / 0.30 |

Verdict: intraday fills give the same result as close fills. Random late-week days do just as well, so the +0.5% intraday trigger
adds nothing. The overlap gain comes from carrying a second short put (2.92x notional, -20% gap loses 54.5%). Refuted. Best stays A+D+H.
## XIU (S&P/TSX 60) wheel, synthetic (2026-12-17)

No XIU option history, so `engine/experiments/xiu_wheel_synth.py` reuses the synthetic QQQ wheel (`wheel_synth_crash.py`:
7-day 0.20 put, 0.50 call on down days, m 1.422) on XIU.TO with implied vol = VIX x median XIU/SPY RV20 ratio (0.90) x m.
"At bid" takes off XIU's half spread (~$0.07 on $51, 0.14% of price) on every sale. US T-bill for cash, CAGR in CAD.
Live MX quotes 2026-12-17 (XIU 51.45): mid IV 0.20-0.23 near 0.20 delta vs model 0.27, so the model overstates XIU premium.

| window | XIU buy-hold | XIU wheel mid | XIU wheel at bid | QQQ wheel (synth) |
|---|---|---|---|---|
| 2002+ | 9.05 / 0.61 / -47.90 | 19.11 / 2.23 / -22.31 | 10.94 / 1.38 / -22.60 | 30.41 / 2.87 / -18.35 |
| 2002-11 | 6.57 / 0.42 / -47.90 | 22.92 / 2.26 / -19.54 | 14.51 / 1.54 / -20.64 | 40.95 / 3.16 / -18.35 |
| 2012-19 | 7.79 / 0.73 / -21.20 | 14.32 / 3.51 / -5.04 | 6.49 / 1.86 / -5.36 | 19.57 / 2.67 / -8.23 |
| 2020-03+ | 14.57 / 0.88 / -31.21 | 21.70 / 2.38 / -17.05 | 13.34 / 1.57 / -17.20 | 31.29 / 2.67 / -10.53 |

Verdict: no. At realistic fills (bid, and the real IV is below the model's) the XIU wheel is about buy-hold CAGR with half
the drawdown, and 17-20 points of CAGR and ~1.1 of Sharpe below the QQQ wheel in every window. Weeklies trade ~0 volume.

XIU chain mispricing check, live m-x.ca quotes 2026-12-17 10:35 (XIU 51.54/51.55, 765 rows, 18 expiries): no tradable
mispricing. Static arbitrage at bid/ask (under intrinsic, verticals, butterflies, calendars, boxes): only 206 box "sells"
above width, all 2029/2030 LEAPS with deep-ITM American puts (early-exercise value, not arbitrage). Quadratic IV smiles
per expiry (implied forward from parity, 7-183d): two 1-cent outliers (Jan 29 C53, Feb 19 C54). ATM IV 0.144-0.170 vs 30-day
realized 0.178: options at or below realized, no premium to sell.

XIU vs US options, 2026-12-17 ~10:40, Jan 15 2027 expiry (`xiu_vs_us_iv.py`, Yahoo chains; XIU from m-x.ca):
ATM IV / 30d RV / ratio: XIU 0.150 / 0.173 / 0.87; EWC 0.163 / 0.214 / 0.76; SPY 0.177 / 0.288 / 0.61; QQQ 0.251 / 0.432 / 0.58
(US RV inflated by the 2026-11-23 shock). 0.20-delta put: XIU 49.25 IV 0.193, spread 48% of mid, bid 0.43% of spot;
SPY 675 IV 0.225, 1%, 0.67%; QQQ 615 IV 0.302, 1%, 0.93%; EWC no usable 0.20-delta quote (0.05/0.40). XIU has the
lowest IV, but vs its own realized vol it is the least cheap; the 48% spread makes it the costliest to trade either way.

## 2026-12-17: SPY after a gap up, 1/3/5 days, by gap size and gap-day close (`engine/experiments/spy_gap_up.py`)

yfinance SPY 1993-2026, 8,529 days, 4,804 gap ups. Returns from gap-day close, excess = minus all-days mean
(1d 0.047 / 3d 0.136 / 5d 0.225%). Close types: extend (close > open), fade (prev close < close <= open), filled (close <= prev close).
By size: no bucket has |t| > 1.4 at any horizon; >2% gaps (n 68) -0.40 / -0.47 / -0.37% excess, t ~ -1.
By close: extend -0.03 / -0.06 / -0.09% (t -1.7 / -1.7 / -2.1), filled +0.02 / +0.13 / +0.19% (t 0.7 / 2.6 / 3.1).
Gap fully filled = mild 3-5d bounce, gap extended = mild 3-5d lag; a few bps/day, i.e. short-term reversal.
Best cell 0.5-1% gap + filled (n 193): +0.19 / +0.34 / +0.57%, 5d t 2.7, hit 67%, positive in all 3 eras
(5d +0.25 t 0.8 / +1.00 t 2.7 / +0.91 t 2.9), but best of 15 cells. >2% + extend (n 39) -1.13% 5d, t -1.3.
Era 2020+: filled 1-2% gaps +3.2% 5d but n 10. Gap-down reference: extend (red) -0.10% 5d t -1.9, same reversal sign.
Verdict: no strong gap-up continuation or fade; only the generic "red day bounces" pattern, untested as a book.
ATH distance add-on (distance below ATH at prior close, excess vs all days in the same ATH bucket, 5d):
all days near ATH (<1%) drift less: -0.12% 5d vs all days, t -3.9. Gap ups alone by ATH bucket: nothing (best 7-15% +0.19 t 1.8).
Filled gap: <1% +0.14 t 2.1, 1-3% +0.23 t 1.9, 3-7% +0.08, 7-15% +0.56 t 2.9 (n 200), >15% +0.03.
7-15% + filled positive in all eras: +0.46 t 1.9 / +0.21 t 0.5 / +1.32 t 3.0. >15% + filled +1.8% only 2020+ (n 27), negative before.
Extended gap: 1-3% -0.17 t -2.4 and >15% -0.27 t -2.1, both pre-2008 driven (2020+ 1-3% flips to +0.16). ATH x size: nothing.
Verdict: ATH distance adds one lead (gap up filled 7-15% below ATH, ~+0.5%/5d), 15 cells tested, not a book yet.

## 2026-12-19: Gap-up search + standalone book (`engine/experiments/gap_up_search.py`, `gap_up_book.py`): candidate edge
Search: 30 gap-day conditions, singles + 2-way pairs, 1751 tests, IS 1993-2009 / OOS 2010+, same-day close info barred from the open->close target (look-ahead gave fake t ~30).
Survivor: gap up that closes in the bottom 20% of its range (clv < 0.2) with VIX up on the day -> bounce. 5d excess IS +0.51% t 4.07, OOS +0.40% t 2.98; QQQ t 3.45, IWM 3.15, DIA 3.74.
Book (long from the gap-day close, hold N days, else cash, 2 bps per trade), CAGR / Sharpe / DD:
SPY B&H 10.56 / 0.63 / -55.2. Hold 3: 7.36 / 0.85 / -13.2, 20% exposure, 499 trades, eras 0.83 / 0.75 / 1.09; next-open entry 6.19 / 0.75. Hold 5: 8.48 / 0.80 / -18.9.
Placebo (random entry days, same count): real 0.85 vs mean 0.24, p95 0.50, p 0.000.
Gap-specific: same weak close on non-gap days Sharpe 0.58 (2020+ 0.32). Without the VIX filter: 0.81 but DD -25.8.
QQQ hold 5: 11.62 / 0.77 / -22.5 vs B&H 10.40 / 0.50 / -83.0. IWM 8.52 / 0.66 vs 0.45. DIA 7.28 / 0.72 vs 0.55.
Sensitivity SPY Sharpe, clv 0.1-0.5 x hold 2-7: 0.69-0.86 everywhere (hold 1 0.45-0.63, hold 10 0.52-0.72) = no knife edge.
Cash at T-bill: lev 1 9.48 / 1.07 / -13.0; lev 2 (margin T-bill+1%) 15.79 / 0.92 / -25.2; lev 3 21.55 / 0.87 / -36.3 (Sharpe on raw returns, not excess).
Verdict: candidate. Real, robust, cross-asset, all eras; CAGR below B&H unlevered (20% exposure); needs clv + VIX known just before the close (MOC).
## 2026-12-18 Short puts by 52-week range / ATH distance (engine/experiments/put_52wk.py)
Question: are short puts safer on good stocks at the 52-week low, and unsafe near the all-time high? Standalone.
Every Friday close, 49 large caps with cached chains 2020-2025, 0.20-delta put at bid - $0.65, held to expiry close.
Survivorship: today's large caps, so dips are known to recover; this flatters the at-low bucket.
7 DTE (11,348 trades), mean %/trade on spot, ITM rate, loss when ITM, worst:
at 52w low (pos<=10%) +0.09 t -0.2, ITM 16.3%, -2.90, worst -25.5; at 52w high (>=90%) +0.01 t 0.1, ITM 17.4%, -1.90, worst -16.8.
30 DTE (10,078): at low +0.52 t 0.0, ITM 13.3%, -5.58, worst -37.1; at high +0.13 t 1.5, ITM 16.8%, -3.84, worst -40.4.
ITM rate is ~17% in every bucket: IV is higher at lows (0.44 vs 0.27) and prices the risk. Lows pay more premium but lose more when hit.
ATH distance: 1-5% below ATH is the weakest bucket both DTEs (-0.06 / -0.07, all from 2020-22, positive 2023-25); within 1% of ATH is fine.
Book 10 names/week, CAGR/Sharpe/DD: 7 DTE all 3.1/0.52/-10.8, at-low 0.0/0.00/-6.2, at-high 0.4/0.10/-9.6;
30 DTE all 4.8/1.03/-6.3, at-low 2.1/1.14/-1.6 (18% slots used), at-high 3.4/1.33/-3.3 (64% slots), ATH-15%+ 3.5/0.69/-9.1.
Verdict: refuted both ways. Not safer at lows (same assignment odds, bigger losses, worse 7d tail); not unsafe at highs.
No bucket beats selling on all names; no t >= 2 with era-stable sign.
## 2026-12-18: standalone QQQ short strangle gated by IV rank (`engine/experiments/qqq_ivr_strangle.py`)

0.20d put + 0.20d call, Friday close 7 DTE (n 360) or month-end 30 DTE (n 80), bid fills less $0.65, settled at
intrinsic (no missing-leg bias). IVR = VXN vs its 52w range; IVP = % of past 252 days lower. 1x notional, 2020-2026.
7 DTE every week: strangle +0.06%/trade t 0.9, 2.6% CAGR Sharpe 0.35 DD -11.6, OOS 2024+ -1.0% / -0.08. Put leg alone
8.3% / 1.30 / -8.8; call leg -5.3% / -0.83 (calls lose in every gate, the strangle is a put plus a losing call).
IVR > 50: -0.5% / -0.06, n 70, placebo p 0.70. IVR > 30 p 0.89, IVP > 50 p 0.76, IVP > 80 p 0.70. IVR > 70: n 30,
+0.61%/trade, 2.6% CAGR Sharpe 0.95, placebo p 0.06, the put leg carries it (30/30 wins), 8% active: too few, lead only.
Reverse is better: IVR < 30 strangle 3.9% / 0.93 / -5.7, placebo p 0.016, but OOS Sharpe 0.49. IVR bucket 40-60 worst
(-0.61%/trade t -2.3): non-monotonic.
30 DTE: every month 2.4% / 0.38; IVR > 50 0.8% / 0.22 (n 16, p 0.49); nothing beats placebo.
Verdict: "sell strangles at high IVR" refuted on QQQ, both DTEs. High IVR doesn't pay because realized vol rises with it.
Call leg is a steady loser; only the put side earns (= beta, as before). 2026 chain copied from the 2026-12-16 cache.

## 2026-12-18: managed QQQ short strangle, tastytrade-style (`engine/experiments/qqq_strangle_managed.py`)

User: "you are supposed to move the strangle as you go". Monthly entry at month-end close, daily management at the
close: take = buy back at 50% of net credit, 21 DTE = close, roll = when one leg's |delta| >= 2x the other's, buy back
the untested leg and re-sell it at the tested leg's delta (max 0.50, never inverted), same expiry. Bid/ask fills,
$0.65/contract, missing buy-back quotes priced max(intrinsic, last ask) (24-32 per run). 2020-01..2026-11, n ~80.
CAGR / Sharpe / DD (QQQ buy & hold 17.5 / 0.87 / -33.1):
| variant | 45 DTE 0.16d | 45 DTE 0.20d | 30 DTE 0.20d | 30 DTE 0.30d |
| hold to expiry | -0.3 / 0.01 / -19.2 | -0.1 / 0.05 / -19.8 | 2.8 / 0.43 / -13.1 | 0.5 / 0.10 / -16.5 |
| take 50% | 0.3 / 0.08 | -0.3 / 0.02 | 4.4 / 0.77 / -13.1 (OOS 1.7%) | 2.6 / 0.37 |
| take + 21 DTE | 0.7 / 0.18 / -11.0 | 0.6 / 0.15 | -0.4 / -0.15 | -0.6 / -0.18 |
| roll only | -3.9 / -0.34 / -24.8 | -3.6 / -0.32 / -27.4 | -2.1 / -0.28 | -0.3 / -0.01 |
| take + 21 DTE + roll | -2.4 / -0.43 | -2.9 / -0.50 | -2.0 / -0.56 | -1.8 / -0.56 |
Rolling the untested side loses in all 4 configs (-0.8..-4.9 CAGR vs the same variant without roll): it re-centres into the trend, so QQQ's
up-drift keeps testing the call and the rolled-up put collects little before the next leg out. Take/21 DTE cut the worst
trade (-13.5% to -6.5%) but not the mean. IVR > 50 + management: every variant negative (45 DTE 0.16d).
Verdict: management doesn't rescue the QQQ strangle; best cell (30 DTE 0.20d take 50%, Sharpe 0.77) < QQQ buy & hold.

## 2026-12-18: managed QQQ strangle, 4 more adjustment styles (same script, modes stop/touch/out/both)

stop = close both at a strike touch (close); touch = roll untested leg to the tested delta at a touch; out = at a touch
close both, re-open a fresh strangle ~DTE out (max 3); both = at 2x delta re-centre both legs at DELTA, same expiry.
CAGR / Sharpe, all entries (no-adjust best: 30 DTE 0.20d take 50% 4.4 / 0.77):
| mode | 45 DTE 0.16d | 45 DTE 0.20d | 30 DTE 0.20d | 30 DTE 0.30d |
| stop | -2.3 / -0.38 | -2.0 / -0.33 | -2.5 / -0.49 | -2.2 / -0.63 |
| stop + take | -0.8 / -0.14 | -2.3 / -0.46 | -1.2 / -0.26 | -1.5 / -0.43 |
| touch | -4.3 / -0.35 | -5.5 / -0.46 | -0.2 / 0.02 | -3.2 / -0.36 |
| out | -0.6 / -0.02 | -0.7 / -0.01 (DD -30.5) | -0.7 / -0.06 (DD -23.3) | -2.3 / -0.11 (DD -35.5) |
| both | -6.9 / -1.15 | -7.7 / -1.16 | -4.2 / -0.85 | -4.2 / -0.73 |
Every adjustment loses vs no adjustment; OOS 2024+ all negative. Stops cap the worst trade (-5%) but lock in losses on
moves that would have come back (win rate 40-48%). touch/both re-trigger while price sits past a strike (5-12 rolls per
trade): each roll pays the spread twice. Missing buy-back quotes priced at max(intrinsic, last ask): 92-202 per run.
Verdict: no management style rescues the QQQ short strangle; the call leg against QQQ's up-drift is the problem.

## 2026-12-18 Standalone QQQ 0.20d put: take 50% / breakeven stop / intraday, refuted

`engine/experiments/qqq_put_take50.py`. Cash-secured 0.20d QQQ put, one at a time, re-sell a new 0.20d put at the close
after any exit. Take = buy back at ask <= 50% of credit. Stop = QQQ <= strike - credit (breakeven), buy back at the ask.
5m = trigger on cached 5-min NBBO / QQQ 5-min lows, re-sell at the close; 5-min chains cover only ~30% of held days
(rest checked EOD). 2020-01..2026-12, [all | IS <=2023 | OOS 2024+] CAGR / Sharpe / DD.

| DTE | mode | all | IS | OOS |
|---|---|---|---|---|
| - | QQQ buy & hold | 17.6 / 0.77 / -35.6 | 17.4 / 0.73 | 18.6 / 0.88 |
| 7 | hold to expiry | 11.5 / 1.22 / -17.2 | 12.1 / 1.15 | 11.1 / 1.41 |
| 7 | take 50% EOD | 10.0 / 0.84 / -21.7 | 8.4 / 0.69 | 12.6 / 1.08 |
| 7 | stop EOD | 8.5 / 1.27 / -11.2 | 11.1 / 1.58 | 5.4 / 0.86 |
| 7 | take + stop EOD | 7.0 / 0.84 / -21.0 | 7.6 / 0.84 | 6.4 / 0.86 |
| 7 | take 50% 5m | 9.7 / 0.82 / -21.9 | 7.9 / 0.65 | 12.4 / 1.09 |
| 7 | stop 5m | 7.9 / 1.18 / -12.0 | 9.9 / 1.42 | 5.5 / 0.87 |
| 14 | hold to expiry | 11.4 / 1.19 / -14.9 | 10.1 / 1.05 | 13.3 / 1.38 |
| 14 | stop 5m | 7.1 / 1.07 / -13.7 | 7.1 / 0.98 | 7.2 / 1.29 |
| 30 | hold to expiry | 9.6 / 1.05 / -11.1 | 9.6 / 0.97 | 9.6 / 1.18 |
| 30 | take + stop EOD | 8.0 / 0.92 / -14.9 | 9.3 / 1.00 | 6.3 / 0.81 |
| 45 | hold to expiry | 5.5 / 0.47 / -23.0 | 2.0 / 0.21 | 10.4 / 1.01 |
| 45 | stop 5m | 5.8 / 0.79 / -17.6 | 4.8 / 0.60 | 7.2 / 1.16 |

Hold to expiry wins CAGR at every DTE <= 30. Take 50% cuts Sharpe everywhere (re-sold put sits nearer the money after a
rally, more turns = more spread). Breakeven stop cuts DD but locks in losses: the buyback at strike - credit still has
time value, so each stop loses more than the credit; 7 DTE stop Sharpe 1.27 vs 1.22 is IS-only (OOS 0.86 vs 1.41).
Only 45 DTE stop improves (Sharpe 0.79 vs 0.47), but still far below 7 DTE hold. Intraday triggers = EOD or worse.

## 2026-12-17: QQQ wheel without the assignment luck (delta, signals, exits, calls below cost, crash put, GOOGL)
Scratch scripts, not committed. Real = ThetaData EOD QQQ chains 2020-03..2025-12 (<= 16 DTE), fills 25% of the spread inside
the touch, Yahoo prices. Est = Black-Scholes on VXN, so levels are rough. "40 runs" = the final wheel with put delta jittered
+-0.025, expiry +-1 day and a random start, medians shown; this averages out which puts happen to get assigned. "Put merit" =
cash-settled puts sold every session, $ per contract at a 650 strike, HAC t. The single-path 31.28 / 1.83 / -9.56 is lucky:
40 runs give 23.1 (10-90%: 18-29) / 1.42 / -15.

**Put delta (luck-free, CAGR / DD):** 0.10 15.1 / -9; 0.15 19.9 / -15; 0.20 ~23 / -15..-21; 0.30 24.1 / -20; 0.40 26.6 / -23.
Without the 3 best rebounds 0.20 makes ~8%/yr. 4 DTE is no better than 7.

**Rolling a touched put (0.1% of strike) instead of assignment:** 2-8 pts/yr worse on real data, but that gap is mostly
rebound luck: equal without the 3 best rebounds (9.7 vs 9.8). Est 2000-2025: about equal CAGR, smaller DD.

**When to sell (46 candle / trend / vol / RSI / calendar conditions, family-wise test):** none passes on its own.
Same sign in 2020-22, 2023-25 and est 2003-19 for the 0.20 put: RSI14 < 35 (+$350 vs +$96 average), new 20d low (+$265),
VXN > 30 (+$195). Candles are not stable (hammer -$40 real, +$101 est). Close near the high: +$14 (p 0.08, est flat).
In the wheel (40 runs): puts only on fear days 13.0 / DD -9; calls also after 5d > +4% 15.7; 0.30 on fear days 23.4.

**Exits:** take profit at 70-80% +$25/contract only if a new put is sold at once (t 3.6-3.8); in the wheel 80% gives 23.7
vs 23.1 (+0.4, se 0.6), no clear gain. Stops at 1.5-4x premium: -$16..-$36. 80% take + 0.30 on fear days: 24.7 (+1.1,
se 0.5), picked from 12 variants, lead only.

**Delta by distance below the high:** 8-16% below, 0.10 / 0.20 / 0.30 / 0.50 = +54 / +73 / +69 / +74, worst 5% -80 / -1,152 /
-1,791 / -3,110: keep 0.20. 0.50 only when >= 18% below: 26.9 vs 23.1, same DD, stable for 16-22% cutoffs, but by year it
is -13 pts in 2022 and +24 in 2023: one rebound, not an edge. Not adopted.

**Never sell a call below the cost basis (40 runs, CAGR / Sharpe / DD | 2021-11-19..2022-12-28 | longest hold):**

| rule | all | slide | hold |
|---|---|---|---|
| below cost allowed (final) | 23.1 / 1.42 / -15 | +11 | 236 d |
| only strikes >= cost | 19.1 / 0.91 / -35 | -32 | 843 d |
| no call while QQQ < cost (hold_under) | 18.4 / 0.88 / -36 | -34 | 885 d |
| 0.10 put, below cost allowed | 15.6 / 1.45 / -9 | +10 | 231 d |
| 0.10 put, only strikes >= cost | 14.3 / 0.87 / -27 | -24 | 789 d |

Both floors lose to the final rule in 40 of 40 runs at 0.20 delta. Confirms the 2026-12-14 hold_under result. Refuted.

**Long 1-2 session calls, bought near the close, held to expiry:** 0.50 delta +$5 (1d, t 0.3) and +$33 (2d, t 1.5), 36-39%
win; after 5d > +4%: -$104 and -$146 (n ~95, clustered). No edge. 0DTE not testable on EOD chains.

**Overnight gaps and Micron reports:** no usable signal. Days like 2026-12-17 (gap and further rise 1.5%+ each) n = 10 since
2020. QQQ's mean |move| the day after Micron reports since 2020 is 1.10% vs 1.12% on any day (n 27).

**Crash put (existing grid above):** 2-3% OTM x0.5 stays the lead. In the 2021-22 slide a 30d put bought on each month's first
session paid in 9 / 8 / 6 / 2 of 14 months at 2 / 3 / 6 / 10% OTM, so further OTM or x1.0 does not fix a slow slide.

**GOOGL wheel (est, VXGOG):** slide 0.10 +5, 0.20 -21, 0.30 -29 (hold -42); 2021-25 17.2 / 17.9 / 18.0 (hold 29.5). The 3% OTM
x0.5 crash put costs ~2.0% of price a month (QQQ 1.3%) and takes 0.20 to 11.3: a lower delta is the better protection.
The same model puts QQQ 0.20 at -6 in the slide vs about +7 to +11 on real chains, so it is pessimistic.

Verdict: final rules unchanged (0.20 put, 7 DTE, calls below cost allowed on down+intra days).

## 2026-12-17: QQQ wheel adaptations, manual-trading session (scripts in engine/.cache/qqq_dte12/)

**Setup.** ThetaData QQQ EOD chains (dte <= 12) 2020-03-02..2026-12-16, engine/experiments/wheel.py with early roll, mean of 5 start
days, mid fills unless stated, earnings dates from SEC 8-Ks, Yahoo prices. Cells are CAGR / Sharpe / maxDD. Base wheel:
27.27 / 1.52 / -16.3 at $10M, 26.81 / 1.52 / -16.0 at $416k. "Edge" = CAGR minus constant leverage at the same maxDD. Placebo p =
share of time-shifted signals that do as well. Scripts and chains are git-ignored (local only). **Several hundred cells were tried,
so a single p of .03-.05 is weak evidence.**

**1. Take profit and resell (real.py, take_when.py).** Puts, same close / next close:

| ask left, % of premium | same close | next close |
|---|---|---|
| <=10 | 22.91 / 1.34 | 23.65 / 1.35 |
| <=15 | 25.13 / 1.46 | 24.78 / 1.47 |
| <=20 | 23.35 / 1.35 | 22.97 / 1.30 |
| <=25 | 22.87 / 1.30 | 23.32 / 1.32 |
| <=50 | 22.73 / 1.28 | 23.54 / 1.38 |
| <=25 and day up >=2% | 27.36 / 1.50 | not run |

Reopening timing: early roll next close 27.27 / 1.52, same close 21.39 / 1.21, no roll 21.72 / 1.17 / -17.5; all sales on the same
close 16.73 / 0.99 / -19.4. Calls: <=25% left 25.88 / 1.46 same, 27.74 / 1.56 next.
When does closing at <=20% and reselling win? 77 paired cases, % of account after 10 sessions: all -0.185, win 64%, worst -6.5;
QQQ up >3% in 5 days +0.190, win 80%, n 15, t 3.4, but a best slice this good appears in 14% of shuffles; below EMA50 -1.18 (n 13).
Standing rules: always 23.41 / 1.35, 4+ sessions left 26.89 / 1.50, DD down 27.68 / 1.52. Verdict: hold; the 5-day-run slice is a lead only.

**2. Weekly and monthly RSI(14) vs its average (wrsi.py, mrsi.py, *_shares.py).** Weekly EMA14: no puts below 8.41 / 1.40 / -12.1; no puts
above 24.65 / 1.43 / -12.9 (edge +2.4, placebo .03 in ~60 cells); 1.3x below 33.78 / 1.48 / -19.8 vs constant 1.3x 34.57 / 1.48 /
-21.2. Monthly best 31.51 / 1.48 (edge +1.0). Shares instead of puts when above: weekly 24.4-25.1 / 1.15-1.18, monthly 28.54 / 1.37 / -18.4
(p .07-.10). Refuted.

**3. Three down closes, buy the close, sell the next (w3down.py, bounce_margin.py, bounce_options.py).** QQQ +58.7 bp 1999-2009 (t 3.0), +18.5
2010-20 (t 1.8), +41 2021-26 (t 3.2). On the wheel with margin: 25% 29.35 / 1.60 / -15.5 (placebo p .000), 50% 31.91 / 1.66 / -15.5,
10 bp cost 28.95 / 1.59, entered a day late 26.72 / 1.49 (gone), idle cash only 26.72 / 1.50. Worst day -4.6% -> -5.8%. One-day option
versions sized to the same delta: 7d 0.20 put 29.61 / 1.62 (1.25x extra notional), 7d 0.50 call 28.13 / 1.55, call spread 27.13 / 1.51.
Lead: paper trade. Moving the wheel put to 0.30 / 0.40 / 0.50 after 3 down: 27.11 / 25.28 / 25.98, no help.

**4. Trend and daily DD (w3down_trend.py, w3down_dd.py, w3down_dd60.py).** 0.30 call above 200d, 0.50 below: 30.57 / 1.56 / -16.1 (p .00, but only
22 calls). Same split on DD EMA14/60: best 28.5. Every put-delta tilt by trend or DD lost. DD is not more reliable than 200d.

**5. Weekly DD, Return EMA 14 and 60, lookback 60 (wdd.py).** Best is the same call split: 0.30 up / 0.50 down, QQQ own EMA14 30.41 / 1.55
(p .03), vs SPY EMA14 29.64 / 1.55 (p .05), vs SPY EMA60 29.61 / 1.47 (p .05 on edge). Put tilts and size tilts: none convincing.

**6. Assignment luck (lucky.py).** 18 share periods (41% of days) made ~80% of the growth; CAGR without the best 1 / 2 / 3: ~19 / 14 / 11.
100 runs with random timing and missed trades: median 21.54 [15.3-26.4], Sharpe 1.28, DD -17.3. Expect 15-20% a year, not 27%.

**7. Bull put spreads (bullput.py; the extra trades pay bid/ask and fees).** Replacing the wheel put: 3% wide 23.11 / 1.41, 5% wide 24.30 / 1.44; no DD or
200d condition beats base. Extra weekly spread at 5% of the account at risk: 0.30/0.10 edge -3.6; 0.20/0.05 35.5 / 1.71 / -20.0,
edge +2.7; 0.20/0.05 only when daily DD vs SPY > 0: +4.1% of risk per trade, t 4.0, 35.3 / 1.83 / -20.1, edge +2.3. Needs margin on
top of a fully used wheel. Lead, no placebo run.

**8. Bullish structures, ~7 days, held to expiry (bullish.py).** Short 0.20 put + long 0.20 call, as % of QQQ price: every week +0.192 (t 2.7);
weekly DD vs SPY EMA5 live up +0.304 (t 4.1, 83% win), down +0.112 (t 1.1). As an extra 0.63x on margin when up: 35.0 / 1.82 / -18.8,
edge +3.8. Long calls and call spreads alone: no edge over the same delta in shares.

**9. Wheel put + long call of the same expiry, no extra puts (put_plus_call.py).**

| call bought | CAGR / Sharpe / DD | 2020-22 | 2023+ |
|---|---|---|---|
| none | 26.81 / 1.52 / -16.0 | 27.5 | 26.0 |
| 0.20, every put | 28.20 / 1.54 / -15.9 | 24.7 | 30.5 |
| 0.20, weekly DD vs SPY EMA5 up | 27.85 / 1.55 / -16.2 | 25.3 | 29.5 |
| 0.20, daily DD vs SPY up | 28.96 / 1.59 / -15.7 | 25.6 | 31.2 |
| 0.20, above 200d | 29.61 / 1.62 / -15.7 | 27.6 | 30.8 |
| 0.30, above 200d | 30.37 / 1.62 / -15.9 | 28.0 | 31.9 |
| 0.20, below 200d | 25.43 / 1.44 / -16.2 | 24.7 | 25.7 |

The 0.20 call costs ~78% of the put premium and pays off ~25% of the time. Nearly all the gain is 2023+. Lead, not adopted.

**10. Regime playbook: best structure per state picked on 2020-22, run on 2023+ (playbook.py).** Wheel 25.4 / 1.35. Best by return 20.9 / 1.01
(weekly DD vs SPY EMA5), best by Sharpe 12.8 / 1.71 (weekly DD + 200d, 3 states); weekly DD x volatility fell from 28.1 to 8.2. Refuted on return.

**Verdict:** wheel rules unchanged. Leads to paper trade: the 3-down bounce; the long 0.20 call above the 200d average.

**Limits:** one mostly rising period; end-of-day quotes, so no intraday fills; overlapping signals; the call split rests on ~22 calls.

**11. Bull put 0.20/0.05 when daily DD vs SPY > 0, rechecked with daily mid marks (bullput_check.py).** The first run booked P&L at
expiry, so its -20.1 DD was too shallow. Daily marks, 5% of equity at risk: half-way fill 34.6 / 1.58 / -21.9 edge -1.1; full
bid/ask 34.1 / 1.57 / -22.0 edge -1.7 (extra notional 1.54x); 1% risk 28.3 / 1.54 / -17.1 edge -0.3. Per trade +3.9% of risk,
t 3.8, 89% win, worst -100% (2025-02-18). Placebo (300 shifts): mean trade p .01, edge p .22. Not in earnings blackout:
34.4 / 1.61 / -18.5, edge +3.8 (a slice found after the fact). Verdict: the signal picks better trades, but as an overlay it
is no better than more wheel leverage. Refuted as an add-on.

**12. Long 0.20 call above 200d, luck check (call200_placebo.py).** 29.6 / 1.62 vs 300 shifted signals median 27.8 / 1.53: p CAGR
.003, p Sharpe .000. Strongest lead of the session. Off now (QQQ 667 < 200d ~687).

**13. Your DD settings: Final Score EMA 5, penalty 0.5, lookback 5, downside 10 (dd_settings.py).** Penalty, lookback and downside
change the score's size, not its sign, unless the final EMA is on. Weekly vs SPY, return EMA 2: up 75% of days, 124 flips (old
settings 54%, 346 flips). Wheel put + 0.20 call when up: new 29.2 / 1.60 (p .06 / .04), old 26.8 / 1.50. Daily vs SPY, return
EMA 2: new 29.1 / 1.59 (p .10), old 26.6 / 1.49. The new settings help through fewer flips; they do not beat 200d.

**14. Held-shares bull put 0.10/0.02 with DD and 200d (dd_wheel.py, local framework, daily marks, +25% of the bid/ask, $0.65/leg).**
The plain x2 rule here gives 33.64 / 1.63 / -19.2, edge +1.9 (the repo's own framework had +7.55 on a different base).

| sizing | CAGR / Sharpe / DD | edge |
|---|---|---|
| x2 always | 33.64 / 1.63 / -19.2 | +1.9 |
| x3 above 200d, x1 below | 35.28 / 1.71 / -17.1 | +6.8 |
| only above 200d | 31.83 / 1.67 / -15.3 | +6.1 |
| x1 DD vs SPY up, x3 down | 33.37 / 1.67 / -17.1 | +4.9 |
| same, your settings | 32.59 / 1.66 / -17.2 | +4.0 |
| x3 QQQ own DD up, x1 down | 33.82 / 1.68 / -17.3 | +5.1 |
| same spread while flat, weekly DD ret2 (your settings) up | 29.57 / 1.58 / -15.8 | +3.1 |
| same spread while flat, daily DD (your settings) up | 29.29 / 1.55 / -15.8 | +2.8 |

QQQ's own DD and DD vs SPY point opposite ways, and 30+ cells were tried. Luck checks are in item 15.

**16. Fast weekly DD, return EMA 3 / 5 / 8, Friday close vs live (wdd_fast.py).** Live = completed week on Fridays (checked).
No put, call, roll or size switch beats base by more than plain leverage: the best edges are 1.0x up / 1.3x down vs SPY
(+1.4 to +1.7, placebo p .10-.12) and call 0.30 up / 0.50 down (+1.1, p .17). The 3-down bounce gated by any weekly DD
(edge +2.1 to +3.2) never beats the ungated bounce (+3.3). Refuted.

**17. Why the bull put spreads are out (user decision 2026-12-17).** Worst 0.20/0.05 trades: 2025-02-18 -100% of risk (QQQ 539 ->
513, short 1.7% OTM, VXN 19, NVDA report week), 2022-06-09 -73% (-8.3%, VXN 33), 2024-12-24 -70% (-3.5%, VXN 17), 2026-01-28
-67% (-4.3%, mega-cap reports), 2022-05-04 -62% (-11.5%). Pattern: a 3.5-11% drop within the week, often right after a
2-4% rise with DD up; in calm markets a 0.20 short sits only 1.5-2% OTM. Credit ~8% of width, so one full loss = ~12 wins.
Losses land in the same weeks as the wheel's own put losses (at 5% risk: ~-$21k spread + wheel the same week; max DD
-16% -> -22%). The held-shares spread has the same shape (worst trades ~-6% of equity each). User verdict: too risky for
the gain; not used. Future overlays must not add loss in the weeks the wheel already loses.

**15. Luck checks for item 14 (dd_wheel_check.py, 100 shifted signals).** Flat-week spread when weekly DD ret2 (your settings) is
up: p .00; when daily DD (your settings) is up: p .01-.02. Held spread x3 above 200d / x1 below beat fixed x2 on edge in 12 of 12
subsamples (10% of held days dropped): edge +2.5 to +6.7 vs -1.0 to +3.4. The signals are real; the spreads are still out (item 17).

**18. Best page strategy without credit spreads (reports/qqq_wheel.html, repo framework, $1M, 2020-03..).** Live wheel (earnings
skip) 32.16 / 1.82 / -10.0. Without short-premium add-ons (A, S0, S5, naked put, CPI straddle/fly): + H crash put 29.36 / 1.87 /
-7.91 (edge +3.17); + D double calendar 1% 32.40 / 1.91 / -9.54 (+1.17, loss capped at the weekly debit); + L late take 32.81 /
1.99 / -8.64 (+4.59, but as modelled it keeps two short puts at once, gap stress -77%; live L untested). D+H and D+L+H without A:
not yet run.

**19. Pivot types and levels, daily and weekly (pivots.py).** TradingView formulas (Traditional R/S1-5, Classic 1-4, Fibonacci 1-3,
Woodie 1-4, Camarilla 1-5, DM 1), from the previous day or week. Next-5-day QQQ move after a close beyond each level, 1999-2019
and 2020-2026. Levels with the same sign in both periods and t5 >= 1.5 since 2020 were all closes BELOW a support: weekly
Camarilla S1-S3 (+0.24 to +0.31 / +0.40 to +0.43 % vs all days), daily Camarilla S1-S3, DM S1, Fibonacci S1 (+0.11 to +0.31).
It is the same dip bounce as the 3-down closes. Daily R3-R5: QQQ kept rising (+0.35 to +0.60 % over 5 days, 1999-2019); not a reversal.
Wheel rules on those 8 levels (put .30 / .10, no new put, no call, call .30): best edges +2.4 (daily DM below S1, no new put), +1.4, +1.1;
the rest negative. On 40 random-timing runs, none beats its own wheel run more than 52% of the time (wheel median 22.29 / 1.27 / -17.25;
best 22.00 / 1.29). Refuted: pivots, Camarilla included, add nothing to the wheel. H4 pivots not tested yet (needs intraday bars).

## 2026-12-17: market-regime switch for the put delta (ATM in good trends, 0.20 otherwise), in progress
Goal: a rule that picks the market type (steady rise, choppy, long slide) from what is known each day, chosen on
2003-2019 estimated prices, then beating 0.20-always on 2020-2025 real chains (30 jittered runs) without doing worse
in the 2021-11-19..2022-12-28 slide. ATM = 0.50-delta 7-day put; trend inputs from Yahoo QQQ closes (SMA50/200).

Real 2020-2025, 30 runs (CAGR vs 0.20, runs better, worst DD, slide):
0.20 always 23.7, -16, +12 | ATM always +1.8 (15/30), -27, -16 | A ATM above 200d +6.4 (28/30), -21, +2 |
B above 200d & SMA50 rising +4.3 (26/30), -20, +6 | C above 200d, above 50d & SMA50 rising +5.2 (27/30), -19, +8 |
D above 200d & 50d +6.1 (28/30), -20, +4 | E SMA50 > SMA200 +3.6 (22/30), -23, 0 | H 0.35 above 200d +2.8, -20, +4 |
ATM when choppy (ER20 < 0.25) +1.8, -26, -11 | ATM within 10% of high +1.9, -22, 0.

Estimated 2003-2019 (10 runs; fair-priced model, so levels are low): 0.20 always 8.4, DD -33, GFC -22 |
A +1.5 (8/10), GFC -30 | C +1.0 (8/10), GFC -24 | D +1.5 (9/10), GFC -25 | E +1.7, GFC -27.
Dot-com 2000-03..2002 (est): 0.20 -21% total | A -41 | B, C, D -36 | E -35 | ATM always -66.

So far: trend-gated ATM adds 1-6 pts/yr in normal and rising years, in every sample, but every version loses more
in slides and crashes (real slide +2..+8 vs +12). Trend filters confirm a turn too late. Next: protective puts when
the trend breaks. Retail-share split: retail ~10% of US equity volume 2010-11, ~15% 2019, ~20% 2020, 22-25% 2021,
~18-20% 2024-25; options ~25% 2015, ~36% 2019, ~45% 2020 (sources disagree). The clear break is 2020 (zero
commissions from 2019-10), not 2016; results will be split pre-2016 / 2016-19 / 2020+.

Update (same day): protective puts and dip rules.
- Protective ~14d puts (2% / 5% OTM) bought while holding shares below the 50d SMA, or whenever QQQ is below its 200d:
  real 2020-25 they cost 1.5-2.5 pts/yr on 0.20-always and make the slide WORSE (+4..+10 vs +12); in 2022 one 2% OTM
  14d put cost ~1.1% of notional per fortnight, -$71k net in 2022 on ~$1.3M (bear rallies). Est 2003-19 they cut DD
  (-33 -> -21..-25) and GFC (-22 -> -12..-15) for ~1 pt/yr; dot-com mixed. Real chains price them higher than the model.
- Est 2016-19 vs pre-2016: trend-ATM rules add ~5 pts/yr after 2016 vs ~0.5-1 before (rule D 16.6 vs 11.8, A 16.8 vs
  11.8; pre-2016 8.1/7.8 vs 7.4). Consistent with a post-2016 change, but four mostly-bull years.
- Dip / calm rules picked on est 2003-19 (10 runs): F5 ATM above 200d & VXN below its 1y median +1.5 (8/10), GFC -19 vs
  -22, dot-com -22 vs -21; F1 ATM above 200d & below SMA20 +1.0, GFC -21. Real 2020-25 (30 runs): F5 25.7 (+3.0, 27/30),
  DD -20, slide +4 vs +12; F1 24.8 (+2.3, 25/30), slide +5. Still fail the slide: at the 2021-11 top QQQ was above its
  200d with low VXN, so every "good regime" signal sold ATM at the top. Next: earn in the slide instead (call-spread
  overlay below the 200d).

**20. H4 pivots (pivots_h4.py).** Yahoo hourly bars 2024-01-23..2026-12-17 (Polygon key 401, ThetaData stock bars not on the plan),
H4 = 09:30-13:30 and 13:30-16:00 as on TradingView; levels from the morning bar, checked at the close. All days +0.32 % over 5 sessions;
below Fibonacci S1 +0.91 (n 109, excess t 2.0), below Camarilla S2 +0.78 (n 186, t 2.3), below Camarilla S3 +0.92 (n 136, t 2.5):
the same dip bounce. Wheel 2024-02+ 24.85 / 1.45 / -15.6. Best rule: below Camarilla S3, call .30, 26.00 / 1.49; puts .30/.10 and
no new put are within +-0.5 or worse (put .30 below Camarilla S2: 21.30). About 3 years, one regime. Refuted.

Update: call-spread overlay in downtrends (sell ~7d 0.20/0.10-delta QQQ call spread while QQQ < SMA200, n = size x
equity / (spot x 100), at bid/ask, $0.013/spread, mid marks). Picked on est, checked on real (30 runs):
- Est 2003-19 (10 runs): F5 + spread x1 9.5 (+1.3, 8/10), GFC -11 vs -22, DD -30 vs -33; dot-com -18 vs -21 total.
  G3 F5 + spread x2 9.3 (+1.1, 8/10), GFC -2.5, DD -27; dot-com -14 (7/10). G1 (F5 & above SMA50) + x1 10.1 (+1.9, 9/10).
- Real 2020-25: F5 + x1 25.4 (+2.6, 27/30), slide +6 vs +12 (12/30 not worse); G3 25.1 (+2.3, 26/30), DD -17 vs -16,
  slide +9.1 vs +12.1 (14/30 not worse); half F5 / half 0.20 + x1 24.5 (+1.2, 26/30), DD -16, slide +9.4.
  0.20 + spread x1 alone: 23.4 (-0.3), DD -15, slide +14.9. The overlay helps the slide in every rule; it is late
  because QQQ stayed above its 200d until late 2022-01, two months into the slide. Next: trigger on SMA50 too.

**21. Double calendar on real 7d + 13-45d chains (dcal.py, dcal10.py; chains engine/.cache/qqq_dte45, local).** Sell ~7d put and call at
|delta| D, buy the same strikes ~L days out, close all at the short expiry close; daily mid marks, fill = mid + phi x half spread
per leg, $0.65/leg/side; debit = 1% of equity per week unless stated. Base 26.81 / 1.52 / -16.0.

| D / L, phi .25 | per week, % of debit | t | 20-22 / 23+ | wheel + it | edge |
|---|---|---|---|---|---|
| 0.10 / 21d | +3.8 | 1.8 | +4.1 / +3.5 | 29.15 / 1.62 / -15.9 | +2.5 |
| 0.10 / 30d | +4.1 | 2.9 | +3.9 / +4.3 | 29.30 / 1.63 / -15.3 | +3.5 |
| 0.15 / 30d | +2.4 | 1.8 | +2.1 / +2.6 | 28.26 / 1.58 / -15.9 | +1.6 |
| 0.20-0.50, any L | -3.4 to +1.4 | | | | -5.5 to +0.6 |

Fills, 0.10 / 30d: phi .5 +2.8 (t 2.1) 28.52 / 1.60 / -15.4 edge +2.6; full bid/ask +0.8 (t 0.6) edge +1.1. (phi 0 shows +26.1 from
one bad quote in 2023+; ignore.) 0.15 / 30d at full bid/ask: -0.6. Size at phi .5: 2% 30.22 / 1.65 / -14.8 (edge +5.2), 3% 31.92 /
1.69 / -14.2 (+7.7); drawdown falls as size rises. Gates (DD up, VXN low, 200d, blackout) change little (edge +1.6 to +2.4 vs +2.6 ungated).
Crash weeks: 0.10 / 30d made +20.6% of debit in QQQ weeks < -4% (n 28) and +13.5% in weeks > +4% (n 38); 0.15 / 30d lost 5.3% in
weeks < -4%. Correlation with the wheel's week 0.11. Worst week -100% of debit (= -1% of equity at 1%). By year (0.10 / 30d, phi .5):
2020 +7.9, 2021 -2.9, 2022 +5.1, 2023 -1.1, 2024 +9.7, 2025 +2.7, 2026 +0.5. Debit ~1.84% of QQQ per double calendar (~$1,230 at 667).
100 random-timing wheel runs (calendar P&L itself fixed, so this tests the wheel side only): 0.10 / 30d CAGR 23.93 vs 21.54, Sharpe
1.39 vs 1.28, DD -16.55 vs -17.27, better CAGR and Sharpe in 100%, DD in 93%.
Verdict: lead, the first add-on today that does not lose in the wheel's crash weeks; loss capped at the weekly debit. The edge depends
on fills: half-way between mid and natural keeps it, full natural mostly erases it. Paper trade 0.10 / ~30d at 1% with limit orders
near mid before any live use.

Update: earlier SMA50 trigger and sizing (est pick first, then real, then 30 fresh real runs, seeds 100-129).
- Est 2003-19: H2 (F5 + spread x1 below SMA200 + x1 below SMA50) +1.0 (8/10), GFC -6.5, dot-com -7 total (9/10);
  H3 (F5 + x3 below SMA200) +0.9 (8/10), GFC +6, DD -24.5; H4 (half F5 / half 0.20, x2 below SMA200) +0.4 (8/10),
  GFC -4.7, DD -25, dot-com +2.8/yr (9/10). Picked H2.
- Real 2020-25: H2 fails (+1.7, slide +6.2 vs +12.1; the SMA50 trigger whipsaws in 2022 bear rallies).
  H3 +2.0 (25/30), DD -17.3, slide +11.7 (17/30 not worse); H4 +0.9 (se 0.24, 24/30), DD -15.1, slide +12.1, mean +1.8.
- Fresh real runs: H3 +2.2 (24/30), DD -16.6 vs -15.2, slide +13.1 vs +10.3 (21/30); H4 +1.0 (se 0.24, 23/30),
  DD -14.6 (10% worst -16.2 vs -20.6), slide +13.5 vs +10.3 (22/30 not worse).

**Result: H4 passes all three checks** (positive on est 2003-19 and dot-com, beats 0.20-always on real in most runs in
both seed sets, slide not worse in median or mean). Caveats: it was the third candidate of its round after the
primary failed on real; the gain is small (~1 pt/yr, ~2.2 for H3); the spread size x2 is untested for margin in a
cash account.
H4 rule: split the account in two. Half A: 7d put at 0.50 delta when QQQ > SMA200 and VXN < its 1y median ("calm
rise"), else 0.20 ("choppy" or "slide"). Half B: the final wheel (0.20). While QQQ < SMA200 ("slide"), each half
also sells a 7d 0.20/0.10-delta call spread, 2 per 100-share equivalent of its equity, held to expiry.

## 2026-12-18 Standalone QQQ 0.20d 7 DTE put: exits by price action since the sale (lead)

`qqq_put_take50.py`, MOVE=1 and DAYS=1. EOD closes; after any exit a new 0.20d put is sold at the same close.
CAGR / Sharpe / DD [all | IS <=2023 | OOS 2024+]. Hold to expiry: 11.5 / 1.22 / -17.2 | 1.15 | 1.41.

- MOVE (QQQ vs entry close, any day): take on QQQ +x% always hurts IS. Stop only at -5%: 10.7 / 1.42 / -9.5 | 1.53 | 1.32
  (14 stops). Tighter stops (-1..-3%) cut CAGR to 6-8%.
- DAYS (session k after the sale, QQQ up/flat/down by band b, each class close+re-sell or hold; 168 rules ranked by IS):
  day 1, QQQ <= -1% vs entry: close + re-sell, else hold: **10.5 / 1.53 / -10.5 | IS 1.52 | OOS 1.55**, 85 exits.
  Neighbours hold: band 0.5% 1.41/1.59, 2% 1.57/1.24. Placebo (random day-1 closes at the same rate, 100 draws):
  median Sharpe 1.03, p 0.00. Closing on up moves or flat days does not help OOS.
- Price structure (every session since the sale HH+HL = up, LH+LL = down): best day-1 down close IS 1.18 / OOS 1.67,
  day-2 down 1.28 / 1.02; weaker than the % band.
Lead: a day-1 -1% stop lifts Sharpe 1.22 -> 1.53 at -1 CAGR, both halves, beats placebo. Best-of-168 search; 5-min fills
and the 0.20 put after the stop not checked intraday.

### 2026-12-18 follow-up: borrow only the gap for one extra put (floor + 1 contracts)
User: not a fixed 1.25x, just the margin needed to sell one more put than cash covers. `choose` hook: default pick, n = cash // (K x 100) + 1.

| sizing | T-bill | no bill |
|---|---|---|
| floor (live) | 31.26 / 1.83 / -9.56 | 29.31 / 1.72 / -11.87 |
| floor + 1 | 33.59 / 1.81 / -10.56 | 31.33 / 1.72 / -12.42 |

IS 35.92 / OOS 31.45 (T-bill). Plain lev frontier at DD -10.56 gives ~33.55: floor+1 = same as plain leverage (~1.07x), no extra edge.
Pick it only as a leverage dial; T-bill still worth ~2 CAGR.

### 2026-12-18 QQQ wheel page: tab f13 "Wheel + extra put (margin)"
`PAGE=1` writes `qqq_wheel_extra_put_chart.json`; 33.59 / 1.81 / -10.56 vs wheel 31.26 / 1.83 / -9.56, all wheel trades listed.
## 2026-12-18: S0 and L struck from the QQQ wheel page (user decision)
Rule (user): no technique that can get a margin call on a -10% QQQ gap. Struck: S0 (naked 0.20 put in share weeks; naked put
x2 margin call at -10%, maintenance 1.15-1.19, -20% gap costs 60% of equity) and L (late take as modelled = two short puts,
2.90x short-put notional, -20% gap -52.9% to -77%). Removed tabs: Best combo Sharpe (A+D+L+H), Best combo CAGR (S0+D+L),
Best combo middle (A+D+L), Wheel + naked put; their chart files deleted. `wheel_combo_full.py` PAGE picks now skip any stack
with S0 or L (not re-run). Kept: wheel, A, D, H, S5, CPI tabs, A+H. Best kept stack with daily marks: A+D+H 34.49 / 2.02 / -8.01.

## 2026-12-18 QQQ wheel: how often it goes in the money

Final wheel (0.20 delta 7d puts, +roll on any drop, earnings skip, 0.50 delta 7d calls), 2020-03 to 2026-12-18, baseline
32.59 / 1.83 / -10.78. Log counts: 160 puts sold, 67 closed early by the +roll (stock fell but put still in profit), 93 held to
expiry, 15 expired ITM and assigned = 16% of held puts, 9% of all puts sold (~2 a year; 2022 4, 2023 1). Calls: 20 sold,
15 called away (75%, expected at 0.50 delta). Share phases = 15 assignments in ~7 years. SPY 2026 chain cache copied from
2026-12-17 (Theta auth fails in the container); no effect on QQQ counts.

Update (same day, user): tabs restored but marked red with a LIQUIDATION RISK banner at the top of each (Best combo Sharpe /
CAGR / middle, Wheel + naked put), quoting each tab's gap stress. Generator exclusion reverted; the rule stays: not for live.

## 2026-12-18 net-liquidity put lever, CAGR-first re-check (wheel_netliq_explore.py)
Live wheel, puts hi when WALCL-TGA-RRP 4w log change > 0 (53% of sessions), else lo. Edge vs constant-lev frontier at same DD (grid tops at 2.0x, so 2.5x edges are flattered by the clamp; compare with constant at the same average leverage).
| hi/lo (avg) | CAGR/Shp/DD | edge | IS | OOS | constant at avg |
|---|---|---|---|---|---|
| 1.5/1.0 (1.26) | 44.37/1.79/-14.09 | +3.07 | 47.66/1.92 | 41.43/1.67 | 39.55/1.79/-13.06 |
| 2.0/1.0 (1.53) | 57.32/1.76/-18.73 | +3.79 | 62.31/1.92 | 52.76/1.61 | 47.79/1.77/-16.68 |
| 2.0/1.5 (1.76) | 59.60/1.77/-19.69 | +3.41 | 64.73/1.91 | 54.89/1.63 | 55.08/1.75/-19.17 |
| 2.5/1.5 (2.03) | 72.75/1.75/-23.93 | +10.43* | 79.78/1.91 | 66.23/1.59 | 63.65/1.74/-22.23 |
| 2.5/1.0 (1.79) | 70.41/1.73/-23.33 | +8.09* | 77.23/1.91 | 64.11/1.56 | 55.85/1.75/-19.45 |
| 1.5/0.5 (1.03) | 42.04/1.77/-13.59 | +1.99 | 44.77/1.93 | 39.80/1.63 | 31.97/1.81/-10.17 |
Year by year 2.5/1.0 vs constant 1.79: wins 2020 (+58), 2021, 2023, 2025 (+30), 2026; loses 2022, 2024. Edge concentrated in 2020 and 2025.
Outside the options sample, Nasdaq Composite next-week return up vs down liquidity weeks: 2003-08 t -0.28, 2009-14 t +2.39, 2015-19 t +0.27, 2020-26 t +0.54, all 2003-26 +0.32% vs +0.09% t 1.46. Signal is a QE-era (2009-14) effect on the index; weak elsewhere.
Verdict: CAGR lever holds (+3..+4 at matched DD, +9..+15 vs same average leverage at 1-4 pts more DD), OOS Sharpe always below constant; DD -19..-24% at 2x+. Candidate for CAGR-first, no live change without confirm.
## 2026-12-18: best combos redone without liquidation risk (SAFE=1 PAGE=1 wheel_combo_full.py)
S0 and L stacks excluded; added D+H, S5+H, S5+D+H. Data through 2026-12-16 (cache, today pinned 2026-12-17; red tabs ended 12-15:
S0+D+L 39.39 here vs 39.60). Picks (CAGR / Sharpe / DD | edge vs leverage all/IS/OOS), 3 green tabs on qqq_wheel.html:
- Sharpe: A+D+H 34.49 / 2.02 / -7.94 | +8.22 / +9.14 / +6.92
- CAGR:   S5+D 36.17 / 1.93 / -12.60 | -1.75 / +6.56 / -2.64 (loses to plain leverage OOS; gap -10% 19.0%, -20% 36.0%)
- middle: A+D 36.03 / 1.96 / -8.77 | +7.38 / +8.17 / +6.04 (gap -10% 25.6%, -20% 36.6%)
Others: D+H 30.30 / 1.95 / -7.89 (+4.18), S5+H 33.85 / 1.92 / -12.72 (-4.33), S5+D+H 34.64 / 1.99 / -12.45 (-2.95).
A+D is the practical CAGR pick: 0.14 pt below S5+D with 3.8 pt less DD and positive edge in both halves.

## 2026-12-18 net-liquidity signal without leverage (wheel_netliq_nolev.py)
Live wheel 31.26/1.83/-9.56. Levers on liquidity up/down weeks (4w WALCL-TGA-RRP > 0), puts never above cash. Placebo = signal shifted 26/52/78 weeks.
| lever up/down | CAGR/Shp/DD | edge | IS | OOS | placebo edges |
|---|---|---|---|---|---|
| put delta 0.30/0.20 | 28.40/1.54/-15.83 | -17.86 | 29.65/1.52 | 27.53/1.62 | -20.06 -12.24 -8.30 |
| put delta 0.25/0.15 | 29.07/1.72/-11.34 | -6.16 | 31.67/1.84 | 26.51/1.59 | -15.29 -14.01 -4.56 |
| put delta 0.20/0.10 | 31.77/1.90/-10.77 | -2.24 | 34.95/2.06 | 28.53/1.73 | -15.26 -1.94 -9.77 |
| call delta 0.30/0.50 | 30.14/1.69/-10.75 | -3.81 | 36.74/1.83 | 22.79/1.52 | -7.03 -12.25 -5.09 |
| call delta 0.20/0.50 | 30.02/1.67/-11.44 | -5.43 | 36.33/1.80 | 22.95/1.54 | -8.44 -11.46 -5.70 |
| puts 1.0/0.5x | 29.03/1.84/-8.87 | +0.07 | 30.49/1.97 | 27.93/1.72 | -6.79 -3.59 -5.25 |
| no puts on down weeks | 27.01/1.75/-10.19 | -5.67 | 29.00/1.91 | 25.21/1.59 | -20.97 -6.21 -15.35 |
| put 0.30/0.20 + call 0.30/0.50 | 30.54/1.52/-16.09 | -16.47 | 32.16/1.48 | 29.20/1.64 | -9.82 -25.73 -11.63 |
Real signal beats every placebo, but no unlevered use beats the plain wheel at matched DD. Best: 1.0/0.5x ties (+0.07); put delta 0.20/0.10 Sharpe 1.90 but DD -10.77, edge -2.24, gain is IS (2.06) not OOS (1.73). Verdict: the signal only pays as extra size on up weeks (leverage); refuted without leverage.
## 2026-12-18: monthly gap-up / gap-down counts as a next-month signal (gap_count_month.py) — no edge
Gap = open / prior close - 1; counted per month at |gap| > 0.25% and > 0. SPY averages 6.5 up / 4.8 down gaps a month
(> 0.25%), 11.8 / 9.1 any size; QQQ 7.7 / 5.9, IWM 7.5 / 5.7.
A) Indices 1993+, net = up - down, terciles point in time: corr(net, next month) -0.28..+0.17, sign flips by era.
Only 1993-2008 SPY/QQQ show "more up gaps = better next month" (t 1.9-2.5); 2009+ gone. 2021+ it reverses on IWM/DIA
(many down gaps = better next month, t 2.3-2.6 lo-all, corr -0.2..-0.28: a dip-bounce, 71 months). Timing long only when
net >= 0: every era and ETF below buy and hold on Sharpe 2009+ (SPY 2021+ 0.68 vs 0.91).
B) Top 500 stocks PIT 2021+, quintile sort on next-month excess vs universe: up count q4-q0 +0.68%/mo t 1.0, down count
-0.42 t -0.6, net +0.66 t 1.0, same sign both halves but t < 1. Best book (net q4) 4.7 / 0.35 / -23.4 vs SPY 11.5 / 0.80.
Verdict: gap counts don't predict next month. Possible lead only: IWM/DIA many-down-gap months 2021+ (= known dip bounce).

## 2026-12-18: buy QQQ when IV rank <= 10% (qqq_low_ivr_buy.py) — no edge
IVR = (VXN - 252d low) / (252d high - 252d low), same rule as live/iv_rank.py; 2002-2026, IVR <= 10 on 21% of days.
Non-overlapping forward returns, signal vs all days: 5d +0.21% vs +0.28% (t -0.47); 21d +1.49% vs +1.17% (t +0.60,
2020+ +2.92% vs +1.63% t 1.26 only); 63d +4.06% vs +3.56% (t +0.32). 2009-19 slightly worse than baseline at 21/63d.
Standalone hold H days after each signal: B&H 12.9 / 0.65 / -53.4; hold 5 3.9 / 0.48 / -24.3 (placebo p 0.72);
hold 21 6.9 / 0.64 / -25.8 (p 0.62); hold 63 7.5 / 0.55 / -42.5 (p 1.00). Lower DD = less time in market only.
Verdict: low IV rank is not a buy signal for QQQ; returns after it = ordinary days.

## 2026-12-18: same gap-count study on weeks (FREQ=W gap_count_month.py) — no edge, one 2020+ lead
Weekly SPY ~1.5 up / 1.1 down gaps > 0.25% (2.7 / 2.1 any size). Corr(net, next week) |r| <= 0.12 everywhere.
A) Indices: only 2020+ QQQ (> 0.25%) and 2021+ SPY (any gap) show "net >= 0 week = better next week":
QQQ 2021+ high-net weeks +0.60% vs low +0.01% next week, t 2.7; long only net >= 0, else cash: 15.2 / 0.89 / -16.7 vs B&H
14.2 / 0.72 / -35.1. SPY 2021+ any gap 13.0 / 1.08 / -10.5 vs 13.1 / 0.84 / -23.9 (t 2.5). But 2009-2019 the same rule loses
(QQQ 1.03 vs 1.16, SPY 0.79 vs 0.95, IWM 2020+ reverses), 16 ETF x threshold x era cells tested: era-specific, weak lead
(= short-term momentum, mostly DD control). No costs (≈ 20 switches / year).
B) Top 500 stocks 2021+, weekly quintiles, no costs: net q4-q0 +0.17%/wk t 1.3; 2021-2023 +0.38 t 2.2, 2024+ -0.04 t -0.2.
Long top-net book 7.6 / 0.48 / -24.9 vs SPY 12.1 / 0.78. Sign flips by half: no edge.
Follow-up, does the size matter (excess vs all days, non-overlapping): 21d IVR 0-2 +0.32% (t 0.5), 2-5 +0.47% (0.8),
5-10 +0.11%, 10-20 -0.03%, 20-40 +0.09%, 40-70 -0.03%, 70-100 -0.60%; 63d 0-2 +0.40%, 2-5 +0.82%, 5-10 +0.66%, all t < 0.6.
No dose-response: lowest bucket not best; 2009-19 negative in every low bucket. Only 2020+ 21d is monotonic
(+1.47 / +1.36 / +0.91 / +0.35 / -0.14 / -1.48 / -1.35%) but n 15-25 and t <= 1.0. Size doesn't rescue it.

## 2026-12-18 tasty canon strangle on SPY / IWM + IV rank direction (`qqq_strangle_managed.py` TK=, `strangle_ivr_synth.py`)

tastylive core rule: 0.16d strangle, 45 DTE, take 50%, sell at high IVR. `qqq_strangle_managed.py` now takes TK (vol index
VIX/RVX/VXN for IVR), TAKE, same bid/ask fills, monthly entry 2020-01..2026-10. Sharpe [all | IS <=2023 | OOS 2024+]:
| variant | SPY | IWM |
| hold to expiry | 0.47 / 0.49 / 0.43 (CAGR 2.9, DD -9.1) | 0.08 / -0.29 / 1.73 (DD -25.7) |
| take 50% | 0.61 / 0.58 / 0.65 | -0.02 / -0.44 / 3.59 |
| take + 21 DTE | 0.59 / 0.70 / 0.40 | 0.35 / 0.36 / 0.36 |
| IVR > 50, take 50% | -0.19 / 0.04 / -0.59 (n 12) | -0.16 / -0.23 / 0.20 |
| IVR < 30, take 50% | 2.32 / 2.40 / 2.21 (n 59, CAGR 4.6, DD -2.4) | 0.63 / 0.09 / 2.70 (n 50) |
Gate placebo (random months, same count, 5000x): IVR < 30 p 0.006 SPY, 0.052 IWM, 0.011-0.070 QQQ. Months out of the gate
lose -0.4..-0.7% on all three.
Long-history check: BS strangle priced at VIX/VXN (no skew), every 21 sessions, 1994+/2002+. High IVR is BETTER in every
era (SPY <30 minus >50 t -1.1 / -2.7 / -3.4 for 93-08 / 09-19 / 20-26; QQQ +0.1 / -3.7 / -5.3). It disagrees with the real
chains on the 2020-26 overlap (synthetic >50 +2.1%/trade, chains negative), so the chain result hangs on 12-23 high-IVR
month-end entries (2020, 2022) and the synthetic on skew-free credits: neither direction is reliable.
Verdict: canon strangle Sharpe <= 0.61 on SPY, ~0 on IWM, below buy & hold; the IVR gate direction is sample-dependent,
no tradable rule. 50% take helps Sharpe a little on SPY only (0.47 to 0.61). Nothing adopted.
Follow-up (user asked about the 2.32): the SPY IVR < 30 + take 50% book dodged Covid by entry-date luck. 2020-01-31 entry
had IVR 56 (VIX jumped late Jan) and is the worst trade of the whole sample (-8.6%), so the gate skipped it. The synthetic
(21-session grid, different dates) caught a low-IVR Feb 2020 entry: -27% of notional in one trade. Synthetic IVR < 30 book
Sharpe by era: SPY 1.31 / 2.34 / 0.38, QQQ 0.64 / 1.20 / 0.48 (93-08 / 09-19 / 20-26); all-months book beats it in most
eras. Worst synthetic <30 trades: SPY 2020-02 -27.0, 2002-05 -7.6; QQQ 2008-08 -17.9. CAGR 4.6% on 1x notional needs ~3x to
matter, where a -27% month = ~-80%. Verdict unchanged: crash-from-calm risk is the whole risk of low-IVR selling, and the
2020+ chain sample has no such entry.

## 2026-12-18: gap-count study 2021+ only (START=2021, months and weeks), split 2021-2023 | 2024+
Monthly: no rule holds in both halves. SPY/QQQ net >= 0 timing below B&H both halves (QQQ 2021+ 3.8 / 0.33 vs 14.5 / 0.77).
IWM > 0.25%: many-down-gap months bounce only 2024+ (corr -0.50, low tercile +3.8% vs high -1.1% next month, t -4.6;
2021-2023 corr -0.01).
Weekly, long next week only if net gaps >= 0, else cash, no costs (CAGR / Sharpe / DD, 2021-23 | 2024+):
- QQQ > 0.25%: 9.5 / 0.61 / -16.6 vs B&H 8.8 / 0.49 / -35.1 | 21.3 / 1.16 / -16.7 vs 20.3 / 0.98 / -21.3. Both halves
  better, mostly DD; spread t 2.8 | 0.7. Only survivor; lead.
- SPY any gap: 12.4 / 1.05 / -8.8 vs 9.3 / 0.61 | 13.6 / 1.11 vs 17.4 / 1.12: 2021-2023 only.
- IWM / DIA: rule loses both halves. Stocks weekly net sort q4-q0 +0.38 t 2.2 | -0.04 t -0.2: flips.

## 2026-12-18: market diary + regime attribution (`engine/diary.py`, `engine/reports/diary/`)
Descriptive, not a signal. Per Friday week 2020+:
- Market level: QQQ/SPY/IWM, bonds/dollar/oil/gold, VIX and credit changes, FOMC/CPI/payrolls, Big-21 reporters.
- Index drivers: N-PORT weight x return, in QQQ points.
- Sector leaders and laggards vs SPY.
- Biggest QQQ day, with Polygon headlines from the prior close to that day's close.
- Stock level: top 1000 by dollar volume, >= $5. Weekly cross-section OLS on traits known at the prior close (beta, IEF beta, momentum, vol, size, last week's return), plus % of stocks up, % above the 10-week average, top/bottom 5 names.
- Monthly and quarterly roll-ups. `run.report()` now appends each variant's P&L joined to the diary.

Trait slope (% per 1 sd) by SPY week:

| trait | SPY down >2% (n 60) | within 2% (n 241) | up >2% (n 62) |
|---|---|---|---|
| high beta | -1.00 (t -5.6) | +0.04 | +1.61 (t +8.5) |
| high vol | -1.07 (t -4.1) | -0.52 (t -4.2) | +0.47 (t +2.1) |
| bond-like | +0.34 (t +2.3) | -0.07 | -0.28 (t -2.3) |
| last week's winners | +0.20 | -0.04 | -0.79 (t -3.7) |
| momentum, size | about 0 | about 0 | about 0 |

High vol bleeds even in flat weeks. Rallies are led by last week's losers.

Mood flip speed: the high-beta slope changes sign 22-31 times a year, with a median run of 2-3 weeks. Autocorrelation runs from -0.43 (2020) to +0.15 (2025), so stock-level mood does not persist week to week.

Live wheel weekly P&L by regime:
- By VIX: VIX 30+ gives +0.39%/wk with a 54% hit rate (QQQ -1.71); VIX <15 gives +0.69% with 84%.
- By rates: yields up +0.31% vs yields down +0.88%.
- By Fed: hiking gives +0.38% with an 83% hit rate.
- By breadth: narrow (mega caps lead) +0.64% vs broad +0.36%.
- Worst weeks: 2025-04-04 (tariffs, VIX 45) -6.8%; 2020-03-20 -4.9%; 2022-06-17 FOMC -4.6%; 2026-06-26 (NVDA/semis, rotation into XLV) -4.5%.

Shift test (all IVR<=10 days, signal pattern rotated by random offsets to keep clustering, 2000 draws): 21d excess
+0.07% (band -1.20..+0.92, p 0.43); 63d excess -0.57% (band -2.93..+2.10, p 0.66). The +0.5% 63d gap was the
non-overlapping sample's pick of days; using every signal day the sign flips. Noise, closed.


### 2026-12-18 Big option expiries move the market? (`oi_expiry.py`)
Question: when a lot of options are set to expire, does price move more, or in one direction, in the expiry week or the
week after? 37 tickers with cached OCC open interest (SPY/QQQ/IWM, 9 sector/commodity ETFs, 25 large stocks),
2020-2026, 13,036 weekly expiries. OI read at the prior week's last close: share = OI expiring this week / all OI;
near = same within +/-3% of spot; pcr = put/call of the expiring OI. Signal = percentile vs the ticker's prior 52
expiries, high >= 0.8 vs low <= 0.2. Moves: expiry week and the 5 sessions after; |move| in 20d-RV sigmas and signed %.
- Raw: high-share weeks fall into expiry and bounce after. Index pre -0.65% (t -2.3), post +0.60% (t 2.3); stocks pre
  -0.81% (t -6.2), post +0.59% (t 4.6), both halves. |move| changes +/-0.08 sigma only (no "big move" effect).
- That is the monthly calendar: by date, monthly OPEX weeks vs others pre -0.80% (t -2.4), post +0.56% (t 1.9).
  Ranked within monthly / within non-monthly weeks and net of the date's cross-sectional mean, high - low is |t| <= 1.4
  with signs flipping IS/OOS (index monthly pre IS -1.54, OOS +1.86; stocks monthly IS -1.26 t -2.9, OOS +1.61 t +3.1).
  Date-clustered, calendar-controlled share: pre -0.65 t -1.5, post +0.31 t 0.7.
- Unusually large monthly expiries on single stocks: |move| +0.15 sigma in both windows, but expiry week IS only and
  week after OOS only. Put-heavy expiring OI (pcr): no direction, index expiry-week |move| +0.12 sigma t 2.0, OOS t 0.9.
- Verdict: refuted. Expiry size adds nothing beyond the known OPEX-week calendar (2026-12-14: SPY OPEX week -0.24 t -1.0
  2017-26, 2017-19 opposite sign). No standalone trade.


## 2026-12-18 wheel vs holding QQQ, liquidity switch to shares (wheel_netliq_hold.py)
User: "sometimes it's better to hold QQQ". Return splice, switch costs ignored, QQQ price only. 2020-03 to 2026-12-16.
wheel 31.26/1.83/-9.56; QQQ B&H 17.32/0.76/-35.62; QQQ on liquidity-up weeks + wheel else 23.94/1.10/-20.29; wheel up + QQQ else 24.25/1.18/-39.70; QQQ up + cash else 11.77/0.67/-19.62.
Per year QQQ beat the wheel in 2021 (26.8 vs 17.5), 2023 (53.8 vs 27.2), 2024 (24.8 vs 11.5); wheel won 2020, 2022 (+26.6 vs -33.1), 2025, 2026. Switching to shares on up weeks loses 7 CAGR and doubles DD: the liquidity signal does not tell which years QQQ wins. Refuted.

## 2026-12-18 net liquidity: switch to shares on up weeks (wheel_netliq_shares.py)
User: "better to just buy stocks on those weeks / find a way to switch to shares". Up weeks (53% of days) hold shares, wheel otherwise, no margin, 0.10% per switch (13.4/yr).
Diagnostic: mean daily % on up / down days: wheel 0.133 / 0.090, QQQ 0.098 / 0.051. The signal marks weeks when the wheel itself does well; shares do not beat it there.
| book | CAGR / Sharpe / DD | edge | IS | OOS |
|---|---|---|---|---|
| wheel | 31.26 / 1.83 / -9.56 | 0 | 33.20 / 1.91 | 29.55 / 1.76 |
| QQQ up wks, wheel else | 22.28 / 1.04 / -21.64 | -39.5 | 27.57 / 1.18 | 16.44 / 0.87 |
| QLD up wks, wheel else | 29.42 / 0.84 / -37.85 | -32.9 | 40.68 / 1.01 | 17.51 / 0.63 |
| TQQQ up wks, wheel else | 30.96 / 0.76 / -54.79 | -31.4 | 46.98 / 0.94 | 14.76 / 0.52 |
| half QQQ + half wheel up wks | 26.97 / 1.44 / -15.63 | -18.7 | 30.72 / 1.56 | 23.01 / 1.32 |
Refuted: every share switch loses CAGR and Sharpe, OOS worst. Only way to use the signal for CAGR = more puts (2.0/1.0 lever, edge +3.79).

## 2026-12-18 rebound detectors: lag, false signals, forward returns (`rebound_detectors.py`)
Five bottom detectors, 20-session cooldown. lag = sessions after the prior 60d low; missed = % gain from that low; held = no close below that low in 60 sessions; fwd60 vs base60 = all days >= 10% below the 252d high.
NASDAQCOM 1989+ (follow-through day without volume condition):

| detector | n | held % | lag | missed % | fwd60 | base60 | t |
|---|---|---|---|---|---|---|---|
| VIX reversal | 74 | 60.3 | 12 | 9.6 | 6.63 | 3.16 | 2.16 |
| Follow-through day | 136 | 67.4 | 25.5 | 11.0 | 4.61 | 3.16 | 1.20 |
| Off the low 8% | 152 | 77.5 | 42 | 16.8 | 4.38 | 3.16 | 1.04 |

Eras (t vs base): 2000-08 VIX 1.08 / FTD 0.75 / off-low 0.13 (held 42-60%); 2009-19 -1.95 / -2.60 / -1.78; 2020+ 0.71 / 0.44 / -0.25.
QQQ 2017+ with top-500 breadth proxies: breadth thrust n 11 held 63.6 lag 9 missed 9.0 fwd60 2.98 vs 6.44 t -1.00; 90% up day n 24 held 58.3 lag 26.5 fwd60 5.08 t -0.58.
11 bottoms >= 15% since 1990: first signal 1-54 sessions after the low at +3..+19% from it; 0-4 false signals per detector in the 120 sessions before each low.
Verdict: no detector beats simply buying any day >= 10% off the high (only VIX reversal t 2.16 full-sample, carried by 1989-2008, negative 2009-19). Earlier lore table (short lags, few false signals) not supported.

## 2026-12-18 ADR trader rules (`adr_rules.py`)
Pasted guide: ADR targets, 80-100% "exhausted" breakouts, ADR% > 3-4% filter, stops at 0.25-0.5x ADR + risk sizing. Top-200 dollar-volume stocks each January, Polygon 15-min 2017-2026: 1,987 stock-years, 464,469 stock-days, 2.27M breakouts, 271,888 first breakouts. t clustered by day.
1 projection: range >= 0.5/0.75/1.0/1.25/1.5 ADR on 94.7/69.3/40.9/22.5/12.2% of days, median range/ADR 0.91, same each era; high reaches 10:00 low + 1 ADR on 21.8% of days (guide's "realistic upper boundary" = 1 day in 5).
2 exhaustion (breakout held to close, t by range used <0.5 / 0.5-0.8 / 0.8-1.0 / 1.0-1.3 / >1.3): longs -2.95/-6.34/-8.70/-9.26/-9.58, shorts -2.16/-6.05/-7.72/-9.83/-11.08. Stretched breakouts do worse, but all buckets lose and later slots confound (mean slot 6 vs 13); further extension after the breakout 0.22-0.32 ADR, not smaller when stretched. Fading stretched: pooled <= 3.4 bps, below costs.
3 ADR% filter, first new-high breakout to close, book Sharpe <2/2-3/3-4/4-6/>6%: -1.55/-1.79/-1.51/-0.75/-0.66; high ADR% loses less, never positive, every era.
4 stops k x ADR 0.1/0.25/0.5/1.0/none: stopped 79/52/24/5/0%, book Sharpe -1.32/-1.57/-1.42/-1.45/-1.41; 1/ADR% weights -1.02/-1.29/-1.21/-1.28/-1.24 (vol sizing helps ~+0.2 everywhere). Tight stops not worse.
Verdict: rules are descriptive at best; the breakout entry they tune loses before costs in every era. Only robust bits: range rarely exceeds 1 ADR (59% of days it doesn't) and inverse-ADR sizing smooths a book.

## 2026-12-18: Pine "DD Downside - Relative Leadership" on Mag 7, green on daily AND weekly (backend/mag7_dd_relative.py)
Score 0.7*DD(stock/QQQ) + 0.3*DD(QQQ/SPY), user defaults (5/14/30/0.05). Long a name while green, else cash 0%; MOC close->close,
no costs, equal-weight 7 sleeves, 2015-11 to now. Weekly = live weekly bar at each daily close; wk-done = last completed week.
CAGR / Sharpe / MaxDD (all | 2021+):
- B&H          34.7 / 1.18 / -49.4 | 23.2 / 0.85 / -49.4
- daily        19.9 / 1.09 / -42.0 | 16.7 / 0.95
- weekly       17.5 / 0.95 / -33.5 | 14.9 / 0.90
- daily+weekly 15.4 / 0.99 / -27.9 | 14.1 / 0.98   (48% of days long)
- daily+wk-done 15.4 / 1.08 / -23.2 | 14.1 / 1.10  (42% long)
Verdict: no edge. Full period loses CAGR and Sharpe to B&H; filter just halves exposure (0.5x B&H at 42-48% time
would be ~17-19% CAGR, DD ~-25%). 2021+ Sharpe edge +0.13..+0.25 comes from 2022 cash; NVDA only name near B&H.


## 2026-12-18: calendar windows + prior 1d/5d/20d down vs up (calendar_windows.py)
^GSPC 1950+, ^IXIC 1971+, ^RUT 1987+ (price only). Excess = window return minus all-days forward return of the same
horizon (and same prior-move bucket when split). Eras 1950-92 | 1993-08 | 2009+ (SPX excess).
- Santa (last 5 Dec + 2 Jan): +1.25%, win 76%, excess +1.00 t 3.8; eras +1.40 / +0.96 / +0.01. Dead since 2009 (NDQ -0.35, RUT -0.18).
  Prior 5d down +1.78% vs up +0.90%; 1993+ down t 1.6 (n13), up t 0.1.
- Turn of month: excess +0.30 t 4.7; eras +0.44 / +0.19 / +0.06. Book 19% exposure Sharpe 0.79 vs B&H 0.58 (whole history, 2009+ gone). Prior move irrelevant.
- Halloween Nov-Apr: excess +2.41 t 2.1; eras +3.11 / +2.05 / +1.04; NDQ 2009+ -0.07. Prior 1d down +10.7% vs up +3.8% (n small).
- July 1: +0.28% win 73% excess t 3.1, all eras +0.16/+0.35/+0.36; one day/yr, worth +0.3%/yr. Prior move irrelevant.
- January small caps RUT-SPX first 15 sessions: excess +0.45 t 0.9; 1993-08 -0.10. No effect since 1993; slightly better after a down December week (t 1.2).
- Extra: pre-holiday t 5.1 but 2009+ +0.06; Thanksgiving Wed+Fri +0.62% win 84%, 2009+ -0.06; quarter day 1 t 1.9 SPX only;
  last day of year, OPEX week, Dec witching week nothing; week after Mar/Jun/Sep/Dec witching -0.26 t -2.2, after a 20d up
  move -0.25% t -3.5 (1993+ t -3.1), short-side lead only; pre-election year +17% vs +9% n19; January barometer up +12.2% vs down +3.3% t 2.2, 2009+ t 0.6.
Verdict: the quoted odds are true on 1950+ data, but most of the edge is pre-1993 and gone after 2009 (Santa, TOM,
Thanksgiving, pre-holiday). Down-before vs up-before splits change no conclusion except post-witching week after a 20d rally.

## 2026-12-18: calendar windows 2021+ (LATE=2021 calendar_windows.py), SPX excess vs same-horizon base
Santa -0.19 t -0.4 (n5; NDQ -1.20 t -2.8); TOM +0.03 t 0.2 (n71); Halloween -2.16 t -0.4 (NDQ -4.01); July 1 +0.22 t 1.2 (n6);
Jan small caps RUT-SPX +0.76 t 0.4; pre-holiday +0.14 t 1.6 (RUT +0.23 t 2.1); Thanksgiving +0.19 t 0.4; quarter day 1 +0.27 t 1.8;
OPEX week -0.43 t -1.5; post-witching week +0.25 t 0.5, after 20d up +0.35 (n15): the 1993+ short lead reverses, dead.
January barometer 2021+ n5, t 0.9. Prior 1d/5d/20d splits since 2021 have n 1-4 for yearly windows: untestable.
Verdict: no calendar window has an edge since 2021; pre-holiday and quarter day 1 positive but t < 2.


## 2026-12-18 QQQ weekly gap-count rule: follow-up (gap_week_qqq.py, gap_who.py)
Rule: long QQQ next week if this week's net gap count (|gap| > 0.25%, up - down) >= 0, else cash. CAGR / Sharpe / DD, no costs unless said.
- Robustness: no stable threshold. 2021+ by |gap| cut 0 / 0.10 / 0.25 / 0.50 / 1.00%: Sharpe 0.91 / 1.06 / 0.89 / 0.81 / 1.21 vs B&H 0.73, but 0.25% loses half its edge with net cut -1 (0.71). Long history: 1999-2008 -2.3 / 0.04 vs B&H -4.7 / 0.00, 2009-2019 14.7 / 1.03 vs 20.3 / 1.16 (loses).
- It is the overnight drift, not the count: corr(net, week overnight sum) 0.78; overnight-sum >= 0 rule 2021+ 17.2 / 1.05 / -18.9. Joint OLS next week: net t 0.4 (21-23) / 0.0 (24+) once week return and overnight sum are in; last week's return reverses (t -2.1 / -2.0).
- Placebo 2021+ (circular shift, 2000 draws): p(Sharpe) 0.13, p(CAGR) 0.15, p(DD) 0.01. In market 70%: DD control only.
- Costs, 18 switches/yr: 5 bp 14.1 / 0.84 / -17.1, 10 bp 13.1 / 0.79 / -17.7 vs B&H 14.3 / 0.73 / -35.1.
- Other ETFs 2021-23 | 24+: SPY 10.8/0.85 vs 9.3/0.61 | 10.7/0.80 vs 17.3/1.11; IWM, DIA lose; XLK 19.3/1.08 vs 13.2/0.66 | 16.7/0.80 vs 23.1/0.92; SMH 22.1/0.94 vs 15.8/0.63 | 54.6/1.66 vs 42.2/1.14 (tech only).
- Who made the gap (Polygon bars, N-PORT point-in-time weights of the 21 big names, 1,008 QQQ gap days 2021+): 9% single-stock (one name > half the gap), 24% mega (21-name avg gap > 2x rest), 78% macro (SPY gapped too). Joint OLS next week per 1 sd: single +0.26 (t 1.1) | +0.38 (t 1.6), all 2021+ t 2.0; multi +0.36 | -0.26; mega +0.36 | +0.18; broad +0.30 | -0.24; macro +0.38 | -0.15. Mega-cap/single-stock gaps follow through in both halves; broad/macro gaps flip in 2024+. As rules: mega-only 15.5 / 0.84 / -29.5, single-only in market 92% (13.2 / 0.71 = B&H), no rule beats the plain count (14.6 / 0.86 / -17.2 on Polygon bars).
Verdict: no edge beyond overnight drift; DD-control lead on tech ETFs only, Sharpe p 0.13. Single-stock gap follow-through t 2.0 is a weak lead (likely earnings drift in mega caps).


## 2026-12-18 QQQ +1% day streaks (engine/experiments/qqq_up_streak.py)
After exactly N straight closes > +1%, next day > +1% / next day up / mean next (base P(>1%) 21%):
- QQQ 1999+: N=1 20.9% / 53.6% / -0.02% (n 1163); N=2 20.2% / 50.6% / -0.10% (243); N=3 27.1% / 54.2% / +0.15% (48);
  N=4 7.7% / 23.1% / -1.51% (13); N=5 n 1.
- NDX 1985+: N=2 25.1% / 55.9% (363); N=3 22.2% / 48.9% (90); N=4 20.0% / 35.0% / -0.83% (20).
- 2010+: N=2 22.9% / 60.0% / +0.27% (105); N=3 13.0% / 43.5% (23).
No momentum: odds of another +1% day stay ~ the 21% base rate; streaks of 4+ too rare (n 13-20) to trade.
- 2021+ (QQQ, base ~22%): N=1 19.2% / 55.8% / +0.03% (n 265); N=2 25.5% / 56.9% / +0.22% (51); N=3 16.7% / 50.0% / -0.20% (12);
  N=4 n 2. Same picture: no momentum, small n.
- Next day split into gap (open / prev close) and open-to-close: after 2 days gap -0.04% / intraday -0.06% (1999+),
  -0.03% / +0.25% (2021+, n 51); after 3, 2021+ gap up only 25% (n 12). Base gap +0.04..+0.06%, intraday ~0. All noise.
- Following days (event = day streak reaches N), cum 5 / 10 / 20d vs all days +0.25 / +0.50 / +1.00% (1999+):
  N=2 -0.34 / -0.23 / -0.20% (n 241); N=3 +1.06 / +0.65 / +1.86% (47). 2021+: N=2 -0.07 / +0.43 / +0.45% (49) vs +0.30 / +0.60 / +1.18%.
- Big 3-day gain (first day per burst), fwd 5 / 20 / 60d vs all +0.27 / +1.04 / +3.09% (1999+): 4-6% -0.21 / +0.78 / +2.92 (146);
  6-8% -0.47 / -0.26 / +0.82 (71); >8% +0.55 / -0.04 / -0.81 (36). Big bursts lag, likely bear-market rallies (high-vol regimes, unchecked),
  not a reversal you can short: 5d means < 1%, 20d up still ~50%. 2021+ n 11 / 3. No trade.

## 2026-12-18 Overbought reversal, 6 definitions x QQQ/SPY/IWM/DIA (engine/experiments/overbought_reversal.py)
Signals: 3d gain >6%, 3d z (vs 20d vol) >2.5 / >3, RSI2>97, RSI14>75, close >6% above 20d MA, 7 of 8 up days, 3 straight >1%.
Excess fwd 5/20/60d vs all days of the era, eras 1993-08 / 09-20 / 21+, split by 200d MA; step-aside rule (cash 5 or 20 days).
- 5d excess mostly -0.1..-0.5%, |t| < 2 everywhere; 20d/60d ~0 or positive. Signs flip between eras for nearly every row.
- Only consistent-looking row: QQQ RSI14>75 60d -4.1% (t -3.6) 2009-20 and -3.9% (t -3.8) 2021+, but +9.9% 1999-08,
  n 40 / 16, overlapping 60d windows inflate t. SPY RSI14>75 2021+ 5d -0.83% t -2.6 n 14. Watch only.
- 200d split: below-200 bursts do better (bear-rally guess not supported: they bounce, not lag).
- Step-aside never beats B&H on Sharpe 2021+ on any ETF (QQQ best z>2.5 H5 0.77 vs 0.70, out 2%, ~6 events);
  QQQ 20dMA+6% full-period 0.52 vs 0.44 = dot-com only, 2021+ 0.60 vs 0.70. Refuted: strong runs are not reversals.
- QQQ RSI14>75 raw fwd (first per 5d): 60d mean +6.2% (1999-08, n 11), +2.6% down 30% (2009-20, n 27) vs all +5.4% down 20%,
  -0.1% down 50% (2021+, n 12) vs +3.8% down 31%. Not a reversal, just flat-ish: QQQ was still up or flat. Watch item closed.
- April 2026 analog (V rally): QQQ low 557 on 2026-03-30 (-11.7% off high), new high 2026-04-15 after 12 sessions, RSI14 74.5, +8.5% over 20dMA. What came after: +12.1% at 20d, +11.8% at 60d, +19.4% at 120d, so no reversal. Analog rule: >=13% off the 14-session low, that low >=10% below the 1y high, back within 3% of the 1y high, one per 60 sessions. ^NDX 1985+: n 10, mean +5.0/+9.4/+16.3/+35.5% at 20/60/120/250d vs all days +1.3/+3.9/+8.0/+17.4; 30/30/20/10% ended lower vs base 37/31/26/18%. QQQ 1999+: n 3, with 2000-03-08 (-56% at 250d) as the one disaster. n too small to trade. Fast V recoveries to new highs tended to keep going.

## 2026-12-19 Double calendar D: keep the longs / calendars as the whole account (`experiments/dcal_keep.py`, `reports/dcal_keep.txt`)
0.15-delta 7d shorts vs ~30d longs, weekly booking, fills mid (0) / 25% to far side, $0.65/leg.
Running-year chain cache reused via `experiments/_run_cached.py` (Theta auth failed today).
- Per week on first debit: weekly reopen +3.41% (t 2.60) / +1.70% at 25% fill; keep longs, same strike +2.44% (t 2.08) / +0.82%;
  diagonal (fresh 0.15 short) -4.49% / -5.60%, worst week -474%; 45d longs ~0 or negative; roll at 10d +1.21% / -0.48%.
- On the stack (wheel + A + D' + H, 1%/wk): weekly 34.37/2.05/-8.37 edge +6.90; same 34.27/2.02/-8.85 edge +5.34;
  diag 32.00/1.76/-15.89; L45 33.64/1.95; roll10 33.96/1.99. At 25% fill all ~0.05 Sharpe lower. Weekly reopen stays best.
- Calendars alone, rest in T-bills (wheel 31.22/1.83/-9.56): weekly mid f 1% 4.64/2.72/-1.21, 5% 11.30/1.32/-10.50,
  10% 19.50/1.15/-21.79, 20% 35.07/1.06/-41.34; at 25% fill 20% = 14.60/0.58/-47.78. Same-strike keep 20% 24.55/0.87/-51.69.
  Sharpe at 1-2% is T-bill-flattered (raw, not excess). Scaling up: Sharpe falls fast, DD -41% for wheel-level CAGR, fill-dependent.
Verdict: keep-long refuted (weekly reopen better); calendars as whole account refuted (wheel 1.83 Sharpe at -9.6% DD dominates).
- First new all-time high after a >=10% drawdown (event = first close above the old ATH). ^NDX 1985+ n 34: +2.0/+5.5/+12.1/+26.9% at 20/60/120/250d vs all days +1.3/+3.9/+8.0/+17.4; ended lower 41/21/21/16% vs 37/31/26/18%. Fast recoveries (<=40d from low to ATH, n 18) +6.8% at 60d and +36.1% at 250d; 2009+ n 14 +4.2% at 60d. ^GSPC 1950+ n 26 = all days (+1.8% vs +2.2% at 60d); the 4 fast S&P cases are weak at 20-60d (too few). SPY n 12 = all days. No reversal: a new ATH after a crash is a normal-to-good day to own the index. The 2026 events: April (-12%, 11d) +12% at 60d; the later one (-11%, 38d) -15% at 60d, the miss.

## 0DTE break-even iron condor (Theta Profits Fj41ojAdwJ8, MEIC-style), 2026-12-18: depends on stop fills

SPXW 5-min NBBO 2021-2026, 1,351 days, condor at 09:45 and hourly 10:15-15:15, shorts 0.12 delta, 30-point wings, stop
on each short = short fill + whole condor credit, $0.65/leg, book sized so all double stops in a day <= 2% of account.
`engine/experiments/zerodte_breakeven_ic.py`. 8,435 condors, credit 2.36, one side stopped 50%, both 1.8%.
- Stop filled at next 5-min ask (realistic gap): -0.04 pts/trade t -1.4, book CAGR -3.1% Sharpe -0.05 DD -38.8%,
  IS +2.5%/0.25, OOS -8.5%/-0.31. Only 14:15/15:15 entries positive (t ~1.1).
- Stop filled exactly at stop price (no slippage): +0.58 pts/trade t 22.6, CAGR 190% Sharpe 7.19 DD -6.4%.
- The whole edge is stop slippage: about 0.6 pts per condor. Real stop-market fills on SPXW 0DTE land between the two;
  5-min marks overstate the gap, exact fills are impossible. Not tradable on this evidence; needs 1-min or tick quotes.
## Flyagonal (Steve Guns, Theta Profits y_7vCLAcc9c), 2026-12-18: no edge

Call broken-wing butterfly above spot (1.0016 / 2x 1.0094 / 1.0189, 8-10 DTE) + put diagonal (short 0.97 front, long
0.97-DIAG at ~2x DTE). Take +10% of capital, out at 4 DTE, rolls not modelled. SPY/QQQ/IWM EOD chains 2020-2026 (no SPXW
EOD), entry every 5 sessions, `engine/experiments/flyagonal.py`. Per-trade return on capital, Sharpe x sqrt(52):
- bid/ask: SPY -4.3%/trade Sharpe -2.28, QQQ -10.8% -3.54, IWM -9.3% -3.98.
- mid: SPY -2.0% win 55% Sharpe -1.21 (IS -1.09 / OOS -1.43), QQQ -5.6% -2.32, IWM -3.7% -1.81.
- calendar (DIAG=0, mid): SPY -1.23, QQQ -2.63, IWM -2.02. No take (mid): SPY -1.32, same picture.
- Both legs lose (SPY mid: BWB -1.6% of capital, diagonal -0.5%). Take hits only 7-14% of trades.
- His window Jun-Sep 2025: n 15, +0.62%/trade, win 73%, Sharpe 0.74. His 58/60 winners = calm-period sample.
Refuted; discretionary rolls are the only untested part.

## Dumb Money Live "What the Hell Do We Buy Now?" (youtube WbqaKKLNlaI), 2026-12-19
`engine/experiments/dumb_money_dips.py`. Discussion stream, no rules; their thesis is long AMZN (hindsight, untested), dealer
gamma (refuted earlier, GEX). Two mechanical proxies, excess vs the ticker's all-days mean, t on monthly means (events cluster):
- Death cross contrarian (50d under 200d), ^GSPC/^IXIC/^RUT/SPY/QQQ: 2009+ 40d +4.2% t 3.30 (22 months) but pre-2009
  -1.2% t -1.26, 3/10d nothing. Chips + BTC: 40d +0.1% / -3.1%, 10d negative. Era flip, no edge.
- Chips + BTC first close >=50% under 252d high: pre-2009 3d +1.8% t 2.8, 40d +6.2% vs Nasdaq t 2.8; 2009+ vs Nasdaq
  3d -0.7, 10d -0.5, 40d +1.8% t 0.80. Dot-com era only. Refuted.
## 2026-12-18 Geopolitical themes (war, Russia/Ukraine, Israel/Iran) — engine/themes.py
Data: Caldara-Iacoviello GPR daily 1985+ (acts / threats split, 11 labelled events) + monthly country indices (no Iran series);
yfinance ^GSPC/^IXIC 1985+, CL=F/GC=F 2000+. Descriptive: GPR counts war articles, it is news flow, not a forecast.
- GPR spikes (log z > 2.5 vs trailing 250d, n 40), excess vs all days: S&P day 1 +0.23 (t 1.3), Nasdaq +0.30 (t 1.5),
  oil -0.76 (t -1.6), gold -0.31 (t -1.5). No selloff after war news; mild bounce.
- Acts spikes (war actually starts): gold day 1 -0.83 (t -2.5, n 19), Nasdaq 2009+ +0.54 (t 2.0, n 8). Threats: all |t| < 2.
- Labelled events (n 11): S&P day 1 -0.06, oil +1.02, gold +0.46, all t < 2.
- GPR 30d mean in trailing 5y top decile: oil next 20d -2.72% vs +1.30% (non-overlapping t -3.0); 60d t -0.8. Equities nothing.
- Country spike months, next-month excess: Russia (n 9) S&P -2.87, Nasdaq -3.17, oil -5.97; Ukraine (n 2) Nasdaq -6.58;
  Israel (n 8) S&P +2.06, Nasdaq +3.64, oil -3.86; China S&P +0.95; Taiwan no spikes. n too small for a rule.
- Diary: weekly GPR z + labelled event in each week's context line, "geopolitics" regime in attribute(). Live wheel 2020+:
  normal weeks +0.46%/wk (n 289), war-news high +1.05 (n 40), spike +0.76 (n 25): wheel earns more in war-news weeks (VRP).
Verdict: no tradable war signal; buy-the-war-news-dip, not sell. Polygon news too thin for other themes (tariffs, AI, banks).
- Swing horizon (5-60d) follow-up 2026-12-18: all spikes S&P/Nasdaq 5/20/60d |t| < 1. Threat spikes S&P 60d -4.29 (t -2.2, n 25)
  but driven by 1987-09, 1990-08, 2001, 2008-12; 2009+ n 8 t -1.0 and 2026-03 +11.0. Acts spikes: gold 20d -2.16 (t -2.0).
  Labelled events 20d S&P +1.25, Nasdaq +3.08 (t < 1.5). High-GPR oil 20d by era: 2000-08 t -1.5, 2009-19 -2.1, 2020+ -1.5;
  as a daily short-oil trade (signal lagged 1 day): CL=F Sharpe 0.44 / 0.05 / 0.00, USO 2009+ -0.96 / -0.22. Refuted:
  the non-overlapping t -3.0 was sampling luck. No swing trade from war news.
- Tariffs / inflation fear / QE, same spike study (engine/themes.py), 2026-12-18:
  - Tariffs: Caldara TPU daily 2015+ (xlsx parsed with stdlib), z > 2 spikes n 7 (2018-03, 2019-05, 2025-02, 2025-04...):
    S&P 20d +0.22, 60d +1.45 (t < 0.5): the tariff dip recovers, but no edge vs any day. Oil 20d -5.70 (t -2.2), gold 60d
    +5.82 (t 2.4, n 6). Tiny n.
  - Inflation fear: TIP/IEF 20d jump z > 2 (FRED blocked: 403 host, timeout container), n 27 2007+. CPI rising at the time
    (n 12): S&P 20d +0.84 t 0.7; not rising (n 15): -1.55 t -1.2. No edge. CPI-rising regime 1985+ (YoY above 3m ago,
    release-lagged): S&P fwd 20d +0.58 vs +1.04, 60d +1.99 vs +2.86, Nasdaq 60d +2.67 vs +3.72 (overlapping, no t):
    weaker but still positive; not a short.
  - QE start/expansion announcements (n 8, 2008-2020): S&P 20d +6.57 (t 2.1), Nasdaq 60d +13.74 (t 2.0); 3 of 8 at crash
    lows (2008-11, 2009-03, 2020-03). Taper/QT (n 8): S&P 60d -3.21 (t -1.7). Direction matches theory; n 8 each, rare
    events, buy-on-QE-announcement is a rule of thumb, not a backtest.
- Tariff dip anatomy (S&P vs the 20-session high before each TPU spike), 2026-12-18: 2017-01 -0.6% (11d peak-to-peak),
  2018-03 -7.1% low 19 sessions after the spike, back 49 later (73d); 2019-05 -6.8%, 13 + 13 (36d); 2025-02 -18.6%, 45 + 54
  (106d); 2025-04 -13.7%, low 2 sessions after, back 23 later (33d); 2026-11 -11.8% so far, low 30 sessions after, not
  recovered. Typical: bottom 2-6 weeks after the headline spike, back to the old high 1-2.5 months after the bottom.
- Themes rerun at the user's 3 horizons (3 / 10 / 40 sessions = short term / 1-2 weeks / 1-2 months), S&P excess vs all days:
  war-news spikes +0.22 / +0.04 / -0.26 (all |t|<1); tariff spikes +0.04 / -0.32 / +1.50 (|t|<0.5, n 7); inflation fear with
  CPI rising -> +0.06 / +1.12 / +0.90, not rising -0.11 / -0.53 / -1.02 (|t|<1.4); CPI-rising regime +0.08/+0.26/+1.22 vs
  +0.17/+0.55/+1.99; QE starts +2.40 / +3.92 / +7.41 (t 1.0/1.6/1.8, n 8); taper/QT -0.89 / -0.83 / -2.05 (|t|<=1.1).
  Nothing clears t 2 at any swing horizon; QE is the only consistent sign. From now on every test reports all 3 horizons.
- Dip measure added to every theme table (themes.dip), 2026-12-18. Averages hid the path; now worst close within 3/10/40
  sessions, vs the close before the event and vs the 20-session high before it, events vs all days (S&P):
  war threats from 20d high -4.1/-5.5/-9.3 vs -2.7/-3.7/-5.7, <=-5% hit 36/36/56% vs 17/25/41%; after the event -0.9/-2.4/-6.4
  vs -0.6/-1.6/-3.7. Tariff from high -3.8/-4.7/-5.9, after -1.0/-1.7/-4.0 (14% fall another 5% within 3 days vs 2%).
  QE from high -9.8/-11.0/-11.9 (QE comes at the low). Taper/QT dips smaller than normal. Dips are deeper than usual, but
  most of the fall is before/at the news; the 40d end return is still average, so the dip recovers within ~2 months.
- Theme probability table (themes.probs, engine/reports/themes_probs.html; S&P/Nasdaq/oil/gold), 2026-12-18. From the close
  before the event, 3/10/40 sessions, S&P: base rate up 57/60/67%, dip 5%+ 1.5/7.8/24.5%. War threats: up 54/42/58, dip 5%+
  7.7/23.1/46.2, dip 10%+ in 40d 30.8% vs 8.2%. Tariff (n 7): up 71/43/67, dip 5%+ 14/14/33. Inflation fear CPI rising (n 12):
  up 67/75/67, dip 5%+ 0/0/25; not rising (n 15): dip 5%+ 7/20/53. QE (n 8): up 87.5% all horizons. QT split out from taper
  (TAPER 5 / QT start 3 / QT end 3 events): n too small to say anything. Fix: dip()/probs() now per-asset dropna (union
  calendar NaN on holidays had dropped e.g. the 2017-01-17 tariff event).
- Context inside context (themes.layered, in themes_probs.html), 2026-12-18. Inner events split by outer layer at the close
  before (S&P under its 200d; 10y +0.75 pts in 126 sessions). S&P up % / dip 5%+ % at 3/10/40 sessions:
  base under 200d 55/58/61, 5/18/42 vs above 58/61/69, 1/5/19. War threats in a downtrend (n 14) up 43/29/50, dip 10%+ 36%
  in 40d vs uptrend (n 12) 67/58/67. Oil relief (15% off 60d high) while rates rising (n 11): up 82% at 10d but 46% at 40d
  (the 2022 bear-rally shape); in uptrend 58/69/66. Yield relief (10y -0.4 in 20d) in uptrend (n 61) up 62/69/77, dip 5%+
  0/5/13; in downtrend 44/59/68, 9/21/44; while rates rising (n 9) 44/78/89. Outer trend changes the inner event odds more
  than the inner event itself; small n in most cells.

## 2026-12-18 Regime models on the theme layers (engine/regimes.py), S&P P(dip 5%+) at 3/10/40 sessions
1. Markov switching (fit 1985-2004, filtered 2005+): high-vol state dip40 40.5% vs calm 21.5%; S&P under 200d 45.0% vs 20.9%,
   both 47.3%. Spells median 5 sessions. No better than the 200d.
2. Partial pooling (beta-binomial, prior strength 169/148/42 pseudo-events): most cells shrink to the base rate. Survivors at
   40: war threats rates-not-rising 47.8 raw -> 32.3 pooled vs 23.8 base; inflation fear CPI not rising +7..+8; oil relief +3..+7.
3. Logit + interactions (HAC t, halves): below200 t 5.7-7.6 stable; shock10 dip40 +1.00 t 4.4 stable; shock10:below200 -1.10
   t -3.1 stable (shocks matter in uptrends); rates_up and its interactions flip halves.
4. Survival, 148 event dips 3%+: median 40-50 sessions back to the pre-event close; layers log-rank p 0.28/0.99/0.46; Cox shock
   HR 0.73 p 0.07, depth slows recovery p<0.001. Open (censored): 2026-09-28 -10%, 2026-10-30 -9%, 2026-11-03 -9%.
5. Walk-forward 2005+ AUC 3/10/40: vol20 alone 0.84/0.73/0.61; tree d3 0.79/0.71/0.61; 2 layers 0.74/0.62/0.56; boosting
   0.76/0.67/0.55 with Brier skill <= 0 (overfit). Verdict: the layers are mostly realized vol; only shock-in-uptrend adds.

## 2026-12-18 Nasdaq relief rallies: can we tell which ones hold? (engine/experiments/relief_rally.py)
Event: Nasdaq +5% in 3 sessions starting >= 10% below its 252d high, cooldown 20; 1985+, n 65 with 40 sessions.
Up 3/10/40: 51/54/57% vs all days 57/60/65; retest of the pre-rally 20d low within 40: 48%.
Splits up40: VIX >= 30 71% vs < 30 46%; depth -10..-20% 68% vs <= -20% 52%; rally >= 8% 29% (n 7); under 200d & 10y +0.75
in 6m 1/6 up, 5/6 retest (2002 + five 2022 rallies). Logit up10/up40/retest: no |t| > 2.3 in both halves, signs flip.
Today 2026-12-18: +7.7%, depth -16.3%, under 200d, 10y +0.5 in 6m (below the 0.75 cut), VIX 17.4. Dec 1 rally failed
(-6.8% at 10); Apr 2 2026 held (+23.8% at 40). Verdict: not predictable beyond a coin flip; only the rates-rising bear
shape (n 6) leans to failure, and today is borderline on it.
Era split (relief rallies held at 40 sessions): 1985-2008 50% (n 36), 2009-2019 69% (n 16), 2020+ 62% (n 13). 2020+: the six
2022 Fed-hiking rallies held 2/6 with 5/6 retests; the other seven (COVID, 2021, 2023, 2025 tariffs, Apr 2026) held 6/7 with 1/7
retest. Fed-driven vs shock-driven, n tiny.

## 2026-12-19 No upper wick candles: does the move continue? (engine/experiments/no_top_wick.py)
Polygon 15-min bars 2017-2026, top-200 dollar-volume stocks + SPY/QQQ/IWM. Upper wick = (high-close)/range. Pooled mean,
day-clustered t; excess vs same-slot mean, stocks also minus SPY over the same bars. (First pass averaged day means: a
weighting artefact that showed a -4..-13 bp fade; corrected.)
- Daily candle while it forms (user's question): stock up on the day and at the day's high so far (wick 0, n 103k): to the
  close -1.2 bp t -1.2, minus SPY -1.6 t -3.5; wick <= 10% (n 1.4M) +0.05 bp / -0.8 vs SPY. No time-of-day or size-of-move
  bucket over +-2 bp. SPY/QQQ/IWM at the high so far: +1.3..+1.7 bp t <= 1.4. Down-day at the low: same, nothing.
- 15-min bars closing at their high: to close minus SPY -1.7 bp t -4.6; next bar -1.5 bp. "Next bar breaks the high" 85-96%
  vs 29% long wick is mechanical.
- Completed daily candle closing near the high: stocks 3d -38 bp t -3.2 vs long wick -12, 40d all big-range days -110..-160;
  ETFs |t| < 1.5 (n 15 exact).
Verdict: no continuation; a close at the high says nothing about the rest of the day or the next 3/10/40 days. Refuted.
## 2026-12-19 Elections and price-spike global events (engine/themes.py)
S&P, entry = close before event (price triggers: the trigger close, via shift(1); oil/yield relief now also shifted, no look-ahead).
Base: P up 57/60/67, P dip 5%+ 1.5/7.8/24.5 at 3/10/40 sessions.
| event | n | P up 3/10/40 | P dip 5% 3/10/40 | median 40d % |
|---|---|---|---|---|
| US presidential (Wed after) | 10 | 50/50/80 | 10/30/30 | +3.3 |
| US midterm | 11 | 55/45/70 | 0/0/10 | +2.0 |
| foreign vote shock | 6 | 67/100/67 | 17/17/50 | +3.1 |
| yield spike 10y +0.5/20d | 57 | 49/65/70 | 4/9/25 | +1.8 |
| oil spike +25%/20d | 16 | 50/63/69 | 0/0/19 | +2.4 |
| dollar spike DXY +4%/20d | 62 | 47/53/68 | 0/10/31 | +2.1 |
| yen carry unwind USDJPY -4%/10d, VIX 25+ | 19 | 58/53/68 | 11/21/32 | +4.5 |
| credit spike HYG/IEF -5%/20d (2007+) | 32 | 63/66/69 | 6/28/38 | +5.6 |
| vol shock VIX +50%/1d | 11 | 64/64/70 | 0/9/20 | +4.4 |
Verdict: no event moves 40d P up off base (67) beyond small-n noise; spikes mostly raise near-term dip odds (credit, yen, dollar) and
end higher at 40d (rebound after damage). Elections: n 10-11, nothing. No trade rule.

## 2026-12-19 Elections by winner (engine/experiments/election_winner.py, ^GSPC 1928+, from election-day close)
Base all days: P up 55/58/62, median +0.2/+0.5/+1.7% at 3/10/40.
| group | n | P up 3/10/40 | median % 3/10/40 |
|---|---|---|---|
| R wins | 12 | 58/67/67 | +0.4/+2.6/+4.0 |
| D wins | 13 | 62/38/54 | +0.2/-1.0/+2.7 |
| party change | 12 | 67/58/67 | +0.8/+1.7/+3.7 |
| R takes over | 6 | 83/83/67 | +0.8/+2.9/+4.2 |
| D takes over | 6 | 50/33/67 | +0.4/-0.6/+3.7 |
| 1985+ R / D | 5/5 | 60/60/80 vs 40/40/80 | |
| midterm all (1946-2022) | 20 | 65/50/80 | +1.0/+0.1/+2.2 |
| pres party loses a chamber | 9 | 56/44/78 | +0.9/-1.3/+1.7 |
Verdict: R win = better first 10 sessions, D win = weaker 10 sessions, both up by 40. Fisher p 0.24 (R vs D up10), 0.24 (takeovers):
not significant, n 6-13, D bad cases are 2008 crisis and 1932 Depression. By 40 sessions winner doesn't matter. Midterms: 80% up
at 40 (base 62), known midterm-year rally, matters more than who wins. No trade rule.

## 2026-12-19 Layer timing, standalone (engine/experiments/layer_timing.py), 1995+, cash 0
B&H Sharpe S&P 0.56 (9.1% CAGR, DD -57), Nasdaq 0.57 (11.6%, DD -78).
A) Walk-forward logistic on all layers (trend, rates, vol, GPR, oil, shock/relief, 6 spike flags), exposure 0/1/1.5 by tercile:
   Sharpe h3 0.45, h10 0.54, h40 0.32-0.35 on both indices, all below B&H and matched constant; DD worse (-58..-87).
   Era: never beats matched except 2020+ h40 (0.75/0.82 vs 0.68/0.71), 1995-2008 worst. Refuted.
B) Shock-buy (credit/yen/vol/dollar spike, hold 3/10/40, else cash): standalone Nasdaq Sharpe 0.03-0.44 vs 0.57; placebo p 0.13-0.68
   (none < 0.1). Overlay 1 + 0.5 in window: Sharpe 0.53-0.58 vs 0.56-0.57, tie. Refuted.
Verdict: theme layers can't time S&P/Nasdaq; matches regimes.py (vol predicts dips, not direction).

### 2026-12-19 follow-up: exact next day after a daily close at/near the high
`engine/experiments/no_top_wick_nextday.py`. Polygon daily bars, 2,632 tickers 2017-2026 (close >= $5, 20d $vol >= $20M), green days
by upper wick bucket; next-day close-to-close minus the ticker's mean day (vs own), minus SPY next day, gap, open-to-close, P(up),
P(next high > high). Pooled mean, t clustered by date.

| group | wick | n | next cc bp | vs own (t) | vs SPY (t) | gap / o-c bp | P up | P hh |
|---|---|---|---|---|---|---|---|---|
| stocks | 0 exact | 37k | -7.6 | -7.9 (-2.0) | -10.2 (-5.1) | -8.6 / +0.6 | 0.46 | 0.75 |
| stocks | 0-10% | 311k | -1.2 | -5.5 (-1.2) | -1.8 (-1.0) | -0.5 / -0.6 | 0.51 | 0.80 |
| stocks | 50%+ | 205k | +4.5 | +2.5 (0.8) | -1.2 (-0.8) | +10.5 / -5.8 | 0.51 | 0.43 |
| stocks | all days | 2.76M | +3.0 | 0 | -2.1 | +4.1 / -1.0 | 0.51 | 0.50 |
| SPY/QQQ/IWM/DIA | 0 exact | 111 | +0.8 | -4.6 (-0.6) | +4.5 (1.5) | -5.5 / +6.4 | 0.53 | 0.80 |
| SPY/QQQ/IWM/DIA | 0-10% | 1,514 | +0.8 | -4.6 (-0.9) | -0.9 (-0.7) | +0.2 / +0.6 | 0.56 | 0.81 |
| SPY/QQQ/IWM/DIA | all days | 9,966 | +5.3 | 0 | 0 | +4.6 / +0.6 | 0.55 | 0.54 |

Big-range green days (range >= 60d median) same sign: stocks 0-10% -8.6 (t -1.4), ETFs -9.2 (t -1.1). Eras mixed (stocks 0-10%:
-11.5 / -2.7 / -1.9). Verdict: no next-day continuation; if anything a few bp fade, only the exact-0 stock bucket vs SPY is
significant (-10 bp, mostly a lower open). P(next high > today's high) 75-81% is mechanical (close sits at the high). The
forming-candle ETF +1.7 bp (t 1.4) from the same-day test is noise, not an edge.
## 2026-12-19 RSI14 / SMA14 cross reversals + layers (engine/experiments/rsi_ma_reversal.py), S&P + Nasdaq 1985+
Odds (entry = cross close), S&P P up 3/10/40: base 57/60/67; cross up 57/59/64; cross up in dip (>=5% under 60d high) 58/59/66
(dip 5% odds 6/19/41 vs 2/8/25: more swing, not more up); in dip & over 200d 63/72/81 (n 43, indep 28 at 40d);
Nasdaq same shape: cross up 61/61/65 vs base 57/60/65, in dip & over 200d 68/70/71 (n 114). Cross down = base (no top signal).
Standalone long, cash 0, Sharpe 1985-2005 / 2006+ (B&H S&P 0.66/0.53, Nasdaq 0.58/0.63):
- long while RSI > SMA: S&P 0.46/0.11, Nasdaq 1.08/0.28 (old-era momentum, died 2006+, cf. era decay)
- entry in dip only: S&P 0.25/-0.09, Nasdaq 0.47/0.19; + over 200d: Nasdaq 0.57/0.37 (exp 10%, DD -11); every layer mix < B&H 2006+.
Verdict: refuted as index timing. Only lead = dip in an uptrend (over 200d) at 40d, generic buy-the-dip, too rare as standalone.

Overnight only (close to next open, minus the ticker's average night; 'oh' column added to the script):

| group | wick | n | gap bp | vs avg night (t) | P gap up | P open > high |
|---|---|---|---|---|---|---|
| stocks | 0 exact | 37k | -8.6 | -10.1 (-3.0) | 0.43 | 0.43 |
| stocks | 0-10% | 311k | -0.5 | -4.8 (-1.7) | 0.51 | 0.43 |
| stocks | 50%+ | 205k | +10.5 | +6.9 (3.7) | 0.54 | 0.09 |
| stocks | all days | 2.76M | +4.1 | 0 | 0.52 | 0.17 |
| ETFs | 0 exact | 111 | -5.5 | -10.0 (-1.8) | 0.49 | 0.49 |
| ETFs | 0-10% | 1,514 | +0.2 | -4.5 (-1.3) | 0.55 | 0.50 |
| ETFs | 50%+ | 573 | +12.8 | +8.2 (2.2) | 0.60 | 0.16 |
| ETFs | all days | 9,966 | +4.6 | 0 | 0.56 | 0.25 |

Opening above the high 43-50% of the time is mechanical (close = high, any gap up clears it); P(gap up) is average or lower
and the overnight return is below an average night. Reverse side: green days with a big top wick gap up more (+7..+8 bp, t 2-3.7),
a small lead before costs, not tested as a trade.
## 2026-12-19 Why the theme sheet shows no edge (engine/experiments/event_diagnosis.py, S&P 1985+)
Events do move the market: day-0 |move| 1.2-4.5x a normal day (QE 4.5x, yen 2.8x, pres election 2.5x, tariff 2.1x, credit 1.9x);
only taper (0.7x) and oil spike (0.8x) don't. Risk after (20d vol vs before): ~1x except vol shock 1.7x, yen 1.3x, credit/tariff 1.2x.
Three reasons no forward edge:
1. Priced before: 20d return before the event day well below normal: credit -8.3% (t -10), yen -6.5 (t -4.3), QE -8.5 (t -2.1),
   vol shock -5.0, dollar -2.3, war news all -1.8 (t -2.7, threats -2.1). News peaks after the selloff; the sheet enters after it.
2. Direction depends on content: day-0 means ~0 with big |moves| (ups and downs cancel when pooled).
3. Reversal after the day-0 reaction: cont40 = post-40d return after a day-0 rise minus after a day-0 drop is negative
   (reversal) for QE -21, vol shock -10, tariff -4.8, credit -4.5; continuation (> 0) for presidential +6.7/+4.2 (10/40d),
   war threats +5.3 and labelled war +8.7 at 40d, yen +4.2 at 10d.
Post-event excess from day-0 close: ~0 (|t| < 2) except QE +8.0% 40d (t 2.1, n 8) and foreign votes +1.9% 10d (t 2.7, n 6).
Next: test the event-day reaction (fade the day-0 drop) against non-event days with the same drop and the same prior selloff.

### 2026-12-19 Big upper wick green day: buy at the close, sell at the next open
`engine/experiments/top_wick_overnight.py` (load() of no_top_wick_nextday.py; 2,632 tickers 2017-2026, $5+, 20d $vol >= $20M).
Overnight = next official open / close - 1; excess vs the ticker's average night and vs SPY's same night; book = nightly
equal-weight of all signals (MOC in, MOO out), cash otherwise.

| stocks | n | gap bp | vs avg night (t) | vs SPY (t) | 17-20 / 21-23 / 24-26 | 3d / 10d / 40d excess |
|---|---|---|---|---|---|---|
| all days | 2.76M | 4.1 | 0 | 0.4 | 2.3 / -2.9 / 0.4 | 0 |
| green, wick < 50% | 1.17M | 4.3 | 0.3 (0.1) | 1.6 | 3.0 / -2.3 / -0.2 | -5.9 / -10.0 / -24.2 |
| green, wick >= 50% | 208k | 10.4 | 6.8 (3.7) | 4.3 (4.9) | 11.8 / 4.7 / 3.5 | 5.5 / 3.8 / 14.8 |
| 75%+ | 31k | 12.8 | 9.4 (3.8) | 5.8 (3.5) | 17.9 / 5.9 / 4.5 | 14.2 / 5.9 / 22.2 |
| >= 50%, small range | 132k | 8.0 | 3.8 (2.4) | 3.5 | 10.5 / 2.2 / -1.8 | |

Stocks book Sharpe / CAGR (in ~92% of nights): wick >= 50% 1.90 / 26.7% at 0 bp, 1.54 / 20.9% at 2 bp, 1.00 / 12.7% at 5 bp
round trip; all stocks every night 0.80 / 0.38 / -0.25. By era (0 bp) 2.87 / 1.26 / 1.21. By 20d $vol: $20-100M +8.0 bp (t 4.0),
$100-500M +5.3 (t 2.9), $500M+ +8.8 (t 3.3) but 2024-26 only +1.7 bp in the $500M+ names.
SPY/QQQ/IWM/DIA: n 576, +8.2 bp (t 2.2), 2024-26 +0.6; book (15% of nights) Sharpe 1.08 vs 0.91 every night; not a trade.
Verdict: lead on stocks (intraday-reversal / overnight bounce, cf. Lou-Polk-Skouras tug of war); decaying, the most liquid
names ~2 bp now, i.e. about the auction cost. Untested: SPY-hedged book, real MOC/MOO fees + impact, survivorship of the bars cache.
## 2026-12-19 Event onset: catch the build-up, not the confirmation (engine/experiments/event_onset.py)
User: the sheet trades the confirmation, not the build-up. Two tests, S&P.
A) Half-size triggers, known at their close (1995+ Sharpe; B&H 0.56, 2009+ 0.74). All early triggers counted.
| family | early turned full in 30d | lead | early 40d P up / P dip 5% | full 40d P up / median | cash 10d after early | cash 40d |
| credit HYG/IEF -2.5% | 45% | 7d | 57.6 / 42.4 | 68.8 / +5.6 | 0.51 (0.64) | 0.55 (0.54) |
| yen -2% + VIX 20 | 20% | 6d | 60.6 / 38.3 | 68.4 / +4.5 | 0.55 (0.72) | 0.68 (0.68) |
| VIX +25% 1d | 10% | 0d | 60.0 / 42.0 | 70.0 / +4.4 | 0.61 (0.81) | 0.58 (0.77) |
| DXY +2% | 31% | 7d | 67.9 / 20.9 | 67.7 / +2.1 | 0.47 (0.69) | 0.34 (0.48) |
| 10y +0.25 | 34% | 8d | 67.5 / 24.7 | 70.2 / +1.8 | 0.54 (0.72) | 0.47 (0.61) |
| oil +12.5% | 13% | 5d | 58.0 / 40.9 (10d P up 46, med -0.7) | 68.8 / +2.4 | 0.62 (0.79) | 0.52 (0.49) |
| GPR z 1.5 | 16% | 8d | 68.9 / 27.2 | 73.0 / +3.3 | 0.53 (0.69) | 0.29 (0.36) |
Base 40d P up 67.2, P dip 5% 24.5. Early triggers raise dip odds (credit/yen/VIX/oil ~40% vs 24.5) but median 40d end
stays positive, lead over the full event only ~1 week, most never become full events. Cash-after-early: best VIX +25% 10d
(+0.05 Sharpe both eras, 6% in cash) - small; the rest tie or lose. Buying the full event (confirmation) beats early.
B) 29 hand-dated surprise onsets 1928+ (Pearl Harbor ... US strikes Iran 2025), day 0 = first session the news trades.
pre20 excess -1.6% (t -2.1): many "surprises" sat in a running crisis (Lehman, Russia 98, 2011, SVB).
From the close before: 3d P dip 5% 31% vs 2% base = the hit is on day 0. From the day-0 close: 3d P up 76% vs 55%
(median +0.6) but mean excess -0.15 (t -0.2, COVID/Liberation Day -7.7 drag), 10d -1.2 (t -1.1), 40d -0.2 (t -0.1).
Verdict: events do move the market, on day 0 and in the build-up; neither is tradable ex ante. Early triggers = mostly
false alarms with ~1-week lead; day-0 buy = median bounce only. No rule.

## 2026-12-19 Top-wick overnight signal by trend (engine/experiments/top_wick_trend.py)
Stocks, green day with upper wick >= 50%, split by close vs 50d / 200d mean. Raw = plain forward return from the signal
close; excess = minus the ticker's own mean for that horizon.
- Raw 40d return of signals is +1.2..+2.1% (normal stock drift); excess is what matters.
- Overnight (next open) excess: uptrend +5.7 bp (t 3.5), downtrend +8.2 bp (t 2.7) on 50d; 200d same (+5.4 / +8.4). Works both ways, a bit more in downtrends.
- 40d excess, signal vs all days in the same trend: 50d up -55 vs -65 bp, 50d down +104 vs +78; 200d up -37 vs -51, down +76 vs +60.
  The signal adds only +10..+26 bp over its trend bucket; the 40d gap between trends is general mean reversion (below-trend
  stocks beat above-trend ones over 40d), and it flips by era (2021-23 negative for both). No 40d edge from the wick.
- Verdict: unchanged. Only the overnight gap; trend does not unlock a longer hold.
C) Event before the event + cascade (1997+). Full events (any family, deduped 30d); selloff start = S&P 40-session high
before; chain = early onsets of all 7 families from there. 45 full events came after a 5%+ S&P selloff: first signal
oil 12, dollar 8, GPR news 7, yield 6, VIX 5, yen 4, credit 3; mean lead 22 sessions; chains differ every time
(2022-06: dollar > yield > oil > credit > dollar > yen > oil > yield; 2024-08: VIX > credit > yen; 2025-04: GPR > yen > credit > VIX).
No single starter. Cascade = families with an early onset in the last 20 sessions, on onset days:
| families | n | full within 30d | 40d P up / P dip 5% |
| 1 | 108 | 32% | 65.7 / 25.9 |
| 2 | 228 | 41% | 60.1 / 33.8 |
| 3+ | 294 | 39% | 64.4 / 38.1 |
More families = more dip risk, but escalation barely rises and the 40d median stays positive (+1.3..+2.5).
Cash while 2+ families: Sharpe 0.31 (2009+ 0.53), 3+: 0.44 (0.52) vs B&H 0.49 (0.74). Refuted.
D) Risk map as a dip-buy (1997+): after an onset with k+ families active, buy limit 5% under the trigger close for 40
sessions; control = same order placed every day. S&P fill 29% any day / 35% 1+ / 36% 2+ / 38% 3+ (Nasdaq 39/43/44/46).
Returns from the fill at 3/10/40d (P up / mean): S&P any day 62/+0.7, 57/+0.6, 64/+2.5; 3+ families 66/+1.0, 59/+0.6, 59/+2.2.
Nasdaq any day 55/+0.5, 54/+0.7, 61/+2.6; 3+ 58/+0.8, 57/+1.1, 65/+3.2. Eras, 40d mean (any day vs 3+): S&P 1997-2008
+0.8 vs -2.0, 2009-19 +4.1 vs +5.5, 2020+ +4.8 vs +4.9; Nasdaq +0.1 vs -2.1, +4.8 vs +6.9, +5.6 vs +6.3.
The cascade raises the odds the dip comes, not the payoff of buying it; 1997-2008 cascade dips kept falling. No edge.
Recent dip (S&P high 2026-10-06, low 2026-12-15 -11.8%; Nasdaq low 2026-11-20 -18.1%): early chain oil (09-02) > yield
(09-11) > dollar (09-24) > [peak] > yield (10-12) > credit (10-23) > oil (10-29) > VIX full (11-06) > dollar (11-19) >
credit (11-27) > VIX (12-11); 3-4 families active 2026-11-01..12-13, 2 now.

## 2026-12-19: 0DTE break-even IC on QQQ with 1-minute stops; Levitation refuted

### Break-even IC on QQQ (`engine/experiments/zerodte_breakeven_ic.py`, `TK=QQQ IV=1m`)
- **Setup:** same rules as the SPXW run. 1,023 days 2022-11-14+, 5,969 condors, credit 0.26, 3-wide wings, buyback at 0.01.
  Stops are checked on 1-minute NBBO marks (`engine/experiments/dl_chain1m.py`, ThetaData VALUE plan; tick/1s quotes need STANDARD).
- **Next 1-minute ask fill:** −0.018 pts per condor (t −6), CAGR −29.1%, Sharpe −1.91, DD −76%. Every year negative.
- **Exact fill at the stop:** +0.014 (t +5), CAGR +23.2%, Sharpe 1.46, DD −17.0%.
  - IS (2022-23): −1.3% CAGR, Sharpe 0.01.
  - OOS (2024+): +34.1% CAGR, Sharpe 2.14.
- **Break-even slippage:** about 2.5¢ per stop. Average 1-minute slippage is about 5.6¢.
- **Verdict:** the edge is slippage. Not tradable with stop orders.
- **SPXW at 1-minute marks:** pending, download in progress. The SPXW 5-minute exact-fill result (+0.58 pts, Sharpe 7.19) is flattered by the 5-minute marks.
- **Capital:** SPXW margin is about $2,760 per condor (credit $2.36). The book account is about $74k for 1 lot × 6.2 condors a day.

### Levitation (youtube DHViE1YZ710, `engine/experiments/levitation.py`): refuted
- **Setup:** SPXW, 1,348 days. Sell an ATM 5-wide spread at 09:45. Buy the adjacent 5-wide debit spread when its ask <= credit − fees, which makes a risk-free floating butterfly held to settlement. Otherwise exit on a time stop (30/60/120 min/close) or a loss stop (0.5/1.0/none). Side: put, call, or with the 09:35-09:45 move. 5-minute marks, one layer (his stacking not modelled).
- **Result:** all 36 variants lose.

| Variant | P&L per trade | t | Butterfly formed |
|---|---|---|---|
| Best: dir, held to close, no stop | −0.37 pts | −6.8 | 68% |
| Short time stop | −0.5 to −0.6 | −12 to −38 | — |

- Negative at all three horizons (40d sum −14 to −25 pts) and in both IS and OOS.
- **Why:** the butterfly only forms when the market already moved your way: butterflies average +0.47, non-transforms −1.14. The ATM spread pays bid/ask on entry, and on the exit when it doesn't transform.
E) User: sell cash-secured puts during a cascade, full shares otherwise. Cboe PUT index (monthly ATM S&P put, T-bill
cash; PUT.csv daily only from 2007) vs SPY total return, switch on prior close's family count, 2007-2026 (CAGR/Sharpe/DD):
SPY 10.24/0.60/-55.2; PUT 8.48/0.59/-37.1; static 50/50 9.53/0.63/-45.8; PUT while 1+ 8.22/0.63/-37.7;
2+ 8.72/0.62/-38.3 (2009-19 Sharpe 1.01 vs SPY 0.92, 2020+ 0.59 vs 0.71); 3+ 9.02/0.60/-43.0; cash while 3+ 7.12/0.60/-23.5.
Placebo (random 20-session PUT blocks, same 31% share) Sharpe p 0.42. Switching = a static SPY/PUT mix; DD cut comes from
holding puts, not from timing. Refuted. Shortcut: mid-month switch into PUT at index level; no Nasdaq put-write index.

### 2026-12-19 Event onset F/G: weekly 0.20-delta cash-secured puts by cascade, shares at the VIX peak
`engine/experiments/event_onset.py` parts F, G. Black-Scholes weekly 0.20-delta put, IV = VIX (SPY) / VXN (QQQ) x m; results hinge on m.
- F) puts while 1+/2+/3+ families vs shares, 1997+. SPY m1: shares 9.91/0.63/-53.8, puts always 8.56/1.41/-20.0, puts while 1+ 9.65/1.21/-19.1, 2+ 0.77, 3+ 0.68. QQQ m1: shares 10.49/0.52/-82.9, puts always 6.17/0.74/-55.8, 2+ 6.90/0.49. m 0.85: QQQ puts always -1.14/-0.07. Placebo p 0.49-0.70. Refuted.
- G) user rule on QQQ: new cascade (2+ families) -> puts; VIX 20d high >= 25 (or 30) and VIX <= 80% of it -> shares. m1: V25 7.47/0.46/-77.9 (p 0.72), V30 8.20/0.52/-61.2 (p 0.56) vs shares 10.49/0.52, puts always 6.17/0.74. m 0.85: 0.31 both. 2026-08..now: rule -7.0%, shares -13.3%, puts always +5.4%; switched to shares 11-09 (VIX 28 pullback), before the 35.9 peak, then ate -2.6/-1.6/-3.0/-3.6 weeks. Refuted: 2026 helped vs shares only because puts beat shares in a down tape; over 1997+ the switch adds nothing over random weeks.

## 2026-12-19 Shooting star (big top wick) as bearish reversal (engine/experiments/shooting_star.py)
Stocks, either colour, upper wick (high - max(open, close)) >= 50% / 66% of range, body <= 30%; context any / above 50d /
after 10-session gain >= 10%. Excess = minus the ticker's own mean per horizon; baseline = all days in the same context.
- Any context, star 50% (n 329k): P(down next day) 0.48 = all days; excess 1d +2.9 bp, 3d +4.9, 10d +0.7, 40d +16.8, all |t| < 1. 66% same.
- Above 50d: star 1d +0.7 / 40d -52 bp vs all above-50d days -1.4 / -65 (the -65 is trend mean reversion, not the candle).
- After a 10%+ run-up: star 1d -4.5 vs all -3.4, 40d +62 vs +39; red star 1d +2.1, green -10.5 (t -1.4). Eras flip sign.
- Verdict: no reversal signal, bearish or bullish, at any horizon. Big top wick only = the small overnight bounce already logged.
- H) same rule on real QQQ puts (cached EOD chains, 362 Fridays 2020-01..2026-12): put nearest 0.20 delta (IV from own mid) on the 5-9 day expiry, sold at bid, held to expiry. Chain IV ~0.90 x VXN. 2020+: puts always 11.32/2.31/-9.4 (2020-22 1.37, 2023+ 4.94), shares 20.13/1.09/-27.3, 50/50 16.02/1.44, rule V25 16.44/1.15/-18.4 (p 0.46), V30 17.51/1.26/-18.4 (p 0.33). 2026-08..: rule +2.9%, shares +9.2%, puts +4.6%. Refuted: the switch lands between its two legs, below a static 50/50; Sharpe-first answer = puts all the time. Weekly marks only (no intra-week drawdown), cash-settled, no rolls.
  Levered (extra notional at T-bill): x2 20.12/2.01/-18.6 = shares CAGR at 2/3 the DD; x3 29.28/1.90/-27.5 vs shares 20.13/1.09/-27.3.

## 2026-12-19 Stack realism: compounding, margin, assignment, L booking (`experiments/stack_realism.py`, `reports/stack_realism.txt`)
Four gaps modelled on every stack variant (A held-day bull put spread, D weekly double calendar 1%, H monthly 3% OTM put, L late-week take):
compounding (each leg sized on stack equity), assignment of ITM A short put / L put (shares sold next open), margin need + interest
(T-bill + 1.5% on D/H debits on share-held days).

| variant | before | compounded | +assignment | all-in | edge all/H1/H2 | need peak | days > cap |
|---|---|---|---|---|---|---|---|
| wheel alone | 31.22/1.83/-9.56 | same | same | same | -0.07/0.00/-0.15 | 1.03x | 0% |
| A+D+L+H as modelled (L booked at expiry) | 35.78/2.17/-7.47 | 41.20/2.19/-8.47 | 40.58/2.16/-10.62 | 40.53/2.15/-10.63 | +6.82/+19.07/+6.31 | 1.16x | 24.9% |
| A+D+H daily | 34.45/2.02/-8.01 | 37.40/2.02/-8.50 | 36.80/1.99/-10.52 | 36.76/1.99/-10.53 | +3.27/+12.42/+3.51 | 1.16x | 24.9% |
| A+D+H + L overlap daily | 35.13/2.08/-7.77 | 39.26/2.09/-8.50 | 38.99/2.08/-10.52 | 38.94/2.07/-10.53 | +5.45/+15.45/+5.90 | 2.91x | 35.8% |
| A+D+H + L replace daily | 34.53/2.02/-7.95 | 37.67/2.03/-8.50 | 37.16/2.00/-10.52 | 37.12/1.99/-10.53 | +3.63/+13.42/+4.32 | 1.99x | 30.7% |

- Compounding: +3..+5 CAGR, Sharpe flat. Assignment overnight gap: DD -8.5 to -10.5, Sharpe -0.03. Margin interest: ~0.
- Expiry-booked L row overstates (2.17 vs 2.07-2.08 daily); use the daily rows.
- Cap breach: A widths on share-held days already push need over equity + 1 put on 25% of days; L overlap peaks 2.91x
  (needs margin account; violates the user's cap). L replace 1.99x.
- Verdict: stack all-in 36.8/1.99/-10.5 (A+D+H) still beats wheel 31.2/1.83/-9.6, edge +3.3 (was +8.0 before realism). L overlap
  best (38.9/2.07) but breaks the leverage cap; not adoptable under it.
### 2026-12-19: video queue (results to follow)
- **Nick Battista interview (youtube QwE_SWO27rI):** no exact rules given. He runs automated SPXW 0DTE all day (~218 trades/day), sells premium with stops, keeps 6-10% of the premium sold, never buys back nickels and hedges with long futures.
  - Proxy test: break-even IC with entries every 15 min 09:45-15:15 and `NICKEL=0` on 5-minute marks. Running.
- **Tom King dynamic PMCC (youtube oAYSr8C3bSM):** claims "82% in 318 days", 1% of extrinsic a week.
  - Rules: 80-delta ~12-month LEAPS (or synthetic), weekly calls ATM/ITM/OTM by market (ITM when falling), roll at 80-90% extrinsic captured or 70% in under half the time.
  - Added `pmcc.py king`: QQQ 2020+ standalone vs shares; short call 0.30/0.50/0.65, `take`=0.8 extrinsic roll, dynamic 0.65 under 20d SMA else 0.50.
  - Queued behind the SPXW 1-minute download (needs ThetaData).
  - Earlier PMCC (0.80 / 0.30 weekly, 2026-12-13) was refuted: sleeve 28.4 / 0.71 / -82.
- **Steve's DC Time Machine (youtube JtGW1wNFNIY):** SPX double calendar at 30-40 delta, back expiry 1 day later. Transform into a 5-wide iron condor once the credit is at least the debit plus the wing width (risk-free). Otherwise close or hold overnight at the end of the day.
  - Needs next-day SPXW chains, so it's queued after the 1-minute download.
- **SPXW break-even IC at 1-minute marks:** queued (download 1,264 of ~1,350 days).

### Darvas box (youtube Q8DzFbBiC_4, Algo Street): refuted except BTC in-sample (2026-12-19)

`engine/experiments/darvas.py`. Box = high not exceeded for 3 days (top), then lowest low holding 3 days (bottom); buy
next open after close > top, stop 0.5% under bottom, trailed to each newer box. "his" = top must be a 52-week high,
"every" = any top. 0.1% a side, cash 0%, yfinance daily. IS <= 2023 | OOS 2024+.

| | B&H CAGR/Sharpe/DD | his CAGR/Sharpe/DD (in mkt) | every CAGR/Sharpe/DD (in mkt) | OOS Sharpe his/every/B&H |
|---|---|---|---|---|
| ^NDX 1985+ | 14.3/0.65/-82.9 | 3.7/0.36/-36.2 (37%) | 7.5/0.54/-57.5 (60%) | 0.22/0.65/0.88 |
| ^GSPC 1985+ | 9.3/0.58/-56.8 | 1.1/0.19/-32.9 (39%) | 3.4/0.36/-47.8 (63%) | 0.13/0.61/0.98 |
| GLD 2004+ | 9.6/0.59/-45.6 | 4.2/0.47/-21.7 (21%) | 4.5/0.40/-33.5 (51%) | 1.02/1.26/0.95 |
| BTC-USD 2014+ | 45.9/0.90/-83.4 | 27.5/0.91/-46.5 (19%) | 61.4/1.31/-55.3 (48%) | 0.20/-0.07/0.32 |
| QQQ 1999+ | 10.5/0.50/-83.0 | 1.9/0.22/-37.7 (37%) | 2.5/0.23/-68.7 (60%) | 0.50/0.62/0.90 |

- Video's shape replicates: "his" box is a crash shield (NDX 2000-02 +9/0/0 vs -37/-33/-38, 2022 0 vs -33) but CAGR
  and Sharpe far below B&H everywhere; my NDX DD -36% (video -19%), in market 37% (video 17%): detail differences.
- BTC "every" x356 vs B&H x103 (video 396x vs 110x) replicates, Sharpe 1.31 vs 0.90, but IS 1.63 / OOS -0.07 (B&H
  0.32): edge = 2017 and 2020-21 bull runs, gone 2024+. 60 trades.
- Three horizons: entry forward 3d/10d/40d returns ≈ all days on indices (NDX his 10d -0.07% vs +0.64%); GLD and BTC
  "his" 40d +5.5%/+14.5% vs +1.7%/+7.8% on 24/20 trades, small n.
- Stock basket (96 Nasdaq names) not run: current constituents = survivorship. Verdict: no edge, trend-follow DD cut only.

### SPXW break-even IC on 1-minute marks (2026-12-19)

`TK=SPXW IV=1m zerodte_breakeven_ic`, 1,355 days, 0.12 delta, 30 wide, 7 entries/day, 8,458 condors, credit 2.36.
- Stop filled at the next 1-min mark (ask): -0.091 pts/trade (t -2.9), CAGR -11.3% Sharpe -0.53 DD -56.4%;
  IS 0.07, OOS -1.00; 2026 -40.5%.
- Stop filled exactly at the trigger: +0.290 (t +13.6), CAGR 79.2% Sharpe 4.26 DD -7.1%; IS 3.64, OOS 4.88.
- 5-min marks gave Sharpe -0.05 (next mark) / 7.19 (exact). Finer marks shrink the exact-fill edge and the
  next-mark loss stays: edge = stop slippage, which 1-min data still can't price. Not tradable as tested.

### Tom King dynamic PMCC (youtube oAYSr8C3bSM): refuted (2026-12-19)

`pmcc.py king`, QQQ, 0.80-delta 365-DTE long call, 7-DTE short calls, 2020+ (CAGR / Sharpe / DD):
| variant | CAGR/Sharpe/DD | 2020-22 / 2023+ |
|---|---|---|
| QQQ shares | 18.32/0.79/-35.62 | 7.57 / 26.92 |
| 0.30 short call, hold (old) | 30.43/0.72/-74.33 | 23.19 / 36.91 |
| 0.50 hold | 35.83/0.78/-61.10 | 44.50 / 30.33 |
| 0.50 roll at 80% decay (King) | 10.35/0.50/-77.89 | -5.81 / 24.27 |
| 0.65 roll at 80% | 13.97/0.53/-70.20 | 12.26 / 15.53 |
| dynamic 0.65 under 20d SMA else 0.50, roll 80% | 2.26/0.39/-78.19 | -4.63 / 7.78 |
King's 80% roll and dynamic delta both lose to holding; no PMCC beats QQQ shares on Sharpe (0.79), DD -61..-78%.
Three horizons forward returns follow CAGR (hold 0.50: 3d +0.62% 10d +1.94% 40d +7.88%; shares +0.23/+0.78/+3.31).
## 2026-12-19 Risk meter on QQQ (engine/experiments/risk_meter.py, reports/risk_meter.html)
User: use the event_onset cascade as a risk meter, not a trade rule. Families + onsets moved from event_onset.py into
risk_meter.py (event_onset imports them). Chart: QQQ 2y close, background by families active in the last 20 sessions
(0/1/2/3+), onset dots, one lane per family, odds per level from part C. At 2026-12-18: 2 active (credit 11-27, VIX 12-11),
40d P dip 5% 33.8% vs 24.5% base, P up 60.1% vs 67.2%. Context only; trade rules on it refuted (parts C-H).
- Fit to crashes (engine/experiments/crash_meter.py, reports/crash_meter.html). Label = QQQ falls 10%+ within 40 sessions
  (IS base 23.1%, OOS 12.5%). Grid: thresholds x 0.5/0.75/1/1.5, window 10/20/40/60, zone count >= 1/2/3; pick on 1999-2012.
  Equal-weight meter (s 1, W 20, L 2): zone 58% of days, P crash in zone IS 23.6 vs 23.1, OOS 15.4 vs 12.5 (J 1.7 / 15.4).
  Best IS variant (s 1.5, W 60, L 2): IS J 8.6, OOS J 9.1, P crash 14.0 vs 12.5, zone 67% of days. Nothing sharp.
  User: weight the families. Logit on W-window flags, IS 1999-2012: yen +0.79 (t 9), dollar +0.55 (t 6), credit -0.44,
  yield -0.26, GPR -0.28, VIX/oil ~0. AUC IS 0.63 vs count 0.52, OOS 0.46 vs count 0.59 (W 40: 0.41 vs 0.61).
  OOS-fitted weights flip: credit +1.01, yield +0.40, VIX +0.43, yen -0.37. Weights are regime-specific (2000s yen/dollar,
  2013+ credit/rates), fitted weights do worse than equal weights OOS. Keep equal count; refuted as a fitted crash model.
  Chart: hover any session for level, active families + since when, drawdown vs 1y high, hindsight worst next 40d.

### Video queue, rest (2026-12-19)

- nOmONoe2-7Q (Theta Profits, Steve Ganz, "Claude analyzes 5,000 options trades"): his Flyagonal (call BWB + put
  diagonal). Already refuted 2026-12-18 (`flyagonal`, Sharpe -1.2..-4.0 on SPY/QQQ/IWM). No new test.
- 3a7o1we8ARw (Jeremy Hritz): story of a $100k NVDA earnings call trade on AI conviction; no rule to test. Closest
  tests: earnings calls/straddles and mega-cap earnings refuted (single-stock options, underdog/superstar).
- zp-KT-TdLg8 (JeronTrades, auction market theory + options positioning): no captions on YouTube. Its parts are
  already refuted: Market Profile / value area (volume techniques 2026-12-15), GEX / dealer positioning (six option ideas).
- 5AsSSkFfiXk (TJ the Wheel Deal on portfolio delta): leverage = beta-weighted net delta / net liq (~5x example);
  sizing talk, no strategy. Wheel leverage already tested (wheel-margin-no-tbill).
### Risk meter without war news (2026-12-19)
User: war news (GPR) is one-of-a-kind; the meter tracks only the 6 non-war families (credit, yen, VIX, dollar, yield, oil).
`risk_meter.METER` drops GPR (FAM keeps it for event_onset); odds per level are now computed on QQQ 1999+ by `odds()`, no longer hardcoded from S&P.
- QQQ 40d from onset day: base P up 65.5 / P dip 5% 39.3; level 1 (n 127) 62.6 / 45.2; level 2 (n 211) 63.6 / 41.5; level 3+ (n 173) 65.1 / 50.0. Full event within 30d: 34 / 35 / 39%.
- Crash fit without GPR, current meter (s 1, W 20, L 2): IS J 2.0 (P crash 23.8 vs 23.1), OOS J 19.2 (P 17.1 vs 12.5, zone 47% of days), up from OOS P 15.4 with GPR. Best IS variant s 1.5 W 40 L 1: OOS J 18.4, P 15.5, zone 68% of days.
- Logit weights still flip IS vs OOS (yen +0.79 IS, -0.35 OOS fit); OOS AUC weighted 0.45 vs count 0.61. Keep the equal count.
- Now (2026-12-18 close): 2 families, credit + VIX, level 2 elevated. Context only, no trade rule.

## Video double calendars: Ravish 10-DTE ±1.7% and DC Time Machine (2026-12-19)
`engine/experiments/dcal_video.py`, SPY EOD chains 2020-2026, one trade per week (Monday close), fills mid + phi x half
spread, $0.0065/share/leg fees, missing quote = intrinsic. Book: 10% of equity on the debit each week.
- Ravish (olVPaP7OSOM): front ~10 DTE, back +7 d, strikes ±1.7%, exit on close beyond a strike / profit target /
  1 or 3 sessions before front expiry, FOMC skip or not. All 24 variants lose: ret/debit -4.6..-9.5% (t -4..-8),
  win 27-38%, touches 45-61% of trades. Best (phi 0.5, tp 25%, out 1d, no skip): CAGR -22%, Sharpe -1.57, IS -1.96,
  OOS -1.19. FOMC skip makes it worse (-2.3). Horizons 1w/2w/8w all negative.
- DC Time Machine (JtGW1wNFNIY): ~0.35 delta strikes, front = next week's expiry, back = next listed expiry; transform to
  risk-free IC when back legs sold and W=1 front wings bought leave cash >= W; stop at -20% of debit. Transform only
  7-10% of trades, 60-76% stopped: ret/debit -12.8% (phi 0.5) / -24.5% (phi 1), Sharpe -1.21 / -2.34, IS and OOS both
  negative. EOD marks miss intraday transform chances; even so the stop fires far more often than the transform.
- SPXW EOD 2022-2026 (fee 0.012/leg): worse. Ravish ret/debit -7.7..-17.1%, best Sharpe -2.36 (OOS -1.81). DC Time
  Machine transform 4-13%, stop 74-92%, Sharpe -3.05 / -5.54, IS and OOS negative.
- Refuted. No double calendar from the videos survives realistic fills.

## Crash-then-calm 2-year calls on top-100 names (2026-12-19)
`engine/experiments/leaps_crash_calm.py`. Point-in-time top 100 by market cap. Signal: adjusted close at least `dd` below
its 1-year high on any of the last 60 sessions, and 20-day realized vol at or below its 1-year median ("calm"). Buy the
call nearest 730 DTE at the ask; sell at the bid with 180 days left. 10 slots; lev1 = share-equivalent exposure, rest in
T-bills. Control: the same calls bought on the crash itself, without the calm filter.
User: ATM is too expensive, so OTM strikes at 1.1 / 1.2 / 1.3 x spot. Sharpe / CAGR / max DD (2021+ Sharpe / DD):
- dd30% crash+calm lev1: k1.1 1.14 / 24.3% / -28% (0.89 / -28%); k1.2 1.16 / 24.2% / -26% (0.91); k1.3 1.19 / 24.3% / -25% (0.94 / -25%).
  ATM (d0.5): 0.84 / 24.7% / -36% (0.95 / -24%). Crash only, no calm filter: Sharpe 0.40-0.42, 2021+ 0.45-0.47.
- dd40% crash+calm lev1: k1.1 1.09 / 22.5% / -25% (0.95 / -25%); k1.2 1.08 / 22.1% / -23% (0.96); k1.3 1.11 / 21.8% / -22% (0.98 / -22%).
  Crash only: 0.76-0.79, 2021+ 0.29-0.31.
- Benchmarks: shares on the same days, dd30 0.79 (2021+ 0.54, DD -56%) and dd40 0.96 (2021+ 0.80, DD -39%);
  QQQ buy-hold 0.78 (2021+ 0.69, DD -36%). lev2 and prem5%+QQQ lift CAGR (dd40 k1.3: 33.9% / 42.6%), but DD reaches -36% / -61%.
- dd40 k1.3 trades (108, avg +136%, median -37%): the call costs a median 15.6% of spot. The top 10 trades make 72% of
  gross gains (MU 2024 +4,620%, LRCX 2025, AMAT 2025, TSLA 2020, AMD 2024). 2026 entries are still open: avg -47%.
- The calm filter is the edge (crash alone is weak after 2020). OTM beats ATM on Sharpe and drawdown. Best: dd40 k1.3
  crash+calm lev1, Sharpe 1.11 / 2021+ 0.98 / DD -22%. It rests on a few semiconductor winners.

## Battista-style SPXW 0DTE break-even IC, NICKEL=0 (2026-12-19)
`zerodte_breakeven_ic.py`, 1-min SPXW chains, entries 09:45 and 12:00, short nickels not bought back.
- Stop filled at next ask: OOS Sharpe -0.90, loses every year from 2022.
- Exact fills: +0.560 pts/IC (t +12.7), credit 2.67, OOS Sharpe 6.03.
- Same as before: the edge is only in the fill assumption. The full 23 entry-time run died twice (out of memory, then
  the deck-stack connection dropped). Not rerun, since 2 entry times already show the same slippage pattern.

## Dale Perryman SPX 0DTE iron flies (Theta Profits 2026-10-11 article): refuted (2026-12-19)
`engine/experiments/dale_iron_fly.py`, SPXW 1-min NBBO 2021-2026, 1,186 days after his skips (3rd Wednesday, last day
of month, FOMC). ATM fly when ATM straddle <= 83% of 09:35 value; wings 50 -> 20 by 15:00; stop whole fly when SPX is
`credit` points from short strike; adds `credit` points away after a `credit - 5` move (max 6/day, none after 15:30);
no target, rest settled. Sell bid / buy ask, $0.65 a leg.
- 4.0 flies/day, credit 16.35, wing 34, stopped 79%, stopped-fly loss -2.52 pts (his "80% of losers $2-6" matches).
- Next-minute stop fills: -0.322 pts/fly (t -4.2), book ($100k per lot) CAGR -23.5% Sharpe -1.80 DD -81.6%;
  IS -1.92, OOS -1.72; only 2021 positive (+5.2), 2022 -49.5, 2025 -37.6.
- Exact trigger fills: same (-0.335, Sharpe -1.92). Unlike the break-even IC, fill timing doesn't matter: underlying
  stop at credit distance cuts too many flies that would have settled near the strike. Every fly # negative.
- Refuted. His results depend on discretion (rolling, removing flies, wing choice) the article doesn't specify.

### Dale iron flies + discretion (2026-12-19)
Same script, next-minute fills, 8 configs (`engine/reports/dale_iron_fly_disc.txt`). WC = wings by cost (narrowest
20..50 with both longs <= $0.40 ask), ROLL = fresh ATM fly after each stop, K = remove distance in credits.
| WC/ROLL/K | pts/fly (t) | Sharpe all / IS / OOS | CAGR | DD | worst day/lot |
|---|---|---|---|---|---|
| 0/0/1 (base) | -0.322 (-4.2) | -1.80 / -1.92 / -1.72 | -23.5% | -81.6% | -$4.0k |
| .4/0/1 | -0.030 (-0.3) | -0.13 / 0.12 / -0.30 | -3.8% | -49.0% | -$7.5k |
| 0/1/1 | -0.112 (-1.6) | -0.55 / -0.88 / -0.31 | -13.2% | -72.0% | -$4.5k |
| .4/1/1 | +0.083 (+0.9) | 0.33 / 0.12 / 0.47 | +4.4% | -46.8% | -$11.5k |
| .4/1/.5 | -0.155 (-4.4) | -1.76 | -16.2% | -72.9% | |
| .4/1/.75 | +0.022 (+0.4) | 0.15 | +0.9% | -32.4% | |
| .4/1/1.5 | -0.078 (-0.5) | -0.18 / -1.24 / 0.52 | -11.9% | -77.2% | |
| .4/1/2 | -0.227 (-1.1) | -0.41 | -21.6% | -91.9% | |
- Wings by cost is the big fix (wings ~44 vs 34: cheaper protection drag). Roll on top helps a little.
- Best (.4/1/1): t +0.9, best of 8, years +23/-25/+8/+43/-23/+18. Worst day -$11.5k/lot = his "$11,000 per contract".
  The model reproduces his risk profile but not a reliable edge. Refuted as a mechanical rule; his real edge, if any, is
  in discretion not described.

## Mag 7 rebound vs fundamentals: refuted (2026-12-19)
Theory (user): in a rebound, the Mag 7 name with the best fundamentals rebounds fastest.
`engine/experiments/mag7_rebound_fundamentals.py`. 13 QQQ drawdowns >= 10% (2018-02 .. 2026-11); entries at the
trough (hindsight) and at the first close 10% off the low (tradable). Fundamentals point-in-time from SEC EDGAR
(only quarters filed by entry): TTM revenue growth, op margin, FCF margin, net income growth; composite = mean rank.
- Composite rank vs next return (Spearman, mean over episodes): trough 20/60/120d -0.09/-0.04/-0.19,
  tradable -0.13/-0.13/-0.23; all |t| < 1.7, sign negative. Top-3 vs bottom-3 by score, 60d excess vs Mag 7 mean:
  trough -1.3% vs +2.8%, tradable same direction. Single factors |t| < 0.5 at trough; revenue growth -0.29 (t -2.2)
  on tradable entry, i.e. faster growers rebound LESS.
- What predicts the 60d bounce: the name's own fall (rho +0.32, t 2.3): deeper fallers bounce harder (beta: TSLA,
  NVDA). Best composite names fall less (rho -0.18).
- Days to regain own prior high: best composite regains sooner (rho +0.21, t 2.4) but only because it fell less;
  fall depth vs recovery time rho +0.50 (t 5.3), the fundamentals link is the shallower hole, not a faster bounce.
- Baseline every month-end: same sign (rho -0.10, top3-bot3 60d -3.9%), so no rebound-specific effect.
- Refuted: best fundamentals = holds up better in the fall, recovers its high first, but does not bounce fastest.

## 2026-12-19: X/FinTwit late-2026 styles: ICT/SMC + ORB-9 EMA pullback, refuted
`engine/experiments/ict_smc.py`, report `engine/reports/ict_smc.txt`. SPY / QQQ / GLD (gold proxy) regular-session 5-min
bars 2017+ (2,480 days each), one trade per setup per day, next-open or resting-limit entry, stop checked first, out
at the close, 1 bp a side. Each setup also with ICT daily bias (prior close vs 20-day SMA).
- Liquidity sweep of prior-day high/low + rejection close: QQQ -3.9 bp t -3.0, SPY -0.7, GLD -1.6.
- Sweep then CHoCH: QQQ -5.6 bp t -2.8, SPY -1.3, GLD -2.2.
- Fair value gap retrace (2R): -0.5 to -2.0 bp everywhere (GLD t -3.8). Silver bullet 10-11 window: QQQ 0.0, SPY -0.3, GLD -2.1.
- Order block retest after a break of the 30-min range: negative on all 3 (t -2.4 / -2.7 / -3.7).
- OTE 70.5% retrace of the break impulse: QQQ -0.8, SPY +0.1, GLD -0.6, all |t| < 1.
- ORB-15 then first 9 EMA pullback, stop at the range: QQQ -0.9, SPY -2.4 (t -2.2), GLD -0.6.
- Daily bias does not rescue any; best of 42 rows QQQ ema9+b Sharpe 0.22 (t 0.7), same rule on SPY -0.56.
Already refuted earlier (not redone): plain ORB (orb.py, orb_rvol.py, NR7), VWAP crosses, volume/breadth, VCP and
pocket pivot (xs_pocket_vcp.py), momentum/RS, 52-week high, GEX, 0DTE condors/flies, credit spreads, option flow (cached).
Not tested: 0DTE options on ORB direction (underlying ORB has no edge, options add spread); forex/crypto ICT (no long
intraday data; crypto bars start 2024-12); unusual options flow sweeps (no trade-level data).
## Mag 7 dip pick: which name to buy in a QQQ dip (2026-12-19)
Follow-up to the fundamentals test. `engine/experiments/mag7_dip_pick.py`. QQQ drawdowns >= 10% (13, 2018-2026) and
>= 7% (17 dip entries). Entries: dip = first close at -10% (tradable), bounce = first close 10% off the low
(tradable), trough (hindsight). Pick one name at the entry close by: deepest own fall since the QQQ peak, highest
252d beta, highest 60d vol, best 60d return (rs), best/worst EDGAR composite. Holds 20/60/120 sessions and until
QQQ regains its high ("end"). Excess = pick minus Mag 7 equal weight (ew), paired t over episodes.
- Mag 7, dip entry, hold to QQQ high: ew +14.2%, QQQ +10.8%; deepest fall +29.5% (x +15.3%, t 2.0, beats ew
  10/13, median x +5.1%, without the top 2 +5.4%); beta +23.6% (t 1.4); vol +23.1% (t 1.4); rs +0.6% x;
  best fundamentals +15.0% (x +0.8%). 60d: fall x +6.9% (t 1.3), vol x +10.2% (t 2.0).
- 7% dips: fall x +10.2% 60d (t 2.2), +12.7% to QQQ high (t 2.4). Bounce entry: same sign, smaller, t 1.3-2.0.
- Best fundamentals loses at 120d every entry (x -11..-13%, t -2.0).
- OOS on 19 non-Mag 7 large caps (price rules only): to QQQ high fall x +8.3% (t 2.4), beta +12.1% (t 3.0),
  vol +14.8% (t 3.9); rs ~0. Rule holds out of sample: buy the high-beta / most-beaten name.
- Concentration: deepest fall picks TSLA 8/13 (GOOGL 2, NVDA 2, MSFT 1); vol picks TSLA 8, NVDA 3. Risk: drawdown
  after entry deeper than ew (2020-02 TSLA -47% vs ew -19%, 2018-10 NVDA -36% vs -16%, 2022-01 NVDA -54% vs -43%).
- Verdict: lead, not a strategy yet. Beaten-down/high-vol pick beats ew 10/13 and OOS, but it is a beta bet
  (more up, deeper hole), 13 episodes, no risk-adjusted test (Sharpe of a dip-only book not built).

### 2026-12-19: fills at mid (user: IBKR gives mid on liquid names) - SPXW 0DTE flies/condors and ICT redone
`MID=1` (every leg at mid, stops too) / `MID=entry` (opening orders at mid, stops at the next minute's bid/ask = market
stop) in `dale_iron_fly.py` and `zerodte_breakeven_ic.py`; `COST=0.00002` in `ict_smc.py`. Reports `engine/reports/*_mid*.txt`.

| test | bid/ask | all mid | mid entry + market stop |
|---|---|---|---|
| Break-even IC 1-min (Sharpe all / IS / OOS) | -0.53 | 2.38 / 3.05 / 1.79, DD -9.5 | 1.09 / 1.95 / 0.41, CAGR +19.8, DD -23.1, 2026 -17% |
| Dale fly base | -1.80 | 1.66, CAGR +23, DD -16 | 0.00 |
| Dale fly wings by cost + roll (best of 8 on bid/ask) | 0.33 | 2.30, CAGR +64, DD -30 | 1.35 / 1.03 / 1.58, CAGR +33, DD -40, 2022 -16% |
| ICT/ORB best row | 0.22 | 0.64 (GLD ema9+b t 2.0); QQQ/SPY < 0.6 | - |

Spread is the whole story for 0DTE shorts; with market stops the leftover is below the wheel (1.8) with 2-4x its DD, and
the condor decays (OOS 0.41). Not adopted. ICT still nothing at zero cost.
## Top 20/50/100 dip pick + asymmetric beta (2026-12-19)
`engine/experiments/topn_dip_pick.py`: point-in-time top-N by market cap at each entry (Polygon grouped daily top 300 by
dollar volume, then ticker details market_cap as of that date; delisted names kept), QQQ dips 2018+. Dip-only book:
buy the top-k by rule at the first close >= dd below the QQQ high, hold until QQQ makes a new high, cash in between.
10% dips (13 episodes): QQQ B&H +17.9% / Sharpe 0.80 / DD -35.6%; QQQ dips-only +16.0% / 0.85 / -29.9%.
- beta3 (top 3 by 252d beta): N20 30.9% / 0.98 / -52.2, N50 38.5% / 1.10 / -50.5, N100 37.1% / 1.04 / -52.5. Best Sharpe overall.
- fall5: N20 28.6 / 1.06 / -39.5 (lowest DD of the strong ones), N50 1.00, N100 0.78. fall1 at N100 0.46 / DD -82.
- vol3: 0.93 / 1.08 / 0.94. Single names (k=1) worse Sharpe and DD -60..-82 everywhere.
- ew top-N 0.63-0.77; rs3 0.52-0.73; asym 0.59-0.93 (no pattern).
7% dips (17 episodes): everything weaker; beta3 N50 0.84, N100 0.77; asym1/3 N50 0.98 but N100 0.67/0.80, noise.
Asymmetric beta (up-day minus down-day beta) added to mag7_dip_pick, 2013+: vs ew -3.7% (t -0.8) Mag 7, -2.2% others: refuted.
Verdict: buy the 3 highest-beta top-50 names at a 10% QQQ dip, hold to the QQQ high: Sharpe ~1.1 vs 0.80, but DD ~-50%
and only 13 episodes; levered QQQ would be the honest comparison (not run).

### Drawdown fixes + monthly protective puts (2026-12-19)
10% QQQ dips, 2018+, book to the QQQ high; "at QQQ DD" = exposure scaled to QQQ B&H max DD -35.6% (QQQ dips-only
scaled x1.20: 18.9% / 0.85).
- beta3 top 50: dip 38.5 / 1.10 / -50.5 (x0.65 at QQQ DD: 25.3%); bounce (10% off the QQQ low) 24.2 / 1.18 / -19.4;
  half at dip + half at bounce 32.7 / **1.28** / -28.0 (x1.31 at QQQ DD: 43.1%); 50% picks + 50% QQQ 27.4 / 1.04 / -40.6.
- fall5 top 20: bounce 20.2 / 1.26 / -14.6; half/half 25.2 / 1.29 / -21.1. beta5/beta10/vol3 half/half 1.09.
- Monthly puts (21-session, rolled, premium paid by selling shares, modelled IV = 1.1 x RV60 single name / 1.2 x RV60 QQQ
  + 0.4 x OTM skew; no bid/ask): beta3 own-stock ATM 12.4 / 0.69 / -34.5, 5% OTM 17.1 / 0.80 / -38.7, 10% OTM 21.0 / 0.86 /
  -42.4; QQQ puts sized by beta 0.78-0.96, DD not lower (picks fall on their own). fall5 0.45-0.94. All below unhedged 1.10.
Verdict: puts cost more than they save; cut drawdown by entry instead: half at the 10% dip, half at the 10% bounce off the low.

### Dip pick iteration: honest bounce, staged entries, placebo (2026-12-19)
`engine/experiments/topn_dip_iter.py`. Bug found: topn_dip_pick's "bounce" entry = 10% above the episode's FINAL low (hindsight). In 2022 it waited until 2023-01-23 (after the real bottom); tradable bounce (10% above running low) fired 2022-03-18 into the rest of the bear. Every "half dip + half bounce" DD cut was that lookahead.
- beta3 top 50 (13 QQQ 10% dips 2018+, Sharpe 2018-21 / 2022+): dip 38.5% Sh 1.10 DD -50.5 (1.49/0.89); dip+bo10 honest 28.3% Sh 1.01 DD -53.6 vs old hindsight 32.7% Sh 1.28 DD -28.0; dip+dd20 30.2% Sh 1.06 DD -53.6; dd10/15/20 thirds Sh 0.96; bo5/bo10/bo15 alone Sh 0.75/0.72/0.45.
- Same picture top 20/100 beta3, fall5 top 20 (dip Sh 1.06 DD -39.5 best DD), vol3 top 50. Staging/waiting never lowers DD (2022 keeps going down); it only cuts CAGR.
- Placebo (300 random k names from same top N, same timing): beta3 top 50 dip real 1.10 vs median 0.53, p 0.000; fall5 top 20 dip+bo10 1.05 vs 0.75, p 0.000. Pick rule is real vs random names (mostly a beta/vol bet).
- Halves: edge weaker 2022+ (beta3 dip 0.89 vs QQQ dips-only 0.63) but still above.
Verdict: buy all at the 10% dip, beta3 top 50 (or fall5 top 20 for lower DD). DD -40 to -50 is the price; no tradable entry split fixes it.

## 2026-12-19 SPXW 0DTE with real stop fills (ThetaData tick / 1 s) and the X 0DTE directional styles

Entries at mid (IBKR, liquid SPXW), stops as market orders at the ask/bid. IS <= 2023, OOS 2024+.
- `tick_stops.py`, break-even condor (`zerodte_breakeven_ic.py` IV=1m MID=entry): the 1-minute test filled stops at the next
  mark's ask, 0.67 pts over the stop on average; tick NBBO gives 0.10 (median 0.025). Stub quotes (2025-04-09 ask 1997)
  capped at the 1-min ask. Book with 1-min stops Sharpe 1.09 CAGR +19.8% DD -23%; with tick stops (+1 s) Sharpe 5.15
  (IS 5.03 / OOS 5.29) CAGR +107% DD -6.3%. Provisional: ignores intra-minute spikes the 1-min marks never saw, so
  stops missed there. `beic_1s.py` replays every condor on 1 s NBBO (IBKR double bid/ask trigger) to settle it; Dec 2026
  smoke test: stops per condor 0.71 (1 s) vs 0.61 (1 m), 1 s P&L -0.17 vs -0.34 pts/condor.
- `dale_iron_fly.py` FILL=trigger, mid entry: .4/1/.75 Sharpe 2.30 (IS 3.00 / OOS 1.82) CAGR +32.7% DD -15.9%, worst
  day -$4,884/lot, 87% of flies stopped. Trigger fills = stop price, so optimistic unless 1 s data confirms.
- `levitation.py` IV=1m MID: still refuted (best Sharpe 0.00). `zerodte.py --iv 1m --mid`: refuted (best tradeable
  ShpY 0.34).
- `zerodte_long.py`, buying 1-strike-OTM SPXW 0DTE calls/puts, 1347 days: ORB 5/15/30 (first 5-min close beyond the
  range) held to 15:55 Sharpe 0.11 / 0.19 / 0.28, OOS -0.05 / -0.17 / 0.09, DD -59 to -71%. 10/10 TP/SL is the worst
  exit everywhere (ORB Sharpe -4 to -6, EMA 9/21 cross -17.5 over 15.6k trades, account to zero): spread ~10% of an OTM
  premium. EMA 9/21 every exit negative. Refuted.
- `gex_gate.py`, BEIC (1-min stops) by prior close SPY GEX sign: every day Sharpe 1.09 (OOS 0.41); GEX>0 days (476) 1.52
  (IS 1.40 / OOS 1.67) DD -7.9%; GEX<0 (879) 0.24 (IS 1.36 / OOS -0.53). IS shows no split (1.40 vs 1.36): the gap is
  OOS only, so not a proven gate. Recheck on the 1 s book.
- Not built: debit spreads / 7-14 DTE butterflies at gamma walls (same bet as pinning.py, no edge), unusual flow (no feed).

### 2026-12-19 Both candidates levered with real LETFs (`candidates_lever.py`)
Actual QLD/TQQQ/SSO/UPRO daily returns (decay included), entry at the signal close, 2 bps a round trip.
A. Weak gap-up close + VIX up, hold 5 (2010+ | 2020+, idle cash at T-bill):
- QQQ 11.9% Sh 1.04 DD -12.1 (in 26%); QLD 21.5% / 0.97 / -23.6; TQQQ 30.7% / 0.97 / -33.9 | 2020+ 30.7% / 0.85.
- SPY 10.1% / 1.09 / -13.3; SSO 18.2% / 1.00 / -25.2; UPRO 26.0% / 0.98 / -35.9 | 2020+ 31.5% / 1.03 / -35.8.
- Pooled SPY/QQQ/IWM/DIA (capital split over active legs) 12.1% / 1.01 / -13.0, in 45%; QQQ/SPY legs 3x 22.3% / 0.95 / -28.8.
- vs QQQ B&H 17.9% / 0.90 / -35.1, SPY 13.6% / 0.83 / -33.7.
  -> signal in TQQQ/UPRO = B&H drawdown with +11-13 pts CAGR, 74% of the time in cash. Sharpe ~1.0, not above 1.1.
B. 10% QQQ dip, hold to the QQQ high (honest comparison for beta3, 2018+): QQQ+T-bill 17.5% / 0.91 / -29.6;
  QLD 29.9% / 0.86 / -55.8; TQQQ 38.2% / 0.85 / -74.8. beta3 top 50 38.5% / 1.10 / -50.5 beats both at lower DD:
  the pick adds Sharpe beyond plain leverage (13 episodes only).
