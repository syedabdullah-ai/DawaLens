"""Offline cloud retrieval tests against the original repo snapshot."""
import unittest
import cloud_core as c
class CloudTests(unittest.TestCase):
    def test_exact_codes(self):
        for q,code in [('PK 101138','PK 101138'),('PK 001612','PK 001612'),('50580-937','50580-937')]:
            r=c.lookup(q);self.assertEqual(r["status"],"identity");self.assertEqual(r["records"][0]["code"],code)
    def test_name_candidates(self):
        for q in ('Panadol','پیناڈول','Barigyl','Feralife','Valam'):
            self.assertEqual(c.lookup(q)["status"],'candidates')
        self.assertGreaterEqual(len(c.lookup('Barigyl')['records']),2)
        self.assertNotIn('blood pressure',str(c.lookup('Valam')).lower())
    def test_fail_closed(self):
        for q in ('how much Panadol should I take','xyz-no-such-product','x'*121,''):
            self.assertEqual(c.lookup(q)['status'],'unsupported')
        self.assertEqual(c.lookup('chest pain')['status'],'emergency')
    def test_sources(self):
        for q in ('https://evil.example.test/public/price?page=516','https://e.dra.gov.pk.evil.test/public/price?page=516','https://e.dra.gov.pk:evil/public/price?page=516','https://e.dra.gov.pk/public/price?page=516&other=1'):
            self.assertFalse(c.approved_source(q))
        self.assertEqual(len(c.rag.catalogue_titles()),582)
        self.assertEqual(len(c.rag.PK_RECORDS+c.rag.LABELS),23)
if __name__=='__main__':unittest.main()
