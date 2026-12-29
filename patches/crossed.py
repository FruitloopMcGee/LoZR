"""Crossed doors between dungeons: the engine. Rooms of one dungeon lie on another's 8x8 map, and belong to that one then.

hMapId and hMapRoom stay the room's own map and number: its tiles, objects, enemies, events, chest and status go on as they are. The
dungeon Link is in is hDungeonNow: its keys, map, compass, beak and nightmare key, its map on the pause screen and on the map's pages, its
song, its name, its place to start again. Without crossed dungeons nothing of this is in the ROM, and hDungeonNow is another name of hMapId.
Maps are 0-7, and $FF for the Color Dungeon (its rooms: 3xx), in all that is here.

The game goes from room to room on the 8x8 maps of 14:4220. Here CROSSED_BANK has them, with up to 4 floors for each dungeon: wIndoorRoom, the cell
Link is in, has the floor in its bits 6 and 7 (the game's own numbers are below 64). No doorway leads from one floor to another, but stairs do.
  LOWS      a page (256 cells) for each of the game's maps: the low bytes of the seed's rooms
  ORIGINS   the same shape: the map that the room of each cell is from (NONE: no room there). A scroll takes hMapId from it (14:5897), and so does the status of a
            room next to Link's (14:5838: two-sided doors, bombed walls, the minimap)
  LOOKS     by room (1xx, 2xx, 3xx): how it is on the pause screen's map
  OWNERS    by room (1xx, 2xx, 3xx): the dungeon it is in now, NONE: its own map. Each warp and a loaded game take hDungeonNow from it
  CELLS     by room, as OWNERS: its cell there (two rooms of a dungeon can have the same low byte, which is all that 00:193E looks for)
  GAME_MAPS the game's own 8x8 maps (gameLayout: the free camera)
(patches/slide.py: the other dungeon's tiles and colours in a scroll.)

Eagle's Tower has another 8x8 map (TOWER_DOWN) once its top fell: SHADOWS take the places of four rooms. Here the dungeon that has those
four rooms now has the two maps. Link in one of SHADOWS before that (by the roof): the second one too, or he would come into the room below.

What leads to the entrance (a miniboss's portal, a vacuum, Blaino's punch) leads to that of the dungeon the room is in now. The
entrance's own portal (19:4279) leads to the miniboss in its dungeon now, once he is beaten: to the last of PORTALS if there are more than
one, and there is none without any. Each miniboss room keeps its own mark for that (bit 0 of wHasInstrument, by the room's own map).
The Color Dungeon's entrance has no portal: its miniboss rooms' portals lead there, not back.
"""
import assembler
from assembler import ASM, Assembler
from patches import banks

from roomEditor import RoomEditor, ObjectWarp

CROSSED_BANK = banks.CROSSED
LOOKS, OWNERS, CELLS, GAME_MAPS, SIGN_ADDR, CODE = 0x4000, 0x4500, 0x4800, 0x4B00, 0x4E60, 0x4F00
LOWS, ORIGINS = 0x5800, 0x6500
NO_ROOM = 0x7D           # on the pause screen's map
FLOORS = 0x4E41          # by map: how many floors it has (the Color Dungeon's before it: $FF)
FLOOR_TILE = 0x9D2A      # below the dungeon's number
ENTRANCES = 0x4E51       # by map: the entrance's room (the Color Dungeon's before it: $FF)
PORTALS = 0x4E70         # the minibosses with a portal: (the dungeon it is in now, its room, its map), $FE
DUNGEON_WARPS = 0x0201   # bank $19: by map, the rooms of the miniboss and the entrance, in any order
SIGN = b"CROSSED3"
LAYOUTS, LAYOUT_COUNT = 0x0220, 13   # bank $14: by map 0-$0A, then the Color Dungeon's, and Eagle's Tower's once its top fell
COLOR, TOWER = 0xFF, 0x06            # maps
COLOR_LAYOUT, TOWER_DOWN = 11, 12    # and the places of their 8x8 maps
COLOR_BOSS_CELL = 0x19
BLAINO_WARPS = {0x164: 0x174}        # in Angler's Tunnel his punch leads to this room (patches/enemies.py), not to the entrance: here it does
NONE = 0xFE
SHADOWS = {0x222: 0x22B, 0x223: 0x22C, 0x226: 0x22D, 0x227: 0x22E}  # Eagle's Tower, once its top fell: these are there instead
# HRAM that neither the game nor another patch uses: $FF81-$FF8F
DUNGEON_NOW = 0xFF8F     # hDungeonNow
CELL_MAP = 0xFF8E        # the map that the room of a cell is from (CellMap)
RECENT_PAGES = 0xFF88    # 6 bytes, as wRecentRooms: the high byte of the room's number
STUB_1, STUB_14, STUB_14B, STUB_7, STUB_0, STUB_21, STUB_2 = 0x7F90, 0x7F92, 0x7F5A, 0x7F90, 0x0780, 0x7E80, 0x7FC6
ARROW_STUB = 0x7F70      # bank 1
HIDDEN = (0x186, 0x1C2, 0x1C5)  # rooms that the game leaves out of the pause screen's map: a hole between rooms from elsewhere, so they are on it here
MINIMAP_STYLES = 0x0385  # bank 1: by map (the Color Dungeon $0F): how the pause screen shows it (Eagle's Tower: in four parts)
ENTRANCE_ARROW = 0x9E0B  # below the first column of that map
ASM_TOWER = bytes((0xFE, TOWER, 0x28))  # cp $06, jr z
COLOR_START = 0x19B4     # bank 0: the Color Dungeon's entrance's cell


