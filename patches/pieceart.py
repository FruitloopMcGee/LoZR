"""What the big puzzle pieces look like (roomdraw.py: light and mirrors, tracks and carts). Drawn here, nothing of it is from a game.

Colors 0 to 3 as the game's blocks have them: cream, lavender, purple, black. A picture is 16 rows of 16. Pool cuts them into 8x8 tiles, and
takes one that is there already, mirrored too."""
import functools
import math

import roomdraw

FLIP_X, FLIP_Y = 0x20, 0x40
FIRST_TILE = 0xA0                               # in the video memory's bank 1, but only without the LoZR core (that takes them from the ROM): the trade items' place
SPRITE_TILE = 0xF0                              # the same for the sprites. Without that core there are none
BEAM_COLORS = (31, 31, 17), (31, 27, 6)          # its middle and its edge, with the LoZR core

LAMP_DOWN = """
    33333333 32222222 32111111 32122222 32122333 32123311 32123100 32123100
    32123100 32123311 32122333 32112230 32211200 33221000 33321000 33332000
"""
SUN_ART = """
    33333333 32222222 32222222 32220222 32222022 32222211 32222110 32202100
"""
# One cart: as it stands there (. is black then), as a sprite (. is nothing), and its front once more, which is drawn before Link
CART_ART = """
    ........ ..333333 .3311111 .3133333 31333333 31322222 31322222 33111111
    31111111 33333333 32212222 32212222 32212222 33333333 .3113333 ..33....
"""
CART_FRONT = 7                                   # the row it starts at


# (as sprites: 0 is nothing)
PLATFORM_SPRITE = """
    00333333 03111111 31133333 31322222 31322111 31321122 31321222 31321221
    31321222 31321122 31322111 31322222 31133333 03111111 00333333 00000000
"""


def _halves(text):
    """From its left half"""
    return [row + row[::-1] for row in text.split()]


def turned(picture):
    """What is on top is on the left then"""
    return ["".join(picture[x][y] for x in range(16)) for y in range(16)]


def _draw(color):
    return ["".join(str(color(x, y)) for x in range(16)) for y in range(16)]


def _mirror(x, y, base):
    """/ : its glass from the lower left to the upper right"""
    off = abs(x + y - 15)
    if off <= 4 and 2 <= min(x, y) and max(x, y) <= 13:
        return 3 if off > 2 else 1 if x + y > 16 else 0
    return base


def _block(x, y):
    edge = min(x, y, 15 - x, 15 - y)
    return 3 if edge == 0 else 1 if edge == 1 else 2


def _plate(x, y):
    """A round one, that turns"""
    far = math.hypot(x - 7.5, y - 7.5)
    return 1 if far > 7.9 else 3 if far > 6.9 else 1 if far > 5.9 else 2


def _rails(across, along, ties):
    """across: how far from one side of the track (0-15), along: how far on it"""
    if across in (3, 12):
        return 0
    if across in (4, 11):
        return 1
    return 2 if 1 <= across <= 14 and along % 4 in ties else 3


def _curve(x, y):
    """From the right to the bottom"""
    far, angle = math.hypot(15.5 - x, 15.5 - y), math.atan2(15.5 - y, 15.5 - x)
    across = int(far)
    if across > 15:
        return 3
    return _rails(across, int(angle / (math.pi / 2) * 12), (1, 2))


def _station(x, y):
    edge = min(x, y, 15 - x, 15 - y)
    return 3 if edge == 0 else 0 if edge == 1 else 2 if edge == 2 else 1 if (x + y) % 4 and (x - y) % 4 else 2


def flipX(picture):
    return [row[::-1] for row in picture]


def flipY(picture):
    return picture[::-1]


