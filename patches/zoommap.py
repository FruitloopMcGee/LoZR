"""Zoom map: A on the map zooms in, first on 4x4 rooms, then on one. A dungeon's page shows its real rooms.

The LoZR core draws it (emulator-core, lozr_zoom), over the map's picture and under the bar with the name. With any other emulator
nothing says so in wZoomCore, and the map is as it was. This file writes what the core draws from:

  ZOOM_MAP    SIGN, the pages (PAGES), where each room's record is (ROOMS), and the buttons' code (CODE)
  ZOOM_CHECKS the rooms' checks (addZoomChecks), with Checks on map
  ZOOM_ROOMS  a record per room (roomRecord): which tiles and colors, its 10x8 objects, and which of them change with its status:
              opened chests, doors and caves. What Link cuts or lifts grows back in the game, and is as new here"""
import ownrooms as ownrooms_
from patches import banks, crossed, freecamera, ownrooms

SIGN = b"LoZR zoom map  1"
PAGES = 0x4020      # per page (the world, then patches/mapbar.py COLUMN_DUNGEONS): how many floors (0: no page), and where its cells are
ENTRANCES = 0x4050  # per page the cell of the dungeon's entrance, on its first floor ($FF: none there)
CELLS = 0x4060      # a room's number per cell (2 bytes, $FFFF: none): the world 16x16, a dungeon 8x8 a floor
ROOMS = 0x5800      # per room, 3 bytes: the bank and address of its record (bank 0: none)
CODE = 0x7000       # ZoomButtons, +3 PageOpen
ROOM_COUNT = 0x316
LAST_ROOM = 0x3FF   # here rooms of our own (patches/ownrooms.py) count from ROOM_COUNT to this
FIRST, ALL = 0, 1   # a record's changes: only the first whose status bits are all set, or all of them
COLOR_MAP = 0xFF


def _dungeonPages(rom):
    """[(map, its cells, 64 a floor)] in the pages' order"""
    from patches.dungeon import readChain
    from patches.mapbar import COLUMN_DUNGEONS
    layouts, underground = crossed.readLayouts(rom), _underground(rom)
    made = {step.map_id for step in readChain(rom) or () if not isinstance(step, (int, str))}  # (Dungeon chain's made up dungeons)
    pages = []
    for number in COLUMN_DUNGEONS:
        map_nr = number - 1 & 0xFF
        if map_nr in layouts:
            cells = layouts[map_nr]
        else:
            at = crossed.LAYOUTS + crossed.layoutOf(map_nr) * 64
            cells = crossed.gameRooms([0 if low == 0xFF else low for low in rom.banks[0x14][at:at + 64]], map_nr)
            if map_nr not in made:  # (nor what the pause screen's map leaves out: rooms the game does not use)
                looks = rom.banks[2][crossed.minimapAt(map_nr):][:64]
                cells = [room if look != crossed.NO_ROOM or room in crossed.HIDDEN else 0 for room, look in zip(cells, looks)]
        pages.append((map_nr, [0 if room in underground else room for room in cells]))
    return pages


def _underground(rom):
    """The side-view rooms: where they are on a dungeon's map says nothing"""
    found = {room for _, room in freecamera.sideViewRooms(rom)} | {0x1EF, 0x1FF, 0x2E8, 0x2F8}
    for rooms in freecamera.SIDE_JOINS.values():
        for room in rooms:
            found |= {room, room + 1}
    return found


def _homeMaps(rom, pages):
    """{dungeon room: the map it is from}: its walls and colors, wherever Crossed doors puts it"""
    homes = {room: own.map_nr for room, own in rom.own_rooms.items()}
    mixed = bool(crossed.readLayouts(rom))
    for map_nr in [0xFF, *range(8)]:
        lows = crossed.gameLayout(rom, crossed.layoutOf(map_nr)) if mixed else rom.banks[0x14][crossed.LAYOUTS + crossed.layoutOf(map_nr) * 64:][:64]
        for room in crossed.gameRooms([0 if low == 0xFF else low for low in lows], map_nr):
            if room:
                homes[room] = map_nr
    for map_nr, cells in pages:
        for room in cells:
            if room and room not in homes:
                homes[room] = map_nr
    return homes


