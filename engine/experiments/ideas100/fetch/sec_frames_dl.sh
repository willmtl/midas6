#!/bin/bash
# Download SEC XBRL frames into engine/.cache/sec_xbrl/raw_frames/{tag}/{period}.json (404 = no data, skipped)
OUT=engine/.cache/sec_xbrl/raw_frames
UA="rotation research william2@webisoft.com"
Y0=${Y0:-2009}; Y1=${Y1:-2026}
get() { # tax tag unit period
  local d="$OUT/$2"; mkdir -p "$d"; local f="$d/$4.json"
  [ -s "$f" ] && return; [ -e "$f.404" ] && return
  for a in 1 2 3 4 5 6; do
    code=$(curl -s -o "$f.tmp" -w "%{http_code}" -A "$UA" "https://data.sec.gov/api/xbrl/frames/$1/$2/$3/$4.json")
    sleep ${SLP:-0.13}
    if [ "$code" = 200 ]; then mv "$f.tmp" "$f"; return; fi
    rm -f "$f.tmp"
    [ "$code" = 404 ] && { touch "$f.404"; echo "$2 $3 $4" >> "$OUT/_404.txt"; return; }
    echo "retry $code $2 $4" >&2; sleep $((a*a*2))
  done
  echo "$2 $3 $4" >> "$OUT/_failed.txt"
}
INST="Assets AssetsCurrent Liabilities LiabilitiesCurrent StockholdersEquity CashAndCashEquivalentsAtCarryingValue LongTermDebt LongTermDebtNoncurrent AccountsReceivableNetCurrent InventoryNet PropertyPlantAndEquipmentNet"
DUR="Revenues RevenueFromContractWithCustomerExcludingAssessedTax SalesRevenueNet CostOfRevenue CostOfGoodsAndServicesSold GrossProfit OperatingIncomeLoss NetIncomeLoss NetCashProvidedByUsedInOperatingActivities ResearchAndDevelopmentExpense SellingGeneralAndAdministrativeExpense DepreciationDepletionAndAmortization DepreciationAndAmortization InterestExpense IncomeTaxExpenseBenefit PaymentsOfDividends PaymentsOfDividendsCommonStock PaymentsForRepurchaseOfCommonStock"
for y in $(seq $Y0 $Y1); do
  for q in 1 2 3 4; do
    for t in $INST; do get us-gaap $t USD CY${y}Q${q}I; done
    get us-gaap NetAssetValuePerShare USD-per-shares CY${y}Q${q}I
    get dei EntityCommonStockSharesOutstanding shares CY${y}Q${q}I
    for t in $DUR; do get us-gaap $t USD CY${y}Q${q}; done
  done
  for t in $DUR; do get us-gaap $t USD CY${y}; done
  for un in pure employee; do get dei EntityNumberOfEmployees $un CY${y}; done
done
echo DONE
