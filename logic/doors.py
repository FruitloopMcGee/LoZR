"""Door rando (doorrando.py) in the logic. Tail Cave has its rooms written out (logic/dungeon1.py). The others take their own logic as
it is (logic/dungeon2.py...) and cut it (logic/doors2.py...) at the doorways that can be another one: Cut.split makes two places of one that spans rooms
such a doorway is between, Cut.way puts the seed's door there. With the game's own doors all is as in the dungeon's own logic."""
import copy
import itertools
import re

import doorrando
from locations.keyLocation import KeyLocation
from logic.location import Location
from logic.requirements import *
from logic.doorkinds import KEY, BOMBABLE, NIGHTMARE, OPEN

_KEY = re.compile(r"\{(\d+)x(KEY\d)\}")
OWN = "OWN"


def need(*requirements):
    """All of these (None: nothing; False: never)"""
    if False in requirements:
        return False
    requirements = [requirement for requirement in requirements if requirement is not None]
    return AND(*requirements) if len(requirements) > 1 else requirements[0] if requirements else None


class Beaten:
    """Insane Mode: what beating enemies takes in a dungeon's logic, so that Cut finds it: in a room with a fight (Doors.fights) they are gone"""
    def __init__(self, requirement):
        self.requirement = requirement

    def __repr__(self):
        return repr(self.requirement)

    def test(self, inventory):
        return self.requirement in inventory if isinstance(self.requirement, str) else self.requirement.test(inventory)


def markEnemies(r, world_setup):
    """The requirements for a dungeon's logic: with fights, each enemy's is Beaten"""
    if not getattr(world_setup, "doors", None) or not world_setup.doors.fights:
        return r
    r = copy.copy(r)
    for name in ("enemy_requirements", "miniboss_requirements"):
        setattr(r, name, {enemy: Beaten(requirement) for enemy, requirement in getattr(r, name).items()})
    return r


def unmarked(requirement, gone):
    """It without Beaten: these enemies are gone, or are as they were"""
    if isinstance(requirement, Beaten):
        return True if gone else requirement.requirement
    if isinstance(requirement, (AND, OR)):
        items = requirement._AND__items if isinstance(requirement, AND) else requirement._OR__items
        return type(requirement)(*items, *(unmarked(child, gone) for child in requirement._children()))
    return requirement


