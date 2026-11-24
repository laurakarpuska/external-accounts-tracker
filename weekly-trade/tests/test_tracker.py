import sys
import unittest
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import tracker as t

class TrackerTests(unittest.TestCase):
    def test_parse(self):
        html="<p>Atualizado em 23/11/2026</p><table><tr>"+"".join(
            "<td>"+x+"</td>" for x in ["Novembro/2026 ( até a 3º semana )","23.697,9","1.822,9","17.399,2","1.338,4","41.097,1","3.161,3","6.298,7","484,5"])+"</tr></table>"
        r=t.parse_prelim(html)
        self.assertEqual(r["elapsed_days"],13)
        self.assertEqual(r["imports_usd_mn"],17399.2)
        with self.assertRaises(ValueError):
            t.parse_prelim(html.replace("6.298,7","6.298,0"))
    def test_news(self):
        r=t.parse_news("<p>Publicado em 16/11/2026</p><p>Na 2ª semana de novembro de 2026,</p><p>No mês, as exportações somam US$ 15,2 bilhões e as importações, US$ 12 bilhões.</p>","https://www.gov.br/mdic/test",9)
        self.assertEqual(r["exports_usd_mn"],15200)
    def test_pilot(self):
        weekly,closed,cal=t.load(t.ROOT/"data")
        r=t.predict(weekly[-1],weekly,closed,cal)
        self.assertAlmostEqual(r["exports_h"],23697.9*19/13)
        self.assertAlmostEqual(r["balance_h"],(23697.9-17399.2)*19/13)
        self.assertEqual(r["exports_method"],"B0_fallback")
    def test_no_lookahead(self):
        weekly,closed,cal=t.load(t.ROOT/"data")
        r=t.predict(weekly[-1],weekly,closed,cal)
        future=dict(month="2026-10",available_date="2026-12-05",exports_usd_mn=1,imports_usd_mn=1,source_type="api",source_url="x")
        self.assertEqual(r,t.predict(weekly[-1],weekly,closed+[future],cal))
    def test_run(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)
            t.run(t.ROOT/"data",out,"2026-11-24")
            self.assertEqual(len(t.rows(out/"nowcasts.csv")),4)
            self.assertTrue((out/"trade.svg").exists())
            self.assertEqual(len(t.rows(out/"backtest.csv")),6)
    def test_allocation(self):
        w=[]
        for i in range(12):
            mon=f"2025-{i+1:02d}"
            date=f"2025-{i+2:02d}-05" if i<11 else "2026-01-05"
            for k,v in [("capital",30),("intermediate",70)]:
                w.append(dict(month=mon,available_date=date,cell="a",category=k,value_usd_mn=v))
        w.append(dict(month="2025-12",available_date="2026-02-01",cell="a",category="capital",value_usd_mn=500))
        result=t.allocate([dict(cell="a",value_usd_mn=100),dict(cell="b",value_usd_mn=20)],w,"2026-01","2026-01-20")
        d={r["category"]:r["value_usd_mn"] for r in result}
        self.assertAlmostEqual(d["capital"],30)
        self.assertAlmostEqual(d["intermediate"],70)
        self.assertAlmostEqual(d["unallocated"],20)
        self.assertAlmostEqual(sum(d.values()),120)

if __name__=="__main__":
    unittest.main()