# Colours of its own that a room has (21:51F6, by number): the background's, and the last two of the sprites'. The game loads them on the way in
# from the rooms beside it (ROOM_PALETTES), and leaves the last ones where nothing shows them: here each room has its own
BG_SETS = {0x117: 0x01, 0x152: 0x03, 0x17B: 0x0C, 0x181: 0x06, 0x19A: 0x06, 0x19D: 0x06, 0x1A1: 0x05, 0x20E: 0x07, 0x2E8: 0x08, 0x2F8: 0x08}
SPRITE_SETS = {0x101: 0x02, 0x111: 0x0A, 0x12B: 0x10, 0x185: 0x0E, 0x1CE: 0x12, 0x1FF: 0x0D, 0x213: 0x13, 0x254: 0x0A, 0x2E8: 0x08, 0x2F8: 0x08}
SPRITES_STAY = (0x101, 0x111, 0x12B, 0x1FF)  # (the game keeps these for the rooms after them)
MAP_SETS = {0: 0x00, 2: 0x02, 3: 0x0B, 4: 0x04, 5: 0x11, 6: 0x09, 7: 0x0F}  # the ones of the maps (1, the Color Dungeon: not in that list)
ROOM_PALETTES, ROOM_PALETTES_COUNT = 0x123A, 45  # bank $21: (map, the room Link leaves, the way: right, left, up, down, or 4: a warp to it, $80 | the
#   number, + $40: only the sprites). For crossed dungeons they are in CROSSED_BANK, but those for a warp (the game loads these at once)
MORE_PALETTES = 0x5400
COLOR_ROOMS = 0x7200     # the rooms of the Color Dungeon with a palette of their own: (low byte, where it goes: $DCxx, its 8 bytes), $FF
# bank $36: which one, by room (0: none), the same for the last sprites' palette (BOSS_SPRITES: the last two), and the addresses of those
COLOR_ROOM_SETS, COLOR_ROOM_SPRITES, COLOR_SETS, BOSS_SPRITES, BOSS_COLORS = 0x2D11, 0x2D27, 0x2D3B, 0x80, 0x2D01


def pageOf(map_nr):
    """The rooms of a map: 0x100, 0x200 or 0x300 and up"""
    return 0x300 if map_nr == COLOR else 0x200 if 0x06 <= map_nr < 0x1A else 0x100


def layoutOf(map_nr):
    """The place of a map's 8x8 rooms in the game's list"""
    return COLOR_LAYOUT if map_nr == COLOR else map_nr


def minimapAt(map_nr):
    """In bank 2: what each of a map's 8x8 rooms is on the pause screen's map (02:6717, 02:6737)"""
    return {COLOR: 0x26B9, TOWER_DOWN: 0x2679}.get(map_nr, 0x2479 + map_nr * 64)


def towerDown(layout):
    """The 8x8 map of the dungeon that has Eagle's Tower's top, once that fell"""
    return [SHADOWS.get(room, room) for room in layout]


def gameRooms(lows, map_nr):
    """The full numbers of an 8x8 map's low bytes, 0: none. (The Color Dungeon has a room 0x300, its boss's, and patches/enemies.py puts $FF
    where it has none)"""
    rooms = [pageOf(map_nr) | low if low and (map_nr != COLOR or low != 0xFF) else 0 for low in lows]
    if map_nr == COLOR:
        rooms[COLOR_BOSS_CELL] = 0x300
    return rooms


def crossedLayouts(doors):
    """{map: the 64 cells of each of its floors (full room numbers, 0: none)} of the dungeons that share rooms, from doorrando.Doors; {}: none do"""
    return {dungeon - 1 & 0xFF: layout for dungeon, layout in (doors.layouts if doors else {}).items()}


def setConstants(layouts):
    """hDungeonNow, for all the patches' code (assembler.const: hMapId's address)"""
    if layouts:
        assembler.CONST_MAP["hDungeonNow"] = DUNGEON_NOW


def readLayouts(rom):
    """As crossedLayouts, from a ROM"""
    if len(rom.banks) <= CROSSED_BANK or bytes(rom.banks[CROSSED_BANK][SIGN_ADDR - 0x4000:][:len(SIGN)]) != SIGN:
        return {}
    result = {}
    for map_nr in sorted(set(rom.banks[CROSSED_BANK][OWNERS - 0x4000:][:0x300]) - {NONE}):
        at = layoutOf(map_nr) * 256
        lows, origins = (rom.banks[CROSSED_BANK][start - 0x4000 + at:][:256] for start in (LOWS, ORIGINS))
        layout = [pageOf(origin) | low if origin != NONE else 0 for low, origin in zip(lows, origins)]
        while not any(layout[-64:]):
            del layout[-64:]
        result[map_nr] = layout
    return result


