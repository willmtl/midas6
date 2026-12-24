# Yen after confirmed MoF intervention vs similar jumps without one (List 12 #73, 2026-12-24)

Script `engine/experiments/yen_intervention.py`, raw `yen_intervention.txt`. Data: MoF foreign-exchange intervention operations
CSV (yen-buying days 2022-09-22, 2022-10-21, 2024-04-29, 2024-05-01, 2024-07-11/12, 2026-04-30, 2026-05-04/06,
2026-07-30/31, 2026-08-03); FXY daily bars.

**Test**: long FXY from the US open on the first intervention day of each episode, and from the confirmation date (same day for
2022-09-22, otherwise the MoF month-end release); 5 and 21 sessions. Control: FXY one-day jumps >= 1.5% without intervention.

**Result** (6 episodes, descriptive only):
- From the first day: next 21 sessions median −0.33%, 2 of 6 up.
- From confirmation: 21 sessions median −1.07%, 2 of 6 up.
- Non-intervention jumps (n 25): 21 sessions median −0.86%.
- The yen gives back the jump with or without intervention; confirmation adds nothing for a long-yen trade.
- **Verdict: refuted / too few events**: no case for FXY calls after intervention. Options not priced.
- Unblock/next: none; a fade-the-jump idea would need its own test (control median −0.86% on 25 events is thin).
