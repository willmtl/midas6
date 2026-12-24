# List 12 #68: hospital procedure volumes for medical-device options — BLOCKED

No script run (no data).

## What the test needs
Timely, dated public counts of hospital procedures by type (orthopedic joints, cardiac TAVR/stents, robotic surgery, spine), monthly or quarterly, released before device makers report; map procedures to products (SYK ZBH JNJ for joints, EW BSX MDT ABT for cardiac, ISRG robotic); device-maker spreads vs XLV/IHI and vs the maker's own earnings signal.

## Tried / why blocked
- Public sources: CMS Medicare claims (2-3 year lag), AHRQ HCUP (2+ year lag), CDC NHDS (discontinued). None arrive before the makers' own reports.
- Timely procedure data is commercial (Definitive Healthcare, IQVIA, Komodo, hospital-system claims vendors) or comes from the makers' own earnings (that is the earnings signal, not an outside lead).
- Hospital operators (HCA, THC, UHS) report admissions/surgeries with their earnings a few weeks before some device makers; that is a different idea (operator-to-supplier spillover) and was not substituted.

## Unblocks it
- A procedure-volume vendor feed with release timestamps, or a forward-built tracker (e.g. monthly hospital-operator volume disclosures with dates).
- Cheap partial if wanted: HCA/THC same-facility surgery growth from their reports vs device makers that report later in the same season.