def gameLayout(rom, layout_nr):
    """The game's own 8x8 map (low bytes)"""
    return bytes(rom.banks[CROSSED_BANK][GAME_MAPS - 0x4000 + layout_nr * 64:][:64])


CODE_ASM = """
CELL_MAP    := $%04X
RECENT_PAGES := $%04X
LOWS        := $%04X
TO_ORIGINS  := $%02X            ; ORIGINS - LOWS, in pages
LOOKS       := $%04X
NO_ROOM     := $%02X
OWNERS      := $%04X
ENTRANCES   := $%04X
PORTALS     := $%04X
PALETTES    := $%04X
NONE        := $%02X
COLOR_ROOMS := $%04X
""" % (CELL_MAP, RECENT_PAGES, LOWS, ORIGINS - LOWS >> 8, LOOKS, NO_ROOM, OWNERS, ENTRANCES, PORTALS, MORE_PALETTES, NONE, COLOR_ROOMS) + """
; (and COLOR_LAYOUT, TOWER_DOWN, TOWER_IS: the dungeon that has Eagle's Tower's top, TOWER_MAP: Eagle's Tower, if its rooms are here: addCrossed)
    jp   SetDungeon             ; +0
    jp   CellMap                ; +3
    jp   EnterRoom              ; +6
    jp   FindCell               ; +9
    jp   FindPortal             ; +12
    jp   PortalWarp             ; +15
    jp   RecentRoom             ; +18
    jp   RoomPalettes           ; +21
    jp   ColorRoom              ; +24
    jp   Minimap                ; +27
    jp   FloorName              ; +30

; As the game does with its own list (21:518B): the colours for this way into a room
RoomPalettes:
    ld   hl, PALETTES
.next:
    ld   a, [hl+]
    cp   NONE
    ret  z
    ld   b, a
    ldh  a, [hMapId]
    cp   b
    jr   nz, .no
    ldh  a, [hMapRoom]          ; the one Link leaves (or warps to)
    cp   [hl]
    jr   nz, .no
    inc  hl
    ld   a, [$C125]             ; wRoomTransitionDirection
    cp   [hl]
    jr   nz, .no2
    inc  hl
    ld   a, [hl]
    ld   [$DDD2], a             ; wPaletteToLoadForTileMap
    ret
.no:
    inc  hl
.no2:
    inc  hl
    inc  hl
    jr   .next

; A warp into the Color Dungeon took its palettes. The game has another last one for some rooms (36:6D4D), but takes the usual one after that
; (there are no warps to them): the holes in 0x307 that should be blue were orange
ColorRoom:
    ld   hl, COLOR_ROOMS
.next:
    ld   a, [hl+]
    cp   $FF
    ret  z
    ld   b, a
    ld   a, [hl+]
    ld   e, a
    ld   d, $DC                 ; wBGPal1...
    ldh  a, [hMapRoom]
    cp   b
    jr   z, .found
    ld   a, l
    add  a, $08
    ld   l, a
    jr   .next
.found:
    ld   c, $08
.copy:
    ld   a, [hl+]
    ld   b, a
    ld   a, [$DDD5]             ; wPaletteUnknownE: only the ones to fade to (WRAM bank 2)
    and  a
    jr   nz, .fade
    ld   a, b
    ld   [de], a
.fade:
    ld   a, $02
    ldh  [$FF70], a             ; rSVBK
    ld   a, b
    ld   [de], a
    xor  a
    ldh  [$FF70], a
    inc  e
    dec  c
    jr   nz, .copy
    jr   .next

; As SetDungeon -> e: the room's cell on that dungeon's map, $FF: as the game finds it
FindCell:
    call SetDungeon
    ld   e, $FF
    ret  nc
    inc  h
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
    add  a, LOW(ENTRANCES)      ; ($FF: the byte before)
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
    ld   h, HIGH(OWNERS)
    cp   $06
    jr   c, .page
    inc  h
    cp   $08
    jr   c, .page
    inc  h
    inc  a                      ; ($FF: the Color Dungeon. No dungeon, the Egg: none)
    jr   nz, .own
.page:
    ldh  a, [hMapRoom]
    ld   l, a
    ld   a, [hl]
    cp   NONE
    jr   z, .own
    ldh  [hDungeonNow], a
    scf
    ret
.own:
    ldh  a, [hMapId]
    ldh  [hDungeonNow], a
    and  a
    ret

; -> h: the page in LOWS of the dungeon Link is in. Keeps bc, de, l
LayoutPage:
    ldh  a, [hDungeonNow]
    cp   TOWER_IS
    jr   nz, .plain
    call Down
    ld   a, TOWER_DOWN
    jr   nz, .index
    ldh  a, [hDungeonNow]
.plain:
    cp   $0B
    jr   c, .index
    ld   a, COLOR_LAYOUT
.index:
    add  a, HIGH(LOWS)
    ld   h, a
    ret

; Eagle's Tower's top is in this dungeon. z: it did not fall yet
Down:
    ldh  a, [hMapId]
    sub  TOWER_MAP
    jr   nz, .fallen
    ldh  a, [hMapRoom]
    sub  $23                    ; the room of another boss (patches/enemies.py) is on the first map only
    ret  z
    sub  $08                    ; Link is in one of SHADOWS?
    cp   $04
    sbc  a
    and  a
    ret  nz
.fallen:
    ld   a, [$DB6B]             ; wHasInstrument7
    and  $04
    ret

; de: a cell of the dungeon Link is in (wIndoorRoom) -> e: its room, d: 0, a and [CELL_MAP]: the map this is from. Keeps bc
CellMap:
    call LayoutPage
    ld   l, e
    ld   e, [hl]
    ld   d, $00
    ld   a, h
    add  a, TO_ORIGINS
    ld   h, a
    ld   a, [hl]
    cp   NONE                   ; (no room there)
    jr   nz, .set
    ldh  a, [hDungeonNow]
.set:
    ldh  [CELL_MAP], a
    ret

; How the rooms of the floor that Link is on look on the pause screen's map, for LoadMinimap
Minimap:
    call LayoutPage
    ld   a, [$DBAE]             ; wIndoorRoom
    and  $C0
    ld   l, a
    ld   de, $D480              ; wDungeonMinimap
.next:
    ld   c, [hl]
    push hl
    ld   a, h
    add  a, TO_ORIGINS
    ld   h, a
    ld   a, [hl]
    ld   b, HIGH(LOOKS)
    cp   $06
    jr   c, .page
    inc  b
    cp   $08
    jr   c, .page
    inc  b
    inc  a                      ; ($FF: the Color Dungeon)
    ld   a, NO_ROOM
    jr   nz, .set
.page:
    ld   a, [bc]
.set:
    pop  hl
    ld   [de], a
    inc  l
    inc  e
    ld   a, e
    cp   $C0
    jr   nz, .next
    ret

; The pause screen's map is on the screen. de: its arrow at the entrance: not here on another floor, or in side view. And the number of the
; floor, if there are more: the game's own tiles (1F, 2F... of Eagle's Tower)
FloorName:
    ldh  a, [$FFF9]             ; hIsSideScrolling
    ld   l, a
    ld   a, [$DBAE]
    and  $C0
    or   l
    jr   z, .arrow
    ld   a, $7F
    ld   [de], a
.arrow:
    ldh  a, [hDungeonNow]
    add  a, LOW(FLOORS)         ; ($FF: the byte before)
    ld   l, a
    ld   h, HIGH(FLOORS)
    ld   a, [hl]
    dec  a
    ld   a, $7F
    jr   z, .set
    ld   a, [$DBAE]
    rlca
    rlca
    and  $03
    add  a, $E8
.set:
    ld   [FLOOR_TILE], a
    ret

; As CellMap, and Link goes to that room (14:58CE: a scroll, or the game loads the room a warp leads to)
EnterRoom:
    call CellMap
    ldh  [hMapId], a
    ret

; As 01:5F02. The game remembers which enemies are beaten in the last 6 rooms by the room's low byte (wEntitiesClearedRooms), and a
; dungeon has rooms with the same one now: RECENT_PAGES tells them apart
RecentRoom:
    ld   d, $00                 ; the high byte of the room's number
    ld   a, [$DBA5]             ; wIsIndoor
    and  a
    jr   z, .page
    ld   d, $03
    ldh  a, [hMapId]
    inc  a
    jr   z, .page
    dec  d
    cp   $1A + 1
    jr   nc, .first
    cp   $06 + 1
    jr   nc, .page
.first:
    dec  d
.page:
    ld   e, LOW(RECENT_PAGES)
    ld   c, $06
    ldh  a, [hMapRoom]
    ld   hl, $CE81              ; wRecentRooms
.find:
    cp   [hl]
    jr   z, .found
    inc  hl
    inc  e
    dec  c
    jr   nz, .find
    ld   a, [$CE80]             ; wRecentRoomsIndex
    inc  a
    cp   $06
    jr   c, .index
    xor  a
.index:
    ld   [$CE80], a
    ld   c, a
    add  a, LOW(RECENT_PAGES)
    ld   e, a
    ld   b, $00
    ld   hl, $CE81
    add  hl, bc
    ld   c, [hl]                ; the room that is forgotten
    ldh  a, [hMapRoom]
    ld   [hl], a
    jr   .forget
.found:
    ld   c, a
    ld   h, HIGH(RECENT_PAGES)
    ld   l, e
    ld   a, [hl]
    cp   d
    ret  z
.forget:
    ld   h, HIGH(RECENT_PAGES)
    ld   l, e
    ld   [hl], d
    ld   b, $CF                 ; wEntitiesClearedRooms + room
    xor  a
    ld   [bc], a
    ret

"""


