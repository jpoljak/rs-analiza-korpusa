import gzip
import json
import os
import tempfile
import unittest

from alati.pripremi_korpus import dokumenti_iz_ulaza, zapisi_korpus

XML = """<corpus>
<doc id="1">
<p>
Vlada\tvlada\tN
je\tbiti\tV
<g/>
,\t,\tZ
jučer\tjučer\tR
</p>
<p>
donijela\tdonijeti\tV
odluku\todluka\tN
</p>
</doc>
<doc id="2">
<p>
Drugi\tdrugi\tA
dokument\tdokument\tN
</p>
</doc>
</corpus>
"""

XML_BEZ_DOKUMENATA = """<corpus>
<p>
prvi\tprvi\tA
odlomak\todlomak\tN
</p>
<p>
drugi\tdrugi\tA
odlomak\todlomak\tN
</p>
</corpus>
"""


class TestPriprema(unittest.TestCase):
    def setUp(self):
        self.mapa = tempfile.TemporaryDirectory()
        self.addCleanup(self.mapa.cleanup)

    def napisi_gz(self, ime: str, sadrzaj: str) -> str:
        put = os.path.join(self.mapa.name, ime)
        with gzip.open(put, "wt", encoding="utf-8") as f:
            f.write(sadrzaj)
        return put

    def test_dokumenti_iz_xml_s_oznakama_doc(self):
        put = self.napisi_gz("a.xml.gz", XML)
        self.assertEqual(list(dokumenti_iz_ulaza(put)),
                         ["Vlada je, jučer donijela odluku", "Drugi dokument"])

    def test_bez_oznaka_dokumenta_odlomak_je_dokument(self):
        put = self.napisi_gz("b.xml.gz", XML_BEZ_DOKUMENATA)
        self.assertEqual(list(dokumenti_iz_ulaza(put)), ["prvi odlomak", "drugi odlomak"])

    def test_nijedan_dokument_nije_prerezan(self):
        dokumenti = [f"dokument broj {i} " + "riječ " * 20 for i in range(50)]
        korijen = os.path.join(self.mapa.name, "korpusi")
        # dio od 300 bajtova: svaki dio zatvara se tek nakon cijelog dokumenta
        manifest = zapisi_korpus(dokumenti, "mali", "test", 300, korijen=korijen)

        procitano = []
        for i in range(manifest["dijelova"]):
            with open(os.path.join(korijen, "mali", f"dio-{i:04d}.txt"), encoding="utf-8") as f:
                procitano += f.read().splitlines()
        self.assertEqual(procitano, dokumenti)
        self.assertEqual(manifest["dokumenata"], len(dokumenti))
        self.assertGreater(manifest["dijelova"], 1)

    def test_manifest_odgovara_sadrzaju(self):
        put = self.napisi_gz("a.xml.gz", XML)
        korijen = os.path.join(self.mapa.name, "korpusi")
        zapisi_korpus(dokumenti_iz_ulaza(put), "xml", "a.xml.gz", 64_000_000, korijen=korijen)
        with open(os.path.join(korijen, "xml", "manifest.json"), encoding="utf-8") as f:
            manifest = json.load(f)
        with open(os.path.join(korijen, "xml", "dio-0000.txt"), encoding="utf-8") as f:
            retci = f.read().splitlines()
        self.assertEqual(manifest["dijelova"], 1)
        self.assertEqual(manifest["dokumenata"], len(retci))
        self.assertEqual(manifest["bajtova"], os.path.getsize(os.path.join(korijen, "xml", "dio-0000.txt")))


if __name__ == "__main__":
    unittest.main()
