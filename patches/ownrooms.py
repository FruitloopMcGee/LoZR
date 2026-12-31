"""Rooms of our own (ownrooms.py) in the ROM, for Crossed doors: more than the game has numbers for.

A room is in a page: a bank from OWN_PAGES on, and as many of those as the seed's rooms take. On a dungeon's map
(patches/crossed.py LOWS, ORIGINS) it has a map number from OWN_MAPS on, one for each 256 rooms. Once there is a room that somebody drew,
all pages are in patches/custombanks.py, and the objects of the room Link is in come into the save memory.

The game never sees that number. While Link is in the room, hMapId is the dungeon with its walls and colors, and hMapRoom one
of SLOTS: rooms that nothing in the game leads to. HOOKS then give the game this room's objects, enemies, sprites and tiles
in the place of the slot's. Rooms beside each other have different slots.

hOwnMap (0: none) and hOwnRoom are the room Link is in, OLD_MAP and OLD_ROOM the one before. RECORD (save memory) is what its page says.
Room status: STATUS, and STATUS_SAVED once the game is saved. The one Link is in has its status where the slot has it, and
Leave and Sync copy it back. The game's code runs on it as on any other.
The enemies he beat: the game keeps them by the slot's number. CLEARED has those of the last rooms."""
from assembler import ASM
from ownrooms import MOST_CAMERAS
from patches import banks, custombanks

OWN_PAGES, OWN_PAGES_END = banks.OWN_PAGES, banks.OWN_PAGES_END
OWN_MAPS = 0xE0
FIRST = 0x400
SLOTS = {1: (0x1ED, 0x1DF), 2: (0x22F, 0x279)}  # by the hundred of the dungeon's rooms
# For big rooms with the free camera, which needs a number for each screen: more such rooms, that have no check either
CAMERA_SLOTS = {1: (0x15D, 0x17E, 0x1AD, 0x1AE, 0x1AF, 0x1E5, 0x1E6, 0x1E7, 0x1F1, 0x1F3, 0x1F7, 0x1F9, 0x1FB, 0x1FC),
                2: (0x233, 0x26C, 0x26D, 0x272, 0x273, 0x276, 0x281, 0x286, 0x291, 0x294, 0x29E, 0x2D4, 0x2DC, 0x2E7)}
FIRST_WORLD = 17       # (patches/freecamera.py: a world each, from OWN_WORLD on)
CAMERA = 0xAFA0        # save memory: the WORLD of the big room Link is in with the free camera, 0: none. Then what its slots' rooms had: their status, beaten enemies
STATUS, STATUS_SAVED, RECORD, KEPT, CLEARED = 0xAD00, 0xB100, 0xAF00, 0xAF40, 0xAF88  # save memory: nothing else uses it
SIGN = 0xDDFA          # the status of a room that the Color Dungeon does not have: $A5 once a game has STATUS_SAVED
HRAM = 0xFF81          # hOwnMap, hOwnRoom, OLD_MAP, OLD_ROOM
DIRECTORY, OWNERS = 0x7400, 0x7A00  # in crossed.py's bank: each room's bank and address, and as OWNERS and CELLS there
CUSTOM_SIZE = 0x40     # and that code in patches/custombanks.py, where all rooms are once there is one that somebody drew
OBJECTS = 0xBB10       # save memory: the objects of the room Link is in (240 bytes: their address, then these): the game can't read them there
FETCH_SIZE, FORMAT = 0x20, 2  # (the last of those bytes says how the rooms are stored: test builds before 0.29 had another way)
NOT_COPIED = {0x42, 0x61, 0x66, 0x86, 0xE5}  # entities that a copy goes without: owl statue, portal, switch, floating items
CHESTS = (0xA0, 0xA1)
NO_CHEST, CHEST, SPOT = 0x1C, 8, 9  # (a rupee chest's number: nobody sees it), where the record has it, and its cell (y, x: a digit each)
DRAWN = 0x8000         # as the source of a room: it is a drawn one, + its id
SYNC = 54              # CODE_ASM's Sync, in crossed.py's table
STUB_0, STUB_1, CHEST_STUB, APPEAR_STUB = 0x076D, 0x7F30, 0x5848, 0x7E40  # free: banks 0, 1, $14 (where patches/crossed.py made space) and 2


