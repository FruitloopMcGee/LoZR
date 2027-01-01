"""Crossed doors: slides between two rooms with different tiles and colors.

The game has one set of tiles and one set of colors, so the room Link leaves would suddenly look like the new one.
Before the slide starts, this moves the old room out of the way:
1. Its tiles go to VRAM bank 1, and its cells point there (attribute bit 3). This can't be seen
2. Its colors go to palettes the new room does not need. Worked out per doorway, see mixPalettes
3. The new room's tiles load where they always do
Shortly before the slide ends (SOON pixels), the new room gets all its own colors back (SlideEnd).

It hooks into the game's room change (02:79CE): state 1 notes the old room, state 2 then runs SlideTiles.
With the free camera, patches/freecamera.py calls SlideTiles itself (cameraHook)."""
import binascii

from assembler import ASM
from patches import banks, ownrooms
from patches.slidecolors import SHOWN

BANK = banks.SLIDES
CODE, CLASSES, JOINTS, OWN, COLORS = 0x4000, 0x4800, 0x4900, 0x7600, 0x7800  # in it: the code, what each tile is (1 the room's, 2 animated,
# 4 the dungeon's), the joints, each room's palettes (10 numbers), all palettes (8 bytes each)
STUB_ADDR = 0x6258      # bank 2: free behind patches/doors.py's stub
DMA_ADDR = 0x074C       # bank 0: free (patches/aesthetics.py allowColorDungeonSpritesEverywhere; the other overworlds' use of it is not for us)
SOON_ADDR = 0x7E00      # bank 2: free
SOON = 16
FADE_ADDR = 0x7FC0      # bank $21: its free end
HUD_PALETTES = (1, 2)   # (patches/chestcolors.py)

FLOORS, WALLS, ITEMS = (0x20, 0x0589), (0x20, 0x05A9), (0x20, 0x05CA)   # by map: the high byte of its tiles' address, in banks $2D and $32
COLOR_FLOOR, COLOR_WALLS, COLOR_ITEMS = 0x60, (0x20, 0x05C9), 0x61       # the Color Dungeon's: in banks $35, $2D, $35 (00:2C39)
COLOR_ROOMS = (0x20, 0x05EA)                 # and by room the high byte of its tiles' address and their bank (20:45EA)
PALETTES, PALETTE_SETS = 0x03EF, 0x11F6      # bank $21: DungeonPalettesA by map, TilemapPaletteTable
COLOR_PALETTES = 0x67D0                      # and the Color Dungeon's


def crossedMaps(doors):
    """{room: its map} of the dungeons whose doorways lead elsewhere. A room of our own has the tiles and colors of the one it is a copy of"""
    import ownrooms
    from doorrando import DOORWAYS
    from patches.crossed import SHADOWS
    maps = {room: dungeon - 1 & 0xFF for dungeon in doors.crossed for doorway in DOORWAYS[dungeon] for room in doorway[:2]}
    ours = {ownrooms.numberOf(name): ownrooms.lookOf(name) - 1 for name in ownrooms.names}
    return {**maps, **{shadow: maps[room] for room, shadow in SHADOWS.items() if room in maps}, **ours}


def crossedJoints(doors):
    """[(room, the room its doorway leads to)], both ways, of the doorways that lead elsewhere"""
    from doorrando import DOORWAYS
    from patches.crossed import SHADOWS
    joints = []
    for dungeon in doors.links:
        for a, b, *_ in DOORWAYS[dungeon]:
            joints += [(room, doors.across(dungeon, room, other)[0]) for room, other in ((a, b), (b, a))
                       if doors.moves(dungeon, room, other) and not doors.walled(dungeon, room, other)]
    # (Eagle's Tower: other rooms there, once its top fell)
    joints += [tuple(SHADOWS.get(room, room) for room in joint) for joint in joints if not set(SHADOWS).isdisjoint(joint)]
    return list(dict.fromkeys(joints))


def roomPalettes(rom, map_nr, room):
    """The 8 background and the last 2 object palettes a room has"""
    from patches import crossed
    bank = rom.banks[0x21]
    word = lambda addr: bank[addr] | bank[addr + 1] << 8
    addr = COLOR_PALETTES if map_nr == crossed.COLOR else word(PALETTES + map_nr * 2)
    own = lambda sets: word(PALETTE_SETS + sets[room] * 2) if room in sets else addr
    at = lambda addr, first, last: [bytes(bank[addr - 0x4000 + n * 8:addr - 0x4000 + n * 8 + 8]) for n in range(first, last)]
    background, sprites = at(own(crossed.BG_SETS), 0, 8), at(own(crossed.SPRITE_SETS), 8, 10)
    if map_nr == crossed.COLOR:
        crossed.colorRoom(rom, room, background, sprites)
    return background, sprites


def usedPalettes(rom, map_nr, room):
    """How many tiles of the room use each background palette, with doors and chests closed or open"""
    from patches import freecamera
    objects = freecamera.indoorObjects(rom, room, True)
    under = freecamera.indoorObjects(rom, room, True, freecamera.INDOOR_STATUS_APPEAR)
    looks = [freecamera.indoorTiles(rom, map_nr, freecamera.indoorStatusObjects(objects, under, status, True), freecamera.isDrawn(rom, room))[1] for status in (0x00, 0xFF)]
    return [max(sum(attribute & 7 == n for attribute in look) for look in looks) for n in range(8)]


def _colors(palette):
    return [palette[n] | palette[n + 1] << 8 for n in range(0, 8, 2)]


_distances = {}


