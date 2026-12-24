# TLT puts when MBS duration extends (List 9 #9): partly blocked (no MBS duration series); proxy is unproven on 7 events

Script `engine/experiments/list9/tlt_mbs_extension.py`, output `tlt_mbs_extension.txt`.

**Blocked part.** The idea needs the MBS index effective duration (or the convexity-hedging flow estimate in the NY Fed
research). That is Bloomberg/ICE index data, which we do not have. FRED (MORTGAGE30US, DGS10) also timed out from
this container on 2026-12-23. **What unblocks it:** a duration history for an MBS index (Bloomberg US MBS, or the daily
duration iShares publishes for MBB, scraped over time) or the MBA refi index, plus a FRED fetch when FRED is reachable.

**Proxy test.** MBB's empirical rate beta: the rolling 60-session regression of MBB daily returns on IEF's (median 0.48,
p10 0.18, p90 0.91). Yield trigger: IEF 20-session return <= -2 sd of its trailing 20d returns. Extension trigger: yield
trigger plus MBB beta up >= 0.10 over the same 20 sessions. One event per 21 sessions, TLT entry at the next close, 2010-2026.

| trigger | n (IS/OOS) | TLT 5d median, win | 21d median IS / OOS | 42d median |
|---|---|---|---|---|
| yield only | 19 (16/3) | +0.84%, 58% | -2.79% / +0.21% | -0.69% |
| yield + beta up | 7 (5/2) | -1.45%, 14% | -3.02% / +1.71% | -2.41% |
| yield + beta flat/down | 15 (12/3) | +0.86%, 67% | -2.01% / +0.21% | -0.12% |
| every day | 3,987 | | 21d median -0.11% | |

- With the beta-extension filter, 6 of 7 events fell at 5d (both OOS ones too: -0.3%, -1.3%). Without it, the 5d
  move was mostly a bounce. This is the convexity story's direction.
- At 21d it does not hold OOS (the 2 OOS events are +1.7% median), and the IS 21d drift is about the same with or
  without the filter (-3.0% vs -2.0%). That is a yield-momentum effect the MBS part adds little to.
- 7 events (2013 taper x2, 2016-11, 2021-02, 2022-06, 2026-03, 2026-09) cannot clear the IS-and-OOS bar.

**Verdict: unproven / mostly blocked.** The 5d direction fits, but n = 7 with 2 OOS events. TLT puts were not priced. Revisit
once a real MBS duration series is collected. A 5-session TLT put spread on the 7 dates would be the first option check.
