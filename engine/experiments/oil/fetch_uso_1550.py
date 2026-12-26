"""Fetch USO option chains at 15:50 (every expiration <= 60 DTE), one parquet per year, for the oil option studies.
Usage: deck-stack exec backend -- env PYTHONPATH=. THREADS=1 timeout 6000 python -W ignore engine/experiments/oil/fetch_uso_1550.py"""
from engine import data
for y in range(2020, 2027):
    print(y, len(data.chain_at('USO', y)), flush=True)
