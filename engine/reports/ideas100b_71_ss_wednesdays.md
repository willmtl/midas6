# New idea 71: Social Security payment Wednesdays (2026-12-26)

Script: `engine/experiments/ideas100b/n71_ss_wed.py`. SSA pays benefits on the 2nd, 3rd and 4th Wednesday of the month, so
the calendar is deterministic and no DTS lag is needed. The test compares pay Wednesdays against two controls: the other
Wednesdays (1st and 5th), and the Tuesdays and Thursdays of the pay weeks (same part of the month, no payment). It uses daily
close-to-close returns 2016-2026 and open-to-close returns where the bars allow. IBIT starts 2024-01-12. Numbers are
median / mean in bp / hit.

## Verdict: REFUTED

Speculative names do not rise on payment days.

- **Speculative basket** (ARKK, GME, AMC, MSTR equal weight):
  - Pay Wednesday median -4 bp, hit 49% IS (n 287); -1 bp, 50% OOS (n 105).
  - Tue/Thu control: +1 IS / +17 OOS. Other Wednesdays: +13 / +3.
  - The Thursday after a pay Wednesday: -12 bp IS, -2 bp OOS.
- **IBIT** (2024+ only): pay Wednesday close-to-close -14 bp median, hit 49% (n 103); Tue/Thu -37 bp, other Wednesdays
  -7 bp. Open-to-close is +48 bp median on pay Wednesdays against +14 / -47 bp, but on n 34 with a mean of +20 bp.
- **ARKK:** pay Wednesday +8 bp in both halves, below other Wednesdays (+28 / +51).
- **AMC:** pay Wednesday is the worst group OOS (-70 bp median, hit 34%).
- **Stack stream:** pay Wednesday +9 / +3 bp median against +10 / +30 on other Wednesdays. There is nothing to gate.
- Variants tried: close-to-close, open-to-close, the day after. No gates, since there was no raw effect to refine.

## Output

```
  ARKK close-to-close: median / mean bp / hit (n)
    IS  Tue/Thu pay wks: +19 / +7 / 54% (499) | other Wed: +28 / +11 / 57% (110) | pay Wed: +8 / -1 / 51% (253)
    OOS Tue/Thu pay wks: -24 / -15 / 44% (206) | other Wed: +51 / +47 / 60% (47) | pay Wed: +8 / +25 / 53% (104)
  ARKK open-to-close: median / mean bp / hit (n)
    IS  
    OOS Tue/Thu pay wks: +4 / +13 / 52% (67) | other Wed: -44 / -7 / 40% (15) | pay Wed: -12 / +1 / 47% (34)
  IBIT close-to-close: median / mean bp / hit (n)
    IS  
    OOS Tue/Thu pay wks: -37 / -32 / 43% (204) | other Wed: -7 / +55 / 50% (46) | pay Wed: -14 / +34 / 49% (103)
  IBIT open-to-close: median / mean bp / hit (n)
    IS  
    OOS Tue/Thu pay wks: +14 / -1 / 55% (67) | other Wed: -47 / -13 / 47% (15) | pay Wed: +48 / +20 / 53% (34)
  GME close-to-close: median / mean bp / hit (n)
    IS  Tue/Thu pay wks: -20 / +45 / 48% (567) | other Wed: -34 / -29 / 46% (126) | pay Wed: +22 / +120 / 54% (287)
    OOS Tue/Thu pay wks: +0 / +39 / 49% (208) | other Wed: +21 / +51 / 57% (47) | pay Wed: -26 / -54 / 48% (105)
  GME open-to-close: median / mean bp / hit (n)
    IS  
    OOS Tue/Thu pay wks: +51 / +77 / 67% (12) | other Wed: +178 / +178 / 100% (2) | pay Wed: +99 / +178 / 86% (7)
  AMC close-to-close: median / mean bp / hit (n)
    IS  Tue/Thu pay wks: -16 / +3 / 46% (567) | other Wed: -97 / -41 / 42% (126) | pay Wed: -30 / +68 / 47% (287)
    OOS Tue/Thu pay wks: -34 / +8 / 43% (208) | other Wed: -40 / -22 / 43% (47) | pay Wed: -70 / -19 / 34% (105)
  AMC open-to-close: median / mean bp / hit (n)
    IS  
    OOS Tue/Thu pay wks: +0 / +28 / 47% (135) | other Wed: -69 / -7 / 45% (31) | pay Wed: -88 / +10 / 39% (70)
  MSTR close-to-close: median / mean bp / hit (n)
    IS  Tue/Thu pay wks: +12 / +20 / 52% (567) | other Wed: -0 / +44 / 50% (126) | pay Wed: +2 / -5 / 51% (287)
    OOS Tue/Thu pay wks: -97 / -74 / 39% (208) | other Wed: +10 / +84 / 51% (47) | pay Wed: -114 / +45 / 43% (105)
  MSTR open-to-close: median / mean bp / hit (n)
    IS  
    OOS Tue/Thu pay wks: -79 / -122 / 42% (12) | other Wed: +238 / +238 / 100% (2) | pay Wed: +150 / +140 / 71% (7)
  IWM close-to-close: median / mean bp / hit (n)
    IS  Tue/Thu pay wks: +3 / +3 / 52% (567) | other Wed: +11 / +16 / 56% (126) | pay Wed: +11 / -6 / 54% (287)
    OOS Tue/Thu pay wks: +9 / +7 / 53% (209) | other Wed: -13 / +12 / 45% (47) | pay Wed: +6 / +9 / 52% (105)
  IWM open-to-close: median / mean bp / hit (n)
    IS  
    OOS Tue/Thu pay wks: +9 / +5 / 54% (70) | other Wed: -20 / -31 / 27% (15) | pay Wed: -10 / -6 / 46% (35)
  QQQ close-to-close: median / mean bp / hit (n)
    IS  Tue/Thu pay wks: +11 / +8 / 55% (498) | other Wed: +26 / +29 / 62% (110) | pay Wed: +11 / +4 / 56% (253)
    OOS Tue/Thu pay wks: +3 / +3 / 51% (208) | other Wed: +25 / +25 / 64% (47) | pay Wed: +9 / +21 / 59% (105)
  QQQ open-to-close: median / mean bp / hit (n)
    IS  
    OOS Tue/Thu pay wks: -82 / -82 / 50% (2) | other Wed: +12 / +12 / 100% (1) | pay Wed: +108 / +108 / 100% (1)
  main strategy stack stream: median / mean bp / hit (n)
    IS  Tue/Thu pay wks: +5 / +13 / 53% (272) | other Wed: +10 / +13 / 69% (62) | pay Wed: +9 / +18 / 56% (138)
    OOS Tue/Thu pay wks: +5 / +14 / 56% (210) | other Wed: +30 / +24 / 74% (47) | pay Wed: +3 / +10 / 55% (106)
  speculative basket (ARKK GME AMC MSTR equal weight) close-to-close: median / mean bp / hit (n)
    IS  Tue/Thu pay wks: +1 / +19 / 50% (567) | other Wed: +13 / -4 / 52% (126) | pay Wed: -4 / +46 / 49% (287)
    OOS Tue/Thu pay wks: +17 / -10 / 52% (208) | other Wed: +3 / +40 / 51% (47) | pay Wed: -1 / -2 / 50% (105)
    Thursday after, IS: after other Wed n 128 med -47.4 hit 39% | after pay Wed n 280 med -11.9 hit 46%
    Thursday after, OOS: after other Wed n 46 med 8.7 hit 50% | after pay Wed n 101 med -2.4 hit 50%
```
