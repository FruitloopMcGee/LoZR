"""Rooms of our own (ownrooms.py) in the ROM, for Crossed doors: more than the game has numbers for.

A room is in a page: a bank from OWN_PAGES on, and as many of those as the seed's rooms take. On a dungeon's map
(patches/crossed.py LOWS, ORIGINS) it has a map number from OWN_MAPS on, one for each 256 rooms.

The game never sees that number. While Link is in the room, hMapId is the dungeon with its walls and colors, and hMapRoom one
of SLOTS: rooms that nothing in the game leads to. HOOKS then give the game this room's objects, enemies, sprites and tiles
in the place of the slot's. Rooms beside each other have different slots.

hOwnMap (0: none) and hOwnRoom are the room Link is in, OLD_MAP and OLD_ROOM the one before. RECORD (save memory) is what its page says.
Room status: STATUS, and STATUS_SAVED once the game is saved. The one Link is in has its status where the slot has it, and
Leave and Sync copy it back. The game's code runs on it as on any other.
The enemies he beat: the game keeps them by the slot's number. CLEARED has those of the last rooms."""
from assembler import ASM
from patches import banks

OWN_PAGES, OWN_PAGES_END = banks.OWN_PAGES, banks.OWN_PAGES_END
OWN_MAPS = 0xE0
FIRST = 0x400
SLOTS = {1: (0x1ED, 0x1DF), 2: (0x22F, 0x279)}  # by the hundred of the dungeon's rooms
STATUS, STATUS_SAVED, RECORD, KEPT, CLEARED = 0xAD00, 0xB100, 0xAF00, 0xAF40, 0xAF88  # save memory: nothing else uses it
SIGN = 0xDDFA          # the status of a room that the Color Dungeon does not have: $A5 once a game has STATUS_SAVED
HRAM = 0xFF81          # hOwnMap, hOwnRoom, OLD_MAP, OLD_ROOM
DIRECTORY, OWNERS = 0x7400, 0x7A00  # in crossed.py's bank: each room's bank and address, and as OWNERS and CELLS there
FETCH_SIZE = 0x20
NOT_COPIED = {0x42, 0x61, 0x66, 0x86, 0xE5}  # entities that a copy goes without: owl statue, portal, switch, floating items
CHESTS = (0xA0, 0xA1)
SYNC = 54              # CODE_ASM's Sync, in crossed.py's table
STUB_0, STUB_1 = 0x076D, 0x7F30  # free: banks 0, 1


def mapOf(room):
    return OWN_MAPS + (room - FIRST >> 8)


class OwnRoom:
    def __init__(self, map_nr, slot, source, number, event, tileset, sheets, objects, entities):
        self.map_nr, self.slot, self.source, self.number = map_nr, slot, source, number
        self.event, self.tileset, self.sheets, self.objects, self.entities = event, tileset, bytes(sheets), bytes(objects), bytes(entities)

    def export(self, addr):
        """What it is a copy of (3 bytes), its record and entities, the address of its objects, and those"""
        assert len(self.entities) <= 0x30
        head = self.source.to_bytes(2, "little") + bytes((self.number, self.map_nr, self.slot & 0xFF, self.event, self.tileset, *self.sheets, len(self.entities))) + self.entities
        return head + (addr + len(head) + 2).to_bytes(2, "little") + self.objects


