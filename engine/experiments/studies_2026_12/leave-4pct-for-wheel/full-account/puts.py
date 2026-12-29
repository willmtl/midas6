# compact table of short-dated QQQ puts (all strikes, dte 0-11), one process per year
import sys,duckdb
y=sys.argv[1]
duckdb.sql(f"""copy (select date::date d, expiration::date x, strike::double k, bid::double bid, ask::double ask, abs(delta::double) dl
 from 'opt/qqq/options_{y}.parquet' where type ilike 'p%' and expiration::date-date::date between 0 and 11) to 'p_{y}.parquet' (format parquet)""")
