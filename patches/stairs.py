"""Crossed doors: new stairs, pairs of plain stairs that the game does not have (doorrando.Doors.new_stairs).

The room data has no space for them, so they are not in it: STAIRS_BANK has a list of its own for each room, and as the room is loaded
(00:328E, the end of LoadRoom) their objects go into wRoomObjects and their warps into the free places of the game's list of warps.
  The game has one staircase a room (hStaircase and its place), and indoors only takes the first warp of the list. So the staircase next to
Link becomes the room's as he comes near it (02:5503), and its warp becomes the first when he takes it (02:5560). The room's own stairs are
in the list too, without a warp: theirs stays where it is, for a vacuum or a pit too.
  A new room's list is all that is needed: the warp itself goes as any other (patches/crossed.py: the dungeon and the cell of the room).

How they look: the game's stairs down (0xBE) are in every dungeon. Its stairs up (0xCB) are of the room's own tiles, which only some rooms
have (the others show a block or a statue there). So the new ones have an object of their own, STAIRS_UP, with four tiles that no room of a
dungeon uses, loaded with the tiles all dungeons share (00:2C66).

Read by patches/freecamera.py indoorObjects (and with it patches/slide.py): roomStairs.
"""
from assembler import ASM, Assembler
from patches import banks
from roomEditor import RoomEditor

STAIRS_BANK = banks.STAIRS_NEW
PAIRS, SIDES, ROOMS, LISTS, LISTS_END, CODE, TILES = 0x4000, 0x4300, 0x4400, 0x4A00, 0x6000, 0x6000, 0x6400
# PAIRS: SIGN, how many, then for each end: the room (2 bytes), its cell. ROOMS: by room (0x100 on), the address of its list, 0: none.
# LISTS, 8 bytes each: the cell (bit 7: the last one), the object (0: the room's own stairs), where Link stands on it (x, y), the warp's
# map, room, x, y. TILES: what 2D:4000 has, for the dungeons and for the rest
# SIDES: the stairs of fights in side view (patches/sidefights.py), how many, then the room (2 bytes), the cell, the object. They go one way: into
# side view (a warp of type 2), and have $40 + the map in the list
SIGN = b"STAIRS1"
STUB_1, STUB_2 = 0x7FB0, 0x62A0      # banks 1 and 2, free (behind patches/crossed.py's, patches/slide.py's)
OWN_STAIRS = (0xBE, 0xBF, 0xCB)      # the game's: down, down once something reveals them, up
STAIRS_DOWN = 0xBE
STAIRS_UP = 0x7A                     # no indoor room has it
UP_TILES = (0x5A, 0x61, 0x63, 0x71)  # (caves and houses use three of them, no dungeon does)
GAME_UP_TILES = (0x2D, 0x5080)       # as the first tileset of the rooms has them ($08-$0B)
SHARED_TILES, SHARED_SIZE = (0x2D, 0x4000), 0x600  # tiles $20-$7F of every room inside
# By object, for the rooms inside and the Color Dungeon: 4 tiles, how Link walks on it (bank $08)
TILEMAPS, PHYSICS = (0x03B0, 0x0760), (0x0BD4, 0x0CD4)
ATTRIBUTES, COLOR_ATTRIBUTES = 0x2076, 0x2000  # bank $1A, by map: the address in bank $23 of 4 attributes for each object; the Color Dungeon's


