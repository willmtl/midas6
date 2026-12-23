# Russell reconstitution: not built, bounded

Data: no free Russell membership history. The iShares IWM holdings CSV URL (asOfDate=20230630) returns the HTML product
page, not the CSV. A build would need SEC N-PORT holdings of IWM/IWB (quarterly, CUSIPs, ticker mapping), and it would
use final lists as a stand-in for the May preliminary lists (lookahead).

Bound: on top of combo_is_fit (ex Sharpe 2.39), reaching 4 needs an uncorrelated added stream with Sharpe >= 3.21
(sqrt(16 - 2.39^2)). Best blend for an added stream at zero correlation: Sharpe 1 -> 2.59, 1.5 -> 2.82, 2 -> 3.12.
The recon trade is one event a year (rank day to the last Friday of June), so its annual Sharpe = mean / std of one
return a year. 3.21 would mean no losing year and a yearly dispersion under a third of the mean. Not tested on data; not
built for that reason. Revisit only if membership data turns up cheaply.
