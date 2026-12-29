"""Insane Mode: the Angler Fish and the Evil Eagle as extra bosses (doorrando.Doors.fights: {room: 3 or 6}), in any number of rooms.

They live in side view, and the game has each of those rooms once (SIDE_ROOMS). All fights share them: stairs in the fight's room lead there
(patches/stairs.py: they are not in the room's data), and the way back leads to the room Link came from. What tells the fights apart needs no
memory of its own: hDungeonNow and wIndoorRoom (Link's cell on that dungeon's map) stay those of the fight's room while he is in the side view.
So its keys, its map with his place on it, its song and where he starts again are right too. The side view of a dungeon's own fish or eagle
has a cell that is no fight's: for that one nothing changes.

SIDE bank: the code at $4000, SIDES: 9 bytes each: the fight's dungeon (hDungeonNow) and cell, 3 or 6, its room's map, the room, where Link
comes back to (x, y), its check's number (patches/pots.py: 2 bytes); $FE ends it. A fight is won once its item is taken: the check's bit.

The code is called from:
  SideFind    14:7F5A (patches/crossed.py): a warp is taken: the dungeon and the cell Link is in
  SideEnter   14:5897: a side-view room is about to load: which one
  SideLoaded  01:7FB0 (patches/stairs.py): a room has loaded: the way back, is the boss there
  SideFrame   02:6240 (patches/doors.py): each frame, before patches/bossfights.py's: the fight's room is shut until it is won
  SideDrop    bank 5: the fish or the eagle is beaten: the item instead of the heart container
"""
from assembler import ASM, Assembler
from locations.enemyList import ENEMY_TYPES
from locations.pot import POT_BANK
from patches import bank3e, banks, stairs
from patches.bossfights import EXCLUDED, OPTIONS1
from roomEditor import RoomEditor

SIDE_BANK = banks.SIDE_FIGHTS
CODE, SIDES = 0x4000, 0x4800
MOST = 64
SOLID = 0x27, 0x2A, 0x42, 0x53, 0x66, 0x9D   # what else stands in a room: blade traps, lasers, owl statues, vacuums, crystal switches, statues
SIDE_ROOMS = {3: (0x1EF, 0x1FF), 6: (0x2F8, 0x2E8)}  # where the stairs lead, where the boss is
SIDE_WARPS = {3: (0x43, 0xEF, 24, 16), 6: (0x46, 0xF8, 72, 80)}  # (patches/stairs.py: $40 + the map: a warp into side view)
SIDE_STAIRS = {3: stairs.STAIRS_DOWN, 6: stairs.STAIRS_UP}
DOORS_STUB, CROSSED_STUB, ENTER_STUB, ENTER_FAR, DROP_STUB = 0x6240, 0x7F5A, 0x7FC6, 0x58BA, 0x7FC0  # (banks 2, 14, 14, 14, 5)

