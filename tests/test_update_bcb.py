import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import update_bcb as b

class TestBCB(unittest.TestCase):
    def make_month(self,y,m,missing=False):
        r={"date":f"{y}-{m:02d}","year":y,"month":m}
        r.update({"goods_exports":10.0,"goods_imports":8.0,"goods_balance":2.0,
          "services":-1.0,"primary_income":-1.0,"secondary_income":0.5,
          "current_account":0.5,"idp":3.0})
        if missing:r["idp"]=None
        return r
    def test_complete_year_and_partial(self):
        rows=[self.make_month(2025,m) for m in range(1,13)]
        rows += [self.make_month(2026,m) for m in range(1,10)]
        a,y=b.aggregate(rows)
        self.assertEqual(len(a),1)
        self.assertEqual(a[0]["year"],2025)
        self.assertEqual(a[0]["current_account"],6.0)
        self.assertEqual(y[-1]["last_month"],9)
        self.assertEqual(y[-1]["idp"],27.0)
        b.check(a,"annual");b.check(y,"ytd")
    def test_missing_month_not_annualized(self):
        rows=[self.make_month(2025,m) for m in range(1,13) if m!=7]
        a,y=b.aggregate(rows)
        self.assertFalse(a)
        self.assertEqual(y[0]["last_month"],6)
    def test_missing_series_not_zero(self):
        rows=[self.make_month(2025,m,missing=(m==4)) for m in range(1,13)]
        a,y=b.aggregate(rows)
        self.assertFalse(a)
        self.assertEqual(y[0]["last_month"],3)
    def test_bad_identity(self):
        r=self.make_month(2025,1);r["goods_balance"]=3
        with self.assertRaises(ValueError):b.check([r],"test")

if __name__=="__main__": unittest.main()
