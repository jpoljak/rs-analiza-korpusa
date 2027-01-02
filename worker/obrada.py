"""Map i reduce nad datotekama; nema Redisa, pa se može pokrenuti i testirati samostalno."""
import os
from collections import Counter

from zajednicko.particija import particija
from zajednicko.tokenizacija import brojive_rijeci, parovi


def ime_particije(p: int) -> str:
    """Vraća ime datoteke particije, npr. p-03.tsv."""
    return f"p-{p:02d}.tsv"


def obradi_map(put_dijela: str, izlazna_mapa: str, r: int) -> int:
    """Broji riječi i parove u dijelu i zapisuje ih u r datoteka particija; vraća broj bajtova."""
    rijeci: Counter[str] = Counter()
    parovi_dijela: Counter[str] = Counter()
    with open(put_dijela, encoding="utf-8") as ulaz:
        for dokument in ulaz:  # jedan redak je jedan dokument
            rijeci.update(brojive_rijeci(dokument))
            parovi_dijela.update(parovi(dokument))

    retci: list[list[str]] = [[] for _ in range(r)]
    for vrsta, brojac in (("r", rijeci), ("p", parovi_dijela)):
        for kljuc, broj in brojac.items():
            retci[particija(kljuc, r)].append(f"{vrsta}\t{kljuc}\t{broj}\n")

    os.makedirs(izlazna_mapa, exist_ok=True)
    bajtova = 0
    for p in range(r):  # datoteka se piše i za praznu particiju
        put = os.path.join(izlazna_mapa, ime_particije(p))
        with open(put, "w", encoding="utf-8") as izlaz:
            izlaz.writelines(retci[p])
        bajtova += os.path.getsize(put)
    return bajtova
