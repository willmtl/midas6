import yfinance as yf
for t in ["SPY","QQQ","^VIX","^IRX","^GSPC","IWM","DIA","EFA","EEM","EWJ","EWG","EWU"]:
    yf.Ticker(t).history(period="max",auto_adjust=False).to_pickle("/tmp/w/"+t.strip("^")+".pkl")
