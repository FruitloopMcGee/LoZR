"""Crossed doors between dungeons: the engine. Rooms of one dungeon lie on another's 8x8 map, and belong to that one then.

hMapId and hMapRoom stay the room's own map and number: its tiles, objects, enemies, events, chest and status go on as they are. The
dungeon Link is in is hDungeonNow: its keys, map, compass, beak and nightmare key, its map on the pause screen and on the map's pages, its
song, its name, its place to start again. Without crossed dungeons nothing of this is in the ROM, and hDungeonNow is another name of hMapId.

The game goes from room to room on the 8x8 maps of 14:4220. These have the seed's rooms (low bytes) for each dungeon, and CROSSED_BANK has:
  ORIGINS   the same shape: the map that the room of each cell is from. A scroll takes hMapId from it (14:5897), and so does the status of a
            room next to Link's (14:5838: two-sided doors, bombed walls, the minimap)
  OWNERS    by room (1xx, then 2xx): the dungeon it is in now, $FF: its own map. Each warp and a loaded game take hDungeonNow from it
  CELLS     by room, as OWNERS: its cell there (two rooms of a dungeon can have the same low byte, which is all that 00:193E looks for)
  GAME_MAPS the game's own 8x8 maps (gameLayout: the free camera)
(patches/slide.py: the other dungeon's tiles and colours in a scroll.)

What leads to the entrance (a miniboss's portal, a vacuum, Blaino's punch) leads to that of the dungeon the room is in now. The
entrance's own portal (19:4279) leads to the miniboss in its dungeon now, once he is beaten: to the last of PORTALS if there are more than
one, and there is none without any. Each miniboss room keeps its own mark for that (bit 0 of wHasInstrument, by the room's own map).
"""
import assembler
from assembler import ASM, Assembler
from patches import banks

from roomEditor import RoomEditor, ObjectWarp

CROSSED_BANK = banks.CROSSED
ORIGINS, OWNERS, CELLS, GAME_MAPS, SIGN_ADDR, CODE = 0x4000, 0x4500, 0x4700, 0x4900, 0x4CF0, 0x4D00
ENTRANCES = 0x4C40       # by map: the entrance's room
PORTALS = 0x4C48         # the minibosses with a portal: (the dungeon it is in now, its room, its map), $FE
DUNGEON_WARPS = 0x0201   # bank $19: by map, the rooms of the miniboss and the entrance, in any order
SIGN = b"CROSSED1"
LAYOUTS, LAYOUT_COUNT = 0x0220, 13   # bank $14: by map 0-$0A, then the Color Dungeon's, and Eagle's Tower's once its top fell
NO_CELL = 0xFE
# HRAM that neither the game nor another patch uses: $FF81-$FF8F
DUNGEON_NOW = 0xFF8F     # hDungeonNow
CELL_MAP = 0xFF8E        # the map that the room of a cell is from (CellMap)
ROOM_PAGES = 0xFF89      # 4 bytes, a bit for each low byte $40-$5F (Key Cavern's and Turtle Rock's): was the room last seen a 2xx one?
STUB_1, STUB_14, STUB_14B = 0x7F90, 0x7F92, 0x7F5A


def pageOf(map_nr):
    """The rooms of a map: 0x100 or 0x200 and up"""
    return 0x200 if 0x06 <= map_nr < 0x1A else 0x100


def crossedLayouts(doors):
    """{map: its 64 cells (full room numbers, 0: none)} of the dungeons that share rooms, from doorrando.Doors; {}: none do"""
    layouts = {dungeon - 1: layout for dungeon, layout in (doors.layouts if doors else {}).items()}
    if any(room >= 0x100 and room & 0xF00 != pageOf(map_nr) for map_nr, layout in layouts.items() for room in layout):
        return layouts
    return {}


def setConstants(layouts):
    """hDungeonNow, for all the patches' code (assembler.const: hMapId's address)"""
    if layouts:
        assembler.CONST_MAP["hDungeonNow"] = DUNGEON_NOW


