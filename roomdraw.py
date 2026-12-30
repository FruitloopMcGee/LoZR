"""Rooms that somebody drew in the plando maker's room builder (www/js/plandoroom.js). ownrooms.py puts them into a seed.

As text, in a plan and to share: LOOK/EVENT/EXITS/TILES/ENEMIES/NAME[/RULES[/TEXTS]]
    4/KD/N4,E3!/2521.../19.23,1E.45/KEESE CAVE
LOOK    the dungeon with its walls and colors, 1-8
EVENT   what Link has to do (TRIGGERS), then D: the doors shut until he did, C: the chest appears once he did. -: nothing. R: RULES (roomrules.py) say it all
EXITS   a side, where the opening starts, and !: only a way in
TILES   the 80 objects, 2 digits each: rows of 10. The outer ones are walls. Exits are not in there
ENEMIES a number of the game's (ENEMIES) and its cell, 0-79

The tiles are the game's own numbers. This module knows what Link needs to get from one place of the room to another."""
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
LATER = {STEP: FLOOR, LAMP: FLOOR, PAD: FLOOR, ICE: FLOOR, SWITCH: BLOCK, STONE: BLOCK, **dict.fromkeys(DICE, BLOCK), **dict.fromkeys(TARGETS, FLOOR), GEM: FLOOR, ICE_GEM: FLOOR, HIDDEN_FLOOR: PITS[0], HIDDEN_PIT: FLOOR}  # {what a room can have of them: what it is in the ROM}
FILLER = 0xB1                                    # Turtle Rock's thing that turns pits and lava into floor. As an enemy, but it is none
WALK = {FLOOR, FLOOR_2, CRUMBLES, SHALLOW, *CONVEYORS, MARK, BUTTON, STEP, STEPPED, LAMP, PAD, RAFT, *TARGETS, GEM, HIDDEN_FLOOR}
FREE = (FLOOR, FLOOR_2, MARK, BUTTON, 0xFC, 0xFD, 0xFE)  # a block can go there (the last: TARGETS)
GAPS = {*PITS, LAVA, SPIKES, HIDDEN_PIT}      # (spikes can be walked on, but not for free)
TILES = {OUTSIDE, *WALLS, *WALK, *GAPS, DEEP, POT, BLOCK, PUSH_BLOCK, CRACKED_BLOCK, CRYSTAL, STATUE, UNLIT, LIT, CHEST, LEVER, *LATER} - {STEPPED, RAFT}
RULE_TILES = {FLOOR, FLOOR_2, CRUMBLES, SHALLOW, *CONVEYORS, PITS[1], DEEP, LAVA, SPIKES, BLOCK, PUSH_BLOCK, POT, ICE}  # what a rule can put somewhere
# Some tiles share a place in the video memory: a room can have those of one group. {group: its animated tiles}
ANIMATED = {"water": 0x0C, "lava": 0x06, "conveyor belts": 0x07, "spikes": 0x04}
GROUPS = {DEEP: "water", SHALLOW: "water", LAVA: "lava", SPIKES: "spikes", **dict.fromkeys(CONVEYORS, "conveyor belts")}
LOOKS = {"water": (4, 5, 6), "lava": (8,)}  # only these dungeons have the colors for them
CRYSTAL_TILESET, OWN_TILESET, DICE_TILESET = 0x09, 0x2F, 0x2E  # (the others: patches/roomrules.py. The second has the crystal, too)

SIDES = "NESW"
STEPS = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
MOST_ENEMIES = 8  # (the game remembers no more of them as beaten)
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


class Problem(ValueError):
    """The room does not work. cells: where"""
    def __init__(self, text, cells=()):
        super().__init__(text)
        self.cells = list(cells)