class Cut:
    original = False  # (tests: the key counts of the dungeon's own logic)

    def __init__(self, dungeon, number, options, world_setup, r):
        self.dungeon, self.number, self.doors, self.r, self.options = dungeon, number, world_setup.doors, r, options
        self.world_setup = world_setup
        self.at = {}      # {place: its room} (apart)
        self.doorways = doorrando.DOORWAYS[number]
        self.places = {}  # name, or the nameId of a check in it ("0x120"): its Location
        todo, seen = [dungeon.entrance], {dungeon.entrance}
        while todo:
            place = todo.pop()
            if place.dungeon == number:
                if place.name:
                    self.places[place.name] = place
                for item in place.items:
                    self.places.setdefault(item.nameId, place)
            for other, _ in place.connections:
                if other not in seen and other.dungeon in (number, None):  # (over the mountain)
                    seen.add(other)
                    todo.append(other)
        self.room_places = dungeon.room_places = {}  # {room: its places} (logic/pots.py)
        self.kills = {}   # {a room of KILL_ROOMS: what beating its enemies takes}
        self.moved = []   # [(room, the room behind the doorway in the game, place, what leaving takes)]: Crossed doors (logic/crossed.py joins them)
        self.arrive = {}  # {(room, the room behind the doorway in the game): the place Link comes in at}
        self.passes = []  # [(room, the room behind the doorway, place, place there, what leaving takes, the puzzle's)]: all doorways, if no seed picked them (Leads)
        self.locks = []   # [(which, place, place, what else it takes, the keys the dungeon's own logic counts there)], one way each

    def __getitem__(self, name):
        return name if isinstance(name, Location) else self.places[name]

    @staticmethod
    def __remove(place, other):
        """The way from the one to the other goes. What it took (False: there was none)"""
        for n, (target, requirement) in enumerate(place.connections):
            if target is other:
                del place.connections[n]
                place._Location__connected_to.discard(other)
                return requirement
        return False

    def split(self, name, new, moved):
        """A place that spans two rooms becomes two: the ways between it and moved are the new one's. (None between the two: see way)"""
        old, new = self[name], Location(new, dungeon=self.number)
        self.places[new.name] = new
        for other in moved:
            other = self[other]
            there, back = self.__remove(old, other), self.__remove(other, old)
            assert there is not False or back is not False, (name, other)
            new.connect(other, there, back=back)
        return new

    def drop(self, first, second):
        """No ways between these two places. What they took"""
        first, second = self[first], self[second]
        return self.__remove(first, second), self.__remove(second, first)

    def checks(self, *rooms):
        """The names of the places of the checks in these rooms (those this seed has)"""
        return [name for name, place in self.places.items() if any(item.room in rooms and item.nameId == name for item in place.items)]

    def apart(self, rooms):
        """Crossed doors: only the ways within a block of rooms stay, those from one into another go (CUTS). rooms: {a place: a room of it,
        None: it is no more}; the places of checks are where their check is. (The stairs and the ways back to the entrance stay)"""
        module = doorrando.DUNGEONS[self.number]
        block = {room: n for n, rooms_in in enumerate(module.BLOCKS) for room in rooms_in}
        at = {self[name]: room for name, room in rooms.items()}
        for place in self.places.values():
            if place not in at:
                at[place] = next(item.room for item in place.items if item.room is not None)
        self.at.update(at)
        stays = {frozenset((self[one[2]], self[other[2]])) for _, one, other in module.STAIRS}
        stays |= {frozenset((self[name], self.dungeon.entrance)) for name in module.TO_ENTRANCE}
        for place, room in at.items():
            for other, _ in list(place.connections):
                if other in at and frozenset((place, other)) not in stays and (room is None or block.get(room, room) != block.get(at[other], at[other])):
                    self.__remove(place, other)

    def way(self, a, b, first, second, there=OWN, back=OWN, puzzle=None, keys=0, keys_back=None):
        """The doorway between rooms a and b (DOORWAYS), which are these places. there, back: what the way takes besides its door (None:
        nothing, False: it does not go that way; OWN: what it takes in the dungeon's own logic, for a doorway that is open there).
        puzzle: what the game's own puzzle takes that keeps it shut there (it goes with another door). keys: what the dungeon's own
        logic counts for this lock (tests). For another way through the same doorway: see through"""
        own, own_back = self.drop(first, second)
        self.through(a, b, first, second, own if there is OWN else there, puzzle, keys)
        self.through(b, a, second, first, own_back if back is OWN else back, None, keys if keys_back is None else keys_back)

    def through(self, a, b, first, second, requirement=OWN, puzzle=None, keys=0):
        """One way from first in room a to second in room b, through their doorway"""
        if requirement is OWN:
            requirement = self.__remove(self[first], self[second])
        doorway = (a, b) if any(doorway[:2] == (a, b) for doorway in self.doorways) else (b, a)
        self.room(a, first)
        self.room(b, second)
        if isinstance(self.doors, doorrando.AnyDoors):
            if self.doors.moves(self.number, *doorway):
                assert self.arrive.setdefault((b, a), self[second]) is self[second], "two places at one doorway"
            self.passes.append((a, b, self[first], self[second], requirement, puzzle))
            return
        kind = self.doors.kindAt(self.number, a, *doorway)
        shut = self.doors.shut(self.number, a, *doorway)
        if a in self.doors.fights:  # (what its enemies kept shut, too: the fight does)
            shut = shut or repr(requirement) != repr(unmarked(requirement, True)) or kind == OPEN and repr(puzzle) != repr(unmarked(puzzle, True))
            requirement, puzzle = (None if rest is True else rest for rest in (unmarked(requirement, True), unmarked(puzzle, True)))
        requirement = need(requirement, self.r.bomb_wall if kind == BOMBABLE else None, puzzle if kind == OPEN else None,
                           None if not shut else self.fight(a) if a in self.doors.fights else self.kills[a])
        if self.doors.moves(self.number, *doorway):  # (those that are walls in this seed too: Leads looks at others with the same cut)
            assert self.arrive.setdefault((b, a), self[second]) is self[second], "two places at one doorway"
            self.moved.append((a, b, self[first], requirement))
            return
        if self.doors.walled(self.number, a, b):
            return
        if requirement is False:
            return
        if kind == NIGHTMARE:
            requirement = need(requirement, "NIGHTMARE_KEY%d" % self.number)
        if kind == KEY:
            self.locks.append((doorway, self[first], self[second], requirement, keys))
        else:
            self[first].connect(self[second], requirement, back=False)

    def fight(self, room):
        """What the boss or miniboss in this room takes (Insane Mode)"""
        return self.r.fight_requirements[self.doors.fights[room]]

    def __fights(self):
        """Insane Mode: all that is in a room with a fight, and each way in it, takes the fight (and nothing its own enemies took). What parted such a
        room is gone (fights.py ROOMS): its places lead to each other"""
        from logic.crossed import _places
        rooms = {place: {room} for place, room in self.at.items()}
        for room, places in self.room_places.items():
            for place in places:
                rooms.setdefault(place, set()).add(room)

        for room in self.doors.fights:
            for place, other in itertools.combinations(self.room_places.get(room, ()), 2):
                place.connect(other)

        def takes(place, requirement, other):
            fights = sorted(room for room in rooms.get(place, ()) if room in self.doors.fights) or \
                [item.room for item in other.items if item.room in self.doors.fights]
            requirement = unmarked(requirement, bool(fights))
            return need(*(self.fight(room) for room in dict.fromkeys(fights)), None if requirement is True else requirement)

        for place in _places(self):
            place.connections[:] = [(other, takes(place, requirement, other)) for other, requirement in place.connections]
        self.moved = [(a, b, place, unmarked(requirement, False)) for a, b, place, requirement in self.moved]  # (through has the fights' there)
        self.locks = [(which, place, other, takes(place, requirement, other), keys) for which, place, other, requirement, keys in self.locks]
        self.stairs = [tuple(unmarked(requirement, False) for requirement in both) for both in self.stairs]

    def room(self, room, *names):
        """The room is these places (way and through say it for theirs)"""
        for name in names:
            if self[name] not in self.room_places.setdefault(room, []):
                self.room_places[room].append(self[name])

    def lock(self, first, second, there=None, back=None, keys=0, keys_back=None):
        """A small key lock that no other door takes the place of (OTHER_LOCKS): a key block"""
        self.drop(first, second)
        for one, other, requirement, count in ((first, second, there, keys), (second, first, back, keys if keys_back is None else keys_back)):
            if requirement is not False:
                self.locks.append(((first, second), self[one], self[other], requirement, count))

    def done(self):
        """Once all the ways are there: the locks"""
        if self.number in self.doors.links:
            self.dungeon.cut = self  # (logic/crossed.py join, once the other dungeon is there)
            stairs = doorrando.DUNGEONS[self.number].STAIRS
            self.stairs = [self.drop(one[2], other[2]) for _, one, other in stairs]  # what they take: there, back
            for passage, _, _ in stairs:
                for room in passage or ():
                    self.room_places.pop(room, None)  # (join has them at the ends they have now)
            if self.doors.fights:
                self.__fights()
            return
        for place in seen_places(self.dungeon.entrance, self.number):
            self.noLocks(place)
        addLocks([self.dungeon.entrance], lambda place: place.dungeon == self.number, [(self.number, *lock) for lock in self.locks], self.original)

    @staticmethod
    def noLocks(place):
        for other, requirement in place.connections:
            if _KEY.search(repr(requirement)):
                raise AssertionError("a lock of the dungeon's own logic is left: %s > %s" % (place.name, other.name))


