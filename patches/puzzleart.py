"""What the pieces of the room builder's Puzzles look like (roomdraw.py FIELD to HOLE). Drawn here, nothing of it is from a game.

Colors and pictures as in patches/pieceart.py, which cuts them into tiles. LOOKS: {object: (its picture, the object of the game with the same colors, how solid it is)}"""
import roomdraw


def draw(color):
    return ["".join(str(color(x, y)) for x in range(16)) for y in range(16)]


def halves(text):
    return [row + row[::-1] for row in text.split()]


def quarters(text):
    """From its upper left quarter"""
    half = halves(text)
    return half + half[::-1]


SLAB = quarters("33333333 30000000 30111111 30111111 30111111 30111111 30111111 30111111")
SEGMENTS = ("bc", "abged", "abgcd", "fgbc", "afgcd", "afgedc", "abc")  # 1 to 7, as on a clock with seven lines


def number(n):
    on = SEGMENTS[n - 1] if n else ""
    lines = {"a": (5, 10, 3, 4), "g": (5, 10, 7, 8), "d": (5, 10, 11, 12), "f": (5, 6, 3, 8), "b": (9, 10, 3, 8), "e": (5, 6, 7, 12), "c": (9, 10, 7, 12)}
    return draw(lambda x, y: 3 if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, x1, y0, y1 in map(lines.get, on)) else 2 if 0 in (x, y) or 15 in (x, y) else 0)


def _up(x, y):
    middle = abs(x - 7.5)
    return 3 if 2 <= y <= 8 and middle <= y - 1.5 or 8 < y <= 13 and middle <= 2 else 2 if 0 in (x, y) or 15 in (x, y) else 0


def _symbol(n, x, y):
    """Is this pixel in the symbol? A ring, a triangle, a heart, a diamond, a cross, a square"""
    dx, dy = abs(x - 7.5), abs(y - 7.5)
    if n == 0:
        return 2.5 <= (dx * dx + dy * dy) ** .5 <= 5
    if n == 1:
        return 3 <= y <= 12 and dx <= (y - 3) / 1.8 + .5 and not (7 <= y <= 10 and dx <= (y - 7) / 1.8)
    if n == 2:
        return (y in (4, 5, 6) and 1 - (y > 4) <= dx <= 4.5 + (y > 4) - (y < 5)) or 7 <= y <= 12 and dx <= 12.5 - y
    if n == 3:
        return 2.5 <= dx + dy <= 5.6
    if n == 4:
        return dx < 5.5 and dy < 1.6 or dy < 5.5 and dx < 1.6
    return max(dx, dy) < 5 and max(dx, dy) > 2


def plate(n):
    return draw(lambda x, y: 3 if _symbol(n, x, y) else 2 if 0 in (x, y) or 15 in (x, y) else 0)


def switch(n):
    edge = lambda x, y: min(x, y, 15 - x, 15 - y)
    return draw(lambda x, y: 3 if edge(x, y) == 0 or edge(x, y) == 1 and min(x, 15 - x) == min(y, 15 - y) else 1 if edge(x, y) == 1 else 0 if _symbol(n, x, y) else 2)


CARD = quarters("33333333 31111111 31222222 31200000 31202222 31202000 31202022 31202020")
RAISED = halves("""
    11113333 11131111 11131111 11131111 11131111 11131111 11131111 11131111
    11130000 11132222 11132222 11132222 11132222 11133333 11111111 11111111
""")
LOWERED = quarters("11111111 11111111 11111111 11122222 11121111 11121111 11121111 11121111")
# (. is the floor of the dungeon)
TRAIL = quarters("........ ........ ........ ......3. ....3... .....3.3 ..3...3. ....3..3")
FIRE = halves("""
    00000000 00000003 00000032 00000322 00300321 00323211 00322111 03222110
    03221110 32211100 32211000 32210000 32210000 03221000 00322111 00033333
""")
KEG = halves("""
    00000003 00000030 00033333 00322222 03233333 32111122 32111122 33333333
    32111122 32111122 32111122 33333333 32111122 03211112 00333333 00000000
""")

HOLE = draw(lambda x, y: 2 if min(x, y, 15 - x, 15 - y) == 0 else 1 if y in (1, 2) else 3)


def _emblem(x, y):
    """Three triangles on a plate"""
    middle, edge = abs(x - 7.5), min(x, y, 15 - x, 15 - y)
    gold = 2 <= y < 8 and middle <= (y - 2) * .58 + .5 or 8 <= y < 14 and abs(middle - 3.5) <= (y - 8) * .58 + .5
    return 3 if edge == 0 else 0 if gold else 2 if edge == 1 else 1


def _picture(x, y):
    """The sliding picture, 32 by 32: three triangles in a ring"""
    dx, dy = abs(x - 15.5), y - 15.5
    far = (dx * dx + dy * dy) ** .5
    if 12.5 <= far <= 14:
        return 3
    if far > 14:
        return 2
    small = lambda top, middle: top <= y < top + 8 and abs(x - middle) <= (y - top) * .62 + .5
    return 3 if small(6, 15.5) or small(14, 10.5) or small(14, 20.5) else 0