def _distance(a, b):
    """How far two colours are from each other"""
    if (a, b) not in _distances:
        _distances[a, b] = sum(((a >> shift & 31) - (b >> shift & 31)) ** 2 for shift in (0, 5, 10))
    return _distances[a, b]


STAYS = 4  # a wrong colour in the room Link comes into is as bad as one this many times as far in the one he leaves


def mixPalettes(old, old_used, old_shown, new, new_used, new_shown):
    """Shares the 8 palettes between two rooms: ([where each old palette goes], the 8 palettes).
    The new room keeps its places. Old palettes go where they fit best: colors the new room does not show are free,
    and rarely used ones can give way. used: tiles per palette. shown: which of its colors they show (slidecolors.py)"""
    old, new = [_colors(palette) for palette in old], [_colors(palette) for palette in new]
    shown = [15 if n in HUD_PALETTES else new_shown[n] if new_used[n] else 0 for n in range(8)]
    left = [n for n in range(8) if old_used[n]]

    def place(at, there):
        """What it costs to have these palettes of the old room there, and the palette for that"""
        cost, palette = 0, []
        for n, color in enumerate(new[at]):
            wants = [(old_used[one], old[one][n]) for one in there if old_shown[one] >> n & 1]
            best = [(0, color)]
            if wants:
                stays = shown[at] >> n & 1
                can = [color] if stays and at in HUD_PALETTES else dict.fromkeys([color, *(other for _, other in wants)])
                best = [(sum(count * _distance(one, other) for count, other in wants) + (STAYS * new_used[at] * _distance(one, color) if stays else 0), one) for one in can]
            cheap = min(best, key=lambda entry: entry[0])
            cost += cheap[0]
            palette.append(cheap[1])
        return cost, palette

    best = None
    for order in (sorted(left, key=lambda n: -old_used[n]), left):
        there, cost = [[] for _ in range(8)], [0] * 8
        for one in order:
            _, _, at = min((place(at, there[at] + [one])[0] - cost[at], at != one, at) for at in range(8))
            there[at].append(one)
            cost[at] = place(at, there[at])[0]
        moved = True
        while moved and any(cost):
            moved = False
            for one in left:
                at = next(at for at in range(8) if one in there[at])
                if not cost[at]:
                    continue
                without = [other for other in there[at] if other != one]
                rest = place(at, without)[0]
                # to another place, alone or for one that is there
                for to in range(8):
                    if to == at:
                        continue
                    for back in [None, *there[to]]:
                        here = without if back is None else without + [back]
                        stay = [other for other in there[to] if other != back] + [one]
                        costs = rest if back is None else place(at, here)[0], place(to, stay)[0]
                        if sum(costs) < cost[at] + cost[to]:
                            there[at], there[to], (cost[at], cost[to]) = here, stay, costs
                            moved = True
                            break
                    if moved:
                        break
                if moved:
                    break
        if best is None or sum(cost) < best[0]:
            best = sum(cost), there
        if not best[0]:
            break
    there = best[1]
    where = [next((at for at in range(8) if n in there[at]), n) for n in range(8)]
    return where, [b"".join(color.to_bytes(2, "little") for color in place(at, there[at])[1]) for at in range(8)]