CODE_ASM = """
ROOMS     := $%04X
TILES     := $%04X
STAIRS_UP := $%02X
""" % (ROOMS, TILES, STAIRS_UP) + """
    jp   LoadStairs             ; +0
    jp   NearStairs             ; +3
    jp   TakeStairs             ; +6

; The tiles all rooms inside share (00:2C66)
SharedTiles:                    ; +9
    ld   hl, TILES
    ldh  a, [hMapId]
    inc  a                      ; ($FF: the Color Dungeon)
    cp   $09
    jr   c, .copy
    ld   hl, TILES + $600
.copy:
    ld   de, $9200
    ld   bc, $0600
    jp   $2914                  ; CopyData

; -> hl: this room's list. Zero: it has none
FindList:
    ld   a, [$DBA5]             ; wIsIndoor
    and  a
    ret  z
    ld   h, HIGH(ROOMS)
    ldh  a, [hMapId]
    cp   $06
    jr   c, .page
    inc  h
    inc  h
    cp   $1A
    jr   c, .page
    inc  h
    inc  h
    cp   $FF                    ; the Color Dungeon
    jr   z, .page
    ld   h, HIGH(ROOMS)
.page:
    ldh  a, [hMapRoom]
    add  a, a
    ld   l, a
    jr   nc, .low
    inc  h
.low:
    ld   a, [hl+]
    ld   h, [hl]
    ld   l, a
    ld   a, h
    and  a
    ret

; The room has been loaded: its new stairs
LoadStairs:
    call FindList
    ret  z
.next:
    ld   a, [hl+]
    ld   b, a                   ; the cell, bit 7: the last one
    ld   a, [hl+]
    and  a
    jr   z, .done
    ld   c, a
    ld   a, b
    and  $7F
    add  a, $11                 ; wRoomObjects
    ld   e, a
    ld   d, $D7
    ld   a, c
    ld   [de], a
    ld   a, [hl+]
    ldh  [hStaircasePosX], a
    ld   a, [hl+]
    ldh  [hStaircasePosY], a
    ld   a, $01                 ; STAIRCASE_INACTIVE
    ldh  [hStaircase], a
    ; its warp, if there is a free place of the 4: 5 bytes from wWarpStructs ($D401) + hFreeWarpDataAddress, its cell in wWarpPositions ($D416)
    ldh  a, [$FFE6]
    cp   $14
    jr   nc, .done
    ld   e, a
    ld   d, $D4
    ld   c, $15
.place:
    inc  c
    sub  $05
    jr   nc, .place
    inc  e
    ld   a, $01
    ld   [de], a
    inc  e
    ld   a, [hl+]
    ld   [de], a
    inc  e
    ld   a, [hl+]
    ld   [de], a
    inc  e
    ld   a, [hl+]
    ld   [de], a
    inc  e
    ld   a, [hl]
    ld   [de], a
    ld   a, e
    ldh  [$FFE6], a
    ld   e, c
    ld   a, b
    and  $7F
    ld   [de], a
.done:
    bit  7, b
    ret  nz
    ld   a, l
    or   $07
    ld   l, a
    inc  hl
    jr   .next

; The stairs Link is near become the room's: the only ones the game looks at
NearStairs:
    call FindList
    ret  z
.next:
    ld   a, [hl+]
    ld   b, a
    ld   a, [hl+]
    and  a
    jr   nz, .there
    ld   a, b                   ; the room's own: they can be hidden still
    and  $7F
    add  a, $11
    ld   e, a
    ld   d, $D7
    ld   a, [de]
    cp   $BE
    jr   z, .there
    cp   $BF
    jr   z, .there
    cp   $CB
    jr   nz, .no
.there:
    ldh  a, [hLinkPositionX]
    sub  [hl]
    add  a, $08
    cp   $10
    jr   nc, .no
    inc  hl
    ldh  a, [hLinkPositionY]
    sub  [hl]
    add  a, $08
    cp   $10
    jr   nc, .no
    ld   a, [hl-]
    ldh  [hStaircasePosY], a
    ld   a, [hl]
    ldh  [hStaircasePosX], a
    ret
.no:
    bit  7, b
    ret  nz
    ld   a, l
    or   $07
    ld   l, a
    inc  hl
    jr   .next

; Link takes the stairs: the warp of new ones becomes the first, which the game goes by
TakeStairs:
    call FindList
    ret  z
.next:
    ld   a, [hl+]
    ld   b, a
    ld   a, [hl+]
    and  a
    jr   z, .no
    ldh  a, [hStaircasePosX]
    cp   [hl]
    jr   nz, .no
    inc  hl
    ldh  a, [hStaircasePosY]
    cp   [hl]
    jr   nz, .no
    inc  hl
    ld   a, b
    and  $7F
    ld   [$D416], a             ; wWarp0PositionTileIndex
    ld   de, $D401              ; wWarp0MapCategory
    ld   a, $01
    ld   [de], a
    ld   b, $04
.copy:
    inc  de
    ld   a, [hl+]
    ld   [de], a
    dec  b
    jr   nz, .copy
    ret
.no:
    bit  7, b
    ret  nz
    ld   a, l
    or   $07
    ld   l, a
    inc  hl
    jr   .next
"""

# With stairs into side view. hl: the warp's map in the list -> a: the warp's type; its map
SIDE_ASM = """
WarpType:
    ld   a, [hl]
    and  $F8
    cp   $40
    ld   a, $01
    ret  nz
    inc  a
    ret
WarpMap:
    ld   a, [hl+]
    cp   $48
    ret  nc
    and  $07
    ret
"""


def _sideCode(code):
    for old, new in (("""    ld   a, $01
    ld   [de], a
    inc  e
    ld   a, [hl+]
""", """    call WarpType
    ld   [de], a
    inc  e
    call WarpMap
"""), ("""    ld   a, $01
    ld   [de], a
    ld   b, $04
""", """    call WarpType
    ld   [de], a
    inc  de
    call WarpMap
    ld   [de], a
    ld   b, $03
""")):
        assert code.count(old) == 1
        code = code.replace(old, new)
    return code + SIDE_ASM


