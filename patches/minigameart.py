"""The pictures over the doors of the minigames' hall (patches/minigames.py), and the doorway. 16x16 each: . the wall, 1 and 2 the picture's own colors, 3 black"""
from patches import pieceart
RED, BROWN, BLUE = ((31, 31, 31), (30, 4, 4)), ((29, 19, 8), (18, 8, 2)), ((18, 26, 31), (6, 10, 26))  # the colors 1 and 2
ICONS = {
    "gallery": ("red", """
        .....333333..... ...3322222233... ..322222222223.. .32221111112223. .32211111111223. 3221112222111223 3221122222211223 3221122112211223
        3221122112211223 3221122222211223 3221112222111223 .32211111111223. .32221111112223. ..322222222223.. ...3322222233... .....333333....."""),
    "lens": ("blue", """
        3333333333333333 3111133333311113 31223......32213 31223..33..32213 31223..33..32213 31223......32213 3122333..3332213 3122223..3222213
        3122223....32213 3333333333333333 3111111111111113 3111113333111113 3111113..3111113 3111111331111113 3222222222222223 3333333333333333"""),  # an open chest with a key: as large as it can be, with colors of its own (KEY)
    "chests": ("brown", """
        .....333333..... ....31111113.... ....31111113.... ....33333333.... ....32211223.... ....32222223.... ....33333333.... ................
        .333333..333333. 3111111331111113 3111111331111113 3333333333333333 3221122332211223 3222222332222223 3333333333333333 ................"""),
    "pots": ("brown", """
        ....33333333.... ...3222222223... ...3233333323... ...3222222223... ....31111113.... ...3211111123... ..321111111123.. .32111111111123.
        .32111111111223. .32211111111223. .32221111112223. ..322222222223.. ..322222222223.. ...3222222223... ....33333333.... ................"""),
    "copycat": ("blue", """
        ................ .....33333333333 .....32222222223 .....32111111123 .....33333333323 .....323.....323 .....323.....323 .....323.....323
        .....323.....323 ..333323..333323 .3222223.3222223 3221122332211223 3222222332222223 3222223.3222223. .33333...33333.. ................"""),
    "maze": ("brown", """
        3333333333333333 3222222222222223 3211111112111123 3211111112111123 3211222112112223 3211211112111123 3211211112111123 3222211222221123
        3211111111121123 3211111111121123 3211222222121123 3211211111121123 3211211111121123 3211211222221123 1111211111111111 1111211111111111"""),
    "cuccos": ("red", """
        ...22.22........ ...22222........ ...33333........ ..3111113....... ..3131113.....33 2231111113...313 2221111111333113 .232111111111113
        .232111111111113 ..31111133311113 ..31111111111113 ...311111111113. ....3311111133.. ......333333.... ......2...2..... .....22..22....."""),
    "digging": ("blue", (0x2C, 0x0960)),  # the same: half as wide, as in the inventory
    "bowling": ("blue", (0x2C, 0x0800)),
    "slots": ("brown", """
        ................ ................ 3333333333333333 3222222222222223 3222222222222223 3333333333333333 3111111111111113 3133313331333113
        3111311131113113 3113111311131113 3113111311131113 3113111311131113 3111111111111113 3333333333333333 3222222222222223 3333333333333333"""),
    "roulette": ("red", """
        .....333333..... ...3322332233... ..322233332223.. .32223333322233. .33222333222333. 3333222332223333 3333321111233333 3222221331222223
        3222221331222223 3333321111233333 3333222332223333 .33222333222333. .33222333322223. ..322233332223.. ...3322332233... .....333333....."""),
}
HALF_WIDE = (0x0800, 0x0B00)   # there: the items of the inventory
DOOR = """
    3333333333333333 3222222222222223 3211111111111123 3213333333333123 3213333333333123 3213333333333123 3213333333333123 3213333333333123
    3213333333333123 3213333333333123 3213333333333123 3213333333333123 3213333333333123 3213333333333123 3213333333333123 3213333333333123"""


KEY = (31, 31, 17), (29, 23, 11), (21, 13, 5), (0, 0, 0)


def rows(text):
    found = text.split()
    assert len(found) == 16 and all(len(row) == 16 for row in found), [(n, len(row)) for n, row in enumerate(found) if len(row) != 16]
    return [[0 if ch == "." else int(ch) for ch in row] for row in found]


def tiles(grid):
    """The four tiles of an object: upper left, upper right, lower left, lower right"""
    return b"".join(bytes(sum((grid[y + row][x + n] >> plane & 1) << 7 - n for n in range(8)) for row in range(8) for plane in (0, 1)) for y in (0, 8) for x in (0, 8))


def icon(rom, name):
    """Its tiles"""
    picture = ICONS[name][1]
    if isinstance(picture, str):
        return tiles(rows(picture))
    bank, at = picture
    halves = [bytes(rom.banks[bank][at + n:at + n + 32]) for n in (0, 32)]
    if HALF_WIDE[0] <= at < HALF_WIDE[1]:  # (in the middle)
        whole = halves[0]
        halves = [bytes(b >> 4 for b in whole), bytes(b << 4 & 0xFF for b in whole)]
    return halves[0][:16] + halves[1][:16] + halves[0][16:] + halves[1][16:]


# The gallery's room. The curtain and the counter, 16x16
CURTAIN = """
    3333333333333333 1111111111111111 3333333333333333 2222232222222322 2122232221222322 2122332221223322 2122322221223222 2122322221223222
    2122322221223222 2122322221223222 2122332221223322 2122232221222322 2222232222222322 2222232222222322 1111131111111311 3333333333333333"""