def _tilesets(rom, homes, places):
    """{room: its tileset}. Some rooms keep the one of the room Link comes from: here a neighbor's"""
    found = {}
    for room in range(256):
        tileset = freecamera.roomTileset(rom, room)
        found[room] = None if tileset == freecamera.TILESET_KEEP else tileset
    for room in homes:
        tileset = rom.banks[0x20][0x2EB3 + room - 0x100] if room < 0x300 else rom.own_rooms[room].tileset if room in rom.own_rooms else 0
        found[room] = None if tileset == 0xFF else tileset
    for _ in range(16):
        missing = [room for room in found if found[room] is None]
        news = {}
        for room in missing:
            for step in (("x", -1), ("x", 1), ("y", 1), ("y", -1)):
                other = places.get(room, {}).get(step)
                if other in found and found[other] is not None:
                    news[room] = found[other]
                    break
        if not news:
            break
        found.update(news)
    return found


def _neighbours(pages):
    places = {}
    for width, cells in [(16, list(range(256)))] + [(8, cells[n:n + 64]) for _, cells in pages for n in range(0, len(cells), 64)]:
        for n, room in enumerate(cells):
            if not room and width == 8:
                continue
            x, y = n % width, n // width
            place = places.setdefault(room, {})
            for step, nx, ny in ((("x", -1), x - 1, y), (("x", 1), x + 1, y), (("y", -1), x, y - 1), (("y", 1), x, y + 1)):
                if 0 <= nx < width and 0 <= ny < len(cells) // width:
                    place[step] = cells[ny * width + nx]
    return places


def _number(room):
    """The room's number here"""
    if room < ownrooms.FIRST or room == 0xFFFF:
        return room
    number = ROOM_COUNT + (room & 0xFF) - 1 + (ownrooms_.copied() if room >= ownrooms_.DRAWN_FIRST else 0)
    return number if number <= LAST_ROOM else 0xFFFF


def _status(room):
    if room >= ownrooms.FIRST:
        return ownrooms.STATUS + room - ownrooms.FIRST
    return (0xDDE0 - 0x300 if room >= 0x300 else 0xD800) + room