SOURCE = """
BANK_SELF := $%(bank)02X
DMA       := $%(dma)04X
CLASSES   := $%(classes)04X      ; by tile: 1 the room's ($00-$0F), 2 animated ($6C-$6F), 4 the dungeon's ($10-$3F, $F0-$FF)
JOINTS    := $%(joints)04X       ; by the old map (+ 1): the address of its joints: new map, old room, new room, where the 8 palettes go, the 8 now
                            ; (numbers in COLORS), which are borrowed, the new room's palettes (number in OWN). Map $FE ends the list
OWN       := $%(own)04X
COLORS    := $%(colors)04X
OLD_MAP   := $CE30          ; (WRAM the game wipes at every door: $CE2E-$CE3F are ours) what the room change started from
OLD_ROOM  := $CE31
OLD_ANIM  := $CE32          ; its animated tiles group
MIX       := $CE33          ; not 0: palettes are borrowed: the joint's data is at
MIX_AT    := $CE34          ; (2 bytes)
CHANGES   := $CE36          ; bits 0-2 as in CLASSES, 3 the palettes
BLANKED   := $CE2E          ; not 0: the last VBlank had its step of the music (Music)
LINE      := $CE2F          ; and the line it was at then
WHERE     := $CE38          ; 8 bytes: where the old room's palettes go
TILES     := $CC00          ; the old room's tiles (320 bytes; only used within a call, as by others)
IDS       := $CD40          ; a row of the map: its tiles,
ATTRS     := $CD60          ; its attributes
ROWS      := $D400          ; WRAM bank 3 (the game only has colours there): the attributes of the map's rows

    jp   SlideTiles         ; +0
    jp   SlideColors        ; +3
    jp   SlideEnd           ; +6
    jp   MixColors          ; +9: 21:5355 took the map's colours: the borrowed ones again

; hl: the joint of this room change (z: none)
FindJoint:
%(old_index)s    ld   a, [OLD_MAP]
    inc  a
    cp   $09
    jr   nc, .none
.index:
    add  a, a
    ld   l, a
    ld   h, HIGH(JOINTS)
    ld   a, [hl+]
    ld   h, [hl]
    ld   l, a
    ldh  a, [$FFF7]         ; hMapId
    ld   b, a
    ldh  a, [$FFF6]         ; hMapRoom
    ld   c, a
    ld   a, [OLD_ROOM]
    ld   d, a
%(own_joint)s.next:
    ld   a, [hl+]
    cp   $FE
    ret  z
    cp   b
    jr   nz, .no
    ld   a, [hl+]
    cp   d
    jr   nz, .no2
    ld   a, [hl+]
    cp   c
    jr   nz, .no3
    ld   a, h               ; nz
    and  a
    ret
.no:
    inc  hl
.no2:
    inc  hl
.no3:
    ld   a, l
    add  a, 18
    ld   l, a
    jr   nc, .next
    inc  h
    jr   .next
.none:
    xor  a
    ret

; The new room is loaded: its own colours come with the slide, not now
SlideColors:
    xor  a
    ld   [MIX], a
    ld   a, [$DBA5]         ; wIsIndoor
    and  a
    ret  z
    call FindJoint
    ret  z
    xor  a
    ld   [$DDD2], a         ; wPaletteToLoadForTileMap
    ret

; a: animated group, d: map, e: room -> a: high byte of its tiles in bank $2C (0: none), or ANIM_COLOR (bank $35)
ANIM_COLOR := $64
AnimatedTiles:
    ld   b, a
    inc  d                  ; two rooms of the Color Dungeon have others (20:47CB)
    jr   nz, .game
    ld   a, e
    cp   $0F
    jr   z, .color
    cp   $13
    jr   nz, .game
.color:
    ld   a, ANIM_COLOR
    ret
.game:
    ld   a, b
    cp   $11
    jr   nc, .none
    ld   hl, .pages
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ld   a, [hl]
    ret
.none:
    xor  a
    ret
.pages:
    db   0, 0, $6B, $6C, $6D, $6E, $6F, $6D, $70, $71, $72, $6A, $73, $75, $76, $74, $77

NewAnimation:
    ldh  a, [$FFF7]
    ld   d, a
    ldh  a, [$FFF6]
    ld   e, a
    ldh  a, [$FFA4]         ; hAnimatedTilesGroup
    jr   AnimatedTiles

SlideTiles:
    xor  a
    ld   [MIX], a
    ld   a, [$DBA5]         ; wIsIndoor
    and  a
    ret  z
    ldh  a, [$FFF7]
%(maps)s
    ret  nz
    ; what changes
    ld   c, $00
    ldh  a, [$FF90]         ; hNeedsUpdatingBGTiles: the room's tiles
    dec  a
    jr   z, .otherTiles
    ld   a, [OLD_MAP]       ; from the Color Dungeon: its numbers of them (hWorldTileset) are others
    inc  a
    jr   nz, .sameTiles
    ldh  a, [$FF94]
    inc  a                  ; ($FF: the room has none)
    jr   z, .sameTiles
.otherTiles:
    set  0, c
.sameTiles:
    push bc
    call NewAnimation
    ld   c, a
    ld   a, [OLD_MAP]
    ld   d, a
    ld   a, [OLD_ROOM]
    ld   e, a
    ld   a, [OLD_ANIM]
    call AnimatedTiles
    ld   b, a
    ld   a, c
    cp   b
    pop  bc
    jr   z, .sameAnimation
    and  a
    jr   z, .sameAnimation
    set  1, c
.sameAnimation:
    ld   a, [OLD_MAP]
    ld   b, a
    ldh  a, [$FFF7]
    cp   b
    jr   z, .sameMap
    set  2, c
.sameMap:
    push bc
    call FindJoint
    pop  bc
    jr   z, .samePalettes
    set  3, c
    ld   a, l
    ld   [MIX_AT], a
    ld   a, h
    ld   [MIX_AT + 1], a
    ld   de, WHERE
    ld   b, 8
.where:
    ld   a, [hl+]
    ld   [de], a
    inc  de
    dec  b
    jr   nz, .where
.samePalettes:
    ld   a, c
    ld   [CHANGES], a
    and  a
    ret  z
    ldh  a, [$FF44]         ; (still in the VBlank this frame began with: that one had its step)
    ld   hl, LINE
    ld   [hl], a
    cp   $90
    sbc  a
    inc  a
    dec  hl
    ld   [hl], a
    call RoomsOff
    call OldTiles
    call OldCells
    ld   a, [CHANGES]
    bit  3, a
    call nz, Colors
    call NewTiles
    jp   Music

; The LoZR core must stop drawing the free camera's rooms from its own copies
RoomsOff:
    ld   a, [$DD46]         ; the free camera is on
    and  a
    ret  z
    ld   a, [$DDA9]         ; HELPERS
    and  a
    ret  z
    xor  a
    ld   [$DDB0], a         ; PARAMS
    ld   a, $08
    ldh  [$FF7F], a
    ret

; Call this often: it plays the music's step for every VBlank that passes meanwhile
Music:
    push hl
    ld   hl, BLANKED
    ldh  a, [$FF44]         ; rLY
    cp   $90
    jr   nc, .blank
    push af
    inc  hl
    cp   [hl]               ; LINE: less than last time: a new picture, the VBlank before it can have been missed
    dec  hl
    call c, .step
    pop  af
    ld   [hl], $00
    inc  hl
    ld   [hl], a
    pop  hl
    ret
.blank:
    ldh  a, [$FF41]         ; rSTAT: no VBlank yet, the LoZR core holds the picture there until the frame is done (patches/freecamera.py
    and  $03                ; asks for it): none is missed
    call nz, .blanked
    pop  hl
    ret
.blanked:
    call .step
    ld   [hl], $01
    ret
.step:
    ld   a, [hl]
    and  a
    ret  nz
    push bc
    push de
    push hl
    ld   hl, $08A4          ; PlayAudioStep
    ld   a, BANK_SELF
    call CallBank
    pop  hl
    pop  de
    pop  bc
    ret

; Copies e * 16 bytes from hl in bank b to VRAM de (the VRAM bank is set)
Copy:
    ld   a, h
    ldh  [$FF51], a
    ld   a, l
    ldh  [$FF52], a
    ld   a, d
    ldh  [$FF53], a
    ld   a, c
    ldh  [$FF54], a
    push bc
    ld   c, $41             ; rSTAT
    call DMA
    pop  bc
    ret

; Interrupts off, for two lines or so: not as the status bar starts (the layered hearts' interrupt)
Quiet:
    ei
    nop
    di
    ldh  a, [$FF44]         ; rLY
    sub  122
    cp   7
    jr   c, Quiet
    ret

; Read b * 4 bytes from VRAM hl to de. 4 at a time always fits into a line
Read:
    ld   c, $41             ; rSTAT
.next:
    ei
    nop
    di
    ldh  a, [$FF44]         ; (not as the status bar starts: the layered hearts' interrupt)
    sub  124
    cp   5
    jr   c, .next
.wait:
    ldh  a, [c]
    bit  1, a
    jr   nz, .wait
    ld   a, [hl+]
    ld   [de], a
    inc  de
    ld   a, [hl+]
    ld   [de], a
    inc  de
    ld   a, [hl+]
    ld   [de], a
    inc  de
    ld   a, [hl+]
    ld   [de], a
    inc  de
    dec  b
    jr   nz, .next
    ei
    ret

; The old room's tiles that change, as they are now, to VRAM bank 1
OldTiles:
    ld   a, [CHANGES]
    ld   hl, $9000
    ld   de, TILES
    ld   b, 64
    bit  0, a
    call nz, Read
    ld   a, [CHANGES]
    ld   hl, $96C0
    ld   de, TILES + $100
    ld   b, 16
    bit  1, a
    call nz, Read
    call Music
    ld   a, $01
    ldh  [$FF4F], a         ; rVBK
    ld   a, [CHANGES]
    bit  0, a
    jr   z, .animated
    ld   hl, TILES
    ld   d, $90
    ld   bc, BANK_SELF * $100
    ld   e, 16
    call Copy
.animated:
    ld   a, [CHANGES]
    bit  1, a
    jr   z, .map
    ld   hl, TILES + $100
    ld   d, $96
    ld   bc, BANK_SELF * $100 + $C0
    ld   e, 4
    call Copy
.map:
    ld   a, [CHANGES]
    bit  2, a
    jr   z, .done
    ld   a, [OLD_MAP]
    ld   c, $94             ; (its items to tiles $40-$4F there: $F4-$F6 can be the wallet's digits)
    call MapTiles
.done:
    xor  a
    ldh  [$FF4F], a
    ret

; The floor, the walls and the items (to the page c of VRAM) of map a
MapTiles:
    push bc
    inc  a                  ; (0: the Color Dungeon)
    ld   e, a
    ld   d, $00
    ld   hl, .floors
    add  hl, de
    ld   h, [hl]
    ld   l, d
    ld   bc, $2D00
    and  a
    jr   nz, .floor
    ld   b, $35
.floor:
#IF ROOM_PIECES
    call Beams
#ENDIF
    push de
    ld   d, $91
    ld   e, 16
    call Copy
    call Music
    pop  de
    ld   hl, .walls
    add  hl, de
    ld   h, [hl]
    ld   l, d
    push de
    ld   d, $92
    ld   bc, $2D00
    ld   e, 32
    call Copy
    call Music
    pop  de
    ld   hl, .items
    add  hl, de
    ld   h, [hl]
    ld   l, d
    ld   a, e
    pop  bc
    ld   d, c
    ld   bc, $3200
    and  a
    jr   nz, .item
    ld   b, $35
.item:
    ld   e, 16
    call Copy
    jp   Music
.floors:
    db   %(floors)s
.walls:
    db   %(walls)s
.items:
    db   %(items)s

#IF ROOM_PIECES
; The light on this floor (patches/roompieces.py). e: its map + 1
Beams:
    ldh  a, [$FF4F]         ; (the old room's: it stays)
    rra
    ret  c
    ldh  a, [$FF7A]         ; (the LoZR core has no need of it)
    cp   $01
    ret  z
    ld   a, e
    dec  a
    cp   $08
    ret  nc
    push bc
    push de
    push hl
    ld   bc, $%(beams_size)04X
    ld   hl, $%(beams)04X
    inc  a
    jr   .map2
.map:
    add  hl, bc
.map2:
    dec  a
    jr   nz, .map
    ld   a, $01
    ldh  [$FF4F], a
    ld   d, $%(beams_to)02X
    ld   bc, $%(beams_bank)02X00
    ld   e, 12
    call Copy
    call Music
    xor  a
    ldh  [$FF4F], a
    pop  hl
    pop  de
    pop  bc
    ret
#ENDIF

; Point the old room's cells to VRAM bank 1 and to their new palettes. If palettes change, the attributes wait
; in ROWS for the VBlank (Colors). FirstRow, RowCount: the visible rows
FirstRow:
    ldh  a, [$FF42]         ; rSCY
    swap a
    rlca
    and  $1F
    ret
RowCount:
    ld   a, [$DD46]         ; the free camera, looking a bit up or down: the view gets level as it slides, so all rows
    and  a
    jr   z, .screen
    ld   a, [$DD41]         ; CAM_Y
    and  a
    ld   a, 32
    ret  nz
.screen:
    ldh  a, [$FF42]
    and  $07
    ld   a, 16
    ret  z
    inc  a
    ret

OldCells:
    call RowCount
    ld   b, a
    call FirstRow
.row:
    push bc
    push af
    ld   l, a               ; its place in the map
    ld   h, $00
    add  hl, hl
    add  hl, hl
    add  hl, hl
    add  hl, hl
    add  hl, hl
    ld   a, h
    add  a, $98
    ld   h, a
    push hl
    ld   de, IDS
    ld   b, 8
    call Read
    ; a tile of it that changes?
    ld   a, [CHANGES]
    and  $07
    ld   c, a
    ld   hl, IDS
    ld   d, HIGH(CLASSES)
    ld   b, 32
.scan:
    ld   a, [hl+]
    ld   e, a
    ld   a, [de]
    and  c
    jr   nz, .changes
    dec  b
    jr   nz, .scan
    ld   a, [CHANGES]
    bit  3, a
    jr   nz, .changes
    pop  hl
    jp   .next
.changes:
    pop  hl
    push hl
    ld   a, $01
    ldh  [$FF4F], a
    ld   de, ATTRS
    ld   b, 8
    call Read
    xor  a
    ldh  [$FF4F], a
    ld   a, [CHANGES]
    and  $07
    ld   c, a
    ld   hl, IDS
    ld   d, HIGH(CLASSES)
    ld   b, 32
.cell:
    ld   a, [hl]
    ld   e, a
    ld   a, [de]
    and  c
    jr   z, .same
    set  5, l               ; (ATTRS)
    set  3, [hl]
    ld   a, e
    cp   $F0
    jr   c, .same
    pop  de                 ; an item: another tile there, now
    push de
    call Item
    ld   d, HIGH(CLASSES)
.same:
    res  5, l
    inc  l
    dec  b
    jr   nz, .cell
    ld   a, [CHANGES]
    bit  3, a
    jr   nz, .palettes
    pop  hl
    ld   d, h
    ld   c, l
    ld   hl, ATTRS
    ld   b, BANK_SELF
    ld   e, 2
    ld   a, $01
    ldh  [$FF4F], a
    call Copy
    xor  a
    ldh  [$FF4F], a
    jr   .next
.palettes:
    ld   hl, ATTRS
    ld   d, HIGH(WHERE)
    ld   b, 32
.palette:
    ld   a, [hl]
    and  $F8
    ld   c, a
    ld   a, [hl]
    and  $07
    or   LOW(WHERE)
    ld   e, a
    ld   a, [de]
    or   c
    ld   [hl+], a
    dec  b
    jr   nz, .palette
    pop  hl
    ld   a, h
    add  a, HIGH(ROWS) - $98
    ld   h, a
    ld   de, ATTRS
    ld   b, 32
    call Quiet
    ld   a, $03             ; (the stack is in WRAM bank 1)
    ldh  [$FF70], a         ; rSVBK
.keep:
    ld   a, [de]
    ld   [hl+], a
    inc  e
    dec  b
    jr   nz, .keep
    xor  a
    ldh  [$FF70], a
    ei
.next:
    call Music
    pop  af
    inc  a
    and  $1F
    pop  bc
    dec  b
    jp   nz, .row
    ret

; Draw an item's cell: tile (a) and attribute (hl in ATTRS) at once. de: its row. Keeps bc, hl
Item:
    push bc
    push hl
    sub  $B0
    ld   b, a
    ld   c, [hl]
    ld   a, l
    and  $1F
    add  a, e
    ld   l, a
    ld   h, d
    di
.wait:
    ldh  a, [$FF41]
    bit  1, a
    jr   nz, .wait
    ld   [hl], b
    ld   a, $01
    ldh  [$FF4F], a
    ld   [hl], c
    xor  a
    ldh  [$FF4F], a
    ei
    pop  hl
    pop  bc
    ret

; The palettes for both rooms, and the old room's attributes that go with them: in one VBlank
Colors:
    ld   a, $01
    ld   [MIX], a
    ; WRAM bank 2 is the game's clean copy: it gets the new room's palettes, and both copies the last two sprite palettes.
    ; (21:5355 takes a dark room's from the map's)
    call NewColors
    ld   de, $DC10          ; wBGPal1
    ld   bc, $0802
    call CopyColors
    ld   de, $DC80          ; wObjPal7
    push hl
    ld   bc, $0202
    call CopyColors
    pop  hl
    ld   e, $80
    ld   bc, $0201
    call CopyColors
    call MixColors
    call Dark
    call nz, FadeAgain
.wait:                      ; the lines before the next VBlank, after the status bar started
    ldh  a, [$FF44]         ; rLY
    sub  130
    cp   8
    jr   c, .soon
    cp   144 - 130
    jr   nz, .music
    ldh  a, [$FF41]         ; (or the LoZR core holds the picture: Music)
    and  $03
    jr   z, .soon
.music:
    call Music
    jr   .wait
.soon:
    di                      ; from here on nothing in between
    ld   hl, $4026          ; the end of CopyPalettesToVRAM: the layered hearts' interrupt puts these colours back after the bar
    ld   a, $21             ; (patches/hearts.py), once it comes
    call CallBank
.line:
    ldh  a, [$FF44]
    cp   $90
    jr   nz, .line
    call FirstRow
    ld   d, a
    call RowCount
    ld   e, a               ; e rows from d on: to the end of the map, and the rest from its top
    ld   a, 32
    sub  d
    cp   e
    jr   nc, .one
    ld   c, a
    ld   a, e
    sub  c
    ld   b, a
    push bc
    ld   e, c
    call .rows
    pop  bc
    ld   e, b
    ld   d, $00
.one:
    call .rows
    ld   a, $80
    ldh  [$FF68], a         ; rBCPS
    ld   hl, $DC10          ; wBGPal1
    ld   bc, $2069
.color:
    ld   a, [hl+]
    ldh  [c], a
    ld   a, [hl+]
    ldh  [c], a
    dec  b
    jr   nz, .color
    ei
    ld   a, $02             ; the sprites' with the next frame (they hardly differ)
    ld   [$DDD1], a         ; wPaletteDataFlags
    jp   Music
.rows:                      ; e rows from row d on
    ld   a, d
    swap a
    rlca
    ld   c, a
    and  $03
    ld   b, a
    add  a, HIGH(ROWS)
    ldh  [$FF51], a
    ld   a, c
    and  $E0
    ldh  [$FF52], a
    ldh  [$FF54], a
    ld   a, b
    add  a, $98
    ldh  [$FF53], a
    ld   a, e
    add  a, a
    dec  a
    ld   e, a
    ld   a, $01
    ldh  [$FF4F], a
    ld   a, $03
    ldh  [$FF70], a
    ld   a, e
    ldh  [$FF55], a
    xor  a
    ldh  [$FF70], a
    ldh  [$FF4F], a
    ret

; hl: the new room's own palettes: 10 numbers
NewColors:
    ld   hl, MIX_AT
    ld   a, [hl+]
    ld   h, [hl]
    ld   l, a
    ld   de, 8 + 8 + 1
    add  hl, de
    ld   a, [hl]
    ld   e, a               ; * 10
    add  a, a
    add  a, a
    add  a, e
    ld   l, a
    ld   h, $00
    add  hl, hl
    ld   de, OWN
    add  hl, de
    ret

; hl: a palette's number -> hl: the palette
PaletteAt:
    ld   l, [hl]
    ld   h, $00
    add  hl, hl
    add  hl, hl
    add  hl, hl
    ld   a, h
    add  a, HIGH(COLORS)
    ld   h, a
    ret

; The game's background colours: those for both rooms (they are after the joint's 8 bytes of WHERE)
MixColors:
    ld   hl, MIX_AT
    ld   a, [hl+]
    ld   h, [hl]
    ld   l, a
    ld   de, 8
    add  hl, de
    ld   de, $DC10          ; wBGPal1
    ld   bc, $0801
; b palettes (hl: their numbers) to de in WRAM bank c
CopyColors:
    push hl
    push bc
    call PaletteAt
    call Quiet
    ld   a, c
    ldh  [$FF70], a         ; rSVBK
    ld   b, 8
.byte:
    ld   a, [hl+]
    ld   [de], a
    inc  e
    dec  b
    jr   nz, .byte
    xor  a
    ldh  [$FF70], a
    ei
    pop  bc
    pop  hl
    inc  hl
    dec  b
    jr   nz, CopyColors
    ret

; nz: the colours are darker now (a room with torches)
Dark:
    ld   a, [$C3CC]         ; wBGPaletteEffectAddress
    and  $0E
    ret

; The game's fade as far as it is, from the map's colours (and ours: FADE_SOURCE)
FadeAgain:
    ld   hl, $5355
    ld   a, $21
; hl in bank a
CallBank:
    ld   b, a
    ld   a, [$DBAF]         ; wCurrentBank
    push af
    call .far
    pop  af
    ld   [$DBAF], a
    ret
.far:
    ld   a, BANK_SELF
    push af
    ld   a, b
    jp   $3FF5

; The new room's tiles, where the game has them
NewTiles:
    ld   a, [CHANGES]
    bit  0, a
    jr   z, .animated
    ld   bc, $2D00
    ldh  a, [$FFF7]
    inc  a
    jr   z, .color
    ldh  a, [$FF94]         ; hWorldTileset (as 00:05EE)
    add  a, $50
    ld   h, a
#IF ROOM_RULES
    cp   $7E                ; (patches/roomrules.py PICTURES)
    jr   c, .copy
    ld   b, $%(rules_bank)02X
#ENDIF
    jr   .copy
.color:
    ldh  a, [$FFF6]         ; (as 20:4616)
    add  a, a
    ld   hl, .rooms
    add  a, l
    ld   l, a
    jr   nc, .room
    inc  h
.room:
    ld   a, [hl+]
    ld   b, [hl]
    ld   h, a
.copy:
    ld   l, $00
    ld   d, $90
    ld   e, 16
    call Copy
    ldh  a, [$FFA4]         ; the second dungeon group moves some of these too (00:1CA9)
    cp   $07
    jr   nz, .loaded
    ld   hl, $DCC0          ; wAnimatedScrollingTilesStorage
    ld   d, $90
    ld   bc, BANK_SELF * $100 + $C0
    ld   e, 4
    call Copy
.loaded:
    xor  a
    ldh  [$FF90], a         ; hNeedsUpdatingBGTiles
    ldh  [$FF92], a         ; hBGTilesLoadingStage
.animated:
    call Music
    ld   a, [CHANGES]
    bit  1, a
    jr   z, .map
    call NewAnimation
    ld   h, a
    ld   bc, $2CC0
    cp   ANIM_COLOR
    jr   nz, .game
    ld   b, $35
.game:
    ld   l, $00
    ld   d, $96
    ld   e, 4
    call Copy
    xor  a
    ldh  [$FFA7], a         ; hAnimatedTilesDataOffset
.map:
    ld   a, [CHANGES]
    bit  2, a
    ret  z
    ldh  a, [$FFF7]
    ld   c, $8F
    jp   MapTiles
.rooms:                     ; the Color Dungeon's
    db   %(color_rooms)s

; The slide is over: the borrowed palettes are the new room's again
SlideEnd:
    xor  a
    ld   [MIX], a
    call Dark
    jp   nz, FadeAgain
    ld   hl, MIX_AT
    ld   a, [hl+]
    ld   h, [hl]
    ld   l, a
    ld   de, 8 + 8
    add  hl, de
    ld   c, [hl]            ; (only those: a chest can have coloured one: patches/chestcolors.py)
    call NewColors
    ld   de, $DC10          ; wBGPal1
.palette:
    bit  0, c
    jr   nz, .borrowed
    ld   a, e
    add  a, 8
    ld   e, a
    jr   .next
.borrowed:
    push hl
    call PaletteAt
    ld   b, 8
.byte:
    ld   a, [hl+]
    ld   [de], a
    inc  e
    dec  b
    jr   nz, .byte
    pop  hl
.next:
    inc  hl
    srl  c
    ld   a, e
    cp   $50
    jr   nz, .palette
    ld   hl, $DDD1          ; wPaletteDataFlags
    set  0, [hl]
    ret
"""

