"""Rooms of our own, more than the game has numbers for (patches/ownrooms.py puts them into the ROM).

A plan's dungeons can have them (planworld.py):
"136+1" is the first copy of the game's room 136. "R1" is a room that somebody drew (roomdraw.py), "R1+1" the same room once more.
A big room is one for each of its screens, which stay together (BLOCKS): "R2.1", "R2.2"..., and "R2.1+1" once more.
For the rest of the code they are the rooms of one more place, doorrando.OWN, beside the nine dungeons. Their full numbers start at FIRST.
Each doorway leads to a room that is never there (GHOSTS), so it joins whatever is next to it or becomes a wall.

A copy has the walls and enemies of its room, open doorways, and nothing to find. A drawn room can shut its doors and have a chest."""
import contextlib
import functools
import re
import types

import doorrando
import roomdraw
from checkMetadata import CheckMetadata, checkMetadataTable
from doorrando import OWN
from locations.items import NEW_ITEMS
from logic.doorkinds import OPEN
from utils import ChoiceError

FIRST, DRAWN_FIRST = 0x401, 0x501
GHOSTS = 0x1000
SIDES = "NESW"
NAME = re.compile(r"([0-3][0-9A-F]{2})\+([1-9][0-9]?)")
DRAWN = re.compile(r"(R[1-9][0-9]?)(?:\.([1-9][0-9]?))?(?:\+([1-9][0-9]?))?")
# Rooms that can be copied: every exit reaches every other on foot, and nothing in them happens only once (tests/copies.py)
COPIES = (
    0x105, 0x107, 0x10C, 0x10E, 0x10F, 0x112, 0x113, 0x114, 0x115, 0x116, 0x11C, 0x11D, 0x120, 0x124, 0x12E, 0x130,
    0x131, 0x135, 0x137, 0x140, 0x141, 0x142, 0x143, 0x144, 0x148, 0x14E, 0x14F, 0x151, 0x155, 0x158, 0x160, 0x165,
    0x176, 0x183, 0x188, 0x18A, 0x18F, 0x197, 0x199, 0x19B, 0x19C, 0x1A0, 0x1B4, 0x1B6, 0x1B8, 0x1BB, 0x1BE, 0x1C7,
    0x1C9, 0x1CC, 0x1CD, 0x1CF, 0x1D0, 0x1D1, 0x1D3, 0x1D7, 0x201, 0x204, 0x20D, 0x20F, 0x21E, 0x21F, 0x221, 0x224,
    0x225, 0x229, 0x23E, 0x240, 0x244, 0x245, 0x246, 0x255, 0x256, 0x258,
)

# The setting customrooms: how many screens it adds for each dungeon, and how often the same room can come
MIX = {"rare": (1, 1), "common": (3, 1), "many": (8, 3)}
MOST_SAVED = 99  # (R1 to R99)

saved = []     # the texts of the player's rooms (roomdraw.py), for that setting: main.py --rooms
names = ()     # the ones of this seed, in the order of their numbers
drawings = {}  # {"R1": roomdraw.Drawing}


def isOwn(name):
    """Is this the name of a room of our own?"""
    return "+" in name or name.startswith("R")


def source(name):
    """The game's room that this one is a copy of, None: a drawn one"""
    found = NAME.fullmatch(name)
    return int(found[1], 16) if found else None


def drawingOf(name):
    return drawings.get(re.split(r"[.+]", name)[0])


def screenOf(name):
    """Which screen of its drawing it is, from 0"""
    found = DRAWN.fullmatch(name)
    return int(found[2] or 1) - 1 if found else 0


def wholeOf(name):
    """The name of the big room that it is a part of. (Its chest has that name: R2-Chest)"""
    return re.sub(r"\.[0-9]+", "", name)


def lookOf(name):
    """The dungeon with its walls and colors"""
    drawing = drawingOf(name)
    return drawing.look if drawing else doorrando.HOME[source(name)]


def _order(name):
    found = NAME.fullmatch(name)
    if found:
        return 0, int(found[1], 16), int(found[2])
    found = DRAWN.fullmatch(name)
    return 1, int(found[1][1:]), int(found[3] or 0), int(found[2] or 0)


