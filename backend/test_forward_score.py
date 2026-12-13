#!/usr/bin/env python3
"""forward_score invariant check (plain-script harness). Run: python -u test_forward_score.py; exit 0 = pass."""
from forward_score import score

PX = {("A", "2027-01-31"): 10, ("A", "2027-02-28"): 12, ("A", "2027-03-10"): 6,
      ("B", "2027-01-31"): 20, ("B", "2027-02-28"): 20,
      ("SPY", "2027-01-31"): 100, ("SPY", "2027-02-28"): 101, ("SPY", "2027-03-10"): 102}

books = [{"date": "2027-01-31", "picks": [{"ticker": "A", "weight": 0.5}, {"ticker": "B", "weight": 0.5}]},
         {"date": "2027-02-28", "picks": [{"ticker": "A", "weight": 1.0}, {"ticker": "GONE", "weight": 0.0}]}]
r = score(books, lambda t, d: PX.get((t, d)), "2027-03-10")
assert [m["ret"] for m in r["months"]] == [0.1, -0.5], r          # +20%/0% half-half, then A halves
assert r["months"][1]["open"] and not r["months"][0]["open"]
assert r["months"][1]["missing"] == ["GONE"]
assert r["total"] == round(1.1 * 0.5 - 1, 4) and r["spy_total"] == 0.02, r
print("PASS")
