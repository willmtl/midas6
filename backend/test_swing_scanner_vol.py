"""Volume note on swing scanner lines (swing_scanner.vol_ratio / vol_note)."""
import unittest
import pandas as pd
import swing_scanner as S


class VolNoteTest(unittest.TestCase):
    def setUp(self):
        ix = pd.bdate_range("2026-01-01", periods=61)
        self.V = pd.Series(100.0, ix); self.V.iloc[-1] = 136.0; self.d = ix[-1]

    def test_ratio_uses_prior_50(self):
        self.assertAlmostEqual(S.vol_ratio(self.V, self.d), 1.36)

    def test_ratio_excludes_signal_day(self):
        self.V.iloc[-1] = 300.0
        self.assertAlmostEqual(S.vol_ratio(self.V, self.d), 3.0)

    def test_unknown_day_or_short_history(self):
        self.assertIsNone(S.vol_ratio(self.V, "2030-01-01"))
        self.assertIsNone(S.vol_ratio(self.V.iloc[:10], self.V.index[9]))

    def test_low_vol_flag_only_on_4pct_buys(self):
        self.assertIn("LOW VOL", S.vol_note("BUY 2nd dip < 35 + 4% day", 1.2))
        self.assertNotIn("LOW VOL", S.vol_note("BUY 2nd dip < 35 + 4% day", 1.36))
        self.assertNotIn("LOW VOL", S.vol_note("BUY RSI first < 25", 0.8))
        self.assertNotIn("LOW VOL", S.vol_note("WATCH 2nd dip, waiting for 4% day", 0.8))
        self.assertEqual(S.vol_note("BUY 2nd dip < 30 + 4% day", None), "vol n/a")

    def test_live_sleeve_skips_low_volume(self):
        K, before, after = "BUY 2nd dip < 35 + 4% day", S.VOL_SKIP_FROM - pd.Timedelta(days=1), S.VOL_SKIP_FROM
        low = self.V.copy(); low.iloc[-1] = 129.0; edge = self.V.copy(); edge.iloc[-1] = 130.0
        self.assertTrue(S.skip_low_vol(K, low, self.d, None))               # still waiting for its pullback
        self.assertTrue(S.skip_low_vol(K, low, self.d, after))
        self.assertFalse(S.skip_low_vol(K, low, self.d, before))            # already bought: its exit must stay listed
        self.assertFalse(S.skip_low_vol(K, edge, self.d, None))             # exactly 1.3x passes
        self.assertFalse(S.skip_low_vol("BUY RSI first < 25", low, self.d, None))
        self.assertFalse(S.skip_low_vol(K, low.iloc[-10:], self.d, None))   # too little history: not low


if __name__ == "__main__":
    unittest.main()
