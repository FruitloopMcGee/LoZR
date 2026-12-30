"""Door rando in the ROM: both sides of each doorway, the rooms that shut, and the picks (readDoors reads them back).

The game already opens locked doors and bombed walls for good, on both sides.
A room event can only do one thing. If a room's event gives a chest, key or stairs, it can't also open the doors.
DOORS_BANK does that part: called every frame, it shuts the doors and opens them once the event is done.

Crossed doors: moving between rooms is in patches/crossed.py. Here, stairs with a new partner get each other's warps."""
import binascii

import doorrando
import fights
import ownrooms
from ownrooms import nameOf
from assembler import ASM
from doorrando import DOORWAYS, DUNGEONS, KILL_ROOMS, ONLY_CROSSED, OPEN, KEY
from logic.doorkinds import ALL_KINDS, BOMBABLE, NIGHTMARE
from patches import banks
from roomEditor import RoomEditor, Object, ObjectHorizontal, ObjectVertical, ObjectWarp

DOORS_BANK = banks.DOORS
DATA = 0x7C00            # in it: SIGN, then for each dungeon: its number, a kind per doorway, how many rooms shut, their low bytes; $FF $FF.
#   (A crossed dungeon's number is + CROSSED: it has all of DOORWAYS, Doors.doorways)
LINKS = 0x6000           # crossed dungeons: SIGN, then for each: its number, its floors, the doorways' links (Doors.links; $FFFF: a wall),
# floors, map (64 rooms a floor, 0: none), stairs (Doors.stairs); $FF. All but the first two are 2 bytes each
CROSSED = 0x80
SIGN = b"DOOR"
STUB_ADDR = 0x6240       # bank 2: free behind patches/rupees.py instantCount's code
KILL_ALL, OPENS, NOTHING = 0x01, 0x20, 0x00

TOP, BOTTOM, LEFT, RIGHT = range(4)
OBJECTS = {KEY: 0xEC, NIGHTMARE: 0xEC, "shutter": 0xF0, OPEN: 0xF4}  # + the side. (The nightmare door: patches/bossdoors.py makes it one)
BOMB_WALL = (0x3F, 0x40, 0x41, 0x42)
WALL = (0x21, 0x22, 0x23, 0x24)
ENDS = ((0x29, 0x2A), (0x2B, 0x2C), (0x29, 0x2B), (0x2A, 0x2C))  # by side: the corners an opening starts and ends with
SHUT_ENDS = tuple({ends[0]: wall, ends[1]: wall, **corners} for ends, wall, corners in zip(ENDS, WALL, (  # and what those are beside a wall
    {0x23: 0x25, 0x24: 0x26}, {0x23: 0x27, 0x24: 0x28}, {0x21: 0x25, 0x22: 0x27}, {0x21: 0x26, 0x22: 0x28})))
BESIDE = WALL + (0x03, 0x25, 0x26, 0x27, 0x28, 0xC7, 0xC8, 0xC9, 0xCA)  # where an opening ends: a wall, the outside, a corner, torches


def _edge(side, n):
    return ((n, 0), (n, 7), (0, n), (9, n))[side]


def _setDoor(rom, room, side, at, kind, other_opening=False, floor=()):
    """Puts a doorway in this side of the room, starting at tile at. kind None: a wall. True if it was a shutter"""
    re = RoomEditor(rom, room)
    tiles = re.getTileArray()
    length = 10 if side in (TOP, BOTTOM) else 8
    here = [_edge(side, n) for n in range(length)]
    # what of the opening is not the door becomes wall
    solid = lambda n: tiles[here[n][0] + here[n][1] * 10] in WALL
    beside = lambda n: tiles[here[n][0] + here[n][1] * 10] in BESIDE or tiles[here[n][0] + here[n][1] * 10] == 0xC3  # (roomdraw.py LEVER)
    corner = lambda n, which: other_opening and tiles[here[n][0] + here[n][1] * 10] == ENDS[side][which]
    first = last = at
    while first > 1 and not beside(first - 1) and not corner(first - 1, 1):
        first -= 1
    while last < length - 2 and not beside(last + 1) and not corner(last + 1, 0):
        last += 1
    was_shutter = any(obj.type_id == OBJECTS["shutter"] + side for obj in re.objects)
    # Remove the old opening. The wall behind it is mostly there already, and room storage is nearly full
    re.objects = [obj for obj in re.objects if type(obj) is not Object or (obj.x, obj.y) not in here[first:last + 1]]
    door = [] if kind is None else [Object(*here[at], BOMB_WALL[side] if kind == BOMBABLE else OBJECTS[kind] + side)]
    tiles = re.getTileArray()
    for n in range(first, last + 1):
        if kind is None and tiles[here[n][0] + here[n][1] * 10] != WALL[side] or \
                kind is not None and (not at <= n <= at + 1 or (kind == BOMBABLE and n == at + 1)) and not solid(n):  # (None: 0x16D has another wall below)
            re.objects.append(Object(*here[n], WALL[side]))
    if kind is None:
        re.objects += [Object(*here[n], SHUT_ENDS[side][tiles[here[n][0] + here[n][1] * 10]]) for n in (first - 1, last + 1)
                       if tiles[here[n][0] + here[n][1] * 10] in SHUT_ENDS[side]]
    # Remove open doors hidden under other tiles (0x163, 0x23A, Eagle's Tower): the game would mark this side as open (00:36C4)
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


