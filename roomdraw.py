"""Rooms that somebody drew in the plando maker's room builder (www/js/plandoroom.js). ownrooms.py puts them into a seed.

As text, in a plan and to share: LOOK/EVENT/EXITS/TILES/ENEMIES/NAME
    4/KD/N4,E3!/2521.../19.23,1E.45/KEESE CAVE
LOOK    the dungeon with its walls and colors, 1-8
EVENT   what Link has to do (TRIGGERS), then D: the doors shut until he did, C: the chest appears once he did. -: nothing
EXITS   a side, where the opening starts, and !: only a way in
TILES   the 80 objects, 2 digits each: rows of 10. The outer ones are walls. Exits are not in there
ENEMIES a number of the game's (ENEMIES) and its cell, 0-79

The tiles are the game's own numbers. This module knows what Link needs to get from one place of the room to another."""
import itertools
import re
import types

import entityData
from locations.items import BOMB, BOW, FEATHER, FLIPPERS, HOOKSHOT, PEGASUS_BOOTS, POWER_BRACELET

FLOOR, FLOOR_2, CRUMBLES = 0x0D, 0x0F, 0xDF
OUTSIDE, WALLS = 0x03, tuple(range(0x21, 0x2D))
LEDGES = {0x21: (0, 1), 0x22: (0, -1), 0x23: (1, 0), 0x24: (-1, 0)}  # a wall that Link jumps off from behind, this way
PITS, DEEP, SHALLOW, LAVA, SPIKES = (0x01, 0xAE, 0xAF, 0xB0), 0x0E, 0x1B, 0x06, 0xD4
CONVEYORS = (0xCF, 0xD0, 0xD1, 0xD2)                                 # down, up, right, left
POT, BLOCK, PUSH_BLOCK, CRACKED_BLOCK, CRYSTAL = 0x20, 0xA6, 0xA7, 0xA9, 0x4F
STATUE, UNLIT, LIT, CHEST, HIDDEN_CHEST = 0xC0, 0xAB, 0xAC, 0xA0, 0xA1
WALK = {FLOOR, FLOOR_2, CRUMBLES, SHALLOW, *CONVEYORS}
GAPS = {*PITS, LAVA, SPIKES}      # (spikes can be walked on, but not for free)
TILES = {OUTSIDE, *WALLS, *WALK, *GAPS, DEEP, POT, BLOCK, PUSH_BLOCK, CRACKED_BLOCK, CRYSTAL, STATUE, UNLIT, LIT, CHEST}
# Some tiles share a place in the video memory: a room can have those of one group. {group: its animated tiles}
ANIMATED = {"water": 0x0C, "lava": 0x06, "conveyor belts": 0x07, "spikes": 0x04}
GROUPS = {DEEP: "water", SHALLOW: "water", LAVA: "lava", SPIKES: "spikes", **dict.fromkeys(CONVEYORS, "conveyor belts")}
LOOKS = {"water": (4, 5, 6), "lava": (8,)}  # only these dungeons have the colors for them
CRYSTAL_TILESET = 0x09

SIDES = "NESW"
STEPS = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
MOST_ENEMIES = 8  # (the game remembers no more of them as beaten)
TRIGGERS = {"K": 0x01, "P": 0x02, "T": 0x05, "S": 0x0F}  # all enemies beaten, a block pushed, two torches lit, an arrow into a statue's eye
DOORS_OPEN, CHEST_APPEARS = 0x20, 0x60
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
}


class Problem(ValueError):
    """The room does not work. cells: where"""
    def __init__(self, text, cells=()):
        super().__init__(text)
        self.cells = list(cells)


def openings(side, at):
    """The two cells of an exit"""
    return {"N": (at, at + 1), "S": (70 + at, 71 + at), "W": (at * 10, at * 10 + 10), "E": (at * 10 + 9, at * 10 + 19)}[side]


