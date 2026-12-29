"""Crossed doors (crossed.py) in the logic. Each of the dungeons that swap rooms has its own logic, cut at the doorways that lead elsewhere
(logic/doors.py Cut). join makes one of them: each place is of the dungeon its room is in now (Location.dungeon: its locks take that
dungeon's small keys, its checks can hold that dungeon's items), and the doorways and stairs lead where the seed has them (new stairs: both
ways, they take nothing). With the setting's "stairs" they can lead from one dungeon into the other, so what is counted is counted from all
entrances, through all of them (when each dungeon is contained that is the same as from its own alone: nothing leads out of it)."""
import heapq
import itertools
import re

import doorrando
from checkMetadata import CheckMetadata
from locations.bossFight import BossFight
from locations.keyLocation import KeyLocation
from locations.pot import DUNGEON_NAMES
from logic import enemies, pots
from logic.doorkinds import KEY, NIGHTMARE, OPEN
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
    takes, ways = [way for number in sorted(cuts) for way in cuts[number].stairs], []
    for (passage, one, other), (there, back) in zip(doors.stairways(), takes):
        first, second = (cuts[number][name] for number, _, _, name in (one, other))
        assert now[first] == now[second] or not passage or doors.rooms[passage[0]] in (now[first], now[second])
        between = Location(dungeon=now[first])
        places.append(between)
        ways.append((first, second))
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
        ways.append(ends)
        for place in ends:
            place.connect(between)
    groups = [list(cuts)] if any(now[one] != now[other] for one, other in ways) else [[number] for number in cuts]
    for numbers in groups:  # (contained: each on its own)
        inside = {place for place in places if now.get(place, place.dungeon) in numbers}
        addLocks([cuts[number].dungeon.entrance for number in numbers], inside.__contains__, [lock for lock in locks if lock[0] in numbers])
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


KEY_COST = 100  # (of a way that takes a key: more than all others together)


def _indoorSwitches(places):
    """Each entrance sets the switch blocks back. A dungeon with two of them (stairs from another one) can have the switch at one and its
    blocks at the other: they take a way indoors from the switch to them, too"""
    switches = {item.OPTIONS[0]: place for place in places for item in place.items if type(item) is KeyLocation and item.OPTIONS[0].startswith("SWITCH")}
    if not switches:
        return
    cost, uses = {None: 0}, {event: {} for event in switches}  # {a requirement: what it costs}, {event: {(place, the number of its way that takes it)}}
    find = re.compile(r"\b(?:%s)\b" % "|".join(switches))

    def note(place, n):
        for event in find.findall(repr(place.connections[n][1])):
            uses[event][place, n] = True

    for place in places:
        for n, (_, requirement) in enumerate(place.connections):
            if requirement is not None:
                note(place, n)
    for event, start in switches.items():
        if not uses[event]:
            continue
        # the ways that take the fewest keys, and then the fewest things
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
                    if requirement not in cost:
                        cost[requirement] = KEY_COST if "KEY" in repr(requirement) else 1
                    order += 1
                    heapq.heappush(todo, (count + cost[requirement], order, other, way + more))
        for place, n in uses[event]:
            assert place in takes  # (Leads: with every item there is one)
            other, requirement = place.connections[n]
            way = AND(event, *takes[place])
            place.behind_locks = {*getattr(place, "behind_locks", ()), other}  # (logic/keyorder.py)
            place.connections[n] = (other, way if requirement == event else requirement.copyWithModifiedItemNames(lambda item: way if item == event else item))
            note(place, n)


def _places(cut):
    """All the dungeon's places, in the same order each time. (Its doorways lead nowhere yet)"""
    places = [cut.dungeon.entrance, *cut.places.values()]
    for a, b, place, _ in cut.moved:
        places += [place, cut.arrive[a, b]]
    for _, first, second, _, _ in cut.locks:
        places += [first, second]
    for _, _, first, second, _, _ in cut.passes:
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
        for a, b, first, second, _, _ in cut.passes:
            if not cut.doors.moves(cut.number, a, b) and not cut.doors.walled(cut.number, a, b):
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


def inChain(dungeons):
    """Dungeon chain: Link starts in the first of these dungeons, and only the last room of each (final_room) leads into the next. With stairs into
    other dungeons: does he get everywhere like that?"""
    todo, onward = [dungeons[0].entrance], {}
    for dungeon, after in zip(dungeons, dungeons[1:]):
        onward[dungeon.final_room], onward[after.entrance] = after.entrance, dungeon.final_room
    seen = set(todo)
    while todo:
        place = todo.pop()
        for other in [other for other, _ in place.connections] + ([onward[place]] if place in onward else []):
            if other not in seen:
                seen.add(other)
                todo.append(other)
    return all(place in seen for dungeon in dungeons for place in dungeon.places if place.items or place is dungeon.final_room)