def roomRecord(rom, room, home, tileset, sheets):
    """0 the status' address, 2 the number of its tile sheet, 3 the tilemap (0 overworld, 1 indoors, 2 Color Dungeon), 4 the
    attributes' bank and address, 7 the 8 color sets' bank and address, 10 FIRST or ALL, 11 how many changes, 12 the 80 objects.
    A change: its status bits, how many objects, and for each its cell and what is there then.
    sheets: the different tile sheets so far, each 64 times where 4 tiles are"""
    from roomEditor import RoomEditor
    from roomInfo import RoomInfo
    info = RoomInfo(rom, rom.own_rooms[room].slot if room in rom.own_rooms else room, home, False)
    info.main_tileset_id = tileset
    colors = (0x21, info.palette_addr if info.palette_addr >= 0x4000 else info.palette_addr + 0x4000)
    animation = RoomEditor(rom, room).animation_id
    if room < 0x100:
        objects = list(freecamera.roomObjects(rom, room))
        how, tilemap = FIRST, 0
        attributes = info.attribute_bank, info.attribute_addr
        changes = [(mask, list(shown)) for _, mask, shown, _ in freecamera.roomVariants(rom, room)]
        tiles = info.getTileset(animation)
    else:
        plain = freecamera.indoorObjects(rom, room, dungeon=True)
        under = freecamera.indoorObjects(rom, room, dungeon=True, without=tuple(freecamera.INDOOR_STATUS_APPEAR))
        objects = freecamera.indoorStatusObjects(plain, under, 0, dungeon=True)
        how, tilemap = ALL, 1
        attributes = freecamera.indoorAttrBank(home), freecamera.indoorAttrAddress(rom, home)
        mask = freecamera.indoorStatusMask(plain, dungeon=True)
        changes = [(1 << bit, freecamera.indoorStatusObjects(plain, under, 1 << bit, dungeon=True)) for bit in range(8) if mask >> bit & 1]
        tiles = info.getTileset(animation, switch_blocks=0xDB in plain or 0xDC in plain)
        if 0x300 <= room < ownrooms.FIRST:
            tilemap = 2
            high, bank = rom.banks[freecamera.COLOR_ROOM_TILES[0]][freecamera.COLOR_ROOM_TILES[1] - 0x4000 + (room & 0xFF) * 2:][:2]
            tiles[:16] = [(bank & 0x3F, (high << 8) - 0x4000 + n * 16) for n in range(16)]
            tiles[0xF4:0xF8] = [(0x35, 0x2140 + n * 16) for n in range(4)]  # its own statues
            if room in (0x304, 0x305):  # (with switch blocks)
                tiles[:4] = [(0x2D, 0x1200 + n * 16) for n in range(4)]
            if rom.banks[0x20][freecamera.CAMO_TILES - 0x4000 + (room & 0xFF)]:
                tiles[0xFC:] = [(0x35, 0x2540 + n * 16) for n in range(4)]  # the colored floor that hides the ghouls
            colors = _colorSets(rom, room & 0xFF)
    sheet = []
    for n in range(0, 256, 4):
        first = tiles[n]
        assert first is None or all(tiles[n + k] == (first[0], first[1] + k * 16) for k in range(4)), "room %03X: tile %02X" % (room, n)
        sheet += [0, 0, 0] if first is None else [first[0], first[1] & 0xFF, (first[1] >> 8) + 0x40]
    sheet = bytes(sheet)
    if sheet not in sheets:
        sheets.append(sheet)
    data = _status(room).to_bytes(2, "little") + bytes([sheets.index(sheet), tilemap, attributes[0]]) + attributes[1].to_bytes(2, "little")
    data += bytes([colors[0]]) + colors[1].to_bytes(2, "little")
    changed = [(mask, [(n, b) for n, (a, b) in enumerate(zip(objects, then)) if a != b]) for mask, then in changes]
    if how == ALL:
        changed = [change for change in changed if change[1]]
    data += bytes([how, len(changed)]) + bytes(objects)
    for mask, cells in changed:
        data += bytes([mask, len(cells)]) + b"".join(bytes(cell) for cell in cells)
    return data


def _colorSets(rom, low):
    """The Color Dungeon's color sets: a room can have a last one of its own (36:6D4D)"""
    number = rom.banks[0x36][crossed.COLOR_ROOM_SETS + low]
    if not number:
        return 0x21, freecamera.COLOR_PALETTES
    at = freecamera.COLOR_PALETTES - 0x4000
    colors = bytes(rom.banks[0x21][at:at + 64])[:-8] + crossed._colorSet(rom, number)
    to = COLOR_SETS - 0x4000 + number * 64
    assert to + 64 <= CODE - 0x4000
    rom.banks[banks.ZOOM_MAP][to:to + 64] = colors
    return banks.ZOOM_MAP, to + 0x4000


COLOR_SETS = 0x6400  # ZOOM_MAP: 64 bytes each, the Color Dungeon's
SHEET_BANKS, SHEETS_A_BANK = 3, 85  # the first ones of ZOOM_ROOMS have the tile sheets, 192 bytes each


