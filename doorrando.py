"""Door rando: which doorways are locked, bombable or open is random, and which rooms shut until their enemies are beaten.
Crossed doors: doorways also lead to other rooms (crossed.py).

WorldSetup.doors holds the picks (Doors). logic/doors*.py has each dungeon's doorways and logic.
patches/doors.py writes it to the ROM and reads it back."""

import crossed
import fights
import logic.doors0, logic.doors1, logic.doors2, logic.doors3, logic.doors4, logic.doors5, logic.doors6, logic.doors7, logic.doors8
from locations.items import KEYRING_SIZE
from locations.pot import DUNGEON_NAMES
from logic.doorkinds import OPEN, KEY, BOMBABLE, KINDS, NIGHTMARE
from utils import ChoiceError, Error

# What each logic/doors*.py lists:
# DOORWAYS: [(room, room right of or below it, "h" or "v", start of the doorway in the first room, in the second, kind in the game)].
#   Doorways are 2 tiles wide. The ROM stores a kind for each, in this order
# KILL_ROOMS: rooms that can shut. ORIGINAL_KILL_ROOMS: those that do in the game
# OTHER_OPENINGS: doorways with a second opening on the same side, which stays
# FLOOR: {doorway: ((room, x, y, tile), ...)}: floor to put in front of a changed door
# OTHER_LOCKS: how many key blocks there are. MAX_LOCKS: the most locks, with those
# cut(c, options, r): the logic (logic/doors.py)
#
# For Crossed doors:
# ONLY_CROSSED: the last so many DOORWAYS only exist with Crossed doors
# MOVES: doorways that lead elsewhere. WALLS: doorways that become walls. NO_BOMB_WALL: never bombable
# LAYOUT: the game's 8x8 map (low bytes of the rooms). BLOCKS: rooms that stay together on it
# ENTRANCE, BOSS: their rooms. STAYS: other rooms that never leave. TOGETHER: rooms that share a dungeon
# LOCK_ROOMS: rooms with the key blocks of OTHER_LOCKS
# STAIRS: [((left, right side-view room) or None, end, end)], an end is (room, DOWN or UP, place in the logic)
# TO_ENTRANCE: places with a way back to the entrance (portal, vacuum)
# CUTS: objects that close the other ways between rooms. MOVED_ENTITIES: enemies to move (patches/doors.py)
# SPOTS: {room: [(x, y, place in the logic)]} for new stairs. STAIRS_AT: {room: (x, y)} of the game's stairs
# SHADOWS: {room: the room that replaces it later}. EVENTS: {room: its new event (14:4000)}. PITS: rooms whose pits lead nowhere now
DUNGEONS = {n: module for n, module in enumerate((logic.doors0, logic.doors1, logic.doors2, logic.doors3, logic.doors4, logic.doors5, logic.doors6, logic.doors7, logic.doors8))
            if module.DOORWAYS}
DOORWAYS = {n: module.DOORWAYS for n, module in DUNGEONS.items()}
ONLY_CROSSED = {n: getattr(module, "ONLY_CROSSED", 0) for n, module in DUNGEONS.items()}
KILL_ROOMS = {n: module.KILL_ROOMS for n, module in DUNGEONS.items()}
ORIGINAL_KILL_ROOMS = {n: module.ORIGINAL_KILL_ROOMS for n, module in DUNGEONS.items()}
OTHER_LOCKS = {n: module.OTHER_LOCKS for n, module in DUNGEONS.items()}
MAX_LOCKS = {n: module.MAX_LOCKS for n, module in DUNGEONS.items()}
MOVES = {n: module.MOVES for n, module in DUNGEONS.items() if hasattr(module, "MOVES")}
WALLS = {n: module.WALLS for n, module in DUNGEONS.items() if hasattr(module, "MOVES")}
OWN = 9           # rooms of our own (ownrooms.py): they come from this place, that is no dungeon. In all these lists if the seed has some
CROSSED = tuple(range(9))  # Crossed doors: these swap rooms (any of those with MOVES. One alone swaps its own)
MOST_LOCKS = 9    # (the counters of the small keys have one digit)
HOME = {room: n for n, doorways in DOORWAYS.items() for doorway in doorways for room in doorway[:2]}  # {room: the dungeon it is from}
ORIGINAL_LOCKS = {n: KEYRING_SIZE[n] for n in DUNGEONS}  # the small keys of the item pool


# {(room, room): (the dungeon a doorway is from, its number in DOORWAYS)}
WHERE = {doorway[:2]: (n, number) for n, doorways in DOORWAYS.items() for number, doorway in enumerate(doorways)}
# {(room, x, y): (the dungeon it is from, its place in the logic)}
SPOTS = {(room, x, y): (n, place) for n in MOVES for room, spots in getattr(DUNGEONS[n], "SPOTS", {}).items() for x, y, place in spots}