class OwnRooms(dict):
    """{full number: OwnRoom} of a ROM"""
    def __init__(self, rom):
        super().__init__()
        from patches import crossed
        layouts = crossed.readLayouts(rom)
        bank = rom.banks[banks.CROSSED] if layouts else None
        for room in sorted({room for layout in layouts.values() for room in layout if room >= FIRST}):
            page, low, high = bank[DIRECTORY - 0x4000 + (room - FIRST) * 3:][:3]
            data, at = rom.banks[page], (low | high << 8) - 0x4000
            source, number = data[at - 3] | data[at - 2] << 8, data[at - 1]
            map_nr, slot, event, tileset, *sheets, count = data[at:at + 9]
            objects = at + 9 + count + 2
            end = objects + 2
            while data[end] != 0xFE:
                end += {0xE: 5, 0x8: 3, 0xC: 3}.get(data[end] >> 4, 2)
            self[room] = OwnRoom(map_nr, (0x200 if 6 <= map_nr < 8 else 0x100) | slot, source, number, event, tileset, sheets, data[objects:end + 1], data[at + 9:at + 9 + count])

    def store(self, rom):
        """As many pages as they need"""
        if not self:
            return
        bank, page, at = rom.banks[banks.CROSSED], OWN_PAGES, 0x4000
        code = bytes.fromhex(ASM(FETCH, 0x4000).decode())
        assert len(code) <= FETCH_SIZE
        for n in range(OWN_PAGES, OWN_PAGES_END):
            rom.banks[n][:] = bytes(0x4000)
        for room, own in sorted(self.items()):
            if at == 0x4000 or at + len(own.export(at)) > 0x8000:
                if at != 0x4000:
                    page += 1
                assert page < OWN_PAGES_END, "too many rooms"
                rom.banks[page][:len(code)] = code
                at = 0x4000 + FETCH_SIZE
            data = own.export(at)
            rom.banks[page][at - 0x4000:at - 0x4000 + len(data)] = data
            bank[DIRECTORY - 0x4000 + (room - FIRST) * 3:DIRECTORY - 0x4000 + (room - FIRST) * 3 + 3] = bytes((page, at + 3 & 0xFF, at + 3 >> 8))
            at += len(data)

    def names(self):
        return ["%03X+%d" % (own.source, own.number) for _, own in sorted(self.items())]


