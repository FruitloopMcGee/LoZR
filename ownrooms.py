"""Rooms of our own, more than the game has numbers for (patches/ownrooms.py puts them into the ROM).

So far they are copies of the game's rooms: "136+1" is the first copy of room 136. A plan's dungeons can have them (planworld.py).
For the rest of the code they are the rooms of one more place, doorrando.OWN, beside the nine dungeons. Their full numbers start at FIRST.
Each doorway leads to a room that is never there (GHOSTS), so it joins whatever is next to it or becomes a wall.

A copy has the walls and enemies of its room, open doorways, and nothing to find."""
import contextlib
import re
import types

import doorrando
from doorrando import OWN
from logic.doorkinds import OPEN

FIRST, LAST = 0x401, 0x5FF
GHOSTS = 0x1000
SIDES = "NESW"
NAME = re.compile(r"([0-3][0-9A-F]{2})\+([1-9][0-9]?)")
# Rooms that can be copied: every exit reaches every other on foot, and nothing in them happens only once (tests/copies.py)
COPIES = (
    0x105, 0x107, 0x10C, 0x10E, 0x10F, 0x112, 0x113, 0x114, 0x115, 0x116, 0x11C, 0x11D, 0x120, 0x124, 0x12E, 0x130,
    0x131, 0x135, 0x137, 0x140, 0x141, 0x142, 0x143, 0x144, 0x148, 0x14E, 0x14F, 0x151, 0x155, 0x158, 0x160, 0x165,
    0x176, 0x183, 0x188, 0x18A, 0x18F, 0x197, 0x199, 0x19B, 0x19C, 0x1A0, 0x1B4, 0x1B6, 0x1B8, 0x1BB, 0x1BE, 0x1C7,
    0x1C9, 0x1CC, 0x1CD, 0x1CF, 0x1D0, 0x1D1, 0x1D3, 0x1D7, 0x201, 0x204, 0x20D, 0x20F, 0x21E, 0x21F, 0x221, 0x224,
    0x225, 0x229, 0x23E, 0x240, 0x244, 0x245, 0x246, 0x255, 0x256, 0x258,
)

names = ()  # the ones of this seed, in the order of their numbers


def source(name):
    """The game's room that this one is a copy of"""
    return int(NAME.fullmatch(name)[1], 16)


def numberOf(name):
    """The room's full number, from its name in a plan (136, 136+1). None: this seed has no such room"""
    if "+" not in name:
        return int(name, 16)
    return _numbers.get(name)


def nameOf(room):
    """... and back"""
    return _names.get(room) or "%03X" % room


def doorwayOf(room, other):
    """The place in DOORWAYS of a doorway, from its rooms' names in a plan. A room of our own has the side instead of the other room"""
    if "+" not in room:
        return doorrando.WHERE.get((int(room, 16), int(other, 16))) if len(other) == 3 else None
    return doorrando.WHERE.get((numberOf(room), GHOSTS + (numberOf(room) - FIRST) * 4 + SIDES.index(other))) if room in _numbers and other in SIDES else None


def otherName(other):
    """... and the name of the other room"""
    return SIDES[other - GHOSTS & 3] if other >= GHOSTS else "%03X" % other


def looksLike(room):
    """The game's room with the same looks"""
    return source(_names[room]) if room in _names else room


def problem(name):
    """Why there can't be such a room, or None"""
    found = NAME.fullmatch(name)
    return None if found and int(found[1], 16) in COPIES else "The plan has no room %s" % name


_numbers, _names = {}, {}


