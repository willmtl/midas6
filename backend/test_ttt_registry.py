import os, tempfile, unittest
import ttt_registry as R


class RegistryTest(unittest.TestCase):
    def setUp(self):
        self.store = os.path.join(tempfile.mkdtemp(), "s.jsonl")

    def test_register_search_upsert(self):
        R.register(dict(id="a", hypothesis="puts after gap", tags=["put-sale"]), self.store)
        R.register(dict(id="a", hypothesis="puts after gap", verdict="refuted"), self.store)
        rows = R.load(self.store)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["verdict"], "refuted")
        self.assertIn("commit", rows[0]["missing"])
        self.assertEqual([r["id"] for r in R.search("GAP puts", self.store)], ["a"])
        self.assertEqual(R.search("iv", self.store), [])

    def test_run_counts_variants_and_bh(self):
        f = lambda p: dict(metrics=dict(x=p["k"]), p=0.01 * p["k"], verdict="x")
        for k in (1, 2, 3):
            e = R.run(f"v{k}", f, "h", dict(k=k), "2020-01-01", "2026-11-30", "spy", "x.py", store=self.store)
        self.assertEqual(e["n_variants"], 3)
        q = R.family_bh("h", self.store)
        self.assertAlmostEqual(q["v1"], 0.03)
        self.assertAlmostEqual(q["v3"], 0.03)

    def test_holdout_refused(self):
        with self.assertRaises(ValueError):
            R.run("x", lambda p: {}, "h", {}, "2020-01-01", "2026-12-15", "spy", "x.py", store=self.store)
        e = R.run("x", lambda p: {}, "h", {}, "2020-01-01", "2026-12-15", "spy", "x.py", holdout=True, store=self.store)
        self.assertEqual(e["held_out"], "holdout run")


if __name__ == "__main__":
    unittest.main()