def create(rom, doors):
    """The copies, once the rooms of mixed dungeons have the walls that Crossed doors needs (patches/doors.py CUTS)"""
    import doorrando
    import ownrooms
    from patches import doors as doors_patch
    from roomEditor import Object, ObjectWarp, RoomEditor
    cells = {room: n for layout in doors.layouts.values() for n, room in enumerate(layout) if room >= FIRST}
    for name in ownrooms.names:
        room, source = ownrooms.numberOf(name), ownrooms.source(name)
        cell, home = cells[room], doorrando.HOME[source]
        slot = SLOTS[source >> 8][(cell + cell // 8) % 2]
        rom.own_rooms[room] = OwnRoom(home - 1, slot, source, int(name.split("+")[1]), 0, rom.banks[0x20][0x2EB3 + source - 0x100],
                                      rom.room_sprite_data_indoor[source - 0x100], _objects(rom, source), rom.entities[source])
        if home not in doors.links:  # (its dungeon is as in the game)
            for cut, objects in getattr(doorrando.DUNGEONS[home], "CUTS", ()):
                if cut == source:
                    doors_patch._cutRoom(rom, room, objects)
        re = RoomEditor(rom, room)
        assert not any(isinstance(obj, ObjectWarp) for obj in re.objects)
        for obj in re.objects:
            if type(obj) is Object and obj.type_id in CHESTS:
                obj.type_id = re.floor_object & 0x0F
        re.entities = [entity for entity in re.entities if entity[2] not in NOT_COPIED]
        re.store(rom)
        for side, at, _, floor in ownrooms.doorwaysOf(source):
            side = "NSWE".index(side)  # (TOP, BOTTOM, LEFT, RIGHT)
            if not doors_patch._hasDoor(rom, room, side, doorrando.OPEN):
                doors_patch._setDoor(rom, room, side, at, doorrando.OPEN, False, floor)


def _objects(rom, room):
    return rom.rooms_indoor_b[room - 0x200] if room >= 0x200 else rom.rooms_indoor_a[room - 0x100]


def follow(rom):
    """The copies have the enemies that their rooms have now (patches/enemizer.py), and what those need"""
    from roomEditor import RoomEditor
    for room, own in rom.own_rooms.items():
        re = RoomEditor(rom, room)
        re.entities = [entity for entity in RoomEditor(rom, own.source).entities if entity[2] not in NOT_COPIED]
        re.store(rom)
        own.sheets = bytes(rom.room_sprite_data_indoor[own.source - 0x100])


def setConstants(doors):
    import assembler
    assembler.const("OWN_ROOMS", 1 if any(room >= FIRST for layout in (doors.layouts.values() if doors else ()) for room in layout) else 0)


CONSTANTS = """
OWN_MAPS    := $%02X
OWN_MAP     := $%04X            ; hOwnMap: 0: a room of the game
OWN_ROOM    := $%04X
OLD_MAP     := $%04X
OLD_ROOM    := $%04X
DIRECTORY   := $%04X
OWN_OWNERS  := $%04X
STATUS      := $%04X
STATUS_SAVED := $%04X
SIGN        := $%04X
KEPT        := $%04X            ; the slot's byte of wEntitiesClearedRooms: another room can have that number
CLEARED     := $%04X            ; as RECENT_PAGES: the same byte of those rooms (the low byte of the address is the same, too)
REC_MAP     := $%04X            ; what FETCH puts there
REC_ROOM    := $%04X
REC_EVENT   := $%04X
REC_TILESET := $%04X
REC_SHEETS  := $%04X
REC_BANK    := $%04X
REC_OBJECTS := $%04X            ; the address where its page has the address of the objects
REC_LIST    := $%04X            ; the address of
REC_ENTITIES := $%04X
""" % (OWN_MAPS, HRAM, HRAM + 1, HRAM + 2, HRAM + 3, DIRECTORY, OWNERS, STATUS, STATUS_SAVED, SIGN, KEPT, CLEARED,
       RECORD, RECORD + 1, RECORD + 2, RECORD + 3, RECORD + 4, RECORD + 9, RECORD + 10, RECORD + 12, RECORD + 16)

# At the start of each page. de: a room's record -> RECORD, de: where the address of its objects is
FETCH = """
    ld   hl, $%04X
    ld   b, $09
one:
    ld   a, [de]
    inc  de
    ld   [hl+], a
    dec  b
    jr   nz, one
    ld   b, a
    ld   hl, $%04X
two:
    ld   a, [de]
    inc  de
    ld   [hl+], a
    dec  b
    jr   nz, two
    ret
""" % (RECORD, RECORD + 16)

# Part of patches/crossed.py CODE_ASM. The table there jumps to these
CODE_ASM = """
; a: a map -> carry: it is one of ours
IsOwn:
    cp   OWN_MAPS
    ccf
    ret  nc
    cp   OWN_MAPS + 2
    ret

; Link goes to the room a, e (hOwnMap, hOwnRoom)
Enter:
    ldh  [OWN_MAP], a
    sub  OWN_MAPS
    ld   d, a
    ld   a, e
    ldh  [OWN_ROOM], a
    ld   h, d
    ld   l, e
    add  hl, hl
    add  hl, de
    ld   de, DIRECTORY
    add  hl, de
    ld   a, [hl+]
    ld   b, a
    ld   a, [hl+]
    ld   e, a
    ld   d, [hl]
    call $27D0                  ; EnableSRAM (the game turns it off in each frame)
    ld   a, b
    ld   [REC_BANK], a
    call .fetch
    ld   hl, REC_OBJECTS
    ld   a, e
    ld   [hl+], a
    ld   a, d
    ld   [hl+], a
    ld   a, LOW(REC_ENTITIES)   ; (REC_LIST)
    ld   [hl+], a
    ld   [hl], HIGH(REC_ENTITIES)
    call Places
    ld   a, [hl]
    ld   [de], a
    ld   h, $CF                 ; wEntitiesClearedRooms
    ld   l, e
    ld   a, [hl]
    ld   [KEPT], a
    ret
.fetch:
    ld   a, BANK_SELF
    push af
    ld   hl, $4000
    ld   a, b
    jp   $3FF5

; -> hl: the status of the room Link is in, de: that of its slot
Places:
    ldh  a, [OWN_MAP]
    add  a, HIGH(STATUS) - OWN_MAPS & $FF
    ld   h, a
    ldh  a, [OWN_ROOM]
    ld   l, a
    ld   a, [REC_ROOM]
    ld   e, a
    ld   a, [REC_MAP]
    cp   $06
    ld   d, $D9
    ret  c
    inc  d
    ret

; The status of the room Link is in goes to its own place
Sync:
    ldh  a, [OWN_MAP]
    and  a
    ret  z
    call $27D0
    call Places
    ld   a, [de]
    ld   [hl], a
    ret

; Link leaves. Keeps de
Leave:
    ldh  a, [OWN_ROOM]
    ldh  [OLD_ROOM], a
    ldh  a, [OWN_MAP]
    ldh  [OLD_MAP], a
    and  a
    ret  z
    push de
    call Sync
    ldh  a, [OWN_ROOM]
    ld   b, a
    call Recent
    jr   nz, .gone
    ldh  a, [OWN_MAP]
    ld   b, a
    ldh  a, [c]
    cp   b
    jr   nz, .gone
    ld   d, $CF
    ld   a, [REC_ROOM]
    ld   e, a
    ld   h, HIGH(CLEARED)
    ld   l, c
    ld   a, [de]
    ld   [hl], a
    ld   a, [KEPT]
    jr   .put
.gone:                          ; (the game forgot all rooms since)
    ld   d, $CF
    ld   a, [REC_ROOM]
    ld   e, a
    xor  a
.put:
    ld   [de], a
    xor  a
    ldh  [OWN_MAP], a
    pop  de
    ret

; b: a room's low byte -> z: hl: its place in wRecentRooms, c: in RECENT_PAGES
Recent:
    ld   hl, $CE81
    ld   c, LOW(RECENT_PAGES)
.next:
    ld   a, [hl+]
    cp   b
    jr   z, .found
    inc  c
    ld   a, c
    cp   LOW(RECENT_PAGES) + 6
    jr   nz, .next
    and  a                      ; (nz)
    ret
.found:
    dec  hl
    ret

; As RecentRoom without rooms of our own, which count by their own numbers
RecentRoom:
    ldh  a, [OWN_ROOM]
    ld   b, a
    ldh  a, [OWN_MAP]
    ld   d, a
    and  a
    jr   nz, .look
    ldh  a, [hMapRoom]
    ld   b, a
    ld   a, [$DBA5]             ; wIsIndoor
    and  a
    jr   z, .look
    ld   d, $03
    ldh  a, [hMapId]
    inc  a
    jr   z, .look
    dec  d
    cp   $1A + 1
    jr   nc, .first
    cp   $06 + 1
    jr   nc, .look
.first:
    dec  d
.look:
    call Recent
    jr   nz, .new
    ldh  a, [c]
    cp   d
    jr   z, .there
    call .forget                ; (another room with that number)
    jr   .put
.new:
    ld   a, [$CE80]             ; wRecentRoomsIndex
    inc  a
    cp   $06
    jr   c, .index
    xor  a
.index:
    ld   [$CE80], a
    ld   c, a
    add  a, $81
    ld   l, a
    ld   h, $CE
    ld   a, c
    add  a, LOW(RECENT_PAGES)
    ld   c, a
    call .forget
    ld   [hl], b
.put:
    ld   a, d
    ldh  [c], a
    ld   e, $00
    jr   .set
.there:
    call $27D0
    ld   h, HIGH(CLEARED)
    ld   l, c
    ld   e, [hl]
.set:
    ld   a, d
    cp   OWN_MAPS
    ret  c
    call $27D0
    ld   a, [REC_ROOM]
    ld   l, a
    ld   h, $CF
    ld   [hl], e
    ret
.forget:
    ldh  a, [c]
    cp   OWN_MAPS
    ret  nc
    push hl
    ld   l, [hl]
    ld   h, $CF
    ld   [hl], $00
    pop  hl
    ret

; de: a cell -> hl: the status of the room there (14:5866)
CellStatus:
    call CellMap
    call IsOwn
    jr   c, .own
    ld   h, $DA                 ; wIndoorBRoomStatus
    cp   $FF
    jr   z, .color
    cp   $1A
    jr   nc, .first
    cp   $06
    jr   nc, .low
.first:
    dec  h
.low:
    ld   l, e
    ret
.color:
    ld   hl, $DDE0              ; wColorDungeonRoomStatus
    add  hl, de
    ret
.own:
    call $27D0
    add  a, HIGH(STATUS) - OWN_MAPS & $FF
    ld   h, a
    ld   l, e
    ret

; A game is loaded, or a new one starts: its rooms, and then as SetDungeon
LoadRooms:
    xor  a
    ldh  [OWN_MAP], a
    call $27D0
    ld   hl, SIGN
    ld   a, [hl]
    cp   $A5
    ld   [hl], $A5
    ld   b, $FF
    jr   z, .saved
    inc  b                      ; (a new game: no room was entered)
.saved:
    ld   hl, STATUS
    ld   de, STATUS_SAVED
.next:
    ld   a, [de]
    inc  de
    and  b
    ld   [hl+], a
    ld   a, h
    cp   HIGH(STATUS) + 2
    jr   nz, .next
    jp   SetDungeon

; The game is being saved (01:5E0C)
SaveRooms:
    call Sync
    call $27D0
    ld   hl, STATUS
    ld   de, STATUS_SAVED
.next:
    ld   a, [hl+]
    ld   [de], a
    inc  de
    ld   a, h
    cp   HIGH(STATUS) + 2
    jr   nz, .next
    ret

; ---- For bank 0 (HOOKS). Each gives what the game's own code did there for its rooms
; bc: 2 * hMapRoom -> a: the bank of the room's objects, hl + bc: where that has their address
Objects:
    ldh  a, [OWN_MAP]
    and  a
    jr   nz, .own
    ld   hl, $4000
    ldh  a, [hMapId]
    cp   $1A
    jr   nc, .first
    cp   $06
    jr   c, .first
    ld   a, $0B
    ret
.first:
    ld   a, $0A
    ret
.own:
    call $27D0
    ld   a, [REC_EVENT]
    ld   [$C18E], a             ; wRoomEvent
    ld   hl, REC_OBJECTS
    call LessBC
    ld   a, [REC_BANK]
    ret

; hl: where an address is -> hl: that address less bc
LessBC:
    ld   a, [hl+]
    ld   h, [hl]
    sub  c
    ld   l, a
    ld   a, h
    sbc  b
    ld   h, a
    ret

; bc: 2 * hMapRoom -> hl + bc: where the address of the room's entities is
Entities:
    ldh  a, [OWN_MAP]
    and  a
    jr   nz, .own
    ld   hl, $4600              ; ColorDungeonEntitiesPointersTable
    ldh  a, [hMapId]
    cp   $FF
    ret  z
    ld   h, $42                 ; IndoorsAEntitiesPointersTable
    cp   $1A
    ret  nc
    cp   $06
    ret  c
    ld   h, $44
    ret
.own:
    call $27D0
    ld   a, LOW(REC_LIST)
    sub  c
    ld   l, a
    ld   a, HIGH(REC_LIST)
    sbc  b
    ld   h, a
    ret

; -> hl + de: the room's tileset (bank $20)
Tileset:
    ldh  a, [hMapRoom]
    ld   e, a
    ld   d, $00
    ldh  a, [OWN_MAP]
    and  a
    jr   nz, .own
    ld   hl, $70B3              ; ColorDungeonTilesetsTable
    ldh  a, [hMapId]
    cp   $FF
    ret  z
    ld   h, $6E                 ; IndoorsTilesetsTable
    cp   $1A
    ret  nc
    cp   $06
    ret  c
    inc  h
    ret
.own:
    call $27D0
    ld   hl, REC_TILESET
    ld   e, d
    ret

; hl: the room's sprite sheets (bank $20) -> the same, or where ours are, and what comes next there (00:0DFE)
Sheets:
    ldh  a, [OWN_MAP]
    and  a
    jr   z, .game
    ld   a, [$DBA5]             ; wIsIndoor
    and  a
    jr   z, .game
    call $27D0
    ld   hl, REC_SHEETS
.game:
    ld   d, $00
    ld   bc, $C193              ; wLoadedEntitySpritesheets
    ret
"""


def addHooks(rom, bank, objects, entities, tileset, sheets, save_rooms):
    """bank: crossed.py's, with its addresses of these"""
    from patches.crossed import _stub
    call = lambda address: "ld a, $%02X\nld [$2100], a\ncall $%04X\n" % (bank, address)
    rom.patch(0x00, 0x31A6, 0x31BF, ASM(call(objects) + "ldh [$FFE8], a\nld [$2100], a\njr $6F"), fill_nop=True)  # (hRoomBank. To 00:3224)
    rom.patch(0x00, 0x3850, 0x3868, ASM(call(entities) + "ld a, $16\nld [$2100], a"), fill_nop=True)
    rom.patch(0x00, 0x0D29, 0x0D45, ASM(call(tileset) + "ld a, $20\nld [$2100], a"), fill_nop=True)
    _stub(rom, 0x00, STUB_0, "add hl, de\n" + call(sheets) + "ld a, $20\nld [$2100], a\nret")
    rom.patch(0x00, 0x0DFD, ASM("add hl, de\nld d, $00\nld bc, $C193"), ASM("call $%04X" % STUB_0), fill_nop=True)
    if not any(rom.banks[0x01][0x1E0C:0x1E0F]):  # (the 5 hit challenge: the game saves nothing but deaths)
        return
    _stub(rom, 0x01, STUB_1, """
        push hl
        ld   a, [$DBAF]
        push af
        call far
        pop  af
        ld   [$DBAF], a
        pop  hl
        ld   bc, $D800          ; (what was at 01:5E0C)
        ret
    far:
        ld   a, $01
        push af
        ld   hl, $%04X
        ld   a, $%02X
        jp   $3FF5
    """ % (save_rooms, bank))
    rom.patch(0x01, 0x1E0C, ASM("ld bc, $D800"), ASM("call $%04X" % STUB_1))