def _put(rom, bank_nr, addr, data):
    bank, at = rom.banks[bank_nr], addr & 0x3FFF
    assert not any(bank[at:at + len(data)]), "%02X:%04X in use" % (bank_nr, addr)
    bank[at:at + len(data)] = data


def _stub(rom, bank_nr, addr, code):
    _put(rom, bank_nr, addr, bytes.fromhex(ASM(code, addr).decode()))


def addCrossed(rom, layouts):
    """layouts: {map: the 64 cells of the 8x8 map of each floor, full room numbers (0: none)}, for all the dungeons that share rooms"""
    import patches.controls
    import patches.freecamera
    patches.freecamera.expandRom(rom)
    patches.controls.addFarCall37(rom)
    _setMaps(rom, layouts)
    tower = next((map_nr for map_nr, layout in layouts.items() if 0x222 in layout), TOWER)
    asm = Assembler()
    asm.process("FLOORS := $%04X\nFLOOR_TILE := $%04X\nCOLOR_LAYOUT := $%02X\nTOWER_DOWN := $%02X\nTOWER_IS := $%02X\nTOWER_MAP := $%02X\n" % (FLOORS, FLOOR_TILE, COLOR_LAYOUT, TOWER_DOWN, tower, TOWER if TOWER in layouts else 0xFD) +
                CODE_ASM, base_address=CODE, bank=CROSSED_BANK)
    asm.link()
    code = list(asm.getSections())[0].data
    bank = rom.banks[CROSSED_BANK]
    assert not any(bank[CODE - 0x4000:MORE_PALETTES - 0x4000]) and CODE + len(code) <= MORE_PALETTES
    bank[CODE - 0x4000:CODE - 0x4000 + len(code)] = code
    # (CODE_ASM's jumps)
    set_dungeon, cell_map, enter_room, find_cell, find_portal, portal_warp, recent_room, room_palettes, color_room, minimap, floor_name = range(CODE, CODE + 33, 3)

    _setPalettes(rom, layouts, room_palettes, color_room)

    # hMapId -> hDungeonNow in the game's code: what goes by the dungeon Link is in
    for bank_nr, addr in (
            (0x00, 0x1923),  # a warp to a dungeon that is not crossed
            (0x00, 0x1988), (0x00, 0x19AD),  # the place to start again (SetSpawnLocation)
            (0x01, 0x43AD), (0x01, 0x43CA),  # its keys, map, compass...
            (0x01, 0x43E1),  # the pause screen's map (01:43F4: none in Eagle's Tower's boss room)
            (0x01, 0x5608), (0x01, 0x6DF5),  # its number, the entrance's arrow
            (0x01, 0x5E6E),  # its keys, map, compass... go to the saved ones
            (0x02, 0x4174),  # its song
            (0x14, 0x4E61)):  # Manbo's Mambo
        rom.patch(bank_nr, addr & 0x3FFF, "F0F7", "F0%02X" % (DUNGEON_NOW & 0xFF))

    # Face Shrine: up from 0x1BD leads into 0x1CC, two rooms further down, in the game. Here that is a doorway like any other (logic/doors6.py).
    # And the cell $41 (of a second floor) is not the overworld's room $41 (02:7A8E, the Mysterious Forest)
    rom.patch(0x02, 0x3A53, 0x3A67, ASM("""
        ld   a, [hl]            ; IndoorRoomIncrement
        ld   hl, $DBAE          ; wIndoorRoom
        add  a, [hl]
        ld   [hl], a
        jp   $7AA5
    """), fill_nop=True)

    # The room of a cell on the map of the dungeon Link is in: the game does this twice, 14:5838 (the status of the room of a cell) and 14:5897 (a scroll)
    rom.patch(0x14, 0x1838, 0x1866, ASM("""
        call $589F
        ret  c
        jp   $5866
    """, 0x5838), fill_nop=True)
    rom.patch(0x14, 0x1897, 0x18C7, ASM("""
        call $589F
        jp   c, $58D1
        jr   $28                ; 14:58C7
        ldh  a, [hDungeonNow]   ; 14:589F. Carry: it has no 8x8 map
        cp   $0B
        jr   c, has
        inc  a
        scf
        ret  nz
    has:
        and  a
        ret
    """, 0x5897), fill_nop=True)
    # a warp to a dungeon that is not crossed
    rom.patch(0x00, 0x192E, "FE06", "FE%02X" % tower)
    # LoadMinimap: the floor that Link is on
    rom.patch(0x02, 0x270E, 0x2743, ASM("""
        ld   a, [$DBAF]
        push af
        call far
        pop  af
        ld   [$DBAF], a
        jp   $6743
    status:                     ; the status of a room on this floor
        ld   a, [$DBAE]         ; wIndoorRoom
        and  $C0
        or   e
        ld   e, a
        jp   $2BC1              ; GetRoomStatusAddressForMapPosition_trampoline
    far:
        ld   a, $02
        push af
        ld   hl, $%04X
        ld   a, $%02X
        jp   $3FF5
    """ % (minimap, CROSSED_BANK), 0x670E, labels := {}), fill_nop=True)
    status = next(addr for name, addr in labels.items() if name.lower() == "status")
    for addr in (0x276C, 0x2795):
        rom.patch(0x02, addr, "CDC12B", ASM("call $%04X" % status))
    rom.patch(0x20, 0x2229, "E6F8", "E638")  # Link's place on it (wD46B)
    # the arrow at the entrance on the first floor only, and which floor it is (01:6E11)
    _stub(rom, 0x01, ARROW_STUB, """
        ld   a, [$DBAF]
        push af
        call far
        pop  af
        ld   [$DBAF], a
        ret
    far:
        ld   a, $01
        push af
        ld   hl, $%04X
        ld   a, $%02X
        jp   $3FF5
    """ % (floor_name, CROSSED_BANK))
    rom.patch(0x01, 0x2E11, "F0F9A7280236 7F".replace(" ", ""), ASM("ld d, h\nld e, l\njp $%04X" % ARROW_STUB), fill_nop=True)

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
    # A cell (de) -> e: its room, d: 0, [CELL_MAP]: the map it is from. And the same as Link goes to it (+ enter)
    _stub(rom, 0x14, STUB_14, """
        ld   hl, $%04X
        jr   go
    enter:
        call enterCell
        ld   a, e
        ldh  [hMapRoom], a
        ret
    enterCell:
        ld   hl, $%04X
    go:
        ld   a, [$DBAF]         ; wCurrentBank: it need not be this one
        push af
        call far
        pop  af
        ld   [$DBAF], a
        ret
    far:
        ld   a, $14
        push af
        ld   a, $%02X
        jp   $3FF5
    """ % (cell_map, enter_room, CROSSED_BANK))
    rom.patch(0x14, 0x1867, ASM("ld a, [hl]\nld e, a\nld d, $00"), ASM("call $%04X" % STUB_14), fill_nop=True)
    rom.patch(0x14, 0x186E, "F0F7", "F0%02X" % (CELL_MAP & 0xFF))
    rom.patch(0x14, 0x18CE, ASM("ld a, [hl]\nldh [hMapRoom], a"), ASM("call $%04X" % (STUB_14 + 5)))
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
    # The last rooms (UpdateRecentRoomsList)
    rom.patch(0x01, 0x1F02, 0x1F2E, ASM("""
        ld   a, [$DBAF]
        push af
        call far
        pop  af
        ld   [$DBAF], a
        ret
    far:
        ld   a, $01
        push af
        ld   hl, $%04X
        ld   a, $%02X
        jp   $3FF5
    """ % (recent_room, CROSSED_BANK), 0x5F02), fill_nop=True)
    # The Color Dungeon: a warp loads one set of tiles for all of its rooms, as the game only has one to its entrance. The room's own instead
    _stub(rom, 0x00, STUB_0, """
        ld   a, $20
        ld   [$2100], a
        ld   bc, $0000
        call $4616              ; GetColorDungeonTilesAddress
        ld   [$2100], a
        ld   bc, $0100
        jp   $2914              ; CopyData
    """)
    rom.patch(0x00, 0x2F4B, "F0F7FEFF2006F0F6FE122012", ASM("""
        ldh  a, [hMapId]
        inc  a
        jr   nz, $07            ; 00:2F57
        call $%04X
        jr   $14                ; 00:2F69
    """ % STUB_0, 0x2F4B), fill_nop=True)
    # Eagle's Tower's ball: carried into another dungeon's room and left there, it is back in its place
    _stub(rom, 0x07, STUB_7, """
        ldh  a, [hMapId]
        cp   $06
        jr   nz, home
        ldh  a, [hMapRoom]
        ld   [$DB6F], a         ; wWreckingBallRoom, PosX, PosY
        ldh  a, [$FFEE]         ; hActiveEntityPosX
        ld   [$DB70], a
        ldh  a, [$FFEF]
        ld   [$DB71], a
        ret
    home:                       ; (as 03:4CF5)
        ld   a, $16
        ld   [$DB6F], a
        ld   a, $50
        ld   [$DB70], a
        ld   a, $27
        ld   [$DB71], a
        ret
    """)
    rom.patch(0x07, 0x2035, "F0F6EA6FDBF0EEEA70DBF0EFEA71DB", ASM("call $%04X" % STUB_7), fill_nop=True)
    # A scroll into a room with switch blocks draws them again. 0x139 in Bottle Grotto also has a button, and then the game does not (wRoomSwitchableObject
    # is the last of the two): the rooms beside it in the game have the same tiles
    _stub(rom, 0x02, STUB_2, """
        ld   a, [$D6FA]
        cp   $02
        ret  z
        ldh  a, [$FFF6]         ; hMapRoom
        cp   $39
        ret  nz
        ldh  a, [$FFF7]         ; hMapId
        cp   $01
        ret
    """)
    rom.patch(0x02, 0x3B41, ASM("ld a, [$D6FA]\ncp $02"), ASM("call $%04X" % STUB_2), fill_nop=True)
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