def piece(n):
    """Its quarter, with a frame as a block"""
    left, top = n % 2 * 16, n // 2 * 16
    edge = lambda x, y: min(x, y, 15 - x, 15 - y)
    return draw(lambda x, y: 3 if edge(x, y) == 0 else 1 if edge(x, y) == 1 and _picture(x + left, y + top) == 0 else _picture(x + left, y + top))


STONE, ORANGE, GROUND = 0xA7, 0xAA, roomdraw.FLOOR  # whose colors
LOOKS = {
    roomdraw.FIELD: (SLAB, STONE, 0x00), roomdraw.FIELD_PIT: (SLAB, STONE, 0x50),
    **{tile: (number(n), STONE, 0x00) for n, tile in enumerate(roomdraw.NUMBERS)},
    **dict(zip(roomdraw.ARROWS, ((picture, ORANGE, 0x00) for up in [draw(_up)] for picture in (
        [*map("".join, zip(*up[::-1]))], [*map("".join, zip(*up))], up, up[::-1])))),
    **{tile: (plate(n), STONE, 0x00) for n, tile in enumerate(roomdraw.PLATES)},
    **{tile: (CARD, STONE, 0x00) for tile in roomdraw.CARDS},
    **{tile: (switch(n), STONE, 0x01) for n, tile in enumerate(roomdraw.SYMBOLS)},
    **{tile: (switch(n), ORANGE, 0x01) for n, tile in enumerate(roomdraw.SYMBOLS_LIT)},
    **{tile: ((RAISED, LOWERED)[n % 2], STONE, 1 - n % 2) for n, tile in enumerate(roomdraw.COLORED)},
    **{tile: (piece(n), STONE, 0x01) for n, tile in enumerate(roomdraw.PICTURE)},
    roomdraw.STAIRS_SIDE: (draw(lambda x, y: 3 if x % 8 in (1, 2, 5, 6) else 0), roomdraw.STAIRS, 0x0A),
    roomdraw.SONG: (draw(_emblem), STONE, 0x00),
    roomdraw.TRAIL: (TRAIL, GROUND, 0x00), roomdraw.FIRE: (FIRE, GROUND, 0x00), roomdraw.KEG: (KEG, GROUND, 0x01), roomdraw.HOLE: (HOLE, STONE, 0x51),
}
# What has colors of its own, with the LoZR core: (its objects, colors 0-3; None: as the floor). They share no tiles with others
FLOORED = (roomdraw.TRAIL,)  # (drawn over each dungeon's floor)
# (the blocks: as those of Bottle Grotto)
OWN_COLORS = ((roomdraw.COLORED[:2], ((31, 21, 18), (28, 9, 6), (12, 2, 2), (0, 0, 0))), (roomdraw.COLORED[2:], ((20, 20, 31), (13, 14, 31), (5, 3, 13), (0, 0, 0))),
              (roomdraw.PICTURE, ((31, 30, 25), (23, 25, 31), (4, 6, 18), (27, 18, 2))),
              ((roomdraw.SONG,), ((31, 29, 8), (9, 10, 20), (16, 18, 29), (2, 2, 7))), ((roomdraw.FIRE,), (None, (31, 28, 8), (31, 13, 2), (15, 2, 0))), ((roomdraw.KEG,), (None, (24, 15, 6), (15, 7, 2), (3, 1, 0))))

# The thief as a sprite (0: nothing, 1 black, 2 its cloak, 3 light): with one foot up, with the other, and as it is cornered
THIEF = ["""
    0000011111000000 0000122222100000 0001222222210000 0001222222210000 0001211111210110 0001131131111331 0001211111213113 0001222222213313
    0012222222221331 0012222222222131 0012222222221331 0012222222222131 0001222222221331 0001222112221110 0000111001111000 0000000000000000
""".split(), """
    0000000000000000 0000011111000000 0000122222100000 0001222222210000 0001222222210110 0001211111211331 0001131131113113 0001211111213313
    0001222222211331 0012222222222131 0012222222221331 0012222222222131 0012222222221331 0001222222221110 0001221122210000 0001110011100000
""".split(), """
    0000000000000000 0000000000000000 0000011111000000 0000122222100000 0001222222210000 0001222222210000 0001211111210110 0001113311111331
    0001211111213113 0012222222213313 0012222222221331 0122222222222131 0122222222221331 0122222222222131 0112222222211331 0011111111100110
""".split()]
THIEF_COLORS = (2, 1, 4), (16, 4, 17), (31, 27, 12)

# The game's crystal switch (bank $32: the left half of its sprite), as it is and as it was hit: where patches/roomrules.py puts it, and its colors for the builder
CRYSTAL_FROM, CRYSTAL_TILE = (0x32, 0x1080), 0xE2  # (patches/enemydrops.py addStar leaves it free)
CRYSTAL_COLORS = {roomdraw.BALL: ((0, 0, 0), (2, 20, 31), (31, 31, 28)), roomdraw.SWITCH: ((0, 0, 0), (31, 5, 5), (31, 31, 28))}


def shrunk(rows, size):
    """The left half of a picture of 16 by 16 that falls: this big now"""
    edge = (16 - size) // 2
    at = lambda n: (2 * (n - edge) + 1) * 16 // (2 * size)
    return ["".join(rows[at(y)][at(x)] if edge <= y < 16 - edge and x >= edge else "0" for x in range(8)) for y in range(16)]
