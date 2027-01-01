"""Rooms that somebody drew in the plando maker's room builder (www/js/plandoroom.js). ownrooms.py puts them into a seed.

As text, in a plan and to share: LOOK/EVENT/EXITS/TILES/ENEMIES/NAME[/RULES[/TEXTS[/SCREENS[/BALLS]]]]
    4/KD/N4,E3!/2521.../19.23,1E.45/KEESE CAVE
LOOK    the dungeon with its walls and colors, 1-8
EVENT   what Link has to do (TRIGGERS), then D: the doors shut until he did, C: the chest appears once he did. -: nothing. R: RULES (roomrules.py) say it all
EXITS   a side, where the opening starts, and !: only a way in
TILES   the 80 objects, 2 digits each: rows of 10. The outer ones are walls. Exits are not in there
ENEMIES a number of the game's (ENEMIES) and its cell, 0-79
SCREENS a big room: where each of its screens is (x and y, a digit each: 00.10.11), C at the end: with the free camera. Then TILES has those of each screen,
        one after the other, a cell of the second screen has 100 more, of the third 200..., and its exits have the screen in front: 1N4
BALLS   each crystal ball, and what turns as the sword hits it: 34:45.46,61:46.52. Or a hole, and where on the next screen Link comes down (else right below): 25:134

Here a big room is one board (Drawing.wide squares across): a cell is x + y * wide. Drawing.cell and Drawing.number turn the text's numbers into these and back.

The tiles are the game's own numbers. This module knows what Link needs to get from one place of the room to another."""
import functools
import itertools
import re
import types

import entityData
import roomrules
from patches.font import encode
from locations.items import BOMB, BOW, FEATHER, FLIPPERS, HOOKSHOT, PEGASUS_BOOTS, POWER_BRACELET

FLOOR, FLOOR_2, CRUMBLES = 0x0D, 0x0F, 0xDF
OUTSIDE, WALLS = 0x03, tuple(range(0x21, 0x2D))
LEDGES = {0x21: (0, 1), 0x22: (0, -1), 0x23: (1, 0), 0x24: (-1, 0)}  # a wall that Link jumps off from behind, this way
PITS, DEEP, SHALLOW, LAVA, SPIKES = (0x01, 0xAE, 0xAF, 0xB0), 0x0E, 0x1B, 0x06, 0xD4
CONVEYORS = (0xCF, 0xD0, 0xD1, 0xD2)                                 # down, up, right, left
POT, BLOCK, PUSH_BLOCK, CRACKED_BLOCK, CRYSTAL = 0x20, 0xA6, 0xA7, 0xA9, 0x4F
STATUE, UNLIT, LIT, CHEST, HIDDEN_CHEST = 0xC0, 0xAB, 0xAC, 0xA0, 0xA1
# Our own ones (patches/roomrules.py): a square to show where something goes, a button and how it looks once pressed, the lever that starts a
# room over (on a wall, Link pulls it from below) and how that looks once pulled
MARK, BUTTON, PRESSED, LEVER, PULLED = 0x02, 0x55, 0xD7, 0xC3, 0xC4  # (objects that no room inside has, nor patches/bossdoors.py)
# And these, which a room can't have in the ROM (there they mean several objects): patches/roomrules.py puts them there as Link comes in.
# Tiles to step on once, lamps that turn each other on and off, pads that flash in an order (each dark, then lit), ice, a switch for the sword
# (and hit), a stone with a text, a floor that comes and goes
STEP, STEPPED, LAMP, LAMP_LIT, PAD, PAD_LIT, ICE, SWITCH, SWITCHED, STONE, RAFT = range(0xEB, 0xF6)
# A gem to take, one that lies on ice, floor that looks like a pit and a pit that looks like floor
GEM, ICE_GEM, HIDDEN_FLOOR, HIDDEN_PIT = 0xD5, 0xD6, 0x66, 0xD8
MOST_GEMS, GEM_DRAWER = 12, 0x8C                 # (an entity of ours: it draws them all, patches/roomrules.py)
GEM_PICTURE = """
    ........ ...33... ..3003.. .300113. .300113. .301113. .301113. .301123.
    .301123. .301123. .301123. .301123. .311223. ..3223.. ...33... ........
""".split()                                      # (for the maker. The game has the same)
# Ice: four tiles that go on in the next square, on every side. (patches/roomrules.py puts them where the game has space)
ICE_PICTURE = """
    1001221122223222 1012211222222222 0022122222222221 0122222222222210
    1222222322221100 2222223222211111 2122222222111122 1222232221001221
    2222322210012211 2222222210122112 2222222100221222 2222221001222222
    2222110012222223 2221111122222232 2211112221222222 2100122112222322
""".split()
ICE_COLORS = (31, 31, 31), (23, 28, 31), (17, 24, 30), (11, 19, 28)
HANDLE = 0x69                                    # the game's handle to pull with the Power Bracelet: as an enemy, in the upper wall
# A block that rolls as it is pushed, with a symbol on each two sides across from each other. Number: which one is on top (0-2), and which of the
# two others faces us. And the squares that want a symbol on top
DICE = {0xF6 + n: sides for n, sides in enumerate(((0, 1), (0, 2), (1, 0), (1, 2), (2, 0), (2, 1)))}
TARGETS = (0xFC, 0xFD, 0xFE)
# The big pieces (patches/roompieces.py. Objects that no dungeon of the game has, but caves and houses do. There are no more of these).
# Light: something that shines one way, mirrors to push, mirrors that the sword turns, a stone that wants light (and lit). / and \\ : how the glass is.
# The light on the floor and over pits (across, down, both)
LIGHT_DOWN, LIGHT_UP, LIGHT_RIGHT, LIGHT_LEFT = 0x99, 0x90, 0xC5, 0xC6
LIGHTS = {LIGHT_DOWN: (0, 1), LIGHT_UP: (0, -1), LIGHT_RIGHT: (1, 0), LIGHT_LEFT: (-1, 0)}
MIRROR_SLASH, MIRROR_BACK, TURN_SLASH, TURN_BACK, SUN, SUN_LIT = 0x86, 0x87, 0xCE, 0x5F, 0x52, 0x58
MIRRORS = (MIRROR_SLASH, MIRROR_BACK)
BEAMS, PIT_BEAMS = (0xE3, 0xE4, 0xE5), (0x9A, 0x9B, 0x9C)
# Rails over a pit, by the two sides they lead to, and those that the sword turns. A place where the cart stops, and the cart
TRACKS = {"EW": 0x7D, "NS": 0x7F, "ES": 0x05, "SW": 0x4E, "NW": 0xCD, "EN": 0xD3}
POINTS = {"ES": 0xE6, "SW": 0xE7, "NW": 0xE8, "EN": 0xE9}
STATION, CART = 0x7C, 0xEA
TURNS = {TURN_SLASH: TURN_BACK, TURN_BACK: TURN_SLASH, **{POINTS[a]: POINTS[b] for a, b in zip(("ES", "SW", "NW", "EN"), ("SW", "NW", "EN", "ES"))}}  # {what the sword turns: what it is then}
BALL = SWITCHED                                  # a crystal ball: as a switch that was hit
# Only in drawn rooms these numbers mean this (patches/roomrules.py drawnLists): an ice block that slides until something stops it (the game's own number for
# one: its code melts it with the Magic Rod), warp tiles (two of each), a statue that goes the other way than Link
ICE_BLOCK, WARPS, TWIN = 0x8A, (0x75, 0x76, 0x77), 0x50
# Covered tiles, some over a pit: who steps on one without sees how many pits are around it (NUMBERS). Arrows that he can only leave their way: right, left, up, down
FIELD, FIELD_PIT, NUMBERS, ARROWS = 0x70, 0x71, tuple(range(0x10, 0x18)), (0x93, 0x94, 0x95, 0x96)
# Switches with a symbol, for a combination, and the same once they are hit right. Tiles that show these symbols (and two more), and covered ones that turn over
# Blocks that go up and down as a crystal ball on their screen is hit: red, blue, each up and down. The four parts of a picture that Link pushes into place
COLORED, PICTURE = (0x72, 0x73, 0x78, 0x79), (0xC7, 0xC8, 0xC9, 0xCA)
# A trail of powder, which burns as fire gets to it, a square that burns (only then), and a keg: it goes off and breaks the cracked blocks beside it. The thief
TRAIL, FIRE, KEG, THIEF = 0x8D, 0x8F, 0x8B, 0x59
STAIRS, STAIRS_SIDE = 0x97, 0x7E                 # up to a raised floor, from below or above (the game's), and from a side. Its edges are LEDGES
SONG = 0x7A                                      # Link plays a song on it with the ocarina (patches/roomsongs.py)
HOLE = 0xDA                                      # leads to the same place on the next screen of a big room, for Link and for blocks
SYMBOLS, SYMBOLS_LIT, PLATES, CARDS = tuple(range(0x62, 0x66)), tuple(range(0x1C, 0x20)), tuple(range(0x80, 0x86)), tuple(range(0x6A, 0x70))
TURNS.update(zip(COLORED, (COLORED[1], COLORED[0], COLORED[3], COLORED[2])))
RAILS = {number: ends for some in (TRACKS, POINTS) for ends, number in some.items()}
LATER = {STEP: FLOOR, LAMP: FLOOR, PAD: FLOOR, ICE: FLOOR, SWITCH: BLOCK, STONE: BLOCK, **dict.fromkeys(DICE, BLOCK), **dict.fromkeys(TARGETS, FLOOR), GEM: FLOOR, ICE_GEM: FLOOR, HIDDEN_FLOOR: PITS[0], HIDDEN_PIT: FLOOR,
         **dict.fromkeys((*LIGHTS, *MIRRORS, TURN_SLASH, TURN_BACK, SUN, CART), BLOCK), **dict.fromkeys((*TRACKS.values(), *POINTS.values()), PITS[0]),
         STATION: FLOOR, BALL: BLOCK, ICE_BLOCK: BLOCK, **dict.fromkeys((*WARPS, FIELD, FIELD_PIT, *ARROWS, *PLATES, *CARDS), FLOOR), TWIN: BLOCK,
         **dict.fromkeys(SYMBOLS, BLOCK), **dict.fromkeys(COLORED, FLOOR), **dict.fromkeys(PICTURE, BLOCK), TRAIL: FLOOR, KEG: BLOCK, THIEF: FLOOR, STAIRS_SIDE: FLOOR, SONG: FLOOR, HOLE: FLOOR}  # {what a room can have of them: what it is in the ROM}
