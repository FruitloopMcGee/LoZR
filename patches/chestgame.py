"""The minigame with forty chests (patches/minigames.py), as in A Link to the Past: one has the prize, the others some rupees. Each costs a little more than the ones before.

It is one room of four screens with the free camera, whatever the setting says. The game has no four free rooms in a square: these are anywhere, and the camera has a place of their own for
them (WORLD 16, patches/freecamera.py). Only Link's screen does something. A chest is a wall to the game: which ones are open is in OPENED, and their lids go straight to the video memory."""
from patches import minigameart

ROOMS = (0x22F, 0x236, 0x279, 0x2DC)            # the upper ones, the lower ones. The way out is in the third (the last one: a room of the house that was where the hall is)
PLACES = (0x42, 0x43, 0x52, 0x53)               # where the camera has them
OPENED = 0xB3FB                                 # a bit for each chest: the last of those that patches/pots.py saves with the game (POT_PEND)
CHESTS = tuple((x, y) for y in range(2, 14, 2) for x in (2, 4, 6, 8, 11, 13, 15, 17) if x not in (8, 11) or y < 6)  # by squares, of the whole room
POOL, TABLE = (8, 6), (9, 12)                   # its upper left square (it has 4x4), the table's left one of two
STEP = 10                                       # so many chests for 5 rupees, then for 10...
CONTENTS = {1: 14, 5: 12, 10: 7, 20: 5, 50: 1}  # {rupees: in so many chests}
AGAIN = 300                                     # once he has the prize
ITEMS = {1: 0x73, 5: 0x74, 10: 0x74, 20: 0x1C, 50: 0x1B, AGAIN: 0x1E}  # how the game shows them
TEXT_IDS = {"chest_hello": 0x14C}
TEXTS = {"chest_hello": ("Mweep! Water you waiting for? One of these chests has a whale of a prize! It's 5 {RUPEES} a chest, but the price rises like the tide!", None)}
SHORT = {                                       # (up to 5 lines: these are in our own bank)
    "chest_more": "Mweep. Nothing yet? There are plenty more chests in the sea!",
    "chest_poor": "Mweep! No {RUPEES}? Sounds fishy to me. Come back when you have more!",
    "chest_found": "Mweep?! Holy mackerel, you found it! Okay, now swim along!",
    "chest_stays": "Mweep! Still here? Don't be so shellfish!",
    "chest_back": "Mweep! Long time no sea! One of these chests has 300 {RUPEES} in it!",
}
SPRITE_SETS = 145                               # by how the king looks (3), then by the price (4). Then the same with the new items in the place of the price
TILES = 0x4B00                                  # the room's own 16 tiles: 4 and 5 a chest's lid, closed and open, 6 what is below, 7 on the table
COLORS = {3: ((18, 28, 18), (3, 18, 8), (1, 10, 5), (0, 0, 0)), 5: ((13, 16, 29), (5, 10, 31), (4, 5, 15), (0, 0, 0)), 6: ((31, 31, 17), (23, 0, 5), (8, 0, 4), (0, 0, 0))}  # carpet, water, chests
WALLS = 0x4C00                                  # $80 for each screen: where he can't walk (the game's own bank for rooms is full, there they are empty)
SOLID = 0x92                                    # an object that is a wall (patches/minigames.py WALLS)
# The table, 32x16: its left end and its middle, 8x8 each: 0 light, 1 wood, 2 dark wood, 3 black
TABLE_TILES = ("""
    33333333 31000000 31111111 31111111 31111111 33333333 32222222 32222222""", """
    32211111 32213331 32213331 32211111 32222222 32222222 33333333 33333333""", """
    33333333 00000000 11111111 11111111 11111111 33333333 22222222 22222222""", """
    11111122 13333122 13333122 11111122 22222222 22222222 33333333 33333333""")
DIGITS = {"0": ".11111. 11...11 11...11 11...11 11...11 .11111.", "1": "..111.. .1111.. ...11.. ...11.. ...11.. .111111", "2": ".11111. 11...11 ....11. ..111.. .11.... 1111111",
          "5": "1111111 11..... 111111. .....11 11...11 .11111."}
RUPEE = "..1.. .121. 12221 12221 12221 12221 .121. ..1.."