def mapOf(room):
    return OWN_MAPS + (room - FIRST >> 8)


class OwnRoom:
    """source: the game's room that it is a copy of, or None: drawing (roomdraw.py) says what it is, as text, and id is its name in the plan"""
    def __init__(self, map_nr, slot, source, number, event, tileset, sheets, objects, entities, chest=NO_CHEST, id=0, drawing=""):
        self.map_nr, self.slot, self.source, self.number = map_nr, slot, source, number
        self.event, self.tileset, self.sheets, self.objects, self.entities = event, tileset, bytes(sheets), bytes(objects), bytes(entities)
        self.chest, self.id, self.drawing = chest, id, drawing  # (id: + 0x100 for each screen before it)

    @property
    def screen(self):
        return self.id >> 8

    def part(self):
        """What is drawn on this screen"""
        import roomdraw
        return roomdraw.read(self.drawing).parts()[self.screen] if self.drawing else None

    def chestCell(self):
        return self.part().chest if self.drawing else None

    def name(self):
        if self.source:
            return "%03X+%d" % (self.source, self.number)
        import roomdraw
        return "R%d" % (self.id & 0xFF) + (".%d" % (self.screen + 1) if len(roomdraw.read(self.drawing).screens) > 1 else "") + ("+%d" % self.number if self.number else "")

    def export(self, addr, custom=False):
        """(its bytes, where in them its record starts). Before that what it is: the drawing, its length, the room it is a copy of or DRAWN + its id, and
        which copy. After it its entities, the address of its objects, and those. (Of a big room only the first screen has the drawing. custom: in patches/custombanks.py. Then their length)"""
        assert len(self.entities) <= 0x30
        text, spot = self.drawing.encode("ascii") if not self.screen else b"", (self.chestCell() if self.drawing else None) or 0
        head = text + len(text).to_bytes(2, "little") + (self.source or DRAWN + self.id).to_bytes(2, "little") + bytes((self.number,))
        record = bytes((self.map_nr, self.slot & 0xFF, self.event, self.tileset, *self.sheets, self.chest, spot % 10 | spot // 10 << 4, len(self.entities))) + self.entities
        if custom:
            assert len(self.objects) <= 0xF0 - 2, "%s has too many objects" % self.name()
            return head + record + bytes((len(self.objects),)) + self.objects, len(head)
        return head + record + (addr + len(head) + len(record) + 2).to_bytes(2, "little") + self.objects, len(head)


class CameraRoom:
    """A big room with the free camera. screens: the full numbers of its rooms, slots: the game's rooms that these are for the game, by their place there"""
    def __init__(self, world, drawing, screens, slots):
        self.world, self.drawing, self.screens, self.slots = world, drawing, screens, slots


class CameraSlot(int):
    """The number of a slot, as the room that has it now: own (its full number). Two of them are never the same"""
    def __new__(cls, slot, own):
        self = int.__new__(cls, slot)
        self.own = own
        return self

    __hash__ = object.__hash__

    def __eq__(self, other):
        return self is other


class OwnRooms(dict):
    """{full number: OwnRoom} of a ROM"""
    def __init__(self, rom):
        super().__init__()
        from patches import crossed
        layouts = crossed.readLayouts(rom)
        bank = rom.banks[banks.CROSSED] if layouts else None
        custom = len(rom.banks) > 0x100
        old = bool(bank) and not custom and rom.banks[OWN_PAGES][FETCH_SIZE - 1] != FORMAT  # (those had no drawn rooms)
        for room in sorted({room for layout in layouts.values() for room in layout if room >= FIRST}):
            page, low, high = bank[DIRECTORY - 0x4000 + (room - FIRST) * 3:][:3]
            data, at = rom.banks[page + custombanks.FIRST if custom else page], (low | high << 8) - 0x4000
            source, number, size = data[at - 3] | data[at - 2] << 8, data[at - 1], 0 if old else data[at - 5] | data[at - 4] << 8
            map_nr, slot, event, tileset = data[at:at + 4]
            sheets, chest, start = data[at + 4:at + 8], NO_CHEST if old else data[at + CHEST], at + (9 if old else 11)
            count = data[start - 1]
            objects = start + count + (1 if custom else 2)
            end = objects + 2
            while data[end] != 0xFE:
                end += {0xE: 5, 0x8: 3, 0xC: 3}.get(data[end] >> 4, 2)
            text = bytes(data[at - 5 - size:at - 5]).decode("ascii")
            if source >= DRAWN and source - DRAWN >> 8:
                text = next(own.drawing for own in self.values() if own.drawing and own.id == source - DRAWN & 0xFF)
            self[room] = OwnRoom(map_nr, (0x200 if 6 <= map_nr < 8 else 0x100) | slot, source if source < DRAWN else None, number, event, tileset, sheets,
                                 data[objects:end + 1], data[start:start + count], chest, max(0, source - DRAWN), text)

    def store(self, rom):
        """As many pages as they need"""
        if not self:
            return
        custom = any(own.drawing for own in self.values())
        first, page, end, size = (custombanks.FIRST, custombanks.PAGES, custombanks.PAGES_END, CUSTOM_SIZE) if custom else (0, OWN_PAGES, OWN_PAGES_END, FETCH_SIZE)
        bank, at = rom.banks[banks.CROSSED], 0x4000
        code = bytes.fromhex(ASM(FETCH_CUSTOM if custom else FETCH, 0x4000).decode())
        assert len(code) < size
        code = code.ljust(size - 1, b"\0") + bytes((FORMAT,))
        for n in range(page, end):
            rom.banks[first + n][:] = bytes(0x4000)
        for room, own in sorted(self.items()):
            if at == 0x4000 or at + len(own.export(at, custom)[0]) > 0x8000:
                if at != 0x4000:
                    page += 1
                assert page < end, "too many rooms"
                rom.banks[first + page][:len(code)] = code
                at = 0x4000 + size
            data, record = own.export(at, custom)
            rom.banks[first + page][at - 0x4000:at - 0x4000 + len(data)] = data
            bank[DIRECTORY - 0x4000 + (room - FIRST) * 3:DIRECTORY - 0x4000 + (room - FIRST) * 3 + 3] = bytes((page, at + record & 0xFF, at + record >> 8))
            at += len(data)

    def names(self):
        return [own.name() for _, own in sorted(self.items())]

    def drawings(self):
        return {"R%d" % (own.id & 0xFF): own.drawing for own in self.values() if own.drawing}


def create(rom, doors):
    """The copies, once the rooms of mixed dungeons have the walls that Crossed doors needs (patches/doors.py CUTS)"""
    import doorrando
    import ownrooms
    import roomdraw
    from patches import doors as doors_patch
    from roomEditor import Object, ObjectWarp, RoomEditor
    cells = {room: n for layout in doors.layouts.values() for n, room in enumerate(layout) if room >= FIRST}
    rom.camera_rooms, camera_slots = _cameras(doors, cells), {}
    for one in rom.camera_rooms:
        camera_slots.update({slot.own: int(slot) for slot in one.slots})
    for name in ownrooms.names:
        room, source = ownrooms.numberOf(name), ownrooms.source(name)
        cell, home = cells[room], ownrooms.lookOf(name)
        slot = camera_slots.get(room) or SLOTS[2 if home >= 7 else 1][(cell + cell // 8) % 2]
        drawing = ownrooms.drawingOf(name)
        if drawing:
            part = drawing.parts()[ownrooms.screenOf(name)]
            rom.own_rooms[room] = OwnRoom(home - 1, slot, None, int((name + "+0").split("+")[1]), drawing.event(), drawing.tileset(),
                                          roomdraw.sheets(drawing.allEnemies() if drawing.camera else drawing.enemiesOn(part.n, drawing.allEnemies())),
                                          b"\x04\x0D\xFE", b"\xFF", id=int(ownrooms.DRAWN.fullmatch(name)[1][1:]) + part.n * 0x100, drawing=drawing.code)
            _draw(rom, room, drawing, part)
            continue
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


def _cameras(doors, cells):
    """[CameraRoom]: the big rooms with the free camera"""
    import ownrooms
    found, taken = [], {}  # (taken: {(dungeon, its cell): slot})
    where = {room: (dungeon, n) for dungeon, layout in doors.layouts.items() for n, room in enumerate(layout) if room >= FIRST}
    for name in ownrooms.names:
        drawing = ownrooms.drawingOf(name)
        if not drawing or not drawing.camera or ownrooms.screenOf(name):
            continue
        rooms, hundred = ownrooms.screensOf(name), 2 if drawing.look >= 7 else 1
        there = doors.layouts[where[rooms[0]][0]]
        left = sorted(CAMERA_SLOTS[hundred], key=lambda slot: slot in there)  # (first those that this dungeon's map does not show)
        slots, usual = {}, {room: SLOTS[hundred][(cells[room] + cells[room] // 8) % 2] for room in rooms}
        if len(rooms) > 10:  # two have the slots that any other room of our own has
            slots = {room: slot for slot, room in {slot: room for room, slot in usual.items()}.items()}
        near = {room: {taken.get((where[room][0], where[room][1] + step)) for step in (1, -1, 8, -8)} for room in rooms}  # (rooms beside each other have different ones)
        for room in sorted(set(rooms) - set(slots), key=lambda room: (-len(near[room] - {None}), room)):
            slots[room] = next(slot for slot in left if slot not in near[room])
            left.remove(slots[room])
        taken.update((where[room], slots[room]) for room in rooms)
        found.append(CameraRoom(FIRST_WORLD + len(found), drawing, rooms, [CameraSlot(slots[room], room) for room in rooms]))
    assert len(found) <= MOST_CAMERAS
    return found


def _draw(rom, room, drawing, part):
    """The objects and enemies of a drawn room (of this screen), with open doorways"""
    import roomdraw
    from patches import doors as doors_patch
    from roomEditor import Object, RoomEditor
    re = RoomEditor(rom, room)
    re.animation_id, re.floor_object = drawing.animation(), roomdraw.FLOOR  # (four walls around it)
    walls = re.getTileArray()
    tiles = part.inRom()
    re.objects = [Object(n % 10, n // 10, tile) for n, tile in enumerate(tiles) if tile != walls[n]]
    doors_patch._shorten(re)
    re.entities = [(cell % 10, cell // 10, enemy) for enemy, cell in part.enemies]
    if any(tile in roomdraw.DRAWN for tile in part.tiles):
        re.entities.append((0, 0, roomdraw.GEM_DRAWER))
    re.store(rom)
    for side, at in part.exits.items():
        doors_patch._setDoor(rom, room, "NSWE".index(side), at, doors_patch.OPEN)


def _objects(rom, room):
    return rom.rooms_indoor_b[room - 0x200] if room >= 0x200 else rom.rooms_indoor_a[room - 0x100]


def follow(rom):
    """The copies have the enemies that their rooms have now (patches/enemizer.py), and what those need"""
    from roomEditor import RoomEditor
    for room, own in rom.own_rooms.items():
        if own.drawing:
            continue
        re = RoomEditor(rom, room)
        re.entities = [entity for entity in RoomEditor(rom, own.source).entities if entity[2] not in NOT_COPIED]
        re.store(rom)
        own.sheets = bytes(rom.room_sprite_data_indoor[own.source - 0x100])


def setConstants(doors):
    import assembler
    import patches.roomrules
    import patches.roompieces
    assembler.const("OWN_ROOMS", 1 if any(room >= FIRST for layout in (doors.layouts.values() if doors else ()) for room in layout) else 0)
    assembler.const("ROOM_RULES", 1 if patches.roomrules.wanted() else 0)
    assembler.const("ROOM_PIECES", 1 if patches.roompieces.wanted() else 0)
    assembler.const("CUSTOM", 1 if custombanks.wanted() else 0)
    assembler.const("BIG_ROOMS", 1 if patches.roomrules.wanted(big=True) else 0)
    assembler.const("CAMERA_ROOMS", 1 if cameraWanted() else 0)


def cameraWanted():
    """Is there a big room with the free camera?"""
    import ownrooms
    return any(ownrooms.drawingOf(name) and ownrooms.drawingOf(name).camera for name in ownrooms.names)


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
REC_CHEST   := $%04X            ; what is in its chest
REC_BANK    := $%04X
REC_OBJECTS := $%04X            ; the address where its page has the address of the objects
REC_LIST    := $%04X            ; the address of
REC_ENTITIES := $%04X
ROOM_RULES_BANK := $%02X
CAMERA_NOW  := $%04X            ; the big room Link is in with the free camera (patches/roomrules.py Camera), 0: none
R_BANK      := $%04X            ; the bank of this room's rules
R_ENTITIES  := $%04X            ; where the address of the entities is that List found
R_STAY      := $%04X            ; $A5: he left a screen of a big room just now
OBJECTS     := $%04X
ENTER       := $%04X            ; patches/custombanks.py
LEAVE       := $%04X
""" % (OWN_MAPS, HRAM, HRAM + 1, HRAM + 2, HRAM + 3, DIRECTORY, OWNERS, STATUS, STATUS_SAVED, SIGN, KEPT, CLEARED,
       RECORD, RECORD + 1, RECORD + 2, RECORD + 3, RECORD + 4, RECORD + CHEST, RECORD + 11, RECORD + 12, RECORD + 14, RECORD + 16, banks.ROOM_RULES, CAMERA, 0xBF5F, 0xBF96, 0xBF66, OBJECTS, custombanks.ENTER, custombanks.LEAVE)

# At the start of each page. de: a room's record -> RECORD, de: where the address of its objects is
FETCH = """
    ld   hl, $%04X
    ld   b, $0B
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
FETCH_CUSTOM = """
    ld   hl, $%04X
    ld   d, $0B
one:
    ld   a, [bc]
    inc  bc
    ld   [hl+], a
    dec  d
    jr   nz, one
    ld   d, a
    ld   hl, $%04X
two:
    ld   a, [bc]
    inc  bc
    ld   [hl+], a
    dec  d
    jr   nz, two
    ld   a, [bc]
    inc  bc
    ld   d, a
    ld   hl, $%04X
    ld   a, $%02X
    ld   [hl+], a
    ld   a, $%02X
    ld   [hl+], a
three:
    ld   a, [bc]
    inc  bc
    ld   [hl+], a
    dec  d
    jr   nz, three
    ret
""" % (RECORD, RECORD + 16, OBJECTS, OBJECTS + 2 & 0xFF, OBJECTS + 2 >> 8)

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
#IF CUSTOM
    ld   a, BANK_SELF           ; (the objects are in the save memory: any bank does)
#ELSE
    ld   a, b
#ENDIF
    ld   [REC_BANK], a
#IF CAMERA_ROOMS
    push bc
    push de
    call CameraRoom
    pop  de
    pop  bc
    ld   a, b
#ENDIF
    call .fetch
    ld   hl, REC_OBJECTS
#IF CUSTOM
    ld   a, LOW(OBJECTS)
    ld   [hl+], a
    ld   a, HIGH(OBJECTS)
    ld   [hl+], a
#ELSE
    ld   a, e
    ld   [hl+], a
    ld   a, d
    ld   [hl+], a
#ENDIF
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
#IF CUSTOM
    ld   a, BANK_SELF           ; patches/custombanks.py
    push af
    ld   hl, LEAVE
    push hl
    ld   a, b
    ld   b, d
    ld   c, e
    ld   de, $4000
    jp   ENTER
#ELSE
    ld   a, BANK_SELF
    push af
    ld   hl, $4000
    ld   a, b
    jp   $3FF5
#ENDIF

#IF CAMERA_ROOMS
; Link goes to hOwnMap, hOwnRoom (0: a room of the game): the slots of a big room with the free camera
CameraRoom:
    ld   a, [$DBAF]             ; wCurrentBank
    push af
    call .far
    pop  af
    ld   [$DBAF], a
    ret
.far:
    ld   a, BANK_SELF
    push af
    ld   hl, $4015              ; patches/roomrules.py Camera
    ld   a, ROOM_RULES_BANK
    jp   $3FF5
#ENDIF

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
#IF BIG_ROOMS
    jr   nz, .own
    call $27D0
    xor  a
    ld   [R_STAY], a            ; (a room of the game: a big room begins anew)
    ret
.own:
#ELSE
    ret  z
#ENDIF
    push de
    call Sync
#IF BIG_ROOMS
    ld   a, [$DBAF]             ; wCurrentBank
    push af
    call .save
    pop  af
    ld   [$DBAF], a
#ENDIF
#IF CAMERA_ROOMS
    ld   a, [CAMERA_NOW]        ; (its slots stay as they are)
    and  a
    jr   nz, .left
#ENDIF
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
.left:
    xor  a
    ldh  [OWN_MAP], a
    pop  de
    ret
#IF BIG_ROOMS
.save:
    ld   a, BANK_SELF
    push af
    ld   hl, $400F              ; patches/roomrules.py Save
    ld   a, ROOM_RULES_BANK
    jp   $3FF5
#ENDIF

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
#IF CAMERA_ROOMS
    call $27D0
    ld   a, [CAMERA_NOW]
    and  a
    ret  nz
#ENDIF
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
#IF CAMERA_ROOMS
    ld   [CAMERA_NOW], a
#ENDIF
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
#IF CAMERA_ROOMS
    ldh  a, [OWN_MAP]           ; (Watch gives them their status again)
    push af
    xor  a
    ldh  [OWN_MAP], a
    call CameraRoom
    pop  af
    ldh  [OWN_MAP], a
#ENDIF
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
#IF CAMERA_ROOMS
    call $27D0
    ld   a, [CAMERA_NOW]
    and  a
    jr   z, .mine
    ldh  a, [hMapRoom]
    ld   hl, REC_ROOM
    cp   [hl]
    jr   z, .mine
    push bc                     ; a screen next to Link's
    ld   a, [$DBAF]
    push af
    call .list
    pop  af
    ld   [$DBAF], a
    pop  bc
    call $27D0
    ld   a, LOW(R_ENTITIES)
    sub  c
    ld   l, a
    ld   a, HIGH(R_ENTITIES)
    sbc  b
    ld   h, a
    ret
.list:
    ld   a, BANK_SELF
    push af
    ld   hl, LEAVE
    push hl
    ld   de, $4012              ; patches/roomrules.py List
    ld   a, [R_BANK]
    jp   ENTER
.mine:
#ENDIF
#IF ROOM_RULES
    push bc
    ld   a, [$DBAF]             ; wCurrentBank
    push af
    call .rules
    pop  af
    ld   [$DBAF], a
    pop  bc
#ENDIF
    call $27D0
    ld   a, LOW(REC_LIST)
    sub  c
    ld   l, a
    ld   a, HIGH(REC_LIST)
    sbc  b
    ld   h, a
    ret
#IF ROOM_RULES
.rules:
    ld   a, BANK_SELF
    push af
    ld   hl, $4003              ; patches/roomrules.py Load
    ld   a, ROOM_RULES_BANK
    jp   $3FF5
#ENDIF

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


def addChests(rom):
    """A chest that appears does so where it is drawn. In the game it is always at the same place (02:5EAB, 02:5ED3), or below if Link is there.
    14:5900: what is in the chest of this room -> [hMultiPurpose8]. (0x5844: patches/crossed.py has the game's code before it)"""
    from patches.crossed import _stub
    _stub(rom, 0x02, APPEAR_STUB, """
        ldh  [$FFD8], a         ; the puff of smoke (what was at 02:5ECC): +0
        call spot
        jr   z, smoke
        ld   a, l
        add  a, $08
        ldh  [$FFD7], a
        ld   a, h
        add  a, $10
        ldh  [$FFD8], a
    smoke:
        ld   a, $03
        ret
        ldh  [$FFCD], a         ; the chest (02:5EED): +20
        ld   a, $80
        ldh  [$FFCE], a
        call spot
        ld   a, $80
        ret  z
        ld   a, h
        ldh  [$FFCD], a
        ld   a, l
        ldh  [$FFCE], a
        ret
    spot:                       ; z: a room of the game. l, h: where it is in this one
        ldh  a, [$%04X]         ; hOwnMap
        and  a
        ret  z
        call $27D0
        ld   a, [$%04X]
        ld   h, a
        swap a
        and  $F0
        ld   l, a
        ld   a, h
        and  $F0
        ld   h, a
        ldh  a, [$FF99]         ; hLinkPositionY
        sub  h
        sub  $08
        cp   $10
        jr   nc, there
        ldh  a, [$FF98]
        sub  l
        add  a, $08
        cp   $20
        jr   nc, there
        ld   a, h
        add  a, $10
        ld   h, a
    there:
        or   $FF
        ret
    """ % (HRAM, RECORD + SPOT))
    rom.patch(0x02, 0x1ECC, ASM("ldh [$FFD8], a\nld a, $03"), ASM("call $%04X" % APPEAR_STUB), fill_nop=True)
    rom.patch(0x02, 0x1EED, ASM("ldh [$FFCD], a\nld a, $80\nldh [$FFCE], a"), ASM("call $%04X" % (APPEAR_STUB + 20)), fill_nop=True)
    _stub(rom, 0x14, CHEST_STUB, """
        ldh  a, [$FFF6]         ; (what was there)
        ld   e, a
        ld   a, [$DBA5]         ; wIsIndoor
        and  a
        ret  z
        ldh  a, [$%04X]         ; hOwnMap
        and  a
        ld   a, [$DBA5]
        ret  z
        pop  hl
        call $27D0
        ld   a, [$%04X]
        ldh  [$FFDF], a
        ret
    """ % (HRAM, RECORD + CHEST))
    rom.patch(0x14, 0x1900, ASM("ldh a, [$FFF6]\nld e, a\nld a, [$DBA5]"), ASM("call $%04X" % CHEST_STUB), fill_nop=True)


def addHooks(rom, bank, objects, entities, tileset, sheets, save_rooms):
    """bank: crossed.py's, with its addresses of these"""
    from patches.crossed import _stub
    call = lambda address: "ld a, $%02X\nld [$2100], a\ncall $%04X\n" % (bank, address)
    rom.patch(0x00, 0x31A6, 0x31BF, ASM(call(objects) + "ldh [$FFE8], a\nld [$2100], a\njr $6F"), fill_nop=True)  # (hRoomBank. To 00:3224)
    rom.patch(0x00, 0x3850, 0x3868, ASM(call(entities) + "ld a, $16\nld [$2100], a" + ("\njr $%02X" % (0x3868 - custombanks.LEAVE) if custombanks.wanted() else "")), fill_nop=True)
    rom.patch(0x00, 0x0D29, 0x0D45, ASM(call(tileset) + "ld a, $20\nld [$2100], a"), fill_nop=True)
    if custombanks.wanted():
        custombanks.addHelpers(rom)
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
