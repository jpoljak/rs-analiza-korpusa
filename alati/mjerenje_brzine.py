#!/usr/bin/env python3
"""Mjerenje brzine brojanja riječi i parova riječi na stvarnom korpusu.

Skripta radi isto što i map faza u sustavu: tekst dijeli na dijelove
(zadano 64 MB) i u svakom dijelu broji riječi i parove riječi, bez
uobičajenih riječi. Mjeri koliko brzo to radi JEDAN proces i iz toga
procjenjuje trajanje za cijelu arhivu.

Potrebno je samo Python 3.9 ili noviji, bez dodatnih paketa.

Upotreba:
    python3 mjerenje_brzine.py hrWaC2.1.01.xml.gz
    python3 mjerenje_brzine.py MaCoCu-hr-2.0.xml.zip
    python3 mjerenje_brzine.py hrWaC2.1.01.xml.gz --leme        (broji osnovne oblike)
    python3 mjerenje_brzine.py hrWaC2.1.01.xml.gz --mb 128      (manji uzorak)

Podržani ulazi: .xml.gz (hrWaC, vertikalni format), .xml.zip (MaCoCu),
obični .xml ili .txt.
"""
import argparse
import gzip
import io
import os
import re
import sys
import time
import zipfile
from collections import Counter

UOBICAJENE = set("""
i u je se na da za su od a s sa o to kao koji koja koje kojeg kojem što ne po iz će ćemo ćete
ali ili te bi biti sam smo ste si bio bila bilo bili ga ih im mu joj nije nisu još već samo
do kod prema nakon prije pri kroz kad kada ako jer pa no li ni niti ovaj ova ovo taj ta tako
sve svi više vrlo može mogu ima imati me mi vi on ona ono oni one njihov njegov njezin tu gdje
""".split())

RIJEC = re.compile(r"[^\W\d_]+")   # slova, bez brojeva i interpunkcije (uključuje č ć š ž đ)
TAG = re.compile(r"<[^>]+>")
OZNAKA = re.compile(r"<(/?)([A-Za-z]+)")
MB = 1_000_000                     # decimalni megabajt; GB = 10^9 bajtova


def otvori(put):
    """Otvara korpus kao tekst, bez obzira na sažimanje."""
    if put.endswith(".gz"):
        return gzip.open(put, "rt", encoding="utf-8", errors="replace")
    if put.endswith(".zip"):
        z = zipfile.ZipFile(put)
        clan = max(z.infolist(), key=lambda i: i.file_size)   # najveća datoteka u arhivi
        return io.TextIOWrapper(z.open(clan), encoding="utf-8", errors="replace")
    return open(put, encoding="utf-8", errors="replace")


