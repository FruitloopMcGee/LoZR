"""Doors that need more than a small key.

Boss souls: the boss door shows the boss's face and needs his soul. It is the game's own boss door (object 0xF8), so it needs
the nightmare key too, unless the nightmare door is somewhere else.

Door rando: any doorway can be the nightmare door (doorrando.py _pickNightmare). In the room data it is a locked door
(0xEC-0xEF), so the game keeps it open for good. When the room loads (01:6CCE) its two tiles turn into a boss door.
The door before the boss is then open, or needs just the soul.

Faces and doors are tiles in VRAM bank 1 (00:2C9A). With the LoZR core each boss has his own colors (patches/tilecolors.py)."""
import binascii

from assembler import ASM, Assembler
from patches import banks
from utils import formatText

BANK = banks.BOSS_DOORS
CODE, ITEMS, SECONDS, BOSSES, FACES, DOORS, ROOMS, TEXTS = 0x4000, 0x4280, 0x42F0, 0x4300, 0x4400, 0x4600, 0x4700, 0x4800
# ITEMS: what 2C:47C0 has.
# BOSSES, 8 bytes per dungeon: its boss, what his door takes (SOUL | NIGHTMARE), address of his FACES (4 tiles),
#   address of its nightmare door's DOORS (4 tiles a side; high byte 0: none)
# ROOMS, 5 bytes per nightmare door: map, room, side (0-3: top, bottom, left, right), cell, first object. $FE ends it
# SECONDS: the second object, by side. TEXTS, 0x80 per boss: the soul is missing; the nightmare key too
SOUL, NIGHTMARE = 1, 2
FACE_TILES = (0x5C, 0x5D, 0x5E, 0x5F)  # VRAM bank 1, $95C0-$95FF: nothing else uses them (the map's bar ends at 0x5B, its small map starts at 0x60)
DOOR_TILES = 0x74                   # and $9740-$97BF: 4 for a door at the top or the left, 4 for the other side (the small map ends at 0x72)
DOOR_ROOMS = {1: (0x10B, 4), 2: (0x12D, 4), 3: (0x15B, 4), 4: (0x16C, 4), 5: (0x18B, 4), 6: (0x1C4, 4), 7: (0x22D, 2), 8: (0x23B, 4)}  # and the column
MARK, VRAM1 = 0x10, 0x08            # attribute bits (patches/tilecolors.py MARK)
TILEMAP = 0x03B0                    # bank $08: by object, its 4 tiles
PHYSICS = 0x0BD4                    # bank $08: by object, how Link walks on it
ATTRIBUTES = 0x2076                 # bank $1A: by map, the address in bank $23 of 4 attributes for each object
COLOR_TILEMAP, COLOR_PHYSICS, COLOR_ATTRIBUTES = 0x0760, 0x0CD4, 0x2000  # the Color Dungeon's
OPENING = 0x59D4 - 0x4000 + 8 * 4   # bank 2: the tiles of the boss door as it opens
BOSS_DOOR = (0xA4, 0xA5)
KEY_DOORS = ((0x2D, 0x2E), (0x2F, 0x30), (0x31, 0x32), (0x33, 0x34))  # by side
NIGHTMARE_DOORS = ((0x18, 0x19), (0x1A, 0x89), (0x91, 0x92), (0x9D, 0xCC))  # by side: objects that no room inside has
STUB = 0x7FD0                       # bank 1: free behind patches/stairs.py's

