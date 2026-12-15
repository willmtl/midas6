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
