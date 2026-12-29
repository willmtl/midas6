# Congress votes and stocks

Does a vote on a specific law move the specific stocks it should help or hurt? (Votes on legislation, not trades by members.)

Status on 2026-12-29: paused. No rule tested so far is worth trading.

## What is covered
- Every recorded vote since 2013: bills, House and Senate amendments, and confirmations. 1,414 votes are matched to 472 stocks.
- `law_stock_map.py` holds the judgment calls: who gains, who loses, per vote. The second batch was written before looking at its prices.

## Results
Stocks moved the way the vote implied 51% of the time on the day and 53% after 20 sessions (+0.8% vs the market and sector, against +0.2% on random dates).

| 2013-2026 | CAGR | Sharpe |
|---|---|---|
| Buy the stocks a Senate passage should hurt, 40 sessions, first 280 bills | 6.5% | 0.63 |
| Same, newly matched votes | 1.0% | -0.17 |
| Follow the final agreement vote, 20 sessions, sector hedged, first 280 bills | 3.9% | 0.41 |
| Same, newly matched votes | 1.9% | 0.08 |
| SPY | 14.5% | 0.79 |

Of 1,398 variants, ranking on 2013-2020 says almost nothing about 2021-2026 (rank correlation 0.04). Choosing the best past rules each January gives 4.3% a year, Sharpe 0.30, for 2018-2026, against 13.8% and 0.64 for SPY.

## Known gaps
- Earnings days are not removed, and several of the largest "vote" moves are earnings. This is the next fix.
- About 3,250 voice votes were only screened by title; 89 en bloc amendment packages are not mapped.
- Some delisted or renamed tickers have no Yahoo history, so their votes are missing.
- Some arms-sale contents in the map are from memory and unverified.

## Files
- `results/every_vote_and_stock.xlsx`: every vote, the stocks, the reason, and what each stock did.
- `results/all_votes_and_decisions.csv`: the events file every script reads (`ts` is New York time).
- `results/`: the other CSVs are the outputs of the scripts below.

## Rerun
Needs pandas, numpy and openpyxl. From this directory, with a `data/` folder for downloads (not committed):

    # GovInfo zips: https://www.govinfo.gov/bulkdata/BILLSTATUS/{113..119}/{hr,s,hjres,sjres}/BILLSTATUS-{congress}-{type}.zip -> data/zips
    # Voteview roll calls (HSall_rollcalls.csv from voteview.com) -> data/voteview.csv
    python parse_billstatus.py data/zips data/bills.json
    python build_events.py data/bills.json data/bill_events.csv
    python extract_amendments.py data/zips data/amendments.csv
    mkdir -p data/senate_xml
    python build_amend_nominations.py data/voteview.csv data/amendments.csv data/senate_xml data/amend_events.csv
    # append amend_events.csv to bill_events.csv -> results/all_votes_and_decisions.csv
    python fetch_prices.py data/prices.csv

    python big_study.py results/all_votes_and_decisions.csv data/prices.csv results
    python after_20_days.py results/all_votes_and_decisions.csv data/prices.csv results
    python strategy_search.py results/all_votes_and_decisions.csv data/prices.csv results
    python check_rules.py results/all_votes_and_decisions.csv data/prices.csv results
    python make_review_file.py results/all_votes_and_decisions.csv data/amendments.csv data/voteview.csv results/after_20_days.csv results/every_vote_and_stock.xlsx
