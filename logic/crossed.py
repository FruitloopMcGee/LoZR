"""Crossed doors (crossed.py) in the logic. Each of the dungeons that swap rooms has its own logic, cut at the doorways that lead elsewhere
(logic/doors.py Cut). join makes one of them: each place is of the dungeon its room is in now (Location.dungeon: its locks take that
dungeon's small keys, its checks can hold that dungeon's items), and the doorways and stairs lead where the seed has them (new stairs: both
ways, they take nothing). With the setting's "stairs" they can lead from one dungeon into the other, so what is counted is counted from all
entrances, through all of them (when each dungeon is contained that is the same as from its own alone: nothing leads out of it)."""
import heapq
import re

import doorrando
from checkMetadata import CheckMetadata
from locations.keyLocation import KeyLocation
from locations.pot import DUNGEON_NAMES
from logic import enemies, pots
from logic.doorkinds import KEY, NIGHTMARE
from logic.doors import Everything, addLocks, need, reach
from logic.location import Location
from logic.requirements import AND

_OWN_ITEM = re.compile(r"\b(?:KEY|KEYRING|NIGHTMARE_KEY|STONE_BEAK|MAP|COMPASS)(\d)\b")


def join(dungeons, doors):
    """dungeons: {number: its logic (logic/dungeon3.py...)}, at least those in doors.links. All their places"""
    cuts = {number: dungeons[number].cut for number in doors.links}
    home = {place: number for number, cut in cuts.items() for place in _places(cut)}  # {place: the dungeon it is from}
    now = _dungeonsNow(cuts, home, doors)
    places = [place for place in home if place in now]
    for place in places:
        if place.dungeon is not None:
            place.dungeon = now[place]
            for item in place.items:
                if not isinstance(item, KeyLocation):
                    item.metadata = CheckMetadata(item.metadata.name, DUNGEON_NAMES[place.dungeon])

    for place in places:
        cut, here = cuts[home[place]], now[place]
        cut.noLocks(place)
        if here != home[place]:
            # the ways back to the entrance (TO_ENTRANCE) go to that of the dungeon it is in now
            place.connections[:] = [(cuts[here].dungeon.entrance if other is cut.dungeon.entrance else other, requirement) for other, requirement in place.connections]
            rename = lambda item: _OWN_ITEM.sub(lambda found: found[0][:-1] + str(here) if int(found[1]) == home[place] else found[0], item)
            for n, (other, requirement) in enumerate(place.connections):
                if requirement is not None and _OWN_ITEM.search(repr(requirement)):
                    place.connections[n] = (other, rename(requirement) if isinstance(requirement, str) else requirement.copyWithModifiedItemNames(rename))

    arrive = {end: place for cut in cuts.values() for end, place in cut.arrive.items()}
    locks = [(now[lock[1]], *lock) for cut in cuts.values() for lock in cut.locks]
    for number, cut in cuts.items():
        for a, b, place, requirement in cut.moved:
            if requirement is False:
                continue
            there = doors.across(number, a, b)
            if there is None:
                continue
            target = arrive[there]
            assert now[target] == now[place]
            kind = doors.kindAt(number, a, a, b)
            if kind == KEY:
                locks.append((now[place], doors.joint(number, a, b), place, target, requirement, 0))
            else:
                place.connect(target, need(requirement, "NIGHTMARE_KEY%d" % now[place] if kind == NIGHTMARE else None), back=False)
    # the stairs: a place of its own on the way, as two rooms can have another way too
    takes = [way for number in sorted(cuts) for way in cuts[number].stairs]
    for (passage, one, other), (there, back) in zip(doors.stairways(), takes):
        first, second = (cuts[number][name] for number, _, _, name in (one, other))
        assert now[first] == now[second] or not passage or doors.rooms[passage[0]] in (now[first], now[second])
        between = Location(dungeon=now[first])
        places.append(between)
        for place, requirement in ((first, back), (second, there)):
            place.connect(between, back=False)
            if requirement is not False:
                between.connect(place, requirement, back=False)
        if passage:
            for room, place in zip(passage, (first, second)):
                cuts[one[0]].room_places[room] = [place]
    for ends in _newStairs(cuts, doors):
        between = Location(dungeon=now[ends[0]])
        places.append(between)
        for place in ends:
            place.connect(between)
    addLocks([cut.dungeon.entrance for cut in cuts.values()], set(places).__contains__, locks)
    _indoorSwitches(places)

    # (logic/pots.py, logic/enemies.py: by room)
    for name in ("room_places", "spots_at", "spot_rooms"):
        everywhere = {}
        for number in cuts:
            everywhere.update(getattr(dungeons[number], name, {}))
        for number in cuts:
            setattr(dungeons[number], name, everywhere)
    for number in cuts:
        dungeons[number].places = [place for place in places if place.dungeon == number]
    return places


