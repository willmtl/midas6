# IBIT / ETHA / QQQ 15:50 chains for List 12 ideas 91-100 (ThetaData, one session, THREADS=1).
import sys
from engine import data
for tk, years in (("IBIT", (2024, 2025, 2026)), ("ETHA", (2025, 2026))):
    for y in years:
        df = data.chain_at(tk, y, "15:50", 60)
        print(tk, y, len(df), flush=True)
