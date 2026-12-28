"""Door rando in the ROM (doorrando.py): each doorway's two sides, the rooms that shut, and what the seed picked (readDoors: the tracker).

The game opens locked doors and bombed walls for good, on both sides (the rooms' status bits), wherever they are. A room whose event
is "beat them all: the doors open" shuts its shutters behind Link. A room's event does one thing: a room with a chest, a key or
stairs for beating them all can't open doors too. DOORS_BANK does that for it (called each frame by the stub at 02:STUB_ADDR while a
room has shutters): it shuts them as the game would, and opens them once the room's own event is done. Not on a later visit.

Crossed doors: the game goes from room to room on the dungeon's 8x8 map (14:4220), and so do its doors that open on both sides and the
map on the pause screen. For one dungeon the seed's own map there is all it takes; two that swap rooms take more (patches/crossed.py). The
free camera stops at the doorways that lead elsewhere (movedDoorways). Stairs with another partner: the rooms' warps change places.
"""
import binascii

import doorrando
from assembler import ASM
from doorrando import DOORWAYS, DUNGEONS, KILL_ROOMS, KINDS, OPEN, KEY
from logic.doorkinds import BOMBABLE
from patches import banks
from patches.crossed import crossedLayouts
from roomEditor import RoomEditor, Object, ObjectWarp

DOORS_BANK = banks.DOORS
DATA = 0x7C00            # in it: SIGN, then for each dungeon: its number, a kind per doorway, how many rooms shut, their low bytes; $FF.
#   Then for each crossed dungeon: its number, the doorways' links (Doors.links), its map (64 cells: the room's number in _rooms, from 1;
#   0: none), its stairs (Doors.stairs); $FF
SIGN = b"DOOR"
STUB_ADDR = 0x6240       # bank 2: free behind patches/rupees.py instantCount's code
KILL_ALL, OPENS, NOTHING = 0x01, 0x20, 0x00

TOP, BOTTOM, LEFT, RIGHT = range(4)
OBJECTS = {KEY: 0xEC, "shutter": 0xF0, OPEN: 0xF4}  # + the side
BOMB_WALL = (0x3F, 0x40, 0x41, 0x42)
WALL = (0x21, 0x22, 0x23, 0x24)
ENDS = ((0x29, 0x2A), (0x2B, 0x2C), (0x29, 0x2B), (0x2A, 0x2C))  # by side: the corners an opening starts and ends with
BESIDE = WALL + (0x03, 0x25, 0x26, 0x27, 0x28, 0xC7, 0xC8, 0xC9, 0xCA)  # where an opening ends: a wall, the outside, a corner, torches


def _edge(side, n):
    return ((n, 0), (n, 7), (0, n), (9, n))[side]


def _setDoor(rom, room, side, at, kind, other_opening=False, floor=()):
    """The doorway in this side of the room, whose 2 tiles start at at (OTHER_OPENINGS, FLOOR: doorrando.py). kind None: a wall.
    True: it was a shutter"""
    re = RoomEditor(rom, room)
    tiles = re.getTileArray()
    length = 10 if side in (TOP, BOTTOM) else 8
    here = [_edge(side, n) for n in range(length)]
    # what of the opening is not the door becomes wall
    solid = lambda n: tiles[here[n][0] + here[n][1] * 10] in WALL
    beside = lambda n: tiles[here[n][0] + here[n][1] * 10] in BESIDE
    corner = lambda n, which: other_opening and tiles[here[n][0] + here[n][1] * 10] == ENDS[side][which]
    first = last = at
    while first > 1 and not beside(first - 1) and not corner(first - 1, 1):
        first -= 1
    while last < length - 2 and not beside(last + 1) and not corner(last + 1, 0):
        last += 1
    was_shutter = any(obj.type_id == OBJECTS["shutter"] + side for obj in re.objects)
    # The pieces of the old opening go: mostly the room has a plain wall there then (the rooms' storage is nearly full)
    re.objects = [obj for obj in re.objects if type(obj) is not Object or (obj.x, obj.y) not in here[first:last + 1]]
    door = [] if kind is None else [Object(*here[at], BOMB_WALL[side] if kind == BOMBABLE else OBJECTS[kind] + side)]
    tiles = re.getTileArray()
    for n in range(first, last + 1):
        if (not at <= n <= at + 1 or (kind == BOMBABLE and n == at + 1) or kind is None) and not solid(n):
            re.objects.append(Object(*here[n], WALL[side]))
    # An open door that other tiles hide (0x163, 0x23A, many in Eagle's Tower): the game would mark this side as opened (00:36C4)
    for hidden in [obj for obj in re.objects if type(obj) is Object and obj.type_id == OBJECTS[OPEN] + side] if kind != OPEN else ():
        before, n = re.getTileArray(), next(n for n, obj in enumerate(re.objects) if obj is hidden)
        del re.objects[n]
        after = re.getTileArray()
        re.objects[n:n] = [Object(x, y, before[x + y * 10]) for y in range(8) for x in range(10) if after[x + y * 10] != before[x + y * 10]]
    re.objects += door + [Object(x, y, tile) for x, y, tile in floor]
    re.store(rom)
    return was_shutter


