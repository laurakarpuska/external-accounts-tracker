import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import tracker as t
import backfill as b

class BackfillTests(unittest.TestCase):
    def test_discover(self):
        root="https://www.gov.br/mdic/pt-br/assuntos/noticias/2025/novembro"
        page='<a href="https://www.gov.br/mdic/pt-br/assuntos/noticias/2025/novembro/balanca-comercial-segunda-semana">Trade</a><a href="?b_start:int=30">Next</a><a href="https://example.com/balanca-semana">External</a>'
        a,p=b.discover(page,root)
        self.assertEqual(len(a),1);self.assertEqual(len(p),1)
    def test_migrated_news(self):
        page="<p>Publicado em 26/10/2026 Atualizado em 26/10/2026</p><p>Na 2ª semana de novembro de 2025, a balança comercial.</p><p>No mês, as exportações somam US$ 14,3 bilhões e as importações, US$ 12 bilhões.</p><p>Publicados nesta segunda-feira (17/11).</p>"
        r=b.extract(page,"test")
        self.assertEqual(r["month"],"2025-11")
        self.assertEqual(r["page_published_date"],"2026-10-26")
        self.assertEqual(r["body_date_candidate"],"2025-11-17")
        self.assertEqual(r["exports_mtd_usd_mn"],14300)
        self.assertEqual(r["status"],"review_required")
    def test_audit_no_lookahead(self):
        with tempfile.TemporaryDirectory() as d:
            b.audit(b.HISTORY,Path(d))
            r=t.rows(Path(d)/"snapshot_profiles.csv")
            self.assertTrue(r)
            self.assertTrue(all(x["realtime_eligible"]=="false" for x in r))
            self.assertEqual(len(r),85)

if __name__=="__main__": unittest.main()