def _newStairs(cuts, doors):
    """The places at the two ends of the new stairs"""
    return [[cuts[number][name] for number, name in (doorrando.SPOTS[end] for end in ends)] for ends in doors.new_stairs]


def _indoorSwitches(places):
    """Each entrance sets the switch blocks back. A dungeon with two of them (stairs from another one) can have the switch at one and its
    blocks at the other: they take a way indoors from the switch to them, too"""
    switches = {item.OPTIONS[0]: place for place in places for item in place.items if type(item) is KeyLocation and item.OPTIONS[0].startswith("SWITCH")}
    for event, start in switches.items():
        # the ways that take the fewest things
        at = [place for place in places if any(other is start for other, _ in place.connections)]  # (the switch is a place of its own)
        takes, todo, order = {}, [(0, -n, place, ()) for n, place in enumerate(at, 1)], 0
        while todo:
            count, _, place, way = heapq.heappop(todo)
            if place in takes:
                continue
            takes[place] = way
            for other, requirement in place.connections:
                if other.dungeon is not None and other not in takes:
                    more = () if requirement is None else (requirement,)
                    order += 1
                    heapq.heappush(todo, (count + len(more), order, other, way + more))
        for place in places:
            for n, (other, requirement) in enumerate(place.connections):
                if requirement is not None and re.search(r"\b%s\b" % event, repr(requirement)):
                    assert place in takes  # (Leads: with every item there is one)
                    way = AND(event, *takes[place])
                    place.behind_locks = {*getattr(place, "behind_locks", ()), other}  # (logic/keyorder.py)
                    place.connections[n] = (other, way if requirement == event else requirement.copyWithModifiedItemNames(lambda item: way if item == event else item))


def _places(cut):
    """All the dungeon's places, in the same order each time. (Its doorways lead nowhere yet)"""
    places = [cut.dungeon.entrance, *cut.places.values()]
    for a, b, place, _ in cut.moved:
        places += [place, cut.arrive[a, b]]
    for _, first, second, _, _ in cut.locks:
        places += [first, second]
    todo = list(dict.fromkeys(places))
    seen = dict.fromkeys(todo)
    while todo:
        for other, _ in todo.pop().connections:
            if other not in seen and other.dungeon in (cut.number, None):
                seen[other] = None
                todo.append(other)
    return list(seen)


def _roomsOf(cuts, home):
    """{place: its rooms, and those of the places it has a way to (but for ways back to the entrance. Not the stairs')}"""
    group = {place: place for place in home}

    def of(place):
        while group[place] is not place:
            group[place] = place = group[group[place]]
        return place

    for place, number in home.items():
        back = cuts[number].dungeon.entrance if place.name in doorrando.DUNGEONS[number].TO_ENTRANCE else None
        for other, _ in place.connections:
            if other in group and other is not back:
                group[of(place)] = of(other)
    for cut in cuts.values():
        for _, first, second, _, _ in cut.locks:
            group[of(first)] = of(second)
    rooms = {}  # {a place of each group: the rooms in it}
    for cut in cuts.values():
        for room, names in cut.room_places.items():
            for place in names:
                rooms.setdefault(of(place), set()).add(room)
    for place in home:
        if place.dungeon is not None:
            rooms.setdefault(of(place), set()).update(item.room for item in place.items if item.room is not None)
    return {place: rooms.get(of(place), ()) for place in home}


def _dungeonsNow(cuts, home, doors):
    """{place: the dungeon it is in now}: that of its rooms (_roomsOf)"""
    now = {}
    for place, inside in _roomsOf(cuts, home).items():
        if inside:
            found = {doors.rooms.get(room) for room in inside}
            assert len(found) == 1 and None not in found, "%s: these rooms belong together: %s" % (place, ", ".join("%03X" % room for room in sorted(inside)))
            now[place] = next(iter(found))
        else:  # (door rando has no use for it: the ones of a room that keeps its key)
            assert not place.items and not place.connections, place
    return now