CODE_ASM = """
wMapPage     := $DEF2
wMapFloor    := $DEF1
wZoomLevel   := $DEF7       ; how far in: 0, 1 (the world: 4x4 rooms), 2 (one room)
wZoomCell    := $DEF8       ; the room it shows of a dungeon's floor
wZoomCore    := $DEF9       ; $5A: the LoZR core is there and draws it
hJoypad      := $FFCC
WORLD_CURSOR := $DBB4

    jp   ZoomButtons
    jp   PageOpen

; Before the map looks at the buttons that were just pressed: A and B zoom, in a dungeon's room the D-pad goes to the next one.
; What is used here is taken out of hJoypad
ZoomButtons:
    ld   a, [wZoomCore]
    cp   $5A
    ret  nz
    ldh  a, [hJoypad]
    ld   b, a
    and  $C0                ; Start, Select (the pages, a note): out again first
    jr   z, .noPage
    xor  a
    ld   [wZoomLevel], a
    ret
.noPage:
    ld   a, [wMapPage]
    cp   10                 ; (the chain's page)
    ret  z
    bit  4, b
    jr   nz, .in
    bit  5, b
    jr   nz, .out
    and  a
    ret  z                  ; the world: the game moves the cursor
    ld   a, [wZoomLevel]
    and  a
    ret  z                  ; (all rooms: the D-pad is for the other pages)
    call NextRoom
    jr   .used
.in:
    ld   a, [wMapPage]
    and  a
    ld   a, [wZoomLevel]
    jr   nz, .dungeon
    cp   2
    jr   nc, .used
    inc  a
    jr   .set
.dungeon:
    and  a
    jr   nz, .used
    call FirstRoom
    jr   c, .used           ; (none to show)
    ld   a, 2
    jr   .set
.out:
    ld   a, [wZoomLevel]
    and  a
    ret  z                  ; B closes the map
    ld   c, a
    ld   a, [wMapPage]
    and  a
    ld   a, 0
    jr   nz, .set
    ld   a, c
    dec  a
.set:
    ld   [wZoomLevel], a
    ld   a, $0A             ; JINGLE_MOVE_SELECTION
    ldh  [$FFF2], a
.used:
    ldh  a, [hJoypad]
    and  $C0
    ldh  [hJoypad], a
    ret

; The D-pad (b): the next room that way, past gaps
NextRoom:
    ld   a, [wZoomCell]
    ld   c, a
.step:
    ld   a, c
    bit  0, b
    jr   nz, .right
    bit  1, b
    jr   nz, .left
    bit  2, b
    jr   nz, .up
    bit  3, b
    ret  z
    add  a, 8
    cp   64
    ret  nc
    jr   .look
.up:
    sub  8
    ret  c
    jr   .look
.right:
    and  $07
    cp   $07
    ret  z
    ld   a, c
    inc  a
    jr   .look
.left:
    and  $07
    ret  z
    ld   a, c
    dec  a
.look:
    ld   c, a
    push bc
    call CellShows
    pop  bc
    jr   z, .step
    ld   a, c
    ld   [wZoomCell], a
    ld   a, $0A
    ldh  [$FFF2], a
    ret

; The room to start with: Link's if he is on this page, else the entrance, else the first that shows. Carry: none
FirstRoom:
    ld   a, [$DBA5]         ; wIsIndoor
    and  a
    jr   z, .search
    ldh  a, [hDungeonNow]
    cp   $FF                ; the Color Dungeon: the last page
    jr   nz, .number
    ld   a, 8
.number:
    inc  a
    ld   b, a
    ld   a, [wMapPage]
    cp   b
    jr   nz, .search
    ld   a, [$DBAE]         ; wIndoorRoom: the floor in bits 6 and 7
#IF FLOORS
    ld   b, a
    rlca
    rlca
    and  $03
    ld   c, a
    ld   a, [wMapFloor]
    cp   c
    jr   nz, .search
    ld   a, b
#ENDIF
    and  $3F
    ld   c, a
    push bc
    call CellShows
    pop  bc
    jr   nz, .found
.search:
#IF FLOORS
    ld   a, [wMapFloor]
    and  a
    jr   nz, .all
#ENDIF
    ld   a, [wMapPage]      ; the entrance
    add  a, LOW(ENTRANCES)
    ld   l, a
    ld   h, HIGH(ENTRANCES)
    ld   c, [hl]
    bit  7, c
    jr   nz, .all
    push bc
    call CellShows
    pop  bc
    jr   nz, .found
.all:
    ld   c, $00
.next:
    push bc
    call CellShows
    pop  bc
    jr   nz, .found
    inc  c
    ld   a, c
    cp   64
    jr   nz, .next
    scf
    ret
.found:
    ld   a, c
    ld   [wZoomCell], a
    and  a
    ret

; c: a cell of the page and floor that are shown. nz: its room shows (he has the map, or was there)
CellShows:
    ld   a, [wMapPage]
    call PageCells
#IF FLOORS
    ld   a, [wMapFloor]     ; 128 bytes a floor
    and  $03
    rrca
    ld   d, a
    and  $80
    ld   e, a
    ld   a, d
    and  $7F
    ld   d, a
    add  hl, de
#ENDIF
    ld   b, $00
    add  hl, bc
    add  hl, bc
    ldi  a, [hl]
    ld   e, a
    ld   a, [hl]
    cp   $FF
    jr   z, .no
    ld   d, a
    push de
    ld   a, [wMapPage]
    call HasMap
    pop  de
    ret  nz
    ld   a, d
    cp   $03
    jr   nz, .status
    ld   a, e               ; the Color Dungeon: $DDE0
#IF OWN_ROOMS
    cp   LOW(ROOM_COUNT)
    jr   nc, .own
#ENDIF
    add  a, $E0
    ld   e, a
    ld   d, $DD - $D8
.status:
    ld   a, d
    add  a, $D8
    ld   d, a
    ld   a, [de]
    and  $80
    ret
.no:
    xor  a
    ret
#IF OWN_ROOMS
.own:
    call OwnStatus
    and  $80
    ret

; a: the low byte of the number that a room of our own has here -> a: its status (patches/ownrooms.py)
OwnStatus:
    sub  LOW(ROOM_COUNT) - 1
    ld   d, HIGH(OWN_STATUS)
    cp   COPIES + 1             ; (the drawn rooms come after the copies)
    jr   c, .copy
    sub  COPIES
    inc  d
.copy:
    ld   e, a
    call $27D0              ; EnableSRAM
    ld   a, [de]
    ret

; That of the room Link is in is there, too
OwnSync:
    ld   a, BANK_SELF
    push af
    ld   hl, OWN_SYNC
    ld   a, OWN_SYNC_BANK
    jp   $3FF5
#ENDIF

; a: a page -> hl: its cells
PageCells:
    ld   e, a
    add  a, a
    add  a, e
    add  a, LOW(PAGES) + 1
    ld   l, a
    ld   h, HIGH(PAGES)
    ldi  a, [hl]
    ld   h, [hl]
    ld   l, a
    ret

; a: a dungeon's page -> nz: he has its map
HasMap:
    cp   9
    jr   nz, .normal
    ld   a, [$DDDA]
    and  a
    ret
.normal:
    dec  a
    ld   e, a
    add  a, a
    add  a, a
    add  a, e
    add  a, $16
    ld   l, a
    ld   h, $DB
    ld   a, [hl]
    and  a
    ret

; c: a dungeon's page. wZoomCell, not 0: it can be opened: he has the map, or (with this core) was in one of its rooms. Keeps bc
PageOpen:
    push bc
#IF OWN_ROOMS
    call OwnSync
    pop  bc
    push bc
#ENDIF
    ld   a, c
    call HasMap
    jr   nz, .yes
    ld   a, [wZoomCore]
    cp   $5A
    jr   nz, .no
    ld   a, c
    add  a, a
    add  a, c
    add  a, LOW(PAGES)
    ld   l, a
    ld   h, HIGH(PAGES)
    ld   b, [hl]            ; its floors
    ld   a, c
    push bc
    call PageCells
    pop  bc
    ld   a, b
    and  a
    jr   z, .no
.floor:
    ld   c, 64
.cell:
    ldi  a, [hl]
    ld   e, a
    ldi  a, [hl]
    cp   $FF
    jr   z, .next
    cp   $03
    jr   nz, .status
    ld   a, e
#IF OWN_ROOMS
    cp   LOW(ROOM_COUNT)
    jr   c, .color
    call OwnStatus
    jr   .seen
.color:
#ENDIF
    add  a, $E0
    ld   e, a
    ld   a, $DD - $D8
.status:
    add  a, $D8
    ld   d, a
    ld   a, [de]
.seen:
    and  $80
    jr   nz, .yes
.next:
    dec  c
    jr   nz, .cell
    dec  b
    jr   nz, .floor
.no:
    xor  a
    jr   .done
.yes:
    ld   a, $01
.done:
    ld   [wZoomCell], a
    pop  bc
    ret
"""


