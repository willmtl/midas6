# Master idea index (all idea lists, global numbers 1-425)

Built 2026-12-27. Every idea in the five idea lists gets one global number, in list order:

| Source list | Local numbers | Global numbers |
|---|---|---|
| `new_ideas_2026-12-24.md` | 1-25 | 1-25 |
| `new_ideas_2026-12-25.md` | 1-100 | 26-125 |
| `new_ideas_2026-12-26.md` | 1-100 | 126-225 |
| `new_ideas_2026-12-26b.md` | 1-100 | 226-325 |
| `new_ideas_2026-12-27.md` | (global already) | 326-425 |

N = 325 ideas before this round (not 326): the 12-24 list has 25 ideas; its "Suggested first pass" and the 12-26b "Test first (ranked)" lists are summaries of ideas already counted and get no numbers.

Status legend: **tested-refuted** (tested, no gain, or measurement-only with no rule); **weak lead** (some gain but fails one of IS/OOS, n, or the no-margin main rejudge; watch or paper-follow); **positive** (passed; may still be paper-trade only); **fragile positive** (passes IS, OOS and without the top 10 days but on few episodes or a few big days; paper-trade only); **blocked** (data missing or untestable now); **pending (batch running)** (12-26b 68-100, being tested by another agent at the time of writing; update from its reports); **untested** (new 12-27 ideas). All report files are in `engine/reports/`.

Counts 1-325: tested-refuted 255 (incl. 1 too few trades), blocked 38, weak lead 25, fragile positive 4, positive 3; 326-425: untested 100.

Caveats: 12-25 #6, #28, #84, #87 beat the stack only on margin; `ideas100_rejudge.md` (no margin, main strategy) gave them weight 0, so read "weak lead" there as "refuted unless margin is allowed". 12-25 #8 is positive as a tax measurement only. 12-25 #90/#91 were tested only in proxy form (full versions blocked).