def numberOf(name):
    """The room's full number, from its name in a plan (136, 136+1). None: this seed has no such room"""
    return _numbers.get(name) if isOwn(name) else int(name, 16)


def roomOf(name):
    """As numberOf, for a check's name as well (0x136, R1)"""
    if not isOwn(name):
        return int(name, 16)
    big = [other for other in names if wholeOf(other) == name and drawingOf(other)]
    return numberOf(next((other for other in big if drawingOf(other).parts()[screenOf(other)].chest is not None), name))


def nameOf(room):
    """... and back"""
    return _names.get(room) or "%03X" % room


def doorwayOf(room, other):
    """The place in DOORWAYS of a doorway, from its rooms' names in a plan. A room of our own has the side instead of the other room"""
    if not isOwn(room):
        return doorrando.WHERE.get((int(room, 16), int(other, 16))) if len(other) == 3 else None
    return doorrando.WHERE.get((numberOf(room), GHOSTS + (numberOf(room) - FIRST) * 4 + SIDES.index(other))) if room in _numbers and other in SIDES else None


def otherName(other):
    """... and the name of the other room"""
    return SIDES[other - GHOSTS & 3] if other >= GHOSTS else "%03X" % other


def drawingAt(room):
    """The drawing of a room by its full number, or None"""
    return drawingOf(_names[room]) if room in _names else None


def looksLike(room):
    """The game's room with the same looks (not for drawn ones)"""
    return source(_names[room]) if room in _names else room


def checkNames(wanted, drawn):
    """A ChoiceError if there can't be these rooms. drawn: {"R1": its text (roomdraw.py)}"""
    for name in wanted:
        found, own = NAME.fullmatch(name), DRAWN.fullmatch(name)
        if not (int(found[1], 16) in COPIES if found else own and own[1] in drawn):
            raise ChoiceError("The plan has no room %s" % name)
        if wanted.count(name) > 1:
            raise ChoiceError("The plan has the room %s twice" % name)
    cameras = 0
    for name in {re.split(r"[.+]", name)[0] for name in wanted if DRAWN.fullmatch(name)}:
        title = " ".join(word.capitalize() for word in (drawn[name].split("/") + [""] * 6)[5].split())
        try:
            drawing = roomdraw.Drawing(drawn[name])
            drawing.check()
        except roomdraw.Problem as e:
            raise ChoiceError("Your room %s: %s" % (title, e))
        there = {}
        for other in wanted:
            found = DRAWN.fullmatch(other)
            if found and found[1] == name:
                there.setdefault(found[3], []).append(found[2])
        every = sorted(str(n + 1) for n in range(len(drawing.screens))) if len(drawing.screens) > 1 else [None]
        if any(found != [None] if every == [None] else None in found or sorted(found) != every for found in there.values()):
            raise ChoiceError("Your room %s: all its screens have to be in the dungeon" % title)
        cameras += len(there) if drawing.camera else 0
    if cameras > MOST_CAMERAS:
        raise ChoiceError("At most %d big rooms can have the free camera" % MOST_CAMERAS)


MOST_CAMERAS = 128  # (more than there is space for on the dungeon maps, but for very small ones)
_numbers, _names = {}, {}


def readSaved(text):
    """A file with a room in each line"""
    return [line.strip() for line in text.splitlines() if line.strip()]


def works(code):
    try:
        roomdraw.Drawing(code).check()
        return True
    except (roomdraw.Problem, ValueError):
        return False


@functools.lru_cache(None)
def _lacks(code, off):
    return roomdraw.read(code).lacks(off)


def lacking(codes, settings):
    """Which of these rooms need an item that the settings leave out (locations/items.py NEW_ITEMS): [what to tell the player]"""
    from utils import _NAMES
    off = frozenset(item for item, key in NEW_ITEMS.items() if not getattr(settings, key))
    found = []
    for code in dict.fromkeys(codes) if off else ():
        ways = _lacks(code, off) if works(code) else ()
        if ways:
            what = " or ".join(" and ".join("the " + _NAMES[item] for item in sorted(way)) for way in ways)
            found.append("Your room %s needs %s. Turn %s on, or leave the room out" % (roomdraw.read(code).name.title(), what, "one of them" if len(ways) > 1 else "that item" if len(ways[0]) == 1 else "them"))
    return found