class Drawing:
    def __init__(self, code):
        self.code = code
        parts = code.split("/")
        if len(parts) != 6 or not re.fullmatch(r"[1-8]", parts[0]) or not re.fullmatch(r"-|[%s](D|C|DC)" % "".join(TRIGGERS), parts[1]) or \
                not re.fullmatch(r"([NESW][1-7]!?(,[NESW][1-7]!?)*)?", parts[2]) or not re.fullmatch(r"[0-9A-F]{160}", parts[3]) or \
                not re.fullmatch(r"([0-9A-F]{2}\.[0-9]{1,2}(,[0-9A-F]{2}\.[0-9]{1,2})*)?", parts[4]) or not NAME.fullmatch(parts[5]):
            raise Problem("This is not a room")
        self.look, self.name = int(parts[0]), parts[5].strip()
        self.trigger = parts[1][0] if parts[1] != "-" else None
        self.shuts, self.appears = "D" in parts[1][1:], "C" in parts[1][1:]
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
        self.__ways = {}

    # ---- Does it work?

    def check(self):
        """Raises Problem if not"""
        if any(tile not in TILES for tile in self.tiles) or any(self.tiles[n] not in WALLS and self.tiles[n] != OUTSIDE for n in range(80) if n < 10 or n >= 70 or n % 10 in (0, 9)):
            raise Problem("This is not a room")
        if not self.exits:
            raise Problem("It needs an exit")
        for side, at in self.exits.items():
            if at > (7 if side in "NS" else 5):
                raise Problem("This is not a room")
            dx, dy = STEPS[side]
            cells = [cell - dx - dy * 10 for cell in openings(side, at)]
            if not any(self.tiles[cell] in WALK for cell in cells) or any(self.tiles[cell] in WALLS or self.tiles[cell] == OUTSIDE for cell in cells):
                raise Problem("Something is in the way behind an exit", cells)
        if all(side in self.only_in for side in self.exits):
            raise Problem("Link needs a way out")
        groups = {}
        for cell, tile in enumerate(self.tiles):
            if tile in GROUPS:
                groups.setdefault(GROUPS[tile], []).append(cell)
        if len(groups) > 1:
            raise Problem("A room can't have both %s and %s" % tuple(list(groups)[:2]), list(groups.values())[1])
        for group, cells in groups.items():
            if self.look not in LOOKS.get(group, (self.look,)):
                raise Problem("There is no %s with this look" % group, cells)
        if "water" in groups and LIT in self.tiles:
            raise Problem("A room with water can't have lit torches", [cell for cell, tile in enumerate(self.tiles) if tile == LIT])
        if self.tiles.count(CHEST) > 1:
            raise Problem("A room can have one chest", [cell for cell, tile in enumerate(self.tiles) if tile == CHEST])
        if self.appears and self.chest is None:
            raise Problem("There is no chest that could appear")
        self._checkEnemies()
        self._checkTrigger()
        for side in self.exits:
            ways = [other for other in self.exits if other != side and other not in self.only_in and self.takes(side, other)]
            if side in self.only_in and not ways:
                raise Problem("Who comes in there can't get out any more", openings(side, self.exits[side]))
        if len(self.exits) > 1 and not any(self.takes(one, other) for one in self.exits for other in self.exits if one != other and other not in self.only_in):
            raise Problem("There is no way from one exit to another")
        if self.chest is not None and not any(self.takes(side, "chest") for side in self.exits):
            raise Problem("Nobody can get to the chest. Link opens it from below", [self.chest])

    def _checkEnemies(self):
        if len(self.enemies) > MOST_ENEMIES:
            raise Problem("A room can have %d enemies" % MOST_ENEMIES)
        if len({cell for _, cell in self.enemies}) < len(self.enemies):
            raise Problem("Two enemies are in one place")
        for enemy, cell in self.enemies:
            if enemy not in ENEMIES or cell >= 80:
                raise Problem("This is not a room")
            if self.tiles[cell] in WALLS or self.tiles[cell] in (OUTSIDE, CHEST):
                raise Problem("An enemy is in a wall", [cell])
        sheets(self.enemies)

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

    def _flood(self, start):
        found = {}
        for items in SETS:
            seen = self._reach(start, items)
            for end, there in (*((side, set(openings(side, at)) & seen) for side, at in self.exits.items()), ("chest", self.chest is not None and self.chest + 10 in seen),
                               ("solve", self.trigger and self._solves(seen))):
                if there and not any(less <= items for less in found.get(end, ())):
                    found.setdefault(end, []).append(items)
        return found

    def _solves(self, seen):
        beside = lambda tile: [cell for cell, there in enumerate(self.tiles) if there == tile and any(cell + step in seen for step in (1, -1, 10, -10))]
        if self.trigger == "P":
            return any(cell - step in seen and self.tiles[cell + step] in WALK for cell in beside(PUSH_BLOCK) for step in (1, -1, 10, -10))
        if self.trigger == "T":
            return len(beside(UNLIT)) >= 2
        if self.trigger == "S":
            return any(cell + 10 in seen for cell in beside(STATUE))
        return True

    def _reach(self, start, items):
        """The cells Link can stand on, from this exit"""
        doors = {cell for side, at in self.exits.items() for cell in openings(side, at)}
        tiles = [FLOOR if cell in doors else tile for cell, tile in enumerate(self.tiles)]
        opened = {POT: POWER_BRACELET, CRACKED_BLOCK: BOMB, CRYSTAL: PEGASUS_BOOTS, DEEP: FLIPPERS}
        stands = [tile in WALK or opened.get(tile) in items for tile in tiles]
        far = 0 if FEATHER not in items else 3 if PEGASUS_BOOTS in items else 1
        seen = set(openings(start, self.exits[start]))
        todo = list(seen)
        while todo:
            cell = todo.pop()
            x, y = cell % 10, cell // 10
            for dx, dy in STEPS.values():
                ray = [(x + dx * n, y + dy * n) for n in range(1, 10)]
                ray = [cx + cy * 10 for cx, cy in ray if 0 <= cx < 10 and 0 <= cy < 8]
                ends = []
                if ray and stands[ray[0]]:
                    ends.append(ray[0])
                if len(ray) > 1 and LEDGES.get(tiles[ray[0]]) == (dx, dy) and stands[ray[1]]:
                    ends.append(ray[1])
                over = 0
                while over < len(ray) and (tiles[ray[over]] in GAPS or tiles[ray[over]] == DEEP):
                    over += 1
                if 0 < over <= far and over < len(ray) and stands[ray[over]]:
                    ends.append(ray[over])
                if HOOKSHOT in items:
                    hit = next((n for n, there in enumerate(ray) if tiles[there] in HOOKED or tiles[there] in WALLS or tiles[there] in (OUTSIDE, STATUE, UNLIT, LIT)), None)
                    if hit and tiles[ray[hit]] in HOOKED and stands[ray[hit - 1]]:
                        ends.append(ray[hit - 1])
                for there in ends:
                    if there not in seen:
                        seen.add(there)
                        todo.append(there)
        return seen

    def event(self):
        """The game's number for it (14:4000)"""
        return TRIGGERS[self.trigger] | (CHEST_APPEARS if self.appears else DOORS_OPEN if self.shuts else 0) if self.trigger else 0

    def animation(self):
        group = next((GROUPS[tile] for tile in self.tiles if tile in GROUPS), None)
        return ANIMATED.get(group, 0x04)

    def tileset(self):
        return CRYSTAL_TILESET if CRYSTAL in self.tiles else 0x00


HOOKED = {POT, BLOCK, PUSH_BLOCK, CRACKED_BLOCK, CRYSTAL, CHEST}  # what the hookshot pulls Link to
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


def requirement(sets, r):
    """What takes() says, for the logic"""
    from logic.requirements import AND, OR
    if sets is None:
        return False
    if frozenset() in sets:
        return None
    names = {POWER_BRACELET: r.pot}
    ways = [AND(*(names.get(item, item) for item in ITEMS if item in some)) if len(some) > 1 else names.get(next(iter(some)), next(iter(some))) for some in sets]
    return OR(*ways) if len(ways) > 1 else ways[0]


def solving(drawing, r):
    """What doing it takes, once he is there"""
    from logic.requirements import AND
    if drawing.trigger == "K":
        needs = [r.enemy_requirements[ENEMIES[enemy][1]] for enemy in dict.fromkeys(enemy for enemy, _ in drawing.enemies) if ENEMIES[enemy][1]]
        return AND(*needs) if len(needs) > 1 else needs[0]
    return {"T": r.fire, "S": BOW}.get(drawing.trigger)
