#!/usr/bin/env python3
"""serial_diluter_scan invariant check (plain-script harness). Run: python -u test_serial_diluter_scan.py; exit 0 = pass."""
from serial_diluter_scan import adj_growth

assert abs(adj_growth([10, 20, 40]) - 3.0) < 1e-9                  # plain issuance compounds
assert abs(adj_growth([41.9, 21.8, 43.6]) - 1.0) < 1e-9            # FCEL-style reverse-split drop ignored, issuance kept
assert abs(adj_growth([1, 3000, 6000]) - 1.0) < 1e-9             # split/bad-data jump ignored
assert abs(adj_growth([100, 90]) + 0.10) < 1e-9                    # a real 10% buyback still counts
print("PASS")