def _walled(rom, room, side, at):
    """Is there no way beside the doorway?"""
    tiles = RoomEditor(rom, room).getTileArray()
    return all(tiles[x + y * 10] in BESIDE for x, y in (_edge(side, at - 1), _edge(side, at + 2)))


def _hasShutter(rom, room, side):
    return any(obj.type_id == OBJECTS["shutter"] + side for obj in RoomEditor(rom, room).objects)


def _eventAt(room):
    """In bank $14: DungeonEventsTable, and the Color Dungeon's (14:4200)"""
    return (room & 0xFF) + (0x200 if room >= 0x300 else 0x100 if room >= 0x200 else 0)


def _setEvent(rom, room, event):
    rom.banks[0x14][_eventAt(room)] = event


def _event(rom, room):
    return rom.banks[0x14][_eventAt(room)]


LAYOUTS = (0x14, 0x0220)      # by map: its 8x8 rooms
MINIMAPS = (0x02, 0x2479)     # by map: what each of the 8x8 is on the pause screen's map (room, chest, boss, $7D: nothing)

ENTRANCE_ARROWS = (0x01, 0x2DCA)  # by map: where the arrow below that map goes (BG map address)


START_PLACES = (0x14, 0x0E41)    # by map: the entrance's place on that map, for a saved game that starts there


def _setLayout(rom, dungeon, layout):
    map_nr, layout = dungeon - 1, [room & 0xFF for room in layout]
    rooms = rom.banks[LAYOUTS[0]][LAYOUTS[1] + map_nr * 64:LAYOUTS[1] + map_nr * 64 + 64]
    start = MINIMAPS[1] + map_nr * 64
    look = {room: rom.banks[MINIMAPS[0]][start + n] for n, room in enumerate(rooms) if room}
    assert sorted(look) == sorted(room for room in layout if room), "another map of dungeon %d" % dungeon
    rom.banks[LAYOUTS[0]][LAYOUTS[1] + map_nr * 64:LAYOUTS[1] + map_nr * 64 + 64] = bytes(layout)
    rom.banks[MINIMAPS[0]][start:start + 64] = bytes(look.get(room, 0x7D) for room in layout)
    entrance = DUNGEONS[dungeon].ENTRANCE & 0xFF
    assert layout.index(entrance) // 8 == 7
    rom.banks[START_PLACES[0]][START_PLACES[1] + map_nr] = layout.index(entrance)
    rom.banks[ENTRANCE_ARROWS[0]][ENTRANCE_ARROWS[1] + map_nr * 2] += layout.index(entrance) % 8 - list(rooms).index(entrance) % 8