def addSpots(dungeon_obj, number, world_setup, r, requirements):
    """Pot and enemy sanity in a crossed dungeon: those of the rooms that are in it now. requirements(dungeon): with its enemy swaps, which
    stay with the rooms. And the bosses with an item (Insane Mode, fights.py)"""
    from patches.bossfights import bossItems
    now = world_setup.doors.rooms
    pots.addDungeonPots(dungeon_obj, number, [pot[:4] + (now.get(pot[0], pot[4]),) + pot[5:] for pot in world_setup.pots], r)
    for home in world_setup.doors.links:
        enemies.addDungeonEnemies(dungeon_obj, number, [enemy[:5] + (number,) + enemy[6:] for enemy in world_setup.enemies
                                                        if enemy[5] == home and now[enemy[0]] == number], requirements(home))
    for room, boss, index in bossItems(world_setup):
        if now[room] == number:
            place = Location(dungeon=number).add(BossFight(room, boss, index, number))
            for at in dict.fromkeys(dungeon_obj.room_places[room]):
                at.connect(place, r.fight_requirements[boss], back=False)


NEVER = ()
_NIGHTMARE = "NIGHTMARE_KEY"  # (in _Part: that of the dungeon the place is in now)


def _both(takes, more):
    """What two things take together (see Leads)"""
    if takes is None or more is None:
        return more if takes is None else takes
    return tuple(dict.fromkeys(one | other for one in takes for other in more))


class _Part:
    """A crossed dungeon's own logic in Leads, before anything is known of the seed's doors. By room: {room: [...]}"""
    def __init__(self, leads, number, cut):
        names = {item.item or item.OPTIONS[0] for place in _places(cut) for item in place.items if type(item) is KeyLocation} | {_NIGHTMARE + str(number)}
        find, known = re.compile(r"(?:(\d+)x)?(?<![A-Z0-9_])(%s)(?![A-Z0-9_])" % "|".join(sorted(names, key=len, reverse=True))), {}
        counted = names | {name + "_USED" for name in names}  # (FOUND asks for both)
        every = Everything(counted, {})

        def takes(requirement):
            if requirement is None or requirement is True:
                return None
            if requirement is False:
                return NEVER
            test = (lambda have: requirement in have) if isinstance(requirement, str) else requirement.test
            if test(every):
                return None
            text = repr(requirement)
            if text not in known:
                events, found = sorted({(name, int(count or 1)) for count, name in find.findall(text)}), []
                for size in range(1, len(events) + 1):
                    for some in itertools.combinations(events, size):
                        if not any(less <= set(some) for less in found) and test(Everything(counted, dict(some))):
                            found.append(frozenset(some))
                known[text] = tuple(frozenset((_NIGHTMARE, 1) if name.startswith(_NIGHTMARE) else (name, count) for name, count in some) for some in found)
            return known[text]

        module, entrance = doorrando.DUNGEONS[number], cut.dungeon.entrance
        home = {place: number for place in _places(cut)}
        rooms = {place: next(iter(inside)) for place, inside in _roomsOf({number: cut}, home).items() if inside}
        first = len(leads.static)
        ids = {place: first + n for n, place in enumerate(rooms)}
        self.entrance = ids[entrance]
        self.places = {name: ids[place] for name, place in cut.places.items() if place in ids}
        self.own, self.backs, self.locks, self.passes, self.needed, self.look, self.spots = {}, {}, {}, {}, {}, {}, {}
        self.switch_at = {}  # {the event of a switch: (its place, those beside it)}
        for place, room in rooms.items():
            static = []
            for other, requirement in place.connections:
                if other not in ids:
                    continue
                way = takes(requirement)
                if way == NEVER:
                    continue
                if other is entrance and place.name in module.TO_ENTRANCE:
                    self.backs.setdefault(room, []).append((ids[place], way, requirement is not None))
                elif way and any(event.startswith(("SWITCH", _NIGHTMARE)) for some in way for event, _ in some):
                    self.own.setdefault(room, []).append((ids[place], ids[other], way))
                else:
                    static.append((ids[other], way, requirement is not None))
            leads.static.append(static)
            events = [item.item or item.OPTIONS[0] for item in place.items if type(item) is KeyLocation]
            checks = [item for item in place.items if type(item) is not KeyLocation]
            leads.gives.append(events)
            leads.outside.append(place.dungeon is None)
            for event in events:
                if event.startswith("SWITCH"):
                    self.switch_at[event] = ids[place], [ids[other] for other in rooms if any(way[0] is place for way in other.connections)]
            for item in checks:
                item.configure(leads.options)
            leads.checks.append(len(checks))
            leads.free.append(sum(len(item.getOptions()) > 1 for item in checks))
            if checks and place.dungeon is not None:
                self.needed.setdefault(room, []).append(ids[place])
        in_room = lambda room: {ids[place] for place in rooms if any(item.room == room for item in place.items)}.union(ids[place] for place in cut.room_places.get(room, ()))
        look = {ids[place] for places in cut.room_places.values() for place in places} | {ids[cut[end[2]]] for _, *ends in module.STAIRS for end in ends}
        for place, room in rooms.items():
            if ids[place] in look or leads.checks[ids[place]]:
                self.look.setdefault(room, []).append(ids[place])
        self.switches = [(switch, in_room(switch), set().union(*map(in_room, behind))) for switch, behind in module.SWITCHES]
        assert all(starts and ends for _, starts, ends in self.switches)
        for a, b, place, other, requirement, puzzle in cut.passes:
            way = takes(requirement)
            if way != NEVER and not ((a, b) in module.WALLS or (b, a) in module.WALLS):
                self.passes.setdefault(a, []).append((b, ids[place], ids[other], way, takes(puzzle), requirement is not None, cut.doors.moves(number, a, b)))
        self.arrive = {end: ids[place] for end, place in cut.arrive.items()}
        for which, place, other, requirement, _ in cut.locks:
            self.locks.setdefault(rooms[place], []).append((ids[place], ids[other], takes(requirement), which))
        self.stairs = [[(takes(requirement), requirement is not None) for requirement in both] for both in cut.stairs]
        for room, spots in getattr(module, "SPOTS", {}).items():
            self.spots[room] = [((room, x, y), self.places[name]) for x, y, name in spots]
        self.kills = {room: takes(cut.kills[room]) for room in module.KILL_ROOMS if room in cut.kills}
        self.bomb = takes(cut.r.bomb_wall)


