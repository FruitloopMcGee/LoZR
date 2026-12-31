"""Walks the dungeons of a finished seed with Crossed doors, tile by tile, without asking the logic.

It reads the ROM (maps, room tiles, warps, new stairs) and builds a graph: which tile leads to which, and what that takes.
places.py has the few things that tiles don't show. It is optimistic: enemies, shutters and puzzles cost nothing.
"""
import collections

import doorrando
import patches.crossed
import patches.doors
import patches.stairs
from places import BLOCKED, CROSSROADS, FEATHER, HOOKSHOT, LAST_ROOM, MOUNTAIN, PORTALS, SOLID, START, STEPS, STRAIGHT, TOWER_AFTER
from roomEditor import ObjectWarp, RoomEditor

# Objects that can be lifted, pushed, opened or broken, and doors of all kinds
MOVABLE = {0x08, 0x09, 0x0A, 0x0B, 0x0C, 0x20, *range(0x2D, 0x4B), 0x4F, 0x8C, 0x8E, 0x9F, 0xA0, 0xA4, 0xA5, 0xA7, 0xA9, 0xAA,
           0xB1, 0xB2, 0xB6, 0xB7, 0xB8, 0xB9, 0xBF, 0xCF, 0xDB, 0xDC, 0xDD, 0xDE}
KEY_DOORS = range(0x2D, 0x35)
STAIRS = {0xA2, 0xA3, 0xBE, 0xBF, 0xCB}
KEY_BLOCK, CRYSTAL, BOMB_BLOCK, POTS, PIT_WARP, BUTTON_FLOOR = 0xDE, 0xDD, 0xA9, (0x20, 0x8E), 0x1C, 0x06
SWITCH_BLOCKS = (0xDB, 0xDC)
SWITCH_ENTITY = 0x66
UP, DOWN, LEFT, RIGHT = (0, -1), (0, 1), (-1, 0), (1, 0)
LEDGE = {UP: 0x22, DOWN: 0x21, RIGHT: 0x23, LEFT: 0x24}  # Link jumps off these that way
RAIL = {0x10: (RIGHT,), 0x11: (LEFT,), 0x12: (UP,), 0x13: (DOWN,), 0x14: (DOWN, RIGHT), 0x15: (DOWN, LEFT), 0x16: (UP, RIGHT), 0x17: (UP, LEFT),
        0x93: (), 0x94: (), 0x95: (), 0x96: ()}  # a rail on these sides of the tile
# How Link walks on a tile (bank 8, by object)
PHYSICS, PHYSICS_COLOR = 0x0BD4, 0x0CD4
DEEP_WATER, GAPS, BOMB_WALLS, BOSS_DOOR = 0x07, (0x07, 0x0B, 0x50, 0x51), (0x99, 0x9A, 0x9B, 0x9C), 0x98
HITS_A_SWITCH = tuple(frozenset((item,)) for item in ("SWORD", "BOMB", "BOW", "MAGIC_ROD", "BOOMERANG", "HOOKSHOT", "MAGIC_POWDER", "POWER_BRACELET"))
ENTRANCE_ROOMS = {room for room, _ in START.values()}
ROOF, TOWER_TOP = 0x2F8, 0x222
FISH_ROOMS = (0x1EF, 0x1FF)
BOSS_VIEWS = {0x1EF, 0x1FF, 0x2E8, 0x2F8, 0x11A, 0x11B}  # side-view rooms of bosses, only in use with that boss

# What a step takes: any one of the sets of items (None: no items), a lock, the dungeon whose nightmare key it takes, the one whose
# boss door it is
Need = collections.namedtuple("Need", "items lock nightmare boss", defaults=(None, None, None, None))


# (Dungeon chain) back out of a dungeon's entrance, into the last room of the one before: takes nothing. The logic does not count the
# locks Link could get to from there (keysFor)
BACK_OUT = Need((frozenset(),))


def _items(*ways):
    return tuple(frozenset(way) for way in ways)


def _both(ways, others):
    return tuple(a | b for a in ways for b in others) if others else ways