def _setStairs(rom, doors):
    """The stairs' ends that belong together now lead to each other: each warp is one the game has, in another room"""
    def warpOf(room):
        return next(obj for obj in RoomEditor(rom, room).objects if isinstance(obj, ObjectWarp))

    into, inside = {}, {}  # {an end's room: the warp to it}, {a side-view room: the warp to it}
    for passage, (_, first, *_), (_, second, *_) in doorrando.stairways(sorted(doors.links)):
        for room, other, side in ((first, second, 0), (second, first, 1)):
            into[room] = warpOf(passage[side] if passage else other)
            if passage:
                inside[passage[side]] = warpOf(room)
    for passage, (_, first, *_), (_, second, *_) in doors.stairways():
        warps = {first: inside[passage[0]], second: inside[passage[1]], passage[0]: into[first], passage[1]: into[second]} if passage else \
            {first: into[second], second: into[first]}
        for room, warp in warps.items():
            re = RoomEditor(rom, room)
            n = next(n for n, obj in enumerate(re.objects) if isinstance(obj, ObjectWarp))
            if re.objects[n].export() != warp.export():
                re.objects[n] = warp.copy()
                re.store(rom)


PALETTES_ADDR = 0x6000               # DOORS_BANK: the colours for the doorways next to an entrance room, and their code
PALETTES_STUB = 0x7E80               # bank $21, free
ROOM_PALETTES = 0x123A               # bank $21, IndoorSpritePaletteIndexData: 45 of (map, room, the way Link leaves it or 4: a warp, palettes)
DIRECTIONS = {TOP: 2, BOTTOM: 3, LEFT: 1, RIGHT: 0}


def dropPalettes(rom, map_nr):
    """The game's own of ROOM_PALETTES, but those for a warp"""
    bank = rom.banks[0x21]
    for at in range(ROOM_PALETTES, ROOM_PALETTES + 45 * 4, 4):
        if bank[at] == map_nr and bank[at + 2] != 4:
            bank[at] = 0xFE


def _setPalettes(rom, doors):
    """An entrance room can have colours of its own (ENTRANCE_COLORS). The game loads them when Link goes there from the room that is
    beside it in the game, and the others when he goes on from that one (21:5185): the same for the rooms that are beside it now"""
    table = []
    for dungeon in doors.links:
        entrance, own, others, seen = getattr(DUNGEONS[dungeon], "ENTRANCE_COLORS", (None, None, None, ()))
        if entrance is None:
            continue
        dropPalettes(rom, dungeon - 1)
        for a, b, way, *_ in DOORWAYS[dungeon]:
            for room, other, side in ((a, b, BOTTOM if way == "v" else RIGHT), (b, a, TOP if way == "v" else LEFT)):
                if room == entrance:
                    there, _ = doors.across(dungeon, room, other)
                    if there in seen:  # (it shows the colour)
                        table.append((dungeon - 1, room & 0xFF, DIRECTIONS[side], others))
                    for direction in range(4):
                        table.append((dungeon - 1, there & 0xFF, direction, own if direction == DIRECTIONS[side ^ 1] else others))
    putPalettes(rom, table)


def putPalettes(rom, table):
    """table: (map, room, the way Link leaves it, palettes)"""
    if not table:
        return
    code = binascii.unhexlify(ASM("""
        ld   hl, table
    loop:
        ld   a, [hl+]
        cp   $FE
        ret  z
        ld   b, a
        ldh  a, [$FFF7]         ; hMapId
        cp   b
        jr   nz, next
        ldh  a, [$FFF6]         ; hMapRoom: the one he leaves
        cp   [hl]
        jr   nz, next
        inc  hl
        ld   a, [$C125]         ; wRoomTransitionDirection
        cp   [hl]
        jr   nz, next2
        inc  hl
        ld   a, [hl]
        ld   [$DDD2], a         ; wPaletteToLoadForTileMap
        ret
    next:
        inc  hl
    next2:
        inc  hl
        inc  hl
        jr   loop
    table:
    """, PALETTES_ADDR)) + bytes(b for entry in table for b in entry) + b"\xFE"
    start = PALETTES_ADDR - 0x4000
    assert start + len(code) <= DATA - 0x4000 and not any(rom.banks[DOORS_BANK][start:start + len(code)])
    rom.banks[DOORS_BANK][start:start + len(code)] = code
    stub = binascii.unhexlify(ASM("""
        ld   a, [$DBAF]         ; wCurrentBank: the caller's, not this bank
        push af
        call far
        pop  af
        ld   [$DBAF], a
        ld   b, $2D
        ld   hl, $523A
        ret
    far:
        ld   a, $21
        push af
        ld   hl, $%04X
        ld   a, $%02X
        jp   $3FF5
    """ % (PALETTES_ADDR, DOORS_BANK), PALETTES_STUB))
    rom.patch(0x21, PALETTES_STUB - 0x4000, "00" * len(stub), stub.hex())
    rom.patch(0x21, 0x118B, ASM("ld b, $2D\nld hl, $523A"), ASM("call $%04X" % PALETTES_STUB), fill_nop=True)


