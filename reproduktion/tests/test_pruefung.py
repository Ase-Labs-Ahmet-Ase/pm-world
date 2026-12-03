"""Run: python -B -m unittest discover -s reproduktion/tests -v

Optional PM_TEST_PAKET selects another complete dataset (e.g. original release).
The checker implementation always comes from this correction package.
"""
import gzip, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
import paketpruefung as p

class PackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=Path(os.environ.get('PM_TEST_PAKET',HERE))
        cls.world=p.csv_rows((root/'welt.csv').read_bytes())
        cls.countries={r:p.csv_rows(gzip.decompress((root/'laender'/(r+'.csv.gz')).read_bytes())) for r in p.RUNS}
        cls.definitions=json.loads((root/'felder.json').read_bytes())['felder']
        cls.evidence=json.loads((root/'nachweis.json').read_bytes())
        cls.panel=p.csv_rows((root/'vergleich185.csv').read_bytes())
        cls.weights=p.csv_rows((root/'gewichte185.csv').read_bytes())

    def validate(self):
        return p.validate_tables(self.world,self.countries,self.definitions,self.evidence,self.panel,self.weights)

    def reject_mutation(self,row,key,value):
        old=row[key];row[key]=value
        try:
            with self.assertRaises((ValueError,KeyError)):self.validate()
        finally:row[key]=old

    def test_complete_table_semantics(self):
        self.assertEqual(self.validate()['laenderjahre'],53847)

    def test_wrong_year(self):self.reject_mutation(self.world[0],'jahr','9999')
    def test_wrong_reference(self):self.reject_mutation(self.world[0],'vergleich_ohne','FALSCH')
    def test_nan(self):self.reject_mutation(self.countries['KR_ROHNE'][0],'reale_erzeugung_mrd_we','NaN')
    def test_wrong_country(self):self.reject_mutation(self.countries['KR_ROHNE'][0],'land','ZZZ')
    def test_wrong_panel_index(self):self.reject_mutation(self.panel[-1],'pm_grund_mit_beobachteten_startgewichten','12345')

    def test_duplicate_world_key(self):
        old=self.world[-1];self.world[-1]=dict(self.world[0])
        try:
            with self.assertRaises(ValueError):self.validate()
        finally:self.world[-1]=old

    def test_duplicate_csv_header(self):
        with self.assertRaises(ValueError):p.csv_rows('jahr,jahr\n2006,2006\n')

    def test_municipal_overdelivery_rejected(self):
        with self.assertRaises(ValueError):p.city({'stadtbetriebe_anlagen_bezahlt_mrd_we':10.,'betriebsanlagen_insgesamt_bezahlt_mrd_we':2.},'Test')

    def test_full_three_points_required(self):
        with self.assertRaises(ValueError):
            p.city({'dreipunkte_bemessungsgrundlage_mrd_we':100.,'staat_3p_brutto_mrd_we':2.,'rente_3p_brutto_mrd_we':0.,'stadt_3p_brutto_mrd_we':0.,'buerger_erstverteilung_mrd_we':73.},'Test')

    def test_optimized_runner_rejects_before_import(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            (root/'rechnen_197.py').write_text("from pathlib import Path\nPath(__file__).with_name('EXECUTED').write_text('yes')\n",'utf8')
            r=subprocess.run([sys.executable,'-O','-B',str(HERE/'instrument/prueflauf.py'),'--paket',str(root),'--je','500','PLUS_UMBAU_NAHRUNG_Q500_REGEL'],capture_output=True,text=True)
            self.assertNotEqual(r.returncode,0)
            self.assertFalse((root/'EXECUTED').exists())
            self.assertIn('Abweichende Kerndatei',r.stderr)

if __name__=='__main__':unittest.main()