BITS = [1 << cell // 10 * 11 + cell % 10 for cell in range(80)]  # (a bit between the rows, so that nobody walks around the edge)


def _moved(cells, step):
    return cells << step if step > 0 else cells >> -step


def openings(side, at):
    """The two cells of an exit"""
    return {"N": (at, at + 1), "S": (70 + at, 71 + at), "W": (at * 10, at * 10 + 10), "E": (at * 10 + 9, at * 10 + 19)}[side]


class Drawing:
    def __init__(self, code):
        self.code = code
        parts = code.split("/")
        parts += [""] * (8 - len(parts)) if len(parts) > 5 else []
        if len(parts) != 8 or not TEXTS.fullmatch(parts[7]) or not re.fullmatch(r"[1-8]", parts[0]) or not re.fullmatch(r"-|R|[%s](D|C|DC)" % "".join(TRIGGERS), parts[1]) or \
                not re.fullmatch(r"([NESW][1-7]!?(,[NESW][1-7]!?)*)?", parts[2]) or not re.fullmatch(r"[0-9A-F]{160}", parts[3]) or \
                not re.fullmatch(r"([0-9A-F]{2}\.[0-9]{1,2}(,[0-9A-F]{2}\.[0-9]{1,2})*)?", parts[4]) or not NAME.fullmatch(parts[5]):
            raise Problem("This is not a room")
        self.look, self.name = int(parts[0]), parts[5].strip()
        self.trigger = parts[1][0] if parts[1] != "-" else None
        self.shuts, self.appears = "D" in parts[1][1:], "C" in parts[1][1:]
        try:
            self.rules = roomrules.read(parts[6]) if self.trigger == "R" else []
            self.texts = parts[7].split("|") if parts[7] else []
        except ValueError:
            raise Problem("This is not a room")
        if self.trigger == "R":
            self.shuts, self.appears = any(rule.doors for rule in self.rules), any(rule.chest for rule in self.rules)
        self.tiles = list(bytes.fromhex(parts[3]))
        self.enemies = [(int(entry[:2], 16), int(entry[3:])) for entry in parts[4].split(",") if entry]
        self.exits, self.only_in = {}, set()
        for entry in parts[2].split(",") if parts[2] else ():
            if entry[0] in self.exits:
                raise Problem("A side can have one exit")
            self.exits[entry[0]] = int(entry[1])
            if entry.endswith("!"):
                self.only_in.add(entry[0])
        self.chest = self.tiles.index(CHEST) if CHEST in self.tiles else None
        self.__ways, self.player, self.trouble = {}, None, None  # (trouble: what check() has to say. The logic of a finished seed goes on with what it has)

    # ---- Does it work?

    def check(self):
        """Raises Problem if not"""
        if any(tile not in TILES for tile in self.tiles) or any(self.tiles[n] not in (*WALLS, OUTSIDE, *((LEVER,) if n < 10 else ())) for n in range(80) if n < 10 or n >= 70 or n % 10 in (0, 9)):
            raise Problem("This is not a room")
        levers = [n for n, tile in enumerate(self.tiles) if tile == LEVER]
        if len(levers) > 1:
            raise Problem("A room can have one lever", levers)
        if levers and (levers[0] >= 60 or self.tiles[levers[0] + 10] not in WALK or any(levers[0] in openings(side, at) for side, at in self.exits.items())):
            raise Problem("The lever goes on a wall with floor below it", levers)
        if not self.exits:
            raise Problem("It needs an exit")
        handles = [cell for enemy, cell in self.enemies if enemy == HANDLE and (cell > 9 or not {self.tiles[cell + 10], self.tiles[cell + 20]} <= WALK or cell in openings("N", self.exits.get("N", 20)))]
        if handles:
            raise Problem("A handle goes in the upper wall, with two squares of floor below it", handles)
        for side, at in self.exits.items():
            if at > (7 if side in "NS" else 5):
                raise Problem("This is not a room")
            dx, dy = STEPS[side]
            cells = [cell - dx - dy * 10 for cell in openings(side, at)]
            if not any(self.tiles[cell] in WALK or self.tiles[cell] == ICE for cell in cells) or any(self.tiles[cell] in WALLS or self.tiles[cell] == OUTSIDE for cell in cells):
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
        if len(gems) > MOST_GEMS:
            raise Problem("A room can have %d gems" % MOST_GEMS, gems[MOST_GEMS:])
        if gems and len(self.enemies) >= MOST_ENEMIES:
            raise Problem("With gems a room can have %d enemies" % (MOST_ENEMIES - 1), gems)
        rolling = [cell for cell, tile in enumerate(self.tiles) if tile in DICE or tile in TARGETS]
        if rolling and (CRYSTAL in self.tiles or "conveyor belts" in groups):
            raise Problem("A room can't have both rolling blocks and %s" % ("crystals" if CRYSTAL in self.tiles else "conveyor belts"), rolling)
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
                self.takes(side, side)  # (plays it)
            if self.trouble:
                raise Problem(self.trouble)
            never = next((n for n, rule in enumerate(self.rules) if n not in self.player.done and not rule.restarts), None)
            if never is not None and self.player.lost:
                raise Problem(TOO_MUCH)
            if never is not None:
                raise Problem("Rule %d can never happen" % (never + 1), self.rules[never].cells)
        for side in self.exits:
            if not any(self.takes(side, other) for other in self.exits if other not in self.only_in):
                raise Problem("Who comes in there can't get out any more", openings(side, self.exits[side]))
        if len(self.exits) > 1 and not any(self.takes(one, other) for one in self.exits for other in self.exits if one != other and other not in self.only_in):
            raise Problem("There is no way from one exit to another")
        if self.chest is not None and not any(self.takes(side, "chest") for side in self.exits):
            raise Problem("Nobody can get to the chest. Link opens it from below", [self.chest])

    def _allTiles(self):
        """(cell, tile), with those that rules put there"""
        return [*enumerate(self.tiles), *((cell, tile) for rule in self.rules for tile, cells in rule.tiles for cell in cells)]  # (not what comes and goes)

    def isWide(self, side):
        """Is there floor behind the first square of this exit? (A bomb wall opens only that one)"""
        dx, dy = STEPS[side]
        return self.tiles[openings(side, self.exits[side])[0] - dx - dy * 10] in (*WALK, ICE)

    def inRom(self):
        """Its tiles as the ROM has them. (With hidden floor, no pit shows where it begins)"""
        dark = HIDDEN_FLOOR in self.tiles
        return [HIDDEN_CHEST if tile == CHEST and self.appears else PITS[0] if dark and tile in PITS else LATER.get(tile, tile) for tile in self.tiles]

    def allEnemies(self):
        """(enemy, cell), with those that rules bring"""
        return self.enemies + [(enemy, cell) for rule in self.rules for enemy, cells in rule.enemies for cell in cells]

    def fighters(self):
        """Those that Link has to beat"""
        return [enemy for enemy, _ in self.enemies if enemy in ENEMIES and ENEMIES[enemy][1]]

    def _checkEnemies(self):
        if len(self.allEnemies()) > MOST_ENEMIES:
            raise Problem("A room can have %d enemies" % MOST_ENEMIES)
        if len({cell for _, cell in self.enemies}) < len(self.enemies):
            raise Problem("Two enemies are in one place")
        for enemy, cell in self.enemies:
            if enemy not in ENEMIES or cell >= 80:
                raise Problem("This is not a room")
            if (self.tiles[cell] in WALLS or self.tiles[cell] in (OUTSIDE, CHEST, LEVER)) != (enemy == HANDLE):
                raise Problem("An enemy is in a wall", [cell])
        sheets(self.allEnemies())
        if self.trigger != "R" and any(enemy == FILLER for enemy, _ in self.enemies):
            raise Problem("The floor filler needs a rule of your own: what has to be filled?", [cell for enemy, cell in self.enemies if enemy == FILLER])

    def _checkTrigger(self):
        """Can what Link has to do be done?"""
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

    def takes(self, start, end):
        """What Link needs from this exit to an end: another exit, "chest" or "solve" (where he can do what he has to do). The smallest sets of
        items that are enough, None: there is no way"""
        if start not in self.__ways:
            self.__ways[start] = self._flood(start)
        return self.__ways[start].get(end)

    def _flood(self, start, everything=False):
        if self.trigger == "R":
            return self._play(start)
        found, tiles = {}, set(self.tiles)
        gaps = bool(tiles & GAPS) or DEEP in tiles
        matters = {item for item, there in ((FEATHER, gaps), (POWER_BRACELET, POT in tiles), (BOMB, CRACKED_BLOCK in tiles), (HOOKSHOT, gaps or bool(tiles & {ICE, ICE_GEM, *LEDGES})),
                                            (FLIPPERS, DEEP in tiles), (PEGASUS_BOOTS, gaps or CRYSTAL in tiles)) if there}
        for items in SETS if everything else [items for items in SETS if items <= matters]:
            seen = self._reach(start, items)
            after = self._after(seen, items) if self.shuts or self.appears else seen
            out, chest = after if self.shuts else seen, after if self.appears else seen
            for end, there in (*((side, set(openings(side, at)) & out) for side, at in self.exits.items()), ("chest", self.chest is not None and self.chest + 10 in chest),
                               ("solve", self.trigger and self._solves(seen))):
                if there and not any(less <= items for less in found.get(end, ())):
                    found.setdefault(end, []).append(items)
        return found

    def _play(self, start):
        """As _flood, for a room with rules. (With one more item than the shortest way takes, no further: that would take too long)"""
        if not self.player:
            self.player = roomrules.Player(self)
        tokens, known = self.player.tokens(), {}

        def gets(items):
            if items not in known:
                now = self.player.play(start, items)
                known[items] = now & self.player.solved(start, items), now
            return known[items][0]
        everything = frozenset(tokens)
        ends, found = gets(everything), {}
        if known[everything][1] - ends:
            self.trouble = self.trouble or "Once every rule is done, Link can't get everywhere any more. It stays like that"
        if self.player.lost and len(ends) < len(self.exits) - len(self.only_in) + (self.chest is not None):
            self.trouble = self.trouble or TOO_MUCH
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

    def _after(self, seen, items):
        """Where Link can get to once he did what the room asks for: not everywhere, if a ledge or ice took him there"""
        beside = lambda cell, there: [cell + step for step in (1, -1, 10, -10) if cell + step in there]
        find = lambda tile: [cell for cell, there in enumerate(self.tiles) if there == tile]
        go, regions = lambda spot, tiles=self.tiles: self.reach(tiles, (spot,), items), []
        if self.trigger == "S":
            regions = [go(cell + 10) for cell in find(STATUE) if cell + 10 in seen]
        elif self.trigger == "P":
            for cell in find(PUSH_BLOCK):
                for step in (1, -1, 10, -10):
                    if cell - step in seen and self.tiles[cell + step] in WALK:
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
        beside = lambda tile: [cell for cell, there in enumerate(self.tiles) if there == tile and any(cell + step in seen for step in (1, -1, 10, -10))]
        if self.trigger == "P":
            return any(cell - step in seen and self.tiles[cell + step] in WALK for cell in beside(PUSH_BLOCK) for step in (1, -1, 10, -10))
        if self.trigger == "T":
            return len(beside(UNLIT)) >= 2
        if self.trigger == "S":
            return any(cell + 10 in seen for cell in beside(STATUE))
        return True

    @staticmethod
    def opens(tile, items):
        """Something that Link gets out of his way, or swims in"""
        return {POT: POWER_BRACELET, CRACKED_BLOCK: BOMB, CRYSTAL: PEGASUS_BOOTS, DEEP: FLIPPERS}.get(tile) in items

    def stands(self, tiles, cell, items):
        return tiles[cell] in WALK or tiles[cell] == DEEP and FLIPPERS in items or any(cell in openings(side, at) for side, at in self.exits.items())

    @staticmethod
    def falls(tile):
        return tile in GAPS or tile == DEEP

    def _reach(self, start, items):
        """The cells Link can stand on, from this exit"""
        return self.reach(self.tiles, openings(start, self.exits[start]), items)

    def reach(self, tiles, cells, items):
        """The same from these cells, with these tiles. (Sets of cells are numbers here, with a bit for each: BITS. That is a lot faster)"""
        if ICE in tiles or ICE_GEM in tiles:
            return self._slide(tuple(ICE if tile == ICE_GEM else tile for tile in tiles), cells, items)
        doors = {cell for side, at in self.exits.items() for cell in openings(side, at)}
        opened = {tile for tile in (POT, CRACKED_BLOCK, CRYSTAL, DEEP) if self.opens(tile, items)}
        stands = gaps = 0
        ledges = {}
        for cell, tile in enumerate(tiles):
            if cell in doors or tile in WALK or tile in opened:
                stands |= BITS[cell]
            if cell not in doors:
                if tile in GAPS or tile == DEEP:
                    gaps |= BITS[cell]
                elif tile in LEDGES:
                    dx, dy = LEDGES[tile]
                    ledges[dx + dy * 11] = ledges.get(dx + dy * 11, 0) | BITS[cell]
        far = 0 if FEATHER not in items else 3 if PEGASUS_BOOTS in items else 1
        pulls = self._pulls(tiles, doors, stands) if HOOKSHOT in items else ()
        seen, before = sum(BITS[cell] for cell in cells), 0
        while seen != before:
            before = seen
            seen |= (seen << 1 | seen >> 1 | seen << 11 | seen >> 11) & stands
            for step, there in ledges.items():
                seen |= _moved(_moved(seen, step) & there, step) & stands
            for step in (1, -1, 11, -11) if far else ():
                over = seen
                for _ in range(far):
                    over = _moved(over, step) & gaps
                    seen |= _moved(over, step) & stands
            for ray, there in pulls:
                if seen & ray:
                    seen |= there
        return {cell for cell in range(80) if seen & BITS[cell]}

    def _slide(self, tiles, cells, items):
        """As reach, in a room with ice: he only stops where something is in his way, or behind it"""
        land = [OUTSIDE if tile == ICE else tile for tile in tiles]
        doors = {cell for side, at in self.exits.items() for cell in openings(side, at)}
        seen, todo = set(), set(cells)
        while todo:
            seen |= self.reach(land, [cell for cell in todo if tiles[cell] != ICE], items) | todo
            todo = set()
            for cell in seen:
                for dx, dy in STEPS.values():
                    x, y, last = cell % 10 + dx, cell // 10 + dy, None
                    while 0 <= x < 10 and 0 <= y < 8 and tiles[x + y * 10] == ICE:
                        last, x, y = x + y * 10, x + dx, y + dy
                    there = x + y * 10 if 0 <= x < 10 and 0 <= y < 8 else None
                    if last is None:
                        if tiles[cell] == ICE and there is not None and (there in doors or self.stands(tiles, there, items) or self.opens(tiles[there], items)):
                            todo.add(there)
                    elif there is not None and (there in doors or self.stands(tiles, there, items)):
                        todo.add(there)
                    elif there is None or not self.falls(tiles[there]):
                        todo.add(last)
            todo -= seen
        return seen

    def passes(self, tiles, region, gem):
        """Where Link can end up if he slides over this square, from any of these"""
        tiles, ends = tuple(ICE if tile == ICE_GEM else tile for tile in tiles), set()
        for cell in region:
            for dx, dy in STEPS.values():
                x, y, way = cell % 10 + dx, cell // 10 + dy, []
                while 0 <= x < 10 and 0 <= y < 8 and tiles[x + y * 10] == ICE:
                    way.append(x + y * 10)
                    x, y = x + dx, y + dy
                if gem in way:
                    there = x + y * 10 if 0 <= x < 10 and 0 <= y < 8 else None
                    ends.add(there if there in region and tiles[there] != ICE else way[-1] if way[-1] in region else None)
        return sorted(ends - {None})

    @staticmethod
    def _pulls(tiles, doors, stands):
        """What the hookshot does: [(the cells he can shoot from, the one where that takes him)]"""
        stops = {*WALLS, OUTSIDE, STATUE, UNLIT, LIT, LEVER, STONE, SWITCH, SWITCHED, *HOOKED}
        blocked = [cell not in doors and tile in stops for cell, tile in enumerate(tiles)]
        found = []
        for cell, tile in enumerate(tiles):
            if not blocked[cell] or tile not in HOOKED:
                continue
            for dx, dy in STEPS.values():
                x, y, ray = cell % 10 + dx, cell // 10 + dy, []
                while 0 <= x < 10 and 0 <= y < 8 and not blocked[x + y * 10]:
                    ray.append(x + y * 10)
                    x, y = x + dx, y + dy
                if ray and 0 <= x < 10 and 0 <= y < 8 and stands & BITS[x + y * 10]:
                    ray.append(x + y * 10)  # (he can clear that one away, and stand there)
                if ray and stands & BITS[ray[0]]:
                    found.append((sum(BITS[there] for there in ray), BITS[ray[0]]))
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
        return self.trigger == "R" or any(tile in self.tiles for tile in (MARK, BUTTON, LEVER, *LATER))


HOOKED = {POT, BLOCK, PUSH_BLOCK, CRACKED_BLOCK, CRYSTAL, CHEST, *DICE}  # what the hookshot pulls Link to
ITEMS = (FEATHER, POWER_BRACELET, BOMB, HOOKSHOT, FLIPPERS, PEGASUS_BOOTS)
SETS = [frozenset(some) for size in range(len(ITEMS) + 1) for some in itertools.combinations(ITEMS, size)]  # (the small ones first)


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