def addDoors(rom, doors):
    import patches.enemies
    import patches.freecamera
    patches.freecamera.expandRom(rom)
    if 0 in doors.kinds:
        patches.enemies.fixGhoulDoorCheck(rom)  # the Color Dungeon's ghouls come out in a room that does not shut too
    original = doorrando.Doors.original()
    as_game = not doors.links and all(doors.kinds[n] == original.kinds[n] and doors.kill_rooms[n] == original.kill_rooms[n] for n in doors.kinds)
    data = bytearray(SIGN)
    for dungeon in doors.kinds:
        doorways = DOORWAYS[dungeon]
        other_openings, floors = (getattr(DUNGEONS[dungeon], name, ()) for name in ("OTHER_OPENINGS", "FLOOR"))
        for n, (a, b, way, at_a, at_b, _) in enumerate(doorways):
            for room, side, at in ((a, BOTTOM if way == "v" else RIGHT, at_a), (b, TOP if way == "v" else LEFT, at_b)):
                if doors.walled(dungeon, a, b):
                    _setDoor(rom, room, side, at, None)
                    continue
                kind = doors.kindAt(dungeon, room, a, b)
                shut, was = doors.shut(dungeon, room, a, b), original.shut(dungeon, room, a, b)
                # (a doorway that shuts on one side is as narrow on the other: Link would come through into the wall beside it)
                there = doors.across(dungeon, room, b if room == a else a)
                across = any(doors.shut(dungeon, *sides) and not original.shut(dungeon, *sides) for sides in ((room, a, b), (there[0], *there)))
                puzzle = not was and _hasShutter(rom, room, side)
                other_opening = (a, b) in other_openings
                # (Turtle Rock has a locked door with lava beside it: a wall instead, or Link could get around it)
                around = kind == KEY and not as_game and not other_opening and not _walled(rom, room, side, at)
                if kind != original.kinds[dungeon][n] or shut != was or across and not shut and not puzzle or around:
                    floor = [tile for r, *tile in floors[a, b] if r == room] if (a, b) in floors else ()
                    # (beating all enemies is a puzzle too in a room that is none of KILL_ROOMS)
                    puzzle = _setDoor(rom, room, side, at, "shutter" if shut else kind, other_opening, floor) and \
                        (_event(rom, room) & 0x1F != KILL_ALL or room not in KILL_ROOMS[dungeon])
                    if puzzle and _event(rom, room) & 0xE0 == OPENS and not any(_hasShutter(rom, room, s) for s in range(4)):
                        _setEvent(rom, room, NOTHING)  # (it opened this door, and no other)
        for room in KILL_ROOMS[dungeon]:
            event = _event(rom, room)
            if room in doors.kill_rooms[dungeon]:
                if event == NOTHING:
                    _setEvent(rom, room, KILL_ALL | OPENS)
                assert _event(rom, room) & 0x1F == KILL_ALL, "%03X" % room
            elif event == KILL_ALL | OPENS:
                _setEvent(rom, room, NOTHING)
        rooms = doors.kill_rooms[dungeon]
        data += bytes([dungeon] + [KINDS.index(kind) for kind in doors.kinds[dungeon]] + [len(rooms)] + [room & 0xFF for room in rooms])
    data.append(0xFF)
    numbers = {room: n + 1 for n, room in enumerate(_rooms(doors.links))}
    crossed = crossedLayouts(doors)  # (patches/crossed.py puts these in the ROM)
    for dungeon, links in doors.links.items():
        if not crossed:
            _setLayout(rom, dungeon, doors.layouts[dungeon])
        data += bytes([dungeon] + links + [numbers[room] if room else 0 for room in doors.layouts[dungeon]] + doors.stairs[dungeon])
    data.append(0xFF)

    bank = rom.banks[DOORS_BANK]
    code = binascii.unhexlify(ASM("""
        ld   a, [$C18C]         ; wEnqueueDoorsOpening: a shutter that has not shut yet stays open
        and  a                  ; (in the game it shut after the others opened, and stayed so)
        jr   z, event
        xor  a
        ld   [$C18D], a         ; wEnqueueDoorsClosing
    event:
        ld   a, [$C18E]         ; wRoomEvent
        and  a
        jr   z, solved
        ld   b, a
        and  $1F
        cp   $01                ; TRIGGER_KILL_ALL_ENEMIES
        ret  nz
        ld   a, b
        and  $E0
        cp   $60                ; EFFECT_REVEAL_CHEST
        jr   z, mine
        cp   $80                ; EFFECT_DROP_KEY
        jr   z, mine
        cp   $A0                ; EFFECT_REVEAL_STAIRCASE
        ret  nz
    mine:
        ldh  a, [$FFF7]         ; hMapId: only in dungeons (the Armos Knight's room has shutters that the game never shuts)
        inc  a
        cp   $0A                ; ($FF: the Color Dungeon)
        ret  nc
        ldh  a, [$FFF6]         ; hMapRoom: Turtle Rock's 0x23E has a shutter that the game never shuts
        cp   $3E
        ret  z
        ldh  a, [$FFF8]         ; hRoomStatus: done on an earlier visit
        and  $10
        ret  nz
        ld   a, [$C190]         ; wShutterDoorEventExecuted
        ld   hl, $C18F          ; wRoomEventEffectExecuted
        or   [hl]
        ret  nz
        ldh  a, [$FF98]         ; (as CloseDoors, 02:5E7B: once Link is in)
        sub  $11
        cp   $7E
        ret  nc
        ldh  a, [$FF99]
        sub  $16
        cp   $5E
        ret  nc
        ld   a, $01
        ld   [$C18D], a         ; wEnqueueDoorsClosing
        inc  a
        ld   [$C190], a         ; (2: shut by this)
        ld   a, $04
        ld   [$C111], a
        ld   a, $10             ; NOISE_SFX_DOOR_CLOSED
        ldh  [$FFF4], a
        ret
    solved:                     ; (the game clears wRoomEvent once its effect is done)
        ld   a, [$C190]
        cp   $02
        ret  nz
        dec  a
        ld   [$C190], a
        ld   [$C18C], a         ; wEnqueueDoorsOpening
        ld   a, $04             ; NOISE_SFX_DOOR_UNLOCKED
        ldh  [$FFF4], a
        ret
    """, 0x4000))
    assert not any(bank)
    bank[0:len(code)] = code
    assert len(code) <= PALETTES_ADDR - 0x4000 and len(data) <= 0x400
    bank[DATA - 0x4000:DATA - 0x4000 + len(data)] = data
    if doors.links:
        _setStairs(rom, doors)
        if not crossed:
            _setPalettes(rom, doors)
    stub = binascii.unhexlify(ASM("""
        ld   a, [$C18A]         ; wShutterDoorsMask
        and  a
        call nz, far
        ld   a, [$C18E]         ; (what was at 02:5D4F)
        ret
    far:
        ld   a, $02
        push af
        ld   hl, $4000
        ld   a, $%02X
        jp   $3FF5
    """ % DOORS_BANK, STUB_ADDR))
    assert not any(rom.banks[2][STUB_ADDR - 0x4000:STUB_ADDR - 0x4000 + len(stub)]), "bank 2 in use"
    rom.banks[2][STUB_ADDR - 0x4000:STUB_ADDR - 0x4000 + len(stub)] = stub
    rom.patch(0x02, 0x1D4F, ASM("ld a, [$C18E]"), ASM("call $%04X" % STUB_ADDR))


