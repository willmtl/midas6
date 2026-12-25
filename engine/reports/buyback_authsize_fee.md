# Buyback authorization lead split by borrow fee: moot (2026-12-25)

Script `engine/experiments/buyback_authsize_fee.py`; output `buyback_authsize_fee.txt`.
- 665 events (size >= 5%, market cap >= $1B, open-to-close); 648 have fee < 1%, 8 at 1-5%, 1 at >= 5%. Fee quantiles 50/90/99%: 0.27/0.42/1.21%.
- No variation to split on; the fee adds nothing to the buyback lead.