CREAM = (0xFF, 0xEC, 0xAC)
# By boss: its color, its face (12x11: . dark, # black, c the color, w cream)
PICTURES = (
    ((0x18, 0xA8, 0x40), (  # Moldorm
        "..c.cccc.c..",
        ".c.cccccc.c.",
        "..cc####cc..",
        "ccc##cc##ccc",
        ".cc#cwwc#cc.",
        "ccc##cc##ccc",
        "..cc####cc..",
        ".cwwwccwwwc.",
        ".cw#wccw#wc.",
        "..ccc..ccc..",
        "..ww....ww..",
    )),
    ((0xF0, 0x20, 0x30), (  # Genie
        ".....cc.....",
        ".....##.....",
        "....wwww....",
        "..wwwwwwww..",
        ".ww##ww##ww.",
        ".www#ww#www.",
        ".wwwwccwwww.",
        "cw#wwwwww#wc",
        "cwc######cwc",
        "cwwcc##ccwwc",
        "ccwwccccwwcc",
    )),
    ((0x20, 0x88, 0xFF), (  # Slime Eye
        "....cccc....",
        "..cccccccc..",
        ".cccccccccc.",
        ".c########c.",
        "cwwwwwwwwwwc",
        "cwwwccccwwwc",
        "cwwcc##ccwwc",
        "cwwcc##ccwwc",
        ".cwwccccwwc.",
        ".ccwwwwwwcc.",
        "...cccccc...",
    )),
    ((0xE8, 0x88, 0x18), (  # Angler Fish
        ".ww..c......",
        "ww.w.cc...c.",
        "...wcccc.cc.",
        "..wcccccccc.",
        ".wc##cccccc.",
        "wwc#wcc#ccc.",
        "ww#cccc#ccc.",
        "#w#w#cc#cccc",
        "w#w#ccccc.cc",
        ".wwccccc...c",
        "...cc.cc....",
    )),
    ((0xB0, 0x78, 0xD0), (  # Slime Eel
        "...cccccc...",
        "..cccccccc..",
        ".ccc####ccc.",
        ".cc#cccc#cc.",
        ".c#cccccc#c.",
        ".c#cc##cc#c.",
        ".cc#c##c#cc.",
        ".www#cc#www.",
        ".w#wc##cw#w.",
        "..wwc##cww..",
        "....c##c....",
    )),
    ((0xF0, 0x90, 0x28), (  # Facade
        "w..........w",
        "ww........ww",
        "cwww....wwwc",
        ".cwww..wwwc.",
        "..cww..wwc..",
        "............",
        "............",
        "w..........w",
        "ww........ww",
        "cwwwwwwwwwwc",
        "..cwwwwwwc..",
    )),
    ((0xFF, 0x80, 0x10), (  # Evil Eagle
        ".....wwwww..",
        "...wwwwwwww.",
        "..w###wwwww.",
        ".cww##wwwww.",
        "cccwwwwwwww.",
        "ccccwwwwww..",
        "cc##cwwwwww.",
        "cc.ccwwwwww.",
        ".c..wwwwwwww",
        "...wwwwwwwww",
        "..w.ww.ww.ww",
    )),
    ((0xF8, 0x30, 0x28), (  # Hot Head
        "..w..w..w...",
        "..ww.ww.ww.w",
        "w.wwwwwwww.w",
        "wwwcwwccwwww",
        "wwcccccccccw",
        "wc###cc###cw",
        "wcc##cc##ccw",
        "wccccccccccw",
        "wc#c#cc#c#cw",
        ".wc######cw.",
        "..wwccccww..",
    )),
)


def picture(boss):
    """The door's 16x16 pixels (0: cream, 1: the boss's color, 2: dark, 3: black), a string a row"""
    rows = ["3" + "0" * 14 + "3"] * 2 + ["3" + "1" * 14 + "3"]
    rows += ["31" + "".join({".": "2", "#": "3", "c": "1", "w": "0"}[pixel] for pixel in line) + "13" for line in PICTURES[boss][1]]
    return rows + ["31" + "2" * 12 + "13"] * (15 - len(rows)) + ["3" * 16]