def _rooms(dungeons):
    """All rooms of these dungeons in the game, in order"""
    return sorted(DOORWAYS[dungeon][0][0] & 0xF00 | int(low, 16) for dungeon in dungeons for low in DUNGEONS[dungeon].LAYOUT.split() if low != "..")


def movedDoorways(rom):
    """Crossed doors: {map: {(room, "R" or "D": its right or lower side)}}: the doorways that lead elsewhere (the free camera stops there)"""
    doors, result = readDoors(rom), {}
    for dungeon in doors.links if doors else ():
        way = {doorway[:2]: doorway[2] for doorway in doorrando.DOORWAYS[dungeon]}
        result[dungeon - 1] = {(move[0], "R" if way[move] == "h" else "D") for move in doorrando.MOVES[dungeon] + doorrando.WALLS[dungeon]}
    return result


def readDoors(rom):
    """What the seed picked, or None"""
    if len(rom.banks) <= DOORS_BANK or bytes(rom.banks[DOORS_BANK][DATA - 0x4000:DATA - 0x4000 + 4]) != SIGN:
        return None
    data = rom.banks[DOORS_BANK][DATA - 0x4000 + 4:DATA - 0x4000 + 0x400]
    kinds, kill_rooms, at = {}, {}, 0
    while data[at] != 0xFF:
        dungeon, count = data[at], len(DOORWAYS[data[at]])
        kinds[dungeon] = [KINDS[k] for k in data[at + 1:at + 1 + count]]
        at += 1 + count
        page = DOORWAYS[dungeon][0][0] & 0xF00
        kill_rooms[dungeon] = [page | low for low in data[at + 1:at + 1 + data[at]]]
        at += 1 + data[at]
    links, cells, stairs, at = {}, {}, {}, at + 1
    while data[at] in doorrando.MOVES:  # (older seeds have no such data: 0)
        dungeon, count = data[at], len(doorrando.MOVES[data[at]])
        links[dungeon] = list(data[at + 1:at + 1 + count])
        cells[dungeon] = data[at + 1 + count:at + 65 + count]
        at += 65 + count
        stairs[dungeon] = list(data[at:at + 2 * len(DUNGEONS[dungeon].STAIRS)])
        at += len(stairs[dungeon])
    rooms = [0] + _rooms(links)
    return doorrando.Doors(kinds, kill_rooms, links, {dungeon: [rooms[n] for n in cells[dungeon]] for dungeon in cells}, stairs)


