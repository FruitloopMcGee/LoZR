"""Door rando (doorrando.py) in the logic. Tail Cave has its rooms written out (logic/dungeon1.py). The others take their own logic as
it is (logic/dungeon2.py...) and cut it (logic/doors2.py...) at the doorways that can be another one: Cut.split makes two places of one that spans rooms
such a doorway is between, Cut.way puts the seed's door there. With the game's own doors all is as in the dungeon's own logic."""
import re

import doorrando
from logic.location import Location
from logic.requirements import *
from logic.doorkinds import KEY, BOMB, OPEN

_KEY = re.compile(r"\{(\d+)x(KEY\d)\}")
OWN = "OWN"


def need(*requirements):
    """All of these (None: nothing; False: never)"""
    if False in requirements:
        return False
    requirements = [requirement for requirement in requirements if requirement is not None]
    return AND(*requirements) if len(requirements) > 1 else requirements[0] if requirements else None


class Cut:
    original = False  # (tests: the key counts of the dungeon's own logic)

    def __init__(self, dungeon, number, options, world_setup, r):
        self.dungeon, self.number, self.doors, self.r, self.options = dungeon, number, world_setup.doors, r, options
        self.doorways = doorrando.DOORWAYS[number]
        self.places = {}  # name, or the nameId of a check in it ("0x120"): its Location
        todo, seen = [dungeon.entrance], {dungeon.entrance}
        while todo:
            place = todo.pop()
            if place.name:
                self.places[place.name] = place
            for item in place.items:
                self.places.setdefault(item.nameId, place)
            for other, _ in place.connections:
                if other not in seen and other.dungeon == number:
                    seen.add(other)
                    todo.append(other)
        self.kills = {}   # {a room of KILL_ROOMS: what beating its enemies takes}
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
        kind = self.doors.kind(self.number, *doorway)
        requirement = need(requirement, self.r.bomb_wall if kind == BOMB else None, puzzle if kind == OPEN else None,
                           self.kills[a] if self.doors.shut(self.number, a, *doorway) else None)
        if requirement is False:
            return
        if kind == KEY:
            self.locks.append((doorway, self[first], self[second], requirement, keys))
        else:
            self[first].connect(self[second], requirement, back=False)

    def lock(self, first, second, there=None, back=None, keys=0, keys_back=None):
        """A small key lock that no other door takes the place of (OTHER_LOCKS): a key block"""
        self.drop(first, second)
        for one, other, requirement, count in ((first, second, there, keys), (second, first, back, keys if keys_back is None else keys_back)):
            if requirement is not False:
                self.locks.append(((first, second), self[one], self[other], requirement, count))

    def __keysFor(self, which):
        """1 more than the other locks Link can use a key on before this one, with every item"""
        seen, count, todo = {self.dungeon.entrance}, set(), [self.dungeon.entrance]
        while todo:
            place = todo.pop()
            ways = [other for other, _ in place.connections if other.dungeon == self.number]
            for other, first, second, _, _ in self.locks:
                if other != which and first is place:
                    count.add(other)
                    ways.append(second)
            for other in ways:
                if other not in seen:
                    seen.add(other)
                    todo.append(other)
        return len(count) + 1

    def done(self):
        """Once all the ways are there: the locks"""
        for place in seen_places(self.dungeon.entrance, self.number):
            for other, requirement in place.connections:
                if _KEY.search(repr(requirement)):
                    raise AssertionError("a lock of the dungeon's own logic is left: %s > %s" % (place.name, other.name))
        counts = {which: self.__keysFor(which) for which, *_ in self.locks}
        for which, first, second, requirement, keys in self.locks:
            first.connect(second, need(FOUND("KEY%d" % self.number, keys if self.original else counts[which]), requirement), back=False)
            first.same_lock = dict(getattr(first, "same_lock", {}))  # (logic/keyorder.py: one door, more than one way)
            first.same_lock[second] = (self.number,) + tuple(which)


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
