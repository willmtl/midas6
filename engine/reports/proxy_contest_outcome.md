# Contested proxy votes resolved: activist wins seats vs none (2026-12-23): BLOCKED

Script: `engine/experiments/proxy_contest_outcome.py`. Raw output: `engine/reports/proxy_contest_outcome.txt`, rows `proxy_contest_outcome_rows.csv`.
Earlier study: RESEARCH_LOG 2026-12-15, "Takeover targets (SC 14D9) and proxy fights (PREC14A), refuted". That study traded the PREC14A filing; it did not use the vote outcome.

## Idea
After a contested director election is decided, trade the stock (and options) by outcome: the activist wins seats, or the company sweeps.
Compare each move against same-size gaps in the same stock.

## What was tried
- **Event search:** EDGAR full-text search (efts), 2017-2026, cached in `engine/.cache/edgar/efts_proxy/`. Queries:
  - 8-K: `"preliminary voting results" "nominees"`, `"proxy contest" "elected"`, `"dissident" "elected"`, `"universal proxy card" "elected"`.
  - DFAN14A: `"preliminary results" "nominees"`, `"elected to the board"`.
- **Documents:** 1,760 docs with a ticker, fetched to `engine/.cache/edgar/proxy_doc/`.
- **Outcome:** read from the text by regex.
  - Win: dissident or shareholder nominees "were elected", or "won/secured seats".
  - Loss: "all of the company's nominees were elected", or "none of ... nominees were elected".
- **Skipped query-years:** the first run died on a persistent efts HTTP 500. With retry and skip added, the final run skipped none: all 10 years × 6 queries returned. No IS or OOS year is missing from the search.

## Why it is blocked
The search can't tell a contested result from boilerplate.
- 694 of the 1,760 docs mention both a contest and a result. A sample of 35 of their "elected" sentences was checked by hand. It was almost all:
  - bylaw text ("Contested Election ... plurality vote");
  - cooperation and settlement agreements ("consent to be named as a nominee ... if elected");
  - change-of-control definitions;
  - uncontested 5.07 results ("stockholders elected each of the director nominees").
- Only 14 docs were classified, giving 12 events after the 180-day dedupe.
  - Events by year: 2017 1, 2018 2, 2019 2, 2021 1, 2022 1, 2023 1, 2024 1, 2025 1, 2026 1.
  - Most of the "wins" are Dominion (D) boilerplate repeated across years, not proxy fights.
- So the IS (2020-23) and OOS (2024+) halves both have 1-4 events, and those events are wrong. No verdict is drawn from either half.
- Most real contests settle before the vote (see the PREC14A study). Votes that actually go to a result are probably about 20-40 a year, and many of those are microcaps with no listed options.

## Partial result (not evidence)
The 11 classified events with bars show nothing interpretable: win IS n 7, win OOS n 2, loss n 1 per half. The classification is known to be wrong, so these numbers support no conclusion. No ThetaData was fetched.

## What would unblock it
- A vote-outcome dataset that records the dissident, the seats sought, the seats won, and the meeting date:
  - FactSet SharkRepellent;
  - ISS Voting Analytics or ISS Corporate Solutions;
  - Diligent Market Intelligence (Insightia/Activist Insight).
- Or hand-label the events. Start with PREC14A companies (605 events, from `activist_13d PREC14A`). Keep those that file an 8-K Item 5.07 within 120 days of a DEFC14A, about 150-250 candidates. Read each 5.07 vote table against the dissident's DEFC14A nominee names. That is about 1-2 days of manual work.
- Then rerun this script with the labeled events. The return and same-size-gap control code is already in place.
