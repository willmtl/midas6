# List 12 #59: front-month gold backwardation after carry, GLD spreads vs plain gold breakout (blocked)

## What was tried
- Needs the COMEX gold curve (front vs second active month) net of the dollar rate. CME is unreachable from the container and DataMine is paid; Yahoo only serves the continuous GC=F front contract, not the second month, so no spread can be built from it.
- Thought about inferring the gold forward from GLD option put-call parity (chain_eod has GLD): the implied forward rate minus T-bills is the gold lease rate. Not run: GLD chain history on disk is short and its American-style early exercise plus the ETF's expense ratio swamp the few basis points a backwardation would show, so the measure would be noise.
- Gold lease rates (GOFO) stopped being published by the LBMA in 2015.

## Why blocked
No two-month gold futures history, and no free proxy precise enough to see a front-month squeeze.

## Partial result
None. The plain breakout control alone would not answer the question, so it was not run.

## Would unblock
- CME DataMine GC settles by contract month (or a Barchart/Norgate per-contract history).
- Daily GLD option chains over several years at 15:50, to try the put-call-parity forward as a coarse lease-rate measure.