def use(wanted):
    """These are the seed's rooms from here on, by name"""
    global names
    wanted = tuple(sorted(wanted, key=lambda name: (source(name), int(NAME.fullmatch(name)[2]))))
    if wanted == names:
        return
    tables = (doorrando.DUNGEONS, doorrando.DOORWAYS, doorrando.ONLY_CROSSED, doorrando.KILL_ROOMS, doorrando.ORIGINAL_KILL_ROOMS, doorrando.OTHER_LOCKS,
              doorrando.MAX_LOCKS, doorrando.MOVES, doorrando.WALLS, doorrando.ORIGINAL_LOCKS)
    for table in tables:
        table.pop(OWN, None)
    for table in (doorrando.HOME, doorrando.WHERE):
        for key in [key for key, value in table.items() if value == OWN or isinstance(value, tuple) and value[0] == OWN]:
            del table[key]
    names = wanted
    numbers = [room for room in range(FIRST, LAST + 1) if room & 0xFF]
    assert len(names) <= len(numbers), "too many rooms"
    _numbers.clear()
    _names.clear()
    _numbers.update(zip(names, numbers))
    _names.update(zip(numbers, names))
    if not names:
        return
    module = _module()
    for table, value in zip(tables, (module, module.DOORWAYS, 0, [], [], 0, 0, module.MOVES, [], 0)):
        table[OWN] = value
    doorrando.HOME.update((room, OWN) for doorway in module.DOORWAYS for room in doorway[:2])
    doorrando.WHERE.update((doorway[:2], (OWN, n)) for n, doorway in enumerate(module.DOORWAYS))


@contextlib.contextmanager
def using(wanted):
    """These, for a while"""
    before = names
    use(wanted)
    try:
        yield
    finally:
        use(before)


def doorwaysOf(room):
    """The doorways of a room of the game: [(side, its place there, the doorway: (dungeon, number), its floor (FLOOR))]"""
    found = []
    home = doorrando.HOME.get(room)
    if home is None:  # (only stairs lead there)
        return found
    module = doorrando.DUNGEONS[home]
    for n, (a, b, way, at_a, at_b, _) in enumerate(module.DOORWAYS):
        if room in (a, b) and (a, b) in module.MOVES:
            side = ("E" if way == "h" else "S") if room == a else "W" if way == "h" else "N"
            found.append((side, at_a if room == a else at_b, (home, n), [tile for r, *tile in getattr(module, "FLOOR", {}).get((a, b), ()) if r == room]))
    return sorted(found, key=lambda doorway: SIDES.index(doorway[0]))


def _module():
    """As logic/doors1.py..., for these rooms"""
    module = types.SimpleNamespace(DOORWAYS=[], MOVES=[], WALLS=[], KILL_ROOMS=[], ORIGINAL_KILL_ROOMS=[], FLOOR={}, NO_BOMB_WALL=[], OTHER_LOCKS=0, MAX_LOCKS=0,
                                   BLOCKS=[], TOGETHER=[], LOCK_ROOMS=[], STAIRS=[], SWITCHES=[], TO_ENTRANCE=(), ENTRANCE=None, BOSS=None, cut=_cut)
    for room, name in _names.items():
        for side, at, (home, n), floor in doorwaysOf(source(name)):
            ghost = GHOSTS + (room - FIRST) * 4 + SIDES.index(side)
            doorway = (room, ghost) if side in "ES" else (ghost, room)
            module.DOORWAYS.append((*doorway, "h" if side in "EW" else "v", at, at, OPEN))
            module.MOVES.append(doorway)
            if floor:
                module.FLOOR[doorway] = tuple((room, *tile) for tile in floor)
            if doorrando.DOORWAYS[home][n][:2] in getattr(doorrando.DUNGEONS[home], "NO_BOMB_WALL", ()):
                module.NO_BOMB_WALL.append(doorway)
    return module


def _cut(c, options, r):
    """Their logic: a place for each, with ways out on all sides"""
    from logic.location import Location
    for a, b in doorrando.MOVES[OWN]:
        room, ghost = (a, b) if a in _names else (b, a)
        name = "Room " + _names[room]
        if name not in c.places:
            c.places[name] = Location(name, dungeon=OWN)
        c.exit(room, ghost, name)


class Rooms:
    """Stands beside the dungeons' own logic (logic/dungeon1.py...) for logic/crossed.py join"""
    def __init__(self, options, world_setup, r):
        from logic.doors import cutDungeon
        from logic.location import Location
        self.entrance = Location("Room " + names[0], dungeon=OWN)  # (it has none: the first room)
        cutDungeon(self, OWN, options, world_setup, r)