| Global # | Source | Local # | Idea | Status | Report | Note |
|---|---|---|---|---|---|---|
| 1 | 2026-12-24 | 1 | Fixed-premium strike | tested-refuted | ideas25_results.md | OOS Sharpe 0.40-0.55 vs 0.67 at every credit target |
| 2 | 2026-12-24 | 2 | Broken-wing put butterfly hedge | tested-refuted | ideas25_results.md | near free but no hedge |
| 3 | 2026-12-24 | 3 | Deep-ITM call replaces shares | tested-refuted | ideas25_results.md | extrinsic 111 bp; call minus shares -46.5 bp per 28d |
| 4 | 2026-12-24 | 4 | ITM 0.70-delta covered call | tested-refuted | ideas25_park.md | 0.60/0.70 lose CAGR and Sharpe IS and OOS |
| 5 | 2026-12-24 | 5 | Variance-swap VRP gate | tested-refuted | ideas25_results.md | terciles flip; OOS 0.27 vs 0.67 |
| 6 | 2026-12-24 | 6 | GARCH forecast vs implied | tested-refuted | ideas25_results.md | non-monotone terciles |
| 7 | 2026-12-24 | 7 | Hidden Markov regime | tested-refuted | ideas25_results.md | gated OOS Sharpe 0.03 |
| 8 | 2026-12-24 | 8 | CUSUM change-point pause | tested-refuted | ideas25_results.md | loses most P&L |
| 9 | 2026-12-24 | 9 | Vol-of-vol calendar gate | tested-refuted | ideas25_results.md | stack calendar gate 2.08 vs 2.17 |
| 10 | 2026-12-24 | 10 | Sticky-strike vs sticky-delta | tested-refuted | ideas25_results.md | measurement only; no rule |
| 11 | 2026-12-24 | 11 | Skew steepening entry | tested-refuted | ideas25_results.md | OOS Sharpe -0.03 |
| 12 | 2026-12-24 | 12 | Semivariance delta selector | tested-refuted | ideas25_results.md | OOS 0.54 vs 0.67 |
| 13 | 2026-12-24 | 13 | Half-Kelly per leg | tested-refuted | ideas25_results.md | just leverage; OOS 1.92 vs 2.17 |
| 14 | 2026-12-24 | 14 | Leg correlation / drawdown attribution | tested-refuted | ideas25_results.md | measurement; no cut |
| 15 | 2026-12-24 | 15 | Vol-managed stack (Moreira-Muir) | tested-refuted | ideas25_results.md | OOS 2.13-2.15 vs 2.17 |
| 16 | 2026-12-24 | 16 | Turbulence index gate | tested-refuted | ideas25_results.md | OOS Sharpe 0.44 |
| 17 | 2026-12-24 | 17 | Absorption ratio gate | tested-refuted | ideas25_results.md | non-monotone |
| 18 | 2026-12-24 | 18 | Weekend theta Friday vs Monday | tested-refuted | ideas25_results.md | Monday entry OOS 0.03; keep Friday |
| 19 | 2026-12-24 | 19 | Quarterly witching weeks | tested-refuted | ideas25_results.md | count only, n 27, no mechanism |
| 20 | 2026-12-24 | 20 | NDX reconstitution / special rebalance | tested-refuted | ideas25_results.md | n 7 events |
| 21 | 2026-12-24 | 21 | Leveraged-ETF close flow | tested-refuted | ideas25_results.md | OOS -5.2 bp |
| 22 | 2026-12-24 | 22 | Mega-cap earnings-cluster weeks | tested-refuted | ideas25_results.md | no rule; calendar gate 2.13 vs 2.17 |
| 23 | 2026-12-24 | 23 | Buyback-blackout share | tested-refuted | ideas25_results.md | degenerate terciles |
| 24 | 2026-12-24 | 24 | Meta-labeling wheel entries | tested-refuted | ideas25_results.md | OOS 0.44 vs 0.66 |
| 25 | 2026-12-24 | 25 | Conformal strike band | weak lead | ideas25_park.md | OOS 2.37 vs 2.24, IS worse; recheck mid-2027 |
| 26 | 2026-12-25 | 1 | Open-interest wall strike | weak lead | ideas100_01_14.md | put Sharpe 1.59 vs 1.42; stack splice 2.49 vs 2.48 |
| 27 | 2026-12-25 | 2 | Smile-residual strike | tested-refuted | ideas100_01_14.md | Sharpe 1.29 vs 1.42 |
| 28 | 2026-12-25 | 3 | Rotation by IV/RV rank | weak lead | ideas100_01_14.md | inconclusive: IS 2.16 < 2.43, OOS 3.10 |
| 29 | 2026-12-25 | 4 | QQQ-vs-SPY skew selector | tested-refuted | ideas100_01_14.md | Sharpe 0.92 vs 1.42 |
| 30 | 2026-12-25 | 5 | QQQ-vs-SPY term-slope selector | tested-refuted | ideas100_01_14.md | Sharpe 0.61 vs 1.42 |
| 31 | 2026-12-25 | 6 | SMH wheel sleeve | refuted (no margin) | ideas100c_margin_leads_proof.md | no-margin: leg 3.4 bp/day below the stack IS and OOS, 0 of 238 variants pass; margin-only (+1.47 CAGR / +0.02 Sharpe per 10%), fails lead-top10-out |
| 32 | 2026-12-25 | 7 | IBIT wheel sleeve | tested-refuted | ideas100_01_14.md | CAGR -5.09 |
| 33 | 2026-12-25 | 8 | NDX/XND index puts (tax) | positive | ideas100_01_14.md | tax only: after-tax CAGR 33.69 vs 28.51; XND liquidity unchecked |
| 34 | 2026-12-25 | 9 | Delta-hedged wheel put | tested-refuted | ideas100_01_14.md | Sharpe 1.32 vs 1.42 |
| 35 | 2026-12-25 | 10 | SPY put spread hedge | tested-refuted | ideas100_01_14.md | stack Sharpe 1.48 vs 2.42 |
| 36 | 2026-12-25 | 11 | SMH put spread hedge | tested-refuted | ideas100_01_14.md | stack Sharpe 1.50 vs 2.42 |
| 37 | 2026-12-25 | 12 | Spot-up/vol-up gate | tested-refuted | ideas100_01_14.md | 2.03 vs 2.36 |
| 38 | 2026-12-25 | 13 | VRP seasonality | tested-refuted | ideas100_01_14.md | month medians flip |
| 39 | 2026-12-25 | 14 | Portfolio-margin sizing | tested-refuted | ideas100_01_14.md | DD doubles, no Sharpe gain |
| 40 | 2026-12-25 | 15 | Hierarchical risk parity | tested-refuted | ideas100_15_20.md | 2.29 vs 2.36 |
| 41 | 2026-12-25 | 16 | CPPI on the stack | tested-refuted | ideas100_15_20.md | loses to constant leverage |
| 42 | 2026-12-25 | 17 | Stack equity-curve filter | tested-refuted | ideas100_15_20.md | whipsaw beats saved DD |
| 43 | 2026-12-25 | 18 | Leg losing-streak pause | tested-refuted | ideas100_15_20.md | pauses skip rebounds |
| 44 | 2026-12-25 | 19 | Margin-requirement change events | blocked | ideas100_15_20.md | no margin-notice history |
| 45 | 2026-12-25 | 20 | Rebalancing tolerance bands | tested-refuted | ideas100_15_20.md | no band beats never-rebalance |
| 46 | 2026-12-25 | 21 | Home-made economic surprise index | tested-refuted | ideas100_21_36.md | below control |
| 47 | 2026-12-25 | 22 | GDPNow revisions | tested-refuted | ideas100_37_48.md | 2.38 = control |
| 48 | 2026-12-25 | 23 | Sahm rule / recession probability | tested-refuted | ideas100_21_36.md | 2 events |
| 49 | 2026-12-25 | 24 | SLOOS tightening | tested-refuted | ideas100_21_36.md | below control |
| 50 | 2026-12-25 | 25 | Bank reserves weekly change | tested-refuted | ideas100_21_36.md | below control |
| 51 | 2026-12-25 | 26 | Discount-window spikes | tested-refuted | ideas100_21_36.md | 2.20 vs 2.38 |
| 52 | 2026-12-25 | 27 | ACM term premium | tested-refuted | ideas100_21_36.md | Kim-Wright proxy; refuted |
| 53 | 2026-12-25 | 28 | Lumber momentum to homebuilders | refuted | ideas100c_margin_leads_proof.md | no-margin: leg minus stack OOS -7.1 bp/day, 0 of 128 pass; margin +1.7 CAGR / ~0 Sharpe per 10% |
| 54 | 2026-12-25 | 29 | Baltic Dry to EEM | tested-refuted | ideas100_21_36.md | timed Sharpe 0.25 |
| 55 | 2026-12-25 | 30 | OPEC+ meeting days | blocked | ideas100_21_36.md | no meeting-date history |
| 56 | 2026-12-25 | 31 | EIA gas storage to UNG | tested-refuted | ideas100_21_36.md | sign flips IS vs OOS |
| 57 | 2026-12-25 | 32 | NOAA degree days | blocked | ideas100_21_36.md | NOAA data not on disk |
| 58 | 2026-12-25 | 33 | FX vol spike gate | tested-refuted | ideas100_21_36.md | ties control |
| 59 | 2026-12-25 | 34 | Korea exports to SMH | tested-refuted | ideas100_21_36.md | 0.52 vs hold 0.88 |
| 60 | 2026-12-25 | 35 | Japan MoF flows to EWJ | blocked | ideas100_21_36.md | MoF CSV not fetched |
| 61 | 2026-12-25 | 36 | Stock-bond correlation gate | tested-refuted | ideas100_21_36b.md | CAGR below control |
| 62 | 2026-12-25 | 37 | Quarter-end window dressing | tested-refuted | ideas100_37_48.md | OOS -2.19% |
| 63 | 2026-12-25 | 38 | Bank earnings kickoff tone | tested-refuted | ideas100_37_48.md | ties control |
| 64 | 2026-12-25 | 39 | European close reversal | tested-refuted | ideas100_37_48.md | flips sign |
| 65 | 2026-12-25 | 40 | Friday afternoon drift | tested-refuted | ideas100_37_48.md | decayed |
| 66 | 2026-12-25 | 41 | Fed communication days | tested-refuted | ideas100_37_48.md | no premium |
| 67 | 2026-12-25 | 42 | MSCI review effective dates | tested-refuted | ideas100_37_48.md | OOS gone |
| 68 | 2026-12-25 | 43 | S&P 500 deletions rebound | blocked | ideas100_37_48.md | no deletion history |
| 69 | 2026-12-25 | 44 | IPO quiet-period end | tested-refuted | ideas100_37_48.md | OOS -0.05% |
| 70 | 2026-12-25 | 45 | IPO first anniversary | tested-refuted | ideas100_37_48.md | drop; buy-only filter at most |
| 71 | 2026-12-25 | 46 | Uplisting / exchange transfers | blocked | ideas100_37_48.md | no announcement history |
| 72 | 2026-12-25 | 47 | Sell-side conference presenters | blocked | ideas100_37_48.md | no presenter history |
| 73 | 2026-12-25 | 48 | CME/IBIT weekend gap | tested-refuted | ideas100_37_48.md | n 51, fat left tail |
| 74 | 2026-12-25 | 49 | Cyber breach 8-K 1.05 | tested-refuted | ideas100_49_60.md | drifts down |
| 75 | 2026-12-25 | 50 | Securities class action | tested-refuted | ideas100_49_60.md | no rebound |
| 76 | 2026-12-25 | 51 | Convertible pricing-day dip | tested-refuted | ideas100_49_60.md | inconsistent |
| 77 | 2026-12-25 | 52 | Guidance raise without beat | tested-refuted | ideas100_49_60.md | lags controls |
| 78 | 2026-12-25 | 53 | AI-mention intensity | blocked | ideas100_49_60.md | 8-K exhibit text not fetched |
| 79 | 2026-12-25 | 54 | Director resignation 8-K | tested-refuted | ideas100_49_60.md | avoid filter at most |
| 80 | 2026-12-25 | 55 | Insider share pledging | tested-refuted | ideas100_sec_events.md | t -0.7 |
| 81 | 2026-12-25 | 56 | MSTR mNAV switch | weak lead | ideas100_sec_events.md | 43.8%/0.80 vs MSTR 31.4%/0.72; 45 months |
| 82 | 2026-12-25 | 57 | Rising-star upgrades | blocked | ideas100_49_60.md | ratings data paid |
| 83 | 2026-12-25 | 58 | Founder-led tilt | blocked | ideas100_49_60.md | founder flag not built |
| 84 | 2026-12-25 | 59 | Beneish M-score avoid | tested-refuted | ideas100_sec_factors.md | flagged names do not lag |
| 85 | 2026-12-25 | 60 | R&D-capitalised value | tested-refuted | ideas100_sec_factors.md | OOS -0.29 |
| 86 | 2026-12-25 | 61 | Quality minus junk | tested-refuted | ideas100_sec_factors.md | -0.01%/mo |
| 87 | 2026-12-25 | 62 | Asset growth (low leg) | tested-refuted | ideas100_sec_factors.md | ex best 10 -0.12 |
| 88 | 2026-12-25 | 63 | Net-net (NCAV) | tested-refuted | ideas100_sec_factors.md | tail-driven; DD -72.7 |
| 89 | 2026-12-25 | 64 | Acquirer's multiple | tested-refuted | ideas100_sec_factors.md | Sharpe 0.56 vs 0.82 |
| 90 | 2026-12-25 | 65 | Dogs of the Dow | tested-refuted | ideas100_unblocked_macro.md | beats DIA 3 of 7 years |
| 91 | 2026-12-25 | 66 | Analyst neglect | blocked | ideas100_sec_blocked_66_67.md | no analyst coverage data |
| 92 | 2026-12-25 | 67 | Headcount growth | blocked | ideas100_sec_blocked_66_67.md | tag not in XBRL frames |
| 93 | 2026-12-25 | 68 | Lobbying spend | blocked | ideas100_61_100.md | LDA spend data not fetched |
| 94 | 2026-12-25 | 69 | Tax-refund season | tested-refuted | ideas100_unblocked_macro.md | every sleeve lowers stack |
| 95 | 2026-12-25 | 70 | Stocktwits volume / bull ratio | blocked | ideas100_61_100.md | API history unavailable |
| 96 | 2026-12-25 | 71 | Robinhood popularity | blocked | ideas100_61_100.md | dump unavailable |
| 97 | 2026-12-25 | 72 | App downloads / web traffic | blocked | ideas100_61_100.md | paid data |
| 98 | 2026-12-25 | 73 | BDC NAV discount | tested-refuted | ideas100_sec_events.md | -0.21%/mo |
| 99 | 2026-12-25 | 74 | Port imports to XRT | tested-refuted | ideas100_unblocked_macro.md | OOS below stack |
| 100 | 2026-12-25 | 75 | Ichimoku cloud gate | tested-refuted | ideas100_61_100.md | 2.28 vs 2.41 |
| 101 | 2026-12-25 | 76 | NDX new highs minus lows | tested-refuted | ideas100_61_100.md | 2.28 vs 2.38 |
| 102 | 2026-12-25 | 77 | QQQ option volume spike | tested-refuted | ideas100_unblocked_macro.md | terciles flip |
| 103 | 2026-12-25 | 78 | Parabolic SAR TQQQ | tested-refuted | ideas100_61_100.md | OOS CAGR -1.4% |
| 104 | 2026-12-25 | 79 | Aroon trend filter | tested-refuted | ideas100_61_100.md | below 2.30 |
| 105 | 2026-12-25 | 80 | Efficiency-ratio allocator | tested-refuted | ideas100_61_100.md | 2.15 vs 2.45 |
| 106 | 2026-12-25 | 81 | Semiconductor billings (WSTS) | blocked | ideas100_61_100.md | paid data |
| 107 | 2026-12-25 | 82 | Gasoline demand to refiners / XLY | tested-refuted | ideas100_unblocked_macro.md | flips IS/OOS |
| 108 | 2026-12-25 | 83 | Cocoa to HSY / MDLZ | tested-refuted | ideas100_61_100.md | no sleeve beats stack |
| 109 | 2026-12-25 | 84 | Egg prices to CALM | fragile (margin only) | ideas100c_margin_leads_proof.md | no-margin 0 of 128 pass (leg minus stack IS -1.2 bp/day); 5-10% margin passes all tests, 6 episodes; paper-trade |
| 110 | 2026-12-25 | 85 | Coffee to SBUX | tested-refuted | ideas100_61_100.md | no sleeve beats stack |
| 111 | 2026-12-25 | 86 | Cass freight to transports | tested-refuted | ideas100_61_100.md | no gain |
| 112 | 2026-12-25 | 87 | ETH/BTC rotation | refuted (as rotation) | ideas100c_margin_leads_proof.md | ETH switch -1.2 bp/day OOS, plain ETH beats it; best no-margin fails lead-top10-out; extra crypto beta |
| 113 | 2026-12-25 | 88 | Kalshi CPI vs implied move | tested-refuted | ideas100b_25-88-90_26-82_kalshi.md | median -38.7% vs straddle -32.2% |
| 114 | 2026-12-25 | 89 | Kalshi index range vs 0DTE | blocked | ideas100b_25-88-90_26-82_kalshi.md | KXINX / KXNASDAQ100 not fetched |
| 115 | 2026-12-25 | 90 | Kalshi temperature vs NOAA | tested-refuted | ideas100b_25-88-90_26-82_kalshi.md | market-only version refuted; NOAA version blocked |
| 116 | 2026-12-25 | 91 | Polymarket Fed odds vs futures | tested-refuted | ideas100b_79_80_83_85_91_polymarket_signals.md | proxy refuted; futures version blocked |
| 117 | 2026-12-25 | 92 | Polymarket favorite-longshot | tested-refuted | ideas100b_92_81_86_87_polymarket_markets.md | edge -3.65c |
| 118 | 2026-12-25 | 93 | Binance listing drift | tested-refuted | ideas100b_93_binance_listings.md | 7d median -12.6% IS |
| 119 | 2026-12-25 | 94 | ICI weekly fund flows | tested-refuted | ideas100_unblocked_macro.md | lowers stack |
| 120 | 2026-12-25 | 95 | Polymarket book imbalance (BTC) | blocked | ideas100_61_100.md | recorder only from 2026-12-24 |
| 121 | 2026-12-25 | 96 | Deribit risk reversal to IBIT spreads | tested-refuted | ideas100b_96_deribit_risk_reversal.md | halves flip |
| 122 | 2026-12-25 | 97 | CPI component surprise | weak lead | ideas100_unblocked_macro.md | core CPI miss to VNQ: IS n 11, OOS n 12 |
| 123 | 2026-12-25 | 98 | Semi inventory days to SMH | tested-refuted | ideas100_sec_events.md | 10.0%/0.60 vs hold 27.8%/0.97 |
| 124 | 2026-12-25 | 99 | GPU rental prices | blocked | ideas100_61_100.md | history too short |
| 125 | 2026-12-25 | 100 | TIC foreign Treasury buying | tested-refuted | ideas100_unblocked_macro.md | cuts CAGR |
| 126 | 2026-12-26 | 1 | Theta-per-day expiry picker | tested-refuted | ideas100b_01_02_stack.md | standalone lead; inside the live stack 29.2 / 1.53 vs 37.0 / 1.92 |
| 127 | 2026-12-26 | 2 | Intraday implied-volatility spike entry | tested-refuted | ideas100b_02_ivspike.md | 11:00 Friday put also refuted in the stack (34.5 / 1.79) |
| 128 | 2026-12-26 | 3 | Thursday close-out of the weekly put | tested-refuted | ideas100b_03_04.md | 7.19 vs 8.38 CAGR |
| 129 | 2026-12-26 | 4 | Event-free vs event-spanning expiry | tested-refuted | ideas100b_03_04.md | same credit per day; 7.31 vs 8.38 |
| 130 | 2026-12-26 | 5 | Component put basket vs index put | weak lead | ideas100b_05_basket.md | 8.97 / 1.32 vs 8.21 / 1.23; OOS better, IS worse |
| 131 | 2026-12-26 | 6 | Ratio put calendar as the crash hedge | tested-refuted | ideas100b_06_ratio_cal.md | loses in crashes |
| 132 | 2026-12-26 | 7 | Long call calendar as the bull leg | tested-refuted | ideas100b_07_callcal.md | worse than the bull call |
| 133 | 2026-12-26 | 8 | Call-skew-picked bull call deltas | tested-refuted | ideas100b_08_skewpick.md | no OOS gain |
| 134 | 2026-12-26 | 9 | Bull call delta reset | tested-refuted | ideas100b_09_reset.md | reset worse than hold |
| 135 | 2026-12-26 | 10 | Post-FOMC afternoon put sale | tested-refuted | ideas100b_10_fomc.md | no gain per event |
| 136 | 2026-12-26 | 11 | Opex-week vanna drift with shares | tested-refuted | ideas100b_11_vanna.md | no expiry-week edge |
| 137 | 2026-12-26 | 12 | TQQQ cash-secured put at matched tail risk | tested-refuted | ideas100b_12_tqqq.md | about half the credit per unit of tail |
| 138 | 2026-12-26 | 13 | Assigned-shares exit on the noise-band sell | tested-refuted | ideas100b_13_nbexit.md | locks in losses, reassigned |
| 139 | 2026-12-26 | 14 | Cross-underlying double calendar | tested-refuted | ideas100b_14_xcal.md | worse than the QQQ double calendar |
| 140 | 2026-12-26 | 15 | Risk-neutral skewness and kurtosis gate | tested-refuted | ideas100b_15_16_rn_moments.md | terciles not ordered in both halves |
| 141 | 2026-12-26 | 16 | Martin SVIX expected-return bound | tested-refuted | ideas100b_15_16_rn_moments.md | no mix gain |
| 142 | 2026-12-26 | 17 | Jump-variation gate | weak lead | ideas100b_17_jump_variation.md | 53.1 / 2.98, OOS 45.9 / 2.82; CAGR lower |
| 143 | 2026-12-26 | 18 | Jobless-claims trend regime | weak lead | ideas100b_18_22_macro.md | 57.9 / 3.04, OOS 52.3 / 2.97; 10 episodes, CAGR lower |
| 144 | 2026-12-26 | 19 | NY Fed Weekly Economic Index momentum | tested-refuted | ideas100b_18_22_macro.md | regime split fails |
| 145 | 2026-12-26 | 20 | Money-market fund asset surge | tested-refuted | ideas100b_18_22_macro.md | no forward edge |
| 146 | 2026-12-26 | 21 | QQQ creations and redemptions | blocked | ideas100b_21_23_blocked.md | no QQQ shares-outstanding history |
| 147 | 2026-12-26 | 22 | Bank credit growth regime (H.8) | tested-refuted | ideas100b_18_22_macro.md | regime split fails |
| 148 | 2026-12-26 | 23 | Bottom-up Nasdaq-100 earnings growth | tested-refuted | ideas100b_sec_macro.md | IS works, OOS reverses |
| 149 | 2026-12-26 | 24 | Withheld-tax nowcast | tested-refuted | ideas100b_24_25_treasury.md | no regime edge |
| 150 | 2026-12-26 | 25 | Liquidity-drain days | weak lead | ideas100b_24_25_treasury.md | day after tax date 67.6 / 3.00, only at 2 bp cost |
| 151 | 2026-12-26 | 26 | Exponentiated-gradient online weights | tested-refuted | ideas100b_26_31_alloc.md | worse than IS-fit weights |
| 152 | 2026-12-26 | 27 | James-Stein shrinkage of the mix weights | tested-refuted | ideas100b_26_31_alloc.md | no OOS gain |
| 153 | 2026-12-26 | 28 | Maximum-diversification weights | tested-refuted | ideas100b_26_31_alloc.md | no OOS gain |
| 154 | 2026-12-26 | 29 | CVaR-constrained fit | weak lead | ideas100b_26_31_alloc.md | 55.6 / 3.06: defensive point on the same frontier |
| 155 | 2026-12-26 | 30 | Quarterly profit ratchet | tested-refuted | ideas100b_26_31_alloc.md | no gain |
| 156 | 2026-12-26 | 31 | Overlay correlation spike cut | tested-refuted | ideas100b_26_31_alloc.md | no tail gain |
| 157 | 2026-12-26 | 32 | Crude-oil implied-volatility spike gate | tested-refuted | ideas100b_32_40_cross.md | no stack tail gain |
| 158 | 2026-12-26 | 33 | Gold implied-volatility lead | tested-refuted | ideas100b_32_40_cross.md | no forward edge |
| 159 | 2026-12-26 | 34 | Japanese 10-year yield jump gate | tested-refuted | ideas100b_32_40_cross.md | few episodes, no gain |
| 160 | 2026-12-26 | 35 | Semis-vs-software tilt of the shares slice | tested-refuted | ideas100b_32_40_cross.md | fails in main |
| 161 | 2026-12-26 | 36 | European bank stress lead | tested-refuted | ideas100b_32_40_cross.md | false alarms |
| 162 | 2026-12-26 | 37 | Foreign net purchases of US equities (TIC) | tested-refuted | ideas100b_32_40_cross.md | monthly regime fails |
| 163 | 2026-12-26 | 38 | Bitcoin-leads-Nasdaq breakout | tested-refuted | ideas100b_32_40_cross.md | halves disagree |
| 164 | 2026-12-26 | 39 | Asian tech currencies | tested-refuted | ideas100b_32_40_cross.md | too rare |
| 165 | 2026-12-26 | 40 | Safe-haven bid gate (JPY and CHF) | tested-refuted | ideas100b_32_40_cross.md | no calendar P&L gain |
| 166 | 2026-12-26 | 41 | Deribit put/call volume ratio | tested-refuted | ideas100b_41_45_51_deribit.md | sign flips between halves |
| 167 | 2026-12-26 | 42 | Deribit block call buying | tested-refuted | ideas100b_41_45_51_deribit.md | no 7-day edge |
| 168 | 2026-12-26 | 43 | Deribit term-structure inversion buy | tested-refuted | ideas100b_41_45_51_deribit.md | 9 episodes, mixed |
| 169 | 2026-12-26 | 44 | Deribit quarterly expiry drift | tested-refuted | ideas100b_41_45_51_deribit.md | drift flips OOS |
| 170 | 2026-12-26 | 45 | BTC volatility risk premium sizing | tested-refuted | ideas100b_41_45_51_deribit.md | top tercile IS worst, OOS best |
| 171 | 2026-12-26 | 46 | Binance listing count as froth gate | tested-refuted | ideas100b_46_52_crypto.md | OOS n 2 |
| 172 | 2026-12-26 | 47 | IBIT covered call on the BTC sleeve | positive | ideas100c_00_baseline_rechecks.md | OOS only: +1.1 CAGR / +0.05 Sharpe, IS tie; paper-trade lead |
| 173 | 2026-12-26 | 48 | Spot-BTC ETF creation flow | blocked | ideas100b_46_52_crypto.md | needs IBIT daily shares outstanding |
| 174 | 2026-12-26 | 49 | BTC hour-of-day entry | tested-refuted | ideas100b_46_52_crypto.md | IS best hour fails OOS |
| 175 | 2026-12-26 | 50 | Bitcoin miner equities lead | tested-refuted | ideas100b_46_52_crypto.md | terciles not ordered |
| 176 | 2026-12-26 | 51 | Far-OTM call open interest as froth exit | tested-refuted | ideas100b_41_45_51_deribit.md | gain is a weighting artifact; OI history paid |
| 177 | 2026-12-26 | 52 | BTC on US CPI days | tested-refuted | ideas100b_46_52_crypto.md | no gate value |
| 178 | 2026-12-26 | 53 | Billings growth minus revenue growth | tested-refuted | ideas100b_sec_fetched.md | no excess return |
| 179 | 2026-12-26 | 54 | Remaining performance obligation acceleration | tested-refuted | ideas100b_sec_fetched.md | no excess return |
| 180 | 2026-12-26 | 55 | Stock-compensation-adjusted FCF yield | tested-refuted | ideas100b_sec_fetched.md | no excess return |
| 181 | 2026-12-26 | 56 | Operating leverage | tested-refuted | ideas100b_sec_factors.md | no excess return |
| 182 | 2026-12-26 | 57 | Effective tax rate drop avoid filter | tested-refuted | ideas100b_sec_factors.md | filter fails |
| 183 | 2026-12-26 | 58 | Goodwill impairment kitchen sink | tested-refuted | ideas100b_sec_fetched.md | no drift |
| 184 | 2026-12-26 | 59 | Interest coverage in rising-rate regimes | tested-refuted | ideas100b_sec_factors.md | filter fails |
| 185 | 2026-12-26 | 60 | Days-sales-outstanding jump | weak lead | ideas100b_sec_factors.md | avoid refuted; flagged names long +0.38%/month, t 2.4 |
| 186 | 2026-12-26 | 61 | Capex-to-depreciation harvest | tested-refuted | ideas100b_sec_fetched.md | no excess return |
| 187 | 2026-12-26 | 62 | Gross-margin stability | tested-refuted | ideas100b_sec_factors.md | no excess return |
| 188 | 2026-12-26 | 63 | R&D jump | weak lead | ideas100b_sec_factors.md | +0.42%/month, t 2.7, OOS +0.83 |
| 189 | 2026-12-26 | 64 | Net operating assets (low leg) | weak lead | ideas100b_sec_factors.md | +0.17%/month, t 1.6; ex best 10 months +0.03 |
| 190 | 2026-12-26 | 65 | Cash-based operating profitability | tested-refuted | ideas100b_sec_factors.md | no excess return |
| 191 | 2026-12-26 | 66 | Diluted-vs-basic share gap | weak lead | ideas100b_sec_fetched.md | long side +0.26%/month t 2.6, OOS t 0.7 |
| 192 | 2026-12-26 | 67 | Late 10-Q vs own history | tested-refuted | ideas100b_sec_late10q.md | no edge |
| 193 | 2026-12-26 | 68 | Fundamentally weighted Nasdaq-100 | tested-refuted | ideas100b_sec_macro.md | lower drawdown only |
| 194 | 2026-12-26 | 69 | Dow additions and deletions | tested-refuted | ideas100b_69_dow.md | no drift |
| 195 | 2026-12-26 | 70 | Product-launch keynotes | weak lead | ideas100b_70_keynotes.md | straddle sale realized/implied 0.70 vs 0.91; OOS n 6 |
| 196 | 2026-12-26 | 71 | Social Security payment Wednesdays | tested-refuted | ideas100b_71_ss_wednesdays.md | no effect |
| 197 | 2026-12-26 | 72 | Dividend initiations | tested-refuted | ideas100b_72_div_initiations.md | no drift vs controls |
| 198 | 2026-12-26 | 73 | Negative pre-announcement count | tested-refuted | ideas100b_73_preannouncements.md | gate fails |
| 199 | 2026-12-26 | 74 | Year-end bank balance-sheet window | tested-refuted | ideas100b_74_yearend_window.md | no effect |
| 200 | 2026-12-26 | 75 | Hedge-fund crowding from 13F | blocked | ideas100b_75_13f_crowding.md | needs 13F + ADV bulk data |
| 201 | 2026-12-26 | 76 | Fed speech blackout window | tested-refuted | ideas100b_76_fed_blackout.md | no in/out difference |
| 202 | 2026-12-26 | 77 | China Golden Week | tested-refuted | ideas100b_77_golden_week.md | no per-year edge |
| 203 | 2026-12-26 | 78 | 10b5-1 plan adoptions | tested-refuted | ideas100b_78_10b51_plans.md | no drift |
| 204 | 2026-12-26 | 79 | Polymarket recession odds as stack gate | tested-refuted | ideas100b_79_80_83_85_91_polymarket_signals.md | 2 episodes; OOS 55.3 -> 53.8 |
| 205 | 2026-12-26 | 80 | Policy odds swings -> sector ETFs | tested-refuted | ideas100b_79_80_83_85_91_polymarket_signals.md | 3 swing days |
| 206 | 2026-12-26 | 81 | Prediction-market category calibration | weak lead | ideas100b_92_81_86_87_polymarket_markets.md | sports only, selection-bias caveat |
| 207 | 2026-12-26 | 82 | Kalshi CPI mean vs consensus | tested-refuted | ideas100b_25-88-90_26-82_kalshi.md | TLT median -0.11%, n 22 |
| 208 | 2026-12-26 | 83 | Tariff odds gate | tested-refuted | ideas100b_79_80_83_85_91_polymarket_signals.md | OOS 55.3 -> 48.0 |
| 209 | 2026-12-26 | 84 | Kalshi year-end index range vs options | blocked | ideas100b_25-88-90_26-82_kalshi.md | KXINX / KXNASDAQ100 not fetched |
| 210 | 2026-12-26 | 85 | Prediction-market uncertainty index | tested-refuted | ideas100b_79_80_83_85_91_polymarket_signals.md | 67.3 -> 60.9 CAGR |
| 211 | 2026-12-26 | 86 | Late-market momentum | tested-refuted | ideas100b_92_81_86_87_polymarket_markets.md | both directions negative |
| 212 | 2026-12-26 | 87 | Earnings markets vs implied move | tested-refuted | ideas100b_92_81_86_87_polymarket_markets.md | spread median -79% |
| 213 | 2026-12-26 | 88 | First-hour range sets the put delta | tested-refuted | ideas100b_88_first_hour_delta.md | no gain vs fixed 0.20 |
| 214 | 2026-12-26 | 89 | Intraday option-volume bursts | blocked | ideas100b_89_option_volume_bursts.md | needs 1-minute option bars |
| 215 | 2026-12-26 | 90 | Fear-price divergence at 11:00 | tested-refuted | ideas100b_90_fear_divergence.md | no IS/OOS edge |
| 216 | 2026-12-26 | 91 | Monday-morning dip buy | tested-refuted | ideas100b_91_monday_dip.md | no edge vs weekday control |
| 217 | 2026-12-26 | 92 | Top-20 intraday breadth | tested-refuted | ideas100b_92_top20_breadth.md | no last-30-minute edge |
| 218 | 2026-12-26 | 93 | IBIT opening premium/discount to BTC | tested-refuted | ideas100b_93_ibit_premium.md | no edge net of spread |
| 219 | 2026-12-26 | 94 | Software job postings | tested-refuted | ideas100b_94_software_postings.md | regime fails |
| 220 | 2026-12-26 | 95 | Container freight rates | tested-refuted | ideas100b_95_freight_rates.md | no 20-day edge |
| 221 | 2026-12-26 | 96 | Bond fund outflow streaks | weak lead | ideas100b_96_bond_outflow_streaks.md | HYG 20d +2.4% vs +0.6%; n 8 pre-2020, 3 after |
| 222 | 2026-12-26 | 97 | Defense vendor payments | tested-refuted | ideas100b_97_defense_payments.md | no ITA edge |
| 223 | 2026-12-26 | 98 | Customs deposits | tested-refuted | ideas100b_98_customs_receipts.md | no 20-day edge |
| 224 | 2026-12-26 | 99 | Strategic Petroleum Reserve releases | weak lead | ideas100b_99_spr_releases.md | XLE minus SPY 20d 5/7 positive, median +3.8% |
| 225 | 2026-12-26 | 100 | First-time lobbying registrants | tested-refuted | ideas100b_100_first_lobbying.md | no drift vs controls |
| 226 | 2026-12-26b | 1 | Intraweek second put after a dip | tested-refuted | ideas100c_01_10_12_15_30_31_overlays.md | gain was the stack cut (control passes too); 134% use |
| 227 | 2026-12-26b | 2 | Half-size put in the earnings window | tested-refuted | ideas100c_02_05_07_09_13_14_16_stack_variants.md | OOS -4.1 CAGR |
| 228 | 2026-12-26b | 3 | Same-strike roll-out instead of assignment | tested-refuted | ideas100c_67_03_stack_variants.md | IS -5.4 CAGR, 7 rolls |
| 229 | 2026-12-26b | 4 | Limit-order ladder 15:40-15:50 | tested-refuted | ideas100c_04_06_08_11_execution.md | median +0.15 bp, under the 0.5 bp line |
| 230 | 2026-12-26b | 5 | Pullback-depth put delta | tested-refuted | ideas100c_02_05_07_09_13_14_16_stack_variants.md | IS -2.2 CAGR |
| 231 | 2026-12-26b | 6 | Put-call parity fill switch | tested-refuted | ideas100c_04_06_08_11_execution.md | synthetic never pays (-2.2 bp median) |
| 232 | 2026-12-26b | 7 | Wide-spread Friday delay | tested-refuted | ideas100c_02_05_07_09_13_14_16_stack_variants.md | IS -6.9 CAGR |
| 233 | 2026-12-26b | 8 | Expiry pin exit | tested-refuted | ideas100c_04_06_08_11_execution.md | 3 cases in 6.8 years |
| 234 | 2026-12-26b | 9 | Put delta tied to the stack's share | tested-refuted | ideas100c_02_05_07_09_13_14_16_stack_variants.md | IS -1.0, OOS -1.8 CAGR |
| 235 | 2026-12-26b | 10 | Covered strangle while assigned | tested-refuted | ideas100c_01_10_12_15_30_31_overlays.md | worst -1.63% of equity, 148% use |
| 236 | 2026-12-26b | 11 | Ex-dividend early-assignment guard | tested-refuted | ideas100c_04_06_08_11_execution.md | 0 at risk |
| 237 | 2026-12-26b | 12 | Assigned-shares beta netting | tested-refuted | ideas100c_01_10_12_15_30_31_overlays.md | 10 trades, IS -0.6 / OOS -0.6 |
| 238 | 2026-12-26b | 13 | Re-buy the put spread on a volatility crush | tested-refuted | ideas100c_02_05_07_09_13_14_16_stack_variants.md | -1.2 / -1.0 CAGR |
| 239 | 2026-12-26b | 14 | Staged take-profit | tested-refuted | ideas100c_02_05_07_09_13_14_16_stack_variants.md | -1.9 / -0.5 CAGR |
| 240 | 2026-12-26b | 15 | Hedge payoff to the cheapest overlay | tested-refuted | ideas100c_01_10_12_15_30_31_overlays.md | 13 events, IS -0.1 |
| 241 | 2026-12-26b | 16 | Asymmetric double calendar | weak lead | ideas100c_02_05_07_09_13_14_16_stack_variants.md | call side 0.125: 61.4 / 2.70 / -12.8; OOS +0.1; paper only |
| 242 | 2026-12-26b | 17 | IBIT covered-call delta by DVOL | tested-refuted | ideas100c_20_17_40_crypto.md | OOS -0.3 vs fixed 0.20 |
| 243 | 2026-12-26b | 18 | No IBIT call near a breakout | tested-refuted | ideas100c_18_19_21_23_24_ibit_calls.md | OOS -1.1 vs the call lead |
| 244 | 2026-12-26b | 19 | Monthly 0.15 vs weekly 0.20 IBIT call | tested-refuted | ideas100c_18_19_21_23_24_ibit_calls.md | OOS -0.4 |
| 245 | 2026-12-26b | 20 | Covered call on the BTC capitulation sleeve | blocked | ideas100c_20_17_40_crypto.md | 1 call since IBIT options; untestable |
| 246 | 2026-12-26b | 21 | Which BTC slice to overwrite | tested-refuted | ideas100c_18_19_21_23_24_ibit_calls.md | one leg only -0.7 / -0.5; keep both |
| 247 | 2026-12-26b | 22 | IBIT call at 09:45 after an overnight jump | refuted (too few trades) | ideas100c_22_ibit_call_timing.md | credit +10% on BTC > +3% mornings but 8 Fridays / 2 lead weeks, stack 60.9 / 2.68 unchanged; any pre-close sale beats 15:50 by +3-8 bp median (execution note) |
| 248 | 2026-12-26b | 23 | IBIT call only when IV rich to DVOL | tested-refuted | ideas100c_18_19_21_23_24_ibit_calls.md | 2 calls, OOS -0.9 |
| 249 | 2026-12-26b | 24 | IBIT expiry around weekends | tested-refuted | ideas100c_18_19_21_23_24_ibit_calls.md | Friday sale beats Monday by 11 bp/week; keep |
| 250 | 2026-12-26b | 25 | ETHA covered call | blocked | ideas100c_22_25_26_27_28_29_blocked.md | no ETHA chains, no ETH sleeve |
| 251 | 2026-12-26b | 26 | GLD covered call on the GLD sleeve | blocked | ideas100c_22_25_26_27_28_29_blocked.md | GLD sleeve not in main (margin) |
| 252 | 2026-12-26b | 27 | GLD sleeve via cash-secured put | blocked | ideas100c_22_25_26_27_28_29_blocked.md | GLD sleeve not in main |
| 253 | 2026-12-26b | 28 | CALM covered call | blocked | ideas100c_22_25_26_27_28_29_blocked.md | no CALM chains |
| 254 | 2026-12-26b | 29 | CALM entry via cash-secured put | blocked | ideas100c_22_25_26_27_28_29_blocked.md | no CALM chains; sleeve needs margin |
| 255 | 2026-12-26b | 30 | Bull call financed by a 0.10-delta put | tested-refuted | ideas100c_01_10_12_15_30_31_overlays.md | x0.1 / x0.3 slightly negative |
| 256 | 2026-12-26b | 31 | Hedge on the overlays-x0.5 trigger | tested-refuted | ideas100c_01_10_12_15_30_31_overlays.md | 17 hedges, gain all 2020, OOS -0.2 |
| 257 | 2026-12-26b | 32 | GLD calls instead of GLD shares | tested-refuted | ideas100c_32_gld_calls.md | IS -9.8 CAGR |
| 258 | 2026-12-26b | 33 | TLT calls on negative stock-bond correlation | tested-refuted | ideas100c_33_39_hedges.md | 4 buys, all 2020 |
| 259 | 2026-12-26b | 34 | Drawdown-triggered QQQ put | tested-refuted | ideas100c_33_39_hedges.md | -1.2 to -2.5 CAGR both halves |
| 260 | 2026-12-26b | 35 | Shares-leg crowding hedge | tested-refuted | ideas100c_33_39_hedges.md | 2 trades |
| 261 | 2026-12-26b | 36 | IBIT put spread at funding extremes | tested-refuted | ideas100c_33_39_hedges.md | 2 trades |
| 262 | 2026-12-26b | 37 | Six-month tail put when skew is flat | tested-refuted | ideas100c_33_39_hedges.md | 25 puts, none green |
| 263 | 2026-12-26b | 38 | Overnight hedge on mega-cap earnings nights | tested-refuted | ideas100c_33_39_hedges.md | no payoff in any top-5 drawdown |
| 264 | 2026-12-26b | 39 | Knife-catch put spread on capitulation | blocked | ideas100c_33_39_hedges.md | 1 entry since IBIT options |
| 265 | 2026-12-26b | 40 | Where BTC capital goes when its gate is off | tested-refuted | ideas100c_20_17_40_crypto.md | stack is the best home |
| 266 | 2026-12-26b | 41 | Where the overlays-x0.5 cash goes | tested-refuted | ideas100c_41_52_allocation.md | stack is the best home |
| 267 | 2026-12-26b | 42 | BTC weight by BTC-QQQ correlation | tested-refuted | ideas100c_41_52_allocation.md | -0.7 to -4.1 IS CAGR |
| 268 | 2026-12-26b | 43 | Overlay priority queue | tested-refuted | ideas100c_41_52_allocation.md | moot: overlays never over 98% of equity |
| 269 | 2026-12-26b | 44 | Shares-leg slot size by free cash | tested-refuted | ideas100c_41_52_allocation.md | 214% use, Sharpe -0.19 IS |
| 270 | 2026-12-26b | 45 | Where the CALM sleeve's 12% comes from | tested-refuted | ideas100c_41_52_allocation.md | IS -0.1, 110% use |
| 271 | 2026-12-26b | 46 | Cash buffer floor | tested-refuted | ideas100c_41_52_allocation.md | -0.6 to -4.2 CAGR |
| 272 | 2026-12-26b | 47 | Stack floor 30% | tested-refuted | ideas100c_41_52_allocation.md | costs both halves |
| 273 | 2026-12-26b | 48 | Sleeve regime-break cap | tested-refuted | ideas100c_41_52_allocation.md | fires only on gated BTC OOS, ~0 |
| 274 | 2026-12-26b | 49 | Overlay count scaling | tested-refuted | ideas100c_41_52_allocation.md | -4 to -8 IS CAGR |
| 275 | 2026-12-26b | 50 | Dispersion decides stack vs single-name overlays | tested-refuted | ideas100c_41_52_allocation.md | IS Sharpe -0.01, 116% use |
| 276 | 2026-12-26b | 51 | Capitulation weight by NUPL depth | tested-refuted | ideas100c_41_52_allocation.md | n 3, shrinks the winners |
| 277 | 2026-12-26b | 52 | Non-equity sleeves joint cap | tested-refuted | ideas100c_41_52_allocation.md | binds 24 IS days, -1.1 IS CAGR |
| 278 | 2026-12-26b | 53 | One single-name cap across sleeves | tested-refuted | ideas100c_53_name_cap.md | 59.2 / 2.66 / -11.7, OOS -1.8 |
| 279 | 2026-12-26b | 54 | Sector cap across overlays | tested-refuted | ideas100c_54_65_risk_rules.md | OOS -1.7 CAGR |
| 280 | 2026-12-26b | 55 | QQQ beta budget | weak lead | ideas100c_54_65_risk_rules.md | 60.7 / 2.68 / -11.6, OOS +0.7, IS flat; watch item |
| 281 | 2026-12-26b | 56 | Staggered re-entry after the VIX/VIX3M gate | tested-refuted | ideas100c_54_65_risk_rules.md | loses to the plain gate |
| 282 | 2026-12-26b | 57 | Lower put delta after a bad week | tested-refuted | ideas100c_57_badweek_delta.md | fires 2-14 times, ~0 |
| 283 | 2026-12-26b | 58 | Drawdown attribution first | positive | ideas100c_58_dd_attribution.md | diagnostic done: stack owns >40% of the loss in 8 of 10 drawdowns |
| 284 | 2026-12-26b | 59 | GLD 10% taken from the overlays | tested-refuted | ideas100c_54_65_risk_rules.md | 52.3 CAGR |
| 285 | 2026-12-26b | 60 | BTC sleeve stop and re-arm | tested-refuted | ideas100c_54_65_risk_rules.md | moot: 0 stops |
| 286 | 2026-12-26b | 61 | Buyback trades per name per month | tested-refuted | ideas100c_54_65_risk_rules.md | moot: never binds |
| 287 | 2026-12-26b | 62 | Turbulence gate on the main strategy | tested-refuted | ideas100c_54_65_risk_rules.md | -4.9 IS CAGR |
| 288 | 2026-12-26b | 63 | Intraday stop on buyback day trades | tested-refuted | ideas100c_54_65_risk_rules.md | IS +0.9, OOS -2.3 |
| 289 | 2026-12-26b | 64 | DVOL jump gate for the BTC legs | tested-refuted | ideas100c_54_65_risk_rules.md | -1.1 IS CAGR |
| 290 | 2026-12-26b | 65 | VIX futures front-spread gate | tested-refuted | ideas100c_54_65_risk_rules.md | fires 16% of days, -5.4 IS CAGR |
| 291 | 2026-12-26b | 66 | BTC concentration cap | tested-refuted | ideas100c_41_52_allocation.md | binds 24 IS days, -1.1 IS CAGR |
| 292 | 2026-12-26b | 67 | Put delta cut on the VIX/VIX3M gate | weak lead | ideas100c_67_03_stack_variants.md | main 60.6 / 2.67 passes on 6 trades; breaks at 1.00 |
| 293 | 2026-12-26b | 68 | CALM exit at the egg-price peak | tested-refuted | ideas100c_68_75_sleeve_rules.md | 68a/68b = the 45c CALM reference (IS -0.1) |
| 294 | 2026-12-26b | 69 | CALM through the ex-dividend date | fragile positive | ideas100c_68_75_sleeve_rules.md | 61.1 / 2.71, +0.0/+0.01, +1.6/+0.10, +0.9/+0.05; 3 ex-dates only; kept inside 74c |
| 295 | 2026-12-26b | 70 | Capitulation exit on DVOL normalising | tested-refuted | ideas100c_68_75_sleeve_rules.md | 56.4 / 2.61, IS -4.4 CAGR (exits 2022-07) |
| 296 | 2026-12-26b | 71 | Oversold mega-caps instead of QQQ in the RSI(2) sleeve | tested-refuted | ideas100c_68_75_sleeve_rules.md | 57.9 / 2.59, -3.1/-1.6/-2.4 CAGR |
| 297 | 2026-12-26b | 72 | Noise band on SPY and IWM too | tested-refuted | ideas100c_72_78_100_signals.md | 30% sleeve about -10 CAGR; IWM negative at 0 cost |
| 298 | 2026-12-26b | 73 | RSI(2) dip buy on IBIT in a BTC uptrend | tested-refuted | ideas100c_68_75_sleeve_rules.md | 59.0 / 2.59, -2.1/-0.4/-1.3 CAGR |
| 299 | 2026-12-26b | 74 | Vital Farms (VITL) as the second egg name | fragile positive | ideas100c_68_75_sleeve_rules.md | 74c 62.5 / 2.75, +0.3/+0.01, +4.2/+0.20, +2.1/+0.09; 6 episodes |
| 300 | 2026-12-26b | 75 | Buyback cap overflow to the next name | tested-refuted | ideas100c_68_75_sleeve_rules.md | vs cap control -0.4/-0.4/-0.2 CAGR |
| 301 | 2026-12-26b | 76 | USDA AMS daily wholesale egg price | blocked | ideas100c_76_77_egg_data_blocked.md | USDA AMS daily history not available |
| 302 | 2026-12-26b | 77 | HPAI detections in commercial table-egg layers | blocked | ideas100c_76_77_egg_data_blocked.md | HPAI detection history not available |
| 303 | 2026-12-26b | 78 | Table-egg layer flock count | blocked | ideas100c_72_78_100_signals.md | NASS QuickStats needs an API key |
| 304 | 2026-12-26b | 79 | Wikipedia pageviews for "avian influenza" | tested-refuted | ideas100c_72_78_100_signals.md | -2.4 IS CAGR; 3 of 6 spikes had an egg move |
| 305 | 2026-12-26b | 80 | Egg price minus feed cost | tested-refuted | ideas100c_72_78_100_signals.md | same as the 45c reference |
| 306 | 2026-12-26b | 81 | Egg template across BLS average prices | tested-refuted | ideas100c_72_78_100_signals.md | no pair passes Bonferroni |
| 307 | 2026-12-26b | 82 | Lumber-PPI inverted ITB slice, unlevered | tested-refuted | ideas100c_72_78_100_signals.md | 60.2 / 2.66, OOS -0.4 |
| 308 | 2026-12-26b | 83 | CALM reported price per dozen vs BLS | blocked | ideas100c_72_78_100_signals.md | price per dozen not in XBRL facts |
| 309 | 2026-12-26b | 84 | Buyback execution filter | tested-refuted | ideas100c_72_78_100_signals.md | OOS -3.0 / -0.10 |
| 310 | 2026-12-26b | 85 | Reg SHO threshold exclusion | tested-refuted | ideas100c_72_78_100_signals.md | 0 trades excluded |
| 311 | 2026-12-26b | 86 | Dividend-cut exclusion | tested-refuted | ideas100c_72_78_100_signals.md | 1 trade excluded (a winner) |
| 312 | 2026-12-26b | 87 | QQQ quoted spread at 15:45 as a risk signal | blocked | ideas100c_72_78_100_signals.md | parked: IBKR bid/ask only since 2026-05-04 |
| 313 | 2026-12-26b | 88 | Crash-breadth washout | tested-refuted | ideas100c_72_78_100_signals.md | fails vs the VIX/VIX3M reference |
| 314 | 2026-12-26b | 89 | New 52-week lows spike as a shares-leg size-up | tested-refuted | ideas100c_72_78_100_signals.md | needs 129% capital; Sharpe -0.12 IS |
| 315 | 2026-12-26b | 90 | MSTR / COIN borrow fee as BTC froth gate | tested-refuted | ideas100c_72_78_100_signals.md | -2.2 IS CAGR |
| 316 | 2026-12-26b | 91 | Treasury auction tails | tested-refuted | ideas100c_72_78_100_signals.md | -1.2 CAGR IS and OOS |
| 317 | 2026-12-26b | 92 | Repo stress | fragile positive | ideas100c_72_78_100_signals.md | 61.4 / 2.70, +1.6/+0.06, +0.3/+0.02, +1.0/+0.04; IS gain = 2020-03 only |
| 318 | 2026-12-26b | 93 | T-bill-aware put delta | tested-refuted | ideas100c_93_99_wheel_variants.md | never fires at 0.5x; 0.25x -0.2 IS |
| 319 | 2026-12-26b | 94 | GLD covered-call delta by gold implied volatility | blocked | ideas100c_72_78_100_signals.md | needs a GLD sleeve (-4.3 IS CAGR) |
| 320 | 2026-12-26b | 95 | Wikipedia "Bitcoin" pageviews as a froth exit | tested-refuted | ideas100c_72_78_100_signals.md | -2.6 IS CAGR |
| 321 | 2026-12-26b | 96 | Wikipedia "stock market crash" pageviews | tested-refuted | ideas100c_72_78_100_signals.md | fails OOS / vs the VIX/VIX3M reference |
| 322 | 2026-12-26b | 97 | Cboe SKEW index for tail-put timing | tested-refuted | ideas100c_72_78_100_signals.md | puts lose 4-6.5% of equity |
| 323 | 2026-12-26b | 98 | IBIT open-interest call wall | tested-refuted | ideas100c_72_78_100_signals.md | -0.2 OOS vs the covered-call lead, 19 calls |
| 324 | 2026-12-26b | 99 | QQQ open-interest wall for the assigned-shares call | fragile positive | ideas100c_93_99_wheel_variants.md | 61.6 / 2.72, +1.7/+0.08, +0.8/+0.03, +1.2/+0.06; -5.7% without 10 best diff days |
| 325 | 2026-12-26b | 100 | Real-yield gate for GLD | tested-refuted | ideas100c_72_78_100_signals.md | 58.4 / 2.64, -2.9 IS CAGR |
| 326 | 2026-12-27 | 326 | Sigma trigger instead of a flat 4% | tested-fragile | ideas100d_326_338_signals.md | sigma 1.75 sd: +0.9/+0.6/+0.7 CAGR vs rebuilt base, fails IS Sharpe vs baseline, 40 trades changed; paper only |
| 327 | 2026-12-27 | 327 | ATR-scaled pullback depth | tested-refuted | ideas100d_326_338_signals.md | ATR pullback ties at 0.75, worse at 1.0/1.25 |
| 328 | 2026-12-27 | 328 | Volume-confirmed 4% day | tested-refuted | ideas100d_326_338_signals.md | volume filter no better than random removal |
| 329 | 2026-12-27 | 329 | Close-location filter on the signal day | tested-refuted | ideas100d_326_338_signals.md | close-location filter -1.0 IS CAGR, random-like |
| 330 | 2026-12-27 | 330 | QQQ-relative signal | tested-refuted | ideas100d_326_338_signals.md | -2.0 OOS CAGR |
| 331 | 2026-12-27 | 331 | Strength on a red QQQ day gets a bigger slot | tested-refuted | ideas100d_326_338_signals.md | 11 trades, the red-QQQ ones are weaker |
| 332 | 2026-12-27 | 332 | Gap-built vs intraday-built 4% days | tested-refuted | ideas100d_326_338_signals.md | no stable side; 17 gap-built trades |
| 333 | 2026-12-27 | 333 | Earnings-gap signals vs news-free signals | tested-refuted | ideas100d_326_338_signals.md | 8 earnings-day trades, worst cohort |
| 334 | 2026-12-27 | 334 | Base position: 4% day near the 52-week low vs near the high | tested-refuted | ideas100d_326_338_signals.md | 125 of 162 in the bottom third; top third 1 trade |
| 335 | 2026-12-27 | 335 | Breadth of the day: lone 4% day vs thrust day | tested-refuted | ideas100d_326_338_signals.md | lone 1.25x weak trades; thrust 1.25x Sharpe -0.12 IS, 112% capital |
| 336 | 2026-12-27 | 336 | Second-day hold before arming | tested-refuted | ideas100d_326_338_signals.md | kept and removed same quality |
| 337 | 2026-12-27 | 337 | Quiet pullback in single names | tested-refuted | ideas100d_326_338_signals.md | -3.1 IS CAGR |
| 338 | 2026-12-27 | 338 | Pullback speed split | tested-refuted | ideas100d_326_338_signals.md | fast pullbacks are the best OOS; slow fail OOS |
| 339 | 2026-12-27 | 339 | Insider purchase in the last 90 days | tested-refuted | ideas100d_339_347_confirmation.md | 47 trades 1.5x: -0.3/+0.1/-0.9 CAGR, IS Sharpe -0.10; insider-bought trades weaker IS |
| 340 | 2026-12-27 | 340 | Big buyback authorization in the last 90 days | tested-refuted | ideas100d_339_347_confirmation.md | no sample: press-release buyback parse hits 0 of 162 live trades in 90 days |
| 341 | 2026-12-27 | 341 | Off-exchange short-volume ratio on the pullback days | tested-refuted | ideas100d_339_347_confirmation.md | -1.6/-1.4/-1.7 CAGR; removed trades still +11.4% |
| 342 | 2026-12-27 | 342 | Call open interest building on the signal day | blocked | ideas100d_339_347_confirmation.md | open_interest covers 38 tickers, OI known for 30 of 162 trades; 10 flagged, no effect |
| 343 | 2026-12-27 | 343 | Implied-volatility term inversion on the pullback | tested-refuted | ideas100d_339_347_confirmation.md | -0.3/-1.4/-0.8 CAGR; inverted cohort better OOS |
| 344 | 2026-12-27 | 344 | News tone on the signal day | blocked | ideas100d_339_347_confirmation.md | GDELT name match 2-32 trades a year (< 30 rule); info filters fail |
| 345 | 2026-12-27 | 345 | 8-K on the signal day | tested-refuted | ideas100d_339_347_confirmation.md | IS-chosen 8-K cohort 1.25x: -0.5/-0.0/-0.9; OOS cohort 6 trades +5% |
| 346 | 2026-12-27 | 346 | Sector ETF already rallied | tested-refuted | ideas100d_339_347_confirmation.md | +0.2/-0.8/-0.7; sector-beta days are the better trades |
| 347 | 2026-12-27 | 347 | Options volume on the signal day | tested-refuted | ideas100d_339_347_confirmation.md | 4-8 trades flagged, weaker cohort, no effect |
| 348 | 2026-12-27 | 348 | Replace stale losers when the 20 slots are full | tested-fragile | ideas100d_348_354_slots.md | held > 5: +1.3/+0.6/+0.9 vs swaps off, 11 swaps mostly 2020; > 10: 6 swaps, killed; paper only |
| 349 | 2026-12-27 | 349 | Slot size by the name's typical holding time | tested-refuted | ideas100d_348_354_slots.md | only 11 trades with >= 3 past trades in the name; no effect |
| 350 | 2026-12-27 | 350 | Name hit-rate weighting | tested-refuted | ideas100d_348_354_slots.md | no name has 8 trades in 3 years; no sample |
| 351 | 2026-12-27 | 351 | Name cooldown after three straight losses | tested-refuted | ideas100d_348_354_slots.md | no name had three straight losses; no sample |
| 352 | 2026-12-27 | 352 | No re-entry right after a loss in the same name | tested-refuted | ideas100d_348_354_slots.md | 1 trade skipped 2020+ (+8.2%) |
| 353 | 2026-12-27 | 353 | Slot size by market-wide pullback count | tested-refuted | ideas100d_348_354_slots.md | crowded-day trades +17% vs +7% per trade but -0.10 IS Sharpe, 112% peak use; equals random control |
| 354 | 2026-12-27 | 354 | Shares-leg cap tied to QQQ trend | tested-refuted | ideas100d_348_354_slots.md | slots fill only in downtrends: 0 change; 25 always -0.10 IS Sharpe, 116% use |
| 355 | 2026-12-27 | 355 | Pre-announcement run-up filter | tested-refuted | ideas100d_355_365_buyback.md | alone OOS -0.3/-0.01; part of positive 365+355 combo (+4.5/+0.13, +0.6/+0.02, +2.2/+0.09) |
| 356 | 2026-12-27 | 356 | Day-after opening gap filter | tested-refuted | ideas100d_355_365_buyback.md | skip gap>4%: OOS -2.8/-0.07; gap<=0 1.5x Sharpe down, 109% use |
| 357 | 2026-12-27 | 357 | First authorization vs renewal | tested-refuted | ideas100d_355_365_buyback.md | first program 1.5x: OOS Sharpe -0.07; renewal skip OOS -4.9 |
| 358 | 2026-12-27 | 358 | Cash covers the program | tested-refuted | ideas100d_355_365_buyback.md | auth<=cash 1.5x: +2.3/+0.02, +0.5/-0.03 OOS Sharpe down; cash only, frames not point-in-time |
| 359 | 2026-12-27 | 359 | Buyback plus a dividend raise the same day | tested-refuted | ideas100d_355_365_buyback.md | 33 events, -0.2/-0.3/-0.2 CAGR; raise approximated from ex-dividend amounts |
| 360 | 2026-12-27 | 360 | Buyback after a drawdown | tested-refuted | ideas100d_355_365_buyback.md | 63d<=-20% 1.5x: IS -1.3/-0.06 (IS n 3) |
| 361 | 2026-12-27 | 361 | Size by authorization size | tested-refuted | ideas100d_355_365_buyback.md | size>=10% 1.5x: IS Sharpe -0.06; below control |
| 362 | 2026-12-27 | 362 | Skip on a weak market open | tested-refuted | ideas100d_355_365_buyback.md | QQQ open < -1% skip: OOS -1.7/-0.07 |
| 363 | 2026-12-27 | 363 | High short-volume names | tested-refuted | ideas100d_355_365_buyback.md | short-volume top tercile 1.5x: OOS -0.1/-0.03; known for 194 of 665 |
| 364 | 2026-12-27 | 364 | Filing time split | tested-refuted | ideas100d_355_365_buyback.md | after-close 1.5x: Sharpe -0.01/-0.01/-0.02; skip pre-market OOS -1.4 |
| 365 | 2026-12-27 | 365 | Sector move filter | positive | ideas100d_355_365_buyback.md | skip sector-driven gap: +1.2/+0.03, +0.4/+0.01, +0.8/+0.02, 83 events, 30/70% neighbours agree; concentrated (-6.2% w/o own 10 best days) |
| 366 | 2026-12-27 | 366 | Drop the monthly 2/8% put spread inside the main | killed | ideas100d_366_374_stack.md | drop monthly put spread: -1.6/-0.28, -0.9/-0.29, -1.8/-0.30; DD -14.2 |
| 367 | 2026-12-27 | 367 | Drop the held-shares put spread inside the main | killed | ideas100d_366_374_stack.md | drop held-shares spread: CAGR -3.4/-5.0/-3.6 (Sharpe +0.04, DD -9.3) |
| 368 | 2026-12-27 | 368 | Re-centre the double calendar when QQQ crosses a strike | killed | ideas100d_366_374_stack.md | 69 re-centres: -4.1/-0.18, -1.8/-0.04, -2.8/-0.13 vs hold |
| 369 | 2026-12-27 | 369 | Wednesday-expiry double calendar as a second cycle | killed | ideas100d_366_374_stack.md | 1.5x Fri + 1.5x Wed from 2023: +0.3/+0.01, -1.2/-0.01, -0.4/+0.00 |
| 370 | 2026-12-27 | 370 | Calendar size follows its own recent results | killed | ideas100d_366_374_stack.md | 2x after 2 losing weeks: -0.0, -0.3/-0.01, -0.2/-0.01; neighbours flat/negative |
| 371 | 2026-12-27 | 371 | Put spread take-profit inside the main | killed | ideas100d_366_374_stack.md | take 3x/5x/6x all below 4x inside the main |
| 372 | 2026-12-27 | 372 | Assigned shares count toward the shares-leg budget | killed | ideas100d_366_374_stack.md | 15 slots while held: -0.9/-0.06, -0.4/+0.00, -0.7/-0.03 |
| 373 | 2026-12-27 | 373 | Calendar on the overlays-x0.5 days kept at full size | fragile | ideas100d_366_374_stack.md | calendar 1.5x on gate cycles +0.2/+0.01 all splits, neighbours agree, only 6 cycles, gone w/o best days |
| 374 | 2026-12-27 | 374 | Assigned-shares call at the next weekly vs the same-day expiry | killed | ideas100d_366_374_stack.md | call ~10 DTE -7.3/-0.23, -1.9/-0.03, -4.4/-0.16; ~14 DTE OOS -5.6/-0.47 |
| 375 | 2026-12-27 | 375 | Froth trim on the ungated BTC sleeve | tested-refuted | ideas100d_375_381_btc_sleeves.md | 2.0/1.6: IS -1.4, OOS +0.0, ex-top10 -0.7; 1 episode (2021) |
| 376 | 2026-12-27 | 376 | Stablecoin supply growth as a size-up for the gated sleeve | tested-refuted | ideas100d_375_381_btc_sleeves.md | IS +1.6 / -0.01, OOS -0.0 / -0.01, ex-top10 +0.4 / -0.01; random-shift control beats rule OOS |
| 377 | 2026-12-27 | 377 | Capitulation sleeve entered in three tranches | tested-neutral | ideas100d_375_381_btc_sleeves.md | DCA already gradual: ~0 everywhere; lump variant 2020 episode -2.5% |
| 378 | 2026-12-27 | 378 | Gate confirmation for the gated sleeve | fragile positive | ideas100d_375_381_btc_sleeves.md | IS +0.1, OOS +0.0, ex-top10 +0.1, Sharpe +0.00; 2 avoided flips |
| 379 | 2026-12-27 | 379 | BTC drift band instead of daily resizing | tested-neutral (cost check) | ideas100d_375_381_btc_sleeves.md | daily resize costs -0.07%; 20% band cuts IBIT trades 82%, Sharpe within 0.02 |
| 380 | 2026-12-27 | 380 | BTC sleeve in IBIT hours only | realism cut (flagged) | ideas100d_375_381_btc_sleeves.md | IBIT-close execution: OOS -1.5 / -0.05, IS +0.0, ex-top10 -0.4 |
| 381 | 2026-12-27 | 381 | Ungated sleeve via an IBIT 0.80-delta long-dated call | tested-refuted | ideas100d_375_381_btc_sleeves.md | Black-Scholes proxy: OOS -1.1 / -0.06; call minus shares -2.4% |
| 382 | 2026-12-27 | 382 | Funding order when overlays are busy | tested-fragile | ideas100d_382_387_capital.md | th .85 mid: IS +3.6/+0.09, OOS +3.6/+0.05, ex-top10 +3.3/+0.08; half-spread calendar fills IS +2.0/+0.04, OOS +2.6/+0.01 (pass); natural fills fail; fill-dependent, needs combo paper test |
| 383 | 2026-12-27 | 383 | Put credit spread on overlay-heavy weeks | tested-refuted | ideas100d_382_387_capital.md | th .5 (23 weeks): IS -0.2/-0.23, OOS -2.2/-0.16; every week OOS -17.3/-1.34, DD -62; ~28x hidden leverage |
| 384 | 2026-12-27 | 384 | Shares-leg trades via 0.80-delta calls in liquid names | tested-fragile | ideas100d_382_387_capital.md | bid-ask<5% (59 trades, 15 OOS), delta-matched, freed capital to stack: IS +2.2/+0.02, OOS +2.8/+0.06, ex-top10 +1.7/+0.03; w/o 10 best diff days -4.9%; embedded leverage; <2% limit 12 trades fails |
| 385 | 2026-12-27 | 385 | Buyback day trade via the 0.80-delta weekly call | tested-refuted | ideas100d_382_387_capital.md | 09:35 call bid-ask median 25.9%, 0 events <5%; any bid-ask IS -18.8/-0.67, OOS -16.6/-0.75 |
| 386 | 2026-12-27 | 386 | Swing trades held through a covered 0.30-delta call only while the stack is small | tested-refuted | ideas100d_382_387_capital.md | th .70 (58 calls): IS -0.9/-0.02, OOS -0.6/-0.03; all thresholds lose |
| 387 | 2026-12-27 | 387 | Bills on overlay cash at the T+1 settlement lag | realism-cut | ideas100d_382_387_capital.md | no bills on settlement day: IS -0.1, OOS -0.3/-0.01 on the baseline; tiny |
| 388 | 2026-12-27 | 388 | VIX/VIX3M gate by leg | tested-fragile | ideas100d_388_399_mix.md | only pairs gating buyback + a BTC sleeve pass (17 changed days; IS +0.5/+0.02, OOS +0.0/+0.00, ex-top10 +0.3/+0.01; -0.8% w/o own 10 best diff days); shares-leg gate IS -0.9/-0.02; equity legs gated IS -0.3/+0.04 OOS +0.7/+0.03 fails IS CAGR; noise-sized, not adopted |
| 389 | 2026-12-27 | 389 | BTC legs exempt from the equity gate, gated by BTC's own trend | tested-refuted | ideas100d_388_399_mix.md | equity legs gated, BTC ungated vs all-gated IS +0.4/+0.01 OOS -0.1/-0.00; BTC legs x0.5 below 50d IS -0.5/+0.01 OOS +0.1/+0.01; below 100d IS -1.4/-0.02; killed |
| 390 | 2026-12-27 | 390 | Shares leg x0.5 on the day after a QQQ 4%-down day | tested-refuted | ideas100d_388_399_mix.md | 22 crash days, 41 trades on 7 days; post-crash trades avg +15.1% vs +9.7% all; x0.5 IS -0.9/+0.00 OOS -0.7/-0.01 ex-top10 -0.4; same as random control (0/20 seeds pass); killed (they are the best trades) |
| 391 | 2026-12-27 | 391 | Buyback and swing agreement | tested-refuted | ideas100d_388_399_mix.md | 0 buyback/swing overlaps within 5, 20 or 60 sessions (12 shared tickers out of 309 / 72); rule needs >= 30; no sample, killed |
| 392 | 2026-12-27 | 392 | Stack put delta after a crowded swing book | tested-refuted | ideas100d_388_399_mix.md | >= 15 open slots on 37 sessions but only 6 Fridays (>= 10 open: 59 sessions); < 10 stack events, stack rerun not run; killed for sample size |
| 393 | 2026-12-27 | 393 | Overlay weight by its IS drawdown contribution | tested-refuted | ideas100d_388_399_mix.md | drawdown-contribution weights: full IS -5.5/+0.01 OOS -5.3/-0.12; square-root damped IS -2.0/+0.02 OOS -3.0/-0.06; killed |
| 394 | 2026-12-27 | 394 | Overlay weights refit every two years, frozen between | tested-refuted | ideas100d_388_399_mix.md | refit every 2 years on past 3 years: OOS 2024+ 30.4%/2.28 vs fixed 48.1%/2.29 (-17.7 CAGR); weights swing a lot between windows; fixed main weights kept |
| 395 | 2026-12-27 | 395 | Year-to-date drawdown brake on the shares leg only | tested-refuted | ideas100d_388_399_mix.md | YTD brake x2/3 on shares leg: 2% IS -0.9/-0.00 (15 sessions, 2 episodes, 0 OOS); 3% IS -1.0; 5% IS -1.8/-0.03; 8%/12% never trigger; killed |
| 396 | 2026-12-27 | 396 | BTC capitulation and shares-leg capital clash | no-op | ideas100d_388_399_mix.md | max overlay use 98%, 0 days > 100%, 0 capitulation days with use > 90%; no capital clash to fix |
| 397 | 2026-12-27 | 397 | Bull call leg follows the shares-leg count | tested-refuted | ideas100d_388_399_mix.md | bull call x1.5 when book empty / x0.5 when full: IS -2.1/-0.05 OOS -1.5/-0.03; bull call earns most when the book is full (reverse of the hypothesis); killed |
| 398 | 2026-12-27 | 398 | Dollar gate for the BTC legs inside the main | tested-refuted | ideas100d_388_399_mix.md | BTC legs x0.5 when UUP 63d > 2%: IS -1.8/+0.01 OOS +0.1/+0.03; > 1% IS -3.8; > 3% IS -1.8/-0.02; killed |
| 399 | 2026-12-27 | 399 | Main-strategy weights at IS Sharpe >= 3.0 instead of >= 3.1 | tested-refuted | ideas100d_388_399_mix.md | main bar 3.1 is on the frontier: lower bars add CAGR but cut Sharpe (bar 3.0 IS +6.1/-0.07 OOS +2.0/-0.02), higher bars cut CAGR (3.2 IS -7.0/+0.07 OOS -4.6/-0.03); no bar beats both; weights kept |
| 400 | 2026-12-27 | 400 | Pullback swing trades on sector and country ETFs | tested-refuted | ideas100d_400_404_sleeves.md | IS +1.0 / -0.01, OOS -0.1, Sharpe falls in every variant; 8 OOS trades |
| 401 | 2026-12-27 | 401 | Buyback day trade extended to mid-caps $1-5B at half size | already-in (variant refuted) | ideas100d_400_404_sleeves.md | $1-5B names already at full size and carry the leg; half size IS -3.6 / -0.08 |
| 402 | 2026-12-27 | 402 | Inverse-ETF day trade after a failed QQQ rally | tested-refuted | ideas100d_400_404_sleeves.md | 73 days; IS +0.2 / +0.01, OOS -0.7 / -0.03; edge decays |
| 403 | 2026-12-27 | 403 | Pullback swing trades on the 4% day of a newly added Nasdaq-100 name | tested-refuted | ideas100d_400_404_sleeves.md | no-op: 11 new trades, 5 taken; IS +0.0, OOS +0.1 |
| 404 | 2026-12-27 | 404 | Treasury-bill ETF vs cash for the idle part | realism-cut | ideas100d_400_404_sleeves.md | SGOV vs T-bill rate on idle cash: about -0.4 CAGR points, Sharpe -0.01 |
| 405 | 2026-12-27 | 405 | Stack resize no-trade band | tested-refuted | ideas100d_405_414_exec.md | bands 5-15%: IS +0.0, OOS -0.1/-0.2; 30% band IS +0.2/+0.05, OOS -0.0/+0.08 but -5.9% w/o its 10 best diff days (de-risking). Whole contracts: REALISM CUT -4 pts at $250k, -3 at $1M |
| 406 | 2026-12-27 | 406 | Weekly stack sizing on Friday only | tested-refuted | ideas100d_405_414_exec.md | weekly: IS -6.4 / -0.03, OOS -8.6 / -0.27; shrink daily + grow weekly IS -0.8, OOS -2.6; confirms mix_resize.md |
| 407 | 2026-12-27 | 407 | Swing entries at 15:50 vs the next open | tested-refuted | ideas100d_405_414_exec.md | 15:50 buy dearer by 0.15% mean; IS -0.3 / -0.02, OOS -0.0 |
| 408 | 2026-12-27 | 408 | Buyback trade cost by spread bucket | tested-refuted | ideas100d_405_414_exec.md | Abdi-Ranaldo spread (noisy): skip > 20 bp IS -1.6 / -0.04, OOS +0.3; own-spread cost IS -8.8 (upper bound) |
| 409 | 2026-12-27 | 409 | Tax lot order: realize swing losses before year end | tested-no-op | ideas100d_405_414_exec.md | only 5 trades span a year end, none down > 5% |
| 410 | 2026-12-27 | 410 | Section 1256 index options for the stack's put spreads | not-relevant | ideas100d_405_414_exec.md | US 60/40 tax rule; user is Canadian resident; spy_xsp_tax.md: fills decide |
| 411 | 2026-12-27 | 411 | Assignment-day share sale at 09:35 vs holding | tested-refuted | ideas100d_405_414_exec.md | 46 assignments; 09:35 sale vs live call, 21 sessions IS -1.64, OOS -0.23 per event; with puts resold 63 sessions -3.4 (IS and OOS) |
| 412 | 2026-12-27 | 412 | IBIT trades at 15:50 vs MOC | tested-no-change | ideas100d_405_414_exec.md | 15:50 cheaper than close by 3.4 bp (n 57, noise 13 bp): +0.14 pts/yr, noise-sized |
| 413 | 2026-12-27 | 413 | Calendar fill at 0.5 of the spread vs 0.68 from prints | realism-cut | ideas100d_405_414_exec.md | REALISM CUT: 0.68 fills IS -2.4 / -0.08, OOS -5.5 / -0.24, ex-top10 -3.7 / -0.16; calendar weight needs refit / combo paper test |
| 414 | 2026-12-27 | 414 | Overlay entry timing on gate days | tested-robust | ideas100d_405_414_exec.md | 45 gate days; all costs doubled there IS -0.1, OOS -0.1; doubled every day IS -6.3, OOS -6.3 |
| 415 | 2026-12-27 | 415 | Main without 2020 | tested-robust | ideas100d_415_425_robust.md | ex-2020 main 52.3 / 2.50 vs stack 32.5 / 1.88; refit without 2020 (no margin any day) = w0 |
| 416 | 2026-12-27 | 416 | Main with weights fit on 2022-25 and tested on 2020-21 | tested-robust | ideas100d_415_425_robust.md | 2022-25 fit from w0 = w0; scratch fit 2020-21 Sharpe 2.52 vs w0 2.63 vs stack 2.09 |
| 417 | 2026-12-27 | 417 | Block bootstrap of the main's weekly returns | tested-robust | ideas100d_415_425_robust.md | p5 Sharpe 1.95 vs stack 1.63, p5 CAGR 44.0% vs 26.9%; main > stack Sharpe in 90.8% of draws |
| 418 | 2026-12-27 | 418 | Shares-leg survivorship check | tested-robust | ideas100d_415_425_robust.md | cap top-100 universe vs regenerated control -0.6 points (IS -1.8, OOS +0.4); no re-base |
| 419 | 2026-12-27 | 419 | Buyback trade with point-in-time market cap only | tested-robust | ideas100d_415_425_robust.md | PIT cap: IS +5.7 / +0.15, OOS -0.3; w/o 10 best diff days negative; not adopted |
| 420 | 2026-12-27 | 420 | Main with a one-day lag on every signal | tested-FLAG | ideas100d_415_425_robust.md | one-session lag all three: IS -12.2, OOS -22.3 / -0.97; buyback OOS -15.1, BTC -6; entries must be on time |
| 421 | 2026-12-27 | 421 | Main with 2x costs | tested-FLAG | ideas100d_415_425_robust.md | 2x costs: main 54.0 / 2.43 (-6.3 IS and OOS); still beats stack alone 2x IS +27.1, OOS +11.9 |
| 422 | 2026-12-27 | 422 | Main by calendar year and by VIX regime | tested-robust | ideas100d_415_425_robust.md | main > stack every year (min +5.8 2026) and every VIX tercile |
| 423 | 2026-12-27 | 423 | Main with the top 10 trades of each overlay removed | tested-FLAG | ideas100d_415_425_robust.md | w/o 10 best: BTC sleeve IS -14.6, BTC gated -9.5, bull call -5.7, buyback -3.5; all still > stack |
| 424 | 2026-12-27 | 424 | Main with real IBKR fills from paper trading | blocked | ideas100d_415_425_robust.md | no IBKR paper fills on disk (TWS = live account, read-only API) |
| 425 | 2026-12-27 | 425 | Main vs its neighbours on every weight | tested-robust | ideas100d_415_425_robust.md | +-20% weights: 100% within 0.1 Sharpe; peak use > 1 in 41% of joint draws |
