"""More letters for the game's text boxes, for hint texts that the player writes (planworld.py).

The font (0F:5000) has empty tiles, and a table (1C:4641) says which tile each character has. "#" is the player's name in the game's
texts, so the sign has another code."""
FONT_BANK, FONT_ADDR = 0x0F, 0x5000
MAP_BANK, MAP_ADDR = 0x1C, 0x4641
FIRST_TILE, EMPTY_TILE = 0x5E, 0x5F  # the tiles from $5E to $6C are empty (they look like EMPTY_TILE)

SIGNS = {  # character: its code, its pixels (8 rows, "/" is a new row)
    "#": (0x60, ".#..#/.#..#/######/.#..#/######/#..#/#..#"),
    "$": (0x24, "...#/.####/#..#/.###/..#.#/####/..#"),
    "%": (0x25, ".##..#/.##.#/...#/..#/.#/#.##/..##"),
    "*": (0x2A, "/..#/#.#.#/.###/#.#.#/..#"),
    "+": (0x2B, "/...#/...#/.#####/..#/..#"),
    "/": (0x2F, ".....#/....#/....#/...#/..#/..#/.#"),
    "<": (0x3C, "....#/...#/..#/.#/..#/...#"),
    "=": (0x3D, "//.#####//#####"),
    ">": (0x3E, ".#/..#/...#/..#/.#/#"),
    "@": (0x40, "..###/.#...#/#..###/#.#..#/#.#.##/#/.####"),
    "[": (0x5B, "..###/..#/..#/.#/.#/.#/.###"),
    "]": (0x5D, "..###/....#/....#/...#/...#/...#/.###"),
    "~": (0x7E, "///..#..#/.#.##"),
}
OLD_LETTERS = {"\xDF": (0x8D, 0x54), "\xC4": (0x8E, 0x55), "\xD6": (0x8F, 0x56), "\xDC": (0x90, 0x57)}  # in the font, but without a code
ACCENTS = {"\xE0": 0x80, "\xE2": 0x81, "\xE4": 0x82, "\xE8": 0x83, "\xE9": 0x84, "\xEA": 0x85, "\xF9": 0x86, "\xFB": 0x87, "\xFC": 0x88, "\xF4": 0x89, "\xF6": 0x8A,
           "\xE7": 0x8B, "\xEE": 0x8C}  # (utils.py _CHARACTERS)
PLAIN = "!\"&'(),-.:;?"
NAME, NAME_CODES = "[name]", b"#####"  # the player's name


def canWrite(c):
    return c.isascii() and c.isalnum() or c in PLAIN or c in SIGNS or c in OLD_LETTERS or c in ACCENTS


def encode(text):
    """The text as the game has it: lines of 16, words are not cut"""
    codes = {c: code for c, (code, _) in {**SIGNS, **OLD_LETTERS}.items()} | ACCENTS | {"'": 0x5E}
    lines = [b""]
    for word in text.split():
        word = b"".join(NAME_CODES if n % 2 else bytes(codes.get(c, ord(c)) for c in part) for n, part in enumerate(_split(word)))
        if lines[-1] and len(lines[-1]) + 1 + len(word) <= 16:
            lines[-1] += b" " + word
        elif lines[-1]:
            lines.append(word)
        else:
            lines[-1] = word
    return b"".join(line.ljust(16) for line in lines).rstrip() + b"\xFF"


def _split(word):
    """The word's parts between names: every second part is one"""
    parts = []
    for n, part in enumerate(word.split(NAME)):
        parts += [NAME, part] if n else [part]
    return parts


def addSigns(rom):
    font, table = rom.banks[FONT_BANK], rom.banks[MAP_BANK]
    def tileAt(tile):
        return FONT_ADDR - 0x4000 + tile * 16
    empty = bytes(font[tileAt(EMPTY_TILE):tileAt(EMPTY_TILE + 1)])
    for tile, (code, rows) in enumerate(SIGNS.values(), FIRST_TILE):
        assert bytes(font[tileAt(tile):tileAt(tile + 1)]) == empty, "font tile $%02X in use" % tile
        data = bytearray()
        for row in (rows.split("/") + [""] * 8)[:8]:
            pixels = 0xFF ^ sum(0x80 >> x for x, c in enumerate(row) if c == "#")  # (light on dark)
            data += bytes([pixels, pixels])
        font[tileAt(tile):tileAt(tile + 1)] = data
        table[MAP_ADDR - 0x4000 + code] = tile
    for code, tile in OLD_LETTERS.values():
        table[MAP_ADDR - 0x4000 + code] = tile
