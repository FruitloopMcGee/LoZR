"""Seeds as words: what is typed (any text; hexadecimal digits: the bytes themselves, as LoZR shows a seed it rolled) and the bytes the
randomizer works with. No other imports: rom.py uses this."""
import binascii
import re
import unicodedata

STORED = 0x20  # bytes of it kept in the ROM (patches/bank3e.py)


def clean(typed):
    """Without spaces around it, and without ~ (the end of a text in the settings string)"""
    return unicodedata.normalize("NFC", typed.replace("~", "")).strip()


def seedBytes(typed):
    """None: no seed typed. Capital letters make no difference"""
    text = clean(typed)
    if not text:
        return None
    try:
        return binascii.unhexlify(text)
    except ValueError:  # (an odd number of digits, or no digits)
        return text.lower().encode("utf-8", "replace")


def seedName(seed):
    """The word the bytes are, if typing it gives the same bytes; else their hexadecimal digits"""
    try:
        text = seed.decode("utf-8", "ignore" if len(seed) == STORED else "strict")
        if text.isprintable() and seedBytes(text) == text.encode("utf-8"):
            return text
    except UnicodeDecodeError:
        pass
    return seed.hex().upper()


def storedSeed(data):
    """The seed in the STORED bytes of a ROM: they end with zeros, those of a rolled one (16 bytes) are its own"""
    short = data.rstrip(b"\0")
    return data[:16] if not short or 8 < len(short) <= 16 and seedName(short) == short.hex().upper() else short


def fileName(name):
    """Plain letters (no accents, others: _), so that any device takes it"""
    plain = "".join(c for c in unicodedata.normalize("NFD", name) if not unicodedata.combining(c))
    return re.sub(r'[^ -~]|[<>:"/\\|?*]', "_", plain).strip(". ") or "_"
