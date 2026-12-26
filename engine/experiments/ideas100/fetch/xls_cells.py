"""Dump non-empty cells of the first N rows plus column-0 labels of an .xls (inspection). Usage: xls_cells.py <n> <file> [...]"""
import sys
import pandas as pd
n = int(sys.argv[1])
for f in sys.argv[2:]:
    for name, df in pd.read_excel(f, sheet_name=None, header=None).items():
        print(f"=== {f.split('/')[-1]} :: {name} {df.shape}")
        for r in range(min(n, len(df))):
            cells = [f"{c}:{str(v)[:40]}" for c, v in df.iloc[r].items() if pd.notna(v)]
            if cells: print(r, " | ".join(cells))
        col0 = [(r, str(v)[:40]) for r, v in df[0].items() if pd.notna(v) and not str(v)[:1].isdigit()]
        print("col0 labels:", col0)
        dates = [v for v in df[0] if isinstance(v, (pd.Timestamp,)) or str(v)[:1].isdigit()]
        print("date-like:", len(dates), dates[:1], dates[-1:])
