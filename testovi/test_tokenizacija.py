import unittest

from zajednicko.tokenizacija import brojive_rijeci, parovi, rijeci


class TestTokenizacija(unittest.TestCase):
    def test_dijakritici_su_slova(self):
        self.assertEqual(rijeci("Čovjek žuri šumom, đak ćuti"), ["čovjek", "žuri", "šumom", "đak", "ćuti"])

    def test_brojevi_i_interpunkcija_nisu_slova(self):
        self.assertEqual(rijeci("Godine 2024. bilo je 15% više!"), ["godine", "bilo", "je", "više"])

    def test_brojive_rijeci_bez_uobicajenih(self):
        self.assertEqual(brojive_rijeci("Vlada je jučer donijela odluku"), ["vlada", "jučer", "donijela", "odluku"])

    def test_par_ne_preskace_uobicajene_rijeci(self):
        self.assertEqual(parovi("Vlada je jučer donijela"), ["jučer donijela"])

    def test_par_je_prva_druga_s_jednim_razmakom(self):
        self.assertEqual(parovi("prošle godine  rasle\ncijene"), ["prošle godine", "godine rasle", "rasle cijene"])

    def test_parovi_ne_prelaze_granicu_dokumenta(self):
        ukupno = parovi("ab cd") + parovi("ef gh")
        self.assertEqual(ukupno, ["ab cd", "ef gh"])
        self.assertNotIn("cd ef", ukupno)

    def test_prazan_dokument(self):
        self.assertEqual(parovi(""), [])
        self.assertEqual(parovi("jedna"), [])


if __name__ == "__main__":
    unittest.main()