SIDE_ASM = """
    jp   SideFind               ; +0
    jp   SideEnter              ; +3
    jp   SideLoaded             ; +6
    jp   SideFrame              ; +9
    jp   SideDrop               ; +12

; e: a cell. hl: the fight there in the dungeon Link is in, its third byte. d: which boss, 0: no fight
FindSide:
    ld   hl, SIDES
.next:
    ld   a, [hl+]
    cp   $FE
    jr   z, .none
    ld   d, a
    ldh  a, [hDungeonNow]
    cp   d
    ld   a, [hl+]
    jr   nz, .no
    cp   e
    jr   z, .found
.no:
    ld   a, l
    add  a, $07
    ld   l, a
    jr   nc, .next
    inc  h
    jr   .next
.none:
    ld   d, $00
    ret
.found:
    ld   d, [hl]
    ret

; a: the boss whose side view hMapId and hMapRoom are, 0: another room
WhichSide:
    ldh  a, [hIsSideScrolling]
    and  a
    ret  z
    push bc
    ldh  a, [hMapRoom]
    ld   b, a
    ldh  a, [hMapId]
    ld   c, a
    cp   $03
    ld   a, b
    jr   nz, .eagle
    or   $10
    inc  a                      ; $EF, $FF
    jr   .is
.eagle:
    ld   a, c
    cp   $06
    ld   a, b
    jr   nz, .none
    or   $10
    cp   $F8                    ; $E8, $F8
.is:
    jr   nz, .none
    ld   a, c
    pop  bc
    ret
.none:
    pop  bc
    xor  a
    ret

; The save memory is on, and the taken checks are those of this game
Session:
    ld   a, SIDE_BANK
    push af
    ld   hl, POT_SESSION
    ld   a, $3E
    jp   $3FF5

; hl: a fight, as FindSide. Zero: its item was taken
Won:
    push de
    push bc
    push hl
    call Session
    pop  hl
    pop  bc
    ld   de, $0005
    add  hl, de
    ld   a, [hl+]
    ld   e, a
    ld   d, [hl]
    ld   a, e
    and  $07
    ld   h, $01
    jr   z, .bit
.shift:
    sla  h
    dec  a
    jr   nz, .shift
.bit:
    ld   a, h
    srl  d
    rr   e
    srl  d
    rr   e
    srl  d
    rr   e
    ld   d, $B3                 ; POT_PEND (patches/pots.py PotBit)
    ld   l, a
    ld   a, [de]
    cpl
    and  l
    pop  de
    ret

; A warp is taken (hMapId, hMapRoom: where to). e: Link's cell there, $FF: as the game finds it (patches/crossed.py FindCell)
SideFind:
    call WhichSide
    and  a
    jr   z, .game
    ld   b, a
    ld   a, [$DBAE]             ; wIndoorRoom: still the room he leaves
    ld   e, a
    call FindSide
    ld   a, d
    cp   b
    ret  z                      ; (and hDungeonNow stays)
.game:
    ld   a, SIDE_BANK
    push af
    ld   hl, FIND_CELL
    ld   a, CROSSED_BANK
    jp   $3FF5

; A side-view room is about to load. d: 1: hMapRoom is it, 0: as the game does. By a warp hMapRoom is the room already. When Link climbs or falls into
; the other one wIndoorRoom has moved a cell
SideEnter:
    call WhichSide
    and  a
    jr   z, .game
    ld   b, a
    ld   a, [$DBAE]
    ld   e, a
    ld   a, [$C124]             ; wRoomTransitionState
    ld   c, a
    and  a
    jr   z, .find
    ld   a, [$C125]             ; wRoomTransitionDirection: right, left, up, down
    ld   hl, .back
    add  a, l
    ld   l, a
    jr   nc, .add
    inc  h
.add:
    ld   a, [hl]
    add  a, e
    ld   e, a
.find:
    call FindSide
    ld   a, d
    cp   b
    jr   nz, .game
    ld   a, e
    ld   [$DBAE], a
    ld   a, c
    and  a
    jr   z, .load
    ld   a, [$C125]
    bit  1, a
    jr   z, .load
    ldh  a, [hMapRoom]
    xor  $10
    ldh  [hMapRoom], a
.load:
    ldh  a, [hMapRoom]          ; (the boss is not one of the enemies beaten just now: wEntitiesClearedRooms)
    ld   l, a
    ld   h, $CF
    ld   [hl], $00
    ld   d, $01
    ret
.game:
    ld   d, $00
    ret
.back:
    db   $FF, $01, $08, $F8

; A room has loaded (its objects, not its entities yet)
SideLoaded:
    call .side
    ld   a, SIDE_BANK
    push af
    ld   hl, LOADED
    ld   a, LOADED_BANK
    jp   $3FF5
.side:
    call WhichSide
    and  a
    ret  z
    ld   b, a
    ld   a, [$DBAE]
    ld   e, a
    call FindSide
    ld   a, d
    cp   b
    ret  nz
    push hl
    inc  hl
    ld   de, $D401              ; wWarp0MapCategory...: the way back
    ld   a, $01
    ld   [de], a
    ld   c, $04
.copy:
    inc  de
    ld   a, [hl+]
    ld   [de], a
    dec  c
    jr   nz, .copy
    pop  hl
    call Won
    ldh  a, [hRoomStatus]       ; not the room's own: that is of the dungeon's fish or eagle
    jr   z, .won
    and  $CF
    ldh  [hRoomStatus], a
    ld   a, $30
    ld   [$C190], a             ; (patches/bank3e.asm/bosssoulcheck.asm: a boss of a fight. He takes no soul)
    ret
.won:
    or   $20                    ; ROOM_STATUS_EVENT_2: no boss
    ldh  [hRoomStatus], a
    ret

; Each frame, before the room's event. The fight's room shuts once Link is in, and its event waits, until the fight is won
; (then he comes from the side view and the room loads again)
SideFrame:
    ld   a, [$DBAE]
    ld   e, a
    call FindSide
    ld   a, d
    and  a
    jr   z, .game
    ldh  a, [hIsSideScrolling]
    and  a
    ret  nz                     ; ($30 in $C190 would be a boss of patches/bossfights.py)
    call Won
    jr   nz, .fight
    ld   a, $01
    ld   [$C190], a             ; wShutterDoorEventExecuted: the doors stay open (patches/doors.py shuts them until a chest or a key is there)
    ld   a, [$C18E]             ; wRoomEvent: to beat all enemies for the doors is over too
    cp   $21
    jr   nz, .game
    xor  a
    ld   [$C18E], a
.game:
    ld   a, SIDE_BANK
    push af
    ld   hl, FRAME
    ld   a, FRAME_BANK
    jp   $3FF5
.fight:
    xor  a
    ld   [$C18E], a
    ld   a, [$C190]
    cp   $03                    ; (1: he has left in the middle of it, patches/freecamera.py DoorBack)
    jr   z, .game
    ldh  a, [hLinkPositionX]    ; (as CloseDoors, 02:5E7B)
    sub  $11
    cp   $7E
    jr   nc, .game
    ldh  a, [hLinkPositionY]
    sub  $16
    cp   $5E
    jr   nc, .game
    ld   a, [$C11C]             ; wLinkMotionState: not while he comes by the stairs
    cp   $02
    jr   nc, .game
    ld   a, $03
    ld   [$C190], a
    ld   a, [$C18A]             ; wShutterDoorsMask
    and  a
    jr   z, .game
    ld   [$C18B], a             ; wShutterDoorsMask2: all of them
    ld   a, $01
    ld   [$C18D], a             ; wEnqueueDoorsClosing
    ld   a, $04
    ld   [$C111], a
    ld   a, $10                 ; NOISE_SFX_DOOR_CLOSED
    ldh  [hNoiseSfx], a
    jr   .game

; bc: the beaten fish or eagle. d: 0: he is the dungeon's own (a heart container). Else he is gone, and his item lies there
SideDrop:
    ld   a, [$DBAE]
    ld   e, a
    call FindSide
    ld   a, d
    and  a
    ret  z
    push bc
    push hl
    push af
    ld   de, $0005
    add  hl, de
    ld   c, [hl]
    inc  hl
    ld   b, [hl]
    push bc
    call Session
    pop  bc
    call .spawn                 ; h: 1, de: the item
    ld   a, h
    pop  bc                     ; b: which boss
    pop  hl
    and  a
    jr   nz, .there
    call Won                    ; (patches/nothing.py: there was nothing in it, and it counts as taken)
    pop  bc
    ld   d, $01
    ret  nz                     ; no place for one more entity: again in the next frame
    jr   .gone
.there:
    ld   a, b
    pop  bc
    ld   hl, $4810              ; the eagle's falls on the roof (05:7591)
    cp   $06
    jr   z, .place
    ld   hl, $C210              ; the fish's: where he was
    add  hl, bc
    ld   a, [hl]
    ld   hl, $C200
    add  hl, bc
    ld   h, [hl]
    ld   l, a
.place:
    ld   a, l
    push af
    ld   a, h
    ld   hl, $C200              ; wEntitiesPosXTable, Y
    add  hl, de
    ld   [hl], a
    pop  af
    ld   hl, $C210
    add  hl, de
    ld   [hl], a
    xor  a
    ld   hl, $C310              ; wEntitiesPosZTable, SpeedZ: it hops up in side view by its Y
    add  hl, de
    ld   [hl], a
    ld   hl, $C320
    add  hl, de
    ld   [hl], a
    ld   hl, $C250              ; wEntitiesSpeedYTable
    add  hl, de
    ld   [hl], $F0
    ld   hl, $C480              ; wEntitiesPrivateCountdown3Table (as the heart container's)
    add  hl, de
    ld   [hl], $08
.gone:
    ld   hl, $C280              ; wEntitiesStatusTable
    add  hl, bc
    ld   [hl], $00
    ld   a, $1A                 ; NOISE_SFX_BOSS_EXPLOSION
    ldh  [hNoiseSfx], a
    ldh  a, [$FFB0]             ; hDefaultMusicTrack: the side view's song again
    ld   [$D368], a             ; wMusicTrackToPlay
    ldh  [$FFBD], a             ; hDefaultMusicTrackAlt
    ld   d, $01
    ret
.spawn:
    ld   a, SIDE_BANK
    push af
    ld   hl, $4006              ; PotSpawnAt
    ld   a, POT_BANK
    jp   $3FF5
"""