CHECKS_SIGN = b"LoZR zoom checks"
CHECKS_RAM, CHECKS_INDEX, CHECKS_LISTS = 0x10, 0x100, 0x900


def addZoomChecks(rom, logic, koholint, skip_fishing=False):
    """The rooms' checks, so that the core can mark those that have some left. In bank ZOOM_CHECKS:
    CHECKS_SIGN; CHECKS_RAM as in patches/checksleft.py; per room at CHECKS_INDEX where its groups are (0: no checks).
    The groups: how many; each: how many rooms (0: it always counts, else once Link was in one of them) and the addresses of their
    status; how many flags and spots; the flags (address, mask, another address), the spots' numbers.
    A cave's checks count for the squares of its doors. With shuffled entrances only once he was in it"""
    from entranceInfo import ENTRANCE_INFO
    from locations.keyLocation import KeyLocation
    from locations.overworldTrees import treeTiles
    from locations.pot import Pot
    from patches.checksleft import _roomsOf
    from patches.fishingMinigame import FISH_JUNK, FISH_STATUS
    from patches.mapbar import checkDoors, checkFlag
    through = {}
    cells = checkDoors(rom, logic, koholint=koholint, through=through, shuffled=True)
    mapping = getattr(logic.world_setup, "entrance_mapping", None) or {}
    shuffled = {target[:-7] for source, target in mapping.items() if target.endswith(":inside") and target != source + ":inside"}
    rooms = {}  # room -> {rooms that have to be known: (flags, spots)}
    def add(room, known, item):
        flags, spots = rooms.setdefault(room, {}).setdefault(known, (set(), set()))
        if isinstance(item, Pot):
            spots.add(item.index)
            return
        flags.add(checkFlag(item.nameId))
        if skip_fishing and item.nameId == "0x2B1":
            flags.update((FISH_STATUS, mask, 0) for mask in FISH_JUNK)
    for item in logic.iteminfo_list:
        if isinstance(item, KeyLocation) or item.room is None or not isinstance(item, Pot) and checkFlag(item.nameId) is None:
            continue
        if item.location is not None and item.location.dungeon is not None:
            for room in _roomsOf(rom, item):
                add(room, (), item)
        elif isinstance(item, Pot) and item.kind == "tree":  # (one on the line between two rooms: in both)
            for room in {tile[0] for tile in treeTiles(item.room, item.x, item.y)}:
                add(room, (), item)
        elif item.room < 0x100:
            add(item.room, (), item)
        else:
            for cell in cells.get(item, ()):
                names = through.get((item, cell), set())
                secret = names & shuffled if names - shuffled == set() else set()
                add(cell, tuple(sorted({ENTRANCE_INFO[name].target for name in secret} | ({item.room} if secret else set()))), item)
    data = bytearray(CHECKS_LISTS)
    data[:len(CHECKS_SIGN)] = CHECKS_SIGN
    for n, address in enumerate((0xB300, 0xB400, 0xB500, 0xB501, 0xD9DE)):  # (patches/checksleft.py)
        data[CHECKS_RAM + n * 2:CHECKS_RAM + n * 2 + 2] = address.to_bytes(2, "little")
    for room, groups in sorted(rooms.items()):
        body = []
        for known, (flags, spots) in sorted(groups.items()):
            flags, spots = sorted(flags), sorted(spots)
            for n in range(0, max(len(flags), len(spots)), 255):
                part = bytes([len(known)]) + b"".join(_status(r).to_bytes(2, "little") for r in known) + bytes([len(flags[n:n + 255]), len(spots[n:n + 255])])
                part += b"".join(address.to_bytes(2, "little") + bytes([mask]) + (other or 0).to_bytes(2, "little") for address, mask, other in flags[n:n + 255])
                body.append(part + b"".join(spot.to_bytes(2, "little") for spot in spots[n:n + 255]))
        room = _number(room)
        if room > LAST_ROOM:
            continue
        data[CHECKS_INDEX + room * 2:CHECKS_INDEX + room * 2 + 2] = (0x4000 + len(data)).to_bytes(2, "little")
        data += bytes([len(body)]) + b"".join(body)
    bank = rom.banks[banks.ZOOM_CHECKS]
    assert len(data) <= 0x4000 and not any(bank), "zoom map: %d bytes of checks" % len(data)
    bank[:len(data)] = data
    return rooms