OWN_SHUT, OWN_ONLY_IN = set(), set()  # rooms of our own that shut, and their doorways that are shut from inside: {(room, the ghost behind it)} (ownrooms.py)


def layoutOf(dungeon):
    """{room: its place on the game's map of the dungeon (LAYOUT)}"""
    module = DUNGEONS[dungeon]
    if dungeon == OWN:
        import ownrooms
        return {ownrooms.numberOf(name): ownrooms.placeOf(ownrooms.numberOf(name)) for name in ownrooms.names}
    return {module.DOORWAYS[0][0] & 0xF00 | int(low, 16): (n % 8, n // 8) for n, low in enumerate(module.LAYOUT.split()) if low != ".."}


def roomsOf(dungeon):
    """All rooms of the dungeon in the game, those that others take the place of too (SHADOWS)"""
    rooms = dict.fromkeys(layoutOf(dungeon))
    return list(rooms | dict.fromkeys(room for pair in getattr(DUNGEONS[dungeon], "SHADOWS", {}).items() for room in pair))


def homes(dungeons):
    """Where the rooms of these dungeons are from: the dungeons, and OWN if the seed has rooms of our own"""
    return (*dungeons, OWN) if OWN in DUNGEONS else tuple(dungeons)


def linked(dungeons):
    """The doorways that lead elsewhere, of these dungeons together: Doors.links has their numbers in this list"""
    return [move for dungeon in dungeons for move in MOVES[dungeon]]


def stairways(dungeons):
    """All STAIRS of these dungeons: [(side-view rooms or None, end, end)], each end with its home dungeon first"""
    return [(passage, (dungeon, *one), (dungeon, *other)) for dungeon in dungeons for passage, one, other in DUNGEONS[dungeon].STAIRS]


class Doors:
    """The picks of one seed. Rooms and doorways are always named by their place in the game, not by where they are now"""
    def __init__(self, kinds, kill_rooms, links=None, layouts=None, stairs=None, new_stairs=None, fights=None):
        self.crossed = tuple(sorted(dungeon for dungeon in links or {} if dungeon != OWN))  # the dungeons that swap rooms
        self.kinds = kinds            # {dungeon: a kind for each of DOORWAYS (what its first room has there: see links)}
        self.kill_rooms = kill_rooms  # {dungeon: [room]}
        self.links = links or {}      # Crossed doors: {dungeon: [n]}: the first room of a doorway of MOVES leads to the second of linked(...)[n]
        # -1: a wall on that side. The other side is a wall if its number is in no list
        self.layouts = layouts or {}  # and {dungeon: its map, 64 rooms (0: none) for each floor}
        self.rooms = {room: dungeon for dungeon, layout in self.layouts.items() for room in layout if room}  # and {room: the dungeon it is in}
        for home in self.links:
            for one, other in getattr(DUNGEONS[home], "SHADOWS", {}).items():
                for room, there in ((one, other), (other, one)):
                    if there in self.rooms:
                        self.rooms.setdefault(room, self.rooms[there])
        self.stairs = stairs or {}    # and {dungeon: [n]}: which ends its STAIRS have now, two each: numbers in the list of all ends (stairways)
        self.new_stairs = new_stairs or []  # and stairs that the game does not have: [((room, x, y) of those that go down, of those that go up)]
        self.fights = fights or {}    # and with Insane Mode {room: the boss or miniboss in it} (fights.py): it shuts as one of kill_rooms, which it need not be
        self.plans = []               # and what the picker knows of its dungeons (crossed.Plan): not in the ROM
        self.__to, self.__from = {}, {}
        if self.links:
            moves = linked(sorted(self.links))
            for move, n in zip(moves, [n for dungeon in sorted(self.links) for n in self.links[dungeon]]):
                if n >= 0:
                    self.__to[move], self.__from[moves[n]] = moves[n], move

    @staticmethod
    def original():
        """The game's own doors"""
        return Doors({dungeon: [doorway[5] for doorway in doorways] for dungeon, doorways in DOORWAYS.items()},
                     {dungeon: list(ORIGINAL_KILL_ROOMS[dungeon]) for dungeon in DOORWAYS})

    def doorways(self, dungeon):
        """The dungeon's DOORWAYS that exist in this seed"""
        return DOORWAYS[dungeon] if dungeon in self.links else DOORWAYS[dungeon][:len(DOORWAYS[dungeon]) - ONLY_CROSSED[dungeon]]

    def now(self, dungeon, room):
        """The dungeon a room of this one is in"""
        return self.rooms.get(room, dungeon)

    def kind(self, dungeon, a, b):
        dungeon = HOME[a]  # (the other end of a doorway can be of another)
        return next(kind for (first, second, *_), kind in zip(DOORWAYS[dungeon], self.kinds[dungeon]) if (first, second) == (a, b))

    def isThere(self, home, n):
        """Does this one of DOORWAYS exist, and decide what kind a doorway is?"""
        a, b = DOORWAYS[home][n][:2]
        return (home in self.links or n < len(self.doorways(home))) and not self.walled(home, a, b) and self.joint(home, a, b) == (a, b)

    def moves(self, dungeon, a, b):
        """Does this doorway lead elsewhere (or nowhere)?"""
        return dungeon in self.links and ((a, b) in MOVES[dungeon] or (b, a) in MOVES[dungeon])

    def walled(self, dungeon, room, other):
        """Is this doorway of the room (to the other, in the game) a wall?"""
        if dungeon not in self.links:
            return False
        return (room, other) in WALLS[dungeon] or (other, room) in WALLS[dungeon] or \
            self.moves(dungeon, room, other) and (room, other) not in self.__to and (other, room) not in self.__from

    def joint(self, dungeon, room, other):
        """The DOORWAYS entry that decides what kind this doorway is (Crossed doors: maybe its partner's)"""
        if (other, room) in self.__from:
            return self.__from[other, room]
        return (room, other) if any(doorway[:2] == (room, other) for doorway in DOORWAYS[dungeon]) else (other, room)

    def across(self, dungeon, room, other):
        """Where the doorway leads: (room, the room behind that doorway in the game), or None for a wall"""
        if self.walled(dungeon, room, other):
            return None
        if (room, other) in self.__to:
            return self.__to[room, other][::-1]
        return self.__from.get((other, room), (other, room))

    def kindAt(self, dungeon, room, a, b):
        """What this doorway of the room, one of the two, is"""
        return self.kind(dungeon, *self.joint(dungeon, room, b if room == a else a))

    def canBomb(self, a, b):
        """Can this one of DOORWAYS be a bomb wall? (Crossed doors: it is half of it and half of its partner)"""
        return HOME[a] not in self.links or not any(map(noBombWall, ((a, b), self.__to.get((a, b), (a, b)))))

    def shut(self, dungeon, room, a, b):
        """Does this open doorway shut behind Link until the room is cleared?"""
        dungeon = HOME[room]
        if dungeon == OWN:  # (never in the game's own doors: Doors.original)
            only_in = (room, b if room == a else a) in OWN_ONLY_IN  # (whatever it is on the other side)
            return OWN in self.links and not self.walled(dungeon, room, b if room == a else a) and (only_in or room in OWN_SHUT and self.kindAt(dungeon, room, a, b) == OPEN)
        return (room in self.kill_rooms[dungeon] or room in self.fights) and not self.walled(dungeon, room, b if room == a else a) and self.kindAt(dungeon, room, a, b) == OPEN

    def stairways(self):
        """Crossed doors: as the function stairways, with the ends each has now"""
        ways = stairways(sorted(self.links))
        ends = [end for _, *two in ways for end in two]
        now = iter([ends[n] for dungeon in sorted(self.links) for n in self.stairs[dungeon]])
        return [(passage, next(now), next(now)) for passage, _, _ in ways]

    def lockRooms(self, dungeon):
        """Crossed doors: the dungeon's locked doorways [(home dungeon, number in DOORWAYS)], and how many key blocks"""
        doorways = [(home, n) for home in self.links for n, doorway in enumerate(DOORWAYS[home])
                    if self.kinds[home][n] == KEY and self.now(home, doorway[0]) == dungeon and not self.walled(home, *doorway[:2])]
        return doorways, sum(self.now(home, room) == dungeon for home in self.links for room in DUNGEONS[home].LOCK_ROOMS)

    def nightmareDoorway(self, dungeon):
        """The dungeon's nightmare door: (home dungeon, a, b), or None if it is the one before the boss"""
        for home in (self.links if dungeon in self.links else [dungeon] if dungeon in self.kinds else ()):
            for doorway, kind in zip(DOORWAYS[home], self.kinds[home]):
                if kind == NIGHTMARE and self.now(home, doorway[0]) == dungeon:
                    return (home, *doorway[:2])
        return None

    def nightmare(self, dungeon):
        """Is the dungeon's nightmare door another one than the one before the boss?"""
        return self.nightmareDoorway(dungeon) is not None

    def locks(self, dungeon):
        """How many small keys the dungeon takes"""
        if dungeon in self.links:
            doorways, others = self.lockRooms(dungeon)
            return len(doorways) + others
        return self.kinds[dungeon].count(KEY) + OTHER_LOCKS[dungeon]


class AnyDoors(Doors):
    """Stands in for Doors before anything is picked (logic/crossed.py Leads). asked: doorways whose kind the logic looked up.
    given: {doorway: kind}, all others count as open"""
    def __init__(self, dungeons, given):
        super().__init__({n: [OPEN] * len(DOORWAYS[n]) for n in dungeons}, {n: [] for n in dungeons}, {n: [] for n in dungeons})
        self.asked, self.given = {}, given

    def kind(self, dungeon, a, b):
        self.asked[a, b] = True
        return self.given.get((a, b), OPEN)


def crossing(settings, dungeons):
    """The dungeons that swap rooms, of these"""
    crossed_ = tuple(sorted(dungeon for dungeon in CROSSED if dungeon in dungeons))
    return crossed_ if settings.crossdoors else ()


def pickVanilla(rnd, settings):
    """The dungeons that stay as they are in the game (setting vanilladungeons)"""
    if settings.vanilladungeons == "choose":
        return {n for n in range(9) if str(n) in settings.vanilladungeonlist}
    if settings.vanilladungeons == "random":
        return set(rnd.sample(range(9), rnd.randint(1, 8)))
    return set()


def pick(rnd, settings, dungeons=tuple(range(9)), fits=lambda dungeon, doors: True, builds={}):
    """Picks all doors of a seed. fits(dungeon, doors): can these be used? (logic/doors.py keysFit). builds: a plan's dungeons (crossed.Build)"""
    kinds, kill_rooms, links, layouts, stairs, new_stairs, fights_ = {}, {}, {}, {}, {}, [], {}
    if crossing(settings, dungeons):
        doors = _pickCrossed(rnd, settings, crossing(settings, dungeons), fits, builds)
        kinds, kill_rooms, links, layouts, stairs, new_stairs = doors.kinds, doors.kill_rooms, doors.links, doors.layouts, doors.stairs, doors.new_stairs
        fights_ = doors.fights
    for dungeon in DOORWAYS:
        if dungeon not in dungeons or not settings.doorrando or dungeon in links:
            continue
        for _ in range(100):
            kinds[dungeon], kill_rooms[dungeon] = _pickDungeon(rnd, settings, dungeon)
            if fits(dungeon, Doors({dungeon: kinds[dungeon]}, {dungeon: kill_rooms[dungeon]})):
                if settings.nightmare_keys != "removed":  # (then every nightmare door is open)
                    _pickNightmare(rnd, dungeon, Doors({dungeon: kinds[dungeon]}, {dungeon: kill_rooms[dungeon]}), lambda doors: fits(dungeon, doors))
                break
    result = Doors(kinds, kill_rooms, links, layouts, stairs, new_stairs, fights_)
    if links:
        result.plans = doors.plans
    return result


def _pickCrossed(rnd, settings, dungeons, fits, builds={}):
    leads, most = fits.leads(dungeons), _mostLocks(settings, dungeons)
    for _ in range(10):
        plans = crossed.pick(rnd, dungeons, settings.crossdoors == "contained", leads, most, lambda plans: _pickPlans(rnd, settings, plans, leads, most), int(settings.dungeonfloors or 1), builds)
        if plans is None:
            break
        for _ in range(FIGHT_TRIES if settings.insane else 1):
            fights_ = fights.pick(rnd, settings.insane, plans) if settings.insane else {}
            doors = _crossedDoors(settings, plans, dungeons, fights_)
            if fits.crossed(doors):  # (as the logic itself has it: hardly ever another answer. But a fight can open a way in its room: leads know nothing of that)
                return doors
    if builds:
        raise _buildProblem(builds, crossed.pieces(dungeons, True))
    raise Error("No dungeon maps fit these settings")  # (another roll, as when items find no place: never a seed without crossed doors in silence)


def _mostLocks(settings, dungeons):
    """How many small keys a crossed dungeon can take"""
    return {dungeon: min(MOST_LOCKS, ORIGINAL_LOCKS[dungeon]) if settings.keyrings else MOST_LOCKS for dungeon in dungeons}


def _crossedDoors(settings, plans, dungeons, fights_, chosen_shut={}):
    kinds, kill_rooms = {home: [OPEN] * len(DOORWAYS[home]) for home in homes(dungeons)}, {}
    for plan in plans:
        for (home, n), kind in plan.kinds.items():
            kinds[home][n] = kind
    shut = {room for plan in plans for room in plan.shut}
    for dungeon in homes(dungeons):  # (without door rando: those of the game)
        kill_rooms[dungeon] = [room for room in KILL_ROOMS[dungeon] if room in shut] if settings.doorrando else \
            _shutToo(ORIGINAL_KILL_ROOMS[dungeon], {room: value for room, value in chosen_shut.items() if HOME[room] == dungeon})
    doors = Doors(kinds, kill_rooms, *crossed.parts(plans, dungeons), fights_)
    doors.plans = plans
    return doors


# ---- What a plan chooses (planworld.py)

def checkBuilds(builds, dungeons):
    """What is wrong with these dungeons at first sight: a ChoiceError. builds: {dungeon: crossed.Build}"""
    p, where = crossed.pieces(tuple(dungeons), True), {}
    fixed = p.fixed
    if all(dungeon in builds and builds[dungeon].exact for dungeon in dungeons):
        left = {room for block, rooms in enumerate(p.blocks) if block not in p.dealt for room in rooms} - {room for build in builds.values() for room in build.cells.values()}
        if left:
            raise _at("%d rooms are in no dungeon. Leave a dungeon for the maker, or use them" % len(left), sorted(left))
    for dungeon, build in builds.items():
        name, blocks = DUNGEON_NAMES[dungeon], {}
        for cell, room in build.cells.items():
            if room not in p.block or p.block[room] in p.dealt or not (0 <= cell[0] < 8 and 0 <= cell[1] < 8) or cell == crossed.LAST:
                raise ChoiceError("The plan has a room in %s that can't be there" % name)
            if where.setdefault(p.part[p.block[room]], dungeon) != dungeon:
                raise _at("Some rooms only work together. They are in two dungeons now", [room])
            if fixed.get(p.part[p.block[room]], dungeon) != dungeon:
                raise _at("A room of %s belongs to %s and never leaves it" % (name, DUNGEON_NAMES[fixed[p.part[p.block[room]]]]), [room])
            blocks.setdefault(p.block[room], []).append((cell, room))
        for block, rooms in blocks.items():
            firsts = {(x - p.blocks[block][room][0], y - p.blocks[block][room][1]) for (x, y), room in rooms}
            if len(rooms) != len(p.blocks[block]) or len(firsts) != 1 or not firsts <= set(p.places[block]):
                raise _at("Some rooms of %s are not where they can be" % name, [room for _, room in rooms])
        if not build.exact:
            continue
        for part in {p.part[block] for block in blocks} | {part for part, home in fixed.items() if home == dungeon}:
            absent = [room for block in p.parts[part] if block not in blocks and block not in p.dealt for room in p.blocks[block]]
            if absent:
                raise _at("%s still needs a room that has to be there" % name, absent)
        if sum(end[1] in build.cells.values() for end in p.ends) % 2:
            raise ChoiceError("%s needs one more room with stairs: they come in pairs" % name)


def _at(text, rooms):
    error = ChoiceError(text)
    error.rooms = rooms
    return error


NO_SPACE = "%s has too little space left for the passages of its stairs. Leave some squares side by side empty"


def _buildProblem(builds, p):
    for dungeon, build in builds.items():
        if build.fails:
            text = {"space": NO_SPACE,
                    "reach": "Some rooms of %s can't be reached", "switch": "%s has a switch that Link can't get to from the blocks it moves",
                    "keys": "%s has too few places for its keys, map and compass, or a key would be behind its own door"}[build.problem] % DUNGEON_NAMES[dungeon]
            return _at(text, build.rooms)
    full = crossed.tooFull(p, builds)
    if full is not None:
        return ChoiceError(NO_SPACE % DUNGEON_NAMES[full])
    return ChoiceError("The other dungeons can't be made from the rooms that are left")


def _joined(doors, others):
    """These doors, with the dungeons of others that are not crossed"""
    for dungeon in others.kinds:
        if dungeon not in doors.links:
            doors.kinds[dungeon], doors.kill_rooms[dungeon] = others.kinds[dungeon], others.kill_rooms[dungeon]
    return doors


def mixAgain(rnd, settings, doors, dungeon, fits):
    """Another map for one dungeon of a self-contained seed. The others stay"""
    dungeons = doors.crossed
    leads, most = fits.leads(dungeons), _mostLocks(settings, dungeons)
    if not hasattr(next(plan for plan in doors.plans if plan.number == dungeon), "deal"):
        raise ChoiceError("%s is built by hand" % DUNGEON_NAMES[dungeon])
    for _ in range(10):
        plans = [crossed.again(rnd, plan, leads, lambda plans: _pickPlans(rnd, settings, plans, leads, most)) if plan.number == dungeon else plan for plan in doors.plans]
        if None in plans:
            break
        other = _crossedDoors(settings, plans, dungeons, doors.fights)
        if fits.crossed(other):
            return _joined(other, doors)
    raise ChoiceError("No other map of %s was found" % DUNGEON_NAMES[dungeon])


def noBombWall(doorway):
    return doorway in getattr(DUNGEONS[HOME[doorway[0]]], "NO_BOMB_WALL", ())


def chooseDoors(rnd, settings, doors, wanted, shut, dungeons, fits):
    """wanted: {(home dungeon, number in DOORWAYS): kind}. shut: {room: does it shut?}, of KILL_ROOMS. The doorways around these change until the keys add up, but only where
    door rando picks them. rnd(...): a random.Random for that. dungeons: those of the seed"""
    doors = doors or Doors({}, {})
    where = {}  # {the dungeon a doorway is in now: {doorway: kind}}
    for (home, n), kind in wanted.items():
        a, b = DOORWAYS[home][n][:2]
        if home not in homes(dungeons) or not doors.isThere(home, n):
            raise ChoiceError("A doorway you chose is not on the map now")
        if kind == BOMBABLE and not doors.canBomb(a, b):
            raise ChoiceError("One of the doorways can't be a bomb wall")
        if kind == KEY and settings.dungeon_keys == "removed":
            raise ChoiceError("There are no small keys with these settings")
        now = doors.now(home, a)
        if kind == NIGHTMARE and (not 1 <= now <= 8 or settings.nightmare_keys == "removed"):
            raise ChoiceError("%s has no boss door to move" % DUNGEON_NAMES[now])
        where.setdefault(now, {})[home, n] = kind
    for dungeon, kinds in where.items():
        if list(kinds.values()).count(NIGHTMARE) > 1:
            raise ChoiceError("%s has two boss doors" % DUNGEON_NAMES[dungeon])
    for room in shut:
        if room in doors.fights:
            raise ChoiceError("A room with a fight always shuts")
        if HOME[room] not in dungeons:
            raise ChoiceError("A room you chose is in no dungeon of this seed")
        where.setdefault(doors.now(HOME[room], room), {})
    inside = {dungeon: kinds for dungeon, kinds in where.items() if dungeon in doors.links}
    if inside:
        doors = _chooseCrossed(rnd, settings, doors, inside, shut, fits)
    for dungeon, kinds in where.items():
        if dungeon not in doors.links:
            own = {room: value for room, value in shut.items() if HOME[room] == dungeon}
            doors = _choosePlain(rnd("D%d" % dungeon), settings, doors, dungeon, {n: kind for (_, n), kind in kinds.items()}, own, fits)
    return doors


def _shutToo(rooms, chosen):
    """rooms that shut, with the chosen ones ({room: does it?})"""
    return [room for room in rooms if chosen.get(room, True)] + [room for room, value in chosen.items() if value and room not in rooms]


NO_OPENING = "A room you chose has no open doorway that could shut"


CHOICE_TRIES = 30


def _tooMany(dungeon, most):
    return ChoiceError("%s can have %s" % (DUNGEON_NAMES[dungeon], "at most %d small key doors" % most if most > 1 else "one small key door at most" if most else "no more small key doors"))


def _withChoices(rnd, kinds, chosen, most):
    """kinds {doorway: kind} with the chosen ones, one nightmare door and at most so many locked ones (chosen ones stay)"""
    kinds = {**kinds, **chosen}
    if NIGHTMARE in chosen.values():
        kinds = {doorway: OPEN if kind == NIGHTMARE and doorway not in chosen else kind for doorway, kind in kinds.items()}
    locked = [doorway for doorway, kind in kinds.items() if kind == KEY and doorway not in chosen]
    rnd.shuffle(locked)
    for doorway in locked[max(0, most - list(chosen.values()).count(KEY)):]:
        kinds[doorway] = OPEN
    return kinds


def _choosePlain(rnd, settings, doors, dungeon, chosen, chosen_shut, fits):
    """One dungeon that is not crossed"""
    rolled = settings.doorrando and dungeon in doors.kinds
    count = len(doors.doorways(dungeon))
    base = doors.kinds.get(dungeon) or [doorway[5] for doorway in DOORWAYS[dungeon][:count]]
    shut = doors.kill_rooms.get(dungeon, ORIGINAL_KILL_ROOMS[dungeon])
    most = (min(MAX_LOCKS[dungeon], ORIGINAL_LOCKS[dungeon]) if settings.keyrings else MAX_LOCKS[dungeon]) - OTHER_LOCKS[dungeon]
    keys = list(chosen.values()).count(KEY) + (0 if rolled else sum(kind == KEY and n not in chosen for n, kind in enumerate(base)))
    if keys > most:
        raise _tooMany(dungeon, most)
    no_opening = False
    for tries in range(CHOICE_TRIES if rolled else 1):
        if tries:
            base, shut = _pickDungeon(rnd, settings, dungeon)
        picked = _withChoices(rnd, dict(enumerate(base)), chosen, max(0, most - tries // 5) if rolled else 99)
        picked = [picked[n] for n in range(count)]
        rooms = _canShut(Doors({dungeon: picked}, {}), dungeon, _shutToo(shut, chosen_shut))
        if any(value and room not in rooms for room, value in chosen_shut.items()):
            no_opening = True
            continue
        if fits(dungeon, Doors({dungeon: picked}, {dungeon: rooms})):
            result = Doors({**doors.kinds, dungeon: picked}, {**doors.kill_rooms, dungeon: rooms}, doors.links, doors.layouts, doors.stairs, doors.new_stairs, doors.fights)
            result.plans = doors.plans
            return result
    raise ChoiceError(NO_OPENING) if no_opening else _noFit([dungeon], chosen)


def _noFit(dungeons, chosen):
    names = " and ".join(DUNGEON_NAMES[dungeon] for dungeon in dungeons)
    if not chosen:
        return ChoiceError("%s would not work if those rooms shut" % names)
    if NIGHTMARE in chosen.values():
        return ChoiceError("The boss door can't be there: %s would not work with it" % names)
    return ChoiceError("%s would not work with these doors: a small key could end up behind its own door" % names)


def _chooseCrossed(rnd, settings, doors, where, chosen_shut, fits):
    dungeons = doors.crossed
    leads, most = fits.leads(dungeons), _mostLocks(settings, dungeons)
    before = {plan.number: (dict(plan.kinds), list(plan.shut)) for plan in doors.plans}
    no_opening, failed, all_chosen = False, sorted(where), {k: v for chosen in where.values() for k, v in chosen.items()}
    for tries in range(CHOICE_TRIES if settings.doorrando else 1):
        for plan in doors.plans:
            if plan.number not in where or tries and plan.number not in failed:
                continue
            chosen, roll = where[plan.number], rnd("D%d" % plan.number, tries)
            kinds, shut = before[plan.number]
            free = sum(leads.free_in.get(room, 0) for room in plan.rooms) - leads.others - crossed.SPARE
            limit = (most[plan.number] if "dungeon_keys" not in leads.stay or settings.keyrings else min(most[plan.number], free)) - plan.key_blocks
            keys = list(chosen.values()).count(KEY) + (0 if settings.doorrando else sum(kind == KEY and doorway not in chosen for doorway, kind in kinds.items()))
            if keys > most[plan.number] - plan.key_blocks:
                raise _tooMany(plan.number, most[plan.number] - plan.key_blocks)
            if tries:
                _pickPlan(roll, settings, plan, max(0, limit - tries // 5))
                kinds, shut = plan.kinds, plan.shut
            plan.kinds = _withChoices(roll, kinds, chosen, max(0, limit - tries // 5) if settings.doorrando else 99)
            plan.shut = _shutToo(shut, {room: value for room, value in chosen_shut.items() if room in plan.rooms})
            plan.shut = [room for room in plan.shut if plan.canShut(room) or not settings.doorrando and room not in chosen_shut]
        shut_now = {room for plan in doors.plans for room in plan.shut}
        if any(value and room not in shut_now for room, value in chosen_shut.items()):
            failed, no_opening = sorted(where), True
            continue
        wrong = leads.fits(doors.plans)
        if not wrong:
            result = _crossedDoors(settings, doors.plans, dungeons, doors.fights, chosen_shut)
            if fits.crossed(result):
                return _joined(result, doors)
        failed = [dungeon for dungeon in wrong if dungeon in where] or sorted(where)
    raise ChoiceError(NO_OPENING) if no_opening else _noFit(failed, all_chosen)


KIND_TRIES = 12         # doors for one map of a crossed dungeon, before it gets another map
FIGHT_TRIES = 6         # fights for one map
NIGHTMARE_TRIES = 8, 4  # places for the nightmare door (the second: in crossed dungeons)


def _pickPlans(rnd, settings, plans, leads, most):
    """Crossed doors: picks doors and rooms that shut for these plans. False if none fit"""
    wrong = plans
    for tries in range(KIND_TRIES):
        for plan in wrong:
            # Each key needs a free check in the dungeon its lock is in now
            free = sum(leads.free_in.get(room, 0) for room in plan.rooms) - leads.others - crossed.SPARE
            keys = most[plan.number] if "dungeon_keys" not in leads.stay else min(most[plan.number], 99 if settings.keyrings else free)
            _pickPlan(rnd, settings, plan, max(0, keys - plan.key_blocks - max(0, tries - 3)))
        failed = leads.fits(plans)
        if not failed:
            break
        wrong = [plan for plan in plans if plan.number in failed]
    else:
        return False
    for plan in plans if settings.doorrando and settings.nightmare_keys != "removed" else ():
        _pickPlanNightmare(rnd, plan, lambda: not leads.fits(plans))
    return True


def _pickPlan(rnd, settings, plan, most):
    """The doors of one dungeon, with at most so many locked ones, and its rooms that shut"""
    if settings.doorrando:
        odds, shut = _odds(rnd)
        plan.kinds = {where: rnd.choices(KINDS, odds)[0] for where in plan.doorways}
        for home, n in plan.doorways:
            half = DOORWAYS[home][n][:2]
            if plan.kinds[home, n] == BOMBABLE and any(map(noBombWall, (half, plan.across[half][::-1] if half in plan.across else half))):
                plan.kinds[home, n] = OPEN
    else:
        plan.kinds = {(home, n): DOORWAYS[home][n][5] for home, n in plan.doorways}
    locked = [where for where, kind in plan.kinds.items() if kind == KEY]
    rnd.shuffle(locked)
    for where in locked[most:]:
        plan.kinds[where] = OPEN
    if settings.doorrando:
        plan.shut = [room for room in plan.kill_rooms if rnd.random() < shut and plan.canShut(room)]
    else:
        plan.shut = [room for room in plan.kill_rooms if room in ORIGINAL_KILL_ROOMS[plan.home[room]]]


def _pickPlanNightmare(rnd, plan, fits):
    """As _pickNightmare"""
    if not 1 <= plan.number <= 8:
        return
    places = [*plan.doorways, None]
    rnd.shuffle(places)
    for place in places[:NIGHTMARE_TRIES[1]]:
        if place is None:
            return
        kind, shut = plan.kinds[place], plan.shut
        plan.kinds[place] = NIGHTMARE
        plan.shut = [room for room in shut if plan.canShut(room)]
        if fits():
            return
        plan.kinds[place], plan.shut = kind, shut


def _pickNightmare(rnd, dungeon, doors, fits):
    """Moves the nightmare door to a random doorway with something behind it, or leaves it before the boss"""
    if not 1 <= dungeon <= 8:
        return  # (the Color Dungeon's)
    places = [*range(len(doors.doorways(dungeon))), None]
    rnd.shuffle(places)
    for n in places[:NIGHTMARE_TRIES[0]]:
        if n is None:
            return
        before, shut = doors.kinds[dungeon][n], list(doors.kill_rooms[dungeon])
        doors.kinds[dungeon][n] = NIGHTMARE
        doors.kill_rooms[dungeon][:] = _canShut(doors, dungeon, shut)  # (a room that has no other door to shut)
        if fits(doors):
            return
        doors.kinds[dungeon][n] = before
        doors.kill_rooms[dungeon][:] = shut


def _odds(rnd):
    """Random odds per dungeon, so one can be full of locks and the next wide open: (for KINDS, for a room to shut)"""
    return [1.0, rnd.uniform(0.1, 0.8), rnd.uniform(0.1, 0.6)], rnd.uniform(0.2, 0.8)


def _canShut(doors, dungeon, rooms):
    """Those of the rooms with an open doorway (else there is none to shut)"""
    return [room for room in rooms if any(room in doorway[:2] and not doors.walled(dungeon, room, sum(doorway[:2]) - room) and doors.kindAt(dungeon, room, *doorway[:2]) == OPEN
                                         for doorway in doors.doorways(dungeon))]


def _pickDungeon(rnd, settings, dungeon):
    odds, shut = _odds(rnd)
    most = min(MAX_LOCKS[dungeon], ORIGINAL_LOCKS[dungeon]) if settings.keyrings else MAX_LOCKS[dungeon]  # (a key ring holds as many keys as the game has)
    picked = [rnd.choices(KINDS, odds)[0] for _ in Doors({}, {}).doorways(dungeon)]
    locked = [n for n, kind in enumerate(picked) if kind == KEY]
    rnd.shuffle(locked)
    for n in locked[max(0, most - OTHER_LOCKS[dungeon]):]:
        picked[n] = OPEN
    rooms = [room for room in KILL_ROOMS[dungeon] if rnd.random() < shut]
    return picked, _canShut(Doors({dungeon: picked}, {}), dungeon, rooms)