PIECES = {*LIGHTS, *MIRRORS, TURN_SLASH, TURN_BACK, SUN, *TRACKS.values(), *POINTS.values(), STATION, CART, BALL, ICE_BLOCK, *WARPS, TWIN, FIELD, FIELD_PIT, *ARROWS, *SYMBOLS, *PLATES, *CARDS, *COLORED, *PICTURE, TRAIL, KEG, THIEF, STAIRS, STAIRS_SIDE, SONG, HOLE}
DRAWN = {SWITCH, BALL, HOLE, GEM, THIEF, ICE_GEM, CART, ICE_BLOCK, TWIN, *PICTURE}          # a screen with one of these has the drawer
ALONE = {PUSH_BLOCK, CONVEYORS[0], *CONVEYORS, ICE, ICE_GEM, CRUMBLES, *(PIECES - {*WARPS, TWIN}), *DICE, *TARGETS}  # what can't be together with the statue
MOST_TURNED = 16                                 # by a ball
MOST_LIGHTS, MOST_ROLLING = 4, 7                 # on a screen (the second: rolling blocks and mirrors to push)
FILLER = 0xB1                                    # Turtle Rock's thing that turns pits and lava into floor. As an enemy, but it is none
WALK = {FLOOR, FLOOR_2, CRUMBLES, SHALLOW, *CONVEYORS, MARK, BUTTON, STEP, STEPPED, LAMP, PAD, RAFT, *TARGETS, GEM, HIDDEN_FLOOR, STATION, FIELD, *ARROWS, *PLATES, *CARDS, *COLORED[1::2], TRAIL, THIEF, STAIRS, STAIRS_SIDE, SONG}
SEEN_THROUGH = {*WALK, DEEP, ICE, ICE_GEM, PRESSED, LAMP_LIT, PAD_LIT, *BEAMS, *PIT_BEAMS, *PITS, LAVA, SPIKES, HIDDEN_PIT, FIELD_PIT, HOLE, *RAILS, *WARPS}  # light goes on over these
FREE = (FLOOR, FLOOR_2, MARK, BUTTON, 0xFC, 0xFD, 0xFE)  # a block can go there (the last: TARGETS)
THIEF_GOES = (*FREE, PRESSED, THIEF, STAIRS, STAIRS_SIDE)               # where the thief goes
TOPS = (BLOCK, PUSH_BLOCK, ICE_BLOCK, CRACKED_BLOCK)  # what Link is on top of, if he falls there from above
GAPS = {*PITS, LAVA, SPIKES, HIDDEN_PIT, FIELD_PIT, HOLE, *RAILS}      # (spikes can be walked on, but not for free)
_CLOSED = {*GAPS, *WALLS, OUTSIDE, BLOCK, PUSH_BLOCK, ICE_BLOCK, CRACKED_BLOCK, POT, CRYSTAL, STATUE, UNLIT, LIT, CHEST, LEVER, DEEP, SWITCH, BALL, STONE, KEG, CART, TWIN, SUN, *SYMBOLS, *LIGHTS, *MIRRORS, *DICE, *PICTURE, *COLORED[::2]}  # for certain no floor
TILES = {OUTSIDE, *WALLS, *WALK, *GAPS, DEEP, POT, BLOCK, PUSH_BLOCK, CRACKED_BLOCK, CRYSTAL, STATUE, UNLIT, LIT, CHEST, LEVER, *LATER} - {STEPPED, RAFT}
RULE_TILES = {FLOOR, FLOOR_2, CRUMBLES, SHALLOW, *CONVEYORS, PITS[1], DEEP, LAVA, SPIKES, BLOCK, PUSH_BLOCK, POT, ICE, *TRACKS.values()}  # what a rule can put somewhere
# Some tiles share a place in the video memory: a room can have those of one group. {group: its animated tiles}
ANIMATED = {"water": 0x0C, "lava": 0x06, "conveyor belts": 0x07, "spikes": 0x04}
GROUPS = {DEEP: "water", SHALLOW: "water", LAVA: "lava", SPIKES: "spikes", **dict.fromkeys(CONVEYORS, "conveyor belts")}
LOOKS = {"water": (4, 5, 6), "lava": (8,)}  # only these dungeons have the colors for them
CRYSTAL_TILESET, OWN_TILESET, DICE_TILESET = 0x09, 0x2F, 0x2E  # (the others: patches/roomrules.py. The second has the crystal, too)

SIDES = "NESW"
ARROW_WAYS = dict(zip(ARROWS, ((1, 0), (-1, 0), (0, -1), (0, 1))))  # how he can leave them
STEPS = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
MOST_ENEMIES = 8  # on a screen (the game remembers no more of them as beaten)
MOST_SCREENS = 16
TRIGGERS = {"K": 0x01, "P": 0x02, "T": 0x05, "S": 0x0F}  # all enemies beaten, a block pushed, two torches lit, an arrow into a statue's eye
DOORS_OPEN, CHEST_APPEARS = 0x20, 0x60
TOO_MUCH = "These rules are too much to check. Fewer blocks to push, or fewer rules, help"
TEXTS = re.compile(r"[A-Za-z0-9 .,!?'-]{1,80}(\|[A-Za-z0-9 .,!?'-]{1,80})*|")
NAME = re.compile(r"[A-Z0-9 .,!?'-]{1,24}")

