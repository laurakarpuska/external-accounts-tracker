import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import tracker as t
import advfn_archive as a

class ArchiveTests(unittest.TestCase):
    def test_seed_audit(self):
        records=t.rows(a.HISTORY/"advfn_month_end.csv")
        result=a.audit(records)
        expected=t.rows(a.HISTORY/"advfn_coverage.csv")
        self.assertEqual([{k:str(v) for k,v in r.items()} for r in result],expected)
        self.assertTrue(all(r["snapshot_date"]=="" for r in records))
        self.assertEqual(len(records),103)
    def test_parser(self):
        rows=[["Jan 2015","21","13.704","652,6","16.878","803,7"],
              ["1ª Semana","1","393","393,0","515","515,0"],
              ["2ª Semana","5","3.461","692,2","4.322","864,4"],
              ["3ª Semana","5","3.661","732,2","4.140","828,0"],
              ["4ª Semana","5","3.042","608,4","3.910","782,0"],
              ["5ª Semana","5","3.147","629,4","3.991","798,2"]]
        html="<table>"+"".join("<tr>"+"".join("<td>"+c+"</td>" for c in r)+"</tr>" for r in rows)+"</table>"
        rec=a.parse(html,"2015-01","https://example.org","2026-11-24")
        self.assertEqual(len(rec),5)
        self.assertEqual(a.audit(rec)[0]["status"],"rounding_reconciled")
        with self.assertRaises(ValueError): a.parse(html,"2015-02","https://example.org","2026-11-24")
        self.assertEqual(a.whole("20,202"),20202)
        self.assertEqual(a.daily("1,023.3"),1023.3)