def mix(rnd, settings, dungeons):
    """Some of the saved rooms, for so many dungeons: the names and drawings that use() takes"""
    amount = settings.customrooms
    if amount == "random":
        amount = rnd.choice(list(MIX))
    screens, most = MIX[amount]
    codes = [code for code in dict.fromkeys(saved) if works(code)]
    if not codes:
        raise ChoiceError("Custom rooms: " + ("none of the rooms works yet" if saved else "there are no rooms"))
    lacks = lacking(codes, settings)
    if lacks:
        raise ChoiceError(lacks[0])
    drawn = {"R%d" % (n + 1): code for n, code in enumerate(rnd.sample(codes, min(len(codes), MOST_SAVED)))}
    left, wanted, cameras, picks = screens * dungeons, [], 0, []
    for again in range(most):  # (each once before one comes again)
        picks += [(name, again) for name in rnd.sample(sorted(drawn), len(drawn))]
    for name, again in picks:
        drawing = roomdraw.read(drawn[name])
        size = len(drawing.screens)
        if size > left and wanted or drawing.camera and cameras == MOST_CAMERAS:
            continue
        left -= size
        cameras += drawing.camera
        wanted += ["%s%s%s" % (name, ".%d" % (n + 1) if size > 1 else "", "+%d" % again if again else "") for n in range(size)]
    return wanted, drawn


def key():
    """What these rooms are, to remember what was made with them"""
    return names, tuple((name, drawing.code) for name, drawing in drawings.items())


