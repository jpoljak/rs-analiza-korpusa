import os
import tempfile
import unittest

from worker.obrada import ime_particije, obradi_map
from zajednicko.particija import particija

R = 4


def procitaj(mapa: str) -> dict[tuple[str, str], tuple[int, int]]:
    """Vraća (vrsta, ključ) -> (broj, particija datoteke) iz svih datoteka particija."""
    rezultat = {}
    for p in range(R):
        with open(os.path.join(mapa, ime_particije(p)), encoding="utf-8") as f:
            for redak in f:
                vrsta, kljuc, broj = redak.rstrip("\n").split("\t")
                rezultat[(vrsta, kljuc)] = (int(broj), p)
    return rezultat


class TestMap(unittest.TestCase):
    def setUp(self):
        self.mapa = tempfile.TemporaryDirectory()
        self.addCleanup(self.mapa.cleanup)
        self.dio = os.path.join(self.mapa.name, "dio-0000.txt")
        self.izlaz = os.path.join(self.mapa.name, "map")

    def napisi_dio(self, sadrzaj: str) -> None:
        with open(self.dio, "w", encoding="utf-8") as f:
            f.write(sadrzaj)

    def test_poznati_tekst_daje_ocekivane_retke(self):
        self.napisi_dio("Vlada je jučer donijela odluku\njučer donijela odluku\n")
        bajtova = obradi_map(self.dio, self.izlaz, R)
        podaci = procitaj(self.izlaz)

        ocekivano = {
            ("r", "vlada"): 1, ("r", "jučer"): 2, ("r", "donijela"): 2, ("r", "odluku"): 2,
            ("p", "jučer donijela"): 2, ("p", "donijela odluku"): 2,
        }
        self.assertEqual({k: v[0] for k, v in podaci.items()}, ocekivano)
        for (vrsta, kljuc), (broj, p) in podaci.items():
            self.assertEqual(p, particija(kljuc, R), kljuc)
        self.assertEqual(bajtova, sum(os.path.getsize(os.path.join(self.izlaz, ime_particije(p))) for p in range(R)))

    def test_parovi_ne_prelaze_granicu_dokumenta(self):
        self.napisi_dio("prvi drugi\ntreci cetvrti\n")
        obradi_map(self.dio, self.izlaz, R)
        self.assertNotIn(("p", "drugi treci"), procitaj(self.izlaz))

    def test_datoteka_postoji_za_svaku_particiju_i_za_praznu(self):
        self.napisi_dio("prva druga\n")  # tri ključa na 16 particija: većina particija je prazna
        obradi_map(self.dio, self.izlaz, 16)
        datoteke = sorted(os.listdir(self.izlaz))
        self.assertEqual(datoteke, [ime_particije(p) for p in range(16)])
        prazne = [d for d in datoteke if os.path.getsize(os.path.join(self.izlaz, d)) == 0]
        self.assertGreater(len(prazne), 0)

    def test_prazan_dio(self):
        self.napisi_dio("")
        self.assertEqual(obradi_map(self.dio, self.izlaz, R), 0)
        self.assertEqual(len(os.listdir(self.izlaz)), R)


if __name__ == "__main__":
    unittest.main()