# Number: (name, its requirement in logic/requirements.py enemy_requirements, or None: nobody has to beat it (the game does not count it),
# and its sprites, from the middle of its cell: (x, y, tile, attributes))
ENEMIES = {
    0x19: ("Keese", "KEESE", ((0, 0, 0x42, 0x00), (8, 0, 0x42, 0x20),)),
    0x1B: ("Zol", "ZOL", ((0, 0, 0x52, 0x02), (8, 0, 0x52, 0x22),)),
    0x1C: ("Gel", "GEL", ((4, 0, 0x56, 0x02),)),
    0x9B: ("Hiding Zol", "HIDING_ZOL", ((0, 0, 0x52, 0x02), (8, 0, 0x52, 0x22),)),
    0x9F: ("Goomba", "GOOMBA", ((0, 0, 0x4A, 0x02), (8, 0, 0x4C, 0x02),)),
    0xA1: ("Rope", "SNAKE", ((0, 0, 0x44, 0x03), (8, 0, 0x46, 0x03),)),
    0x1A: ("Stalfos", "STALFOS_AGGRESSIVE", ((0, 0, 0x4A, 0x00), (8, 0, 0x4C, 0x00),)),
    0x1E: ("Shy Stalfos", "STALFOS_EVASIVE", ((0, 0, 0x4A, 0x01), (8, 0, 0x4C, 0x01),)),
    0x0B: ("Spear Stalfos", "MOBLIN", ((0, 0, 0x60, 0x03), (8, 0, 0x62, 0x03),)),
    0x14: ("Sword Stalfos", "MOBLIN_SWORD", ((0, 0, 0x60, 0x03), (8, 0, 0x62, 0x03),)),
    0x09: ("Octorok", "OCTOROK", ((0, 0, 0x60, 0x02), (8, 0, 0x60, 0x22),)),
    0xAE: ("Winged Octorok", "WINGED_OCTOROK", ((0, 0, 0x50, 0x02), (8, 0, 0x50, 0x22),)),
    0x0D: ("Tektite", "TEKTITE", ((0, 0, 0x58, 0x02), (8, 0, 0x58, 0x22),)),
    0x0E: ("Leever", "LEEVER", ((0, 0, 0x56, 0x02), (8, 0, 0x56, 0x22),)),
    0x12: ("Ghini", "GHINI", ((8, 0, 0x58, 0x22), (0, 0, 0x5A, 0x22),)),
    0x29: ("Mini-Moldorm", "MINI_MOLDORM", ((0, -2, 0x70, 0x00), (8, -2, 0x70, 0x20), (-7, -10, 0x7A, 0x00), (1, -10, 0x7A, 0x20), (-12, -10, 0x7C, 0x00), (-4, -10, 0x7C, 0x20),)),
    0x9C: ("Star", "STAR", ((0, 0, 0x74, 0x01), (8, 0, 0x74, 0x21),)),
    0xA0: ("Peahat", "PEAHAT", ((0, 0, 0x40, 0x02), (8, 0, 0x40, 0x22),)),
    0xBA: ("Bomber", "BOMBER", ((-4, 0, 0x70, 0x02), (4, 0, 0x72, 0x02), (12, 0, 0x70, 0x22),)),
    0xBD: ("Vire", "VIRE", ((-4, 0, 0x60, 0x02), (4, 0, 0x62, 0x02), (12, 0, 0x60, 0x22),)),
    0x55: ("Bouncing Bombite", "BOUNCING_BOMBITE", ((0, 0, 0x7A, 0x22), (8, 0, 0x78, 0x22),)),
    0x56: ("Bombite", "TIMER_BOMBITE", ((0, 0, 0x7A, 0x20), (8, 0, 0x78, 0x20),)),
    0x20: ("Hardhat Beetle", "HARDHAT_BEETLE", ((0, 0, 0x44, 0x01), (8, 0, 0x44, 0x21),)),
    0x2C: ("Spiked Beetle", "SPIKED_BEETLE", ((0, 0, 0x70, 0x00), (8, 0, 0x70, 0x20),)),
    0x24: ("Iron Mask", "IRON_MASK", ((0, 0, 0x60, 0x02), (8, 0, 0x62, 0x02),)),
    0x28: ("Mimic", "MIMIC", ((0, 0, 0x60, 0x01), (8, 0, 0x62, 0x01),)),
    0x1F: ("Gibdo", "GIBDO", ((0, 0, 0x74, 0x02), (8, 0, 0x76, 0x02),)),
    0x57: ("Pairodd", "PAIRODD", ((0, 0, 0x70, 0x01), (8, 0, 0x72, 0x01),)),
    0x91: ("Anti-Kirby", "ANTI_KIRBY", ((0, 0, 0x62, 0x21), (8, 0, 0x60, 0x21),)),
    0x23: ("Like Like", "LIKE_LIKE", ((0, 0, 0x7C, 0x01), (8, 0, 0x7C, 0x21),)),
    0xB9: ("Buzz Blob", "BUZZ_BLOB", ((0, 0, 0x62, 0x00), (8, 0, 0x64, 0x00),)),
    0x18: ("Pols Voice", "POLS_VOICE", ((0, 0, 0x70, 0x01), (8, 0, 0x70, 0x21),)),
    0x50: ("Boo Buddy", "BOO_BUDDY", ((0, 0, 0x62, 0x20), (8, 0, 0x60, 0x20),)),
    0x21: ("Wizrobe", "WIZROBE", ((0, 0, 0x64, 0x00), (8, 0, 0x66, 0x00),)),
    0x15: ("Anti-Fairy", None, ((0, 0, 0x5A, 0x00), (8, 0, 0x5A, 0x20),)),
    0x16: ("Spark, turning left", None, ((0, 0, 0x5C, 0x00), (8, 0, 0x5C, 0x20),)),
    0x17: ("Spark, turning right", None, ((0, 0, 0x5C, 0x00), (8, 0, 0x5C, 0x20),)),
    0x27: ("Spike Trap", None, ((0, 0, 0x50, 0x02), (8, 0, 0x50, 0x22),)),
    0x2A: ("Beamos", None, ((0, 0, 0x70, 0x03), (8, 0, 0x70, 0x23),)),
    0x69: ("Pull handle", None, ((0, 0, 0x44, 0x01), (8, 0, 0x44, 0x21),)),
    0xB1: ("Floor filler", None, ((0, 0, 0x40, 0x02), (8, 0, 0x40, 0x22),)),
}
FREEZES = {enemy for enemy, (_, counts, _) in ENEMIES.items() if counts} - {0x9B, 0x0E, 0x21, 0x91}  # the Ice Rod does that (these hide, or turn up now and then)


ARROW_SET = frozenset(ARROWS)
_WALK, _FALLS = frozenset(WALK), frozenset({*GAPS, DEEP})


class Problem(ValueError):
    """The room does not work. cells: where"""
    def __init__(self, text, cells=()):
        super().__init__(text)
        self.cells = list(cells)


@functools.lru_cache(None)
def _table(tiles):
    """For bytes.translate: "1" for these, "0" for others"""
    return bytes(0x31 if tile in tiles else 0x30 for tile in range(256))


def _moved(cells, step):
    return cells << step if step > 0 else cells >> -step


def openings(side, at):
    """The two cells of an exit"""
    return {"N": (at, at + 1), "S": (70 + at, 71 + at), "W": (at * 10, at * 10 + 10), "E": (at * 10 + 9, at * 10 + 19)}[side]