CONSTANTS = """
K_ON        := G_STEP + 20      ; $A5: he is in this room (the hall wipes it)
K_RIGHT     := G_STEP + 21      ; where this screen is: 0 or $A0, 0 or $80
K_BOTTOM    := G_STEP + 22
K_COUNT     := G_STEP + 23      ; how many are open
K_AT        := G_STEP + 24      ; the closed chest he is at ($FF: none)
K_STEP      := G_STEP + 25      ; something comes out of a chest: 1: rupees, 2: the prize, 3: and he has got it
K_TIME      := G_STEP + 26
K_ITEM      := G_STEP + 27      ; what it is, where (on this screen)
K_X         := G_STEP + 28
K_Y         := G_STEP + 29
K_SHIFT     := G_STEP + 30      ; what is in the chests: CONTENTS from this one on
K_LID       := G_STEP + 31      ; the next lid that goes to the video memory
K_SAY       := G_STEP + 32      ; 1: he has just got the prize, 2: and was told to go
K_TIMER     := G_STEP + 33      ; what the king does, every 4 frames
K_LOOK      := G_STEP + 34      ; 0: closed, 1: his mouth is open, 2: he dives, 3: he is not there
"""

CODE = """
Chests:
    ld   a, [$DD6E]             ; CTX_CODE (patches/freecamera.py): a screen next to Link's: nothing to do
    and  a
    ret  nz
    ldh  a, [$FFF6]             ; hMapRoom
    ld   de, $0000
    cp   %(chest_tl)d
    jr   z, .place
    ld   d, $A0
    cp   %(chest_tr)d
    jr   z, .place
    ld   e, $80
    cp   %(chest_br)d
    jr   z, .place
    ld   d, $00
.place:
    ld   a, [K_ON]
    cp   $A5
    jr   z, .in
    push de
    call ChestEnters
    pop  de
.in:
    ld   a, d
    ld   [K_RIGHT], a
    ld   a, e
    ld   [K_BOTTOM], a
    call ChestWalls
    call ChestTaken
    call ChestAt
    call ChestKing
    call ChestSet
    ld   a, [K_AT]              ; (by the chests A opens them)
    inc  a
    call z, Items
    call ChestLids
    call ChestDraws
    call $3D8A                  ; CopyEntityPositionToActivePosition
    call Runs
    ret  nz
    ld   a, [K_STEP]
    and  a
    jp   nz, ChestFloats
    ld   a, [K_SAY]
    dec  a
    jr   nz, .told
    ld   a, $02
    ld   [K_SAY], a
    ld   a, %(chest_found)d
    jp   ChestSays
.told:
    ldh  a, [$FFCC]             ; A
    and  $10
    ret  z
    ld   a, [K_AT]
    inc  a
    jp   nz, ChestOpens
    call ChestTable
    jp   ChestTalks

; The walls of this screen, if they are not there (he came in, or back from the map)
ChestWalls:
    ldh  a, [$FFF6]
    ld   de, $%(chest_walls)04X
    ld   hl, $D711 + %(chest_at_0)d    ; wRoomObjects: one of its chests
    cp   %(chest_tl)d
    jr   z, .look
    ld   e, $80
    ld   l, LOW($D711 + %(chest_at_1)d)
    cp   %(chest_tr)d
    jr   z, .look
    inc  d
    ld   l, LOW($D711 + %(chest_at_3)d)
    cp   %(chest_br)d
    jr   z, .look
    ld   e, $00
    ld   l, LOW($D711 + %(chest_at_2)d)
.look:
    ld   a, [hl]
    cp   $%(chest_solid)02X
    ret  z
    ld   h, d
    ld   l, e
    jp   Floor

; He came from the hall
ChestEnters:
    ld   a, $50                 ; PotSession (patches/bank3e.asm/pots.asm): the bits are those of this game
    rst  8
    ld   hl, K_ON
    ld   a, $A5
    ld   [hl+], a
    xor  a
    ld   e, 14
.none:
    ld   [hl+], a
    dec  e
    jr   nz, .none
    ld   [G_STEP], a
    ldh  a, [$FFBF]             ; hNextDefaultMusicTrack: that of the other minigames
    cp   $02
    jr   z, .music
    ld   a, $02
    ldh  [$FFBF], a
    ld   [$D368], a
.music:
    ld   a, [$DA00 + %(chest_main)d]
    bit  4, a
    jr   z, .first
    call ChestTakenAll
    ld   hl, $%(chest_opened)04X           ; he has the prize: all are closed again, and it is another one
    ld   b, $05
    xor  a
.close:
    ld   [hl+], a
    dec  b
    jr   nz, .close
.again:
    call $280D                  ; GetRandomByte
    and  $3F
    cp   40
    jr   nc, .again
    ld   [K_SHIFT], a
    jr   .count
.first:
    ld   a, %(chest_prize)d     ; (if he opened that one and does not have it, it is closed)
    call ChestBit
    cpl
    and  [hl]
    ld   [hl], a
.count:
    ld   hl, $%(chest_opened)04X
    ld   bc, $0500              ; b: bytes, c: bits
.byte:
    ld   a, [hl+]
.bit:
    add  a, a
    jr   nc, .clear
    inc  c
.clear:
    and  a
    jr   nz, .bit
    dec  b
    jr   nz, .byte
    ld   a, c
    ld   [K_COUNT], a
    ld   a, [$C123]             ; wActiveEntityIndex
    ld   c, a
    ld   b, $00
    ret
; a: a chest -> hl: its byte, a: its bit. Changes de
ChestBit:
    ld   e, a
    srl  a
    srl  a
    srl  a
    ld   hl, $%(chest_opened)04X
    add  a, l
    ld   l, a
    ld   a, e
    and  $07
    ld   e, a
    inc  e
    ld   a, $80
.shift:
    rlca
    dec  e
    jr   nz, .shift
    ret

; What the room gives belongs to all four of its screens
ChestTaken:
    call Status
    bit  4, [hl]
    ret  z
    ld   l, %(chest_tl)d
    ld   a, [hl]
    ld   l, %(chest_tr)d
    and  [hl]
    ld   l, %(chest_main)d
    and  [hl]
    ld   l, %(chest_br)d
    and  [hl]
    bit  4, a
    ret  nz
    ld   a, $01                 ; he has just got it
    ld   [K_SAY], a
ChestTakenAll:
    ld   h, $DA
    ld   l, %(chest_tl)d
    set  4, [hl]
    ld   l, %(chest_tr)d
    set  4, [hl]
    ld   l, %(chest_main)d
    set  4, [hl]
    ld   l, %(chest_br)d
    set  4, [hl]
    ret

; Is he at a closed chest, and looks at it?
ChestAt:
    ld   a, $FF
    ld   [K_AT], a
    ldh  a, [$FF9E]             ; hLinkDirection: up
    cp   $02
    ret  nz
    ld   a, [K_STEP]
    and  a
    ret  nz
    ldh  a, [$FF98]             ; d: the square's column
    swap a
    and  $0F
    ld   d, a
    ld   a, [K_RIGHT]
    and  a
    jr   z, .left
    ld   a, d
    add  a, 10
    ld   d, a
.left:
    ldh  a, [$FF99]             ; e: its row: the one above him
    add  a, $68
    swap a
    and  $0F
    ld   e, a
    ld   a, [K_BOTTOM]
    and  a
    jr   nz, .lower
    ld   a, e
    sub  $08
    ret  c
    ld   e, a
.lower:
    ld   hl, ChestPlaces
    push bc
    ld   bc, $2800              ; b: how many, c: which
.chest:
    ld   a, [hl+]
    cp   d
    ld   a, [hl+]
    jr   nz, .next
    cp   e
    jr   z, .here
.next:
    inc  c
    dec  b
    jr   nz, .chest
    pop  bc
    ret
.here:
    ld   a, c
    pop  bc
    push af
    call ChestBit
    and  [hl]
    pop  de
    ret  nz
    ld   a, d
    ld   [K_AT], a
    ret
ChestPlaces:
    db   %(chest_places)s

; a: a chest -> d, e: its square (x, y)
ChestPlace:
    add  a, a
    ld   hl, ChestPlaces
    add  a, l
    ld   l, a
    jr   nc, .place
    inc  h
.place:
    ld   d, [hl]
    inc  hl
    ld   e, [hl]
    ret

; a: a chest -> d: its middle, e: its upper edge, on this screen
ChestHere:
    call ChestPlace
    ld   a, d
    swap a                      ; (from $10 on it is more than a byte: it comes out right)
    and  $F0
    add  a, $08
    ld   hl, K_RIGHT
    sub  [hl]
    ld   d, a
    ld   a, e
    swap a
    ld   hl, K_BOTTOM
    sub  [hl]
    ld   e, a
    ret

; What the king does: mostly he looks. Now and then he opens his mouth, or dives and comes up again. He speaks with his mouth open
ChestKing:
    ld   a, [$C19F]             ; wDialogState
    and  a
    jr   z, .quiet
    ldh  a, [$FFE7]
    rra
    rra
    rra
    and  $01
    jr   .look
.quiet:
    ld   hl, K_TIMER
    ldh  a, [$FFE7]             ; hFrameCounter
    and  $03
    jr   nz, .same
    inc  [hl]
.same:
    ld   a, [hl]
    ld   e, $02
    cp   $C0
    jr   c, .above
    cp   $C6
    jr   c, .this
    inc  e
    cp   $D4
    jr   c, .this
    dec  e
    cp   $DA
    jr   c, .this
.above:
    ld   e, $00
    and  $3F
    cp   $36
    jr   c, .this
    inc  e
.this:
    ld   a, e
.look:
    ld   [K_LOOK], a
    ret

; The sprites' pictures. -> G_SET
ChestSet:
    call ChestPrice
    dec  a
    ld   e, a
    ld   a, [K_LOOK]
    cp   $03
    jr   nz, .there
    xor  a
.there:
    add  a, a
    add  a, a
    add  a, e
    ld   e, a
    call ChestNew
    jr   nc, .set
    ld   a, e
    add  a, 12
    ld   e, a
.set:
    ld   a, e
    add  a, %(chest_sets)d
    jp   Sprites

; -> carry: the prize is one of the new items (patches/newitems.py), whose pictures are where else the price is
ChestNew:
    ld   hl, $C3B0              ; wEntitiesSpriteVariantTable: what is on the table
    add  hl, bc
    ld   a, [hl]
    sub  $A8
    cp   $03
    ret

; -> a: what the next one costs, in 5 rupees
ChestPrice:
    ld   a, [K_COUNT]
    ld   d, $00
.ten:
    inc  d
    sub  %(chest_step)d
    jr   nc, .ten
    ld   a, d
    cp   $05
    ret  c
    ld   a, $04
    ret

; He opens the one he is at
ChestOpens:
    ld   hl, $DB91              ; wSubstractRupeeBuffer: what he paid before is still on its way
    ld   a, [hl+]
    or   [hl]
    ret  nz
    call ChestPrice
    ld   e, a                   ; e: 5 rupees each, d: as they are shown
    add  a, a
    add  a, a
    add  a, e
    ld   e, a
    ld   d, $05
    cp   5
    jr   z, .pays
    ld   d, $10
    cp   10
    jr   z, .pays
    ld   d, $15
    cp   15
    jr   z, .pays
    ld   d, $20
.pays:
    ld   a, [$DB5D]             ; wRupeeCountHigh
    and  a
    jr   nz, .has
    ld   a, [$DB5E]
    cp   d
    ld   a, %(chest_poor)d
    jp   c, ChestSays
.has:
    ld   hl, $DB92
    ld   a, e
    call Count
    ld   a, [K_AT]
    call ChestBit
    or   [hl]
    ld   [hl], a
    ld   hl, K_COUNT
    inc  [hl]
    ld   a, $04                 ; NOISE_SFX_DOOR_UNLOCKED: a chest, too
    ldh  [$FFF4], a
    push bc
    ld   a, [K_AT]              ; (now: a text comes at once if it is the prize)
    call ChestLid
    pop  bc
    ld   a, [K_AT]
    call ChestHere
    ld   a, d
    ld   [K_X], a
    ld   a, e
    add  a, $0C
    ld   [K_Y], a
    ld   a, [K_AT]              ; what is in it?
    ld   hl, K_SHIFT
    add  a, [hl]
    cp   40
    jr   c, .from
    sub  40
.from:
    add  a, a
    ld   hl, ChestContents
    add  a, l
    ld   l, a
    jr   nc, .place
    inc  h
.place:
    ld   a, [hl+]
    ld   e, [hl]
    and  a
    jr   nz, .rupees
    ld   a, [$DA00 + %(chest_main)d]
    bit  4, a
    ld   a, $01                 ; JINGLE_TREASURE_FOUND
    ldh  [$FFF2], a
    jr   nz, .big
    call RoomItem
    ld   [K_ITEM], a
    ld   a, $02
    jr   .comes
.big:
    ld   a, %(chest_again)d / 2     ; (more than a byte holds)
    call Gets
    ld   e, %(chest_big)d
    ld   a, %(chest_again)d / 2
.rupees:
    push de
    call Gets
    pop  de
    ld   a, e
    ld   [K_ITEM], a
    ld   a, $01
.comes:
    ld   [K_STEP], a
    ld   a, $28
    ld   [K_TIME], a
    ret
ChestContents:                  ; how many rupees (0: the prize), what comes out
    db   %(chest_contents)s

; It comes out
ChestFloats:
    ld   a, $02                 ; hLinkInteractiveMotionBlocked
    ldh  [$FFA1], a
    ld   hl, K_TIME
    dec  [hl]
    jr   z, .out
    ld   a, [hl]
    cp   $1B                    ; (up to right above it: farther up there is another chest)
    ret  c
    ld   hl, K_Y
    dec  [hl]
    ret
.out:
    ld   hl, K_STEP
    ld   a, [hl]
    cp   $02
    jr   z, .his
    ld   [hl], $00
    ret
.his:
    inc  [hl]                   ; (it is there until the text is over)
    ld   a, $0C
    ld   [K_TIME], a
    jp   GivesPrize

; He reads what is on the table, from below or from above
ChestTable:
    ld   a, [K_BOTTOM]
    and  a
    ret  z
    ld   a, [$DA00 + %(chest_main)d]
    bit  4, a
    ret  nz
    ldh  a, [$FF98]             ; (its middle is where the two screens meet)
    ld   hl, K_RIGHT
    add  a, [hl]
    add  a, $12 + $60
    cp   $24
    ret  nc
    ldh  a, [$FF9E]
    cp   $02
    ldh  a, [$FF99]
    jr   nz, .above
    sub  $56
    cp   $14
    ret  nc
    jr   .reads
.above:
    ld   d, a
    ldh  a, [$FF9E]
    cp   $03
    ret  nz
    ld   a, d
    sub  $30
    cp   $14
    ret  nc
.reads:
    pop  hl                     ; (that was all)
    ld   a, $4E                 ; PrizeMessage (patches/bank3e.asm/message.asm)
    rst  8
    ret

; Does he talk to the king? He is in the middle of the pool, where the four screens meet
ChestTalks:
    ldh  a, [$FF98]             ; d: how far to the side
    ld   d, a
    ld   a, [K_RIGHT]
    and  a
    jr   nz, .right
    ld   a, $A0
    sub  d
    ld   d, a
.right:
    ld   a, d
    cp   $36
    ret  nc
    ldh  a, [$FF99]             ; e: up or down
    sub  $08
    ld   e, a
    ld   a, [K_BOTTOM]
    and  a
    jr   nz, .lower
    ld   a, $80
    sub  e
    ld   e, a
.lower:
    ld   a, e
    cp   $36
    ret  nc
    ldh  a, [$FF9E]             ; he looks that way: 0: right, 1: left, 2: up, 3: down
    ld   l, a
    cp   $02
    jr   nc, .upDown
    ld   a, [K_RIGHT]
    jr   .looks
.upDown:
    ld   a, [K_BOTTOM]          ; (from below he looks up: 2)
    xor  $80
.looks:
    and  a
    ld   a, l
    jr   z, .zero
    and  $01                    ; from the right: 1. From above: 3
    ret  z
    jr   .talks
.zero:
    and  $01
    ret  nz
.talks:
    ld   a, [K_SAY]
    and  a
    ld   a, %(chest_stays)d
    jp   nz, ChestSays
    ld   hl, $DA00 + %(chest_main)d
    bit  4, [hl]
    ld   a, %(chest_back)d
    jp   nz, ChestSays
    bit  %(played)d, [hl]
    ld   a, %(chest_more)d
    jp   nz, ChestSays
    set  %(played)d, [hl]
    ld   a, %(chest_hello)d
    jp   Says

; a: which of SHORT
ChestSays:
    ld   e, a
    ld   hl, ChestTexts
.text:
    ld   a, e
    and  a
    jr   z, .copy
.skip:
    ld   a, [hl+]
    inc  a
    jr   nz, .skip
    dec  e
    jr   .text
.copy:
    ld   de, $C0A0              ; wCustomMessage
.letter:
    ld   a, [hl+]
    ld   [de], a
    inc  de
    inc  a
    jr   nz, .letter
    ld   a, $C9
    jp   $2385                  ; OpenDialogInTable0
ChestTexts:
    db   %(chest_texts)s

; The lids of the open chests go to the video memory, a few each frame: the camera's picture of the room has all of them closed
ChestLids:
    ld   a, [$C19F]
    ld   hl, $C124              ; wRoomTransitionState
    or   [hl]
    ret  nz
    push bc
    ld   b, $06
.chest:
    push bc
    ld   a, [K_LID]
    cp   40
    jr   c, .which
    xor  a
.which:
    ld   c, a
    inc  a
    ld   [K_LID], a
    ld   a, c
    call ChestBit
    and  [hl]
    ld   a, c
    call nz, ChestLid
    pop  bc
    dec  b
    jr   nz, .chest
    pop  bc
    ret
; a: a chest. Is it in the part that is drawn?
ChestLid:
    call ChestPlace
    sla  d                      ; d, e: by tiles, from this screen's upper left
    sla  e
    ld   a, [K_RIGHT]
    and  a
    jr   z, .left
    ld   a, d
    sub  20
    ld   d, a
.left:
    ld   a, [K_BOTTOM]
    and  a
    jr   z, .upper
    ld   a, e
    sub  16
    ld   e, a
.upper:
    ld   hl, $DD42              ; DRAWN_L, _R, _T, _B: from the screen to the left and above on
    ld   a, d
    add  a, 20
    call .between
    ret  nc
    ld   a, e
    add  a, 16
    call .between
    ret  nc
    ld   a, [$C12F]             ; wBGOriginLow: the screen's upper left in the map
    ld   l, a
    and  $1F
    add  a, d
    and  $1F
    ld   d, a
    ld   a, [$C12E]             ; wBGOriginHigh
    and  $03
    ld   h, a
    add  hl, hl                 ; h: the row
    add  hl, hl
    add  hl, hl
    ld   a, h
    add  a, e
    and  $1F
    ld   l, a
    ld   h, $00
    add  hl, hl
    add  hl, hl
    add  hl, hl
    add  hl, hl
    add  hl, hl
    ld   a, l
    add  a, d
    ld   l, a
    ld   a, h
    add  a, $98
    ld   h, a
    call .tile
    ld   a, l                   ; the other half: (a chest never lies over the map's edge: it is at an even column)
    xor  $01
    ld   l, a
.tile:
    di
.wait:
    ldh  a, [$FF41]             ; rSTAT
    and  $02
    jr   nz, .wait
    ld   [hl], $05
    ei
    ret
.between:                       ; a from [hl] to [hl + 1]: carry. hl + 2
    cp   [hl]
    jr   c, .out
    inc  hl
    ld   b, [hl]
    inc  hl
    inc  b
    cp   b
    ret
.out:
    and  a
    ret

; ---- The king, the prize, the price, what comes out of a chest
ChestDraws:
    call ChestItem
    call ChestRoyal
    call ChestSign
    ld   a, [K_STEP]
    and  a
    ret  z
    ld   a, [K_ITEM]
    ldh  [$FFF1], a             ; hActiveEntitySpriteVariant
    ld   a, [K_X]
    ldh  [$FFEE], a
    ld   a, [K_Y]
    and  a
    jr   nz, .high
    inc  a                      ; (a sprite at 0 is not shown)
.high:
    ldh  [$FFEC], a
    ld   hl, $C340              ; wEntitiesPhysicsFlagsTable: up to two sprites
    add  hl, bc
    ld   [hl], $82
    ldh  a, [$FFEB]             ; hActiveEntityType
    push af
    ld   a, $07                 ; ENTITY_CHEST_WITH_ITEM
    ldh  [$FFEB], a
    ld   a, $01                 ; RenderChestItem
    rst  8
    pop  af
    ldh  [$FFEB], a
    jp   ChestMe
ChestItem:
    ld   a, [$DA00 + %(chest_main)d]
    bit  4, a
    ret  nz
    ld   a, [K_RIGHT]           ; $A0 and 0
    xor  $A0
    ldh  [$FFEE], a
    ld   a, [K_BOTTOM]
    ld   e, a
    ld   a, $C5
    sub  e
    ldh  [$FFEC], a
    ld   a, $04                 ; RenderDroppedKey (patches/bank3e.asm/chest.asm)
    rst  8
ChestMe:
    ld   a, [$C123]
    ld   c, a
    ld   b, $00
    ret
ChestRoyal:
    ld   a, [K_LOOK]
    cp   $03
    ret  z
    ld   hl, .faces
    cp   $02
    jr   nz, .face
    ld   hl, .dives
.face:
    ld   a, [K_RIGHT]
    xor  $A0
    sub  $07                    ; (a sprite at 0 is not shown: he is a little to the right and down)
    ldh  [$FFEE], a
    ld   a, [K_BOTTOM]
    xor  $80
    ld   e, a
    ld   a, [K_TIMER]           ; (he goes up and down a little)
    swap a
    and  $01
    add  a, e
    add  a, $02
    ldh  [$FFEC], a
    xor  a
    ldh  [$FFF1], a
    ld   c, $08
    call $3CE6                  ; RenderActiveEntitySpritesRect
    ld   a, $08
    call $3DA0
    jp   ChestMe
.faces:                         ; y, x, tile, attributes
    db   $00, $00, $F0, $0A, $00, $08, $F2, $0A, $00, $10, $F2, $2A, $00, $18, $F0, $2A, $10, $00, $F4, $0A, $10, $08, $F6, $0A, $10, $10, $F6, $2A, $10, $18, $F4, $2A
.dives:
    db   $00, $00, $F0, $0A, $00, $08, $F2, $0A, $00, $10, $F6, $6A, $00, $18, $F4, $6A, $10, $00, $F4, $0A, $10, $08, $F6, $0A, $10, $10, $F2, $6A, $10, $18, $F0, $6A
ChestSign:
    ld   a, [K_AT]
    cp   $FF
    ret  z
    call ChestHere
    ld   a, e
    dec  a
    ldh  [$FFEC], a
    xor  a
    ldh  [$FFF1], a
    push de
    call ChestNew
    pop  de
    ld   hl, .small
    ld   c, $01
    ld   a, d
    jr   c, .here
    ld   hl, .signs
    ld   c, $03
.here:
    add  a, $04
    ldh  [$FFEE], a
    ld   a, c
    push af
    call $3CE6
    pop  af
    call $3DA0
    jp   ChestMe
.signs:
    db   $00, $F8, $F8, $08, $00, $00, $FA, $08, $00, $08, $FC, $08
.small:
    db   $00, $00, $FE, $0B
"""


