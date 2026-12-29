"""Door rando: the rooms of a dungeon stay where they are, but which doorways are locked, bombable or open is random, and which rooms
shut their doors until every enemy in them is beaten. Crossed doors: the doorways of dungeons lead to other rooms, of any of them (crossed.py).

WorldSetup.doors holds what a seed picked (Doors). logic/doors*.py have each dungeon's doorways and its logic, and
patches/doors.py puts it in the ROM (and reads it back, for the tracker).
"""

import crossed
import fights
import logic.doors0, logic.doors1, logic.doors2, logic.doors3, logic.doors4, logic.doors5, logic.doors6, logic.doors7, logic.doors8
from locations.items import KEYRING_SIZE
from logic.doorkinds import OPEN, KEY, BOMBABLE, KINDS, NIGHTMARE
from utils import Error

# Each dungeon's own file has these:
# DOORWAYS: [(room, the room right of it or below it, "h" or "v", where the doorway starts in the first room's edge (it is 2 tiles
#   wide: a row for "h", a column for "v"), and in the second's, what it is in the game)]. The seeds' ROMs hold a kind for each, in
#   this order. Open: as in the game, which can be a puzzle (0x103 in Tail Cave: the block pushed in 0x104)
# ONLY_CROSSED: how many of DOORWAYS, the last ones, are doorways in a crossed dungeon only (Doors.doorways)
# KILL_ROOMS: the rooms that can shut, ORIGINAL_KILL_ROOMS: those that do in the game
# OTHER_OPENINGS: doorways with another opening in the same side of a room, which stays (else it becomes wall with another door)
# FLOOR: {doorway: ((room, x, y, tile), ...)}: floor to stand on in front of it, once it is another door than in the game
# OTHER_LOCKS: how many small key locks no other door takes the place of (key blocks), MAX_LOCKS: the most locks, with them
# cut(c, options, r): the logic (logic/doors.py)
# Crossed doors: MOVES: the doorways that lead to other rooms, LAYOUT: the game's map of the dungeon (its 8x8 rooms, their low bytes),
#   BLOCKS: the rooms that stay together on it, ENTRANCE, BOSS: a room of each, TOGETHER: rooms that have to be in one dungeon (a
#   switch and its blocks), LOCK_ROOMS: the rooms OTHER_LOCKS are in, WALLS: the doorways that are plain walls then (never in MOVES),
#   STAIRS: [(its two side-view rooms, left and right, None: no passage between; an end of it, the other (the right one's))], an end:
#   (room, DOWN or UP, its place in the logic),
#   TO_ENTRANCE: the places in the logic with a way back to the entrance (a portal, a vacuum),
#   CUTS: objects that close the other ways beside the doorways, MOVED_ENTITIES (patches/doors.py),
#   SPOTS: {room: [(x, y, the place in the logic there)]}: where new stairs can be, STAIRS_AT: {a room of STAIRS: (x, y) of them},
#   and, if a dungeon needs them: STAYS: other rooms that stay in their own dungeon, SHADOWS: {room: another that takes its place (its cell,
#   its doorways) later on}: only one of the two is in LAYOUT, both are in the same dungeon, EVENTS: {room: what its event is then (14:4000)},
#   PITS: rooms whose pits lead to no other room then (patches/doors.py), NO_BOMB_WALL: doorways that are never bomb walls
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
CROSSED = tuple(range(9))  # Crossed doors: these swap rooms (any two or more of those with MOVES)
MOST_LOCKS = 9    # (the counters of the small keys have one digit)
HOME = {room: n for n, doorways in DOORWAYS.items() for doorway in doorways for room in doorway[:2]}  # {room: the dungeon it is from}
ORIGINAL_LOCKS = {n: KEYRING_SIZE[n] for n in DUNGEONS}  # the small keys of the item pool


# {(room, x, y): (the dungeon it is from, its place in the logic)}
SPOTS = {(room, x, y): (n, place) for n in MOVES for room, spots in getattr(DUNGEONS[n], "SPOTS", {}).items() for x, y, place in spots}


