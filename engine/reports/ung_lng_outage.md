# UNG after LNG export outages / restarts (List 9 #4): outages 4/4 down, restarts nothing; too few events to price

Script `engine/experiments/list9/ung_lng_outage.py`, output `ung_lng_outage.txt`.

**Setup.** There is no machine-readable outage feed (operator press releases, DOE/FERC notices), so the dates are
hand-listed from public reporting. They need verifying before reuse; one event per outage. UNG raw returns, entry at
the next open after the announcement day. Split-adjusted by hand: the 2024-01 1:4 reverse split is missing from the
Polygon bars, and it first showed up as a fake +158%. Control: other UNG days whose move has the same sign and at
least 0.8x the event's median size, one per 21 sessions, at least 21 sessions from any event.

| event | day | next 5d | 21d |
|---|---|---|---|
| 2020-08-27 Laura shuts Cameron/Sabine | +6.6% | -7.2% | -13.2% |
| 2022-06-14 Freeport out until late 2022 | -15.9% | -9.4% | -5.4% |
| 2024-01-16 Freeport trips in freeze | -15.2% | -12.7% | -35.4% |
| 2024-07-08 Beryl shuts Freeport | +1.7% | -10.4% | -17.6% |
| outages, median (n 4) | | **-9.9%** (4/4 down) | **-15.4%** (4/4 down) |
| control: same-size down days (n 8) | | +3.0% | -4.4% |
| restarts, median (n 4: 2020-10 Cameron, 2023-01 FERC, 2023-02 first cargo, 2024-07) | | -2.2% | -2.3% (0/4 up) |
| control: same-size up days (n 70) | | 0.0% | 0.0% |

- Outages: all four kept falling after the notice, 2 IS (2020, 2022) and 2 OOS (2024). Same-size ordinary drops
  bounced (+3% at 5d). UNG's contango roll costs about 1-3% a month, which explains part of the 21d drift but not -10% in 5 days.
- Restarts: no upside follow-through. Call spreads after a confirmed restart lose (the restart is already priced,
  and gas fell after 3 of 4).

**Verdict: outage put idea is promising but unproven (n = 4, hand-listed dates); restart calls refuted on 4 events.**
UNG puts were not priced: 4 events cannot pass the bar, and the price would hinge on one or two dates.
**Unblocks / next:** a full outage list (FERC/EIA "LNG monthly" plant outage notes, Freeport/Cameron/Sabine/Calcasieu
press releases, 2016+, including partial train trips) to get n >= 15. Then price 5-session UNG put spreads at 15:50 on
the day after the notice. Until then, a watch-list rule only.