def _put(rom, bank_nr, addr, code):
    bank, at = rom.banks[bank_nr], addr & 0x3FFF
    assert not any(bank[at:at + len(code)]), "%02X:%04X in use" % (bank_nr, addr)
    bank[at:at + len(code)] = code


def _homes(rom):
    """{room of a dungeon: its map}: by the game's own 8x8 maps"""
    from patches import crossed
    signed = bytes(rom.banks[crossed.CROSSED_BANK][crossed.SIGN_ADDR - 0x4000:][:len(crossed.SIGN)]) == crossed.SIGN
    homes = {}
    for map_nr, n in [(n, n) for n in range(8)] + [(crossed.COLOR, crossed.COLOR_LAYOUT)]:
        layout = crossed.gameLayout(rom, n) if signed else rom.banks[0x14][crossed.LAYOUTS + n * 64:][:64]
        homes.update({room: map_nr for room in crossed.gameRooms(layout, map_nr) if room})
    return homes


def addStairs(rom, new_stairs, side=()):
    """new_stairs: [((room, x, y), (room, x, y))]: the first end goes down, the second up. x, y: the cell. After patches/crossed.py
    side: patches/sidefights.py sideStairs"""
    if not new_stairs and not side:
        return
    import patches.controls
    import patches.freecamera
    patches.freecamera.expandRom(rom)
    patches.controls.addFarCall37(rom)
    bank = rom.banks[STAIRS_BANK]
    assert not any(bank), "bank $%02X in use" % STAIRS_BANK
    pairs = SIGN + bytes([len(new_stairs)]) + b"".join(bytes([room & 0xFF, room >> 8, y << 4 | x]) for pair in new_stairs for room, x, y in pair)
    assert len(pairs) <= SIDES - PAIRS

    maps, lists = _homes(rom), {}
    for one, other in new_stairs:
        for down, (room, x, y), (to, to_x, to_y) in ((True, one, other), (False, other, one)):
            assert 0 <= x < 10 and 0 <= y < 8 and room in maps and to in maps, "new stairs in %03X" % room
            lists.setdefault(room, []).append((y << 4 | x, STAIRS_DOWN if down else STAIRS_UP, maps[to], to & 0xFF, to_x * 16 + 8, to_y * 16 + 16))
    for room, x, y, obj, *warp in side:
        lists.setdefault(room, []).append((y << 4 | x, obj, *warp))
    at = LISTS
    for room, stairs in sorted(lists.items()):
        own = [obj.y << 4 | obj.x for obj in RoomEditor(rom, room).objects if obj.type_id in OWN_STAIRS]
        stairs += [(cell, 0, 0, 0, 0, 0) for cell in own]
        assert len(set(cell for cell, *_ in stairs)) == len(stairs), "two stairs in one place in %03X" % room
        _put(rom, STAIRS_BANK, ROOMS + (room - 0x100) * 2, at.to_bytes(2, "little"))
        for n, (cell, obj, *warp) in enumerate(stairs):
            last = 0x80 if n == len(stairs) - 1 else 0
            _put(rom, STAIRS_BANK, at, bytes([cell | last, obj, (cell & 0x0F) * 16 + 8, (cell >> 4) * 16 + 16] + warp))
            at += 8
    assert at <= LISTS_END
    _put(rom, STAIRS_BANK, PAIRS, pairs)
    sides = bytes([len(side)]) + b"".join(bytes([room & 0xFF, room >> 8, y << 4 | x, obj]) for room, x, y, obj, *_ in side)
    assert len(sides) <= ROOMS - SIDES
    _put(rom, STAIRS_BANK, SIDES, sides)

    asm = Assembler()
    asm.process(_sideCode(CODE_ASM) if side else CODE_ASM, base_address=CODE, bank=STAIRS_BANK)
    asm.link()
    code = list(asm.getSections())[0].data
    assert CODE + len(code) <= TILES
    _put(rom, STAIRS_BANK, CODE, code)
    load, near, take, shared = range(CODE, CODE + 12, 3)

    # LoadRoom is done with the room's objects: PadRoomObjectsArea
    _put(rom, 0x01, STUB_1, bytes.fromhex(ASM("""
        ld   a, [$DBAF]         ; wCurrentBank: it need not be this one
        push af
        call far
        pop  af
        ld   [$DBAF], a
        ld   bc, $6CA5
        ret
    far:
        ld   a, $01
        push af
        ld   hl, $%04X
        ld   a, $%02X
        jp   $3FF5
    """ % (load, STAIRS_BANK), STUB_1).decode()))
    rom.patch(0x01, 0x2CCE, ASM("ld bc, $6CA5"), ASM("call $%04X" % STUB_1))
    # The staircase (after renderTranscientVFXs): each frame, and as Link takes it
    labels = {}
    _put(rom, 0x02, STUB_2, bytes.fromhex(ASM("""
        ldh  a, [$FFAC]         ; hStaircase
        and  a
        ret  z
        ld   hl, $%04X
        call far
        ldh  a, [$FFAC]
        and  a
        ret
    take:
        ld   hl, $%04X
        call far
        jp   $0C89              ; ApplyMapFadeOutTransitionWithSound
    far:
        ld   a, [$DBAF]
        push af
        call farCall
        pop  af
        ld   [$DBAF], a
        ret
    farCall:
        ld   a, $02
        push af
        ld   a, $%02X
        jp   $3FF5
    """ % (near, take, STAIRS_BANK), STUB_2, labels).decode()))
    take_stub = {name.lower(): addr for name, addr in labels.items()}["take"]
    rom.patch(0x02, 0x1503, ASM("ldh a, [$FFAC]\nand a"), ASM("call $%04X" % STUB_2))
    rom.patch(0x02, 0x1560, ASM("call $0C89"), ASM("call $%04X" % take_stub))
    _setLook(rom, shared)