def addZoomMap(rom, dungeons=True):
    """Last: it reads the final rooms. dungeons: they have pages"""
    pages = _dungeonPages(rom) if dungeons else []
    homes = _homeMaps(rom, pages)
    tilesets = _tilesets(rom, homes, _neighbours(pages))
    bank = rom.banks[banks.ZOOM_MAP]
    assert not any(bank), "bank in use"
    bank[:len(SIGN)] = SIGN
    at = CELLS - 0x4000
    for n, cells in enumerate([list(range(256))] + [[room or 0xFFFF for room in cells] for _, cells in pages]):
        bank[PAGES - 0x4000 + n * 3:PAGES - 0x4000 + n * 3 + 3] = bytes([len(cells) // 64 if n else 1, at & 0xFF, (at >> 8) + 0x40])
        for room in cells:
            bank[at:at + 2] = _number(room).to_bytes(2, "little")
            at += 2
    assert at <= ROOMS - 0x4000
    from patches.dungeon import CHAIN_ENTRANCES
    for n, (map_nr, cells) in enumerate(pages, 1):
        entrance = CHAIN_ENTRANCES[map_nr + 1 & 0xFF]
        bank[ENTRANCES - 0x4000 + n] = cells[:64].index(entrance) if entrance in cells[:64] else 0xFF
    sheets, records = [], {}
    rooms = list(range(256)) + sorted({room for _, cells in pages for room in cells if room and _number(room) != 0xFFFF})
    for room in rooms:
        records[room] = roomRecord(rom, room, homes.get(room, 0), tilesets[room], sheets)
    assert len(sheets) <= SHEET_BANKS * SHEETS_A_BANK, "too many tile sheets: %d" % len(sheets)
    for n, sheet in enumerate(sheets):
        rom.banks[banks.ZOOM_ROOMS + n // SHEETS_A_BANK][n % SHEETS_A_BANK * 192:n % SHEETS_A_BANK * 192 + 192] = sheet
    now, at = banks.ZOOM_ROOMS + SHEET_BANKS, 0
    for room, record in records.items():
        if at + len(record) > 0x4000:
            now, at = now + 1, 0
        assert now < banks.ZOOM_ROOMS_END, "too many rooms"
        rom.banks[now][at:at + len(record)] = record
        room = _number(room)
        bank[ROOMS - 0x4000 + room * 3:ROOMS - 0x4000 + room * 3 + 3] = bytes([now, at & 0xFF, (at >> 8) + 0x40])
        at += len(record)
    from assembler import Assembler
    asm = Assembler()
    asm.process("COPIES := $%02X\nPAGES := $%04X\nENTRANCES := $%04X\nROOM_COUNT := $%04X\nBANK_SELF := $%02X\nOWN_STATUS := $%04X\nOWN_SYNC_BANK := $%02X\nOWN_SYNC := $%04X\n" % (
                min(ownrooms_.copied(), 0xFE), PAGES, ENTRANCES, ROOM_COUNT, banks.ZOOM_MAP, ownrooms.STATUS, banks.CROSSED, crossed.CODE + ownrooms.SYNC) + CODE_ASM, base_address=CODE, bank=banks.ZOOM_MAP)
    asm.link()
    code = list(asm.getSections())[0].data
    assert CODE + len(code) <= 0x8000
    bank[CODE - 0x4000:CODE - 0x4000 + len(code)] = code
    return pages, sheets, records
