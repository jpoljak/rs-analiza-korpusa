#!/usr/bin/env python3
"""Priprema korpus za obradu: izvlači tekst i dijeli ga na dijelove od cijelih dokumenata.

Izlaz: podaci/korpusi/<naziv>/dio-NNNN.txt (jedan dokument po retku) i manifest.json.
Dokument se nikad ne dijeli između dvaju dijelova, pa parovi riječi nikad ne prelaze granicu dijela.

Upotreba:
    python alati/pripremi_korpus.py hrWaC2.1.01.xml.gz --naziv hrwac-01
    python alati/pripremi_korpus.py tekstovi/ --naziv moji-tekstovi --dio-mb 8
Podržani ulazi: .xml.gz (hrWaC), .xml.zip (MaCoCu), .xml, .txt ili mapa s .txt datotekama.
"""
import argparse
import gzip
import io
import json
import os
import re
import sys
import zipfile
from typing import Iterable, Iterator

KORIJEN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MB = 1_000_000
TAG = re.compile(r"<[^>]+>")
OZNAKA = re.compile(r"<(/?)([A-Za-z]+)")


def otvori(put: str):
    """Otvara datoteku kao tekst, bez obzira na sažimanje."""
    if put.endswith(".gz"):
        return gzip.open(put, "rt", encoding="utf-8", errors="replace")
    if put.endswith(".zip"):
        z = zipfile.ZipFile(put)
        clan = max(z.infolist(), key=lambda i: i.file_size)  # najveća datoteka u arhivi
        return io.TextIOWrapper(z.open(clan), encoding="utf-8", errors="replace")
    return open(put, encoding="utf-8", errors="replace")


def dokumenti_iz_xml(put: str, leme: bool = False) -> Iterator[str]:
    """Vraća dokumente iz hrWaC ili MaCoCu XML-a, svaki kao jedan redak teksta.

    Dokument je sadržaj oznaka <doc> ili <text>. Ako ih datoteka nema (hrWaC 2.1),
    dokument je jedan odlomak <p>. U hrWaC-u je jedna riječ po retku (stupci
    odvojeni tabulatorom), a oznaka <g/> znači da sljedeća riječ ide bez razmaka.
    """
    trenutni: list[str] = []
    ima_dokumente = False
    bez_razmaka = False

    def gotov() -> Iterator[str]:
        if trenutni:
            redak = " ".join(trenutni).replace("\n", " ").strip()
            trenutni.clear()
            if redak:
                yield redak

    with otvori(put) as ulaz:
        for redak in ulaz:
            r = redak.lstrip()
            if r.startswith("<"):
                m = OZNAKA.match(r)
                if m:
                    zatvara, ime = m.group(1) == "/", m.group(2).lower()
                    if ime in ("doc", "text"):
                        ima_dokumente = True
                        yield from gotov()
                        continue
                    if ime == "p" and zatvara and not ima_dokumente:
                        yield from gotov()
                    if ime == "g":
                        bez_razmaka = True
                        continue
            if "\t" in r and not r.startswith("<"):
                stupci = r.rstrip("\n").split("\t")
                rijec = stupci[1] if leme and len(stupci) > 1 else stupci[0]
                if bez_razmaka and trenutni:
                    trenutni[-1] += rijec
                else:
                    trenutni.append(rijec)
                bez_razmaka = False
            else:
                tekst = TAG.sub(" ", r).strip()
                if tekst:
                    trenutni.append(tekst)
        yield from gotov()


def dokumenti_iz_txt(put: str) -> Iterator[str]:
    """Vraća svaki neprazni redak obične tekstualne datoteke kao jedan dokument."""
    with open(put, encoding="utf-8", errors="replace") as ulaz:
        for redak in ulaz:
            redak = redak.strip()
            if redak:
                yield redak


def dokumenti_iz_ulaza(ulaz: str, leme: bool = False) -> Iterator[str]:
    """Bira način čitanja prema ulazu: mapa s .txt datotekama, .txt ili XML."""
    if os.path.isdir(ulaz):
        for ime in sorted(os.listdir(ulaz)):
            if ime.endswith(".txt"):
                yield from dokumenti_iz_txt(os.path.join(ulaz, ime))
    elif ulaz.endswith(".txt"):
        yield from dokumenti_iz_txt(ulaz)
    else:
        yield from dokumenti_iz_xml(ulaz, leme)


def zapisi_korpus(dokumenti: Iterable[str], naziv: str, izvor: str, dio_bajtova: int,
                  korijen: str = os.path.join(KORIJEN, "podaci", "korpusi"),
                  max_bajtova: int | None = None) -> dict:
    """Zapisuje dokumente u dijelove i manifest te vraća manifest.

    Dio se zatvara kad prijeđe dio_bajtova, i to tek nakon cijelog dokumenta.
    """
    mapa = os.path.join(korijen, naziv)
    os.makedirs(mapa, exist_ok=True)
    for ime in os.listdir(mapa):  # ostaci ranije pripreme istog korpusa
        if ime.startswith("dio-") or ime == "manifest.json":
            os.remove(os.path.join(mapa, ime))

    dijelova = bajtova = n_dokumenata = u_dijelu = 0
    izlaz = None
    for dokument in dokumenti:
        if izlaz is None:
            izlaz = open(os.path.join(mapa, f"dio-{dijelova:04d}.txt"), "w", encoding="utf-8")
            dijelova += 1
            u_dijelu = 0
        redak = dokument + "\n"
        izlaz.write(redak)
        velicina = len(redak.encode("utf-8"))
        u_dijelu += velicina
        bajtova += velicina
        n_dokumenata += 1
        if u_dijelu >= dio_bajtova:
            izlaz.close()
            izlaz = None
        if max_bajtova is not None and bajtova >= max_bajtova:
            break
    if izlaz is not None:
        izlaz.close()

    manifest = {"naziv": naziv, "izvor": izvor, "dijelova": dijelova, "bajtova": bajtova,
                "dokumenata": n_dokumenata, "velicina_dijela_mb": dio_bajtova / MB}
    with open(os.path.join(mapa, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False)
    return manifest


def main() -> None:
    p = argparse.ArgumentParser(description="Priprema korpus u dijelove od cijelih dokumenata.")
    p.add_argument("ulaz", help=".xml.gz, .xml.zip, .xml, .txt ili mapa s .txt datotekama")
    p.add_argument("--naziv", required=True, help="naziv korpusa (ime mape u podaci/korpusi)")
    p.add_argument("--dio-mb", type=float, default=64, help="veličina dijela u MB (zadano 64)")
    p.add_argument("--max-mb", type=float, default=None, help="najviše toliko MB teksta (uzorak)")
    p.add_argument("--leme", action="store_true", help="koristi osnovne oblike riječi (samo hrWaC)")
    a = p.parse_args()

    if not os.path.exists(a.ulaz):
        sys.exit(f"Ulaz ne postoji: {a.ulaz}")
    max_bajtova = int(a.max_mb * MB) if a.max_mb else None
    manifest = zapisi_korpus(dokumenti_iz_ulaza(a.ulaz, a.leme), a.naziv, os.path.basename(a.ulaz.rstrip("/")),
                             int(a.dio_mb * MB), max_bajtova=max_bajtova)
    if manifest["dokumenata"] == 0:
        sys.exit("Nisam pronašao tekst. Provjeri format ulaza.")
    print(f"Korpus {a.naziv}: {manifest['dijelova']} dijelova, {manifest['dokumenata']} dokumenata, "
          f"{manifest['bajtova'] / MB:.1f} MB")


if __name__ == "__main__":
    main()