def colors(boss):
    """Its 4 colors, 15 bits each"""
    color = PICTURES[boss][0]
    return tuple((r >> 3) | (g >> 3) << 5 | (b >> 3) << 10 for r, g, b in (CREAM, color, tuple(c // 5 for c in color), (0, 0, 0)))


def _tiles(rows):
    """4 tiles of 16x16 pixels: upper left, upper right, lower left, lower right"""
    data = bytearray()
    for top in (0, 8):
        for left in (0, 8):
            for row in rows[top:top + 8]:
                pixels = [int(pixel) for pixel in row[left:left + 8]]
                data += bytes(sum((pixel >> bit & 1) << 7 - n for n, pixel in enumerate(pixels)) for bit in (0, 1))
    return bytes(data)


def _put(rom, bank_nr, addr, code):
    bank, at = rom.banks[bank_nr], addr & 0x3FFF
    assert not any(bank[at:at + len(code)]), "%02X:%04X in use" % (bank_nr, addr)
    bank[at:at + len(code)] = code


CODE_ASM = """
BOSSES := $%04X
TEXTS  := $%04X
ITEMS  := $%04X
ROOMS  := $%04X
SECONDS := $%04X
VFACES := $%04X
VDOORS := $%04X

    jp   LoadTiles              ; +0
    jp   TryDoor                ; +3
    jp   LoadRoom               ; +6

; Link walks into a door ([$FFE4]: $90-$93 locked, $94-$97 shutter, $98 boss). -> e: 0: opens, 1: stays shut, else a text.
; d: how far open it starts (wDBAC). The nightmare door skips the half open look, which the game draws as a locked door
TryDoor:
    ld   d, $00
    ldh  a, [$FFE4]             ; hMultiPurposeD
    cp   $98
    jr   z, .boss
    ld   e, $01
    cp   $94
    jr   c, .key
    ld   a, [$C18E]             ; wRoomEvent
    and  a
    ret  nz
    dec  e
    ret
.key:
    call FindRoom
    jr   nz, .small
    ldh  a, [$FFE4]
    sub  $90
    cp   [hl]
    jr   nz, .small
    ld   d, $07
    dec  e
    ld   a, [$DBCF]             ; wHasDungeonBossKey
    and  a
    ret  nz
    ld   e, $07                 ; "You need the nightmare key"
    ret
.small:
    ld   hl, $DBD0              ; wSmallKeysCount
    ld   a, [hl]
    and  a
    ret  z
    dec  [hl]
    dec  e
    ret
.boss:
    call FindBoss
    ld   e, $00                 ; what is missing
    jr   c, .color
    ld   b, [hl]                ; the boss
    inc  hl
    ld   c, [hl]
    bit  1, c
    jr   z, .soul
    ld   a, [$DBCF]             ; wHasDungeonBossKey
    and  a
    jr   nz, .soul
    set  1, e
.soul:
    bit  0, c
    jr   z, .missing
    ld   l, b
    inc  l
    ld   a, [$DAFF]             ; the souls (patches/bank3e.asm/chest.asm AddBossSoul)
.bit:
    rrca
    dec  l
    jr   nz, .bit
    jr   c, .missing            ; (rrca: the last bit out is the boss's)
    set  0, e
.missing:
    ld   a, e
    and  a
    ret  z
    ld   e, $07                 ; "You need the nightmare key"
    cp   2
    ret  z
    ; the text about this soul: to wCustomMessage
    ld   h, b                   ; TEXTS + boss * $100 + (the key too: $80)
    ld   l, $00
    cp   3
    jr   nz, .copy
    ld   l, $80
.copy:
    ld   a, h
    add  a, HIGH(TEXTS)
    ld   h, a
    ld   de, $C0A0              ; wCustomMessage
.letter:
    ld   a, [hl+]
    ld   [de], a
    inc  de
    cp   $FF
    jr   nz, .letter
    ld   e, $C9
    ret
.color:                         ; the Color Dungeon's asks for its nightmare key, as in the game
    ld   a, [$DBCF]             ; wHasDungeonBossKey
    and  a
    ret  nz
    ld   e, $07
    ret

; hl: this dungeon's place in BOSSES. Carry: it has none
FindBoss:
    ldh  a, [hDungeonNow]
    cp   $08
    ccf
    ret  c
    add  a, a
    add  a, a
    add  a, a
    ld   l, a
    ld   h, HIGH(BOSSES)
    ret

; Has this room a nightmare door? z: hl: the side
FindRoom:
    ld   hl, ROOMS
.next:
    ld   a, [hl+]
    cp   $FE
    jr   z, .none
    ld   b, a
#IF OWN_ROOMS
    ldh  a, [$FF81]             ; hOwnMap, hOwnRoom: a room of our own (patches/ownrooms.py)
    and  a
    jr   z, .game
    cp   b
    jr   nz, .no
    ldh  a, [$FF82]
    jr   .low
.game:
#ENDIF
    ldh  a, [hMapId]
    cp   b
    jr   nz, .no
    ldh  a, [hMapRoom]
.low:
    cp   [hl]
    jr   nz, .no
    inc  hl
    ret
.no:
    ld   a, l
    add  a, 4
    ld   l, a
    jr   .next
.none:
    and  a                      ; nz
    ret

; A room is loaded: the locked door that is the nightmare door becomes one, if it is still shut
LoadRoom:
    ld   a, [$DBA5]             ; wIsIndoor
    and  a
    ret  z
    call FindRoom
    ret  nz
    ld   a, [hl+]               ; the side
    ld   b, a
    ld   a, [hl+]
    add  a, $11                 ; wRoomObjects
    ld   e, a
    ld   d, $D7
    ld   a, b                   ; the locked door's first object: $2D, $2F, $31, $33
    add  a, a
    add  a, $2D
    ld   c, a
    ld   a, [de]
    cp   c
    ret  nz
    ld   a, [hl+]
    ld   [de], a
    ld   a, e
    bit  1, b
    jr   nz, .below
    inc  a
    jr   .second
.below:
    add  a, $10
.second:
    ld   e, a
    ld   l, b
    ld   h, $00
    ld   bc, SECONDS
    add  hl, bc
    ld   a, [hl]
    ld   [de], a
    ret

; A map's tiles load while the screen is off: the usual ones (00:2C9A), then the face for this dungeon
LoadTiles:
    ld   hl, ITEMS
    ld   de, $DCC0              ; wAnimatedScrollingTilesStorage
    ld   bc, $0040
    call $2914                  ; CopyData
    call FindBoss
    ret  c
    inc  hl
    inc  hl
    ld   a, $01
    ldh  [$FF4F], a             ; rVBK
    push hl
    ld   a, [hl+]
    ld   h, [hl]
    ld   l, a
    ld   de, VFACES
    ld   bc, $0040
    call $2914
    pop  hl
    inc  hl
    inc  hl
    ld   a, [hl+]
    ld   h, [hl]
    ld   l, a
    ld   a, h
    and  a
    ld   de, VDOORS
    ld   bc, $0080
    call nz, $2914
    xor  a
    ldh  [$FF4F], a
    ret
"""


def _turned(rom):
    """The game's boss door as 16x16 pixels, turned to each side"""
    data = rom.banks[0x2D][0x1000:0x1040]
    top = ["".join(str(sum((data[(y // 8 * 2 + x // 8) * 16 + y % 8 * 2 + bit] >> 7 - x % 8 & 1) << bit for bit in (0, 1))) for x in range(16)) for y in range(16)]
    left = ["".join(top[x][15 - y] for x in range(16)) for y in range(16)]
    return top, top[::-1], left, [row[::-1] for row in left]


def _place(room, other):
    """(the side of the room its doorway to the other is in, where it starts there)"""
    import doorrando
    for a, b, way, at_a, at_b, _ in doorrando.DOORWAYS[doorrando.HOME[room]]:
        if (a, b) == (room, other):
            return 1 if way == "v" else 3, at_a
        if (a, b) == (other, room):
            return 0 if way == "v" else 2, at_b


def _openBossDoor(rom, dungeon):
    """The nightmare door is another one, and no soul is asked for: the door before the boss is open"""
    from roomEditor import RoomEditor
    re = RoomEditor(rom, DOOR_ROOMS[dungeon][0])
    door, = [obj for obj in re.objects if obj.type_id == 0xF8]
    door.type_id = 0xF4
    re.store(rom)


def nightmareSides(doors):
    """{(room, side)}: the nightmare doors that are not before the boss, both sides. Their object is a locked door's (see above)"""
    import doorrando
    result = set()
    for number in doors.kinds if doors else ():
        if doors.nightmare(number):
            home, a, b = doors.nightmareDoorway(number)
            for room, other in ((a, b), doors.across(home, a, b)):
                shadow = getattr(doorrando.DUNGEONS[doorrando.HOME[room]], "SHADOWS", {}).get(room)
                result |= {(place, _place(room, other)[0]) for place in (room, shadow) if place}
    return result


def addBossDoors(rom, boss_mapping, souls, doors, keys=True):
    """boss_mapping: by dungeon, its boss. souls: Boss souls. doors: doorrando.Doors or None. keys: there are nightmare keys. After patches/stairs.py"""
    import doorrando
    import patches.freecamera
    import patches.ownrooms
    from utils import _NAMES
    elsewhere = {number: doors.nightmareDoorway(number) for number in range(1, 9) if doors and doors.nightmare(number)}
    if not souls and not elsewhere:
        return
    patches.freecamera.expandRom(rom)
    for number in elsewhere if not souls else ():
        _openBossDoor(rom, number)
    assert not any(rom.banks[BANK]), "bank $%02X in use" % BANK
    asm = Assembler()
    asm.process(CODE_ASM % (BOSSES, TEXTS, ITEMS, ROOMS, SECONDS, 0x9000 + FACE_TILES[0] * 16, 0x9000 + DOOR_TILES * 16), base_address=CODE, bank=BANK)
    asm.link()
    code = list(asm.getSections())[0].data
    assert CODE + len(code) <= ITEMS
    _put(rom, BANK, CODE, code)
    _put(rom, BANK, ITEMS, rom.banks[0x2C][0x07C0:0x0800])
    turned = [_tiles(rows) for rows in _turned(rom)]
    for way, sides in enumerate(((0, 1), (2, 3))):  # up and down, left and right
        _put(rom, BANK, DOORS + way * 0x80, b"".join(turned[side] for side in sides))
    rooms, ways = [], {}
    for number, (home, a, b) in elsewhere.items():
        for room, other in ((a, b), doors.across(home, a, b)):
            side, at = _place(room, other)
            ways[number] = side >> 1
            home_now = doorrando.HOME[room]
            for place in (room, getattr(doorrando.DUNGEONS[home_now], "SHADOWS", {}).get(room)):  # (Eagle's Tower: the room that takes its place)
                if place:
                    rooms.append((patches.ownrooms.mapOf(place) if home_now == doorrando.OWN else home_now - 1 & 0xFF, place & 0xFF, side, ((at, 0), (at, 7), (0, at), (9, at))[side], NIGHTMARE_DOORS[side][0]))
    _put(rom, BANK, ROOMS, b"".join(bytes((map_nr, room, side, y << 4 | x, obj)) for map_nr, room, side, (x, y), obj in rooms) + b"\xFE")
    _put(rom, BANK, SECONDS, bytes(second for _, second in NIGHTMARE_DOORS))
    for number in range(8):
        takes = (SOUL if souls else 0) | (0 if number + 1 in elsewhere or not keys else NIGHTMARE)
        tiles = DOORS + ways[number + 1] * 0x80 if number + 1 in ways else 0
        _put(rom, BANK, BOSSES + number * 8, bytes((boss_mapping[number], takes)) + (FACES + boss_mapping[number] * 0x40).to_bytes(2, "little") + tiles.to_bytes(2, "little"))
        _put(rom, BANK, FACES + number * 0x40, _tiles(picture(number)))
        soul = _NAMES["BOSS_SOUL%d" % (number + 1)]
        for at, text in ((0, "You need the %s!" % soul), (0x80, "You need the {NIGHTMARE_KEY} and the %s!" % soul)):
            text = formatText(text)
            assert len(text) <= 0x5E  # ($C0A0-$C0FD)
            _put(rom, BANK, TEXTS + number * 0x100 + at, text)

    # Call TryDoor when Link is at a door. Bank 2 is full, so all of this replaces the game's code for it
    rom.patch(0x02, 0x3119, "F0E4FE94300DFAD0DBA7CA77723DEAD0DB181BFE982809FA8EC1A72811C37772FACFDBA720083E07CDFE74C37772" "F0E4D690EA89C1AFEAACDB3C", ASM("""
        push bc
        call far
        pop  bc
        ld   a, e
        and  a
        jr   z, open
        dec  a
        jr   z, solid
        inc  a
        call $74FE              ; OpenDialogInTable0AndClearIncrement
    solid:
        jp   $7277              ; ApplyCollisionWithSolid
    far:
        ld   a, $02
        push af
        ld   hl, $%04X
        ld   a, $%02X
        jp   $3FF5
    open:                       ; as the game (02:7147)
        ldh  a, [$FFE4]         ; hMultiPurposeD
        sub  $90
        ld   [$C189], a         ; wDoorEvent
        ld   a, d
        ld   [$DBAC], a
        ld   a, $01
    """ % (CODE + 3, BANK), 0x7119), fill_nop=True)
    # The items' tiles (after the graphics packs changed them), and the doors'
    rom.patch(0x00, 0x2C9A, "3E0CCD0B0BEA002121C04711C0DC014000CD1429", ASM("""
        ld   a, $%02X
        call $080C              ; SwitchBank
        call $%04X
    """ % (BANK, CODE)), fill_nop=True)

    def attributes(number, obj):
        if number == 8:  # the Color Dungeon
            return COLOR_ATTRIBUTES + obj * 4
        return int.from_bytes(rom.banks[0x1A][ATTRIBUTES + number * 2:ATTRIBUTES + number * 2 + 2], "little") - 0x4000 + obj * 4

    tilemap, colours = rom.banks[0x08], rom.banks[0x23]
    if elsewhere:
        # 01:6CCE, the end of LoadRoom: LoadRoom. (patches/stairs.py can have it already: on to that)
        there = rom.banks[0x01][0x2CCE:0x2CD1]
        assert there[0] in (0x01, 0xCD)
        _put(rom, 0x01, STUB, binascii.unhexlify(ASM("""
            ld   a, [$DBAF]         ; wCurrentBank: it need not be this one
            push af
            call far
            pop  af
            ld   [$DBAF], a
            %s
        far:
            ld   a, $01
            push af
            ld   hl, $%04X
            ld   a, $%02X
            jp   $3FF5
        """ % ("jp   $%04X" % (there[1] | there[2] << 8) if there[0] == 0xCD else "ld   bc, $6CA5\n            ret", CODE + 6, BANK), STUB)))
        rom.patch(0x01, 0x2CCE, there.hex(), ASM("call $%04X" % STUB))
        # The new objects: the locked doors' frames, the boss door's tiles and colors in them
        for side, (objects, locked) in enumerate(zip(NIGHTMARE_DOORS, KEY_DOORS)):
            tiles = [DOOR_TILES + (side & 1) * 4 + n for n in range(4)]
            inner = {(0, 1): tiles[0], (0, 3): tiles[2], (1, 0): tiles[1], (1, 2): tiles[3]} if side < 2 else \
                {(0, 2): tiles[0], (0, 3): tiles[1], (1, 0): tiles[2], (1, 1): tiles[3]}
            for half, (obj, like) in enumerate(zip(objects, locked)):
                for tiles_at, physics in ((TILEMAP, PHYSICS), (COLOR_TILEMAP, COLOR_PHYSICS))[:2 if doors.links else 1]:
                    tilemap[tiles_at + obj * 4:tiles_at + obj * 4 + 4] = bytes(inner.get((half, n), tilemap[tiles_at + like * 4 + n]) for n in range(4))
                    tilemap[physics + obj] = tilemap[physics + like]
                for number in range(9 if doors.links else 8):
                    color = colours[attributes(number, BOSS_DOOR[0]) + 1]
                    for n in range(4):
                        colours[attributes(number, obj) + n] = color | VRAM1 if (half, n) in inner else colours[attributes(number, like) + n]
    if souls:
        # The door before the boss: its frame stays
        upper_left, upper_right, lower_left, lower_right = FACE_TILES
        for obj, tiles, outer in zip(BOSS_DOOR, ((0x28, upper_left, 0x38, lower_left), (upper_right, 0x28, lower_right, 0x38)), ((0, 2), (1, 3))):
            tilemap[TILEMAP + obj * 4:TILEMAP + obj * 4 + 4] = bytes(tiles)
            for number in range(8):
                for n in range(4):
                    if n not in outer:
                        colours[attributes(number, obj) + n] |= MARK | VRAM1
        rom.patch(0x02, OPENING, "0203", bytes((lower_left, lower_right)).hex())


def roomDoor(rom, room):
    """{cell (x + y * 10): (locked door's object, nightmare door's)}, for code that reads room data (patches/freecamera.py)"""
    from patches.crossed import pageOf
    if len(rom.banks) <= BANK or not any(rom.banks[BANK][ROOMS - 0x4000:ROOMS - 0x4000 + 5]):
        return {}
    data = rom.banks[BANK][ROOMS - 0x4000:]
    for at in range(0, 0x100, 5):
        if data[at] == 0xFE:
            return {}
        map_nr, low, side, cell = data[at:at + 4]
        if pageOf(map_nr) | low == room:
            first = (cell & 0x0F) + (cell >> 4) * 10
            return {n: pair for n, pair in zip((first, first + (1 if side < 2 else 10)), zip(KEY_DOORS[side], NIGHTMARE_DOORS[side]))}


def tileColors(boss_mapping):
    """For patches/tilecolors.py addTileColors: {map: {(tile, attributes): its colors}}"""
    return {number: {(tile, 0x80 | VRAM1): colors(boss_mapping[number]) for tile in FACE_TILES} for number in range(8)}