def _physics(rom, room):
    """How Link walks on the room's 10x8 cells (0: plain floor)"""
    at = stairs.PHYSICS[room >= 0x300]
    return [rom.banks[0x08][at + tile] for tile in RoomEditor(rom, room).getTileArray()]


def _fronts(doors, room):
    """The two cells in front of each of the room's doorways"""
    import doorrando
    home = doorrando.HOME[room]
    for a, b, way, at_a, at_b, _ in doors.doorways(home):
        if room in (a, b) and not doors.walled(home, room, b if room == a else a):
            at, last = (at_a, True) if room == a else (at_b, False)
            for n in (at, at + 1):
                yield (n, 6 if last else 1) if way == "v" else (8 if last else 1, n)


def sideSpot(rom, doors, room):
    """(x, y): where the stairs to the side view go: on the floor, not before a doorway, a chest or other stairs, and Link still gets by to
    everywhere. None: the room has no such place"""
    tiles, physics = RoomEditor(rom, room).getTileArray(), _physics(rom, room)
    entities = RoomEditor(rom, room).entities
    solid = {tuple(entity[:2]) for entity in entities if entity[2] in SOLID}
    taken = {(entity[0], entity[1] - up) for entity in entities for up in (0, 1)}  # (a heart in the air hides the cell above its own)
    floor = {(n % 10, n // 10) for n in range(80) if physics[n] == 0 and 0 < n % 10 < 9 and 0 < n // 10 < 7} - solid
    near = lambda x, y: ((x, y - 1), (x, y + 1), (x - 1, y), (x + 1, y))

    def reach(cells, start):
        found, new = {start}, [start]
        while new:
            new = [cell for one in new for cell in near(*one) if cell in cells and cell not in found and not found.add(cell)]
        return found

    fronts = set(_fronts(doors, room))
    ends = {(x, y) for pair in doors.new_stairs for there, x, y in pair if there == room}
    things = {(n % 10, n // 10) for n, tile in enumerate(tiles) if tile in (0xA0, 0xA1, *stairs.OWN_STAIRS)} | ends | solid | {(8, 1), (8, 2)}  # (what an event shows)
    best = []
    for x, y in sorted(floor - ends):
        around = {(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        if around & (fronts | things):
            continue
        rest = reach(floor, (x, y)) - {(x, y)}
        beside = [cell for cell in near(x, y) if cell in rest]
        if beside and fronts <= rest | things and reach(rest, beside[0]) == rest:
            best.append(((x, y) in taken, -len(around & floor), abs(x * 2 - 9) + abs(y * 2 - 7), x, y))
    return min(best)[3:] if best else None


def sideFights(doors):
    """{room: 3 or 6} of doorrando.Doors.fights"""
    return {room: name for room, name in doors.fights.items() if name in SIDE_ROOMS} if doors else {}


def sideFightRooms(rom, doors, fights):
    """After patches/fights.py fightRoom. The rooms' own enemies go. {room: (x, y)}: where the stairs are"""
    spots = {}
    for room in sorted(fights):
        re = RoomEditor(rom, room)  # (what counts when a room asks for all enemies goes too: Hinox, the horse heads...)
        re.entities = [entity for entity in re.entities if entity[2] not in ENEMY_TYPES and rom.banks[3][OPTIONS1 + entity[2]] & EXCLUDED]
        re.store(rom)
        spots[room] = sideSpot(rom, doors, room)
        assert spots[room], "no place for the stairs to a fight in %03X" % room
    return spots


def sideStairs(fights, spots):
    """For patches/stairs.py addStairs"""
    return [(room, *spots[room], SIDE_STAIRS[fights[room]], *SIDE_WARPS[fights[room]]) for room in sorted(fights)]


def _farCall(rom, bank_nr, addr, far, end):
    """A stub's far call (ld hl, address; ..., ld a, bank; jp $3FF5) goes elsewhere: far (bank, address). What it was"""
    bank, end = rom.banks[bank_nr], end - 0x4000
    jump = bank.index(b"\xC3\xF5\x3F", addr - 0x4000, end)
    at = bank.rindex(b"\x21", addr - 0x4000, jump - 4) if bank[jump - 5] != 0x21 else jump - 5
    there = bank[jump - 1], bank[at + 1] | bank[at + 2] << 8
    assert bank[jump - 2] == 0x3E and 0x4000 <= there[1] < 0x8000
    bank[at + 1:at + 3], bank[jump - 1] = far[1].to_bytes(2, "little"), far[0]
    return there


def _stub(rom, bank_nr, addr, code, end):
    code = bytes.fromhex(ASM(code, addr).decode())
    at = addr - 0x4000
    assert len(code) <= end - addr and not any(rom.banks[bank_nr][at:at + len(code)]), "%02X:%04X in use" % (bank_nr, addr)
    rom.banks[bank_nr][at:at + len(code)] = code


def sideFightCode(rom, layouts, fights, spots, items):
    """After patches/stairs.py, patches/doors.py and patches/bossfights.py. layouts: patches/crossed.py crossedLayouts, items: {room: the number of its check}"""
    bank = rom.banks[SIDE_BANK]
    assert not any(bank), "bank $%02X in use" % SIDE_BANK
    homes, data = stairs._homes(rom), b""
    where = {room: (map_nr, cell) for map_nr, layout in layouts.items() for cell, room in enumerate(layout) if room}
    for room, name in sorted(fights.items()):
        x, y = spots[room]
        data += bytes([*where[room], name, homes[room], room & 0xFF, x * 16 + 8, y * 16 + 16, items[room] & 0xFF, items[room] >> 8])
    assert len(fights) <= MOST
    bank[SIDES - 0x4000:SIDES - 0x4000 + len(data) + 1] = data + b"\xFE"

    far = [(SIDE_BANK, CODE + n * 3) for n in range(5)]
    find = _farCall(rom, 0x14, CROSSED_STUB, far[0], 0x7F92)
    loaded = _farCall(rom, 0x01, stairs.STUB_1, far[2], 0x7FD0)
    frame = _farCall(rom, 0x02, DOORS_STUB, far[3], 0x62A0)
    asm = Assembler()
    asm.process("\n".join("%s := $%04X" % pair for pair in (
        ("SIDE_BANK", SIDE_BANK), ("SIDES", SIDES), ("POT_SESSION", bank3e.POT_SESSION), ("POT_BANK", POT_BANK), ("CROSSED_BANK", find[0]), ("FIND_CELL", find[1]),
        ("LOADED_BANK", loaded[0]), ("LOADED", loaded[1]), ("FRAME_BANK", frame[0]), ("FRAME", frame[1]))) + SIDE_ASM, base_address=CODE, bank=SIDE_BANK)
    asm.link()
    code = list(asm.getSections())[0].data
    assert CODE + len(code) <= SIDES
    bank[:len(code)] = code

    # 14:5897, which room is it (patches/crossed.py: call LayoutNow; its own free bytes at ENTER_FAR)
    _stub(rom, 0x14, ENTER_FAR, """
        ld   a, $14
        push af
        ld   hl, $%04X
        ld   a, $%02X
        jp   $3FF5
    """ % far[1][::-1], 0x58C7)
    _stub(rom, 0x14, ENTER_STUB, """
        ldh  a, [hIsSideScrolling]
        and  a
        jp   z, $589F           ; LayoutNow
        ld   a, [$DBAF]         ; wCurrentBank: it need not be this one
        push af
        call $%04X
        pop  af
        ld   [$DBAF], a
        dec  d
        jp   nz, $589F
        scf                     ; (14:58D1: hMapRoom is it)
        ret
    """ % ENTER_FAR, 0x7FE0)
    rom.patch(0x14, 0x1897, ASM("call $589F"), ASM("call $%04X" % ENTER_STUB))
    # The fish and the eagle beaten (05:55BC, 05:7EA5)
    labels = {}
    code = ASM("""
        call side
        ret  nz
        call $7585              ; DropHeartContainer_05
        jp   $55BF
    eagle:
        call side
        ret  nz
        jp   $758C              ; .evilEagle
    side:
        ld   a, [$DBAF]
        push af
        call far
        pop  af
        ld   [$DBAF], a
        ld   a, d
        and  a
        ret
    far:
        ld   a, $05
        push af
        ld   hl, $%04X
        ld   a, $%02X
        jp   $3FF5
    """ % far[4][::-1], DROP_STUB, labels)
    _stub(rom, 0x05, DROP_STUB, "db " + ", ".join("$" + code.decode()[n:n + 2] for n in range(0, len(code), 2)), 0x8000)
    rom.patch(0x05, 0x15BC, ASM("call $7585"), ASM("jp $%04X" % DROP_STUB))
    rom.patch(0x05, 0x3EA5, ASM("jp z, $758C"), ASM("jp z, $%04X" % {name.lower(): addr for name, addr in labels.items()}["eagle"]))


def readSideFights(rom):
    """{room: 3 or 6}, from a ROM"""
    from patches.bossfights import hasFights
    if not hasFights(rom):
        return {}
    data, fights = rom.banks[SIDE_BANK][SIDES - 0x4000:], {}
    while data[0] != 0xFE and any(data[:9]):
        boss, map_nr, low = data[2:5]
        fights[low | (0x300 if map_nr == 0xFF else 0x200 if 6 <= map_nr < 0x1A else 0x100)] = boss
        data = data[9:]
    return fights