def readLayouts(rom):
    """As crossedLayouts, from a ROM (only the dungeons with another map than the game's)"""
    if len(rom.banks) <= CROSSED_BANK or bytes(rom.banks[CROSSED_BANK][SIGN_ADDR - 0x4000:][:len(SIGN)]) != SIGN:
        return {}
    result = {}
    for map_nr in range(8):
        lows = rom.banks[0x14][LAYOUTS + map_nr * 64:][:64]
        origins = rom.banks[CROSSED_BANK][ORIGINS - 0x4000 + map_nr * 64:][:64]
        layout = [pageOf(origin) | low if low else 0 for low, origin in zip(lows, origins)]
        if layout != [pageOf(map_nr) | low if low else 0 for low in gameLayout(rom, map_nr)]:
            result[map_nr] = layout
    return result


def gameLayout(rom, map_nr):
    """The game's own 8x8 map (low bytes)"""
    return bytes(rom.banks[CROSSED_BANK][GAME_MAPS - 0x4000 + map_nr * 64:][:64])


CODE_ASM = """
CELL_MAP    := $%04X
ROOM_PAGES  := $%04X
TO_ORIGINS  := $%04X          ; ORIGINS - $4220
OWNERS      := $%04X
ENTRANCES   := $%04X
PORTALS     := $%04X
""" % (CELL_MAP, ROOM_PAGES, ORIGINS - 0x4220 & 0xFFFF, OWNERS, ENTRANCES, PORTALS) + """
    jp   SetDungeon             ; +0
    jp   CellMap                ; +3
    jp   EnterRoom              ; +6
    jp   FindCell               ; +9
    jp   FindPortal             ; +12
    jp   PortalWarp             ; +15

; As SetDungeon -> e: the room's cell on that dungeon's map, $FF: as the game finds it
FindCell:
    call SetDungeon
    ld   e, $FF
    ret  nc
    inc  h
    inc  h                      ; CELLS
    ld   e, [hl]
    ret

; Where the portal in this room leads -> d: map, e: room. d = $FE: it is not there yet
FindPortal:
    ld   d, $FE
    ld   hl, PORTALS
.next:
    ld   a, [hl+]
    cp   $FE
    ret  z
    ld   b, a                   ; the dungeon the miniboss is in
    ld   a, [hl+]
    ld   c, a                   ; his room
    ld   a, [hl+]               ; and map
    push hl
    add  a, $65                 ; wHasInstrument1 + map, bit 0: beaten
    ld   l, a
    ld   h, $DB
    ldh  a, [hMapId]
    add  a, $65
    cp   l
    jr   nz, .elsewhere
    ldh  a, [hMapRoom]
    cp   c
    jr   z, .here
.elsewhere:
    ldh  a, [hDungeonNow]
    cp   b
    jr   nz, .no
    bit  0, [hl]
    jr   z, .no
    ld   a, l
    sub  $65
    ld   d, a
    ld   e, c
.no:
    pop  hl
    jr   .next
.here:                          ; his room: to the entrance
    ld   d, $FE
    bit  0, [hl]
    pop  hl
    ret  z
    ldh  a, [hDungeonNow]
    ld   d, a
    add  a, LOW(ENTRANCES)
    ld   l, a
    ld   h, HIGH(ENTRANCES)
    ld   e, [hl]
    ret

; Link goes by the portal: wWarp0Map, Room, DestinationX, DestinationY
PortalWarp:
    call FindPortal
    ld   hl, $D402
    ld   a, d
    ld   [hl+], a
    ld   a, e
    ld   [hl+], a
    ld   a, $50
    ld   [hl+], a
    ld   [hl], $48
    ld   a, e
    cp   $64                    ; (as the game: Angler's Tunnel's miniboss)
    ret  nz
    ld   [hl], $28
    ret

; hDungeonNow for the room Link goes to by a warp (hMapId, hMapRoom). Carry: a room of OWNERS (hl: its place)
SetDungeon:
    ldh  a, [hMapId]
    cp   $08                    ; (no dungeon, the Egg, the Color Dungeon)
    jr   nc, .own
    ld   h, HIGH(OWNERS)
    cp   $06
    jr   c, .page
    inc  h
.page:
    ldh  a, [hMapRoom]
    ld   l, a
    ld   a, [hl]
    cp   $FF
    jr   z, .own
    ldh  [hDungeonNow], a
    scf
    ret
.own:
    ldh  a, [hMapId]
    ldh  [hDungeonNow], a
    and  a
    ret

; de: a cell in the 8x8 maps of bank $14 -> a and [CELL_MAP]: the map its room is from. Keeps bc, de
CellMap:
    ld   hl, TO_ORIGINS
    add  hl, de
    ld   a, [hl]
    cp   $FE                    ; (outside of the maps)
    jr   nz, .set
    ldh  a, [hDungeonNow]
.set:
    ldh  [CELL_MAP], a
    ret

; Link goes to the room of a cell (de), c: its low byte (14:58CE: a scroll, or the game loads the room a warp leads to)
EnterRoom:
    call CellMap
    ld   b, a
    ldh  [hMapId], a
    ; The game remembers which enemies are beaten in the last rooms by the room's low byte (wEntitiesClearedRooms): a room with the
    ; same one from the other half forgets them
    ld   e, $00
    ld   a, b
    cp   $06
    jr   c, .page
    cp   $1A
    ret  nc
    dec  e
.page:
    ld   a, c
    sub  $40
    cp   $20
    ret  nc
    rrca
    rrca
    rrca
    and  $03
    add  a, LOW(ROOM_PAGES)
    ld   l, a
    ld   h, HIGH(ROOM_PAGES)
    ld   a, c
    and  $07
    ld   b, a
    inc  b
    ld   d, $80
.shift:
    rlc  d
    dec  b
    jr   nz, .shift
    ld   a, [hl]
    xor  e
    and  d
    ret  z
    xor  [hl]
    ld   [hl], a
    ld   b, $CF                 ; wEntitiesClearedRooms + room
    xor  a
    ld   [bc], a
    ret

"""