def addLocks(entrances, inside, locks, original=False):
    """The ways through the locks take small keys: 1 more than the other locks of that dungeon Link can use one on before, with every item.
    inside(place): only through these. locks: Cut.locks, with the dungeon of its keys before each"""
    ways_at = {}
    for number, which, first, second, _, _ in locks:
        ways_at.setdefault(first, []).append((number, which, second))

    def keysFor(lock):
        seen, count, todo = set(entrances), set(), list(entrances)
        while todo:
            place = todo.pop()
            ways = [other for other, _ in place.connections if inside(other)]
            for number, which, second in ways_at.get(place, ()):
                if (number, which) != lock:
                    if number == lock[0]:
                        count.add(which)
                    ways.append(second)
            for other in ways:
                if other not in seen:
                    seen.add(other)
                    todo.append(other)
        return len(count) + 1

    counts = {lock: keysFor(lock) for lock in dict.fromkeys(lock[:2] for lock in locks)}
    for number, which, first, second, requirement, keys in locks:
        first.connect(second, need(FOUND("KEY%d" % number, keys if original else counts[number, which]), requirement), back=False)
        first.same_lock = dict(getattr(first, "same_lock", {}))  # (logic/keyorder.py: one door, more than one way)
        first.same_lock[second] = (number,) + tuple(which)


def seen_places(start, number):
    todo, seen = [start], [start]
    while todo:
        for other, _ in todo.pop().connections:
            if other not in seen and other.dungeon == number:
                seen.append(other)
                todo.append(other)
    return seen


def cutDungeon(dungeon, number, options, world_setup, r):
    """At the end of a dungeon's own logic: its doors, if the seed has door rando"""
    if getattr(world_setup, "doors", None) and number in world_setup.doors.kinds:
        cut = Cut(dungeon, number, options, world_setup, r)
        doorrando.DUNGEONS[number].cut(cut, options, r)
        cut.done()