# Bank 0: e blocks of 16 bytes from bank b, each in a moment VRAM is free (c: rSTAT)
DMA_SOURCE = """
next:
    ei
    nop
    di
    ldh  a, [$FF44]         ; (not as the status bar starts: the layered hearts' interrupt)
    sub  124
    cp   5
    jr   c, next
    ld   a, b
    ld   [$2100], a
wait:
    ldh  a, [c]
    bit  1, a
    jr   nz, wait
    xor  a
    ldh  [$FF55], a
    ld   a, $%02X
    ld   [$2100], a
    dec  e
    jr   nz, next
    ei
    ret
"""

# With rooms of our own (patches/ownrooms.py): FindJoint takes their own numbers
OWN_JOINTS = {"old_index": """    ldh  a, [$%04X]         ; ownrooms.py OLD_MAP: the room Link left is one of ours
    and  a
    jr   z, .game
    sub  $%02X
    jr   .index
.game:
""" % (ownrooms.HRAM + 2, ownrooms.OWN_MAPS - 9), "own_joint": """    ldh  a, [$%04X]
    and  a
    jr   z, .fromGame
    ldh  a, [$%04X]
    ld   d, a
.fromGame:
    ldh  a, [$%04X]         ; hOwnMap: and so is this one
    and  a
    jr   z, .next
    ld   b, a
    ldh  a, [$%04X]
    ld   c, a
""" % (ownrooms.HRAM + 2, ownrooms.HRAM + 3, ownrooms.HRAM, ownrooms.HRAM + 1)}

