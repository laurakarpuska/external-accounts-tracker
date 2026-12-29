import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from update_external_projection_20261228 import calculate


class ProjectionUpdateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = calculate()

    def test_observations_and_original(self):
        self.assertAlmostEqual(self.r["observed_jan_nov_2026"]["idp"], 96.0656)
        self.assertAlmostEqual(self.r["observed_jan_nov_2026"]["current_account"], -58.5078)
        self.assertEqual(self.r["old_2026"]["idp"], 88)
        self.assertEqual(self.r["old_2027"]["idp"], 85)

    def test_bridges(self):
        for year in ("2026", "2027"):
            p = self.r["updated_" + year]
            self.assertAlmostEqual(p["current_account"], sum(p[k] for k in
                ("goods_balance", "services", "primary_income", "secondary_income")))
        for k in ("goods_exports", "goods_imports", "services", "primary_income", "idp"):
            self.assertAlmostEqual(sum(self.r["revision_2026_steps"][k].values()),
                                   self.r["revisions"]["2026"][k])
        self.assertAlmostEqual(sum(self.r["forward_revision_bridge"].values()),
                               self.r["revisions"]["2027"]["current_account"])

    def test_data_only_and_alternative(self):
        self.assertEqual(self.r["updated_2027"]["idp"], 85)
        self.assertEqual(self.r["old_2027"]["assumptions"], self.r["updated_2027"]["assumptions"])
        self.assertAlmostEqual(self.r["updated_2026"]["idp"], 100.1626666667)
        self.assertAlmostEqual(self.r["alternative_2027_carry"]["idp"], 97.1626666667)
        self.assertTrue(math.isclose(self.r["updated_2026"]["oil_balance"],
                                     self.r["old_2026"]["oil_balance"]))


if __name__ == "__main__":
    unittest.main()
