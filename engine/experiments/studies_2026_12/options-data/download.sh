#!/usr/bin/env bash
# Usage: download.sh DEST spy [qqq] [iwm]   -> DEST/<ticker>/options_YYYY.parquet, underlying_prices.parquet
# Source: public GitHub mirror (MIT) of Philipp Dubach's end-of-day options dataset. Keep DEST on local disk.
set -euo pipefail
dest=$1; shift
git clone -q --depth 1 --filter=blob:none --no-checkout https://github.com/anahatsingh-ui/options-dataset-hist "$dest"
git -C "$dest" sparse-checkout set "$@"
git -C "$dest" checkout -q HEAD