@functools.lru_cache(None)
def pictures():
    """{object: 16 rows}. The beams on the floor are only their light here (3), . is the floor (overFloor)"""
    down, right = _halves(LAMP_DOWN), turned(_halves(LAMP_DOWN))
    slash, turn = _draw(lambda x, y: _mirror(x, y, _block(x, y))), _draw(lambda x, y: _mirror(x, y, _plate(x, y)))
    sun = _halves(SUN_ART)
    sun = sun + sun[::-1]
    middle = lambda n: 6 <= n <= 9
    glow = lambda n: "3" if n in (7, 8) else "0"
    beams = {1: lambda x, y: glow(y) if middle(y) else ".", 2: lambda x, y: glow(x) if middle(x) else ".",
             3: lambda x, y: "3" if x in (7, 8) or y in (7, 8) else "0" if middle(x) or middle(y) else "."}
    curve = _draw(_curve)
    level = _draw(lambda x, y: _rails(y, x, (1, 2)))
    found = {roomdraw.LIGHT_DOWN: down, roomdraw.LIGHT_UP: flipY(down), roomdraw.LIGHT_RIGHT: right, roomdraw.LIGHT_LEFT: flipX(right),
             roomdraw.MIRROR_SLASH: slash, roomdraw.MIRROR_BACK: flipX(slash), roomdraw.TURN_SLASH: turn, roomdraw.TURN_BACK: flipX(turn),
             roomdraw.SUN: sun, roomdraw.SUN_LIT: sun}
    for n, beam in beams.items():
        rows = _draw(beam)
        found[roomdraw.BEAMS[n - 1]] = rows
        found[roomdraw.PIT_BEAMS[n - 1]] = [row.translate({ord("3"): "0", ord("0"): "1", ord("."): "3"}) for row in rows]
    curves = {"ES": curve, "SW": flipX(curve), "EN": flipY(curve), "NW": flipY(flipX(curve))}
    found.update({roomdraw.TRACKS["EW"]: level, roomdraw.TRACKS["NS"]: turned(level), **{roomdraw.TRACKS[ends]: rows for ends, rows in curves.items()},
                  **{roomdraw.POINTS[ends]: rows for ends, rows in curves.items()},
                  roomdraw.STATION: _draw(_station), roomdraw.CART: _halves(CART_ART.replace(".", "3"))})
    return found


# {object: the one of the game with the same colors}
LIKE = {**dict.fromkeys(roomdraw.BEAMS, roomdraw.FLOOR), roomdraw.SUN_LIT: 0xAA, **dict.fromkeys(roomdraw.POINTS.values(), 0xAA), roomdraw.CART: 0xAA}
OTHERS_LIKE = 0xA7
STONE_CARTS = {0}                               # in these dungeons (by map) no sprite can have the colors of wood


def overFloor(picture, floor):
    """floor: 16 rows. (0, the beam's edge, is the floor's lightest color)"""
    return ["".join(under if dot == "." else dot for dot, under in zip(*rows)) for rows in zip(picture, floor)]


def _bytes(rows):
    return b"".join(bytes((sum((int(color) & 1) << 7 - x for x, color in enumerate(row)), sum((int(color) >> 1) << 7 - x for x, color in enumerate(row)))) for row in rows)


class Pool:
    """The 8x8 tiles. Those of the beams on the floor come first: they are others in each dungeon"""
    def __init__(self):
        self.tiles, self.objects = [], {}
        for number in roomdraw.BEAMS:
            self.objects[number] = [(FIRST_TILE + len(self.tiles) + n, 0) for n in range(4)]
            self.tiles += [None] * 4
        for number, rows in pictures().items():
            if number not in roomdraw.BEAMS:
                self.objects[number] = [self._add([row[x:x + 8] for row in rows[y:y + 8]]) for y in (0, 8) for x in (0, 8)]
        assert len(self.tiles) <= 0x38
        # As sprites (8x16): the left half of the cart, of its front and of the cane's platform
        self.sprites, self.sprite_tiles = {}, []
        cart = _halves(CART_ART.replace(".", "0"))
        for name, rows in (("cart", cart), ("front", ["0" * 16] * CART_FRONT + cart[CART_FRONT:]), ("platform", _halves(PLATFORM_SPRITE))):
            self.sprites[name] = SPRITE_TILE + len(self.sprite_tiles)
            self.sprite_tiles += [[row[:8] for row in rows[y:y + 8]] for y in (0, 8)]
        assert len(self.sprite_tiles) <= 16

    def _add(self, tile):
        for flip in (0, FLIP_X, FLIP_Y, FLIP_X | FLIP_Y):
            other = [row[::-1] for row in tile] if flip & FLIP_X else tile
            other = other[::-1] if flip & FLIP_Y else other
            if other in self.tiles:
                return FIRST_TILE + self.tiles.index(other), flip
        self.tiles.append(tile)
        return FIRST_TILE + len(self.tiles) - 1, 0

    def data(self):
        """Without the beams on the floor"""
        return b"".join(_bytes(tile) for tile in self.tiles[12:])

    def spriteData(self):
        return b"".join(_bytes(tile) for tile in self.sprite_tiles).ljust(0x100, b"\0")

    @staticmethod
    def beams(floor):
        """Those, in a dungeon with this floor"""
        return b"".join(_bytes([row[x:x + 8] for row in overFloor(pictures()[number], floor)[y:y + 8]]) for number in roomdraw.BEAMS for y in (0, 8) for x in (0, 8))


@functools.lru_cache(None)
def pool():
    return Pool()
