#!/usr/bin/env python3
"""Pravi sintetički korpus sličan hrvatskom tekstu, za razvoj i demonstracije.

Riječi dolaze iz Zipfove razdiobe (nekoliko riječi je vrlo često, većina rijetka),
uključuju dijakritike i uobičajene riječi, a duljine dokumenata su različite.
Isto sjeme daje uvijek isti korpus. Izlaz je u formatu kao iz pripremi_korpus.py.

Upotreba:
    python alati/napravi_testni_korpus.py --mb 50 --dio-mb 2 --naziv test-50
    python alati/napravi_testni_korpus.py --mb 300 --dio-mb 16 --naziv test-300
"""
import argparse
import itertools
import os
import random
import sys
from typing import Iterator

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from alati.pripremi_korpus import MB, zapisi_korpus  # noqa: E402
from zajednicko.tokenizacija import UOBICAJENE  # noqa: E402

SOGLASNICI = ["b", "c", "č", "ć", "d", "đ", "f", "g", "h", "j", "k", "l", "m", "n", "p", "r", "s", "š",
              "t", "v", "z", "ž", "st", "pr", "tr", "sk", "zn", "dj", "vr", "kr", "gr", "ns", "nj", "lj"]
SAMOGLASNICI = ["a", "e", "i", "o", "u"]
ZAVRSETCI = ["a", "e", "i", "o", "u", "om", "ima", "ih", "og", "em", "ni", "na", "ne", "nje", "ost", "ti"]
VELICINA_RJECNIKA = 30_000


def napravi_rjecnik(slucajni: random.Random) -> list[str]:
    """Vraća rječnik poredan po čestoti: uobičajene riječi su među najčešćima."""
    rijeci: set[str] = set()
    while len(rijeci) < VELICINA_RJECNIKA:
        broj_slogova = slucajni.choice([1, 2, 2, 3, 3, 4])
        slogovi = [slucajni.choice(SOGLASNICI) + slucajni.choice(SAMOGLASNICI) for _ in range(broj_slogova)]
        rijec = "".join(slogovi) + slucajni.choice(ZAVRSETCI)
        if rijec not in UOBICAJENE:
            rijeci.add(rijec)
    rjecnik = sorted(rijeci)
    slucajni.shuffle(rjecnik)
    uobicajene = sorted(UOBICAJENE)
    slucajni.shuffle(uobicajene)
    for i, rijec in enumerate(uobicajene):  # svako drugo mjesto među najčešćima
        rjecnik[2 * i] = rijec
    return rjecnik


def dokumenti(slucajni: random.Random) -> Iterator[str]:
    """Beskonačan niz dokumenata; svaki je jedan redak teksta."""
    rjecnik = napravi_rjecnik(slucajni)
    kumulativne = list(itertools.accumulate(1 / (mjesto + 1) for mjesto in range(len(rjecnik))))
    while True:
        duljina = max(5, int(slucajni.lognormvariate(5.0, 1.0)))  # oko 150 riječi, ali i vrlo dugi
        rijeci = slucajni.choices(rjecnik, cum_weights=kumulativne, k=duljina)
        dijelovi: list[str] = []
        pocetak_recenice = True
        for rijec in rijeci:
            if pocetak_recenice:
                rijec = rijec.capitalize()
                pocetak_recenice = False
            if slucajni.random() < 0.07:
                rijec += slucajni.choice([".", ".", "!", "?"])
                pocetak_recenice = True
            elif slucajni.random() < 0.08:
                rijec += ","
            elif slucajni.random() < 0.02:
                rijec += " " + str(slucajni.randint(1, 2026))
            dijelovi.append(rijec)
        yield " ".join(dijelovi)


def main() -> None:
    p = argparse.ArgumentParser(description="Sintetički testni korpus.")
    p.add_argument("--mb", type=float, required=True, help="ukupna veličina u MB")
    p.add_argument("--dio-mb", type=float, required=True, help="veličina jednog dijela u MB")
    p.add_argument("--naziv", required=True, help="naziv korpusa")
    p.add_argument("--sjeme", type=int, default=1, help="sjeme slučajnih brojeva (zadano 1)")
    a = p.parse_args()

    slucajni = random.Random(a.sjeme)
    manifest = zapisi_korpus(dokumenti(slucajni), a.naziv, f"sintetički, sjeme {a.sjeme}",
                             int(a.dio_mb * MB), max_bajtova=int(a.mb * MB))
    print(f"Korpus {a.naziv}: {manifest['dijelova']} dijelova, {manifest['dokumenata']} dokumenata, "
          f"{manifest['bajtova'] / MB:.1f} MB")


if __name__ == "__main__":
    main()