SIDES = {"h": ("right", "left"), "v": ("lower", "upper")}


def spoilerLines(rom):
    """Crossed doors: where each doorway and the stairs lead, and the dungeons' maps"""
    from locations.pot import DUNGEON_NAMES
    doors, lines = readDoors(rom), []
    for dungeon in doors.links if doors else ():
        way = {doorway[:2]: doorway[2] for doorway in doorrando.DOORWAYS[dungeon]}
        for a, b in doorrando.MOVES[dungeon]:
            there, _ = doors.across(dungeon, a, b)
            lines.append("Crossed door: %s, room %03X, %s side -> room %03X" % (DUNGEON_NAMES[doors.now(dungeon, a)], a, SIDES[way[a, b]][0], there))
    for passage, (_, first, *_), (_, second, *_) in doors.stairways() if doors else ():
        name = DUNGEON_NAMES[doors.rooms[first]]
        other = "" if doors.rooms[second] == doors.rooms[first] else " (%s)" % DUNGEON_NAMES[doors.rooms[second]]
        lines.append("Stairs: %s, room %03X <-> room %03X%s%s" % (name, first, second, other, ", by the passage %03X" % passage[0] if passage else ""))
    for dungeon, layout in doors.layouts.items() if doors else ():
        lines += ["Map of %s:" % DUNGEON_NAMES[dungeon]] + ["  " + " ".join("%03X" % room if room else "..." for room in layout[y * 8:y * 8 + 8]) for y in range(8)]
    return lines
