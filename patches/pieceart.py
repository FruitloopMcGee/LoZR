"""What the big puzzle pieces look like (roomdraw.py: light and mirrors, tracks and carts). Drawn here, nothing of it is from a game.

Colors 0 to 3 as the game's blocks have them: cream, lavender, purple, black. A picture is 16 rows of 16. Pool cuts them into 8x8 tiles, and
takes one that is there already, mirrored too."""
import functools
import math

import roomdraw
from patches import puzzleart

FLIP_X, FLIP_Y = 0x20, 0x40
FIRST_TILE = 0xA0                               # in the video memory's bank 1, but only without the LoZR core (that takes them from the ROM): the trade items' place
MORE_TILES = 0x90                                # (those that it has no space for. Only the core shows these)
LOADED = 0x38                                    # how many of them others get, there is no place for more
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


# The left half of each. The warp tile: its upper left quarter
ICE_BLOCK_ART = """
    .3333333 30000000 30011111 30111112 31111121 31111210 31112101 31121012
    31112101 31111210 31111121 31111112 31111111 31222222 32222222 .3333333
"""
WARP_ART = """
    33333333 32222222 32111111 32110000 32100333 32103322 32103221 32103210
"""
# The statue is Link's own sprite (also one that the player picked) in stone, with his sword. In bank $2C: his tiles, the sword's. In bank $20: which tiles he has
# in each state. Then the states: as he stands, its sprites turned or not (for its legs), and three as he strikes: where he is then, and the sprites of the sword:
# x, y, the tile, how it is turned. To the right it is as to the left, but turned
LINK_TILES, SWORD_TILES, LINK_STATES = (0x2C, 0x1800), (0x2C, 0x0000), (0x20, 0x1319)
STAND = {"down": ((0x00, 0), (0x00, 1)), "up": ((0x04, 0), (0x04, 1)), "left": ((0x06, 0), (0x07, 0))}
STRIKE = {"down": ((0x12, 0, 0, ((-16, 0, 6, 0), (-8, 0, 8, 0))), (0x13, 0, 0, ((-13, 13, 10, FLIP_Y), (-5, 13, 12, FLIP_Y))), (0x0E, 0, 3, ((8, 19, 4, 0),))),
          "up": ((0x14, 0, 0, ((16, -8, 8, FLIP_X), (24, -8, 6, FLIP_X))), (0x15, 0, 0, ((13, -13, 12, FLIP_X), (21, -13, 10, FLIP_X))), (0x0F, 0, -3, ((0, -19, 4, FLIP_Y),))),
          "left": ((0x16, 0, 0, ((0, -16, 4, FLIP_Y),)), (0x17, 0, 0, ((-13, -13, 10, 0), (-5, -13, 12, 0))), (0x10, -3, 0, ((-19, 0, 6, 0), (-11, 0, 8, 0))))}
STATUE_SLOTS = (0xF2, 0xF4, 0xF0, 0xFE)          # its two halves, the sword (nothing else has these while it strikes, but the shot of the Ice Rod)
# {object: (what it looks like, the object with the same colors, how solid it is)}. These numbers are only free in rooms that players drew (patches/roomrules.py drawnLists)
EXTRA = {roomdraw.ICE_BLOCK: ("ice", 0xA7, 0x01), **{number: ("warp", (0xAA, 0xA7, 0x0D)[n], 0x00) for n, number in enumerate(roomdraw.WARPS)}, roomdraw.TWIN: ("floor", roomdraw.FLOOR, 0x00), roomdraw.THIEF: ("floor", roomdraw.FLOOR, 0x00),
         **{number: ("drawn", like, solid) for number, (_, like, solid) in puzzleart.LOOKS.items()}}
# Their own colors, with the LoZR core: 0-3 as tiles, 1-3 as sprites
ICE_BLOCK_COLORS = (31, 31, 31), (21, 28, 31), (12, 21, 30), (4, 8, 20)
ICE_SPRITE_COLORS = (4, 8, 20), (12, 21, 30), (23, 29, 31)
TWIN_COLORS = (1, 1, 2), (8, 8, 9), (19, 19, 20)
WARP_COLORS = {roomdraw.WARPS[0]: ((31, 31, 31), (31, 22, 8), (29, 12, 2), (12, 3, 0)), roomdraw.WARPS[1]: ((31, 31, 31), (22, 18, 31), (14, 7, 29), (4, 1, 13)),
               roomdraw.WARPS[2]: ((31, 31, 31), (17, 30, 14), (4, 21, 6), (0, 8, 3))}