def layoutOf(dungeon):
    """{room: its place on the game's map of the dungeon (LAYOUT)}"""
    module = DUNGEONS[dungeon]
    return {module.DOORWAYS[0][0] & 0xF00 | int(low, 16): (n % 8, n // 8) for n, low in enumerate(module.LAYOUT.split()) if low != ".."}


def roomsOf(dungeon):
    """All rooms of the dungeon in the game, those that others take the place of too (SHADOWS)"""
    rooms = dict.fromkeys(layoutOf(dungeon))
    return list(rooms | dict.fromkeys(room for pair in getattr(DUNGEONS[dungeon], "SHADOWS", {}).items() for room in pair))


def linked(dungeons):
    """The doorways that lead elsewhere, of these dungeons together: Doors.links has their numbers in this list"""
    return [move for dungeon in dungeons for move in MOVES[dungeon]]


def stairways(dungeons):
    """STAIRS of these dungeons together: [(the side-view rooms or None, end, end)], with the dungeon an end is from before each"""
    return [(passage, (dungeon, *one), (dungeon, *other)) for dungeon in dungeons for passage, one, other in DUNGEONS[dungeon].STAIRS]


class Doors:
    """Where it takes a dungeon, a room and the room behind its doorway in the game: they are of that dungeon in the game too"""
    def __init__(self, kinds, kill_rooms, links=None, layouts=None, stairs=None, new_stairs=None, fights=None):
        self.kinds = kinds            # {dungeon: a kind for each of DOORWAYS (what its first room has there: see links)}
        self.kill_rooms = kill_rooms  # {dungeon: [room]}
        self.links = links or {}      # Crossed doors: {dungeon: [n]}: the first room of a doorway of MOVES leads to the second of linked(...)[n]
        # (-1: that side of it is a wall. The other side is one when its number is nowhere in the lists)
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
        """DOORWAYS of the dungeon that are doorways in this seed: ONLY_CROSSED are none in the game (door rando without crossed doors)"""
        return DOORWAYS[dungeon] if dungeon in self.links else DOORWAYS[dungeon][:len(DOORWAYS[dungeon]) - ONLY_CROSSED[dungeon]]

    def now(self, dungeon, room):
        """The dungeon a room of this one is in"""
        return self.rooms.get(room, dungeon)

    def kind(self, dungeon, a, b):
        dungeon = HOME[a]  # (the other end of a doorway can be of another)
        return next(kind for (first, second, *_), kind in zip(DOORWAYS[dungeon], self.kinds[dungeon]) if (first, second) == (a, b))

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
        """The doorway of DOORWAYS whose first room has this doorway of the room (to the other, in the game), or the one it leads to"""
        if (other, room) in self.__from:
            return self.__from[other, room]
        return (room, other) if any(doorway[:2] == (room, other) for doorway in DOORWAYS[dungeon]) else (other, room)

    def across(self, dungeon, room, other):
        """Where this doorway of the room (to the other, in the game) leads: (room, what is behind its doorway in the game). None: a wall"""
        if self.walled(dungeon, room, other):
            return None
        if (room, other) in self.__to:
            return self.__to[room, other][::-1]
        return self.__from.get((other, room), (other, room))

    def kindAt(self, dungeon, room, a, b):
        """What this doorway of the room, one of the two, is"""
        return self.kind(dungeon, *self.joint(dungeon, room, b if room == a else a))

    def shut(self, dungeon, room, a, b):
        """Does this open doorway shut behind Link in the room, one of its two, until it is cleared?"""
        dungeon = HOME[room]
        return (room in self.kill_rooms[dungeon] or room in self.fights) and not self.walled(dungeon, room, b if room == a else a) and self.kindAt(dungeon, room, a, b) == OPEN

    def stairways(self):
        """Crossed doors: as the function stairways, with the ends each has now"""
        ways = stairways(sorted(self.links))
        ends = [end for _, *two in ways for end in two]
        now = iter([ends[n] for dungeon in sorted(self.links) for n in self.stairs[dungeon]])
        return [(passage, next(now), next(now)) for passage, _, _ in ways]

    def lockRooms(self, dungeon):
        """Crossed doors: the locked doorways in the dungeon now, [(the dungeon it is from, its number in DOORWAYS)], and how many other locks"""
        doorways = [(home, n) for home in self.links for n, doorway in enumerate(DOORWAYS[home])
                    if self.kinds[home][n] == KEY and self.now(home, doorway[0]) == dungeon and not self.walled(home, *doorway[:2])]
        return doorways, sum(self.now(home, room) == dungeon for home in self.links for room in DUNGEONS[home].LOCK_ROOMS)

    def nightmareDoorway(self, dungeon):
        """The doorway (of DOORWAYS) that is the dungeon's nightmare door, with the dungeon it is from: (home, a, b). None: it is the one before the boss"""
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
    """For a crossed dungeon's logic before a seed has picked anything (logic/crossed.py Leads): Cut only notes its doorways. asked: those
    whose kind the dungeon's cut wants to know itself; given: {doorway: kind}, the others are open"""
    def __init__(self, dungeons, given):
        super().__init__({n: [OPEN] * len(DOORWAYS[n]) for n in dungeons}, {n: [] for n in dungeons}, {n: [] for n in dungeons})
        self.asked, self.given = {}, given

    def kind(self, dungeon, a, b):
        self.asked[a, b] = True
        return self.given.get((a, b), OPEN)


def crossing(settings, dungeons):
    """The dungeons that swap rooms, of these"""
    crossed_ = tuple(sorted(dungeon for dungeon in CROSSED if dungeon in dungeons))
    return crossed_ if settings.crossdoors and len(crossed_) > 1 else ()


def pick(rnd, settings, dungeons=tuple(range(9)), fits=lambda dungeon, doors: True):
    """fits: can these doors of the dungeon be used? (logic/doors.py keysFit, with leads and crossed: for crossed dungeons)"""
    kinds, kill_rooms, links, layouts, stairs, new_stairs, fights_ = {}, {}, {}, {}, {}, [], {}
    if crossing(settings, dungeons):
        doors = _pickCrossed(rnd, settings, crossing(settings, dungeons), fits)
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
    return Doors(kinds, kill_rooms, links, layouts, stairs, new_stairs, fights_)


def _pickCrossed(rnd, settings, dungeons, fits):
    leads = fits.leads(dungeons)
    most = {dungeon: min(MOST_LOCKS, ORIGINAL_LOCKS[dungeon]) if settings.keyrings else MOST_LOCKS for dungeon in dungeons}
    for _ in range(10):
        plans = crossed.pick(rnd, dungeons, settings.crossdoors == "contained", leads, most, lambda plans: _pickPlans(rnd, settings, plans, leads, most), int(settings.dungeonfloors or 1))
        if plans is None:
            break
        kinds, kill_rooms = {dungeon: [OPEN] * len(DOORWAYS[dungeon]) for dungeon in dungeons}, {}
        for plan in plans:
            for (home, n), kind in plan.kinds.items():
                kinds[home][n] = kind
        shut = {room for plan in plans for room in plan.shut}
        for dungeon in dungeons:  # (without door rando: those of the game)
            kill_rooms[dungeon] = [room for room in KILL_ROOMS[dungeon] if room in shut] if settings.doorrando else list(ORIGINAL_KILL_ROOMS[dungeon])
        parts = crossed.parts(plans, dungeons)
        for _ in range(FIGHT_TRIES if settings.insane else 1):
            fights_ = fights.pick(rnd, settings.insane, plans) if settings.insane else {}
            doors = Doors(kinds, kill_rooms, *parts, fights_)
            if fits.crossed(doors):  # (as the logic itself has it: hardly ever another answer. But a fight can open a way in its room: leads know nothing of that)
                return doors
    raise Error("No dungeon maps fit these settings")  # (another roll, as when items find no place: never a seed without crossed doors in silence)


KIND_TRIES = 12         # doors for one map of a crossed dungeon, before it gets another map
FIGHT_TRIES = 6         # fights for one map
NIGHTMARE_TRIES = 8, 4  # places for the nightmare door (the second: in crossed dungeons)


def _pickPlans(rnd, settings, plans, leads, most):
    """Crossed doors: the doors of these plans (crossed.Plan), and which rooms shut. False: none that fit were found"""
    wrong = plans
    for tries in range(KIND_TRIES):
        for plan in wrong:
            # (the keys are of the dungeon the lock is in now; each needs a check there, as the other items that stay in it do)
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
            if plan.kinds[home, n] == BOMBABLE and DOORWAYS[home][n][:2] in getattr(DUNGEONS[home], "NO_BOMB_WALL", ()):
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
    """The nightmare door is any doorway of the dungeon with something behind it (fits), or it stays before the boss"""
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
    """Each dungeon has odds of its own: one can be full of locks, the next wide open. (Of KINDS; that a room shuts)"""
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
