# Insurer put spreads after hurricane forecast shifts, one event per storm — blocked

**Idea:** When the NHC forecast cone shifts toward Florida or the Gulf, buy put spreads on exposed insurers (UVE, HCI, the Florida specialists; ALL/TRV as larger names). One trade per storm.

**Blocked:** The signal is the forecast shift, which needs the NHC advisory archive (forecast track and cone per advisory, timestamped) parsed per storm.
- The archive exists (`www.nhc.noaa.gov/archive/`, GIS forecast shapefiles from about 2008, text advisories) but is not on disk. It needs a per-advisory parser and a landfall-probability shift metric.
- HURDAT2 (reachable) gives only best-track and landfall, which is not a forecast. A landfall-date study has only about 10-15 US major-hurricane landfalls since 2017, too few to split IS/OOS, and a buyer at landfall is late.
- The small-cap insurers' options are illiquid and wide. ThetaData EOD exists for UVE/HCI, but the chains are thin.

**Would unblock:**
1. Download the NHC GIS forecast archive (5-day cone shapefiles per advisory, 2008+).
2. Compute, per storm, the first advisory where the cone first covers the FL/Gulf coast.
3. Do a shares event study on UVE, HCI and a Florida insurer basket vs KIE, then price options only if it holds.

**Partial result:** none.