def _stub(rom, bank_nr, addr, code):
    code = bytes.fromhex(ASM(code, addr).decode())
    bank = rom.banks[bank_nr]
    assert not any(bank[addr - 0x4000:addr - 0x4000 + len(code)]), "%02X:%04X in use" % (bank_nr, addr)
    bank[addr - 0x4000:addr - 0x4000 + len(code)] = code


def addCrossed(rom, layouts):
    """layouts: {map: the 64 cells of its 8x8 map, full room numbers (0: none)}, for all the dungeons that share rooms"""
    import patches.controls
    import patches.freecamera
    patches.freecamera.expandRom(rom)
    patches.controls.addFarCall37(rom)
    _setMaps(rom, layouts)
    asm = Assembler()
    asm.process(CODE_ASM, base_address=CODE, bank=CROSSED_BANK)
    asm.link()
    code = list(asm.getSections())[0].data
    bank = rom.banks[CROSSED_BANK]
    assert not any(bank[CODE - 0x4000:])
    bank[CODE - 0x4000:CODE - 0x4000 + len(code)] = code
    # (CODE_ASM's jumps)
    set_dungeon, cell_map, enter_room, find_cell, find_portal, portal_warp = range(CODE, CODE + 18, 3)

    # hMapId -> hDungeonNow in the game's code: what goes by the dungeon Link is in
    for bank_nr, addr in (
            (0x00, 0x1923),  # a warp: Eagle's Tower with its top down has another map
            (0x00, 0x1988), (0x00, 0x19AD),  # the place to start again (SetSpawnLocation)
            (0x01, 0x43AD), (0x01, 0x43CA),  # its keys, map, compass...
            (0x01, 0x43E1), (0x01, 0x43F4),  # the pause screen's map
            (0x01, 0x5608), (0x01, 0x6DF5),  # its number, the entrance's arrow
            (0x01, 0x5E6E),  # its keys, map, compass... go to the saved ones
            (0x02, 0x4174),  # its song
            (0x02, 0x6711), (0x02, 0x672A),  # LoadMinimap
            (0x02, 0x7A55),  # Face Shrine's room with two places on the map
            (0x14, 0x4E61),  # Manbo's Mambo
            (0x14, 0x583B), (0x14, 0x5856),  # the status of the room of a cell: its map
            (0x14, 0x5897), (0x14, 0x58B7)):  # a scroll
        rom.patch(bank_nr, addr & 0x3FFF, "F0F7", "F0%02X" % (DUNGEON_NOW & 0xFF))

    # A warp: hDungeonNow, and the room's cell on its map instead of the search for it (00:1910, in bank $14)
    _stub(rom, 0x14, STUB_14B, """
        push bc
        ld   hl, $%04X
        call far
        pop  bc
        ld   d, $00
        ld   a, e
        inc  a
        jr   nz, found
        ldh  a, [hDungeonNow]
        swap a
        ld   e, a
        ret
    found:
        pop  hl
        jp   $1948
    far:
        ld   a, $14
        push af
        ld   a, $%02X
        jp   $3FF5
    """ % (find_cell, CROSSED_BANK))
    rom.patch(0x00, 0x1910, ASM("ldh a, [hMapId]\nswap a\nld e, a\nld d, $00"), ASM("call $%04X" % STUB_14B), fill_nop=True)
    # A cell of the 8x8 maps (hl) -> e: its room, d: 0, [CELL_MAP]: the map it is from. And the same as Link goes to it (+ enter)
    _stub(rom, 0x14, STUB_14, """
        push bc
        push hl
        ld   bc, $%04X
        jr   go
    enter:
        call enterCell
        ld   a, e
        ldh  [hMapRoom], a
        ret
    enterCell:
        push bc
        push hl
        ld   bc, $%04X
    go:
        ld   d, h
        ld   e, l
        ld   a, [hl]
        ld   h, b
        ld   l, c
        ld   c, a
        push bc
        ld   a, [$DBAF]         ; wCurrentBank: it need not be this one
        push af
        call far
        pop  af
        ld   [$DBAF], a
        pop  bc
        ld   e, c
        ld   d, $00
        pop  hl
        pop  bc
        ret
    far:
        ld   a, $14
        push af
        ld   a, $%02X
        jp   $3FF5
    """ % (cell_map, enter_room, CROSSED_BANK))
    rom.patch(0x14, 0x1867, ASM("ld a, [hl]\nld e, a\nld d, $00"), ASM("call $%04X" % STUB_14), fill_nop=True)
    rom.patch(0x14, 0x186E, "F0F7", "F0%02X" % (CELL_MAP & 0xFF))
    rom.patch(0x14, 0x18CE, ASM("ld a, [hl]\nldh [hMapRoom], a"), ASM("call $%04X" % (STUB_14 + 7)))
    # A saved or a new game starts (01:538E)
    _stub(rom, 0x01, STUB_1, """
        ld   a, [$DBAF]
        push af
        call far
        pop  af
        ld   [$DBAF], a
        ld   a, $02             ; TILEMAP_INVENTORY
        ld   [$D6FF], a         ; wBGMapToLoad
        ret
    far:
        ld   a, $01
        push af
        ld   hl, $%04X
        ld   a, $%02X
        jp   $3FF5
    """ % (set_dungeon, CROSSED_BANK))
    rom.patch(0x01, 0x138E, ASM("ld a, $02\nld [$D6FF], a\nret"), ASM("jp $%04X" % STUB_1), fill_nop=True)
    # The portals (WarpEntityHandler)
    rom.patch(0x19, 0x027E, 0x0289, ASM("""
        ld   hl, $%04X
        call $4326
        ld   a, d
        cp   $FE
    """ % find_portal, 0x427E), fill_nop=True)
    rom.patch(0x19, 0x0324, 0x034B, ASM("""
        jr   go
    far:                        ; 19:4326: hl in CROSSED_BANK, keeps bc
        push bc
        ld   a, [$DBAF]
        push af
        call farCall
        pop  af
        ld   [$DBAF], a
        pop  bc
        ret
    farCall:
        ld   a, $19
        push af
        ld   a, $%02X
        jp   $3FF5
    go:
        ld   hl, $%04X
        call far
    """ % (CROSSED_BANK, portal_warp), 0x4324), fill_nop=True)


