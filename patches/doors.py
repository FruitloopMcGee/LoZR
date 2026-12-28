"""Door rando in the ROM (doorrando.py): each doorway's two sides, the rooms that shut, and what the seed picked (readDoors: the tracker).

The game opens locked doors and bombed walls for good, on both sides (the rooms' status bits), wherever they are. A room whose event
is "beat them all: the doors open" shuts its shutters behind Link. A room's event does one thing: a room with a chest, a key or
stairs for beating them all can't open doors too. DOORS_BANK does that for it (called each frame by the stub at 02:STUB_ADDR while a
room has shutters): it shuts them as the game would, and opens them once the room's own event is done. Not on a later visit.
"""
import binascii

import doorrando
from assembler import ASM
from doorrando import DOORWAYS, DUNGEONS, KILL_ROOMS, KINDS, OPEN, KEY
from logic.doorkinds import BOMBABLE
from patches import banks
from roomEditor import RoomEditor, Object

DOORS_BANK = banks.DOORS
DATA = 0x7C00            # in it: SIGN, then for each dungeon: its number, a kind per doorway, how many rooms shut, their low bytes; $FF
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
    """The doorway in this side of the room, whose 2 tiles start at at (OTHER_OPENINGS, FLOOR: doorrando.py). True: it was a shutter"""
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
    door = Object(*here[at], BOMB_WALL[side] if kind == BOMBABLE else OBJECTS[kind] + side)
    tiles = re.getTileArray()
    for n in range(first, last + 1):
        if (not at <= n <= at + 1 or (kind == BOMBABLE and n == at + 1)) and not solid(n):
            re.objects.append(Object(*here[n], WALL[side]))
    # An open door that other tiles hide (0x163, 0x23A, many in Eagle's Tower): the game would mark this side as opened (00:36C4)
    for hidden in [obj for obj in re.objects if type(obj) is Object and obj.type_id == OBJECTS[OPEN] + side] if kind != OPEN else ():
        before, n = re.getTileArray(), next(n for n, obj in enumerate(re.objects) if obj is hidden)
        del re.objects[n]
        after = re.getTileArray()
        re.objects[n:n] = [Object(x, y, before[x + y * 10]) for y in range(8) for x in range(10) if after[x + y * 10] != before[x + y * 10]]
    re.objects += [door] + [Object(x, y, tile) for x, y, tile in floor]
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


def addDoors(rom, doors):
    import patches.enemies
    import patches.freecamera
    patches.freecamera.expandRom(rom)
    if 0 in doors.kinds:
        patches.enemies.fixGhoulDoorCheck(rom)  # the Color Dungeon's ghouls come out in a room that does not shut too
    original = doorrando.Doors.original()
    as_game = all(doors.kinds[n] == original.kinds[n] and doors.kill_rooms[n] == original.kill_rooms[n] for n in doors.kinds)
    data = bytearray(SIGN)
    for dungeon in doors.kinds:
        doorways = DOORWAYS[dungeon]
        other_openings, floors = (getattr(DUNGEONS[dungeon], name, ()) for name in ("OTHER_OPENINGS", "FLOOR"))
        for n, (a, b, way, at_a, at_b, _) in enumerate(doorways):
            kind = doors.kinds[dungeon][n]
            for room, side, at in ((a, BOTTOM if way == "v" else RIGHT, at_a), (b, TOP if way == "v" else LEFT, at_b)):
                shut, was = doors.shut(dungeon, room, a, b), original.shut(dungeon, room, a, b)
                # (a doorway that shuts on one side is as narrow on the other: Link would come through into the wall beside it)
                across = any(doors.shut(dungeon, r, a, b) and not original.shut(dungeon, r, a, b) for r in (a, b))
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
    assert len(code) <= DATA - 0x4000 and len(data) <= 0x400
    bank[DATA - 0x4000:DATA - 0x4000 + len(data)] = data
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
    return doorrando.Doors(kinds, kill_rooms)