class Rooms:
    """The rooms as they are in the ROM. at: {room: (map, cell)}, cell: the other way round, tiles: {room: 80 objects},
    free: {room: [can Link be on it?]}, side: the side-view rooms, stairs: {tile: tile}, the new ones"""
    def __init__(self, rom, doors):
        self.rom, self.at, self.cell = rom, {}, {}
        self.tiles, self.free, self.warp, self.stairs = {}, {}, {}, {}
        for number, layout in patches.crossed.readLayouts(rom).items():
            for cell, room in enumerate(layout):
                if room:
                    assert room not in self.at, "room %03X is there twice" % room
                    self.at[room], self.cell[number, cell] = (number, cell), room
        for ends in patches.stairs.readStairs(rom):
            a, b = [(room, x + y * 10) for room, x, y in ends]
            self.stairs[a], self.stairs[b] = b, a
        for room in [*self.at, *(after for before, after in TOWER_AFTER.items() if before in self.at)]:
            self._read(room)
        self.nightmare = self._nightmareDoors(doors)
        for room, tile in self.nightmare:
            self.tiles[room][tile], self.free[room][tile] = 0x43, True
        self.side = {room for room in self.at if room not in (0x2E8, 0x2F8) and any(warp and warp.warp_type == 2 and warp.room == room for warp in self.warp.values())}
        self.side |= {0x1FF} & set(self.at)
        # With shuffled bosses the Evil Eagle's roof can be on another dungeon: then no steps join it and the tower
        roof = self.warp.get(ROOF)
        away = roof is None or roof.room != TOWER_AFTER[0x227]
        self.steps = {place: [other for other in others if not (away and (ROOF, TOWER_TOP) in ((place[0], other[0]), (other[0], place[0])))]
                      for place, others in STEPS.items()}

    def physics(self, room, obj):
        return self.rom.banks[0x08][(PHYSICS_COLOR if 0x300 <= room < 0x400 else PHYSICS) + obj]

    def _read(self, room):
        editor = RoomEditor(self.rom, room)
        self.tiles[room] = editor.getTileArray()
        self.warp[room] = next((obj for obj in editor.objects if isinstance(obj, ObjectWarp)), None)

        def free(tile, obj):
            if obj in SOLID.get(room, ()) or (room, tile) in BLOCKED or obj == 0x03:
                return False
            physics = self.physics(room, obj)
            return obj in MOVABLE or obj in RAIL or not (physics in (0x01, 0x10, 0x60, 0xFE, 0xFF) or physics & 0xF0 in (0x80, 0x90, 0xD0))
        self.free[room] = [free(tile, obj) for tile, obj in enumerate(self.tiles[room])]

    @staticmethod
    def _nightmareDoors(doors):
        """The tiles of nightmare doors that are not before the boss: they look like small key doors in the ROM"""
        tiles = set()
        for home, kinds in doors.kinds.items():
            for (a, b, way, first, _, _), kind in zip(doorrando.DOORWAYS[home], kinds):
                if kind != "nightmare" or doors.walled(home, a, b):
                    continue
                there, other = doors.across(home, a, b)
                second = next(doorway[4] for doorway in doorrando.DOORWAYS[doorrando.HOME[there]] if doorway[:2] == (other, there))
                if way == "h":
                    tiles |= {(a, first * 10 + 9), (a, first * 10 + 19), (there, second * 10), (there, second * 10 + 10)}
                else:
                    tiles |= {(a, first + 70), (a, first + 71), (there, second), (there, second + 1)}
        return tiles

    def warpTo(self, room):
        """Where the room's warp leads: a list of one tile, or none"""
        warp = self.warp[room]
        if warp is None or warp.warp_type == 0 or warp.room not in self.at:
            return []
        return [(warp.room, min(9, (warp.target_x - 8) // 16) + max(0, min(7, (warp.target_y - 16) // 16)) * 10)]


class Graph:
    """All ways in the seed's dungeons. fights: {room: what beats the fight there, as items of Need}.
    careful: casual or normal logic (CROSSROADS)"""
    def __init__(self, rom, doors, fights=None, careful=False):
        self.rooms = Rooms(rom, doors)
        self.home = doors.rooms  # {room: its dungeon now}
        self.fights, self.careful = fights or {}, careful
        self.shutters = {(room, obj.x + step + obj.y * 10) if side in (patches.doors.TOP, patches.doors.BOTTOM) else (room, obj.x + (obj.y + step) * 10)
                         for room in self.fights for obj in RoomEditor(rom, room).objects for side in range(4) for step in (0, 1)
                         if obj.type_id == patches.doors.OBJECTS["shutter"] + side}  # their tiles
        self.unshut = set()  # tiles of open doorways that don't shut, in rooms with a fight
        self._ways()
        self._simplify(self._switches())

    def isGap(self, place):
        room, tile = place
        obj = self.rooms.tiles[room][tile]
        return room not in self.rooms.side and obj != BUTTON_FLOOR and self.rooms.physics(room, obj) in GAPS

    def _toStepOn(self, place):
        """What it takes to get onto this tile"""
        room, tile = place
        if room in self.rooms.side or place in self.rooms.nightmare:
            return None
        obj = self.rooms.tiles[room][tile]
        physics = self.rooms.physics(room, obj)
        if obj in POTS:
            return Need(_items(("POWER_BRACELET",)))
        if obj == BOMB_BLOCK or physics in BOMB_WALLS:
            return Need(_items(("BOMB",)))
        if obj == CRYSTAL:
            return Need(_items(("SWORD",)))
        if obj == KEY_BLOCK:
            return Need(lock=place)
        if physics == BOSS_DOOR:
            return Need(boss=self.home[room])
        return None

    def _walk(self, place):
        """One step in each direction: [(tile, Need or None)]"""
        rooms = self.rooms
        room, tile = place
        x, y = tile % 10, tile // 10
        number, cell = rooms.at[room]
        rail = lambda room, tile: RAIL.get(rooms.tiles[room][tile], ())
        result = []
        for way in (RIGHT, LEFT, DOWN, UP):
            dx, dy = way
            back = (-dx, -dy)
            if way in rail(room, tile):
                continue
            if 0 <= x + dx < 10 and 0 <= y + dy < 8:
                step = dx + dy * 10
                if back in rail(room, tile + step):
                    continue
                if rooms.free[room][tile + step]:
                    result.append(((room, tile + step), None))
                if rooms.tiles[room][tile + step] == LEDGE[way] and 0 <= x + 2 * dx < 10 and 0 <= y + 2 * dy < 8 and rooms.free[room][tile + 2 * step]:
                    result.append(((room, tile + 2 * step), None))
                continue
            if not (0 <= cell % 8 + dx < 8 and 0 <= cell // 8 % 8 + dy < 8):
                continue
            there = rooms.cell.get((number, cell + dx + dy * 8))
            if there is None or there in rooms.side:
                continue
            other = (there, tile - 9 * dx - 70 * dy)
            if rooms.free[there][other[1]] and back not in rail(*other):
                result.append((other, self._doorway(place, other)))
        return result

    def _doorway(self, place, other):
        """What it takes to go from one room into the next"""
        room, there = place[0], other[0]
        fight = self.fights.get(room) if place in self.shutters else None
        if any(self.rooms.tiles[a][b] in KEY_DOORS for a, b in (place, other)):
            return Need(fight, lock=frozenset((room, there)))
        if place in self.rooms.nightmare:
            return Need(fight, nightmare=self.home[room])
        bomb = Need(_items(("BOMB",)))
        if bomb in (self._toStepOn(place), self._toStepOn(other)):
            return Need(_both(bomb.items, fight))
        if room in self.fights and not fight:
            self.unshut.add(place)
        return Need(fight) if fight else None

    def _ways(self):
        """{tile: [(tile, Need or None)]} for all tiles that can be reached with everything"""
        self.ways = {}
        todo = [place for place in START.values() if place[0] in self.rooms.at]
        while todo:
            place = todo.pop()
            if place not in self.ways:
                self.ways[place] = list(self._from(place))
                todo += [other for other, _ in self.ways[place]]

    def _from(self, place):
        rooms = self.rooms
        room, tile = place
        own = rooms.rom.own_rooms.get(room)
        if own and own.drawing:
            import roomdraw
            yield from self._drawn(place, roomdraw.read(own.drawing))
            return
        for other in rooms.steps.get((room, 0) if room in rooms.side else place, ()):
            if other[0] in rooms.tiles:
                yield other, None
        if room in rooms.side:
            yield from ((other, None) for other in self._sideView(room))
            return
        if room in PORTALS and self.home[room] in START:
            yield START[self.home[room]], None
        if rooms.tiles[room][tile] in STAIRS or self._moldormsPit(place):
            for other in rooms.warpTo(room):
                yield other, BACK_OUT if room in ENTRANCE_ROOMS and other[0] in LAST_ROOM.values() else None
        for ways in (rooms.stairs, MOUNTAIN):
            if place in ways:
                yield ways[place], None
        if place in HOOKSHOT:
            yield (room, HOOKSHOT[place]), Need(_items(("HOOKSHOT",)))
        if place in FEATHER:
            yield (room, FEATHER[place]), Need(_items(("FEATHER",)))
        around = self._walk(place)
        if self.careful and room == CROSSROADS:
            if place in STRAIGHT:
                yield (room, STRAIGHT[place]), Need(_items(("HOOKSHOT",), ("FEATHER", "PEGASUS_BOOTS")))
            around = [step for step in around if not self.isGap(step[0])]
        for other, need in around:
            if self.isGap(other):  # he can fall in, too
                yield from ((below, None) for below in rooms.steps.get(other, ()))
                if self._moldormsPit(other):
                    yield from ((below, None) for below in rooms.warpTo(other[0]))
                if other in HOOKSHOT:
                    yield (other[0], HOOKSHOT[other]), Need(_items(("HOOKSHOT",)))
            elif other[0] not in rooms.side:
                yield other, need or self._toStepOn(other)
        yield from self._overGaps(place, around)

    def _drawn(self, place, drawing):
        """In a drawn room (roomdraw.py): from one exit to another, and to its chest, as its doors and rules let him. Not tile by tile: doors
        there shut, open and only lead in"""
        import roomdraw
        import roomrules
        room, tile = place
        own = self.rooms.rom.own_rooms[room]
        there = own.part().cells[tile]
        side = next((side for side, cells in drawing.openings.items() if there in cells), None)
        if side is None:
            return
        for other, need in self._walk(place):  # (out of it, or to the other half of the doorway)
            if other[0] != room or self.rooms.rom.own_rooms[room].part().cells[other[1]] in drawing.openings[side]:
                yield other, need
        screens = [other for other, its in self.rooms.rom.own_rooms.items() if its.drawing and (its.id & 0xFF, its.number) == (own.id & 0xFF, own.number)]
        # (any weapon for its enemies: which ones do for whom is the logic's)
        name = lambda token, fire, weapon: fire if token == roomrules.FIRE else "POWER_BRACELET" if token == roomrules.PULL else weapon if token.startswith(roomrules.FIGHT) else token
        ends = {end: (screens[int(end[:-1] or 0)], roomdraw.openings(end[-1], drawing.exits[end])[0]) for end in drawing.exits if end not in drawing.only_in and end != side}
        if drawing.chest is not None:
            before = drawing.chest + drawing.wide  # (that can be the next screen)
            ends["chest"] = screens[drawing.screen[before]], drawing.parts()[drawing.screen[before]].local(before)
        for end, target in ends.items():
            ways = drawing.takes(side, end)
            if ways:
                yield target, None if frozenset() in ways else Need(_items(*dict.fromkeys(tuple(name(token, fire, weapon) for token in sorted(way)) for way in ways for fire in ("MAGIC_POWDER", "MAGIC_ROD")
                                                                                                           for weapon in ("SWORD", "BOMB", "BOW", "MAGIC_ROD", "HOOKSHOT", "BOOMERANG"))))

    def _moldormsPit(self, place):
        room, tile = place
        warp = self.rooms.warp[room]
        return room == 0x106 and self.rooms.tiles[room][tile] == PIT_WARP and warp is not None and warp.warp_type != 0

    def _sideView(self, room):
        """Through a side-view room and out at its end"""
        number, cell = self.rooms.at[room]
        for beside in (cell - 1, cell + 1):
            other = self.rooms.cell.get((number, beside))
            if other in self.rooms.side and beside // 8 == cell // 8 and other & 0xFE == room & 0xFE and other not in FISH_ROOMS:
                yield other, 0
        if room != 0x1FF:
            yield from self.rooms.warpTo(room)

    def _overGaps(self, place, around):
        """Over pits, lava and deep water, up to 12 tiles: hookshot, a jump over 1, a running jump over 3, swimming"""
        if not any(self.isGap(other) for other, _ in around):
            return
        seen, row = {place}, [(place, True)]
        for distance in range(12):
            following = []
            for start, swim in row:
                for other, need in around if start == place else self._walk(start):
                    if other in seen:
                        continue
                    if self.isGap(other):
                        seen.add(other)
                        deep = self.rooms.physics(other[0], self.rooms.tiles[other[0]][other[1]]) == DEEP_WATER
                        following.append((other, swim and deep))
                    elif distance and (need is None or need.lock is None and need.nightmare is None):
                        tools = [("HOOKSHOT",)]
                        if distance <= 3:
                            tools.append(("FEATHER",) if distance == 1 else ("FEATHER", "PEGASUS_BOOTS"))
                        if swim:
                            tools.append(("FLIPPERS",))
                        landing = self._toStepOn(other) or Need()
                        if landing.items is None and landing != Need():  # (a lock, the boss's door)
                            yield other, landing
                        else:
                            yield other, Need(_both(_both(_items(*tools), need and need.items), landing.items))
            row = following
            if not row:
                return

    def _switches(self):
        """The tiles from where Link can hit a crystal switch"""
        return {(room, x + y * 10) for room in self.rooms.at for entity in RoomEditor(self.rooms.rom, room).entities if entity[2] == SWITCH_ENTITY
                for x in range(10) for y in range(8) if x == entity[0] or y == entity[1]}

    def _simplify(self, switches):
        """Tiles that lead to each other for free become one area, once for each state of the switch blocks (0, 1).
        area: {(tile, state): number}, ways_out: [[(area, Need)]], locks: {lock: its dungeon}, near: [{locks Link can use a key on there}],
        rooms_in: [{rooms}]"""
        def stands(place, state):
            obj = None if place[0] in self.rooms.side else self.rooms.tiles[place[0]][place[1]]
            return obj not in SWITCH_BLOCKS or (obj == SWITCH_BLOCKS[0]) == (state == 0)
        free, costly = {}, {}
        for place, ways in self.ways.items():
            for state in (0, 1):
                ways_now = [((other, state), need) for other, need in ways if stands(other, state)]
                free[place, state] = [other for other, need in ways_now if need is None]
                costly[place, state] = [(other, need) for other, need in ways_now if need is not None]
                if place in switches:
                    costly[place, state].append(((place, 1 - state), Need(HITS_A_SWITCH)))
        self.area = _components(free)
        count = max(self.area.values()) + 1
        ways_out, self.locks, self.near = [set() for _ in range(count)], {}, [set() for _ in range(count)]
        for node, area in self.area.items():
            ways_out[area] |= {(self.area[other], None) for other in free[node] if self.area[other] != area}
            for other, need in costly[node]:
                if self.area[other] != area:
                    ways_out[area].add((self.area[other], need))
                if need.lock is not None:
                    self.near[area].add(need.lock)
                    room = need.lock[0] if isinstance(need.lock, tuple) else next(iter(need.lock))
                    self.locks[need.lock] = self.home[room]
        self.ways_out = [list(ways) for ways in ways_out]
        self.rooms_in = [set() for _ in range(count)]
        for (place, _), area in self.area.items():
            self.rooms_in[area].add(place[0])

    def flood(self, dungeons, can):
        """The areas Link reaches from these dungeons' entrances. can(Need): does he have it?"""
        seen = {self.area[START[dungeon], 0] for dungeon in dungeons}
        todo = list(seen)
        while todo:
            for area, need in self.ways_out[todo.pop()]:
                if area not in seen and (need is None or can(need)):
                    seen.add(area)
                    todo.append(area)
        return seen

    def reached(self, areas, place):
        return any(self.area.get((place, state)) in areas for state in (0, 1))

    def roomsOf(self, areas):
        return set().union(*(self.rooms_in[area] for area in areas))

    def keysFor(self, dungeons):
        """{lock: the small keys it takes to be sure}: 1 more than the dungeon's other locks Link can use one on before it"""
        result = {}
        for lock, dungeon in self.locks.items():
            areas = self.flood(dungeons, lambda need: need.lock != lock and need != BACK_OUT)
            before = set().union(*(self.near[area] for area in areas)) - {lock}
            result[lock] = 1 + sum(self.locks[other] == dungeon for other in before)
        return result


def _components(free):
    """{node: number}: nodes that lead to each other have the same number (Tarjan's algorithm, without recursion)"""
    index, low, number, stack, count = {}, {}, {}, [], 0
    for root in free:
        work = [] if root in index else [(root, 0)]
        while work:
            node, position = work.pop()
            if position == 0:
                index[node] = low[node] = len(index)
                stack.append(node)
            for position in range(position, len(free[node])):
                other = free[node][position]
                if other not in index:
                    work += [(node, position + 1), (other, 0)]
                    break
                if other not in number:
                    low[node] = min(low[node], index[other])
            else:
                if low[node] == index[node]:
                    while node not in number:
                        number[stack.pop()] = count
                    count += 1
                if work:
                    low[work[-1][0]] = min(low[work[-1][0]], low[node])
    return number
