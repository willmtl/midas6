from engine import data
s = data._theta_call(lambda c: c.option_list_symbols(), "symbols")
s = s.to_pandas() if hasattr(s, "to_pandas") else s
col = s.columns[0]
print(s[s[col].astype(str).str.startswith("BRK")])