# Objects _shorten must not touch: the game reacts to them while loading (00:32A9), counts them, or other patches look for them
AS_THEY_ARE = {0x20, 0x8E, 0xA0, 0xA1, 0xA9, 0xAA, 0xAB, 0xBE, 0xBF, 0xCB, 0xCF, 0xD0, 0xD1, 0xD2, 0xD5, 0xD6, 0xD7, 0xD8, 0xDB, 0xDC, 0xDE, *BOMB_WALL, 0x47, 0x48, 0x49, 0x4A,
               *range(0xEC, 0x100)}


def _shorten(re):
    """Stores the same room in fewer bytes (bank $0A is full): drops hidden objects and merges rows and columns of one tile"""
    tiles, keep = re.getTileArray(), [obj for obj in re.objects if isinstance(obj, ObjectWarp) or obj.type_id in AS_THEY_ARE]
    objects, re.objects = re.objects, keep
    there = re.getTileArray()
    left = {n for n in range(80) if tiles[n] != there[n]}
    while left:
        best = []
        for n in sorted(left):
            for step, most in ((1, 10 - n % 10), (10, 8 - n // 10)):
                run = [n]
                while len(run) < most and run[-1] + step in left and tiles[run[-1] + step] == tiles[n]:
                    run.append(run[-1] + step)
                if len(run) > len(best):
                    best = run
        x, y, tile = best[0] % 10, best[0] // 10, tiles[best[0]]
        if len(best) == 1:
            re.objects.append(Object(x, y, tile))
        else:
            re.objects.append((ObjectHorizontal if best[1] == best[0] + 1 else ObjectVertical)(x, y, tile, len(best)))
        left.difference_update(best)
    re.objects.sort(key=lambda obj: isinstance(obj, ObjectWarp))  # (last, as the game has them: patches/enemies.py looks for them there)
    if re.getTileArray() != tiles or sum(len(obj.export()) for obj in re.objects) >= sum(len(obj.export()) for obj in objects):
        re.objects = objects


PIT_STUB = 0x7F90         # bank 2: free (0x7FC6: patches/crossed.py)


def _setPits(rom, dungeons):
    """Eagle's Tower: pits warp to the room below, which can be anywhere now. In the rooms of PITS Link comes back up
    where he entered, like any other pit (02:512B, 00:DBCB)"""
    rooms = [room for dungeon in dungeons for room in getattr(DUNGEONS[dungeon], "PITS", ())]
    if not rooms:
        return
    assert all(room >> 8 == 2 for room in rooms)
    code = binascii.unhexlify(ASM("""
        ld   a, [$DBCB]         ; wLinkFallingDownObjectPhysics
        cp   $51                ; OBJ_PHYSICS_PIT_WARP
        ret  nz
        push hl
        ldh  a, [$FFF7]         ; hMapId
        cp   $06
        jr   nz, warp
        ld   hl, rooms
    loop:
        ld   a, [hl+]
        and  a
        jr   z, warp
        push hl
        ld   hl, $FFF6          ; hMapRoom
        cp   [hl]
        pop  hl
        jr   nz, loop
        pop  hl
        ld   a, $50             ; OBJ_PHYSICS_PIT
        ret
    warp:
        pop  hl
        ld   a, $51
        ret
    rooms:
    """, PIT_STUB)) + bytes(room & 0xFF for room in rooms) + b"\x00"
    assert not any(rom.banks[2][PIT_STUB - 0x4000:PIT_STUB - 0x4000 + len(code)]) and PIT_STUB + len(code) <= 0x7FC6, "bank 2 in use"
    rom.banks[2][PIT_STUB - 0x4000:PIT_STUB - 0x4000 + len(code)] = code
    rom.patch(0x02, 0x112B, ASM("ld a, [$DBCB]"), ASM("call $%04X" % PIT_STUB))


SHADOWS_STUB = 0x7FC0     # bank 7: free behind patches/crossed.py's


def _setShadows(rom, dungeons):
    """Eagle's Tower: four rooms are replaced when its top falls (07:5EFE). Doors already open there stay open (room status, bits 0-3)"""
    shadows = [pair for dungeon in dungeons for pair in getattr(DUNGEONS[dungeon], "SHADOWS", {}).items()]
    if not shadows:
        return
    code = binascii.unhexlify(ASM("\n".join(["ld hl, $DB6B\nset 2, [hl]"] + ["""
        ld   a, [$%04X]
        and  $0F
        ld   hl, $%04X
        or   [hl]
        ld   [hl], a""" % (0xD800 + room, 0xD800 + shadow) for room, shadow in shadows] + ["ret"])))
    assert not any(rom.banks[7][SHADOWS_STUB - 0x4000:SHADOWS_STUB - 0x4000 + len(code)]) and SHADOWS_STUB + len(code) <= 0x8000, "bank 7 in use"
    rom.banks[7][SHADOWS_STUB - 0x4000:SHADOWS_STUB - 0x4000 + len(code)] = code
    rom.patch(0x07, 0x1EFE, ASM("ld hl, $DB6B\nset 2, [hl]"), ASM("call $%04X" % SHADOWS_STUB), fill_nop=True)


def _cutRoom(rom, room, objects):
    re = RoomEditor(rom, room)
    cells = {(x, y) for x, y, _ in objects}
    re.objects = [obj for obj in re.objects if type(obj) is not Object or (obj.x, obj.y) not in cells] + [Object(*obj) for obj in objects]
    re.store(rom)


def _setCuts(rom, dungeon):
    """A crossed dungeon's rooms as CUTS has them"""
    module = DUNGEONS[dungeon]
    for room, objects in getattr(module, "CUTS", ()):
        _cutRoom(rom, room, objects)
        event = _event(rom, room)
        if event & 0xE0 == OPENS and not any(_hasShutter(rom, room, side) for side in range(4)):
            _setEvent(rom, room, NOTHING)
    for room, event in getattr(module, "EVENTS", {}).items():
        _setEvent(rom, room, event)
    for room, x, y, new_x, new_y in getattr(module, "MOVED_ENTITIES", ()):
        re = RoomEditor(rom, room)
        assert any(entity[:2] == (x, y) for entity in re.entities)
        re.entities = [(new_x, new_y, entity[2]) if entity[:2] == (x, y) else entity for entity in re.entities if entity[:2] != (x, y) or new_x is not None]
        re.store(rom)


def movedEnemies(doors, enemies):
    """The enemies with a check (world_setup.enemies: (room, its order, x, y, ...)) where MOVED_ENTITIES has put them"""
    moved = {move[:3]: move[3:] for dungeon in (doors.links if doors else ()) for move in getattr(DUNGEONS[dungeon], "MOVED_ENTITIES", ())}
    return [(*enemy[:2], *moved.get((enemy[0], *enemy[2:4]), enemy[2:4]), *enemy[4:]) for enemy in enemies]


def _hasShutter(rom, room, side):
    return any(obj.type_id == OBJECTS["shutter"] + side for obj in RoomEditor(rom, room).objects)


def _hasDoor(rom, room, side, kind):
    objects = (BOMB_WALL[side], BOMB_WALL[side] + 8) if kind == BOMBABLE else (OBJECTS[kind] + side,)  # (or a hidden one)
    return any(obj.type_id in objects for obj in RoomEditor(rom, room).objects)


def _eventAt(room):
    """In bank $14: DungeonEventsTable, and the Color Dungeon's (14:4200)"""
    return (room & 0xFF) + (0x200 if room >= 0x300 else 0x100 if room >= 0x200 else 0)


def _setEvent(rom, room, event):
    if room >= ownrooms.FIRST:
        rom.own_rooms[room].event = event
        return
    rom.banks[0x14][_eventAt(room)] = event


def _event(rom, room):
    if room >= ownrooms.FIRST:
        return rom.own_rooms[room].event
    return rom.banks[0x14][_eventAt(room)]


ENTRANCE_ARROWS = (0x01, 0x2DCA)  # by map: where the arrow below that map goes (BG map address)


START_PLACES = (0x14, 0x0E41)    # by map: the entrance's place on that map, for a saved game that starts there


def _setStairs(rom, doors):
    """Points each pair of stairs at each other, by swapping the game's warps between rooms"""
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


def addDoors(rom, doors):
    import patches.enemies
    import patches.freecamera
    import patches.ownrooms
    patches.freecamera.expandRom(rom)
    if 0 in doors.kinds:
        patches.enemies.fixGhoulDoorCheck(rom)  # the Color Dungeon's ghouls come out in a room that does not shut too
    original = doorrando.Doors.original()
    as_game = not doors.links and all(doors.kinds[n] == original.kinds[n][:len(doors.kinds[n])] and doors.kill_rooms[n] == original.kill_rooms[n] for n in doors.kinds)
    data = bytearray(SIGN)
    _setPits(rom, doors.links)
    _setShadows(rom, doors.links)
    for dungeon in doors.links:
        _setCuts(rom, dungeon)
    if doorrando.OWN in doors.links:
        patches.ownrooms.create(rom, doors)
    for dungeon in doors.kinds:
        doorways = doors.doorways(dungeon)
        other_openings, floors = (getattr(DUNGEONS[dungeon], name, ()) for name in ("OTHER_OPENINGS", "FLOOR"))
        shadows = getattr(DUNGEONS[dungeon], "SHADOWS", {}) if dungeon in doors.links else {}  # (the same doors in the room that takes its place)
        for n, (a, b, way, at_a, at_b, _) in enumerate(doorways):
            for room, side, at in ((a, BOTTOM if way == "v" else RIGHT, at_a), (b, TOP if way == "v" else LEFT, at_b)):
                if room >= ownrooms.GHOSTS:
                    continue
                if doors.walled(dungeon, room, b if room == a else a):
                    for place in (room, shadows.get(room)):
                        if place:
                            _setDoor(rom, place, side, at, None)
                    continue
                kind = doors.kindAt(dungeon, room, a, b)
                shut, was = doors.shut(dungeon, room, a, b), original.shut(dungeon, room, a, b)
                # If one side shuts, the other gets the same width, or Link would come through into the wall
                there = doors.across(dungeon, room, b if room == a else a)
                across = any(doors.shut(dungeon, *sides) and not original.shut(dungeon, *sides) for sides in ((room, a, b), (there[0], *there)))
                puzzle = not was and _hasShutter(rom, room, side)
                other_opening = (a, b) in other_openings
                # Turtle Rock: lava beside a locked door becomes wall, or Link could walk around it
                around = kind in (KEY, NIGHTMARE) and not as_game and not other_opening and not _walled(rom, room, side, at)
                # The Color Dungeon has a lock and a bomb wall on one side only. Another room can be there now
                half = doors.links and kind in (KEY, BOMBABLE) and not _hasDoor(rom, room, side, kind)
                # (CUTS has an open doorway in the lower side of 0x1CB, which shuts in the game)
                fight = shut and room in doors.fights and not _hasShutter(rom, room, side)
                if kind != original.kinds[dungeon][n] or shut != was or across and not shut and not puzzle or around or half or fight:
                    floor = [tile for r, *tile in floors[a, b] if r == room] if (a, b) in floors else ()
                    # (beating all enemies is a puzzle too in a room that is none of KILL_ROOMS)
                    puzzle = _setDoor(rom, room, side, at, "shutter" if shut else kind, other_opening, floor) and \
                        (_event(rom, room) & 0x1F != KILL_ALL or room not in KILL_ROOMS[dungeon])
                    if room in shadows:
                        _setDoor(rom, shadows[room], side, at, "shutter" if shut else kind, other_opening, floor)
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
        data += bytes([dungeon + (CROSSED if dungeon in doors.links else 0)] + [ALL_KINDS.index(kind) for kind in doors.kinds[dungeon]] + [len(rooms)] + [room & 0xFF for room in rooms])
    data.append(0xFF)
    data.append(0xFF)
    words = lambda numbers: b"".join((n & 0xFFFF).to_bytes(2, "little") for n in numbers)
    links = SIGN + b"".join(bytes([dungeon, len(doors.layouts.get(dungeon, ())) // 64]) + words(numbers) + words(doors.layouts.get(dungeon, ())) + words(doors.stairs[dungeon]) for dungeon, numbers in doors.links.items()) + b"\xFF"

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
#IF OWN_ROOMS
        jr   z, kills
        ldh  a, [$FF81]         ; hOwnMap: a drawn room can want something else (patches/ownrooms.py)
        and  a
        ret  z
    kills:
#ELSE
        ret  nz
#ENDIF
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
    close:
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
#IF OWN_ROOMS
        ld   hl, $C18E
        inc  [hl]
        dec  [hl]
        jr   nz, event2
        inc  a                  ; (3: for good)
    event2:
#ENDIF
        ld   [$C190], a         ; (2: shut by this)
        ld   a, $04
        ld   [$C111], a
        ld   a, $10             ; NOISE_SFX_DOOR_CLOSED
        ldh  [$FFF4], a
        ret
    solved:                     ; (the game clears wRoomEvent once its effect is done)
        ld   a, [$C190]
        cp   $02
#IF OWN_ROOMS
        jr   z, open
        and  a
        ret  nz
        ldh  a, [$FF81]
        and  a
        jr   nz, close          ; a drawn room with nothing to do: its shutters are only a way in
        ret
    open:
        ld   a, $02
#ELSE
        ret  nz
#ENDIF
        dec  a
        ld   [$C190], a
        ld   [$C18C], a         ; wEnqueueDoorsOpening
        ld   a, $04             ; NOISE_SFX_DOOR_UNLOCKED
        ldh  [$FFF4], a
        ret
    """, 0x4000))
    assert not any(bank)
    bank[0:len(code)] = code
    assert len(code) <= LINKS - 0x4000 and len(links) <= DATA - LINKS and len(data) <= 0x400
    bank[DATA - 0x4000:DATA - 0x4000 + len(data)] = data
    if doors.links:
        bank[LINKS - 0x4000:LINKS - 0x4000 + len(links)] = links
        _setStairs(rom, doors)
        for room in _rooms(doors.crossed) + [shadow for dungeon in doors.links for shadow in getattr(DUNGEONS[dungeon], "SHADOWS", {}).values()]:
            re = RoomEditor(rom, room)
            _shorten(re)
            re.store(rom)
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
    return sorted({DOORWAYS[dungeon][0][0] & 0xF00 | int(low, 16) for dungeon in dungeons for low in DUNGEONS[dungeon].LAYOUT.split() if low != ".."})


def movedDoorways(rom):
    """Crossed doors: {map: {(room, "R" or "D")}} of doorways that lead elsewhere, where the free camera stops"""
    doors, result = readDoors(rom), {}
    for dungeon in doors.links if doors else ():
        way = {doorway[:2]: doorway[2] for doorway in doorrando.DOORWAYS[dungeon]}
        if dungeon == doorrando.OWN:
            continue
        result[dungeon - 1 & 0xFF] = {(move[0], "R" if way[move] == "h" else "D") for move in doorrando.MOVES[dungeon] + doorrando.WALLS[dungeon]}
    return result


def readDoors(rom):
    """What the seed picked, or None"""
    if len(rom.banks) <= DOORS_BANK or bytes(rom.banks[DOORS_BANK][DATA - 0x4000:DATA - 0x4000 + 4]) != SIGN:
        return None
    ownrooms.use(rom.own_rooms.names(), rom.own_rooms.drawings())
    data = rom.banks[DOORS_BANK][DATA - 0x4000 + 4:DATA - 0x4000 + 0x400]
    kinds, kill_rooms, at = {}, {}, 0
    while data[at] != 0xFF:
        dungeon = data[at] & ~CROSSED
        count = len(DOORWAYS[dungeon]) - (0 if data[at] & CROSSED else ONLY_CROSSED[dungeon])
        kinds[dungeon] = [ALL_KINDS[k] for k in data[at + 1:at + 1 + count]]
        at += 1 + count
        page = DOORWAYS[dungeon][0][0] & 0xF00  # (rooms of our own never shut)
        kill_rooms[dungeon] = [page | low for low in data[at + 1:at + 1 + data[at]]]
        at += 1 + data[at]
    links, layouts, stairs, new_stairs, data, at = {}, {}, {}, [], rom.banks[DOORS_BANK][LINKS - 0x4000:DATA - 0x4000], len(SIGN)
    if data[:len(SIGN)] == SIGN:
        def words(count):
            nonlocal at
            at += count * 2
            return [int.from_bytes(data[n:n + 2], "little") for n in range(at - count * 2, at, 2)]
        while data[at] != 0xFF:
            dungeon, floors = data[at:at + 2]
            at += 2
            links[dungeon] = [n if n != 0xFFFF else -1 for n in words(len(doorrando.MOVES[dungeon]))]
            if floors:  # (none: rooms of our own)
                layouts[dungeon] = words(64 * floors)
            stairs[dungeon] = words(2 * len(DUNGEONS[dungeon].STAIRS))
        import patches.stairs
        new_stairs = patches.stairs.readStairs(rom)
    import patches.fights
    return doorrando.Doors(kinds, kill_rooms, links, layouts, stairs, new_stairs, patches.fights.readFights(rom))


SIDES = {"h": ("right", "left"), "v": ("lower", "upper")}


def _corner(x, y):
    """Where in the room a cell is"""
    return " ".join(word for word in ("upper" if y < 3 else "lower" if y > 4 else "", "left" if x < 4 else "right" if x > 5 else "") if word) or "middle"


def spoilerLines(rom):
    """Crossed doors: where each doorway and the stairs lead, and the dungeons' maps"""
    from locations.pot import DUNGEON_NAMES
    doors, lines = readDoors(rom), []
    for dungeon in doors.links if doors else ():
        way = {doorway[:2]: doorway[2] for doorway in doorrando.DOORWAYS[dungeon]}
        for a, b in doorrando.MOVES[dungeon]:
            for room, other, side in ((a, b, SIDES[way[a, b]][0]), (b, a, SIDES[way[a, b]][1])):
                if room >= ownrooms.GHOSTS:
                    continue
                if doors.walled(dungeon, room, other):
                    lines.append("Crossed door: %s, room %s, %s side -> a wall" % (DUNGEON_NAMES[doors.now(dungeon, room)], nameOf(room), side))
                elif room == a:
                    lines.append("Crossed door: %s, room %s, %s side -> room %s" % (DUNGEON_NAMES[doors.now(dungeon, a)], nameOf(a), side, nameOf(doors.across(dungeon, a, b)[0])))
    for dungeon in doors.kinds if doors else ():
        doorway = doors.nightmareDoorway(dungeon)
        if doorway:
            home, room, other = doorway
            there = doors.across(home, room, other)
            lines.append("Nightmare door: %s, room %s <-> room %s" % (DUNGEON_NAMES[dungeon], nameOf(room), nameOf(there[0])))
    for dungeon in doors.layouts if doors else ():
        here = ["%s (room %03X)" % (fights.title(name), room) for room, name in sorted(doors.fights.items()) if doors.rooms[room] == dungeon]
        if here:
            lines.append("Fights: %s, %s" % (DUNGEON_NAMES[dungeon], ", ".join(here)))
    for passage, (_, first, *_), (_, second, *_) in doors.stairways() if doors else ():
        name = DUNGEON_NAMES[doors.rooms[first]]
        other = "" if doors.rooms[second] == doors.rooms[first] else " (%s)" % DUNGEON_NAMES[doors.rooms[second]]
        lines.append("Stairs: %s, room %03X <-> room %03X%s%s" % (name, first, second, other, ", by the passage %03X" % passage[0] if passage else ""))
    for ends in doors.new_stairs if doors else ():
        names = [DUNGEON_NAMES[doors.rooms[room]] for room, _, _ in ends]
        (one, *here), (other, *there) = ends
        lines.append("New stairs: %s, room %03X, %s <-> room %03X, %s%s" % (names[0], one, _corner(*here), other, _corner(*there), "" if names[0] == names[1] else " (%s)" % names[1]))
    for dungeon, layout in doors.layouts.items() if doors else ():
        wide = max(len(nameOf(room)) for room in layout if room)  # (136+1: a room of our own)
        for floor in range(0, len(layout), 64):
            lines += ["Map of %s%s:" % (DUNGEON_NAMES[dungeon], ", floor %d" % (floor // 64 + 1) if len(layout) > 64 else "")]
            lines += ["  " + " ".join((nameOf(room) if room else "...").ljust(wide) for room in layout[y:y + 8]).rstrip() for y in range(floor, floor + 64, 8)]
    return lines