def izvuci_tekst(put, izlaz, max_bajtova, leme):
    """Pretvara XML korpus u čisti tekst.

    hrWaC je u vertikalnom formatu: jedna riječ po retku, stupci odvojeni
    tabulatorom (oblik, lema, ...). MaCoCu ima tekst odlomka unutar oznake <p>.
    Svaki dokument zapisuje se u svoj redak. Vrlo dugi dokumenti zapisuju se
    u više redaka (najviše oko 200 kB po retku), da se dijelovi od 64 MB mogu
    točno odrezati.
    """
    dokumenti = 0          # oznake <doc> ili <text>
    odlomci = 0            # oznake <p>
    bajtova = 0
    oznake = Counter()     # koje se oznake pojavljuju, za provjeru formata
    trenutni = []
    duljina = 0
    spoji = False          # oznaka <g/> u hrWaC-u: sljedeći znak ide bez razmaka (npr. zarez)

    def zapisi(van):
        nonlocal bajtova, duljina
        if trenutni:
            redak = " ".join(trenutni).replace("\n", " ") + "\n"
            van.write(redak)
            bajtova += len(redak.encode("utf-8"))
            trenutni.clear()
            duljina = 0

    with otvori(put) as ulaz, open(izlaz, "w", encoding="utf-8") as van:
        for redak in ulaz:
            r = redak.lstrip()
            if r.startswith("<"):
                m = OZNAKA.match(r)
                if m:
                    zatvara, ime = m.group(1), m.group(2).lower()
                    oznake[("/" if zatvara else "") + ime] += 1
                    if ime in ("doc", "text"):
                        if not zatvara:
                            dokumenti += 1
                        zapisi(van)
                        if bajtova >= max_bajtova:
                            break
                        continue
                    if ime == "p" and not zatvara:
                        odlomci += 1
                    if ime == "p" and zatvara and dokumenti == 0:
                        zapisi(van)            # bez oznaka dokumenta: jedan odlomak po retku
                        if bajtova >= max_bajtova:
                            break
                    if ime == "g":
                        spoji = True
                        continue
            if "\t" in r and not r.startswith("<"):
                stupci = r.rstrip("\n").split("\t")
                rijec = stupci[1] if leme and len(stupci) > 1 else stupci[0]
                if spoji and trenutni:
                    trenutni[-1] += rijec
                else:
                    trenutni.append(rijec)
                duljina += len(rijec) + 1
                spoji = False
            else:
                tekst = TAG.sub(" ", r).strip()
                if tekst:
                    trenutni.append(tekst)
                    duljina += len(tekst) + 1
            if duljina > 200_000:
                zapisi(van)
                if bajtova >= max_bajtova:
                    break
        zapisi(van)
    return dokumenti, odlomci, bajtova, oznake


def broji(put_teksta, dio_bajtova):
    """Broji riječi i parove po dijelovima, kao map zadaci u sustavu."""
    ukupno_rijeci = 0
    dijelovi = []          # (bajtova, različitih riječi, različitih parova)
    uni, bi = Counter(), Counter()
    u_dijelu = 0
    pocetak = time.perf_counter()
    with open(put_teksta, encoding="utf-8") as f:
        for dok in f:
            sve = RIJEC.findall(dok.lower())
            ukupno_rijeci += len(sve)
            w = [x for x in sve if x not in UOBICAJENE]
            uni.update(w)
            bi.update(zip(w, w[1:]))          # parovi samo unutar retka (dokumenta)
            u_dijelu += len(dok.encode("utf-8"))
            if u_dijelu >= dio_bajtova:
                dijelovi.append((u_dijelu, len(uni), len(bi)))
                uni, bi, u_dijelu = Counter(), Counter(), 0
    if u_dijelu:
        dijelovi.append((u_dijelu, len(uni), len(bi)))
    trajanje = time.perf_counter() - pocetak
    return ukupno_rijeci, dijelovi, trajanje