def _setLook(rom, shared):
    """STAIRS_UP: Link walks on it as on the stairs down, and it has their colours (the walls' or the status bar's: every room has them)"""
    tiles = rom.banks[SHARED_TILES[0]][SHARED_TILES[1] - 0x4000:][:SHARED_SIZE]
    _put(rom, STAIRS_BANK, TILES + SHARED_SIZE, tiles)
    for n, tile in enumerate(UP_TILES):
        at = GAME_UP_TILES[1] - 0x4000 + n * 16
        tiles[(tile - 0x20) * 16:(tile - 0x20) * 16 + 16] = rom.banks[GAME_UP_TILES[0]][at:at + 16]
    _put(rom, STAIRS_BANK, TILES, tiles)
    rom.patch(0x00, 0x2C66, ASM("""
        ld   a, $0D
        call $0813
        ld   hl, $4000
        ld   de, $9200
        ld   bc, $0600
        call $2914
    """), ASM("""
        ld   a, $%02X
        call $080C              ; SwitchBank
        call $%04X
        ld   a, $0D             ; (what the rest needs)
        call $0813              ; SwitchAdjustedBank
    """ % (STAIRS_BANK, shared)), fill_nop=True)
    for tilemap, physics in zip(TILEMAPS, PHYSICS):
        rom.banks[0x08][tilemap + STAIRS_UP * 4:tilemap + STAIRS_UP * 4 + 4] = bytes(UP_TILES)
        rom.banks[0x08][physics + STAIRS_UP] = rom.banks[0x08][physics + STAIRS_DOWN]
    pointers = rom.banks[0x1A][ATTRIBUTES:ATTRIBUTES + 16]
    for at in [int.from_bytes(pointers[n:n + 2], "little") - 0x4000 for n in range(0, 16, 2)] + [COLOR_ATTRIBUTES]:
        rom.banks[0x23][at + STAIRS_UP * 4:at + STAIRS_UP * 4 + 4] = rom.banks[0x23][at + STAIRS_DOWN * 4:at + STAIRS_DOWN * 4 + 4]


def readStairs(rom):
    """new_stairs of a ROM"""
    if len(rom.banks) <= STAIRS_BANK or bytes(rom.banks[STAIRS_BANK][:len(SIGN)]) != SIGN:
        return []
    data = rom.banks[STAIRS_BANK][len(SIGN):SIDES - 0x4000]
    ends = [(data[at] | data[at + 1] << 8, data[at + 2] & 0x0F, data[at + 2] >> 4) for at in range(1, 1 + data[0] * 6, 3)]
    return list(zip(ends[::2], ends[1::2]))


def roomStairs(rom, room):
    """[(x, y, object)] of the new stairs in a room"""
    side, at = [], SIDES - 0x4000
    if len(rom.banks) > STAIRS_BANK and bytes(rom.banks[STAIRS_BANK][:len(SIGN)]) == SIGN:
        side = [rom.banks[STAIRS_BANK][n:n + 4] for n in range(at + 1, at + 1 + rom.banks[STAIRS_BANK][at] * 4, 4)]
    return [(cell & 0x0F, cell >> 4, obj) for low, high, cell, obj in side if low | high << 8 == room] + [(x, y, STAIRS_DOWN if down else STAIRS_UP) for pair in readStairs(rom) for down, (there, x, y) in zip((True, False), pair) if there == room]