STUBS = """
    ld   hl, $CE30          ; OLD_MAP, OLD_ROOM, OLD_ANIM (RoomTransitionPrepareHandler)
    ldh  a, [$FFF7]
    ld   [hl+], a
    ldh  a, [$FFF6]
    ld   [hl+], a
    ldh  a, [$FFA4]
    ld   [hl], a
    call $79FA
    ld   hl, $%(code)04X + 3
    jr   far
tiles:
    call $7B3E              ; RoomTransitionLoadTiles
    ld   a, [$DD46]         ; the free camera calls it itself
    and  a
    ret  nz
    ld   hl, $%(code)04X
    jr   far
end:
    ld   a, $FF             ; (what was at 02:7989)
    ldh  [$FFA6], a
    ld   a, [$CE33]         ; MIX
    and  a
    ret  z
    ld   hl, $%(code)04X + 6
far:
    ld   a, [$DBAF]         ; wCurrentBank
    push af
    call call_it
    pop  af
    ld   [$DBAF], a
    ret
call_it:
    ld   a, $02
    push af
    ld   a, $%(bank)02X
    jp   $3FF5
"""

# Each frame of the slide, with a: hBaseScrollY (02:7921)
SOON_SOURCE = """
    ld   a, [$CE33]         ; MIX
    and  a
    jr   z, go
    ld   hl, $C12D          ; wRoomTransitionTargetScrollY
    ldh  a, [$FF97]         ; hBaseScrollY
    call soon
    jr   nc, go
    dec  hl                 ; wRoomTransitionTargetScrollX
    ldh  a, [$FF96]
    call soon
    call c, $%04X           ; SlideEnd
go:
    ldh  a, [$FF97]
    ld   hl, $C12D
    ret
soon:                       ; a: carry: it is as near as that to [hl], from any side
    sub  [hl]
    add  a, %d
    cp   %d
    ret
"""