def _colorSet(rom, number):
    at = rom.banks[0x36][COLOR_SETS + 2 * number] | rom.banks[0x36][COLOR_SETS + 2 * number + 1] << 8
    return bytes(rom.banks[0x36][at - 0x4000:at - 0x4000 + 8])


def colorRoom(rom, room, background, sprites):
    """The Color Dungeon's palettes for one of its rooms (36:6D4D): the last of its 8 background ones, or of the 2 sprites' ones, can be another"""
    if rom.banks[0x36][COLOR_ROOM_SETS + (room & 0xFF)]:
        background[-1] = _colorSet(rom, rom.banks[0x36][COLOR_ROOM_SETS + (room & 0xFF)])
    elif room & 0xFF < 0x14:  # (the list ends there: the last two rooms have none)
        number = rom.banks[0x36][COLOR_ROOM_SPRITES + (room & 0xFF)]
        if number == BOSS_SPRITES:
            sprites[:] = [bytes(rom.banks[0x36][at:at + 8]) for at in (BOSS_COLORS, BOSS_COLORS + 8)]
        elif number:
            sprites[-1] = _colorSet(rom, number)


def _setPalettes(rom, layouts, room_palettes, color_room):
    """ROOM_PALETTES for the rooms that are beside each other in the game and still are, and for a warp to each. (Those that a doorway joins:
    patches/slide.py)"""
    table, free = [], []
    for at in range(ROOM_PALETTES, ROOM_PALETTES + ROOM_PALETTES_COUNT * 4, 4):
        if rom.banks[0x21][at] in layouts:
            rom.banks[0x21][at] = NONE
            free.append(at)
    beside = lambda layout: {(room, way, layout[n + step]) for n, room in enumerate(layout) if room
                             for way, step in enumerate((1, -1, -8, 8)) if 0 <= n % 64 + step < 64 and (way > 1 or n // 8 == (n + step) // 8)}
    for map_nr in layouts:
        for room, number in BG_SETS.items():
            if map_nr in MAP_SETS and room >> 8 == pageOf(map_nr) >> 8 and room & 0xFF in gameLayout(rom, map_nr):
                at = free.pop(0)
                rom.banks[0x21][at:at + 4] = bytes((map_nr, room & 0xFF, 4, 0x80 | number))
        game = beside(gameRooms(gameLayout(rom, layoutOf(map_nr)), map_nr))
        for room, way, there in sorted(game & {pair for layout in layouts.values() for pair in beside(layout)}):
            for sets, bits in ((BG_SETS, 0x80), (SPRITE_SETS, 0xC0)):
                number = sets.get(there, MAP_SETS.get(map_nr))
                if there and number != sets.get(room, MAP_SETS.get(map_nr)) and number is not None and not (sets is SPRITE_SETS and room in SPRITES_STAY):
                    table.append(bytes((map_nr, room & 0xFF, way, bits | number)))
    assert len(table) * 4 < LOWS - MORE_PALETTES
    _put(rom, CROSSED_BANK, MORE_PALETTES, b"".join(table) + bytes([NONE]))
    own = []
    for room in range(0x300, 0x316):
        background, sprites = [None] * 8, [None] * 2
        colorRoom(rom, room, background, sprites)
        own += [bytes((room & 0xFF, at)) + palette for at, palette in ((0x48, background[7]), (0x80, sprites[0]), (0x88, sprites[1])) if palette]
    assert len(own) < 25  # (one page)
    _put(rom, CROSSED_BANK, COLOR_ROOMS, b"".join(own) + b"\xFF")
    _stub(rom, 0x21, STUB_21, """
        ld   hl, $%04X          ; +0
        call far
        ld   b, $2D
        ld   hl, $523A
        ret
        ld   hl, $67D0          ; +12: the Color Dungeon's palettes, for a warp
        call $41B4
        ld   hl, $%04X
    far:
        ld   a, [$DBAF]         ; wCurrentBank: the caller's, not this bank
        push af
        call farCall
        pop  af
        ld   [$DBAF], a
        ret
    farCall:
        ld   a, $21
        push af
        ld   a, $%02X
        jp   $3FF5
    """ % (room_palettes, color_room, CROSSED_BANK))
    rom.patch(0x21, 0x118B, ASM("ld b, $2D\nld hl, $523A"), ASM("call $%04X" % STUB_21), fill_nop=True)
    rom.patch(0x21, 0x0126, ASM("ld hl, $67D0\njp $41B4"), ASM("jp $%04X" % (STUB_21 + 12)), fill_nop=True)


def _setMaps(rom, layouts):
    import patches.doors as doors
    bank, maps, minimaps = rom.banks[CROSSED_BANK], rom.banks[0x14], rom.banks[2]
    assert not any(bank), "bank $%02X in use" % CROSSED_BANK
    size = LAYOUT_COUNT * 64
    game = bytes(maps[LAYOUTS:LAYOUTS + size])
    bank[SIGN_ADDR - 0x4000:SIGN_ADDR - 0x4000 + len(SIGN)] = SIGN
    bank[GAME_MAPS - 0x4000:GAME_MAPS - 0x4000 + size] = game
    bank[ORIGINS - 0x4000:ORIGINS - 0x4000 + LAYOUT_COUNT * 256] = bytes([NONE]) * LAYOUT_COUNT * 256
    for n in range(LAYOUT_COUNT):  # (the game's: some are of no crossed dungeon)
        origin = {COLOR_LAYOUT: COLOR, TOWER_DOWN: TOWER}.get(n, n)
        bank[LOWS - 0x4000 + n * 256:LOWS - 0x4000 + n * 256 + 64] = game[n * 64:n * 64 + 64]
        bank[ORIGINS - 0x4000 + n * 256:ORIGINS - 0x4000 + n * 256 + 64] = bytes([origin]) * 64
    bank[LOOKS - 0x4000:LOOKS - 0x4000 + 0x300] = bytes([NO_ROOM]) * 0x300
    bank[OWNERS - 0x4000:CELLS - 0x4000] = bytes([NONE]) * (CELLS - OWNERS)

    look, origin = {}, {}
    for map_nr in layouts:
        for layout_nr, minimap in ((TOWER_DOWN, TOWER_DOWN), (TOWER, TOWER)) if map_nr == TOWER else ((layoutOf(map_nr), map_nr),):
            for n, room in enumerate(gameRooms(game[layout_nr * 64:layout_nr * 64 + 64], map_nr)):
                if room and (room not in SHADOWS.values() or layout_nr == TOWER_DOWN):
                    look[room], origin[room] = 0xEF if room in HIDDEN else minimaps[minimapAt(minimap) + n], map_nr
    rooms = [room for layout in layouts.values() for room in layout if room]
    wanted = set(origin) - set(SHADOWS.values())
    assert len(rooms) == len(set(rooms)) and set(rooms) == wanted, "not the rooms of these dungeons: %s" % ", ".join("%03X" % room for room in set(rooms) ^ wanted)

    for room, how in look.items():
        bank[LOOKS - 0x4000 + room - 0x100] = how

    def put(map_nr, layout_nr, layout):
        for n, room in enumerate(layout):
            bank[LOWS - 0x4000 + layout_nr * 256 + n] = room & 0xFF
            bank[ORIGINS - 0x4000 + layout_nr * 256 + n] = origin[room] if room else NONE
            if room:
                bank[OWNERS - 0x4000 + room - 0x100] = map_nr
                bank[CELLS - 0x4000 + room - 0x100] = n

    entrances = {map_nr: maps[0x0DF1 + (map_nr & 0x0F) * 5 + 2] for map_nr in (*range(8), COLOR)}  # (14:4DF1)
    for map_nr, layout in layouts.items():
        assert len(layout) in (64, 128, 192) or len(layout) == 256 and not layout[-1]  # (the last cell of the 4th floor is $FF: none)
        put(map_nr, layoutOf(map_nr), layout)
        if not set(SHADOWS).isdisjoint(layout):
            assert set(SHADOWS) <= set(layout), "Eagle's Tower's top is in two dungeons"
            put(map_nr, TOWER_DOWN, towerDown(layout))
        # the entrance: each dungeon keeps its own, on the last row (an arrow below it shows its column)
        entrance = pageOf(map_nr) | entrances[map_nr]
        cell = layout.index(entrance)
        assert cell // 8 == 7, "the entrance %03X is not on the last row of the first floor" % entrance
        if map_nr == COLOR:
            rom.patch(0x00, COLOR_START, "3A", "%02X" % cell)
        else:
            maps[doors.START_PLACES[1] + map_nr] = cell
        arrow = doors.ENTRANCE_ARROWS[1] + (map_nr & 0x0F) * 2
        rom.banks[doors.ENTRANCE_ARROWS[0]][arrow:arrow + 2] = (ENTRANCE_ARROW + cell % 8).to_bytes(2, "little")
        rom.banks[1][MINIMAP_STYLES + (map_nr & 0x0F)] = 0
        if map_nr == TOWER:  # (patches/inventory.py D7RenderDungeonFix: what is beside a map in four parts)
            at = rom.banks[0x20].find(ASM_TOWER, 0x3F00)
            if at >= 0:
                rom.banks[0x20][at + 1] = NONE

    for map_nr in (*range(8), COLOR):
        bank[FLOORS - 0x4000 + (map_nr if map_nr != COLOR else -1)] = len(layouts.get(map_nr, ())) // 64 or 1

    # the ways to the entrance
    for map_nr, entrance in entrances.items():
        bank[ENTRANCES - 0x4000 + (map_nr if map_nr != COLOR else -1)] = entrance
    owner, portals = {room: map_nr for map_nr, layout in layouts.items() for room in layout if room}, []
    for map_nr in range(8):
        two = rom.banks[0x19][DUNGEON_WARPS + map_nr * 2:DUNGEON_WARPS + map_nr * 2 + 2]
        room = two[0] if two[1] == entrances[map_nr] else two[1]
        portals += [owner.get(pageOf(map_nr) | room, map_nr), room, map_nr]
    bank[PORTALS - 0x4000:PORTALS - 0x4000 + len(portals) + 1] = bytes(portals) + bytes([NONE])
    for room, now in owner.items():
        home = origin[room]
        re = RoomEditor(rom, room)
        for obj in re.objects:
            if isinstance(obj, ObjectWarp) and obj.warp_type == 1 and obj.room in (pageOf(home) | entrances[home], BLAINO_WARPS.get(room)):
                obj.map_nr, obj.room = now, pageOf(now) | entrances[now]
                re.store(rom)
