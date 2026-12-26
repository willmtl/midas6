"""Print the sheets / first rows of .xls files (inspection helper). Usage: xls_peek.py <file> [...]"""
import sys
import pandas as pd
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
for f in sys.argv[1:]:
    xl = pd.read_excel(f, sheet_name=None, header=None)
    for name, df in xl.items():
        print(f"=== {f} :: {name} shape={df.shape}")
        print(df.head(14).to_string(max_colwidth=28))
        print("... last:", df.dropna(how="all").tail(2).to_string(max_colwidth=20))