# (as sprites: 0 is nothing)
# (. is nothing, 1 black, 2 the palette's color, 3 light)
BLOCK_SPRITE = """
    11111111 13333333 13222222 13222222 13223333 13223222 13223222 13223222
    13222222 13333333 11111111 12222222 12212222 12212222 12222222 11111111
"""
PLATFORM_SPRITE = """
    ..111111 .1333333 13322222 13221111 13213333 13213222 13213211 13213211
    13213222 13213333 13221111 13222222 .1222222 ..111111 ...1.... ........
"""
ICE_SPRITE = """
    ..111111 .1333333 1332.2.2 133.2.2. 132.2.2. 13.2.2.2 1.2.2.2. 12.2.2.2
    1.2.2.2. 12.2.2.2 1.2.2.2. 12.2.2.2 1.2.2.23 12.2.233 .1222222 ..111111
"""
SOMARIA_SPRITE = """
    ...11... ..1331.. .132231. .132231. ..1331.. ...11... ..1221.. ..1321..
    ..1321.. ..1321.. ..1321.. ..1321.. ..1321.. ..1321.. ..1221.. ...11...
"""
ICE_ROD_SPRITE = """
    ...11... ..1331.. .133221. 13322221 13222221 .122221. ..1221.. ...11...
    ..1331.. ..1121.. ..1321.. ..1321.. ..1321.. ..1321.. ..1221.. ...11...
"""
RAFT_ITEM = """
    ........ 1.1..1.1 11111111 13133131 12122121 12122121 11111111 13333331
    11111111 12122121 12122121 11111111 13333331 11111111 1.1..1.1 ........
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


def ownPicture(rom, number):
    """For the room builder: 16 rows of 16 colors (None: what is below)"""
    if number == roomdraw.ICE_BLOCK:
        return [[ICE_BLOCK_COLORS[int(color)] for color in row] for row in _halves(ICE_BLOCK_ART.replace(".", "3"))]
    if number in roomdraw.WARPS:
        half = _halves(WARP_ART)
        return [[WARP_COLORS[number][int(color)] for color in row] for row in half + half[::-1]]
    if number in puzzleart.CRYSTAL_COLORS:
        (bank, at), colors = puzzleart.CRYSTAL_FROM, puzzleart.CRYSTAL_COLORS[number]
        half = [[rom.banks[bank][at + row * 2] >> bit & 1 | (rom.banks[bank][at + row * 2 + 1] >> bit & 1) << 1 for bit in range(7, -1, -1)] for row in range(16)]
        return [[colors[color - 1] if color else None for color in row + row[::-1]] for row in half]
    if number == roomdraw.THIEF:
        return [[puzzleart.THIEF_COLORS[int(color) - 1] if color != "0" else None for color in row] for row in puzzleart.THIEF[0]]
    for some, colors in puzzleart.OWN_COLORS:
        if number in some:
            return [[colors[int(color)] for color in row] for row in puzzleart.LOOKS[number][0]]
    if number == roomdraw.TWIN:
        data = statueLook(rom, 3, 0)[1]
        half = lambda at, row: [data[at + row * 2] >> bit & 1 | (data[at + row * 2 + 1] >> bit & 1) << 1 for bit in range(7, -1, -1)]
        return [[TWIN_COLORS[color - 1] if color else None for color in half(0, row) + half(32, row)] for row in range(16)]
    return []


def statueLook(rom, way, pose):
    """The statue that looks to the right, left, up, down (0-3). pose: 0, 1: its legs, 2-4: it strikes -> (its 4 sprites: y, x, tile, attributes;
    the tiles of its body, left and right; those of its sword)"""
    name, right = ("left", "left", "up", "down")[way], way == 0
    (bank, at), (sword_bank, sword_at), (state_bank, states) = LINK_TILES, SWORD_TILES, LINK_STATES
    state, *there = STAND[name][pose] if pose < 2 else STRIKE[name][pose - 2]
    dx, dy, sword = there if pose >= 2 else (0, 0, ())
    turned = pose < 2 and there[0]
    halves = rom.banks[state_bank][states + state * 2:states + state * 2 + 2]
    body = b"".join(bytes(rom.banks[bank][at + tile * 16:at + tile * 16 + 32]) for tile in halves)
    sprites = [(dx, dy, STATUE_SLOTS[0], 0), (dx + 8, dy, STATUE_SLOTS[1], 0)]
    if turned:
        sprites = [(8 - x, y, slot, FLIP_X) for x, y, slot, _ in sprites]
    sprites += [(x, y, slot, flip) for (x, y, _, flip), slot in zip(sword, STATUE_SLOTS[2:])]
    if right:
        sprites = [(8 - x, y, slot, flip ^ FLIP_X) for x, y, slot, flip in sprites]
    data = b"".join(bytes((y & 0xFF, x & 0xFF, slot, 0x18 | flip)) for x, y, slot, flip in sprites)
    tiles = [bytes(rom.banks[sword_bank][sword_at + tile * 16:sword_at + tile * 16 + 32]) for _, _, tile, _ in sword]
    return data + bytes((0, 0, 0xFF, 0)) * (4 - len(sprites)), body, tiles


def iceSprite():
    return _halves(ICE_BLOCK_ART.translate({ord("0"): "3", ord("3"): "1", ord("1"): "3", ord("."): "0"}))


def tileNumber(n):
    """Of the nth of our tiles"""
    return FIRST_TILE + n if FIRST_TILE + n < 0x100 else MORE_TILES + n + FIRST_TILE - 0x100


class Pool:
    """The 8x8 tiles. Those that are drawn over the floor come first: they are others in each dungeon"""
    OVER_FLOOR = (*roomdraw.BEAMS, roomdraw.GRID, roomdraw.TRAIL)

    def __init__(self):
        self.tiles, self.objects = [], {}
        for number in self.OVER_FLOOR:
            self.objects[number] = [(FIRST_TILE + len(self.tiles) + n, 0) for n in range(4)]
            self.tiles += [None] * 4
        self.objects[roomdraw.THIEF] = self.objects[roomdraw.GRID]
        for number, rows in pictures().items():
            if number not in self.OVER_FLOOR:
                self.objects[number] = [self._add([row[x:x + 8] for row in rows[y:y + 8]]) for y in (0, 8) for x in (0, 8)]
        for number, (look, _, _) in EXTRA.items():  # (each warp has its own tile: patches/tilecolors.py gives it its own colors)
            if look == "ice":
                rows = _halves(ICE_BLOCK_ART.replace(".", "3"))
                self.objects[number] = [self._add([row[x:x + 8] for row in rows[y:y + 8]]) for y in (0, 8) for x in (0, 8)]
            elif look == "warp":
                self.objects[number] = [(tileNumber(len(self.tiles)), flip) for flip in (0, FLIP_X, FLIP_Y, FLIP_X | FLIP_Y)]
                self.tiles.append(WARP_ART.split())
        # The new items in the inventory (8x16: the upper, then the lower half), with that screen's colors
        self.icons = {}
        for name, art in (("somaria", SOMARIA_SPRITE), ("icerod", ICE_ROD_SPRITE)):
            rows = art.replace(".", "0").translate({ord("1"): "3", ord("2"): "1", ord("3"): "0"}).split()
            self.icons[name] = tileNumber(len(self.tiles))
            self.tiles += [rows[:8], rows[8:]]
        alone = [some for some, _ in puzzleart.OWN_COLORS]
        for some in (tuple(number for number in puzzleart.LOOKS if number not in puzzleart.FLOORED and not any(number in other for other in alone)), *alone):
            first = len(self.tiles) if some in alone else 0
            for number in some:
                picture = puzzleart.LOOKS[number][0]
                self.objects[number] = [self._add([row[x:x + 8] for row in picture[y:y + 8]], first) for y in (0, 8) for x in (0, 8)]
        assert len(self.tiles) <= 0x100 - MORE_TILES, len(self.tiles)
        # As sprites (8x16, of the wide ones the left half), one set for inside and one for outside: those of both have the same numbers
        self.sprites = {}
        cart, nothing = _halves(CART_ART.replace(".", "0")), ["0" * 16] * 16
        front = ["0" * 16] * CART_FRONT + cart[CART_FRONT:]
        wide = lambda art: [row * 2 for row in art.replace(".", "0").split()]
        self.sets = [[], [], []]  # (the third: inside, while nobody rides a cart)
        for inside, outside in ((("cart", cart), ("raft 1", nothing)), (("front", front), ("raft 2", nothing)), (("platform", wide(PLATFORM_SPRITE)), ("raft 3", nothing)),  # (the game's own: raft)
                                *((one, one) for one in (("block", wide(BLOCK_SPRITE)), ("somaria", wide(SOMARIA_SPRITE)), ("icerod", wide(ICE_ROD_SPRITE)), ("raft", wide(RAFT_ITEM)), ("ice", wide(ICE_SPRITE))))):
            other = {"cart": ("ice block", iceSprite()), "front": ("twin", nothing)}.get(inside[0], inside)
            for (name, rows), tiles in zip((inside, outside, other), self.sets):
                self.sprites[name] = SPRITE_TILE + len(tiles)
                tiles += [[row[:8] for row in rows[y:y + 8]] for y in (0, 8)]
        assert all(len(tiles) <= 16 for tiles in self.sets)

    def _add(self, tile, first=0):
        """first: it may only be one of those from here on"""
        for flip in (0, FLIP_X, FLIP_Y, FLIP_X | FLIP_Y):
            other = [row[::-1] for row in tile] if flip & FLIP_X else tile
            other = other[::-1] if flip & FLIP_Y else other
            if other in self.tiles[first:]:
                return tileNumber(self.tiles.index(other, first)), flip
        self.tiles.append(tile)
        return tileNumber(len(self.tiles) - 1), 0

    def data(self, over_floor):
        """From MORE_TILES on. over_floor: what overFloor gives for this dungeon"""
        here = over_floor + b"".join(_bytes(tile) for tile in self.tiles[len(self.OVER_FLOOR) * 4:])
        split = (0x100 - FIRST_TILE) * 16
        return here[split:].ljust((FIRST_TILE - MORE_TILES) * 16, b"\0") + here[:split]

    def spriteData(self):
        """Inside, outside, and inside while nobody rides a cart"""
        return [b"".join(map(_bytes, tiles)).ljust(0x100, b"\0") for tiles in self.sets]

    @staticmethod
    def raft(rom):
        """The raft of the game's raft ride, 4 times: up and down (two pictures, it bobs), and turned for left and right. 3 sprites each.
        It is longer than there, 24 x 16: Link would hide it. Up: the upper and the lower part of its left half, side: from left to right"""
        from trackerData import _sheet
        sheet, pictures = _sheet(rom, 0x87), []
        for tile in (0x0C, 0x0E):  # (sprites 5C and 5E)
            data = sheet[tile * 16:tile * 16 + 32]
            half = ["".join(str(data[y * 2] >> 7 - x & 1 | (data[y * 2 + 1] >> 7 - x & 1) << 1) for x in range(8)) for y in range(16)]
            pictures.append(half[:11] + half[7:11] * 2 + half[11:])  # (a log is 4 rows)
        ahead = [_bytes(half[:16]) + _bytes(half[8:]) + bytes(0x20) for half in pictures]
        whole = [[row + row[::-1] for row in half] for half in pictures]
        return ahead + [b"".join(_bytes(["".join(rows[x][y] for x in range(at, at + 8)) for y in range(16)]) for at in (0, 8, 16)) for rows in whole]

    @classmethod
    def overFloor(cls, floor):
        """Those, in a dungeon with this floor"""
        picture = lambda number: puzzleart.LOOKS[number][0] if number in puzzleart.LOOKS else pictures()[number]
        return b"".join(_bytes([row[x:x + 8] for row in overFloor(picture(number), floor)[y:y + 8]]) for number in cls.OVER_FLOOR for y in (0, 8) for x in (0, 8))


@functools.lru_cache(None)
def pool():
    return Pool()


def tileBytes(rows):
    """Rows of 8 as the game has them"""
    return _bytes(rows)