class Leads:
    """The logic of the crossed dungeons for the picker, which asks much more often than join could answer: their places are numbers, and what
    a way takes is worked out once. Link has every item, so only the events (KeyLocation: a switch, a room cleared), the small keys and the
    nightmare keys are left. It is asked about plans (crossed.Plan): each is a dungeon with all that is in it now.

    What a way takes: None: nothing. NEVER. Else any of these: frozensets of (event, how often it takes it)"""
    def __init__(self, build, dungeons, options):
        """build(dungeon, doors): its logic (logic/doors.py keysFit)"""
        self.build, self.dungeons, self.options = build, dungeons, options
        self.static = []       # by place: [(place, what it takes, does it take anything (items, too))]: the ways that are always there
        self.gives = []        # the events there
        self.outside = []      # is it outdoors? (over the mountain)
        self.checks, self.free = [], []  # how many checks are there, and how many of them any item can be at
        self.home = {room: number for number in dungeons for room in doorrando.roomsOf(number)}  # {room: the dungeon it is from}
        self.halves = {}       # {(room, the room behind the doorway in the game): (the dungeon it is from, its number in DOORWAYS, is it the first room?)}
        for number in dungeons:
            for n, (a, b, *_) in enumerate(doorrando.DOORWAYS[number]):
                self.halves[a, b], self.halves[b, a] = (number, n, True), (number, n, False)
        self.__parts = {}
        # (the way to every room is there without glitches, whatever the logic)
        self.level = options.logic
        self.sure = "hard" if self.level in ("glitched", "hell") else self.level
        self.free_in = {}      # {room: how many checks there any item can be at}
        for number in dungeons:
            for room, places in self.__part(number, self.level).needed.items():
                self.free_in[room] = sum(self.free[place] for place in places)
        # the items that stay in their dungeon, besides the small keys
        self.stay = [name for name in ("dungeon_keys", "nightmare_keys", "dungeon_beaks", "dungeon_maps") if getattr(options, name) not in ("keysanity", "removed")]
        self.others = len(self.stay) - ("dungeon_keys" in self.stay) + ("dungeon_maps" in self.stay)

    def __part(self, number, level, kinds=()):
        """The dungeon's places. kinds: ((doorway, kind), ...) of the doorways that its cut asks for itself, those that are not open"""
        if (number, level, kinds) not in self.__parts:
            doors = doorrando.AnyDoors(self.dungeons, dict(kinds))
            before, self.options.logic = self.options.logic, level
            try:
                part = _Part(self, number, self.build(number, doors).cut)
            finally:
                self.options.logic = before
            part.asks = [doorway for doorway in doors.asked if doorway in self.halves]
            self.__parts[number, level, kinds] = part
        return self.__parts[number, level, kinds]

    def __partsFor(self, plans, any_doors):
        """{dungeon: its _Part}, for all rooms of the plans"""
        level, parts = self.sure if any_doors else self.level, {}
        for number in dict.fromkeys([*(self.home[room] for plan in plans for room in plan.rooms), *(plan.number for plan in plans)]):
            parts[number] = self.__part(number, level)
            if parts[number].asks and not any_doors:
                kinds = [(doorway, next((plan.kinds.get(self.halves[doorway][:2], OPEN) for plan in plans if self.halves[doorway][:2] in plan.kinds), OPEN))
                         for doorway in parts[number].asks]
                parts[number] = self.__part(number, level, tuple(entry for entry in kinds if entry[1] != OPEN))
        return parts

    def __ways(self, plans, parts, any_doors):
        """{place: [(place, what it takes, the locks on it, does it take anything)]}: all but the static ones. A lock: (the dungeon it is in, which)"""
        ways = {}

        def add(place, other, takes, locks, anything):
            if takes != NEVER:
                ways.setdefault(place, []).append((other, takes, locks, anything))

        for plan in plans:
            nightmare = _NIGHTMARE + str(plan.number), 1
            moved_nightmare = NIGHTMARE in plan.kinds.values()  # (the door before the boss takes no key then: requirements.bossDoor)
            entrance = parts[plan.number].entrance
            for room in plan.rooms:
                part = parts[self.home[room]]
                for place, other, takes in part.own.get(room, ()):
                    for some in takes:
                        some = frozenset(nightmare if event[0] == _NIGHTMARE else event for event in some if event[0] != _NIGHTMARE or not moved_nightmare)
                        add(place, other, (some,) if some else None, (), True)
                for place, takes, anything in part.backs.get(room, ()):
                    add(place, entrance, takes, (), anything)
                for place, other, takes, which in part.locks.get(room, ()):
                    add(place, other, takes, ((plan.number, (self.home[room], which)),), True)
                for behind, place, other, takes, puzzle, anything, moved in part.passes.get(room, ()):
                    joint = room, behind
                    if moved:
                        there = plan.across.get(joint)
                        if there is None:
                            continue
                        other = parts[self.home[there[0]]].arrive[there]
                    if any_doors:
                        add(place, other, _both(takes, puzzle), (), anything or puzzle is not None)
                        continue
                    where = self.halves[joint]
                    if moved and not where[2]:  # (the first room's doorway has the door)
                        where = self.halves[there]
                    kind = plan.kinds.get(where[:2], OPEN)
                    if kind == OPEN:
                        takes = _both(takes, puzzle)
                        if room in plan.shut:
                            takes = _both(takes, part.kills[room])
                    elif kind == NIGHTMARE:
                        takes = _both(takes, (frozenset((nightmare,)),))
                    elif kind != KEY:
                        takes = _both(takes, part.bomb)
                    add(place, other, takes, ((plan.number, where[:2]),) if kind == KEY else (), anything or kind != OPEN or puzzle is not None or room in plan.shut)
            for n, one, other in plan.stairs:
                there, back = self.__stairs(n, any_doors)
                first, second = (parts[number].places[name] for number, _, _, name in (one, other))
                add(first, second, there[0], (), there[1])
                add(second, first, back[0], (), back[1])
            for ends in plan.new:
                first, second = (parts[number].places[name] for number, name in (doorrando.SPOTS[end] for end in ends))
                add(first, second, None, (), False)
                add(second, first, None, (), False)
        return ways

    def __stairs(self, n, any_doors):
        """What this pair of stairs takes (Cut.stairs): that stays with the pair, whatever its ends are"""
        for number in sorted(self.dungeons):
            stairs = self.__part(number, self.sure if any_doors else self.level).stairs
            if n < len(stairs):
                return stairs[n]
            n -= len(stairs)

    def __reach(self, starts, ways, have, counts=None, keys=None, indoors=False):
        """The places Link gets to with these events and nightmare keys ((name, how many)). counts: {lock: how many small keys it takes}, keys:
        {dungeon: how many he has}. Without them every lock is open"""
        static, gives = self.static, self.gives
        seen, have, todo, waiting, found = set(starts), set(have), list(starts), [], {}
        while True:
            while todo:
                at = todo.pop()
                if indoors and self.outside[at]:
                    continue
                for event in gives[at]:
                    found[event] = found.get(event, 0) + 1
                    have.add((event, found[event]))
                for other, takes, _ in static[at]:
                    if other not in seen:
                        if takes is None or any(some <= have for some in takes):
                            seen.add(other)
                            todo.append(other)
                        else:
                            waiting.append((other, takes))
                for other, takes, locks, _ in ways.get(at, ()):
                    if other not in seen and not (locks and counts is not None and any(counts[lock] > keys[lock[0]] for lock in locks)):
                        if takes is None or any(some <= have for some in takes):
                            seen.add(other)
                            todo.append(other)
                        else:
                            waiting.append((other, takes))
            still = []
            for other, takes in waiting:
                if other not in seen:
                    if any(some <= have for some in takes):
                        seen.add(other)
                        todo.append(other)
                    else:
                        still.append((other, takes))
            if not todo:
                return seen
            waiting = still

    @staticmethod
    def __nightmare(plans):
        return {(_NIGHTMARE + str(plan.number), 1) for plan in plans}

    def look(self, plans):
        """Where the ways of these plans lead, with doors of any kind: (the rooms with places that nothing leads to, each as
        often as it has some, the spots (doorrando.SPOTS) in reach, and for each switch with no way indoors to its blocks those in reach of it: each entrance sets the blocks back)"""
        parts = self.__partsFor(plans, True)
        ways = self.__ways(plans, parts, True)
        rooms = [(room, parts[self.home[room]]) for plan in plans for room in plan.rooms]
        found = self.__reach([parts[plan.number].entrance for plan in plans], ways, self.__nightmare(plans))
        missing, apart = [room for room, part in rooms for place in part.look.get(room, ()) if place not in found], []
        spots = lambda found: {spot for room, part in rooms for spot, place in part.spots.get(room, ()) if place in found}
        if not missing:
            for room, part in rooms:
                for switch, starts, ends in part.switches:
                    if switch == room:
                        there = self.__reach(starts, ways, self.__nightmare(plans), indoors=True)
                        if not ends <= there:
                            apart.append(spots(there))
        return missing, spots(found), apart

    def fits(self, plans):
        """Are all checks in reach from the entrances, with room in each dungeon for the items that stay in it, and is there always a free check
        for the next small key, and then for the nightmare key? The dungeons where not (none: it fits). As fits below"""
        parts = self.__partsFor(plans, False)
        ways = self.__ways(plans, parts, False)
        numbers, starts = [plan.number for plan in plans], [parts[plan.number].entrance for plan in plans]
        needed = {plan.number: [place for room in plan.rooms for place in parts[self.home[room]].needed.get(room, ())] for plan in plans}
        locks = {number: set() for number in numbers}
        for entries in ways.values():
            for _, _, on_it, _ in entries:
                for number, which in on_it:
                    locks[number].add((number, which))
        for plan in plans:
            assert len(locks[plan.number]) == plan.locks(), (plan.number, locks[plan.number], plan.locks())
        free = lambda number, found: sum(self.free[place] for place in needed[number] if place in found)
        if self.options.logic == "nologic":
            found = self.__flood(starts, ways)
            return [number for number in numbers if any(place not in found for place in needed[number])]
        counts = {lock: 1 + self.__locksBefore(lock, starts, ways) for number in numbers for lock in locks[number]}
        if not self.__indoorSwitches(plans, parts, ways):
            return numbers
        nightmare, most = self.__nightmare(plans), {number: len(locks[number]) for number in numbers}
        every = self.__reach(starts, ways, nightmare)
        looked = {plan.number: [place for room in plan.rooms for place in parts[self.home[room]].look.get(room, ())] for plan in plans}
        wrong = [number for number in numbers if any(place not in every for place in looked[number])]
        keys = {number: (min(count, 1) if self.options.keyrings else count) if "dungeon_keys" in self.stay else 0 for number, count in most.items()}
        wrong += [number for number in numbers if free(number, every) < keys[number] + self.others and number not in wrong]
        for plan in plans:
            if NIGHTMARE in plan.kinds.values() and plan.number not in wrong:  # another door than the one before the boss: it has something behind it
                without = self.__reach(starts, ways, nightmare - {(_NIGHTMARE + str(plan.number), 1)})
                if all(place in without for number in numbers for place in needed[number]):
                    wrong.append(plan.number)
        if wrong:
            return wrong
        held = nightmare if "nightmare_keys" in self.stay else set()
        placed = dict.fromkeys(numbers, 0)
        while True:
            if placed == keys and not held:
                return []
            have = {number: most[number] if placed[number] == keys[number] else 0 if self.options.keyrings else placed[number] for number in numbers}
            found = self.__reach(starts, ways, nightmare - held, counts, have)
            count = {number: free(number, found) for number in numbers}
            more = {number: min(keys[number], max(placed[number], count[number] - ("nightmare_keys" in self.stay))) for number in numbers}  # (one is for the nightmare key)
            if more == placed:
                there = {(_NIGHTMARE + str(number), 1) for number in numbers if count[number] > placed[number]} & held
                if not there:
                    return [number for number in numbers if placed[number] < keys[number] or (_NIGHTMARE + str(number), 1) in held]
                held = held - there
            placed = more

    def __flood(self, starts, ways, lock=None):
        """The places the ways lead to, whatever they take. lock: but not through this one"""
        static, seen, todo = self.static, set(starts), list(starts)
        while todo:
            at = todo.pop()
            for way in static[at]:
                if way[0] not in seen:
                    seen.add(way[0])
                    todo.append(way[0])
            for way in ways.get(at, ()):
                if way[0] not in seen and lock not in way[2]:
                    seen.add(way[0])
                    todo.append(way[0])
        return seen

    def __locksBefore(self, lock, starts, ways):
        """How many other locks of its dungeon Link can use a key on before this one (addLocks)"""
        found = self.__flood(starts, ways, lock)
        return len({other for place in found if place in ways for way in ways[place] for other in way[2] if other[0] == lock[0]} - {lock})

    def __indoorSwitches(self, plans, parts, ways):
        """_indoorSwitches: the ways that take a switch take the way from it, too. False: there is none"""
        uses = {}  # {event: [(place, number of the way)]}
        for place, entries in ways.items():
            for n, (_, takes, _, _) in enumerate(entries):
                for event, _ in next(iter(takes or ()), ()):
                    if event.startswith("SWITCH"):
                        uses.setdefault(event, []).append((place, n))
        for event, places in uses.items():
            start, beside = next(part.switch_at[event] for part in parts.values() if event in part.switch_at)
            way_to, todo, order = {}, [(0, -n, place, None, ()) for n, place in enumerate(beside, 1)], 0
            while todo:
                count, _, at, takes, locks = heapq.heappop(todo)
                if at in way_to:
                    continue
                way_to[at] = takes, locks
                for other, more, anything in self.static[at]:
                    if other not in way_to and not self.outside[other]:
                        order += 1
                        heapq.heappush(todo, (count + anything, order, other, _both(takes, more), locks))
                for other, more, on_it, anything in ways.get(at, ()):
                    if other not in way_to and not self.outside[other]:
                        order += 1
                        key = on_it or more and any(event.startswith(_NIGHTMARE) for some in more for event, _ in some)
                        heapq.heappush(todo, (count + (KEY_COST if key else anything), order, other, _both(takes, more), locks + on_it))
            for place, n in places:
                if place not in way_to:
                    return False
                other, takes, locks, _ = ways[place][n]
                ways[place][n] = other, _both(takes, way_to[place][0]), locks + way_to[place][1], True
        return True


def fits(dungeons, doors, options):
    """Once joined (Leads.fits says it before, much sooner): are all checks in reach from the entrances, with room in each dungeon for the items that stay in it, and is there always
    a free check for the next small key, and then for the nightmare key?"""
    places = [place for number in doors.links for place in dungeons[number].places]
    inside = {*places, *(other for place in places for other, _ in place.connections if other.dungeon is None)}.__contains__  # (over the mountain)
    entrances = [dungeons[number].entrance for number in doors.links]
    checks = {item: place.dungeon for place in places for item in place.items if type(item) is not KeyLocation}

    def places_with(keys, without=()):
        """Where he gets with every item (but those of without), but this many small keys: {dungeon: how many}"""
        keys = {"KEY%d" % number: count for number, count in keys.items()}
        names = events | set(keys)
        inventory = Everything(names | {name + "_USED" for name in names} | set(without), {key: count for key, count in keys.items() if count})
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