class Drawing:
    def __init__(self, code):
        self.code = code
        parts = code.split("/")
        parts += [""] * (10 - len(parts)) if len(parts) > 5 else []
        if len(parts) != 10 or not re.fullmatch(r"([0-9]{2,4}:[0-9]{2,4}(\.[0-9]{2,4})*(,[0-9]{2,4}:[0-9]{2,4}(\.[0-9]{2,4})*)*)?", parts[9]) or not re.fullmatch(r"([0-7]{2}(\.[0-7]{2})+C?)?", parts[8]):
            raise Problem("This is not a room")
        self.camera = parts[8].endswith("C")
        self.screens = [(int(place[0]), int(place[1])) for place in parts[8].strip("C").split(".")] if parts[8] else [(0, 0)]
        self._setBoard()
        if not TEXTS.fullmatch(parts[7]) or not re.fullmatch(r"[1-8]", parts[0]) or not re.fullmatch(r"-|R|[%s](D|C|DC)" % "".join(TRIGGERS), parts[1]) or \
                not re.fullmatch(r"(1?[0-9]?[NESW][1-7]!?(,1?[0-9]?[NESW][1-7]!?)*)?", parts[2]) or not re.fullmatch(r"[0-9A-F]{%d}" % (160 * len(self.screens)), parts[3]) or \
                not re.fullmatch(r"([0-9A-F]{2}\.[0-9]{1,4}(,[0-9A-F]{2}\.[0-9]{1,4})*)?", parts[4]) or not NAME.fullmatch(parts[5]):
            raise Problem("This is not a room")
        self.look, self.name = int(parts[0]), parts[5].strip()
        self.trigger = parts[1][0] if parts[1] != "-" else None
        self.shuts, self.appears = "D" in parts[1][1:], "C" in parts[1][1:]
        try:
            self.rules = roomrules.read(parts[6], self.cell) if self.trigger == "R" else []
            for rule in self.rules:
                if rule.when == "F" and rule.cells:  # (all four of its squares)
                    rule.cells = [rule.cells[0], rule.cells[0] + 1, rule.cells[0] + self.wide, rule.cells[0] + self.wide + 1]
                    if any(not 0 <= cell < self.size or self.screen[cell] is None for cell in rule.cells):
                        raise ValueError("F")
            self.texts = parts[7].split("|") if parts[7] else []
        except ValueError:
            raise Problem("This is not a room")
        if self.trigger == "R":
            self.shuts, self.appears = any(rule.doors for rule in self.rules), any(rule.chest for rule in self.rules)
        self.tiles = [OUTSIDE] * self.size
        for n, tile in enumerate(bytes.fromhex(parts[3])):
            self.tiles[self.cell(n // 80 * 100 + n % 80)] = tile
        try:
            self.enemies = [(int(entry[:2], 16), self.cell(int(entry[3:]))) for entry in parts[4].split(",") if entry]
        except ValueError:
            raise Problem("This is not a room")
        try:
            self.balls = {self.cell(int(ball)): [self.cell(int(cell)) for cell in cells.split(".")] for ball, cells in (entry.split(":") for entry in parts[9].split(",") if entry)}
            self.lands = {hole: self.balls.pop(hole)[0] for hole in list(self.balls) if self.tiles[hole] == HOLE}  # {a hole: where Link comes down}
        except ValueError:
            raise Problem("This is not a room")
        for ball in [cell for cell, tile in enumerate(self.tiles) if tile == BALL]:  # (it turns all colored blocks there, too)
            colored = [cell for cell, tile in enumerate(self.tiles) if tile in COLORED and self.screen[cell] == self.screen[ball]]
            if colored:
                self.balls[ball] = [*self.balls.get(ball, ()), *colored]
        self.exits, self.only_in = {}, set()  # {side ("N", of the second screen "1N"...): where it starts}
        for entry in parts[2].split(",") if parts[2] else ():
            side, at = re.fullmatch(r"([0-9]*[NESW])([1-7])!?", entry).groups()
            if side in self.exits:
                raise Problem("A side can have one exit")
            self.exits[side] = int(at)
            if int(side[:-1] or 0) >= len(self.screens) or side[:1] == "0" or self._beyond(int(side[:-1] or 0), side[-1]) is not None:
                raise Problem("There is no wall for this exit")
            if entry.endswith("!"):
                self.only_in.add(side)
        self.openings = {side: tuple(self.cell(cell + int(side[:-1] or 0) * 100) for cell in openings(side[-1], at)) for side, at in self.exits.items()}
        self._setWarps()
        self.doors = {cell for cells in self.openings.values() for cell in cells}
        self.door_bits = self.maskOf(self.doors)
        self.chest = self.tiles.index(CHEST) if CHEST in self.tiles else None
        self.__ways, self.__bests, self.__runs, self.player, self.trouble = {}, {}, {}, None, None  # (trouble: what check() has to say. The logic of a finished seed goes on with what it has)

    def _setWarps(self):
        """The warp tiles: where each leads"""
        pairs = {}
        for cell, tile in enumerate(self.tiles):
            if tile in WARPS:
                pairs.setdefault((self.screen[cell], tile), []).append(cell)
        self.warp_pairs = list(pairs.values())
        self.warps = {one: other for pair in self.warp_pairs if len(pair) == 2 for one, other in (pair, pair[::-1])}

    def below(self, cell):
        """Where a hole here leads, None: there is no other floor"""
        try:
            return self.cell(self.number(cell) + 100)
        except ValueError:
            return None

    def _beside(self, cell):
        return [there for there in self.around(cell) if self.screen[there] == self.screen[cell]]

    def _atEdge(self, cell):
        number = self.number(cell) % 100
        return number % 10 in (0, 9) or number // 10 in (0, 7)

    def _wayOut(self, tiles, cell, sure):
        """Does he get from this floor to a door or the next screen, if he pushes what can be pushed? (patches/roompuzzles.py WayOut. sure: only over what is floor
        for certain. Else it says yes if in doubt)"""
        goes = (lambda tile: tile in THIEF_GOES) if sure else lambda tile: tile not in _CLOSED
        found = [cell]
        for n, spot in enumerate(found):
            for there in self._beside(spot):
                if self._atEdge(there):
                    if tiles[there] not in WALLS and tiles[there] != OUTSIDE or there in self.doors:
                        return True
                elif there not in found and (goes(tiles[there]) or n and tiles[there] in (PUSH_BLOCK, ICE_BLOCK)):
                    found.append(there)
        return not sure and len(found) >= 12

    def comesDown(self, tiles, cell):
        """Where Link can get down who falls to this cell. On blocks, or where blocks shut him in, he walks over them until there is a way out (patches/roompuzzles.py Top)"""
        if cell is None or tiles[cell] not in WALK and tiles[cell] not in TOPS:
            return []
        if tiles[cell] in WALK and self._wayOut(tiles, cell, False):
            return [cell]
        found, ends = [cell], set()
        for spot in found:
            for there in self._beside(spot):
                if there in found or self._atEdge(there):
                    continue
                if tiles[there] in TOPS or tiles[there] in THIEF_GOES and not self._wayOut(tiles, there, False):
                    found.append(there)
                elif tiles[there] in THIEF_GOES and self._wayOut(tiles, there, True):
                    ends.add(there)
        return sorted(ends)

    def landing(self, hole):
        """Where Link comes down who falls here"""
        return self.lands.get(hole, self.below(hole))

    def _setBoard(self):
        """The squares of all screens as one board"""
        if len(set(self.screens)) < len(self.screens) or len(self.screens) > MOST_SCREENS:
            raise Problem("A big room can have %d screens" % MOST_SCREENS)
        left, top = (min(place[n] for place in self.screens) for n in (0, 1))
        self.screens = [(x - left, y - top) for x, y in self.screens]
        self.wide, self.high = (10 * (max(place[0] for place in self.screens) + 1), 8 * (max(place[1] for place in self.screens) + 1))
        self.size = self.wide * self.high
        self.steps = (1, -1, self.wide, -self.wide)
        numbers = {place: n for n, place in enumerate(self.screens)}
        self.screen = [numbers.get((cell % self.wide // 10, cell // self.wide // 8)) for cell in range(self.size)]  # which one a cell is on
        self.bits = [1 << cell for cell in range(self.size)]
        self.left, self.right = (self.maskOf(range(x, self.size, self.wide)) for x in (0, self.wide - 1))
        self.border = {cell for cell in range(self.size) if any(self.at(cell % self.wide + dx, cell // self.wide + dy) is None for dx, dy in STEPS.values())}  # (walls)
        # {step: the cells it leads to that are on the same screen as the one before}
        self.within = {step: self.maskOf(cell for cell in range(self.size) if self.near(cell, -step) is not None) for step in self.steps}
        reached, todo = {0}, [0]
        while todo:
            for side in SIDES:
                there = self._beyond(todo[0], side)
                if there is not None and there not in reached:
                    reached.add(there)
                    todo.append(there)
            todo.pop(0)
        if len(reached) < len(self.screens):
            raise Problem("All screens of a big room have to touch")

    def _beyond(self, screen, side):
        """The screen on this side of that one, or None"""
        x, y = self.screens[screen]
        there = x + STEPS[side][0], y + STEPS[side][1]
        return self.screens.index(there) if there in self.screens else None

    def parts(self):
        return [Screen(self, n) for n in range(len(self.screens))]

    def at(self, x, y):
        """The cell there, None: it is on no screen"""
        cell = x + y * self.wide
        return cell if 0 <= x < self.wide and 0 <= y < self.high and self.screen[cell] is not None else None

    def cell(self, number):
        """From the text's number. ValueError: there is none"""
        screen, cell = divmod(number, 100)
        if screen >= len(self.screens) or cell >= 80:
            raise ValueError(number)
        x, y = self.screens[screen]
        return x * 10 + cell % 10 + (y * 8 + cell // 10) * self.wide

    def number(self, cell):
        """... and back"""
        return (self.screen[cell] or 0) * 100 + cell % self.wide % 10 + cell // self.wide % 8 * 10

    def near(self, cell, step):
        """The cell one step on, None: it is on another screen, or on none"""
        there = cell + step
        return there if 0 <= there < self.size and self.screen[there] == self.screen[cell] is not None and (abs(step) != 1 or there // self.wide == cell // self.wide) else None

    def over(self, cell, step):
        """The cell where a block that is pushed goes, None: it can't. Only with the free camera it can go to another screen"""
        there = cell + step
        return there if self.camera and 0 <= there < self.size and self.screen[there] is not None and (abs(step) != 1 or there // self.wide == cell // self.wide) else self.near(cell, step)

    def isTop(self, cell):
        """Is this in the upper wall?"""
        return self.at(cell % self.wide, cell // self.wide) is not None and self.at(cell % self.wide, cell // self.wide - 1) is None

    def around(self, cell):
        """Those beside it on its screen"""
        return [there for there in (self.near(cell, step) for step in self.steps) if there is not None]

    def maskOf(self, cells):
        found = 0
        for cell in cells:
            found |= self.bits[cell]
        return found

    # ---- Does it work?

    def check(self):
        """Raises Problem if not. (Its cells are the text's numbers)"""
        try:
            self._check()
        except Problem as e:
            raise Problem(str(e), [self.number(cell) for cell in e.cells])

    def _check(self):
        if any(tile not in TILES for tile in self.tiles) or any(self.tiles[n] not in (*WALLS, OUTSIDE, *((LEVER,) if self.isTop(n) else ())) for n in self.border):
            raise Problem("This is not a room")
        levers = [n for n, tile in enumerate(self.tiles) if tile == LEVER]
        if len(levers) > 1:
            raise Problem("A room can have one lever", levers)
        if levers and (self.near(levers[0], self.wide) is None or self.tiles[levers[0] + self.wide] not in WALK or levers[0] in self.doors):
            raise Problem("The lever goes on a wall with floor below it", levers)
        if not self.exits:
            raise Problem("It needs an exit")
        handles = [cell for enemy, cell in self.enemies if enemy == HANDLE and (not self.isTop(cell) or not {self.tiles[cell + self.wide], self.tiles[cell + 2 * self.wide]} <= WALK or cell in self.doors)]
        if handles:
            raise Problem("A handle goes in the upper wall, with two squares of floor below it", handles)
        for side, at in self.exits.items():
            if at > (7 if side[-1] in "NS" else 5):
                raise Problem("This is not a room")
            dx, dy = STEPS[side[-1]]
            cells = [cell - dx - dy * self.wide for cell in self.openings[side]]
            if not any(self.tiles[cell] in WALK or self.tiles[cell] in (ICE, *WARPS) for cell in cells) or any(self.tiles[cell] in WALLS or self.tiles[cell] == OUTSIDE for cell in cells):
                raise Problem("Something is in the way behind an exit", cells)
        if all(side in self.only_in for side in self.exits):
            raise Problem("Link needs a way out")
        groups = {}
        for cell, tile in self._allTiles():
            if tile in GROUPS:
                groups.setdefault(GROUPS[tile], []).append(cell)
        if len(groups) > 1:
            raise Problem("A room can't have both %s and %s" % tuple(list(groups)[:2]), list(groups.values())[1])
        for group, cells in groups.items():
            if self.look not in LOOKS.get(group, (self.look,)):
                raise Problem("There is no %s with this look" % group, cells)
        gems = [cell for cell, tile in enumerate(self.tiles) if tile in (GEM, ICE_GEM)]
        for screen in range(len(self.screens)):
            there = [cell for cell in gems if self.screen[cell] == screen]
            if len(there) > MOST_GEMS:
                raise Problem("A room can have %d gems" % MOST_GEMS, there[MOST_GEMS:])
            there += [cell for cell, tile in enumerate(self.tiles) if tile in DRAWN - {SWITCH, BALL, HOLE} and self.screen[cell] == screen]
            if there and len(self.enemiesOn(screen, self.allEnemies())) >= MOST_ENEMIES:
                raise Problem("With %s a room can have %d enemies" % ({CART: "a cart", ICE_BLOCK: "ice blocks", TWIN: "a mirror statue", THIEF: "a thief", **dict.fromkeys(PICTURE, "a picture")}.get(self.tiles[there[0]], "gems"), MOST_ENEMIES - 1), there)
        for pair in self.warp_pairs:
            if len(pair) != 2:
                raise Problem("A screen has two warp tiles of a color, or none", pair)
            beside = [cell for cell in pair if any(tile in (ICE, ICE_GEM, STATION, CART) for there in self.around(cell) for other, tile in self._allTiles() if other == there)]
            if beside:
                raise Problem("A warp tile can't be beside ice or a station", beside)
        cards = {}
        for cell, tile in enumerate(self.tiles):
            if tile in CARDS:
                cards.setdefault((self.screen[cell], tile), []).append(cell)
            x, y = cell % self.wide, cell // self.wide
            if tile == FIELD and all(self.at(x + dx, y + dy) is not None and self.tiles[self.at(x + dx, y + dy)] in (*PITS, FIELD_PIT, HIDDEN_PIT) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy):
                raise Problem("There is only a pit around this covered tile, wherever Link goes", [cell])
        odd = [cells for cells in cards.values() if len(cells) != 2]
        if odd:
            raise Problem("Of each card a screen has two, or none", odd[0])
        holes = [cell for cell, tile in enumerate(self.tiles) if tile == HOLE]
        if holes and self.camera:
            raise Problem("There are no holes to another floor with the free camera", holes)
        changed = {cell for rule in self.rules for _, cells in rule.changes() for cell in cells}
        wrong = [cell for cell in holes if self.below(cell) is None or self.tiles[self.below(cell)] not in (*FREE, FIELD) or self.below(cell) in changed]
        wrong = [cell for cell in wrong if cell not in self.lands or self.below(cell) is None]  # (blocks do not get through there then)
        if wrong:
            raise Problem("A hole leads to the same place on the next screen: there has to be floor", wrong)
        wrong = [spot for hole, spot in self.lands.items() if self.screen[spot] != self.screen[hole] + 1 or spot in self.border or self.tiles[spot] not in (*WALK, *TOPS) or spot in changed]
        if wrong:
            raise Problem("Link has to come down on floor, on the next screen", wrong)
        if holes and not any(rule.changes() for rule in self.rules):
            # (as if he could get everything out of his way)
            clear = tuple(FLOOR if tile in (PUSH_BLOCK, ICE_BLOCK, CRACKED_BLOCK, POT, CRYSTAL, *MIRRORS, *DICE, *PICTURE, *COLORED) else tile for tile in self.tiles)
            shut = [cell for cell in holes if not (down := self.comesDown(self.tiles, self.landing(cell))) or
                    all(self.reach(clear, down, frozenset().union(*SETS)).isdisjoint(cells) for cells in self.openings.values())]
            if shut:
                raise Problem("Who falls down this hole can't get out any more", shut)
        thieves = [cell for cell, tile in enumerate(self.tiles) if tile == THIEF]
        if thieves and (len(thieves) > 1 or len(self.screens) > 1):
            raise Problem("A room can have one thief, and only if it is one screen", thieves)
        twins = [cell for cell, tile in enumerate(self.tiles) if tile == TWIN]
        if twins:
            if len(twins) > 1 or len(self.screens) > 1:
                raise Problem("A room can have one mirror statue, and only if it is one screen", twins)
            others = [cell for cell, tile in self._allTiles() if tile in ALONE]
            if others:
                raise Problem("A mirror statue can't be together with this", others)
        rolling = [cell for cell, tile in enumerate(self.tiles) if tile in DICE or tile in TARGETS]
        if rolling and (CRYSTAL in self.tiles or "conveyor belts" in groups):
            raise Problem("A room can't have both rolling blocks and %s" % ("crystals" if CRYSTAL in self.tiles else "conveyor belts"), rolling)
        for screen in range(len(self.screens)):
            for some, most, what in ((LIGHTS, MOST_LIGHTS, "lamps that shine"), ((*DICE, *MIRRORS), MOST_ROLLING, "mirrors and rolling blocks to push")):
                there = [cell for cell, tile in enumerate(self.tiles) if tile in some and self.screen[cell] == screen]
                if len(there) > most:
                    raise Problem("A room can have %d %s" % (most, what), there[most:])
        for ball in [cell for cell, tile in enumerate(self.tiles) if tile == BALL]:
            if ball not in self.balls:
                raise Problem("What does this crystal ball turn?", [ball])
        for ball, cells in self.balls.items():
            if self.tiles[ball] != BALL or sum(self.tiles[cell] not in COLORED for cell in cells) > MOST_TURNED or len(set(cells)) < len(cells):
                raise Problem("This is not a room", [ball])
            wrong = [cell for cell in cells if self.tiles[cell] not in TURNS or self.screen[cell] != self.screen[ball]]
            if wrong:
                raise Problem("A crystal ball turns curves and mirrors that can turn, on its own screen", wrong)
        if self.pieces() and any(enemy == FILLER for enemy, _ in self.enemies):
            raise Problem("A room can't have a floor filler together with the big pieces or puzzles", [cell for enemy, cell in self.enemies if enemy == FILLER])
        torches = [cell for cell, tile in enumerate(self.tiles) if tile == LIT] + [cell for rule in self.rules if rule.when == "T" for cell in rule.cells]
        if "water" in groups and torches:
            raise Problem("A room with water can't have lit torches", torches)
        if self.tiles.count(CHEST) > 1:
            raise Problem("A room can have one chest", [cell for cell, tile in enumerate(self.tiles) if tile == CHEST])
        if self.appears and self.chest is None:
            raise Problem("There is no chest that could appear")
        self._checkEnemies()
        for n, text in enumerate(self.texts):
            if max(map(len, text.split()), default=17) > 16 or len(encode(text)) > 0x5E:
                raise Problem("Text %d is too long, or one of its words" % (n + 1))
        if self.trigger == "R":
            roomrules.check(self)
        else:
            self._checkTrigger()
        if self.trigger == "R":
            for side in self.exits:
                self._best(side)  # (plays it)
                if self.trouble:
                    raise Problem(self.trouble)
            never = next((n for n, rule in enumerate(self.rules) if n not in self.player.done and not rule.restarts), None)
            if never is not None and self.player.lost:
                raise Problem(TOO_MUCH)
            if never is not None:
                if self.rules[never].when == "E":
                    raise Problem("Nothing can box the thief in here. Blocks have to leave it %d squares or less" % roomrules.FEW, [self.tiles.index(THIEF)])
                raise Problem("Rule %d can never happen" % (never + 1), self.rules[never].cells)
        if self._played() and self.chest is not None and not any("chest" in self._best(side)[3] for side in self.exits):
            raise Problem("Nobody can get to the chest. Link opens it from below", [self.chest])
        for side in self.exits:
            if not any(self.takes(side, other) for other in self.exits if other not in self.only_in):
                raise Problem("Who comes in there can't get out any more", self.openings[side])
        if len(self.exits) > 1 and not any(self.takes(one, other) for one in self.exits for other in self.exits if one != other and other not in self.only_in):
            raise Problem("There is no way from one exit to another")
        if self.chest is not None and not any(self.takes(side, "chest") for side in self.exits):
            raise Problem("Nobody can get to the chest. Link opens it from below", [self.chest])

    def _allTiles(self):
        """(cell, tile), with those that rules put there"""
        return [*enumerate(self.tiles), *((cell, tile) for rule in self.rules for tile, cells in rule.tiles for cell in cells)]  # (not what comes and goes)

    def isWide(self, side):
        """Is there floor behind the first square of this exit? (A bomb wall opens only that one)"""
        dx, dy = STEPS[side[-1]]
        return self.tiles[self.openings[side][0] - dx - dy * self.wide] in (*WALK, *WARPS, ICE)

    def inRom(self):
        """Its tiles as the ROM has them. (With hidden floor, no pit shows where it begins. With the free camera, no torch makes it dark:
        each screen would have its own light)"""
        dark = self.dark()
        if self.camera:
            return [LIT if tile == UNLIT else there for tile, there in zip(self.tiles, self._inRom(dark))]
        return self._inRom(dark)

    def dark(self):
        """Does no pit show where it begins? (Then it would give hidden floor away. And light over it has one look only)"""
        return HIDDEN_FLOOR in self.tiles or self.pieces()

    def pieces(self):
        """Does it need patches/roompieces.py?"""
        return any(tile in PIECES or tile == SWITCH for _, tile in self._allTiles())

    def _inRom(self, dark):
        return [HIDDEN_CHEST if tile == CHEST and self.appears else PITS[0] if dark and tile in PITS else LATER.get(tile, tile) for tile in self.tiles]

    def isLater(self, tile):
        """Can the ROM's room not have this one? (patches/roomrules.py puts it there)"""
        return tile in LATER or tile == UNLIT and self.camera

    def enemiesOn(self, screen, enemies):
        return [(enemy, cell) for enemy, cell in enemies if self.screen[cell] == screen]

    def allEnemies(self):
        """(enemy, cell), with those that rules bring"""
        return self.enemies + [(enemy, cell) for rule in self.rules for enemy, cells in rule.enemies for cell in cells]

    def fighters(self):
        """Those that Link has to beat"""
        return [enemy for enemy, _ in self.enemies if enemy in ENEMIES and ENEMIES[enemy][1]]

    def _checkEnemies(self):
        for screen in range(len(self.screens)):
            if len(self.enemiesOn(screen, self.allEnemies())) > MOST_ENEMIES:
                raise Problem("A %s can have %d enemies" % ("screen" if screen or len(self.screens) > 1 else "room", MOST_ENEMIES))
        if len({cell for _, cell in self.enemies}) < len(self.enemies):
            raise Problem("Two enemies are in one place")
        for enemy, cell in self.enemies:
            if enemy not in ENEMIES:
                raise Problem("This is not a room")
            if (self.tiles[cell] in WALLS or self.tiles[cell] in (OUTSIDE, CHEST, LEVER)) != (enemy == HANDLE):
                raise Problem("An enemy is in a wall", [cell])
        for enemies in [self.allEnemies()] if self.camera else [self.enemiesOn(screen, self.allEnemies()) for screen in range(len(self.screens))]:
            sheets(enemies)
        if self.trigger != "R" and any(enemy == FILLER for enemy, _ in self.enemies):
            raise Problem("The floor filler needs a rule of your own: what has to be filled?", [cell for enemy, cell in self.enemies if enemy == FILLER])

    def _checkTrigger(self):
        """Can what Link has to do be done?"""
        for thing, name in (CART, "a cart"), (ICE_BLOCK, "ice blocks"), (TWIN, "a mirror statue"), *((tile, "blocks that go up and down") for tile in COLORED), (TRAIL, "a trail of powder"), (KEG, "a keg"), (THIEF, "a thief"):
            if self.trigger and thing in self.tiles:
                raise Problem("With %s, use rules of your own for what has to be done" % name, [cell for cell, tile in enumerate(self.tiles) if tile == thing])
        if self.trigger == "K" and not any(ENEMIES[enemy][1] for enemy, _ in self.enemies):
            raise Problem("There is no enemy to beat")
        if self.trigger == "P" and PUSH_BLOCK not in self.tiles:
            raise Problem("There is no block to push")
        if self.trigger == "T" and self.tiles.count(UNLIT) < 2:
            raise Problem("It needs two torches that are not lit")
        if self.trigger == "S" and STATUE not in self.tiles:
            raise Problem("There is no statue")
        if self.trigger and any(self.takes(side, "solve") is None for side in self.exits):
            raise Problem({"P": "Link can't push the block from every exit", "T": "Link can't get to two torches from every exit",
                           "S": "Link can't stand below the statue from every exit"}.get(self.trigger, "It can't be done"),
                          [cell for cell, tile in enumerate(self.tiles) if tile == {"P": PUSH_BLOCK, "T": UNLIT, "S": STATUE}.get(self.trigger)])

    # ---- What it takes

    def freezes(self, cells, enemies=None):
        """Are there enemies that the Ice Rod can freeze, on the screen of these squares?"""
        enemies = enemies if enemies is not None else [*self.enemies, *((enemy, cell) for rule in self.rules for enemy, there in rule.enemies for cell in there)]
        return any(enemy in FREEZES and self.screen[cell] in {self.screen[there] for there in cells} for enemy, cell in enemies)

    def lacks(self, off):
        """Without these items (locations/items.py NEW_ITEMS) Link can't get everywhere: which ones would do, [] if he can. [frozenset]"""
        if not self._played() or off.isdisjoint(roomrules.player(self).more()):
            return []
        for start in self.exits:
            for end in (*(side for side in self.exits if side != start and side not in self.only_in), *(("chest",) if self.chest is not None else ())):
                sets = [frozenset(some) & off for some in self.takes(start, end) or ()]
                if sets and all(sets):
                    return sorted({some for some in sets if not any(other < some for other in sets)}, key=sorted)
        return []

    def takes(self, start, end):
        """What Link needs from this exit to an end: another exit, "chest" or "solve" (where he can do what he has to do). The smallest sets of
        items that are enough, None: there is no way"""
        if start not in self.__ways:
            self.__ways[start] = self._flood(start)
        return self.__ways[start].get(end)

    def _played(self):
        """Does it take more than walking? Then roomrules.py plays it"""
        return self.trigger == "R" or not {CART, ICE_BLOCK, TWIN, TRAIL, KEG}.isdisjoint(self.tiles) or self.balls and not {*COLORED}.isdisjoint(self.tiles) or STATION in self.tiles and not self.trigger

    def _flood(self, start, everything=False):
        if self._played():
            return self._play(start)
        found, tiles = {}, set(self.tiles)
        gaps = bool(tiles & GAPS) or DEEP in tiles
        matters = {item for item, there in ((FEATHER, gaps), (POWER_BRACELET, POT in tiles), (BOMB, CRACKED_BLOCK in tiles), (HOOKSHOT, gaps or bool(tiles & {ICE, ICE_GEM, *LEDGES})),
                                            (FLIPPERS, DEEP in tiles), (PEGASUS_BOOTS, gaps or CRYSTAL in tiles)) if there}
        for items in SETS if everything else [items for items in SETS if items <= matters]:
            seen = self._reach(start, items)
            after = self._after(seen, items) if self.shuts or self.appears else seen
            out, chest = after if self.shuts else seen, after if self.appears else seen
            for end, there in (*((side, set(cells) & out) for side, cells in self.openings.items()), ("chest", self.chest is not None and self.chest + self.wide in chest),
                               ("solve", self.trigger and self._solves(seen))):
                if there and not any(less <= items for less in found.get(end, ())):
                    found.setdefault(end, []).append(items)
        return found

    def _play(self, start):
        """As _flood, for a room with rules. (With one more item than the shortest way takes, no further: that would take too long)"""
        tokens, known, gets, ends = self._best(start)
        everything, found = frozenset(tokens), {}
        if self.trouble == TOO_MUCH:
            return {end: [everything] for end in ends}
        self.player.left = max(600, roomrules.MOST_IN_ALL // len(self.exits))  # (the same wherever the others start)
        for end in ends:
            must = frozenset(token for token in tokens if end not in gets(everything - {token}))
            others, ways = [token for token in tokens if token not in must], []
            for size in range(len(others) + 1):
                if ways and size > min(map(len, ways)) - len(must) + 1:
                    break
                for some in itertools.combinations(others, size):
                    items = must | set(some)
                    if not any(way <= items for way in ways) and end in gets(items):
                        ways.append(items)
            found[end] = ways
        return found

    def _best(self, start):
        """Where he gets with all items: (these, {items: the ends}, a function for that, the ends)"""
        if start in self.__bests:
            return self.__bests[start]
        if not self.player:
            self.player = roomrules.player(self)
        self.player.left = roomrules.MOST_IN_ALL
        tokens, known = self.player.tokens(), {}

        def gets(items):
            if items not in known:
                now = self.player.play(start, items)
                known[items] = now & self.player.solved(start, items), now
            return known[items][0]
        everything = frozenset(tokens)
        ends = gets(everything)
        all_ends = {side for side in self.exits if side not in self.only_in} | ({"chest"} if self.chest is not None else set())
        if (ends < all_ends or any(n not in self.player.done and not rule.restarts for n, rule in enumerate(self.rules))) and self.player.more():
            tokens = tokens + self.player.more()  # (the cane, the Ice Rod: only if it takes them)
            everything, self.player.lost, self.player.left = frozenset(tokens), False, roomrules.MOST_IN_ALL
            ends = gets(everything)
        if known[everything][1] - ends:
            self.trouble = self.trouble or "Once every rule is done, Link can't get everywhere any more. It stays like that"
        if self.player.lost and len(ends) < len(self.exits) - len(self.only_in) + (self.chest is not None):
            self.trouble = self.trouble or TOO_MUCH
        self.__bests[start] = tokens, known, gets, ends
        return self.__bests[start]

    def _after(self, seen, items):
        """Where Link can get to once he did what the room asks for: not everywhere, if a ledge or ice took him there"""
        beside = lambda cell, there: [other for other in self.around(cell) if other in there]
        find = lambda tile: [cell for cell, there in enumerate(self.tiles) if there == tile]
        go, regions = lambda spot, tiles=self.tiles: self.reach(tiles, (spot,), items), []
        if self.trigger == "S":
            regions = [go(cell + self.wide) for cell in find(STATUE) if self.near(cell, self.wide) in seen]
        elif self.trigger == "P":
            for cell in find(PUSH_BLOCK):
                for step in self.steps:
                    if self.near(cell, -step) in seen and self.over(cell, step) is not None and self.tiles[cell + step] in WALK:
                        now = list(self.tiles)
                        now[cell], now[cell + step] = FLOOR, BLOCK
                        regions.append(go(cell - step, now))
        elif self.trigger == "T":
            for one in find(UNLIT):
                for there in {frozenset(go(spot)) for spot in beside(one, seen)}:
                    regions += [go(spot) for two in find(UNLIT) if two != one for spot in beside(two, there)]
        else:
            return seen
        return set().union(*regions)

    def _solves(self, seen):
        beside = lambda tile: [cell for cell, there in enumerate(self.tiles) if there == tile and any(other in seen for other in self.around(cell))]
        if self.trigger == "P":
            return any(self.near(cell, -step) in seen and self.over(cell, step) is not None and self.tiles[cell + step] in WALK for cell in beside(PUSH_BLOCK) for step in self.steps)
        if self.trigger == "T":
            return len(beside(UNLIT)) >= 2
        if self.trigger == "S":
            return any(self.near(cell, self.wide) in seen for cell in beside(STATUE))
        return True

    @staticmethod
    def opens(tile, items):
        """Something that Link gets out of his way, or swims in"""
        return {POT: POWER_BRACELET, CRACKED_BLOCK: BOMB, CRYSTAL: PEGASUS_BOOTS, DEEP: FLIPPERS}.get(tile) in items

    def stands(self, tiles, cell, items):
        return tiles[cell] in WALK or tiles[cell] in WARPS or tiles[cell] == DEEP and FLIPPERS in items or cell in self.doors

    def leads(self, tiles, cell):
        """Does Link come out at the other end, if he steps on the warp tile here? (Nothing may be on either)"""
        return tiles[cell] in WARPS and tiles[self.warps[cell]] in WARPS

    @staticmethod
    def falls(tile):
        return tile in GAPS or tile == DEEP

    def _reach(self, start, items):
        """The cells Link can stand on, from this exit"""
        return self.reach(self.tiles, self.openings[start], items)

    def reach(self, tiles, cells, items):
        """The same from these cells, with these tiles. (Sets of cells are numbers here, with a bit for each: bits. That is a lot faster)"""
        ice = frozenset(cell for cell, tile in enumerate(tiles) if tile == ICE or tile == ICE_GEM) if ICE in tiles or ICE_GEM in tiles else ()
        if ice:
            tiles = [OUTSIDE if cell in ice else tile for cell, tile in enumerate(tiles)]
        wide, within, there = self.wide, self.within, bytes(tiles)[::-1]
        find = lambda some: int(there.translate(_table(some)), 2)
        inside = ~self.door_bits
        opened = frozenset(tile for tile in (POT, CRACKED_BLOCK, CRYSTAL, DEEP) if self.opens(tile, items))
        stands, gaps = find(opened | _WALK) | self.door_bits, find(_FALLS) & inside
        # (over a ledge or a pit only on his screen)
        ledges = [(dx + dy * wide, find(frozenset((tile,))) & inside & within[dx + dy * wide]) for tile, (dx, dy) in LEDGES.items()]
        ledges = [(step, ledge) for step, ledge in ledges if ledge]
        far = 0 if FEATHER not in items or not gaps else 3 if PEGASUS_BOOTS in items else 1
        pulls = self._pulls(tiles, self.doors, stands) if HOOKSHOT in items else ()
        # Arrows: {step: those that he can't leave this way}
        arrows = {step: 0 for step in self.steps}
        for arrow, (dx, dy) in ARROW_WAYS.items() if not ARROW_SET.isdisjoint(tiles) else ():
            for step in self.steps:
                arrows[step] |= find(frozenset((arrow,))) if step != dx + dy * wide else 0
        every = arrows[1] | arrows[-1]
        # Warp tiles: who steps on one comes out on the other, unless something is on that one
        warps = []
        for cell, other in self.warps.items():
            if self.leads(tiles, cell):
                warps.append((self.maskOf(there for there in self.around(cell) if not every or not arrows[cell - there] & self.bits[there]), self.bits[other]))
            elif tiles[cell] in WARPS:
                stands |= self.bits[cell]
        for cell in range(len(tiles)) if HOLE in tiles else ():  # (he falls)
            end = self.comesDown(tiles, self.landing(cell)) if tiles[cell] == HOLE else ()
            if end:
                warps.append((self.maskOf(there for there in self.around(cell) if not every or not arrows[cell - there] & self.bits[there]), self.maskOf(end)))
        # Ice: he only stops where something is in his way, or behind it. {where he gets to: from where}
        slides, icy = {}, self.maskOf(ice)
        if ice:
            holds, falls = find(frozenset((*_WALK, *WARPS, *((DEEP,) if FLIPPERS in items else ())))) | self.door_bits, find(_FALLS)
            for step, those, last, there in self._runs(ice):
                end = there if there & holds else 0 if there & falls else last
                if end:
                    slides[end] = slides.get(end, 0) | those & ~arrows[step]
        # {how far: the cells with only floor that far back}. So a few steps go through a whole row
        ways = []
        for step, floor, most in ((1, stands & ~self.left, wide), (-1, stands & ~self.right, wide), (wide, stands, self.high), (-wide, stands, self.high)):
            size, way = 1, []
            if every:
                floor &= ~_moved(arrows[step], step)
            while size < most and floor:
                way.append((step * size, floor))
                floor &= _moved(floor, step * size)
                size *= 2
            ways += way
        seen, before = self.maskOf(cells), 0
        while seen != before:
            before = seen
            for step, floor in ways:
                seen |= (seen << step if step > 0 else seen >> -step) & floor
            for step, ledge in ledges:
                seen |= _moved(_moved(seen & ~arrows[step] & ~icy, step) & ledge, step) & stands & within[step]
            for step in self.steps if far else ():
                over = seen & ~arrows[step] & ~icy
                for _ in range(far):
                    over = _moved(over, step) & gaps & within[step]
                    seen |= _moved(over, step) & stands & within[step]
            for ray, end in pulls:
                if seen & ray & ~every:
                    seen |= end
            for end, those in slides.items():
                if seen & those:
                    seen |= end
            for ray, end in warps:
                if seen & ray:
                    seen |= end
        return {cell for cell, bit in enumerate(bin(seen)[:1:-1]) if bit == "1"}

    def _runs(self, ice):
        """The rows of ice: [(which way, the cells from where he slides to its end, its last cell, the one after that or None)]"""
        if ice not in self.__runs:
            self.__runs.clear()
            found = self.__runs[ice] = []
            for dx, dy in STEPS.values():
                step = dx + dy * self.wide
                back = lambda cell: self.at(cell % self.wide - dx, cell // self.wide - dy)
                for cell in ice:
                    if back(cell) in ice:
                        continue
                    run = [cell]
                    while (there := self.at(run[-1] % self.wide + dx, run[-1] // self.wide + dy)) in ice:
                        run.append(there)
                    found.append((step, self.maskOf([*run[:-1], *({back(cell)} - {None})]), self.bits[run[-1]], self.bits[there] if there is not None else 0))
        return self.__runs[ice]

    def passes(self, tiles, region, gem):
        """Where Link can end up if he slides over this square, from any of these"""
        tiles, ends = tuple(ICE if tile == ICE_GEM else tile for tile in tiles), set()
        for cell in region:
            for dx, dy in STEPS.values():
                x, y, way = cell % self.wide + dx, cell // self.wide + dy, []
                while self.at(x, y) is not None and tiles[x + y * self.wide] == ICE:
                    way.append(x + y * self.wide)
                    x, y = x + dx, y + dy
                if gem in way:
                    there = self.at(x, y)
                    ends.add(there if there in region and tiles[there] != ICE else way[-1] if way[-1] in region else None)
        return sorted(ends - {None})

    def _pulls(self, tiles, doors, stands):
        """What the hookshot does, on one screen: [(the cells he can shoot from, the one where that takes him)]"""
        stops = {*WALLS, OUTSIDE, STATUE, UNLIT, LIT, LEVER, STONE, SWITCH, SWITCHED, *LIGHTS, TURN_SLASH, TURN_BACK, SUN, CART, ICE_BLOCK, TWIN, *SYMBOLS, *HOOKED}
        found = []
        for cell in [cell for cell, tile in enumerate(tiles) if tile in HOOKED and cell not in doors]:
            for step in self.steps:
                there, ray = self.near(cell, step), []
                while there is not None and (there in doors or tiles[there] not in stops):
                    ray.append(there)
                    there = self.near(there, step)
                if ray and there is not None and stands & self.bits[there]:
                    ray.append(there)  # (he can clear that one away, and stand there)
                if ray and stands & self.bits[ray[0]]:
                    found.append((self.maskOf(ray), self.bits[ray[0]]))
        return found

    def event(self):
        """The game's number for it (14:4000)"""
        if self.trigger == "R":
            return 0
        return TRIGGERS[self.trigger] | (CHEST_APPEARS if self.appears else DOORS_OPEN if self.shuts else 0) if self.trigger else 0

    def animation(self):
        group = next((GROUPS[tile] for _, tile in self._allTiles() if tile in GROUPS), None)
        return ANIMATED.get(group, 0x04)

    def tileset(self):
        return DICE_TILESET if any(tile in DICE or tile in TARGETS for tile in self.tiles) else OWN_TILESET if self.engine() else CRYSTAL_TILESET if CRYSTAL in self.tiles else 0x00

    def engine(self):
        """Does it need patches/roomrules.py?"""
        return self.trigger == "R" or len(self.screens) > 1 or any(tile in self.tiles for tile in (MARK, BUTTON, LEVER, *LATER))


class Screen:
    """One screen of a room, as if it was one: cells from 0 to 79"""
    def __init__(self, drawing, n):
        self.drawing, self.n = drawing, n
        self.cells = [drawing.cell(n * 100 + cell) for cell in range(80)]
        self.tiles = [drawing.tiles[cell] for cell in self.cells]
        self.enemies = [(enemy, self.local(cell)) for enemy, cell in drawing.enemiesOn(n, drawing.enemies)]
        self.exits = {side[-1]: at for side, at in drawing.exits.items() if int(side[:-1] or 0) == n}
        self.only_in = {side[-1] for side in drawing.only_in if int(side[:-1] or 0) == n}
        self.chest = self.local(drawing.chest) if drawing.chest is not None and drawing.screen[drawing.chest] == n else None
        self.goes_on = [side for side in SIDES if drawing._beyond(n, side) is not None]  # (no wall there: the next screen)

    def local(self, cell):
        return self.drawing.number(cell) % 100

    def has(self, cell):
        return self.drawing.screen[cell] == self.n

    def inRom(self):
        there = self.drawing.inRom()
        return [there[cell] for cell in self.cells]


HOOKED = {POT, BLOCK, PUSH_BLOCK, CRACKED_BLOCK, CRYSTAL, CHEST, *DICE, *MIRRORS}  # what the hookshot pulls Link to
ITEMS = (FEATHER, POWER_BRACELET, BOMB, HOOKSHOT, FLIPPERS, PEGASUS_BOOTS)
SETS = [frozenset(some) for size in range(len(ITEMS) + 1) for some in itertools.combinations(ITEMS, size)]  # (the small ones first)


@functools.lru_cache(100)
def read(code):
    """The Drawing with this text, once"""
    return Drawing(code)


def spritesOf(enemy):
    """{which of the room's 4 sprite sheets: the ones that will do}"""
    data = entityData.SPRITE_DATA[enemy]
    if callable(data):
        data = data(types.SimpleNamespace(room=0x100))  # (some look different outside dungeons)
    if data is None:
        data = 1, 0x91  # (the Zols: entityData.py does not say)
    return {data[n]: {data[n + 1]} if isinstance(data[n + 1], int) else set(data[n + 1]) for n in range(0, len(data), 2)}


def _with(slots, enemy):
    """These sprite sheets, with the enemy's too, or None"""
    result = dict(slots)
    for slot, sheets_ in spritesOf(enemy).items():
        result[slot] = result.get(slot, sheets_) & sheets_
        if not result[slot]:
            return None
    return result


def sheets(enemies):
    """The 4 sprite sheets that these enemies need ($FF: any). A Problem if they need too many"""
    slots, there = {}, []
    for enemy in dict.fromkeys(enemy for enemy, _ in enemies):
        more = _with(slots, enemy)
        if more is None:
            rival = next((other for other in there if _with(spritesOf(other), enemy) is None), there[-1])
            raise Problem("%s and %s can't be in one room: the game has no space for both" % (ENEMIES[rival][0], ENEMIES[enemy][0]), [cell for other, cell in enemies if other == enemy])
        slots = more
        there.append(enemy)
    return bytes(max(slots[slot]) if slot in slots else 0xFF for slot in range(4))


def requirement(sets, r, drawing=None):
    """What takes() says, for the logic"""
    from logic.requirements import AND, OR
    if sets is None:
        return False
    if frozenset() in sets:
        return None
    names = {POWER_BRACELET: r.pot, roomrules.FIRE: r.fire, roomrules.PULL: POWER_BRACELET}  # (pots can go another way)
    if drawing and drawing.rules:
        for n, there in enumerate((drawing.enemies, *([(enemy, None) for enemy, _ in rule.enemies] for rule in drawing.rules))):
            names[roomrules.FIGHT + str(n)] = beating(there, r)
    order = [*ITEMS, *(token for token in sorted({token for some in sets for token in some}) if token not in ITEMS)]
    ways = []
    for some in sets:
        needs = [need for need in (names.get(item, item) for item in order if item in some) if need is not None]
        if not needs:
            return None
        ways.append(AND(*needs) if len(needs) > 1 else needs[0])
    return OR(*ways) if len(ways) > 1 else ways[0]


def beating(enemies, r):
    """What these take (None: nothing)"""
    from logic.requirements import AND
    needs = [r.enemy_requirements[ENEMIES[enemy][1]] for enemy in dict.fromkeys(enemy for enemy, _ in enemies) if ENEMIES[enemy][1]]
    return AND(*needs) if len(needs) > 1 else needs[0] if needs else None


def solving(drawing, r):
    """What doing it takes, once he is there. (Rooms with rules: takes() says it all)"""
    if drawing.trigger == "K":
        return beating(drawing.enemies, r)
    return {"T": r.fire, "S": BOW}.get(drawing.trigger)