COUNTER = """
    3333333333333333 .1.1.1.1.1.1.1.1 1111111111111111 1111111111111111 1111111111111111 3333333333333333 2222222222222222 2222222322222223
    2222222322222223 2222222322222223 2222222322222223 2222222322222223 2222222322222223 2222222322222223 2222222222222222 3333333333333333"""
# 8x8: what hangs at both ends of the rails, and its lower end
DRAPE = "21223223 " * 8, "21223223 21223223 21223223 22223223 22222223 33333333 11111111 33333333"
# Two of the wall behind the counter, two of what is behind the targets (one with a rail), and the colors of each two
BRICK = ("00000000 " * 7 + "11111111", "00000001 " * 7 + "11111111"), ((16, 10, 5), (12, 7, 3), (7, 4, 1), (0, 0, 0))
BACK = ("00000000 00000000 00010000 00000000 00000000 00000000 00000000 00000000", "00000000 00000100 00000000 00000000 00000000 00000000 11111111 22222222"), ((2, 11, 6), (6, 17, 9), (1, 7, 4), (0, 0, 0))
HOST, SHY_GUY, PAINTER = 0xC4, 0x58, (0xCC, 0xCD)  # the sheets of the game with the rabbit who runs the gallery, with the Shy Guy, and with the painter
BOO = (0x97, 12)                # the sheet of the game with him, and which of its sprites he is


def small(text):
    """An 8x8 tile"""
    return b"".join(bytes(sum((int(ch) >> plane & 1) << 7 - n for n, ch in enumerate(row)) for plane in (0, 1)) for row in text.split())


def sheet(rom, number):
    """16 tiles of the game: a room's sprites are four such sheets"""
    bank, at = (0x35, 0x31, 0x2E)[number >> 6], (number & 0x3F) * 0x100
    return rom.banks[bank][at:at + 0x100]


def boo(rom, look):
    """The Boo as two sprites: nothing (0), all black, and then less and less of him (1 to 4), or half of him and less, as he comes and goes (5 to 7)"""
    keep = [lambda x, y: False, lambda x, y: True, lambda x, y: (x + y) % 2 == 0, lambda x, y: x % 2 == 0 and y % 2 == 0, lambda x, y: (x + y * 2) % 8 == 0 and y % 2 == 0][look if look < 5 else look - 3]
    found = bytearray()
    data = sheet(rom, BOO[0])[BOO[1] * 16:BOO[1] * 16 + 64]
    for n in range(32):
        stays = sum(0x80 >> x for x in range(8) if keep(x + n // 16 * 8, n % 16))
        low, high = data[n * 2] & stays, data[n * 2 + 1] & stays
        found += bytes([low, high]) if look > 4 else bytes([low | high, 0])
    return bytes(found)


def newItems():
    """The cane, the Ice Rod and the raft, as sprites at the places where they are in all rooms (patches/pieceart.py)"""
    return b"".join(sprite(art) for art in (pieceart.SOMARIA_SPRITE, pieceart.ICE_ROD_SPRITE, "\n".join(row[:8] for row in pieceart.RAFT_ITEM.split())))


# 8 wide, 16 high: 1 black, 2 the color, 3 light. Half a target, half of it as it bursts (1 gold, 2 red, 3 black), an arrow, two marks for hit ones, the upper one of these
GALLERY_SPRITES = ("""
    .....111 ...11222 ..122222 .1222333 .1223333 12233322 12233222 12233221 12233221 12233222 12233322 .1223333 .1222333 ..122222 ...11222 .....111""", """
    2......1 .2.....1 ..1...21 ...1..21 .2..1.11 ..1..111 ...11111 2211111. 2211111. ...11111 ..1..111 .2..1.11 ...1..21 ..1...21 .2.....1 2......1""", """
    ...11... ..1331.. .133331. .111111. ...121.. ...121.. ...121.. ...121.. ...121.. ...121.. ...121.. ..11211. .1321231 .1321231 .1311131 .11...11""", """
    ........ ..1111.. .122221. 12233221 12322221 12222221 .122221. ..1111.. ..1111.. .122221. 12233221 12322221 12222221 .122221. ..1111.. ........""", """
    ........ ..1111.. .122221. 12233221 12322221 12222221 .122221. ..1111.. ........ ........ ........ ........ ........ ........ ........ ........""")
TABLE = """
    ........ ........ ..333333 .3111111 31111111 31111111 31111111 33333333 32222222 33333333 .323.... .323.... .323.... .323.... .333.... ........"""  # (its left half) 1 light, 2 dark brown, 3 black
DIGITS = "111101101101111 010110010010111 111001111100111 111001011001111 101101111001001 111100111001111 111100111101111 111001001001001 111101111101111 111101111001111".split()


def number(n):
    """Up to 99, black on a light sign, as a sprite"""
    digits = [DIGITS[int(ch)] for ch in "%2d" % n if ch != " "]
    grid = [["."] * 8 for _ in range(16)]
    for y in range(4, 13):
        for x in range(8):
            grid[y][x] = "3" if 4 < y < 12 else "1"
    for place, digit in enumerate(digits):
        for k, ch in enumerate(digit):
            if ch == "1":
                grid[6 + k // 3][(place * 4 if len(digits) > 1 else 2) + k % 3] = "1"
    return " ".join("".join(row) for row in grid)


def sprite(text):
    """8x16"""
    found = text.split()
    assert len(found) == 16 and all(len(row) == 8 for row in found), [(n, len(row)) for n, row in enumerate(found) if len(row) != 8]
    return b"".join(bytes(sum(((0 if ch == "." else int(ch)) >> plane & 1) << 7 - n for n, ch in enumerate(row)) for plane in (0, 1)) for row in found)