def addSpots(dungeon_obj, number, world_setup, r, requirements):
    """Pot and enemy sanity in a crossed dungeon: those of the rooms that are in it now. requirements(dungeon): with its enemy swaps, which
    stay with the rooms"""
    now = world_setup.doors.rooms
    pots.addDungeonPots(dungeon_obj, number, [pot[:4] + (now.get(pot[0], pot[4]),) + pot[5:] for pot in world_setup.pots], r)
    for home in world_setup.doors.links:
        enemies.addDungeonEnemies(dungeon_obj, number, [enemy[:5] + (number,) + enemy[6:] for enemy in world_setup.enemies
                                                        if enemy[5] == home and now[enemy[0]] == number], requirements(home))


class Leads:
    """A quick look at where doorways lead: does Link get to every check with every item and key?"""
    def __init__(self, dungeons):
        self.cuts = {number: dungeon.cut for number, dungeon in dungeons.items()}
        home = {place: number for number, cut in self.cuts.items() for place in _places(cut)}
        self.places = set(home)
        self.backs = []  # the ways back to the entrance: [(place, a room of it, what it takes)]. They go to that of the dungeon the room is in
        rooms = _roomsOf(self.cuts, home)
        for place, number in home.items():
            if place.name in doorrando.DUNGEONS[number].TO_ENTRANCE:
                entrance = self.cuts[number].dungeon.entrance
                self.backs += [(place, next(iter(rooms[place])), requirement) for other, requirement in place.connections if other is entrance]
                place.connections[:] = [way for way in place.connections if way[0] is not entrance]
        self.arrive = {end: place for cut in self.cuts.values() for end, place in cut.arrive.items()}
        self.events = {item.item or item.OPTIONS[0] for place in self.places for item in place.items if type(item) is KeyLocation}
        self.takes = [way for number in sorted(self.cuts) for way in self.cuts[number].stairs]
        self.all_places = {place for place in self.places if any(type(item) is not KeyLocation for item in place.items)}
        self.locks, self.switches = {}, []
        self.spots = [(spot, self.cuts[number][name]) for spot, (number, name) in doorrando.SPOTS.items() if number in self.cuts]
        for cut in self.cuts.values():
            self.all_places.update(place for places in cut.room_places.values() for place in places)
            self.all_places.update(cut[name] for _, *ends in doorrando.DUNGEONS[cut.number].STAIRS for _, _, name in ends)
            in_room = lambda room: {place for place in _places(cut) if any(item.room == room for item in place.items)}.union(cut.room_places.get(room, ()))
            for switch, rooms in doorrando.DUNGEONS[cut.number].SWITCHES:
                ends = in_room(switch), set().union(*map(in_room, rooms))
                assert all(ends)
                self.switches.append(ends)
            for _, first, second, requirement, _ in cut.locks:
                self.locks.setdefault(first, []).append((second, requirement))

    def look(self, doors):
        """(how many places nothing leads to, the spots (doorrando.SPOTS) in reach, and for each switch with no way indoors to its blocks
        those in reach of it: each entrance sets the blocks back)"""
        found, apart = self.__reach(doors, True), []
        missing = len(self.all_places - found)
        if not missing:
            for starts, ends in self.switches:
                there = self.__reach(doors, True, starts, lambda place: place in self.places and place.dungeon is not None)
                if not ends <= there:
                    apart.append(self.__spotsIn(there))
        return missing, self.__spotsIn(found), apart

    def __spotsIn(self, places):
        return {spot for spot, place in self.spots if place in places}

    def firstKeys(self, doors):
        """Is there a check for the first small key in each dungeon, before any lock?"""
        found = {doors.rooms[item.room] for place in self.__reach(doors, False) for item in place.items if type(item) is not KeyLocation and item.room in doors.rooms}
        return all(number in found or not doors.locks(number) for number in doors.links)

    def __reach(self, doors, locks, starts=None, inside=None):
        """Where he gets with every item (starts: from there, else from the entrances); locks: with every small key too, else none"""
        ways = {place: list(more) for place, more in self.locks.items()} if locks else {}
        for number, cut in self.cuts.items():
            for a, b, place, requirement in cut.moved:
                there = doors.across(number, a, b)
                if requirement is not False and there and (locks or doors.kindAt(number, a, a, b) != KEY):
                    ways.setdefault(place, []).append((self.arrive[there], requirement))
        for place, room, requirement in self.backs:
            ways.setdefault(place, []).append((self.cuts[doors.rooms[room]].dungeon.entrance, requirement))
        for (_, one, other), (there, back) in zip(doors.stairways(), self.takes):
            first, second = (self.cuts[number][name] for number, _, _, name in (one, other))
            ways.setdefault(first, []).append((second, there))
            ways.setdefault(second, []).append((first, back))
        for first, second in _newStairs(self.cuts, doors):
            ways.setdefault(first, []).append((second, None))
            ways.setdefault(second, []).append((first, None))
        return reach(starts or [cut.dungeon.entrance for cut in self.cuts.values()], inside or self.places.__contains__, Everything(self.events, {}), ways)