def _setMaps(rom, layouts):
    import patches.doors as doors
    bank, maps = rom.banks[CROSSED_BANK], rom.banks[0x14]
    assert not any(bank), "bank $%02X in use" % CROSSED_BANK
    size = LAYOUT_COUNT * 64
    game = bytes(maps[LAYOUTS:LAYOUTS + size])
    bank[SIGN_ADDR - 0x4000:SIGN_ADDR - 0x4000 + len(SIGN)] = SIGN
    bank[GAME_MAPS - 0x4000:GAME_MAPS - 0x4000 + size] = game
    bank[ORIGINS - 0x4000:OWNERS - 0x4000] = bytes([NO_CELL]) * (OWNERS - ORIGINS)
    for n in range(LAYOUT_COUNT):
        origin = {11: 0xFF, 12: 0x06}.get(n, n)
        bank[ORIGINS - 0x4000 + n * 64:ORIGINS - 0x4000 + n * 64 + 64] = bytes([origin]) * 64
    bank[OWNERS - 0x4000:OWNERS - 0x4000 + 0x200] = b"\xFF" * 0x200

    # Face Shrine has a room with two cells (02:7A55), Eagle's Tower another map once its top fell: not done
    assert not {5, 6} & set(layouts), "crossed doors in dungeon 6 or 7"
    look, origin = {}, {}
    minimaps = rom.banks[doors.MINIMAPS[0]]
    for map_nr in layouts:
        for n, low in enumerate(game[map_nr * 64:map_nr * 64 + 64]):
            if low:
                room = pageOf(map_nr) | low
                look[room], origin[room] = minimaps[doors.MINIMAPS[1] + map_nr * 64 + n], map_nr
    rooms = [room for layout in layouts.values() for room in layout if room]
    assert sorted(rooms) == sorted(origin), "not the rooms of these dungeons: %s" % ", ".join("%03X" % room for room in set(rooms) ^ set(origin))
    for map_nr, layout in layouts.items():
        assert len(layout) == 64
        for n, room in enumerate(layout):
            maps[LAYOUTS + map_nr * 64 + n] = room & 0xFF
            minimaps[doors.MINIMAPS[1] + map_nr * 64 + n] = look.get(room, 0x7D)
            if room:
                bank[ORIGINS - 0x4000 + map_nr * 64 + n] = origin[room]
                bank[OWNERS - 0x4000 + room - 0x100] = map_nr
                bank[CELLS - 0x4000 + room - 0x100] = n
        # the entrance (14:4DF1): each dungeon keeps its own, on the last row (an arrow below it shows its column)
        entrance = pageOf(map_nr) | maps[0x0DF1 + map_nr * 5 + 2]
        cell, old = layout.index(entrance), game.index(entrance & 0xFF, map_nr * 64) - map_nr * 64
        assert cell // 8 == 7, "the entrance %03X is not on the last row" % entrance
        maps[doors.START_PLACES[1] + map_nr] = cell
        rom.banks[doors.ENTRANCE_ARROWS[0]][doors.ENTRANCE_ARROWS[1] + map_nr * 2] += cell % 8 - old % 8
    doors.putPalettes(rom, _palettes(rom, layouts, origin))

    # the ways to the entrance
    entrances = [maps[0x0DF1 + map_nr * 5 + 2] for map_nr in range(8)]
    bank[ENTRANCES - 0x4000:ENTRANCES - 0x4000 + 8] = bytes(entrances)
    owner, portals = {room: map_nr for map_nr, layout in layouts.items() for room in layout if room}, []
    for map_nr, entrance in enumerate(entrances):
        two = rom.banks[0x19][DUNGEON_WARPS + map_nr * 2:DUNGEON_WARPS + map_nr * 2 + 2]
        room = two[0] if two[1] == entrance else two[1]
        portals += [owner.get(pageOf(map_nr) | room, map_nr), room, map_nr]
    bank[PORTALS - 0x4000:PORTALS - 0x4000 + len(portals) + 1] = bytes(portals) + b"\xFE"
    for room, now in owner.items():
        re = RoomEditor(rom, room)
        for obj in re.objects:
            if isinstance(obj, ObjectWarp) and obj.warp_type == 1 and obj.room == pageOf(origin[room]) | entrances[origin[room]] and now != origin[room]:
                obj.map_nr, obj.room = now, pageOf(now) | entrances[now]
                re.store(rom)


def _palettes(rom, layouts, origin):
    """patches/doors.py _setPalettes: for the rooms next to an entrance room with colours of its own (from another dungeon: patches/slide.py)"""
    import patches.doors as doors
    table = []
    for map_nr, layout in layouts.items():
        room, own, others, seen = getattr(doors.DUNGEONS.get(map_nr + 1), "ENTRANCE_COLORS", (None, None, None, ()))
        if room is None:
            continue
        doors.dropPalettes(rom, map_nr)
        cell = layout.index(room)
        for side, step in ((doors.TOP, -8), (doors.LEFT, -1), (doors.RIGHT, 1)):
            there = layout[cell + step] if step == -8 or 0 <= cell % 8 + step < 8 else 0
            if there and origin[there] == map_nr:
                if there in seen:
                    table.append((map_nr, room & 0xFF, doors.DIRECTIONS[side], others))
                for direction in range(4):
                    table.append((map_nr, there & 0xFF, direction, own if direction == doors.DIRECTIONS[side ^ 1] else others))
    return table
