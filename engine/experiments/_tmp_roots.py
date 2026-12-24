import engine.data as D
c = D._theta()
s = c.option_list_symbols()
print(type(s), getattr(s, 'shape', None)); print(s.head() if hasattr(s, 'head') else s[:5])
e = c.option_list_expirations(['AAPL', 'RIVN'])
print(type(e), getattr(e, 'shape', None)); print(e.head() if hasattr(e, 'head') else e[:5])