FADE_SOURCE = """
    call $5366              ; (what was at 21:5355)
    ld   a, [$CE33]         ; MIX
    and  a
    ret  z
    ld   a, [$DBAF]
    push af
    call far
    pop  af
    ld   [$DBAF], a
    ret
far:
    ld   a, $21
    push af
    ld   hl, $%04X + 9
    ld   a, $%02X
    jp   $3FF5
"""


def _put(rom, bank, addr, code):
    start = addr - (0x4000 if bank else 0)
    assert not any(rom.banks[bank][start:start + len(code)]), "%02X:%04X in use" % (bank, addr)
    rom.banks[bank][start:start + len(code)] = code


def addSlides(rom, maps, joints):
    """maps: {room: its map}. joints: [(room, the room its doorway leads to)]"""
    pointers = lambda first, table: ", ".join("$%02X" % byte for byte in (first, *rom.banks[table[0]][table[1]:table[1] + 8]))
    color_rooms = rom.banks[COLOR_ROOMS[0]][COLOR_ROOMS[1]:COLOR_ROOMS[1] + 22 * 2]
    dungeons, ours = sorted(set(maps.values())), any(room >= ownrooms.FIRST for room in maps)
    from patches import roompieces
    sources = {"rules_bank": banks.ROOM_RULES, "beams": roompieces.SETS, "beams_size": roompieces.SET_SIZE, "beams_to": roompieces.VRAM >> 8, "beams_bank": roompieces.SETS_BANK, "dma": DMA_ADDR, "classes": CLASSES, "joints": JOINTS, "bank": BANK, "code": CODE,
               "own": OWN, "colors": COLORS, "color_rooms": ", ".join("$%02X" % byte for byte in color_rooms),
               "floors": pointers(COLOR_FLOOR, FLOORS), "walls": pointers(rom.banks[COLOR_WALLS[0]][COLOR_WALLS[1]], WALLS), "items": pointers(COLOR_ITEMS, ITEMS),
               **(OWN_JOINTS if ours else dict.fromkeys(OWN_JOINTS, "")),
               "maps": "\n    jr   z, .ours\n".join("    cp   $%02X" % n for n in dungeons) + "\n.ours:"}
    code = binascii.unhexlify(ASM(SOURCE % sources, CODE))
    assert CODE + len(code) <= CLASSES, len(code)
    _put(rom, BANK, CODE, code)
    _put(rom, BANK, CLASSES, bytes(1 if n < 0x10 else 4 if n < 0x40 or n >= 0xF0 else 2 if 0x6C <= n < 0x70 else 0 for n in range(256)))
    # The joints whose rooms have other colours
    colors, owns, lists = [], [], {map_nr: b"" for map_nr in (0xFF, *range(8), *((ownrooms.OWN_MAPS, ownrooms.OWN_MAPS + 1) if ours else ()))}

    def number(things, thing):
        if thing not in things:
            things.append(thing)
        return things.index(thing)

    def mixed(palette):
        """As number, for the palettes of two rooms: no more than there is room for, then the nearest one"""
        if palette in colors or len(colors) < 0x100:
            return number(colors, palette)
        far = lambda other: sum(_distance(*pair) for pair in zip(_colors(palette), _colors(other)))
        return min(range(len(colors)), key=lambda n: far(colors[n]))

    mapOf = lambda room: ownrooms.mapOf(room) if room >= ownrooms.FIRST else maps[room]
    seen, shown = {}, lambda room: [int(digit, 16) for digit in SHOWN.get(rom.own_rooms[room].source or 0 if room in rom.own_rooms else room, "FFFFFFFF")]
    for old, new in joints:
        if old not in maps or new not in maps:
            continue
        for room in (old, new):
            if room not in seen:
                seen[room] = (*roomPalettes(rom, maps[room], room), usedPalettes(rom, maps[room], room))
                for palette in seen[room][0] + seen[room][1]:
                    number(colors, palette)  # (the rooms' own come first)
    for old, new in joints:
        if old not in maps or new not in maps:
            continue
        (old_back, old_sprites, old_used), (new_back, new_sprites, new_used) = seen[old], seen[new]
        if maps[old] == maps[new] and old_sprites == new_sprites and old_back == new_back:
            continue
        where, mix = mixPalettes(old_back, old_used, shown(old), new_back, new_used, shown(new))
        borrowed = sum(1 << n for n in range(8) if mix[n] != new_back[n])
        lists[mapOf(old)] += bytes((mapOf(new), old & 0xFF, new & 0xFF, *where, *(mixed(palette) for palette in mix), borrowed,
                                   number(owns, bytes(number(colors, palette) for palette in new_back + new_sprites))))
    table, data, at = b"", b"", JOINTS + len(lists) * 2
    for entries in lists.values():
        table += (at + len(data)).to_bytes(2, "little")
        data += entries + b"\xFE"
    assert at + len(data) <= OWN and len(owns) * 10 <= COLORS - OWN and len(colors) <= 0x100, "too many joints"
    _put(rom, BANK, JOINTS, table + data)
    _put(rom, BANK, OWN, b"".join(owns))
    _put(rom, BANK, COLORS, b"".join(colors))
    _put(rom, 0x00, DMA_ADDR, binascii.unhexlify(ASM(DMA_SOURCE % BANK, DMA_ADDR)))
    labels = {}
    _put(rom, 0x02, STUB_ADDR, binascii.unhexlify(ASM(STUBS % sources, STUB_ADDR, labels)))
    labels = {name.lower(): addr for name, addr in labels.items()}
    word = lambda addr: addr.to_bytes(2, "little").hex()
    _put(rom, 0x02, SOON_ADDR, binascii.unhexlify(ASM(SOON_SOURCE % (labels["end"], SOON, 2 * SOON + 1), SOON_ADDR)))
    rom.patch(0x02, 0x3921, "212DC1", ASM("call $%04X" % SOON_ADDR))
    rom.patch(0x02, 0x39CF, "FA79", word(STUB_ADDR))
    rom.patch(0x02, 0x39D1, "3E7B", word(labels["tiles"]))
    rom.patch(0x02, 0x3989, "3EFFE0A6", ASM("call $%04X" % labels["end"]), fill_nop=True)
    _put(rom, 0x21, FADE_ADDR, binascii.unhexlify(ASM(FADE_SOURCE % (CODE, BANK), FADE_ADDR)))
    rom.patch(0x21, 0x1355, "CD6653", ASM("call $%04X" % FADE_ADDR))


def cameraHook(rom):
    """The code patches/freecamera.py needs where a room change slides with the camera on"""
    if len(rom.banks) <= BANK or not any(rom.banks[BANK]):
        return {"slide_call": "", "slide_code": ""}
    return {"slide_call": "    call SlideTiles\n", "slide_code": """SlideTiles:                 ; (patches/slide.py)
    ld   a, BANK_SELF
    push af
    ld   hl, $%04X
    ld   a, $%02X
    jp   $3FF5

""" % (CODE, BANK)}
