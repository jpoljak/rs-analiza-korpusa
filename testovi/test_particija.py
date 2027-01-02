import os
import subprocess
import sys
import unittest

from zajednicko.particija import particija

KORIJEN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def pokreni(izraz: str, sjeme: str) -> str:
    """Pokreće izraz u novom procesu s danim PYTHONHASHSEED i vraća njegov ispis."""
    env = dict(os.environ, PYTHONHASHSEED=sjeme, PYTHONPATH=KORIJEN)
    izlaz = subprocess.run([sys.executable, "-c", f"print({izraz})"], env=env,
                           capture_output=True, text=True, check=True, cwd=KORIJEN)
    return izlaz.stdout.strip()


class TestParticija(unittest.TestCase):
    def test_ista_particija_u_procesima_s_razlicitim_sjemenom(self):
        izraz = "__import__('zajednicko.particija', fromlist=['x']).particija('prošle godine', 16)"
        self.assertEqual(pokreni(izraz, "1"), pokreni(izraz, "2"))
        self.assertEqual(pokreni(izraz, "1"), str(particija("prošle godine", 16)))

    def test_particije_su_u_rasponu(self):
        for r in (1, 4, 16):
            for kljuc in ("a", "riječ", "prošle godine", "čćđšž"):
                self.assertTrue(0 <= particija(kljuc, r) < r)

    def test_hash_nije_deterministican(self):
        """Pokazuje zašto se hash() ne koristi: rezultat ovisi o PYTHONHASHSEED."""
        self.assertNotEqual(pokreni("hash('riječ')", "1"), pokreni("hash('riječ')", "2"))


if __name__ == "__main__":
    unittest.main()
