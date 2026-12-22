"""Payout scanner: is an income ETF paying you from gains or handing your own capital back?
Paid from capital = max(0, price at start - price at end) / distributions paid over the window (split-adjusted).
0% = the price held, so every payout came from gains; 100%+ = the price fell by more than everything paid out.
Two windows: since launch and the last 252 sessions. A market selloff also shows up as capital (no underlying split):
read capital_12m against QQQ/SPY over the same year (pass them as tickers).
  deck-stack exec backend -- python -m engine.experiments.payout_scan [TICKER ...]"""
import os
import sys
import pandas as pd
from engine import data
from engine.run import OUT

# topdividendetfs.com list (2026-12-13), option-income and dividend ETFs
UNIVERSE = """AAPW ACKY AHD AIPI AMDW AMDY AMYY AMZW AMZY AVGW BABO BAGY BALI BATT BITO BITY BLOX BNDI BTCI BUYW CEPI CHPY
COIW CONY COWS COYY CSHI DGRO DGRW DIVB DIVO DJIA DRKY DRMP DUBS DVY EGGQ EGGS EGGY FBY FDVV FEPI FIZY FOXY FTHI GDXW
GIAX GOOW GOOY GPIQ GPIX HAKY HCOW HDV HOOW HOOY HOYY IACL IAUI ICAP IDUB IDV IDVO IQQQ ISBG ISPY ISSB ITWO IWMI IWMY
IYRI JEPI JEPQ JUCY KGLD KHPI KNG KQQQ LFGY MAGY MAXI MLPI MSTW MSTY NBOS NIHI NOBL NVDW NVDY NVII NVYY OARK ODTE OMAH
OVF OVL OVQ OVS PAPI PLTW PLTY PYPY QDPL QDTE QDVO QQA QQQH QQQI QQQT QQQY QSIX QUSA QVAL QVOL QYLD QYLG RDTE ROCY RYLD
SCHD SDY SEPI SEPQ SIOO SMCY SMYY SNOY SOXY SPCI SPHD SPUC SPYD SPYH SPYI SPYT SVOL TDAQ TDAX TDVI TMGN TOPW TQQY TSII
TSLW TSLY TSPY TSYX TSYY TYLG ULTY VAIE VFLO VIG VYM VYMI WEEK WMTI WRTH XBCI XBTY XDTE XLEI XLKI XPAY XQQI XSPI XYLD
YBIT YBST YBTC YBTY YETH YMAG YMAX YSPY YYY""".split()


def from_capital(px, div):
    """Share of the distributions over the window covered by the price falling (px split-adjusted, div on its scale)."""
    paid = div.iloc[1:].sum()   # a payout on the start bar is already out of its price
    return max(0.0, px.iloc[0] - px.iloc[-1]) / paid if paid > 0 else float("nan")


def scan(tk):
    b = data.bars(tk, "2013-01-01"); d = data.dividends(tk)
    div = (d.groupby(pd.to_datetime(d.ex_dividend_date)).cash_amount.sum().reindex(b.index, fill_value=0)
           if len(d) else pd.Series(0.0, b.index)) * b.adj_close / b.close
    px, ttm = b.adj_close, slice(-253, None)
    life, last = from_capital(px, div), from_capital(px.iloc[ttm], div.iloc[ttm])
    worst = max(life, last)
    bad = (px.pct_change().abs() > 1).any()  # unadjusted reverse split or a reused ticker: the numbers are wrong
    return dict(ticker=tk, start=f"{b.index[0]:%Y-%m}", ttm_yield=div.iloc[-252:].sum() / px.iloc[-1],
                price_life=px.iloc[-1] / px.iloc[0] - 1, price_12m=px.iloc[-1] / px.iloc[ttm].iloc[0] - 1,
                capital_life=life, capital_12m=last,
                verdict="bad data" if bad else "gains" if worst == 0 else "capital" if worst >= 0.5 else "partly" if worst > 0 else "no payout")


if __name__ == "__main__":
    rows = []
    for tk in sys.argv[1:] or UNIVERSE:
        try:
            rows.append(scan(tk))
        except Exception as e:
            print(tk, "skipped:", type(e).__name__, e, file=sys.stderr)
    df = pd.DataFrame(rows).sort_values(["capital_12m", "capital_life"])
    pct = {c: "{:.0%}".format for c in ("ttm_yield", "price_life", "price_12m", "capital_life", "capital_12m")}
    print(df.to_string(index=False, formatters=pct))
    (OUT / "income_etfs").mkdir(parents=True, exist_ok=True)
    _dst = OUT / "income_etfs" / "payout_scan.csv"
    _tmp = str(_dst) + ".tmp"
    df.to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)
