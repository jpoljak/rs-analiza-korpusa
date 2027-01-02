"""Imena svih Redis ključeva; ostali moduli ključeve ne grade sami."""

POSTAVKE = "postavke"
POSLOVI = "poslovi"
RED = "red"
U_OBRADI = "u_obradi"
DEMO_PAD_ISKORISTEN = "demo:pad_iskoristen"


def posao(id_posla: str) -> str:
    """Hash s podacima o poslu."""
    return f"posao:{id_posla}"


def map_gotovi(id_posla: str) -> str:
    """Skup brojeva gotovih dijelova."""
    return f"posao:{id_posla}:map_gotovi"


def reduce_gotovi(id_posla: str) -> str:
    """Skup brojeva gotovih particija."""
    return f"posao:{id_posla}:reduce_gotovi"


def pokusaji(id_posla: str, vrsta: str, broj: int) -> str:
    """Brojač koliko je puta zadatak preuzet."""
    return f"posao:{id_posla}:pokusaji:{vrsta}:{broj}"


def pobjednik(id_posla: str, broj: int) -> str:
    """Broj pokušaja čije se particije koriste za taj dio."""
    return f"posao:{id_posla}:pobjednik:{broj}"


def reduce_pokrenut(id_posla: str) -> str:
    """Oznaka da je reduce faza pokrenuta."""
    return f"posao:{id_posla}:reduce"


def reduce_objavljen(id_posla: str) -> str:
    """Oznaka da su reduce-zadaci objavljeni u red."""
    return f"posao:{id_posla}:reduce_objavljen"


def rezultat_particije(id_posla: str, p: int) -> str:
    """JSON rezultat jedne particije."""
    return f"posao:{id_posla}:rezultat:{p}"


def konacno(id_posla: str) -> str:
    """JSON konačni rezultat posla."""
    return f"posao:{id_posla}:konacno"


def neuspjeli(id_posla: str) -> str:
    """Hash neuspjelih zadataka: "vrsta:broj" -> opis pogreške."""
    return f"posao:{id_posla}:neuspjeli"


def obradivac(ime: str) -> str:
    """Signal da je obrađivač živ."""
    return f"obradivac:{ime}"