def broj(n, dec=0):
    """Hrvatski zapis broja: točka za tisuće, zarez za decimale."""
    s = f"{n:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def main():
    p = argparse.ArgumentParser(description="Mjerenje brzine brojanja riječi na korpusu.")
    p.add_argument("korpus", help="datoteka korpusa (.xml.gz, .xml.zip, .xml ili .txt)")
    p.add_argument("--mb", type=int, default=256, help="veličina uzorka čistog teksta u MB (zadano 256)")
    p.add_argument("--dio-mb", type=int, default=64, help="veličina jednog dijela u MB (zadano 64)")
    p.add_argument("--arhiva-gb", type=float, default=50, help="pretpostavljena veličina arhive u GB (zadano 50)")
    p.add_argument("--leme", action="store_true", help="broji osnovne oblike riječi (samo hrWaC)")
    a = p.parse_args()

    if not os.path.exists(a.korpus):
        sys.exit(f"Datoteka ne postoji: {a.korpus}")

    tekst = os.path.splitext(os.path.basename(a.korpus))[0] + ".uzorak.txt"
    print(f"1/2 Izvlačim tekst iz {a.korpus} (najviše {a.mb} MB) ...")
    t0 = time.perf_counter()
    dokumenti, odlomci, bajtova, oznake = izvuci_tekst(a.korpus, tekst, a.mb * MB, a.leme)
    print(f"    gotovo za {time.perf_counter() - t0:.0f} s, uzorak je u {tekst}")
    print("    najčešće oznake u datoteci: " + ", ".join(f"<{k}> {broj(v)}" for k, v in oznake.most_common(6)))
    if bajtova == 0:
        sys.exit("Nisam pronašao tekst. Provjeri je li ovo hrWaC ili MaCoCu datoteka.")

    print(f"2/2 Brojim riječi i parove u dijelovima od {a.dio_mb} MB ...")
    rijeci, dijelovi, trajanje = broji(tekst, a.dio_mb * MB)

    brzina = bajtova / MB / trajanje
    bpr = bajtova / rijeci
    if dokumenti:
        jedinica, n_jed = "dokumentu", dokumenti
    elif odlomci:
        jedinica, n_jed = "odlomku", odlomci
    else:
        jedinica, n_jed = None, 0
    rpd = rijeci / n_jed if n_jed else 0
    arhiva = a.arhiva_gb * 1e9
    arhiva_rijeci = arhiva / bpr
    arhiva_dok = arhiva_rijeci / rpd if dokumenti else 0
    min_jedan = arhiva / MB / brzina / 60
    pun = [d for d in dijelovi if d[0] >= a.dio_mb * MB * 0.9] or dijelovi
    raz_rijeci = sum(d[1] for d in pun) / len(pun)
    raz_parova = sum(d[2] for d in pun) / len(pun)

    print()
    print("REZULTATI MJERENJA")
    print(f"  Uzorak:                    {broj(bajtova / MB, 1)} MB čistog teksta")
    print(f"  Dokumenata u uzorku:       {broj(dokumenti) if dokumenti else 'nema oznaka dokumenta'}")
    print(f"  Odlomaka u uzorku:         {broj(odlomci)}")
    print(f"  Riječi u uzorku:           {broj(rijeci)}")
    if jedinica:
        print(f"  Prosječno riječi po {jedinica}: {broj(rpd)}")
    print(f"  Prosječno bajtova po riječi (s razmacima i interpunkcijom): {broj(bpr, 2)}")
    print(f"  Trajanje brojanja:         {broj(trajanje, 1)} s")
    print(f"  Brzina jednog procesa:     {broj(brzina, 1)} MB/s")
    print(f"  Jedan dio od {a.dio_mb} MB ima prosječno {broj(raz_rijeci)} različitih riječi"
          f" i {broj(raz_parova)} različitih parova")
    print()
    print(f"PROCJENA ZA ARHIVU OD {broj(a.arhiva_gb)} GB")
    print(f"  Riječi:                    oko {broj(arhiva_rijeci / 1e9, 1)} milijardi")
    if dokumenti:
        print(f"  Dokumenata (prosjek kao u uzorku): oko {broj(arhiva_dok / 1e6, 1)} milijuna")
    print(f"  Broj dijelova od {a.dio_mb} MB:   oko {broj(arhiva / (a.dio_mb * MB))}")
    print(f"  Jedan proces:              oko {broj(min_jedan)} min")
    for n in (2, 4, 8):
        print(f"  {n} obrađivača (idealno):     oko {broj(min_jedan / n, 1)} min")
    print()
    print("Napomena: mjeri se samo brojanje. U sustavu map zadatak još zapisuje particije,")
    print("pa će stvarna brzina biti nešto manja. Idealno ubrzanje vrijedi samo dok ima")
    print("slobodnih jezgri i dok disk stiže čitati.")
    print()
    print("REČENICA ZA PRIJAVU (provjeri prije upotrebe):")
    print(f"  Na uzorku od {broj(bajtova / MB)} MB stvarnog teksta jedan je proces brojao oko "
          f"{broj(brzina)} MB/s, što je oko {broj(min_jedan)} minuta za arhivu od "
          f"{broj(a.arhiva_gb)} GB (oko {broj(arhiva_rijeci / 1e9, 1)} milijardi riječi"
          + (f", oko {broj(arhiva_dok / 1e6, 1)} milijuna dokumenata)." if dokumenti else ")."))


if __name__ == "__main__":
    main()