def use(wanted, drawn={}):
    """These are the seed's rooms from here on, by name. drawn: {"R1": its text}, for those of them that need it"""
    global names, drawings
    wanted = tuple(sorted(wanted, key=_order))
    drawn = {name: drawn[name] for name in dict.fromkeys(re.split(r"[.+]", name)[0] for name in wanted if DRAWN.fullmatch(name))}
    if (wanted, tuple(drawn.items())) == key():
        return
    for name in names:
        checkMetadataTable.pop(wholeOf(name) + "-Chest", None)
    tables = (doorrando.DUNGEONS, doorrando.DOORWAYS, doorrando.ONLY_CROSSED, doorrando.KILL_ROOMS, doorrando.ORIGINAL_KILL_ROOMS, doorrando.OTHER_LOCKS,
              doorrando.MAX_LOCKS, doorrando.MOVES, doorrando.WALLS, doorrando.ORIGINAL_LOCKS)
    for table in tables:
        table.pop(OWN, None)
    for table in (doorrando.HOME, doorrando.WHERE):
        for entry in [entry for entry, value in table.items() if value == OWN or isinstance(value, tuple) and value[0] == OWN]:
            del table[entry]
    names, drawings = wanted, {name: roomdraw.Drawing(text) for name, text in drawn.items()}
    # Copies, then from DRAWN_FIRST on the drawn ones: the game sees by the number that these have tiles of their own (patches/roomrules.py)
    copies, others = [name for name in names if source(name)], [name for name in names if not source(name)]
    if max(len(copies) // 2 if not others else len(copies), len(others)) > 0xFF:
        raise ChoiceError("A seed can have 255 copied rooms and 255 screens that you drew")
    _numbers.clear()
    _names.clear()
    _numbers.update(zip(copies, [*range(FIRST, FIRST + 0xFF), *range(DRAWN_FIRST, DRAWN_FIRST + 0xFF)]))
    _numbers.update(zip(others, range(DRAWN_FIRST, DRAWN_FIRST + 0xFF)))
    _names.update((number, name) for name, number in _numbers.items())
    doorrando.OWN_SHUT, doorrando.OWN_ONLY_IN = set(), set()
    if not names:
        return
    module = _module()
    for name in names:
        if hasChest(name):
            checkMetadataTable[wholeOf(name) + "-Chest"] = CheckMetadata("%s Chest" % _title(name), "Your rooms")
    for table, value in zip(tables, (module, module.DOORWAYS, 0, [], [], 0, 0, module.MOVES, [], 0)):
        table[OWN] = value
    doorrando.HOME.update((room, OWN) for room in _names)
    doorrando.HOME.update((room, OWN) for doorway in module.DOORWAYS for room in doorway[:2])
    doorrando.WHERE.update((doorway[:2], (OWN, n)) for n, doorway in enumerate(module.DOORWAYS))


def copied():
    """How many copies there are, if there are drawn rooms, too (else 255)"""
    found = sum(source(name) is not None for name in names)
    return found if found < len(names) else 0xFF


@contextlib.contextmanager
def using(wanted, drawn={}):
    """These, for a while"""
    before, before_drawn = names, {name: drawing.code for name, drawing in drawings.items()}
    use(wanted, drawn)
    try:
        yield
    finally:
        use(before, before_drawn)


def _title(name):
    """A drawn room's name for people"""
    title = " ".join(word.capitalize() for word in drawingOf(name).name.split())
    return title + (" " + str(int(name.split("+")[1]) + 1) if "+" in name else "")


def hasChest(name):
    drawing = drawingOf(name)
    return bool(drawing) and drawing.chest is not None and drawing.screen[drawing.chest] == screenOf(name)


def chests():
    """The drawn rooms with a chest"""
    return [room for room, name in _names.items() if hasChest(name)]


def placeOf(room):
    """Where on a dungeon's map a room is from its first screen"""
    drawing = drawingOf(_names[room])
    if not drawing:
        return 0, 0
    screens, n = drawing.screens, screenOf(_names[room])
    return screens[n][0] - screens[0][0], screens[n][1] - screens[0][1]


def screensOf(name):
    """The numbers of all screens of this room, in their order"""
    return [_numbers[other] for other in names if wholeOf(other) == wholeOf(name) and bool(drawingOf(other)) == bool(drawingOf(name))]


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


def needed(r):
    """The items that are enough for everything in the drawn rooms (Dungeon chain only has what its rooms take)"""
    from locations.items import BOMB, BOW, MAGIC_POWDER, SHIELD, SWORD
    found = {}
    for drawing in drawings.values():
        for start in drawing.exits:
            for end in (*drawing.exits, "chest", "solve"):
                sets = drawing.takes(start, end)
                if sets:
                    found.update(dict.fromkeys(item for item in (*roomdraw.ITEMS, BOW) if item in sets[0]))
                task = roomdraw.requirement(sets, r, drawing) if sets else roomdraw.solving(drawing, r) if end == "solve" and drawing.trigger else None
                if sets and end == "solve":
                    task = roomdraw.solving(drawing, r)
                for item in (SWORD, BOMB, BOW, MAGIC_POWDER, SHIELD):
                    if task is None or (task in found if isinstance(task, str) else task.test(dict.fromkeys(found, 1))):
                        break
                    found[item] = True
    return list(found)


def _module():
    """As logic/doors1.py..., for these rooms"""
    module = types.SimpleNamespace(DOORWAYS=[], MOVES=[], WALLS=[], KILL_ROOMS=[], ORIGINAL_KILL_ROOMS=[], FLOOR={}, NO_BOMB_WALL=[], OTHER_LOCKS=0, MAX_LOCKS=0,
                                   BLOCKS=[], TOGETHER=[], LOCK_ROOMS=[], STAIRS=[], SWITCHES=[], TO_ENTRANCE=(), ENTRANCE=None, BOSS=None, cut=_cut)
    for room, name in _names.items():
        drawing = drawingOf(name)
        part = drawing.parts()[screenOf(name)] if drawing else None
        if drawing and drawing.shuts:
            doorrando.OWN_SHUT.add(room)
        if part and part.n == 0 and len(drawing.screens) > 1:
            module.BLOCKS.append(tuple(screensOf(name)))
        exits = [(side, part.exits[side], None, []) for side in SIDES if side in part.exits] if drawing else doorwaysOf(source(name))
        for side, at, where, floor in exits:
            ghost = GHOSTS + (room - FIRST) * 4 + SIDES.index(side)
            doorway = (room, ghost) if side in "ES" else (ghost, room)
            if drawing and side in part.only_in:
                doorrando.OWN_ONLY_IN.add((room, ghost))
            module.DOORWAYS.append((*doorway, "h" if side in "EW" else "v", at, at, OPEN))
            module.MOVES.append(doorway)
            if floor:
                module.FLOOR[doorway] = tuple((room, *tile) for tile in floor)
            if (room, ghost) in doorrando.OWN_ONLY_IN or drawing and not drawing.isWide((str(part.n) if part.n else "") + side) or where and \
                    doorrando.DOORWAYS[where[0]][where[1]][:2] in getattr(doorrando.DUNGEONS[where[0]], "NO_BOMB_WALL", ()):
                module.NO_BOMB_WALL.append(doorway)
    return module


def _cut(c, options, r):
    """Their logic: a place for each, with ways out on all sides. A drawn room has more (_cutDrawn)"""
    from logic.location import Location
    for name in names:
        if drawingOf(name) and screenOf(name) == 0:
            _cutDrawn(c, r, screensOf(name), wholeOf(name), drawingOf(name))
    for a, b in doorrando.MOVES[OWN]:
        if drawingAt(a) or drawingAt(b):
            continue
        room, ghost = (a, b) if a in _names else (b, a)
        name = "Room " + _names[room]
        if name not in c.places:
            c.places[name] = Location(name, dungeon=OWN)
        c.exit(room, ghost, name)


def _cutDrawn(c, r, rooms, name, drawing):
    """Its places: the room (with all its screens), for each exit one where Link comes in and one where he goes out, and the chest"""
    from locations.chest import DrawnChest
    from logic.doors import need
    from logic.location import Location
    title = "Room " + name
    whole = c.places[title] = Location(title, dungeon=OWN)
    for room in rooms:
        c.room(room, whole)
    come, go = {}, {}
    at = {side: rooms[int(side[:-1] or 0)] for side in drawing.exits}  # {exit: the screen it is on}
    ghosts = {side: GHOSTS + (at[side] - FIRST) * 4 + SIDES.index(side[-1]) for side in drawing.exits}
    for side in drawing.exits:
        for places, where in ((come, "in"), (go, "out")):
            places[side] = c.places["%s %s %s" % (title, side, where)] = Location("%s %s %s" % (title, side, where), dungeon=OWN)
        come[side].connect(whole, back=False)
    chest = Location(dungeon=OWN).add(DrawnChest(rooms[drawing.screen[drawing.chest]], name)) if drawing.chest is not None else None
    if chest:
        c.places[name + "-Chest"] = chest
    ways_out = set()  # (an exit can be one that nobody gets to from inside)
    for start in drawing.exits:
        # (once he did what the room asks for)
        done = need(roomdraw.requirement(drawing.takes(start, "solve"), r), roomdraw.solving(drawing, r)) if drawing.trigger and not drawing.rules else None
        for end in drawing.exits:
            way = roomdraw.requirement(drawing.takes(start, end), r, drawing)
            if end not in drawing.only_in and way is not False:
                ways_out.add(end)
                come[start].connect(go[end], need(way, done if drawing.shuts and c.isOpen(at[end], ghosts[end]) else None), back=False)
        if chest:
            way = roomdraw.requirement(drawing.takes(start, "chest"), r, drawing)
            if way is not False:
                come[start].connect(chest, need(way, done if drawing.appears else None), back=False)
    for side in drawing.exits:
        c.exit(at[side], ghosts[side], come[side], go[side] if side in ways_out else None)


class Rooms:
    """Stands beside the dungeons' own logic (logic/dungeon1.py...) for logic/crossed.py join"""
    def __init__(self, options, world_setup, r):
        from logic.doors import cutDungeon
        from logic.location import Location
        self.entrance = Location(dungeon=OWN)  # (it has none: this one is on its own)
        cutDungeon(self, OWN, options, world_setup, r)
