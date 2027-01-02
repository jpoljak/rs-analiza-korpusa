"""Izdvajanje riječi i parova riječi iz dokumenta; jedino mjesto s tim pravilima."""
import re

UOBICAJENE = frozenset("""
i u je se na da za su od a s sa o to kao koji koja koje kojeg kojem što ne po iz će ćemo ćete
ali ili te bi biti sam smo ste si bio bila bilo bili ga ih im mu joj nije nisu još već samo
do kod prema nakon prije pri kroz kad kada ako jer pa no li ni niti ovaj ova ovo taj ta tako
sve svi više vrlo može mogu ima imati me mi vi on ona ono oni one njihov njegov njezin tu gdje
""".split())

RIJEC = re.compile(r"[^\W\d_]+")  # slova (uključujući č, ć, đ, š, ž), bez brojeva i interpunkcije


def rijeci(dokument: str) -> list[str]:
    """Vraća sve riječi dokumenta malim slovima, uključujući uobičajene."""
    return RIJEC.findall(dokument.lower())


def brojive_rijeci(dokument: str) -> list[str]:
    """Vraća riječi dokumenta bez uobičajenih riječi."""
    return [r for r in rijeci(dokument) if r not in UOBICAJENE]


def parovi(dokument: str) -> list[str]:
    """Vraća parove uzastopnih riječi unutar dokumenta, u obliku "prva druga".

    Par se preskače ako je bilo koja njegova riječ uobičajena; riječi se pritom
    ne preskaču, pa u "vlada je jučer" nema para "vlada jučer".
    """
    sve = rijeci(dokument)
    return [
        f"{a} {b}"
        for a, b in zip(sve, sve[1:])
        if a not in UOBICAJENE and b not in UOBICAJENE
    ]