def fits(dungeons, doors, options):
    """Once joined: are all checks in reach from the entrances, with room in each dungeon for the items that stay in it, and is there always
    a free check for the next small key, and then for the nightmare key?"""
    places = [place for number in doors.links for place in dungeons[number].places]
    inside = {*places, *(other for place in places for other, _ in place.connections if other.dungeon is None)}.__contains__  # (over the mountain)
    entrances = [dungeons[number].entrance for number in doors.links]
    checks = {item: place.dungeon for place in places for item in place.items if type(item) is not KeyLocation}

    def places_with(keys, without=()):
        """Where he gets with every item (but those of without), but this many small keys: {dungeon: how many}"""
        keys = {"KEY%d" % number: count for number, count in keys.items()}
        inventory = Everything(events | set(keys) | {key + "_USED" for key in keys} | set(without), {key: count for key, count in keys.items() if count})
        return reach(entrances, inside, inventory)

    seen, todo = set(entrances), list(entrances)
    while todo:
        for other, _ in todo.pop().connections:
            if other not in seen and inside(other):
                seen.add(other)
                todo.append(other)
    if any(place not in seen for place in places if any(item in checks for item in place.items)):
        return False  # (rooms that nothing leads to)
    rooms = {place for number in doors.links for places in dungeons[number].room_places.values() for place in places}
    if options.logic == "nologic":
        return True
    events = {item.item or item.OPTIONS[0] for place in places for item in place.items if type(item) is KeyLocation}
    locks = {number: doors.locks(number) for number in doors.links}
    if not rooms | {place for place in places if any(item in checks for item in place.items)} <= places_with(locks):
        return False
    for item in checks:
        item.configure(options)
    stay = [name for name in ("dungeon_keys", "nightmare_keys", "dungeon_beaks", "dungeon_maps") if getattr(options, name) not in ("keysanity", "removed")]
    free = {number: [item for item, dungeon in checks.items() if dungeon == number and len(item.getOptions()) > 1] for number in locks}
    keys = {number: (1 if options.keyrings and count else count) if "dungeon_keys" in stay else 0 for number, count in locks.items()}
    all_nightmare = {number: "NIGHTMARE_KEY%d" % number for number in locks}
    nightmare = dict(all_nightmare) if "nightmare_keys" in stay else {}
    everything = {item for place in places_with(locks) for item in place.items if item in checks}
    for number, key in all_nightmare.items():
        if doors.nightmare(number):  # another door than the one before the boss: it has something behind it
            if everything == {item for place in places_with(locks, (key,)) for item in place.items if item in checks}:
                return False
    if any(len(free[number]) < keys[number] + len(stay) - ("dungeon_keys" in stay) + ("dungeon_maps" in stay) for number in locks):
        return False
    placed = {number: 0 for number in locks}
    while True:
        have = {number: count if placed[number] == keys[number] else 0 if options.keyrings else placed[number] for number, count in locks.items()}
        got = {item for place in places_with(have, nightmare.values()) for item in place.items if item in checks}
        count = {number: sum(item in got for item in free[number]) for number in locks}
        if placed == keys and not nightmare:
            return True
        more = {number: min(keys[number], max(placed[number], count[number] - ("nightmare_keys" in stay))) for number in locks}  # (one is for the nightmare key)
        if more == placed:
            found = [number for number in nightmare if count[number] > placed[number]]
            if not found:
                return False
            for number in found:
                del nightmare[number]
        placed = more