def inChests(rnd):
    """What is in each of them: (rupees, what comes out). (0, 0): the prize"""
    found = [(0, 0)] + [(rupees, ITEMS[rupees]) for rupees, many in CONTENTS.items() for _ in range(many)]
    assert len(found) == len(CHESTS) == 40, len(found)
    rnd.shuffle(found)
    return found


def names(rom):
    """For patches/minigamecode.py"""
    from utils import formatText
    import random
    contents = inChests(random.Random(bytes(rom.banks[0x3E][0x3A00:0x3B00]).hex()))  # (its own for each seed: by what its rooms have)
    data = lambda numbers: ", ".join(map(str, numbers))
    return {"chest_tl": ROOMS[0] & 0xFF, "chest_tr": ROOMS[1] & 0xFF, "chest_main": ROOMS[2] & 0xFF, "chest_br": ROOMS[3] & 0xFF, "chest_opened": OPENED, "chest_walls": WALLS, "chest_solid": SOLID,
            **{"chest_at_%d" % n: next(y % 8 * 16 + x % 10 for x, y in CHESTS if (y // 8, x // 10) == (n // 2, n % 2)) for n in range(4)},
            "chest_places": data(n for place in CHESTS for n in place), "chest_contents": data(n for one in contents for n in one), "chest_prize": contents.index((0, 0)), "chest_step": STEP,
            "chest_big": ITEMS[AGAIN], "chest_again": AGAIN, "chest_sets": SPRITE_SETS, "chest_texts": data(n for text in SHORT.values() for n in _short(formatText(text))),
            **{name: n for n, name in enumerate(SHORT)}}


def _short(text):
    text = bytes(text)
    assert text[-1] == 0xFF and 0xFF not in text[:-1] and len(text) <= 0x60, len(text)
    return text


def objects():
    """The objects of each screen, [row][column]: walls, and where he can't walk"""
    rows = [[0x25] + [0x21] * 18 + [0x26]] + [[0x23] + [0x0D] * 18 + [0x24] for _ in range(14)] + [[0x27] + [0x22] * 18 + [0x28]]
    for x in (4, 7, 12, 15):
        rows[0][x] = 0xC7
    rows[15][4:6] = 0xC1, 0xC2
    for x, y in (*CHESTS, *((POOL[0] + n % 4, POOL[1] + n // 4) for n in range(16)), TABLE, (TABLE[0] + 1, TABLE[1])):
        rows[y][x] = SOLID
    return {room: [row[n % 2 * 10:n % 2 * 10 + 10] for row in rows[n // 2 * 8:n // 2 * 8 + 8]] for n, room in enumerate(ROOMS)}


def joinRooms(rom):
    """From one of them to another: the game goes by the rooms' numbers, here it is a list (patches/bank3e.asm/main.asm NextRoom)"""
    from assembler import ASM
    assert rom.banks[0x02][0x3B77:0x3B7B] == bytes([1, 0xFF, 0xF0, 0x10])
    rom.patch(0x02, 0x3A84, "21777B097E21F6FF", ASM("ld a, $4F\nrst 8\nld a, l\nld hl, $FFF6"), fill_nop=True)


def picture(room, tiles, attributes):
    """What the camera shows of a screen. tiles, attributes: as its objects look (20 a row)"""
    tiles, attributes, n = list(tiles), list(attributes), ROOMS.index(room)
    left, top = n % 2 * 20, n // 2 * 16
    def put(x, y, tile, look):
        x, y = x - left, y - top
        if 0 <= x < 20 and 0 <= y < 16:
            tiles[y * 20 + x], attributes[y * 20 + x] = tile, look
    for y in range(4, 28):
        for x in range(2, 38):
            put(x, y, 0x18 + y % 2 * 2 + x % 2, 3)
    for x, y in CHESTS:
        for k in range(4):
            put(x * 2 + k % 2, y * 2 + k // 2, 6 if k > 1 else 4, 0x26 if k % 2 else 6)
    for y in range(8):
        for x in range(8):
            edge = x in (0, 7) or y in (0, 7)
            put(POOL[0] * 2 + x, POOL[1] * 2 + y, 0x68 if edge else 0x6C, 1 if edge else 5)
    for y in range(2):
        for x, (tile, look) in enumerate(((7, 0), (9, 0), (9, 0x20), (7, 0x20))):
            put(TABLE[0] * 2 + x, TABLE[1] * 2 + y, tile + y, look)
    return bytes(tiles), bytes(attributes)


def addTiles(rom, bank, frame):
    """Their own tiles"""
    from patches import lensgame
    number, places = lensgame.CHEST_TILES
    found = frame + b"".join(bytes(rom.banks[number][at:at + 16]) for at in places) + b"".join(minigameart.small(text) for text in TABLE_TILES)
    at = TILES - 0x4000
    assert len(found) <= 0x100 and not any(bank[at:at + 0x100]), "in use"
    bank[at:at + len(found)] = found
    for n, rows in enumerate(objects().values()):  # (as patches/minigamecode.py Floor wants it)
        at = WALLS - 0x4000 + n * 0x80
        assert not any(bank[at:at + 0x80]), "in use"
        bank[at:at + 0x80] = bytes([0xFF] + [number for row in rows for number in (*row, *[0xFF] * 6)][:0x7F])


def spriteSets(rom):
    """SPRITE_SETS"""
    data = minigameart.sheet(rom, KING[0])
    found = []
    for new in (False, True):
        for half in KING[1]:
            king = _king(data[half * 16:half * 16 + 32])
            for price in (5, 10, 15, 20):
                rest = minigameart.newItems() + minigameart.sprite(minigameart.number(price)) if new else _sign(price) + bytes(32)
                found.append(king + rest)
                assert len(found[-1]) == 0x100
    return found


KING = 0x61, (2, 6, 4)  # the Zora: the left half of it with its mouth closed, open, and of the water as it dives


def _king(half):
    """A half of 8x16, four times as large, its edges smooth: four sprites, the upper two first"""
    grid = [[half[y * 2] >> 7 - x & 1 | (half[y * 2 + 1] >> 7 - x & 1) * 2 for x in range(8)] for y in range(16)]
    at = lambda x, y: grid[y][min(x, 7)] if 0 <= x and 0 <= y < 16 else 0
    large = [[0] * 16 for _ in range(32)]
    for y in range(16):
        for x in range(8):
            here, up, right, left, down = at(x, y), at(x, y - 1), at(x + 1, y), at(x - 1, y), at(x, y + 1)
            large[y * 2][x * 2] = up if left == up and left != down and up != right else here
            large[y * 2][x * 2 + 1] = right if up == right and up != left and right != down else here
            large[y * 2 + 1][x * 2] = left if down == left and down != right and left != up else here
            large[y * 2 + 1][x * 2 + 1] = down if right == down and right != up and down != left else here
    return b"".join(minigameart.sprite(" ".join("".join(map(str, row[x:x + 8])) for row in large[y:y + 16])) for y in (0, 16) for x in (0, 8))


def _sign(price):
    """24x16: a rupee and the price, three sprites"""
    grid = [["0"] * 24 for _ in range(16)]
    for y in range(3, 16):
        for x in range(24):
            grid[y][x] = "1" if y in (3, 15) or x in (0, 23) else "3"
    def put(text, left, top):
        for y, row in enumerate(text.split()):
            for x, ch in enumerate(row):
                if ch != ".":
                    grid[top + y][left + x] = ch
    put(RUPEE, 2, 5)
    for n, ch in enumerate(str(price)):
        put(DIGITS[ch], 8 + n * 7 + (4 if price < 10 else 0), 6)
    return b"".join(minigameart.sprite(" ".join("".join(row[x:x + 8]) for row in grid)) for x in (0, 8, 16))