class Everything(dict):
    """Every item, but only the events (KeyLocation: a switch, a room cleared) and small keys that are put in"""
    def __init__(self, events, more):
        super().__init__(more)
        self.events = events

    def get(self, item, default=0):
        return super().get(item, default) if item in self.events else 99

    def __contains__(self, item):
        return self.get(item, 0) > 0


def reach(starts, inside, inventory, ways=None):
    """The places Link gets to from these, only through places that are inside(place). ways: {place: more connections}"""
    seen, waiting, more = set(), [(place, None) for place in starts], True
    while more:
        more, still = False, []
        for place, requirement in waiting:
            if place in seen or not inside(place):
                continue
            if requirement is None or (requirement in inventory if isinstance(requirement, str) else requirement.test(inventory)):
                seen.add(place)
                more = True
                still += place.connections
                if ways and place in ways:
                    still += ways[place]
                for item in place.items:
                    if type(item) is KeyLocation:
                        event = item.item or item.OPTIONS[0]
                        inventory[event] = super(Everything, inventory).get(event, 0) + 1
            else:
                still.append((place, requirement))
        waiting = still
    return seen


def _spots(start, events, key, keys, without=()):
    """How many checks of the dungeon Link gets to with every item (but those of without), but this many small keys"""
    seen = reach([start], lambda place: place.dungeon == start.dungeon, Everything(events | {key, key + "_USED", *without}, {key: keys} if keys else {}))
    return sum(type(item) is not KeyLocation for place in seen for item in place.items)


def keysFit(options, world_setup):
    """fits(dungeon, doors) for doorrando.pick: is there always a check in reach for the next small key, if they stay in their dungeon?
    For crossed dungeons: fits.leads(dungeons): logic/crossed.py Leads, and fits.crossed(doors): all of them, as the logic will have them"""
    import patches.enemizer
    import logic.crossed
    from logic import dungeon1, dungeon2, dungeon3, dungeon4, dungeon5, dungeon6, dungeon7, dungeon8, dungeonColor
    dungeons = (dungeonColor.DungeonColor, dungeon1.Dungeon1, dungeon2.Dungeon2, dungeon3.Dungeon3, dungeon4.Dungeon4, dungeon5.Dungeon5,
                dungeon6.Dungeon6, dungeon7.Dungeon7, dungeon8.Dungeon8)
    free = options.dungeon_keys in ("keysanity", "removed") or options.logic == "nologic"
    free_nightmare = options.nightmare_keys in ("keysanity", "removed") or options.logic == "nologic"
    r = RequirementsSettings(options)

    def build(number, doors, r=r):
        before, world_setup.doors = world_setup.doors, doors
        try:
            return dungeons[number](options, world_setup, markEnemies(patches.enemizer.dungeonRequirements(r, getattr(world_setup, "enemy_swaps", None), number), world_setup))
        finally:
            world_setup.doors = before

    def fits(number, doors):
        nightmare = doors.nightmare(number)
        if free and not nightmare:
            return True
        start = build(number, doors).entrance
        events = {item.item or item.OPTIONS[0] for place in seen_places(start, number) for item in place.items if type(item) is KeyLocation}
        key, locks = "KEY%d" % number, doors.locks(number)
        everything = _spots(start, events, key, locks)
        if nightmare:
            # its door has something behind it, and there is always a check for the next small key and for the nightmare key
            without = {"NIGHTMARE_KEY%d" % number}
            outside = _spots(start, events, key, locks, without)
            if outside == everything or not outside and not free_nightmare:
                return False
            keys, placed = 0 if free else 1 if options.keyrings and locks else locks, 0
            while placed < keys or without:
                have = locks if placed == keys else 0 if options.keyrings else placed
                count = _spots(start, events, key, have, () if free_nightmare else without)
                more = min(keys, max(placed, count - 1))  # (one is for the nightmare key)
                if more == placed:
                    if not without or count <= placed:
                        return placed == keys and free_nightmare
                    without = set()
                placed = more
            return True
        for keys in range(1 if options.keyrings else locks):
            count = _spots(start, events, key, keys)
            if count <= keys and count < everything:
                return False
        return True

    def crossed(doors):
        joined = {dungeon: build(dungeon, doors) for dungeon in doors.links}
        logic.crossed.join(joined, doors)
        chain = getattr(world_setup, "dungeon_chain", None)
        if chain and not logic.crossed.inChain([joined[number] for number in chain if number in joined]):
            return False
        return logic.crossed.fits(joined, doors, options)

    fits.crossed = crossed
    fits.leads = lambda dungeons: logic.crossed.Leads(lambda number, doors: build(number, doors, RequirementsSettings(options)), dungeons, options)
    return fits
