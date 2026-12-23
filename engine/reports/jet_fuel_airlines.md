# Airline puts after a jet-fuel premium jump (List 9 #3): refuted at the share level, options not priced

Script `engine/experiments/list9/jet_fuel_airlines.py`, output `jet_fuel_airlines.txt`, rows `jet_fuel_airlines_rows.csv`.

**Setup.** EIA daily spot: Gulf Coast jet (`EER_EPJK_PF4_RGC_DPG`, same as FRED DJFUELUSGULF; the FRED copy timed out)
and WTI Cushing (`RWTC`). Crack = jet x 42 - WTI ($/bbl). Signal: 10-session crack change >= 2 sd of its trailing
250-session 10-day changes; control signal: WTI 10-session % change >= 2 sd (crude only). One event per 21 sessions.
Entry at the open 2 sessions after the print (EIA spot publishes a day late). Forward returns minus SPY, one row per
event (basket mean): unhedged UAL/AAL/JBLU (disclosed little or no fuel hedging), hedged-ish LUV/ALK/DAL, JETS ETF.
Events: 26 crack and 24 crude (12 overlap); 23 and 19 have airline bars.

**Result (unhedged basket minus SPY, median per event).**

| signal | 5d IS / OOS | 21d IS / OOS | 42d IS / OOS | 21d win |
|---|---|---|---|---|
| crack | -2.0% / +1.6% | -2.9% / -1.5% | -4.8% / +7.7% | 43% |
| crude | -0.5% / +1.4% | -0.2% / -4.4% | +0.0% / -7.4% | 37% |
| every day (baseline) | | -1.43% all, -1.29% ex-2020 | | 44% |

- The crack-signal 21d median of -2.25% sits next to the unconditional baseline of -1.43% (airlines lag SPY over the
  sample), with a p10..p90 range of -11%..+16%. It flips sign between IS and OOS at 5d and 42d.
- Tails: the IS damage comes from 2020-03 (-21%) and 2019-02 (-11%); after them the OOS events include +12..+22%
  airline rallies (2025-04..11). Unhedged vs hedged airlines show no consistent gap (the hedged basket's 21d median is +2.9%).
- The crude-only signal is no better or worse than the crack signal: its OOS 21d is -4.4% median on 8 events, also
  noise-sized.

**Verdict: refuted.** A jump in the jet premium over crude does not predict airline underperformance beyond the
airlines' normal drift, IS and OOS do not agree, and hedged vs unhedged carriers do not separate. The share effect
fails, so put spreads were not priced (rule: price options only if the share effect holds IS and OOS).
