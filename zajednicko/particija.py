"""Deterministička particija ključa; jedino mjesto na kojem se računa particija."""
import zlib


def particija(kljuc: str, r: int) -> int:
    """Vraća particiju ključa; isti rezultat u svakom procesu i na svakom računalu."""
    return zlib.crc32(kljuc.encode("utf-8")) % r
