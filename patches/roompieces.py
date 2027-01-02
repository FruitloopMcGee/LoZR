"""The big puzzle pieces of rooms that somebody drew, in the game: light and mirrors (roomdraw.py LIGHTS, MIRRORS...). What they look like: patches/pieceart.py.

A bank of its own. patches/roomrules.py calls Load as Link comes in (before the room is drawn) and Frame in each frame, in rooms that have such a piece.
Light: every other frame Light goes from each lamp from square to square, and one square that does not look as it has to is drawn.
So the light runs through the room. A beam is an object of its own, on the floor or over a pit.
Carts: Link pushes against one, hops in and rides along the rails to the next station. If they lead nowhere he comes back. While he rides, the
cart is a picture of patches/roomrules.py's drawer (Gems).
Ice blocks slide to the next thing in their way, warp tiles take Link and blocks to the other one of their color, and the statue does what Link
does, the other way round: it walks, strikes and shoots (Ice, Warps, Twin, Fights). What moves is a picture of the same drawer (Draw).

The LoZR core takes the pictures from here (its command 20): the video memory has no space for them. Any other core: LoadArt puts them where the
trade items' sprites are (patches/bank3f.py), which look wrong then.

Their objects have numbers that mean something else in the game's rooms. So for the rooms that players drew the game reads what objects look like, their
colors, and how solid they are, in other banks (addLists)."""
import binascii

import roomdraw
from assembler import ASM, Assembler
from patches import banks, pieceart, puzzleart, roompuzzles, roomsongs
from patches import ownrooms as ownrooms_

BANK = banks.ROOM_PIECES
CODE, BALL_LISTS, TILES, KIND, PASS, ENDS, SOLIDS, BALLS = 0x4000, 0x6C00, 0x7400, 0x7800, 0x7900, 0x7A00, 0x7B00, 0x7C00  # the code, the balls' lists, each object's 4
# tiles, which kind it is, does light go on there, where rails lead, how solid it is, for each room where its balls are
FLAGS = 0x6B00                                  # for each object: where Link can walk, the thief, and what Link can be on top of (patches/roompuzzles.py)
SETS_BANK, SETS, SET_SIZE = banks.ROOM_PICTURES, 0x4100, 0x700  # all pictures for each dungeon (its floor is behind the light). Before them the code that loads them for other cores
LOOKS, STATUE_SETS, PART_SETS, WARP_LISTS, WARP_LISTS_TO = 0x7C00, 0x4100, 0x4F00, 0x6000, 0x8000  # where BALLS has nothing (only drawn rooms have any): the statue's sprites. In bank
# ROOM_STATUE: its pictures, and for each drawn room the address of its V_WARPS
STATE = 0xBFD8                                  # save memory, behind patches/roomrules.py STATE
MORE = 0xB940                                   # ... and more of it: free from $B930 to $B9FF
SWITCH, SWITCH_STUB, SWITCH_STUB_2 = 0x3905, 0x004B, 0x0166  # bank 0: SwitchToObjectsTilemapBank; free: 5 bytes between the interrupts, 9 that
# patches/core.py made space for at the start (they are run through: a jump over them)
GET_PHYSICS = 0x2A12
COLORS_STUB = 0x7200                            # bank $1A: free (from $7199 to $73FF)
DRAWN_MAP = 0xE1                                # hOwnMap: from here on rooms that players drew (ownrooms.py DRAWN_FIRST)
VRAM = 0x8000 + pieceart.FIRST_TILE * 16
SPRITES = 0x7000                                # in the bank of patches/newitems.py: the sprites' pictures inside, outside, and 3 more of these with other pictures of the raft
SOLID = {**dict.fromkeys((*roomdraw.LIGHTS, *roomdraw.MIRRORS, roomdraw.TURN_SLASH, roomdraw.TURN_BACK, roomdraw.SUN, roomdraw.SUN_LIT, roomdraw.CART), 0x01),
         **dict.fromkeys((*roomdraw.PIT_BEAMS, *roomdraw.TRACKS.values(), *roomdraw.POINTS.values()), 0x50),
         **dict.fromkeys((*roomdraw.BEAMS, roomdraw.STATION), 0x00)}

CODE_ASM = """
BANK_SELF   := $%(bank)02X
TILES       := $%(tiles)04X
KIND        := $%(kind)02X      ; (pages)
PASS        := $%(pass)02X
OBJECTS     := $D711            ; wRoomObjects: rows are 16 apart
R_SOLVED    := $BF0D            ; patches/roomrules.py
R_DICE      := $BF50
R_EYE       := $BFCE
DICE_END    := $5E
P_COUNT     := $%(state)04X     ; frames
P_SWORD     := P_COUNT + 1      ; not 0: this blow has turned something already
P_NOW       := P_COUNT + 2      ; not 0: before the room is drawn
P_LAMPS     := P_COUNT + 3      ; up to 4: the cell and which way (0-3: right, left, up, down). $FF: no more
C_ON        := P_COUNT + 12     ; a cart: 1: Link hops in, 2: he rides, 3: he hops off (patches/roomrules.py Gems reads this)
C_CELL      := C_ON + 1         ; where he gets to next, and which way (0-3)
C_WAY       := C_ON + 2
C_LEFT      := C_ON + 3         ; how many pixels that still is
C_PUSH      := C_ON + 4         ; how long he pushes against it
B_LIST      := C_ON + 5         ; this room's crystal balls (BALLS), high byte 0: none
B_NEXT      := C_ON + 7         ; one was hit: what turns next, and how many are left
B_LEFT      := C_ON + 9
B_CELL      := C_ON + 10        ; which one ($FF: none), and how long it still looks like that
B_TIME      := C_ON + 11
V_ICE       := $%(more)04X      ; an ice block slides: how many pixels it still has to the middle of V_CELL (0: none does)
V_CELL      := V_ICE + 1
V_WAY       := V_ICE + 2        ; (0-3)
V_X         := V_ICE + 3        ; where its picture is, as hLinkPositionX, Y
V_Y         := V_ICE + 4
V_PUSH      := V_ICE + 5        ; how long Link pushes against one
V_TAKEN     := V_ICE + 6        ; a bit for each color of warp tiles: this block went through already
V_WARPED    := V_ICE + 7        ; the cell of the one that Link came out of, + 1: he has to step off it first
V_TWIN      := V_ICE + 8        ; the cell of the statue's middle ($FF: there is none)
V_TWAY      := V_ICE + 9        ; which way it looks (0-3)
V_TX        := V_ICE + 10       ; where its picture is
V_TY        := V_ICE + 11
V_LX        := V_ICE + 12       ; where Link was
V_LY        := V_ICE + 13
V_AWAKE     := V_ICE + 14       ; a bit for across, one for up and down: it copies him this way (once he was in the middle of a cell, so both are in theirs)
V_STEP      := V_ICE + 15       ; how far it went (for its legs)
V_REST      := V_ICE + 16       ; (two) how long Link has not moved this way
V_HIT       := V_ICE + 18       ; a cell + 1 that the statue hit in the last frame
V_SWUNG     := V_ICE + 19       ; not 0: this blow of its sword hit something already
V_ARROW     := V_ICE + 20       ; the slot of its arrow + 1, 0: none
P_AT        := V_ICE + 21       ; (two) only within Draw
V_UNDER     := V_ICE + 32       ; 8 times: the cell of an ice block or the statue ($FF: none), and what is under it
V_WARPS     := V_ICE + 48       ; up to 6 warp tiles. WARP_SIZE bytes each: the cell ($FF: no more), where that leads, its object, its color (a bit), not 0: what is
                                ; on it stays
WARP_SIZE   := $05
LOOKS       := $%(looks)04X     ; for each way the statue can look (0-3) 5 times 4 sprites: two with its legs, three with its sword. Then where the pictures for each are
LOOKS_AT    := LOOKS + 336
STATUE_BANK := $%(statue_bank)02X
PART_SETS   := $%(part_sets)04X
SWITCH      := $%(ball_hit)02X
R_ON        := $BF00            ; patches/roomrules.py
R_FLAGS     := $BF01
ICE_BLOCK   := $%(ice_block)02X
TWIN        := $%(twin)02X
SETS        := $%(sets)04X     ; the pictures, in their bank
SETS_BANK   := $%(sets_bank)02X
SET_SIZE    := $%(set_size)04X
BALLS       := $%(balls)04X     ; for each room of our own the address of its balls: the cell, how many turn, these. $FF: no more
BALL        := $%(ball)02X
BALL_HIT    := $%(ball_hit)02X
LIT         := $CC80            ; only within Light: for each cell 1: light across, 2: up and down, 4: a stone in the light
FLOOR       := $%(floor)02X
PIT         := $01
BLOCK       := $%(block)02X
PUSH_BLOCK  := $%(push)02X
MIRROR      := $%(mirror)02X
TURN_SLASH  := $%(turn_slash)02X
TURN_BACK   := $%(turn_back)02X
SUN         := $%(sun)02X
SUN_LIT     := $%(sun_lit)02X
BEAM        := $%(beam)02X
PIT_BEAM    := $%(pit_beam)02X
ENDS        := $%(ends)02X      ; (a page) rails: the sides they lead to, a bit each (1: right, 2: left, 4: up, 8: down). $80: a station
SOLID       := $%(solid)02X     ; (a page) how solid each object is
POINTS      := $%(points)02X    ; the first of 4, each as the one before turned right
STATION     := $%(station)02X
CART        := $%(cart)02X
N_PLATFORM  := $%(platform)04X  ; patches/newitems.py: the cell of the cane's platform + 1, 0: none
N_RIDE      := $%(ride)04X      ; 1: Link is on the raft
N_HIT       := $%(hit)04X       ; a shot of its block hit this cell (+ 1), 0: none did

    jp   Frame                  ; +0
    jp   Load                   ; +3
    jp   LoadArt                ; +6
    jp   Pictures               ; +9: in each frame, in all rooms (patches/bank3e.asm/multiworld.asm)
    jp   Draw                   ; +12: what moves, from patches/roomrules.py's drawer
    jp   LeavePuzzles           ; +15: as he leaves a screen of a big room
    jp   SongStart              ; +18 (patches/roomsongs.py)
    jp   SongFrame              ; +21
    jp   SongMenu               ; +24
    jp   SongHelper             ; +27

Frame:
    call Top
    call Arrows
    call Guard
    call Cart
    call Turn
    call Ball
    call Ice
    call Warps
    call Twin
    call Tread
    call GoOut
    call Fires
    call Thief
    call SongTile
    ld   hl, P_COUNT
    inc  [hl]
    bit  0, [hl]
    ret  nz
    jp   Light

Load:
    call LoadSongs
    xor  a
    ld   [P_COUNT], a
    ld   [P_SWORD], a
    ld   [C_ON], a
    ld   [C_PUSH], a
    ld   [B_LEFT], a
    dec  a
    ld   [B_CELL], a
    ldh  a, [$%(own_map)04X]    ; hOwnMap, hOwnRoom
    and  $01
    ld   d, a
    ldh  a, [$%(own_map)04X + 1]
    ld   e, a
    ld   hl, BALLS
    add  hl, de
    add  hl, de
    ld   a, [hl+]
    ld   [B_LIST], a
    ld   a, [hl]
    ld   [B_LIST + 1], a
    ld   a, $01
    ld   [P_NOW], a
    ; where the lamps are: they stay there
    ld   de, P_LAMPS
    ld   hl, OBJECTS
.cell:
    ld   a, [hl]
    ld   b, $03
    cp   $%(light_down)02X
    jr   z, .lamp
    dec  b
    cp   $%(light_up)02X
    jr   z, .lamp
    dec  b
    cp   $%(light_left)02X
    jr   z, .lamp
    dec  b
    cp   $%(light_right)02X
    jr   nz, .no
.lamp:
    ld   a, l
    sub  LOW(OBJECTS)
    ld   [de], a
    inc  de
    ld   a, b
    ld   [de], a
    inc  de
    ld   a, e
    cp   LOW(P_LAMPS) + 8
    jr   z, .full
.no:
    inc  l
    ld   a, l
    cp   LOW(OBJECTS) + $7A
    jr   nz, .cell
.full:
    ld   a, $FF
    ld   [de], a
    call LoadMore
    call LoadPuzzles
    ld   a, [R_EYE]             ; (with the free camera he sees it already: then Frame draws it)
    and  a
    call z, Light
    xor  a
    ld   [P_NOW], a
    ret

; ---- Light
Light:
    ld   a, [P_LAMPS]
    inc  a
    ret  z
    ld   hl, LIT
    ld   b, $7A
    xor  a
.clear:
    ld   [hl+], a
    dec  b
    jr   nz, .clear
    ld   de, P_LAMPS
.lamp:
    ld   a, [de]
    cp   $FF
    jr   z, .show
    ld   b, a
    inc  de
    ld   a, [de]
    ld   c, a
    inc  de
    push de
    ld   e, b
    call Shine
    pop  de
    jr   .lamp
; what looks different?
.show:
    ld   de, LIT
.cell:
    ld   a, e
    sub  LOW(LIT) - LOW(OBJECTS)
    ld   l, a
    ld   h, HIGH(OBJECTS)
    ld   a, [hl]
    ld   c, a
    ld   l, a
    ld   h, KIND
    ld   b, [hl]                ; 0: nothing, else what is there without light: the floor, a pit, the stone
    ld   a, b
    and  a
    jr   z, .same
    ld   a, [de]
    and  a
    jr   z, .dark
    ld   l, a
    ld   a, b
    cp   SUN
    jr   z, .stone
    cp   PIT
    ld   a, BEAM - 1
    jr   nz, .floor
    ld   a, PIT_BEAM - 1
.floor:
    add  a, l
    ld   b, a
    jr   .want
.stone:
    ld   b, SUN_LIT
    jr   .want
.dark:
    ld   a, c                   ; (once all is done, the stones stay lit)
    cp   SUN_LIT
    jr   nz, .want
    ld   a, [R_SOLVED]
    and  a
    jr   nz, .same
.want:
    ld   a, b
    cp   c
    jr   z, .same
    ld   a, [P_NOW]
    and  a
    jr   z, .draw
    ld   a, e
    sub  LOW(LIT) - LOW(OBJECTS)
    ld   l, a
    ld   h, HIGH(OBJECTS)
    ld   [hl], b
.same:
    inc  e
    ld   a, e
    cp   LOW(LIT) + $7A
    jr   nz, .cell
    ret
.draw:
    ld   a, e
    sub  LOW(LIT)
    ld   e, a
    ld   a, b
    jp   Put

; e: a cell, c: which way -> LIT on all of that way. Mirrors turn it. (It never comes back to where it was: then it had to come from there)
Shine:
    ld   a, c
    ld   hl, Steps
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ld   a, e
    add  a, [hl]
    ld   e, a
    cp   $80
    ret  nc
    and  $0F
    cp   $0A
    ret  nc
    ld   h, HIGH(OBJECTS)
    ld   a, e
    add  a, LOW(OBJECTS)
    ld   l, a
    ld   a, [hl]
    ld   d, a
    ld   l, a
    ld   h, PASS
    ld   a, [hl]
    ld   hl, LIT
    dec  a
    jr   z, .through
    dec  a
    jr   z, .stone
    ld   a, d
    cp   TURN_SLASH
    jr   z, .slash
    cp   TURN_BACK
    jr   z, .back
    cp   PUSH_BLOCK
    jr   z, .block
    cp   BLOCK
    ret  nz
.block:                         ; is it a mirror?
    ld   hl, R_DICE
.die:
    ld   a, [hl+]
    cp   $FF
    ret  z
    cp   e
    ld   a, [hl+]
    jr   z, .found
    ld   a, l
    cp   DICE_END
    jr   nz, .die
    ret
.found:
    cp   $06
    ret  c
    jr   nz, .back
.slash:                         ; right - up, left - down
    ld   a, c
    xor  $02
    ld   c, a
    jr   Shine
.back:                          ; right - down, left - up
    ld   a, c
    xor  $03
    ld   c, a
    jr   Shine
.stone:
    ld   b, $04
    jr   .set
.through:
    ld   b, $01
    bit  1, c
    jr   z, .set
    inc  b
.set:
    ld   a, e
    add  a, l
    ld   l, a
    ld   a, [hl]
    or   b
    ld   [hl], a
    bit  2, b
    ret  nz
    jr   Shine
Steps:
    db   $01, $FF, $F0, $10

; ---- The sword turns things
Turn:
#IF SOMARIA
    ld   a, [N_HIT]             ; (or a shot of the cane's block)
    and  a
    jr   z, .sword
    dec  a
    ld   e, a
    call There
    ret  nc
    jr   .hit
.sword:
#ENDIF
    ld   a, [$C137]             ; wSwordAnimationState
    and  a
    jr   nz, .swings
    ld   [P_SWORD], a
    ret
.swings:
    ld   a, [P_SWORD]
    and  a
    ret  nz
    call Ahead
    ret  nc
.hit:
    ld   d, a                   ; a switch with a symbol (patches/roompuzzles.py)
    sub  SYMBOLS
    cp   $04
    ld   a, d
    jr   nc, .noSymbol
    call Combination
    jr   .turns
.noSymbol:
    cp   BALL
    jr   z, .ball
    call Turned
    ret  nc
.turns:
    ld   b, a
#IF SOMARIA
    xor  a
    ld   [N_HIT], a
#ENDIF
    ld   a, $01
    ld   [P_SWORD], a
    ld   a, $0E
    ldh  [$FFF3], a
    ld   a, b
    jp   Put
.ball:                          ; which one? (Not while the last one still turns things)
    ld   a, [B_CELL]
    inc  a
    ret  nz
    ld   a, [B_LIST]
    ld   l, a
    ld   a, [B_LIST + 1]
    ld   h, a
    and  a
    ret  z
    ld   d, $00
.other:
    ld   a, [hl+]
    cp   $FF
    ret  z
    cp   e
    ld   a, [hl+]
    jr   z, .this
    ld   c, a
    ld   b, d
    add  hl, bc
    jr   .other
.this:
    ld   [B_LEFT], a
    ld   a, l
    ld   [B_NEXT], a
    ld   a, h
    ld   [B_NEXT + 1], a
    ld   a, e
    ld   [B_CELL], a
    ld   a, $14
    ld   [B_TIME], a
    ld   a, BALL_HIT
    jr   .turns

; e: a cell -> carry: a block that is down is there, and Link is on it. Keeps e
Under:
    call There
    cp   RED + 1
    jr   z, .down
    cp   BLUE + 1
    jr   z, .down
.no:
    and  a
    ret
.down:
    ldh  a, [$FF98]             ; (also if he is only partly on it)
    ld   b, a
    ld   a, e
    and  $0F
    swap a
    add  a, $08
    sub  b
    add  a, $0C
    cp   $19
    jr   nc, .no
    ldh  a, [$FF99]
    ld   b, a
    ld   a, e
    and  $F0
    add  a, $10
    sub  b
    add  a, $0C
    cp   $19
    ret

; a: an object -> carry: it can turn, a: what it is then. Keeps de
Turned:
    ld   b, RED + 1             ; (the blocks that go up and down)
    cp   RED
    jr   z, .is
    dec  b
    cp   RED + 1
    jr   z, .is
    ld   b, BLUE + 1
    cp   BLUE
    jr   z, .is
    dec  b
    cp   BLUE + 1
    jr   z, .is
    ld   b, TURN_BACK
    cp   TURN_SLASH
    jr   z, .is
    ld   b, TURN_SLASH
    cp   TURN_BACK
    jr   z, .is
    sub  POINTS
    cp   $04
    ret  nc
    inc  a
    and  $03
    add  a, POINTS
    ld   b, a
.is:
    ld   a, b
    scf
    ret

; ---- A crystal ball was hit: one thing in each frame, then it looks as before
Ball:
    ld   a, [B_CELL]
    cp   $FF
    ret  z
    ld   a, [B_LEFT]
    and  a
    jr   z, .rests
    ld   a, [B_NEXT]
    ld   l, a
    ld   a, [B_NEXT + 1]
    ld   h, a
    ld   a, [hl+]
    ld   e, a
    push hl
    call Under                  ; (not under Link: then it waits)
    pop  hl
    ret  c
    push hl
    ld   hl, B_LEFT
    dec  [hl]
    pop  hl
    ld   a, l
    ld   [B_NEXT], a
    ld   a, h
    ld   [B_NEXT + 1], a
    call There
    call Turned
    ret  nc
    jp   Put
.rests:
    ld   hl, B_TIME
    dec  [hl]
    ret  nz
    ld   a, [B_CELL]
    ld   e, a
    ld   a, $FF
    ld   [B_CELL], a
    ld   a, BALL
    jp   Put

; -> a: the cell Link stands on. Keeps all but b
Here:
    ldh  a, [$FF98]             ; hLinkPositionX, Y
    swap a
    and  $0F
    ld   b, a
    ldh  a, [$FF99]
    sub  $08
    and  $F0
    or   b
    ret

; -> carry: e: the cell before Link, a: what is there
Ahead:
    call Here
    ld   e, a
    ldh  a, [$FF9E]             ; hLinkDirection: right, left, up, down
    ld   hl, Steps
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ld   a, [hl]
    add  a, e
    ld   e, a
; e: a cell -> carry: it is one, a: what is there. Keeps all else but hl
There:
    ld   a, e
    cp   $80
    ret  nc
    and  $0F
    cp   $0A
    ret  nc
    ld   a, e
    add  a, LOW(OBJECTS)
    ld   l, a
    ld   h, HIGH(OBJECTS)
    ld   a, [hl]
    scf
    ret

; ---- Carts
Cart:
    ld   a, [C_ON]
    and  a
    jp   nz, .on
#IF SOMARIA
    ; is he on the cane's platform, and walks where rails go?
    ld   a, [N_PLATFORM]
    and  a
    jr   z, .noPlatform
    dec  a
    ld   e, a
    ldh  a, [$FFA2]
    ld   b, a
    ld   a, [$C11C]
    or   b
    jr   nz, .noPlatform
    call Here
    cp   e
    jr   nz, .noPlatform
    ldh  a, [$FF9E]             ; hLinkDirection
    ld   c, a
    call .bit
    ld   b, a
    ldh  a, [$FFCB]
    and  b
    jr   z, .noPlatform
    call .goes
    jr   nc, .noPlatform
    ld   a, e
    ld   [C_CELL], a
    ld   a, c
    ld   [C_WAY], a
    ld   a, $04
    ld   [C_ON], a
    ret
.noPlatform:
#ENDIF
    ; does he push against one?
    ldh  a, [$FFA2]             ; hLinkPositionZ
    ld   b, a
    ld   a, [$C11C]             ; wLinkMotionState
    or   b
    jr   nz, .no
    ld   a, [$C133]             ; wCollisionType
    and  a
    jr   z, .no
    ldh  a, [$FFCB]             ; hPressedButtonsMask
    and  $0F
    jr   z, .no
    call Ahead
    jr   nc, .no
    cp   CART
    jr   nz, .no
    ld   hl, C_PUSH
    inc  [hl]
    ld   a, [hl]
    cp   $0A
    ret  c
    ; where do its rails go? Straight on first
    ldh  a, [$FF9E]
    ld   c, a
    call .goes
    jr   c, .in
    ld   c, $03
.way:
    call .goes
    jr   c, .in
    dec  c
    bit  7, c
    jr   z, .way
.no:
    xor  a
    ld   [C_PUSH], a
    ret
.in:
#IF SOMARIA
    xor  a                      ; (the cane's platform goes)
    ld   [N_PLATFORM], a
#ENDIF
    ld   a, e
    ld   [C_CELL], a
    ldh  a, [$FF9E]
    ld   [C_WAY], a
    ld   a, $01
.hop:
    ld   [C_ON], a
    ld   a, $10
    ld   [C_LEFT], a
    xor  a
    ld   [C_PUSH], a
    ld   a, $08                 ; (as he jumps: hWaveSfx)
    ldh  [$FFF2], a
    ; (in the middle of the square he hops from)
    ldh  a, [$FF98]
    and  $F0
    or   $08
    ldh  [$FF98], a
    ldh  a, [$FF99]
    sub  $08
    and  $F0
    add  a, $10
    ldh  [$FF99], a
    ret

; e: a cell, c: which way -> carry: rails go on there (or a station is). Keeps e, c
.goes:
    push de
    ld   a, c
    ld   hl, Steps
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ld   a, [hl]
    add  a, e
    ld   e, a
    call There
    pop  de
    ret  nc
    ld   h, ENDS
    ld   l, a
    ld   b, [hl]
    ld   a, c
    xor  $01                    ; (they have to come back this way)
    call .bit
    and  b
    ret  z
    scf
    ret
.bit:                           ; a -> a: 1 << a
    inc  a
    ld   h, a
    ld   a, $01
.shift:
    dec  h
    ret  z
    add  a, a
    jr   .shift

.on:
#IF SOMARIA
    cp   $04
    jr   nz, .rides
    ; to the middle of the platform first
    ld   a, $01
    ldh  [$FFA1], a
    ldh  [$FFA2], a
    ld   [$C146], a
    xor  a
    ldh  [$FFA3], a
    ldh  [$FF9A], a
    ldh  [$FF9B], a
    ldh  a, [$FF98]
    ld   b, a
    and  $F0
    or   $08
    sub  b
    call .nearer
    add  a, b
    ldh  [$FF98], a
    ld   c, a
    ldh  a, [$FF99]
    sub  $08
    ld   d, a
    and  $F0
    or   $08
    sub  d
    call .nearer
    add  a, d
    add  a, $08
    ldh  [$FF99], a
    and  $0F
    ret  nz
    ld   a, c
    and  $0F
    cp   $08
    ret  nz
    ld   a, $02
    ld   [C_ON], a
    ld   a, [C_CELL]
    ld   e, a
    ld   a, [C_WAY]
    ld   c, a
    jp   .off
.nearer:                        ; a -> -1, 0, 1
    and  a
    ret  z
    bit  7, a
    ld   a, $01
    ret  z
    ld   a, $FF
    ret
.rides:
#ENDIF
    ld   d, a
    ld   a, $01                 ; hLinkInteractiveMotionBlocked, and he is above the ground: no pit takes him
    ldh  [$FFA1], a
    ld   a, d                   ; wIsLinkInTheAir: he jumps, or stands there
    cp   $02
    ld   a, $01
    jr   nz, .jumps
    xor  a
.jumps:
    ld   [$C146], a
    xor  a
    ldh  [$FF9A], a             ; hLinkSpeedX, Y, his speed up
    ldh  [$FF9B], a
    ldh  [$FFA3], a
    ld   a, [C_WAY]             ; he looks where he goes
    ldh  [$FF9E], a             ; hLinkDirection, hLinkAnimationState
    ld   hl, .looks
    add  a, l
    ld   l, a
    jr   nc, .page6
    inc  h
.page6:
    ld   a, d
    cp   $02
    ld   a, [hl]
    jr   nz, .hops
    ldh  [$FF9D], a
.hops:
    ld   a, [C_WAY]
    ld   hl, .moves
    add  a, a
    add  a, l
    ld   l, a
    jr   nc, .page2
    inc  h
.page2:
    ldh  a, [$FF98]
    add  a, [hl]
    ldh  [$FF98], a
    inc  hl
    ldh  a, [$FF99]
    add  a, [hl]
    ldh  [$FF99], a
    ld   hl, C_LEFT
    dec  [hl]
    dec  [hl]
    ld   a, [hl]
    ld   e, a
    ld   a, d
    cp   $02
    ld   a, $06                 ; (he stands in it)
    jr   z, .high
    ld   a, e                   ; (up fast as he hops in, down fast as he hops off)
    srl  a
    ld   hl, .arc
    dec  d
    jr   nz, .down
    cpl
    add  a, $09
.down:
    inc  d
    add  a, l
    ld   l, a
    jr   nc, .page3
    inc  h
.page3:
    ld   a, [hl]
.high:
    ldh  [$FFA2], a
#IF SOMARIA
    ld   a, [N_PLATFORM]        ; (that one is flat)
    and  a
    jr   z, .inCart
    ld   a, $01
    ldh  [$FFA2], a
.inCart:
#ENDIF
    ld   a, e
    and  a
    ret  nz
    ; he is there
    ld   a, d
    dec  a
    jr   z, .starts
    dec  a
    jr   z, .next
    xor  a                      ; back on the ground
    ld   [C_ON], a
    ldh  [$FFA2], a
    ldh  [$FFA1], a
    ld   [$C146], a
    ret
.starts:                        ; he is in
    ld   a, $02
    ld   [C_ON], a
    ld   a, [C_CELL]
    ld   e, a
    push de
    ld   a, STATION
    call Put
    pop  de
    ld   a, [C_WAY]
    ld   c, a
    call .goes
    jr   c, .off
    ld   c, $03
.other:
    call .goes
    jr   c, .off
    dec  c
    jr   .other
.next:
    ld   a, [C_CELL]
    ld   e, a
    ld   a, [C_WAY]
    ld   c, a
    call There
    ld   h, ENDS
    ld   l, a
    ld   b, [hl]
    bit  7, b
    jr   nz, .arrives
    ld   a, c                   ; the other end of these rails
    xor  $01
    call .bit
    xor  b
    ld   c, $FF
.end:
    inc  c
    rrca
    jr   nc, .end
    call .goes
    jr   c, .off
.back:                          ; no way: back
    ld   a, [C_WAY]
    xor  $01
    ld   c, a
.off:                           ; e: from here, c: that way
    ld   a, c
    ld   [C_WAY], a
    ld   hl, Steps
    add  a, l
    ld   l, a
    jr   nc, .page4
    inc  h
.page4:
    ld   a, [hl]
    add  a, e
    ld   [C_CELL], a
    ld   a, $10
    ld   [C_LEFT], a
    ld   a, $11                 ; (it rattles)
    ldh  [$FFF4], a
    ret
.arrives:                       ; e: where, c: the way. He hops off: straight on, to a side, or back
#IF SOMARIA
    ld   a, [N_PLATFORM]
    and  a
    jr   z, .hopsOff
    ld   a, e                   ; (he stays on the platform)
    inc  a
    ld   [N_PLATFORM], a
    xor  a
    ld   [C_ON], a
    ldh  [$FFA2], a
    ldh  [$FFA1], a
    ld   [$C146], a
    ret
.hopsOff:
#ENDIF
    call .floor
    jr   c, .out
    ld   a, c
    xor  $02
    ld   c, a
    call .floor
    jr   c, .out
    ld   a, c
    xor  $01
    ld   c, a
    call .floor
    jr   c, .out
    ld   a, c
    xor  $02
    ld   c, a
    call .floor
    jr   nc, .back
.out:
    push bc
    ld   a, CART
    call Put
    pop  bc
    ld   a, c
    ld   [C_WAY], a
    ld   a, $03
    jp   .hop
.floor:                         ; -> carry: he can stand there. Keeps e, c
    push de
    ld   a, c
    ld   hl, Steps
    add  a, l
    ld   l, a
    jr   nc, .page5
    inc  h
.page5:
    ld   a, [hl]
    add  a, e
    ld   e, a
    call There
    pop  de
    ret  nc
    ld   h, SOLID
    ld   l, a
    ld   a, [hl]
    sub  $01
    ret
.looks:
    db   $0A, $06, $04, $00
.moves:
    db   $02, $00, $FE, $00, $00, $FE, $00, $02
.arc:
    db   $00, $04, $08, $0B, $0C, $0C, $0A, $08

; ---- Ice blocks, warp tiles, the statue
LoadMore:
    ld   hl, V_ICE
    ld   b, $20
    xor  a
.clear:
    ld   [hl+], a
    dec  b
    jr   nz, .clear
    ld   b, $10
    dec  a
.none:
    ld   [hl+], a
    dec  b
    jr   nz, .none
    ld   [V_TWIN], a
    ld   [V_WARPS], a
    ld   [V_ORDER], a
    ld   bc, $%(statue_bank)02X00     ; its warp tiles are in another bank, with the code that gets them
    call Far
    ld   hl, OBJECTS
.cell:
    ld   a, [hl]
    cp   TWIN
    jr   z, .twin
    inc  l
    ld   a, l
    cp   LOW(OBJECTS) + $7A
    jr   nz, .cell
    ret
.twin:
    ld   a, l
    sub  LOW(OBJECTS)
    ld   [V_TWIN], a
    call Place
    ld   a, $03                 ; (it looks down)
    ld   [V_TWAY], a
    ld   a, b
    ld   [V_TX], a
    ld   a, c
    ld   [V_TY], a
    ldh  a, [$FF98]
    ld   [V_LX], a
    ldh  a, [$FF99]
    ld   [V_LY], a
    ret

; a: a cell -> b, c: where Link is if he stands there
Place:
    ld   b, a
    and  $F0
    add  a, $10
    ld   c, a
    ld   a, b
    swap a
    and  $F0
    add  a, $08
    ld   b, a
    ret

; e: a cell, a: which way -> e: the one after it (may be none)
Next:
    ld   hl, Steps
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ld   a, [hl]
    add  a, e
    ld   e, a
    ret

; e: may be a cell -> carry: a block can go there, and Link is not there. a: what is there. Keeps e
Free:
    call Open
    ret  nc
    ld   c, a
    call Occupied
    jr   z, .no
    call Here
    cp   e
    ld   a, c
    scf
    ret  nz
.no:
    and  a
    ret

; The same, wherever Link is. Keeps b, d, e
Open:
    call There
    ret  nc
    ld   c, a
    ld   hl, .free
.other:
    ld   a, [hl+]
    and  a
    ret  z
    cp   c
    jr   nz, .other
    scf
    ret
.free:
    db   %(free)s, $%(pressed)02X, BEAM, BEAM + 1, BEAM + 2, %(warps)s, 0

; e: a cell -> a: what was under the block or the statue there, which goes now. Keeps e
Lift:
    ld   hl, V_UNDER
.other:
    ld   a, [hl]
    cp   e
    jr   z, .found
    inc  l
    inc  l
    ld   a, l
    cp   LOW(V_UNDER) + 16
    jr   nz, .other
    ld   a, FLOOR
    ret
.found:
    ld   [hl], $FF
    inc  l
    ld   a, [hl]
    ret

; e: a cell where something comes now: what is there is remembered. Keeps e
Cover:
    call There
    cp   FLOOR
    ret  z
    ld   d, a
    sub  BEAM                   ; (light: that comes by itself)
    cp   $03
    ret  c
    ld   hl, V_UNDER
.other:
    ld   a, [hl]
    inc  a
    jr   z, .free
    inc  l
    inc  l
    ld   a, l
    cp   LOW(V_UNDER) + 16
    jr   nz, .other
    ret
.free:
    ld   [hl], e
    inc  l
    ld   [hl], d
    ret

; -> carry: Link stands on the ground and can do things
Stands:
    ldh  a, [$FFA2]             ; hLinkPositionZ, wLinkMotionState, wIsLinkInTheAir
    ld   b, a
    ld   a, [$C11C]
    or   b
    ld   b, a
    ld   a, [$C146]
    or   b
    ld   b, a
    ld   a, [C_ON]
    or   b
    sub  $01                    ; (carry: 0)
    ret

Ice:
    ld   a, [V_ICE]
    and  a
    jp   nz, .slides
    ; one that the Magic Rod melted (the game puts floor there): what was under it
    ld   hl, V_UNDER
.melted:
    ld   a, [hl]
    cp   $FF
    jr   z, .next
    ld   e, a
    push hl
    call There
    pop  hl
    cp   FLOOR
    jr   nz, .next
    call Lift
    jp   Put
.next:
    inc  l
    inc  l
    ld   a, l
    cp   LOW(V_UNDER) + 16
    jr   nz, .melted
    ; does he push one?
    ld   a, [V_FALL]
    ld   hl, V_TOP
    or   [hl]
    jr   nz, .no
    call Stands
    jr   nc, .no
    ld   a, [$C133]             ; wCollisionType
    and  a
    jr   z, .no
    ldh  a, [$FF9E]             ; only this way
    call Cart.bit
    ld   b, a
    ldh  a, [$FFCB]
    and  $0F
    cp   b
    jr   nz, .no
    call Ahead
    jr   nc, .no
    ld   [V_KIND], a
    cp   ICE_BLOCK
    jr   z, .pushes
    cp   PUSH_BLOCK             ; (the game pushes those, but not into a hole)
    jr   nz, .noStone
    push de
    ldh  a, [$FF9E]
    call Next
    call There
    pop  de
    jr   nc, .no
    cp   HOLE
    jr   z, .pushes
    jr   .no
.noStone:
    sub  PICTURE
    cp   $04
    jr   nc, .no
.pushes:
    ld   hl, V_PUSH
    inc  [hl]
    ld   a, [hl]
    cp   $0C
    ret  c
    ld   [hl], $00
    ld   a, e
    ld   [V_CELL], a
    ldh  a, [$FF9E]
    ld   [V_WAY], a
    xor  a
    ld   [V_TAKEN], a
    push de
    call .goes
    pop  de
    ret  nc
    ld   a, e
    call Place
    ld   a, b
    ld   [V_X], a
    ld   a, c
    ld   [V_Y], a
    ld   a, $10
    ld   [V_ICE], a
    ld   a, $11                 ; NOISE_SFX_BLOCK_RUMBLE
    ldh  [$FFF4], a
    call Lift
    jp   Put
.no:
    xor  a
    ld   [V_PUSH], a
    ret
.slides:
    ld   a, [V_KIND]            ; (half as fast)
    cp   ICE_BLOCK
    jr   z, .moves
    ld   a, [P_COUNT]
    rra
    ret  c
.moves:
    ld   a, [V_WAY]
    ld   hl, V_X
    call Glide
    ld   hl, V_ICE
    dec  [hl]
    dec  [hl]
    ret  nz
    ; it is in the middle of a cell: a hole, a warp tile?
    ld   a, [V_CELL]
    ld   e, a
    call There
    cp   HOLE
    jp   z, Falls
    ld   a, [V_KIND]
    cp   ICE_BLOCK
    jr   nz, .rests
    ld   a, [V_CELL]
    ld   e, a
    call Leads
    jr   nc, .over
    ld   a, [V_TAKEN]
    and  d
    jr   nz, .over
    call Here                   ; (not if he is in its way there)
    cp   e
    jr   z, .over
    ld   hl, V_TAKEN
    ld   a, [hl]
    or   d
    ld   [hl], a
    ld   a, e
    ld   [V_CELL], a
    call Place
    ld   a, b
    ld   [V_X], a
    ld   a, c
    ld   [V_Y], a
    call Sound
.over:
    call .goes
    ld   a, $10
    jr   c, .on
    ld   a, $09                 ; JINGLE_BUMP
    ldh  [$FFF2], a
.rests:
    ld   a, [V_CELL]            ; it stays here
    ld   e, a
    call Cover
    ld   a, [V_KIND]
    jp   Put
.on:
    ld   [V_ICE], a
    ret
.goes:                          ; -> carry: V_CELL is the next one now
    ld   a, [V_CELL]
    ld   e, a
    ld   a, [V_WAY]
    call Next
    call There
    jr   nc, .full
    cp   HOLE
    jr   nz, .full
    ld   a, [V_KIND]            ; (no part of a picture falls)
    sub  PICTURE
    cp   $04
    jr   nc, .room
.full:
    call Free
    ret  nc
.room:
    ld   a, e
    ld   [V_CELL], a
    scf
    ret

; hl: a place (x, y), a: which way: 2 pixels further
Glide:
    bit  1, a
    jr   z, .across
    inc  hl
.across:
    dec  a                      ; (1: left, 2: up)
    cp   $02
    jr   c, .less
    inc  [hl]
    inc  [hl]
    ret
.less:
    dec  [hl]
    dec  [hl]
    ret

Sound:
    ld   a, $1C                 ; (as a warp)
    ldh  [$FFF3], a
    ret

; ---- Warp tiles
; e: a cell -> carry: a warp tile is there. hl: what V_WARPS says about it. Keeps b, c, d, e
Warp:
    ld   hl, V_WARPS
.next:
    ld   a, [hl]
    cp   $FF
    ret  z
    cp   e
    scf
    ret  z
    ld   a, l
    add  a, WARP_SIZE
    ld   l, a
    jr   .next

; hl: one of V_WARPS -> carry: nothing is on it. e: its cell
Bare:
    ld   a, [hl+]
    ld   e, a
    inc  hl
    ld   b, [hl]
    call There
    ret  nc
    cp   b
    scf
    ret  z
    and  a
    ret

; e: a cell -> carry: a warp tile is there, and nothing is on the one it leads to: e: that one, d: its color. Else e stays
Leads:
    call Warp
    ret  nc
    push de
    inc  l
    ld   a, [hl+]
    ld   e, a
    inc  l
    ld   d, [hl]
    call Warp
    call c, Bare
    pop  bc
    ret  c
    ld   e, c
    ret

Warps:
    ld   hl, V_WARPS
.tile:
    ld   a, [hl]
    cp   $FF
    jp   z, .link
    push hl
    call Bare
    pop  hl
    jr   nc, .full
    ld   a, l
    add  a, $04
    ld   e, a
    ld   d, h
    xor  a
    ld   [de], a
.next:
    ld   a, l
    add  a, WARP_SIZE
    ld   l, a
    jr   .tile
.full:                          ; a: what is on it
    push hl
    call There
    cp   FLOOR                  ; a block was pushed off it: the game leaves floor
    jr   z, .bare
    cp   PUSH_BLOCK
    jr   z, .block
    cp   BLOCK
    jr   z, .block
.same:
    pop  hl
    jr   .next
.bare:
    pop  hl
    inc  l
    inc  l
    ld   a, [hl]
    jp   Put
.block:                         ; it goes through as it gets there, or stays
    pop  hl
    push hl
    ld   a, l
    add  a, $04
    ld   l, a
    ld   a, [hl]
    and  a
    jr   nz, .same
    ld   [hl], $01
    push de
    call IsDie
    pop  de
    jr   c, .same
    call Leads
    jr   nc, .same
    call Here
    cp   e
    jr   z, .same
    call Warp
    ld   a, l
    add  a, $04
    ld   l, a
    ld   [hl], $01
    ld   a, PUSH_BLOCK
    call Put
    call Sound
    pop  hl
    ld   a, [hl+]
    ld   e, a
    inc  l
    ld   a, [hl]
    jp   Put
.link:
    call Stands
    ret  nc
    call Here
    ld   e, a
    call Warp
    jr   c, .on
    xor  a
    ld   [V_WARPED], a
    ret
.on:
    ld   hl, V_WARPED           ; did he come out here?
    inc  a
    cp   [hl]
    ret  z
    ld   [hl], $00
    ldh  a, [$FF98]             ; well on it?
    sub  $04
    and  $0F
    cp   $09
    ret  nc
    ldh  a, [$FF99]
    add  a, $04
    and  $0F
    cp   $09
    ret  nc
    call Leads
    jr   c, .through
    ld   a, e                   ; (something is on the other one: then he has to step off this one first, too)
    inc  a
    ld   [V_WARPED], a
    ret
.through:
    ld   a, e
    inc  a
    ld   [V_WARPED], a
    push de
    call Cloud
    pop  de
    ld   a, e
    call Place
    ld   a, b
    ldh  [$FF98], a
    ldh  [$FF9F], a             ; hLinkFinalPositionX, Y: where a wall puts him back to
    ld   [V_LX], a
    ld   a, c
    ldh  [$FF99], a
    ldh  [$FFA0], a
    ld   [V_LY], a
    xor  a
    ldh  [$FF9A], a
    ldh  [$FF9B], a
    call Cloud
    jp   Sound

Cloud:
    ldh  a, [$FF98]
    ldh  [$FFD7], a
    ldh  a, [$FF99]
    ldh  [$FFD8], a
    ld   a, $02                 ; TRANSCIENT_VFX_POOF
    jp   $0CC7                  ; AddTranscientVfx

; e: a cell -> carry: a rolling block or a mirror is there (R_DICE)
IsDie:
    ld   hl, R_DICE
.next:
    ld   a, [hl+]
    cp   $FF
    ret  z
    cp   e
    scf
    ret  z
    inc  l
    ld   a, l
    cp   DICE_END
    jr   nz, .next
    and  a
    ret

; ---- The statue copies Link the other way round, as the game's Mimics do. Where he is in his cell, it is in its own, but mirrored: so he can lead it
; from cell to cell. What is in its way changes how far apart they are, and then it catches up (V_REST)
Twin:
    ld   a, [V_TWIN]
    cp   $FF
    ret  z
    ldh  a, [$FF9E]             ; hLinkDirection
    xor  $01
    ld   [V_TWAY], a
    call Fights
    call Here                   ; (not while he is in a door)
    ld   b, a
    and  $0F
    jr   z, .far
    cp   $09
    jr   nc, .far
    ld   a, b
    and  $F0
    jr   z, .far
    cp   $70
    jr   nc, .far
    ld   b, $00                 ; he jumped to another place?
    call Way
    ld   b, $01
    call nc, Way
    jr   nc, .near
.far:
    ldh  a, [$FF98]
    ld   [V_LX], a
    ldh  a, [$FF99]
    ld   [V_LY], a
    ret
.near:
    call Bump
    ld   b, $00                 ; across
    call .axis
    ld   b, $01                 ; up and down
.axis:
    call Way
    ld   d, a                   ; how far he went
    ld   a, LOW(V_LX)
    add  a, b
    ld   l, a
    ld   h, HIGH(V_LX)
    ld   [hl], e
    ld   a, b                   ; where he is in his cell: 0 is the middle
    dec  a
    ld   a, e
    jr   z, .y
    add  a, $08
.y:
    and  $0F
    ld   e, a
    ld   a, b
    inc  a                      ; (its bit)
    ld   c, a
    ld   hl, V_AWAKE
    and  [hl]
    jr   nz, .awake
    ld   a, e
    inc  a
    and  $0F
    cp   $03
    ret  nc
    ld   a, c
    or   [hl]
    ld   [hl], a
    ret
.awake:
    ld   a, d
    and  a
    jr   z, .rests
    call .rest
    ld   [hl], $00
    ld   c, $FF                 ; he goes right or down: it goes left or up
    bit  7, d
    jr   z, .moves
    ld   c, $01
    xor  a
    sub  d
    ld   d, a
.moves:
    push bc
    push de
    call Move
    pop  de
    pop  bc
    ret  nc                     ; (something is in its way)
    dec  d
    jr   nz, .moves
    jr   .catches
.rests:
    call .rest
    ld   a, [hl]
    cp   $08
    jr   nc, .catches
    inc  [hl]
    ret
.catches:                       ; is it where he is in his?
    ld   a, [P_COUNT]
    rra
    ret  c
    push de
    call Mine
    pop  de
    add  a, e
    and  $0F
    ret  z
    cp   $08
    ret  z
    ld   c, $01
    jr   nc, .catch
    ld   c, $FF
.catch:
    jp   Move
.rest:
    ld   a, LOW(V_REST)
    add  a, b
    ld   l, a
    ld   h, HIGH(V_REST)
    ret

; It has a sword and a bow. The button of Link's sword swings its sword, too. With the other one it shoots, whatever Link has there
Fights:
    ld   hl, V_HIT              ; what it hit in the last frame: all know by now
    ld   a, [N_HIT]
    cp   [hl]
    jr   nz, .others
    xor  a
    ld   [N_HIT], a
.others:
    ld   [hl], $00
    call Stops
    ld   a, [$C137]             ; wSwordAnimationState
    cp   $03
    jr   z, .swings
    xor  a
    ld   [V_SWUNG], a
    jr   .bow
.swings:
    ld   a, [V_SWUNG]
    and  a
    jr   nz, .bow
    inc  a
    ld   [V_SWUNG], a
    ld   a, [V_TX]
    ld   d, a
    ld   a, [V_TY]
    ld   e, a
    ld   a, [V_TWAY]
    ld   b, $10
    call .hits
.bow:
    ld   a, [V_ARROW]
    and  a
    jp   z, .ready
    dec  a
    ld   c, a
    ld   b, $00
    ld   hl, $C280              ; wEntitiesStatusTable, and the types, places, directions
    add  hl, bc
    ld   a, [hl]
    and  a
    jp   z, .gone
    ld   hl, $C3A0
    add  hl, bc
    ld   a, [hl]
    and  a
    jp   nz, .gone
    ld   hl, $C380
    add  hl, bc
    ld   a, [hl]
    and  $03
    ld   e, a
    ld   hl, $C240              ; does it still go that way? (It bounces off walls: then it hits nothing any more)
    cp   $02
    jr   c, .across
    ld   hl, $C250
.across:
    add  hl, bc
    dec  a                      ; (left and up: below 0)
    cp   $02
    ld   a, [hl]
    jr   c, .back
    dec  a
    cpl
.back:
    bit  7, a
    jp   z, .gone
    ld   hl, $C200
    add  hl, bc
    ld   d, [hl]
    ld   a, e
    ld   hl, $C210
    add  hl, bc
    ld   e, [hl]
    push af
    push de
    ld   b, $00
    call .hits
    pop  de
    pop  af
    ld   b, $0A
.hits:                          ; d, e: a place, a: which way, b: how far on: what is there is hit
    and  a
    jr   z, .right
    dec  a
    jr   z, .left
    dec  a
    ld   a, e
    jr   z, .up
    add  a, b
    ld   e, a
    jr   .there
.up:
    sub  b
    ld   e, a
    jr   .there
.right:
    ld   a, d
    add  a, b
    ld   d, a
    jr   .there
.left:
    ld   a, d
    sub  b
    ld   d, a
.there:
    ld   a, d
    swap a
    and  $0F
    ld   d, a
    ld   a, e
    sub  $08
    and  $F0
    or   d
    ld   e, a
    call There
    ret  nc
    cp   SWITCH
    ret  nz
    ld   a, e
    inc  a
    ld   [V_HIT], a
    ld   [N_HIT], a
    ret
.gone:
    xor  a
    ld   [V_ARROW], a
.ready:
    call Stands                 ; (not as he jumps, falls, or comes in)
    ret  nc
    ld   a, [$C19F]             ; wDialogState, wItemUsageContext and so on: the game only reads the buttons when it goes on
    and  a
    ret  nz
    ldh  a, [$FFCC]             ; hJoypadState: $10: A, $20: B
    ld   b, a
    ld   hl, $DB01              ; wInventoryItems: on A, before it that on B
    bit  4, b
    jr   z, .notA
    ld   a, [hl]
    dec  a                      ; (1: the sword)
    jr   nz, .shoots
.notA:
    bit  5, b
    ret  z
    dec  hl
    ld   a, [hl]
    dec  a
    ret  z
.shoots:
    ldh  a, [$FF98]             ; the game puts it where Link is: so he is there for a moment
    push af
    ldh  a, [$FF99]
    push af
    ldh  a, [$FF9E]
    push af
    ld   a, [$C19B]
    push af
    ld   a, [$DBAF]             ; wCurrentBank: the game's routines come back to it
    push af
    ld   a, BANK_SELF
    ld   [$DBAF], a
    ld   a, [V_TX]
    ldh  [$FF98], a
    ld   a, [V_TY]
    ldh  [$FF99], a
    ld   a, [V_TWAY]
    ldh  [$FF9E], a
    xor  a                      ; ENTITY_ARROW
    call $142F                  ; SpawnPlayerProjectile
    jr   c, .full
    ld   a, e
    inc  a
    push af
    ldh  a, [$FF9E]
    ld   c, a
    ld   b, $00
    call $141A                  ; (its speed)
    call $27D0
    pop  af
    ld   [V_ARROW], a
    ld   a, $0A                 ; NOISE_SFX_WHOOSH
    ldh  [$FFF4], a
.full:
    pop  af
    ld   [$DBAF], a
    pop  af
    ld   [$C19B], a
    pop  af
    ldh  [$FF9E], a
    pop  af
    ldh  [$FF99], a
    pop  af
    ldh  [$FF98], a
    ret

; What enemies shoot breaks on it
Stops:
    ld   bc, $000F
.entity:
    ld   hl, $C280
    add  hl, bc
    ld   a, [hl]
    cp   $05
    jr   nz, .next
    ld   hl, $C3A0
    add  hl, bc
    ld   a, [hl]
    ld   hl, .shots
.shot:
    cp   [hl]
    jr   z, .is
    inc  hl
    bit  7, [hl]
    jr   z, .shot
.next:
    dec  c
    bit  7, c
    jr   z, .entity
    ret
.is:
    ld   hl, $C200
    add  hl, bc
    ld   d, [hl]
    ld   hl, $C210
    add  hl, bc
    ld   e, [hl]
    push bc
    ld   a, [V_TX]
    ld   b, a
    ld   a, [V_TY]
    ld   c, a
    call Touch
    pop  bc
    jr   nc, .next
    ld   hl, $C280
    add  hl, bc
    ld   [hl], b
    ld   a, $07                 ; (as on a shield)
    ldh  [$FFF2], a
    jr   .next
.shots:                         ; a rock, an arrow, a Wizrobe's and a Pairodd's shot, a Beamos' beam
    db   $0A, $0C, $22, $58, $2B, $FF

; -> a: which of LOOKS the statue has now. Keeps d, e
Looks:
    ld   a, [$C137]             ; its sword
    dec  a
    cp   $03
    jr   nc, .walks
    add  a, $02
    jr   .pose
.walks:
    ld   a, [V_STEP]            ; its legs
    swap a
    rla
    and  $01
.pose:
    ld   b, a
    ld   a, [V_TWAY]
    and  $03
    ld   c, a
    add  a, a
    add  a, a
    add  a, c
    add  a, b
    ret

; b: 0: across, 1: up and down -> a: how far Link went since the last frame, e: where he is now. Carry: too far to walk. Keeps b
Way:
    ld   a, b
    add  a, $98
    ld   c, a
    ldh  a, [c]
    ld   e, a
    ld   a, LOW(V_LX)
    add  a, b
    ld   l, a
    ld   h, HIGH(V_LX)
    ld   a, e
    sub  [hl]
    ld   d, a
    add  a, $06
    cp   $0D
    ccf
    ld   a, d
    ret

; b: as above -> a: where the statue is in its cell: 0 is the middle, up to 7, $F8-$FF before it. hl: V_TX or V_TY. Keeps b
Mine:
    ld   a, LOW(V_TX)
    add  a, b
    ld   l, a
    ld   h, HIGH(V_TX)
    ld   a, b
    dec  a
    ld   a, [hl]
    jr   z, .y
    sub  $08
.y:
    add  a, $08
    and  $0F
    sub  $08
    ret

; b: as above, c: 1 or $FF: a pixel that way -> carry: it went. Keeps b
Move:
    call Mine
    ld   d, a
    and  a
    jr   z, .check
    xor  c                      ; back to the middle of its cell: always
    bit  7, a
    jr   nz, .room
.check:
    push bc
    ld   a, b                   ; the cell there
    and  a
    ld   a, c
    jr   z, .across
    swap a                      ; ($10 or $FF)
    and  $F0
.across:
    ld   d, a
    ld   a, [V_TWIN]
    add  a, d
    ld   e, a
    push de
    call Open
    pop  de
    pop  bc
    ret  nc
    push bc                     ; it is half in front of the one beside that, too?
    push de
    ld   a, b
    xor  $01
    ld   b, a
    call Mine
    pop  de
    ld   c, a
    add  a, $04
    cp   $09
    jr   c, .straight
    ld   a, b                   ; (b: the other way now)
    and  a
    ld   b, $01
    jr   z, .side
    ld   b, $10
.side:
    bit  7, c
    jr   z, .plus
    xor  a
    sub  b
    ld   b, a
.plus:
    ld   a, e
    add  a, b
    ld   e, a
    call Open
    jr   c, .straight
    pop  bc
    ret
.straight:
    pop  bc
.room:
    ld   a, [V_TX]              ; is Link in its way?
    ld   d, a
    ld   a, [V_TY]
    ld   e, a
    push bc
    call Touch.link
    pop  bc
    jr   c, .goes
    ld   a, b
    and  a
    jr   nz, .down
    ld   a, d
    add  a, c
    ld   d, a
    jr   .there
.down:
    ld   a, e
    add  a, c
    ld   e, a
.there:
    push bc
    call Touch.link
    pop  bc
    ccf
    ret  nc
.goes:
    push bc
    call Mine
    pop  bc
    ld   a, [hl]
    add  a, c
    ld   [hl], a
    ld   hl, V_STEP
    inc  [hl]
    push bc
    call Cell
    pop  bc
    scf
    ret

; The cell of its middle: that one counts for buttons
Cell:
    ld   a, [V_TX]
    swap a
    and  $0F
    ld   d, a
    ld   a, [V_TY]
    sub  $08
    and  $F0
    or   d
    ld   d, a
    ld   a, [V_TWIN]
    cp   d
    ret  z
    ld   e, a
    push de
    call There                  ; (nothing is drawn: it is a sprite)
    cp   TWIN
    jr   nz, .left
    call Lift
    ld   b, a
    call There
    ld   [hl], b
.left:
    pop  de
    ld   e, d
    ld   a, e
    ld   [V_TWIN], a
    call Cover
    call There
    ld   [hl], TWIN
    ret

; b, c: a place, d, e: another one -> carry: two bodies there touch. Keeps all but a, h
Touch:
    ld   a, b
    sub  d
    add  a, $0D
    cp   $1B
    ret  nc
    ld   a, c
    sub  e
    add  a, $0D
    cp   $1B
    ret
.link:                          ; (with Link's)
    ldh  a, [$FF98]
    ld   b, a
    ldh  a, [$FF99]
    ld   c, a
    jr   Touch

; Link can't walk through it
Bump:
    ld   a, [V_TX]
    ld   d, a
    ld   a, [V_TY]
    ld   e, a
    call Touch.link
    ret  nc
    ld   a, [V_LX]
    ld   b, a
    call Touch
    jr   nc, .across
    ldh  a, [$FF98]
    ld   b, a
    ld   a, [V_LY]
    ld   c, a
    call Touch
    jr   nc, .down
    ld   a, [V_LX]
    ld   b, a
    call Touch
    ret  c                      ; (he was in it: he can get out)
.across:
    ld   a, b
    ldh  [$FF98], a
    ldh  [$FF9F], a
.down:
    ld   a, c
    ldh  [$FF99], a
    ldh  [$FFA0], a
    ret

; ---- Their pictures. An entity in the room's corner calls this (it moves as the room comes in)
Draw:
    ld   a, [$DBAF]             ; wCurrentBank: the game's routines come back to it
    push af
    ld   a, BANK_SELF
    ld   [$DBAF], a
    call $27D0
    ldh  a, [$FFEE]             ; hActiveEntityPosX, hActiveEntityVisualPosY
    ld   [P_AT], a
    push af
    ldh  a, [$FFEC]
    ld   [P_AT + 1], a
    push af
    push bc
    xor  a
    ldh  [$FFF1], a
    ldh  [$FFED], a
    call .crystals
    ld   a, [V_ICE]
    ld   hl, V_FALL
    or   [hl]
    jr   z, .noIce
    ld   hl, V_X
    ld   de, .ice
    ld   a, [V_KIND]
    cp   ICE_BLOCK
    jr   z, .isIce
    ld   de, .stone
    cp   PUSH_BLOCK
    jr   nz, .noStone
    ld   a, [V_FALL]
    and  a
    jr   z, .isIce
    ld   de, .falls
    jr   .isIce
.noStone:
    ld   de, .part
.isIce:
    call .show
.noIce:
    ld   a, [V_TWIN]
    inc  a
    jr   z, .noTwin
    call Looks
    ld   b, a
    call HasPictures
    jr   z, .itsOwn
    ld   b, $14                 ; (another core: as Link looks now)
.itsOwn:
    ld   a, b
    swap a                      ; 16 bytes each
    ld   c, a
    and  $0F
    add  a, HIGH(LOOKS)
    ld   d, a
    ld   a, c
    and  $F0
    ld   e, a
    push de
    ld   hl, V_TX
    call .place
    pop  hl
    ld   c, $04
    call $3CE6                  ; RenderActiveEntitySpritesRect
.noTwin:
    ld   a, [V_THIEF]
    cp   $01
    jr   nz, .noThief
    ld   hl, V_TPX
    ld   de, .thief
    call .show
.noThief:
    pop  bc
    pop  af
    ldh  [$FFEC], a
    pop  af
    ldh  [$FFEE], a
    pop  af
    ld   [$DBAF], a
    ret
; Each crystal: a blue one, and red as it was hit (or still has to be). With many: every other one in each frame
.crystals:
    ld   hl, OBJECTS
    ld   b, $00
.crystal:
    ld   a, [hl]
    ld   de, .blue
    cp   BALL
    jr   z, .one
    ld   de, .red
    cp   SWITCH
    jr   nz, .next
.one:
    inc  b
    push hl
    push bc
    ld   a, [V_MANY]
    cp   $07
    jr   c, .all
    ld   a, [P_COUNT]
    xor  b
    rra
    jr   c, .not
.all:
    ld   a, l
    sub  LOW(OBJECTS)
    call Place
    ld   h, b
    ld   l, c
    ld   a, [P_AT]
    add  a, h
    sub  $08
    ldh  [$FFEE], a
    ld   a, [P_AT + 1]
    add  a, l
    sub  $10
    ldh  [$FFEC], a
    call .draw
.not:
    pop  bc
    pop  hl
.next:
    inc  l
    ld   a, l
    cp   LOW(OBJECTS) + $7A
    jr   nz, .crystal
    ld   a, b
    ld   [V_MANY], a
    ret
.blue:
    db   $%(crystal)02X, $0B, $%(crystal)02X, $2B
.red:
    db   $%(crystal)02X, $0A, $%(crystal)02X, $2A
.show:                          ; hl: where, de: its two halves, for LoZR's core and for others
    call .place
    call HasPictures
    jr   z, .draw
    ld   hl, $0004
    add  hl, de
    ld   d, h
    ld   e, l
.draw:
    ld   bc, $0000
    ld   a, [$C123]             ; wActiveEntityIndex
    ld   c, a
    jp   $3BC0                  ; RenderActiveEntitySpritesPair
.place:                         ; the entity is there then. (P_AT: where it was: the corner)
    ld   a, [P_AT]
    ld   b, a
    ld   a, [hl+]
    sub  $08
    add  a, b
    ldh  [$FFEE], a
    ld   a, [P_AT + 1]
    ld   b, a
    ld   a, [hl]
    sub  $10
    add  a, b
    ldh  [$FFEC], a
    ret
.thief:
    db   $F2, $1A, $F4, $1A, $36, $02, $36, $22
.stone:                         ; (the game's own)
    db   $F8, $17, $FA, $17, $F8, $17, $FA, $17
.falls:
    db   $F2, $0F, $F2, $2F, $36, $03, $36, $23
.part:
    db   $%(ice_sprite)02X, $1C, $FE, $1C, $36, $03, $36, $23
.ice:
    db   $%(ice_sprite)02X, $1B, $%(ice_sprite)02X, $3B, $36, $03, $36, $23

; a: an object, e: a cell -> it is there, on the screen, too (as patches/roomrules.py Put)
Put:
    ld   c, a
    ld   a, e
    and  $0F
    swap a
    ldh  [$FFCE], a             ; hIntersectedObjectLeft, Top
    ld   a, e
    and  $F0
    ldh  [$FFCD], a
    ld   a, e
    add  a, LOW(OBJECTS)
    ld   l, a
    ld   h, HIGH(OBJECTS)
    ld   [hl], c
    ld   a, c
    ld   [$DDD8], a
    ld   l, c
    ld   h, $00
    add  hl, hl
    add  hl, hl
    ld   de, TILES
    add  hl, de
    push hl
    call $2887                  ; its BG address: hIntersectedObjectBGAddressHigh, Low
    ld   a, [$D600]             ; wDrawCommandsSize
    ld   e, a
    ld   d, $00
    ld   hl, $D601              ; wDrawCommand
    add  hl, de
    add  a, $0A
    ld   [$D600], a
    pop  de
    ld   c, $00
.half:
    ldh  a, [$FFCF]
    ld   [hl+], a
    ldh  a, [$FFD0]
    add  a, c
    ld   [hl+], a
    ld   a, $81
    ld   [hl+], a
    ld   a, [de]
    ld   [hl+], a
    inc  de
    inc  de
    ld   a, [de]
    ld   [hl+], a
    dec  de
    inc  c
    ld   a, c
    cp   $02
    jr   nz, .half
    ld   [hl], $00
    ld   a, BANK_SELF
    jp   $091D                  ; (its colors)

; -> z: a core that takes them from the ROM
HasPictures:
    ldh  a, [$FF7E]
    cp   $5A
    ret  nz
    ldh  a, [$FF7A]
    cp   $01
    ret
#IF MINIGAMES
; a: a set of a minigame's pictures, $40 to $FF: from $80 and from $C0 on they are in the next banks -> [hl]: the high byte of where it is, [hl + 1]: its bank. hl: there
GameSet:
    ld   [hl], a
    rlca
    rlca
    and  $03
    add  a, GAMES_BANK - 1
    push af
    ld   a, [hl]
    and  $3F
    or   $40
    ld   [hl+], a
    pop  af
    ld   [hl], a
    ret
#ENDIF
; Where they are. (In each frame: a state from another core does not know)
Pictures:
    call HasPictures
    ret  nz
#IF ROM_TILES
    ldh  a, [$FFF7]             ; hMapId: each floor has its own beams, then come the others
    and  $07
    ld   hl, SETS
    ld   de, SET_SIZE
    inc  a
    jr   .map2
.map:
    add  hl, de
.map2:
    dec  a
    jr   nz, .map
    ld   d, h
    ld   e, l
    ld   hl, $DDB0              ; the core's parameters
    ld   a, e
    ld   [hl+], a
    ld   a, d
    ld   [hl+], a
    ld   a, SETS_BANK
    ld   [hl+], a
    ld   a, $%(first)02X
    ld   [hl+], a
    ld   a, $%(count)02X
    ld   [hl+], a
    xor  a
    ld   [hl+], a
    call $27D0                  ; EnableSRAM
    call SongPictures
    jr   nc, .noSong
    ld   [hl+], a
    ld   [hl], STATUE_BANK
    jp   .send
.noSong:
#IF MINIGAMES
    call GamePictures
    jr   nc, .noGame
    call GameSet
    jp   .send
.noGame:
#ENDIF
    ld   a, [$DBA5]             ; wIsIndoor
    and  a
    jp   z, .outside
#IF ROOM_PIECES
    ld   a, [C_ON]
    cp   $02
    ld   a, HIGH($%(sprites)04X)
    jp   z, .inside
    ldh  a, [$%(own_map)04X]    ; the statue has its own, each with what it looks like now
    cp   $%(drawn_map)02X
    jp   c, .noTwin
    ld   a, [R_ON]
    cp   $5A
    jp   nz, .noTwin
    ld   a, [R_FLAGS]
    bit  4, a
    jp   z, .noTwin
    ld   a, [V_FALL]            ; (a block that falls gets smaller)
    and  a
    jr   z, .noFall
    dec  a
    rra
    rra
    rra
    and  $03
    add  a, HIGH(PART_SETS) + 7
    ld   [hl+], a
    ld   [hl], STATUE_BANK
    jr   .send
.noFall:
    ld   a, [V_ICE]             ; (a part of the picture that moves)
    and  a
    jr   z, .noPart
    ld   a, [V_KIND]
    sub  PICTURE
    cp   $04
    jr   nc, .noPart
    add  a, HIGH(PART_SETS)
    ld   [hl+], a
    ld   [hl], STATUE_BANK
    jr   .send
.noPart:
    ld   a, [V_THIEF]
    dec  a
    jr   nz, .noThief
    ld   a, [V_STUCK]
    and  a
    ld   b, $02
    jr   nz, .thief
    ld   a, [V_TLEFT]           ; (its feet)
    rra
    rra
    rra
    and  $01
    ld   b, a
.thief:
    ld   a, b
    add  a, HIGH(PART_SETS) + 4
    ld   [hl+], a
    ld   [hl], STATUE_BANK
    jr   .send
.noThief:
    ld   a, [V_TWIN]
    inc  a
    jp   z, .noTwin
    push hl
    call Looks
    ld   c, a
    ld   b, $00
    ld   hl, LOOKS_AT
    add  hl, bc
    ld   a, [hl]
    pop  hl
    ld   [hl+], a
    ld   [hl], STATUE_BANK
    jr   .send
.noTwin:
#ENDIF
    ld   a, HIGH($%(sprites)04X) + 5
    jp   .inside
.outside:
    ld   a, HIGH($%(sprites)04X)
    inc  a
#IF RAFT_ITEM
    ld   b, a
    ld   a, [N_RIDE]            ; on the raft: it bobs, and lies as he looks
    dec  a
    ld   a, b
    jp   nz, .inside
    ldh  a, [$FFE7]             ; hFrameCounter
    swap a
    and  $01
    add  a, b
    ld   b, a
    ldh  a, [$FF9E]             ; hLinkDirection: right, left, up, down
    bit  1, a
    ld   a, b
    jp   nz, .inside
    add  a, $02
#ENDIF
.inside:
    ld   [hl+], a
    ld   [hl], $%(sprite_bank)02X
.send:
#ELSE
    ld   hl, $DDB0              ; only those of songs
    ld   b, $06
    xor  a
.none:
    ld   [hl+], a
    dec  b
    jr   nz, .none
    call $27D0
    call SongPictures
    ld   [hl], a
    inc  hl
    ld   a, STATUE_BANK
    jr   c, .song
#IF MINIGAMES
    dec  hl
    call GamePictures
    jr   nc, .noGame2
    call GameSet
    ld   a, [hl]
    jr   .song
.noGame2:
    ld   [hl], a
    inc  hl
#ENDIF
    xor  a
.song:
    ld   [hl], a
#ENDIF
    ld   a, 20
    ldh  [$FF7F], a
    ret

; ---- As a dungeon's tiles load, the screen is off
LoadArt:
    call HasPictures
    ret  z
    ld   bc, $%(sets_bank)02X00
; b: a bank, c: the low byte of an address at its start: what is there runs. Changes all
Far:
    ld   a, [$DE04]
    push af
    ld   hl, $DE01              ; Farcall
    ld   a, b
    ld   [hl+], a
    ld   a, $40
    ld   [hl+], a
    ld   a, c
    ld   [hl+], a
    ld   [hl], BANK_SELF
    call $0BD7
    pop  af
    ld   [$DE04], a
    ret
"""


def wanted():
    """Does the seed have a room with one of them?"""
    import ownrooms
    return any(ownrooms.drawingOf(name) and ownrooms.drawingOf(name).pieces() for name in ownrooms.names)


def tiles(number):
    return bytes(tile for tile, _ in pieceart.pool().objects[number])


def _floorOf(rom, map_nr):
    """The floor of this dungeon, as 16 rows"""
    from patches import ownrooms
    from patches.roomrules import FOR_METATILES
    from roomInfo import RoomInfo
    info = RoomInfo(rom, ownrooms.SLOTS[2 if map_nr >= 6 else 1][0], map_nr, False)
    sheet, rows = info.getTileset(0x04), []
    for y in range(16):
        row = ""
        for x in (0, 1):
            bank, at = sheet[rom.banks[FOR_METATILES[0]][FOR_METATILES[1] + roomdraw.FLOOR * 4 + y // 8 * 2 + x]]
            low, high = rom.banks[bank][(at & 0x3FFF) + y % 8 * 2:][:2]
            row += "".join(str(low >> 7 - n & 1 | (high >> 7 - n & 1) << 1) for n in range(8))
        rows.append(row)
    return rows


def addArt(rom, pieces=True):
    """pieces: False: only for the new items"""
    bank, pool = rom.banks[SETS_BANK], pieceart.pool()
    code = binascii.unhexlify(ASM("""
        ld   a, $01
        ldh  [$FF4F], a             ; rVBK
        ldh  a, [$FFF7]             ; hMapId
        and  $07
        ld   hl, $%04X
        ld   bc, $%04X
        inc  a
        jr   map2
    map:
        add  hl, bc
    map2:
        dec  a
        jr   nz, map
        ld   de, $%04X
        ld   bc, $%04X
        call $2914                  ; CopyData
        xor  a
        ldh  [$FF4F], a
        ret
    """ % (SETS + (pieceart.FIRST_TILE - pieceart.MORE_TILES) * 16, SET_SIZE, VRAM, min(pieceart.LOADED * 16, len(pool.tiles) * 16)), 0x4000))
    bank[:len(code)] = code
    for map_nr in range(8):
        data, at = pool.data(pool.overFloor(_floorOf(rom, map_nr)) if pieces else bytes(len(pool.OVER_FLOOR) * 0x40)), SETS - 0x4000 + map_nr * SET_SIZE
        assert len(data) <= SET_SIZE and at + SET_SIZE <= 0x4000
        bank[at:at + len(data)] = data
    inside, outside, other = pool.spriteData()
    data = inside + b"".join(raft + outside[0x60:] for raft in pool.raft(rom)) + other
    rom.banks[banks.NEW_ITEMS][SPRITES - 0x4000:SPRITES - 0x4000 + len(data)] = data
    if pieces:
        _addStatue(rom, other)
    _addSongs(rom, other)


def _addStatue(rom, others):
    """Its pictures (with the others, where these are not in its place), and its sprites for each way it can look"""
    here, statue, sets, pool = rom.banks[BANK], rom.banks[banks.ROOM_STATUE], [], pieceart.pool()
    for way in range(4):  # right, left, up, down
        for pose in range(5):
            sprites, body, sword = pieceart.statueLook(rom, way, pose)
            data = bytearray(others)
            for slot, tiles in zip(pieceart.STATUE_SLOTS, (body[:32], body[32:], *sword)):
                data[(slot - pieceart.SPRITE_TILE) * 16:(slot - pieceart.SPRITE_TILE) * 16 + 32] = tiles
            if data not in sets:
                sets.append(data)
            n = way * 5 + pose
            here[LOOKS - 0x4000 + n * 16:LOOKS - 0x4000 + n * 16 + 16] = sprites
            here[LOOKS - 0x4000 + 336 + n] = (STATUE_SETS >> 8) + sets.index(data)
    here[LOOKS - 0x4000 + 320:LOOKS - 0x4000 + 336] = bytes((0, 0, 0, 4, 0, 8, 2, 4, 0, 0, 0xFF, 0, 0, 0, 0xFF, 0))
    at = STATUE_SETS - 0x4000
    assert STATUE_SETS + len(sets) * 0x100 <= PART_SETS
    statue[at:at + len(sets) * 0x100] = b"".join(sets)
    for n, number in enumerate(roomdraw.PICTURE):  # the parts of the sliding picture, as they move
        rows, data = [row.translate({ord("0"): "3", ord("1"): "3", ord("3"): "1"}) for row in puzzleart.LOOKS[number][0]], bytearray(others)
        for slot, left in ((pool.sprites["ice block"], 0), (0xFE, 8)):
            at = (slot - pieceart.SPRITE_TILE) * 16
            data[at:at + 32] = pieceart.tileBytes([row[left:left + 8] for row in rows])
        statue[PART_SETS - 0x4000 + n * 0x100:PART_SETS - 0x4000 + n * 0x100 + 0x100] = data
    wide = lambda art: [row * 2 for row in art.replace(".", "0").split()]
    for n, size in enumerate((6, 10, 14), 7):  # blocks that fall: a stone one and an ice block
        data = bytearray(others)
        stone = [row[:8] + row[:8][::-1] for row in wide(pieceart.BLOCK_SPRITE.translate({ord("1"): "3", ord("3"): "1"}))]
        for slot, rows in ((0xF2, stone), (pool.sprites["ice block"], pieceart.iceSprite())):
            at = (slot - pieceart.SPRITE_TILE) * 16
            data[at:at + 32] = pieceart.tileBytes(puzzleart.shrunk(rows, size))
        statue[PART_SETS - 0x4000 + n * 0x100:PART_SETS - 0x4000 + n * 0x100 + 0x100] = data
    for n, rows in enumerate(puzzleart.THIEF, 4):
        data = bytearray(others)
        for slot, left in zip(pieceart.STATUE_SLOTS, (0, 8)):
            at = (slot - pieceart.SPRITE_TILE) * 16
            data[at:at + 32] = pieceart.tileBytes([row[left:left + 8] for row in rows])
        statue[PART_SETS - 0x4000 + n * 0x100:PART_SETS - 0x4000 + n * 0x100 + 0x100] = data


def _addSongs(rom, others):
    """The round buttons for A and for B, with each picture of the thief"""
    for letter, pictures in enumerate(roomsongs.buttons()):
        for n, rows in enumerate(puzzleart.THIEF):
            data = bytearray(others)
            for tile, half in (*zip(pieceart.STATUE_SLOTS, ([row[left:left + 8] for row in rows] for left in (0, 8))), *pictures.items()):
                data[(tile - pieceart.SPRITE_TILE) * 16:(tile - pieceart.SPRITE_TILE) * 16 + 32] = pieceart.tileBytes(half)
            at = PART_SETS - 0x4000 + (10 + letter * 3 + n) * 0x100
            rom.banks[banks.ROOM_STATUE][at:at + 0x100] = data


def tileAt(number, map_nr):
    """(bank, where in it) of this tile: one of the video memory's bank 1"""
    return SETS_BANK, SETS - 0x4000 + map_nr * SET_SIZE + (number - pieceart.MORE_TILES) * 16


def isPiece(number):
    return number in SOLID or number in pieceart.EXTRA and pieceart.EXTRA[number][0] != "floor"


def addColors(rom):
    """The attributes of each, in each dungeon"""
    from patches import bossdoors, ownrooms, stairs
    from roomEditor import INDOOR_MACROS
    taken = {stairs.STAIRS_UP, *(number for pair in bossdoors.NIGHTMARE_DOORS for number in pair), *(tile for some in INDOOR_MACROS.values() for _, _, tile in some)}
    assert not taken.intersection(SOLID), "a dungeon has one of these objects"
    from roomInfo import RoomInfo
    for map_nr in range(8):
        info = RoomInfo(rom, ownrooms.SLOTS[2 if map_nr >= 6 else 1][0], map_nr, False)
        attributes, start = rom.banks[info.attribute_bank], info.attribute_addr & 0x3FFF
        for number, those in pieceart.pool().objects.items():
            if number in pieceart.EXTRA:  # (patches/roomrules.py drawnLists)
                continue
            like = pieceart.LIKE.get(number, pieceart.OTHERS_LIKE) if number != roomdraw.CART or map_nr not in pieceart.STONE_CARTS else pieceart.OTHERS_LIKE
            attributes[start + number * 4:start + number * 4 + 4] = bytes(attributes[start + like * 4 + n] & 0x07 | flip | bossdoors.VRAM1 | bossdoors.MARK for n, (_, flip) in enumerate(those))


def tileColors():
    """For patches/tilecolors.py: the light is as bright in each dungeon"""
    from patches import bossdoors
    from patches.tilecolors import OWN
    bright, edge = (r | g << 5 | b << 10 for r, g, b in pieceart.BEAM_COLORS)
    found = {}
    for number in (*roomdraw.BEAMS, *roomdraw.PIT_BEAMS):
        for tile, _ in pieceart.pool().objects[number]:
            found[tile, 0x80 | bossdoors.VRAM1] = (OWN, OWN, OWN, bright) if number in roomdraw.BEAMS else (bright, edge, OWN, 0)
    for number, colors in {roomdraw.ICE_BLOCK: pieceart.ICE_BLOCK_COLORS, **pieceart.WARP_COLORS}.items():
        for tile, _ in pieceart.pool().objects[number]:
            found[tile, 0x80 | bossdoors.VRAM1] = tuple(r | g << 5 | b << 10 for r, g, b in colors)
    for some, colors in puzzleart.OWN_COLORS:
        for tile in {tile for number in some for tile, _ in pieceart.pool().objects[number]}:
            found[tile, 0x80 | bossdoors.VRAM1] = tuple(OWN if color is None else color[0] | color[1] << 5 | color[2] << 10 for color in colors)
    # what this seed's rooms have comes first: with many other things that have colors there is no space for all
    import ownrooms
    drawings = [ownrooms.drawingOf(name) for name in ownrooms.names if ownrooms.drawingOf(name)]
    there = {number for drawing in drawings for number in drawing.tiles}
    if there & set(roomdraw.LIGHTS):
        there |= {*roomdraw.BEAMS, *roomdraw.PIT_BEAMS}
    first = {tile for number in there if number in pieceart.pool().objects for tile, _ in pieceart.pool().objects[number]}
    found = dict(sorted(found.items(), key=lambda kv: kv[0][0] not in first))
    return {number: found for number in range(8)}


def addPictures(rom):
    """The bank, in a seed that only has the new items (patches/newitems.py)"""
    addCode(rom)
    addArt(rom, pieces=False)


def addCode(rom):
    from patches import ownrooms
    from patches.roomrules import PHYSICS
    from patches import newitems
    names = {"bank": BANK, "crystal": puzzleart.CRYSTAL_TILE, "looks": LOOKS, "statue_bank": banks.ROOM_STATUE, "part_sets": PART_SETS, "drawn_map": DRAWN_MAP, "pressed": roomdraw.PRESSED, "more": MORE, "ice_block": roomdraw.ICE_BLOCK, "warps": ", ".join(map(str, roomdraw.WARPS)), "twin": roomdraw.TWIN, "free": ", ".join(map(str, roomdraw.FREE)), "ice_sprite": pieceart.pool().sprites["ice block"], "platform": newitems.PLATFORM, "hit": newitems.HIT, "ride": newitems.STATE, "sprite_bank": banks.NEW_ITEMS, "tiles": TILES, "kind": KIND >> 8, "pass": PASS >> 8, "state": STATE, "floor": roomdraw.FLOOR, "block": roomdraw.BLOCK, "push": roomdraw.PUSH_BLOCK, "mirror": roomdraw.MIRROR_SLASH,
             "turn_slash": roomdraw.TURN_SLASH, "turn_back": roomdraw.TURN_BACK, "sun": roomdraw.SUN, "sun_lit": roomdraw.SUN_LIT, "beam": roomdraw.BEAMS[0], "pit_beam": roomdraw.PIT_BEAMS[0],
             "light_down": roomdraw.LIGHT_DOWN, "light_up": roomdraw.LIGHT_UP, "light_left": roomdraw.LIGHT_LEFT, "light_right": roomdraw.LIGHT_RIGHT,
             "flags": FLAGS >> 8, "ends": ENDS >> 8, "solid": SOLIDS >> 8, "points": roomdraw.POINTS["ES"], "station": roomdraw.STATION, "cart": roomdraw.CART, "balls": BALLS, "ball": roomdraw.BALL, "ball_hit": roomdraw.SWITCH, "own_map": 0xFF00 | ownrooms.HRAM & 0xFF, "sets": SETS, "sets_bank": SETS_BANK, "set_size": SET_SIZE, "vram": VRAM, "sprites": SPRITES, "first": pieceart.MORE_TILES, "count": 0x100 - pieceart.MORE_TILES}
    asm = Assembler()
    asm.process((CODE_ASM.replace("\n    jp   Frame ", roompuzzles.CONSTANTS + roomsongs.CONSTANTS + "\n    jp   Frame ", 1) + roompuzzles.CODE_ASM + roomsongs.CODE_ASM) % {**names, **roompuzzles.names(), **roomsongs.names(rom)}, base_address=CODE, bank=BANK)
    asm.link()
    code, bank = list(asm.getSections())[0].data, rom.banks[BANK]
    assert not any(bank) and CODE + len(code) <= FLAGS, len(code)
    bank[0:len(code)] = code


def addPieces(rom):
    """Its bank"""
    for room, here in rom.own_rooms.items():  # (Link falls to the room with the next number)
        part = here.part()
        assert not part or roomdraw.HOLE not in part.tiles or rom.own_rooms[room + 1].part().drawing is part.drawing and rom.own_rooms[room + 1].part().n == part.n + 1
    from patches import ownrooms
    from patches.roomrules import PHYSICS
    addCode(rom)
    bank = rom.banks[BANK]
    for number in (roomdraw.FLOOR, *roomdraw.BEAMS):
        bank[KIND - 0x4000 + number] = roomdraw.FLOOR
    for number in (roomdraw.PITS[0], *roomdraw.PIT_BEAMS):
        bank[KIND - 0x4000 + number] = roomdraw.PITS[0]
    for number in (roomdraw.SUN, roomdraw.SUN_LIT):
        bank[KIND - 0x4000 + number] = roomdraw.SUN
        bank[PASS - 0x4000 + number] = 2
    for number in (*roomdraw.SEEN_THROUGH, roomdraw.ICE_BLOCK):
        bank[PASS - 0x4000 + number] = 1
    sides = {"E": 1, "W": 2, "N": 4, "S": 8}
    for ends, number in (*roomdraw.TRACKS.items(), *roomdraw.POINTS.items()):
        bank[ENDS - 0x4000 + number] = sum(sides[side] for side in ends)
    bank[ENDS - 0x4000 + roomdraw.STATION] = 0x8F
    addArt(rom)
    _addWarps(rom)
    at, lists = BALL_LISTS, {}
    for room, here in rom.own_rooms.items():
        part = here.part()
        balls = [(ball, cells) for ball, cells in part.drawing.balls.items() if part.has(ball)] if part else ()
        if balls:
            data = b"".join(bytes((cellOf(part.local(ball)), len(cells), *(cellOf(part.local(cell)) for cell in cells))) for ball, cells in balls) + b"\xFF"
            if data not in lists:
                assert at + len(data) <= TILES, "too many crystal balls"
                bank[at - 0x4000:at - 0x4000 + len(data)] = data
                lists[data] = at
                at += len(data)
            place = BALLS - 0x4000 + (room - ownrooms.FIRST) * 2
            bank[place:place + 2] = lists[data].to_bytes(2, "little")


def _addWarps(rom):
    """Where each drawn room has its warp tiles, and the code that gets them (LoadMore)"""
    bank, at, lists = rom.banks[banks.ROOM_STATUE], WARP_LISTS + 0x200, {}
    code = binascii.unhexlify(ASM("""
        ldh  a, [$%04X]
        ld   l, a
        ld   h, $00
        add  hl, hl
        ld   de, $%04X
        add  hl, de
        ld   a, [hl+]
        ld   h, [hl]
        ld   l, a
        or   h
        ret  z
        ld   de, $%04X
    next:
        ld   a, [hl]
        ld   [de], a
        inc  a
        jr   z, order
        ld   b, $05
    byte:
        ld   a, [hl+]
        ld   [de], a
        inc  de
        dec  b
        jr   nz, byte
        jr   next
    order:
        inc  hl
        ld   de, $%04X
    cell:
        ld   a, [hl+]
        ld   [de], a
        inc  de
        inc  a
        jr   nz, cell
        ld   de, $%04X
        ld   b, $04
    part:
        ld   a, [hl+]
        ld   [de], a
        inc  de
        dec  b
        jr   nz, part
        ld   de, $%04X
        song:
        ld   a, [hl+]
        ld   [de], a
        inc  e
        cp   $FF
        jr   nz, song
        ld   a, [$D475]             ; he falls: to where the hole at $D404, $D405 (wWarp0DestinationX, Y) leads
        and  a
        ret  z
        ld   a, [$D404]
        swap a
        and  $0F
        ld   b, a
        ld   a, [$D405]
        sub  $08
        and  $F0
        or   b
        ld   b, a
    hole:
        ld   a, [hl+]
        cp   $FF
        ret  z
        cp   b
        ld   a, [hl+]
        jr   nz, hole
        ld   b, a
        swap a
        and  $F0
        add  a, $08
        ldh  [$FF98], a             ; hLinkPositionX, hLinkFinalPositionX, and Y
        ldh  [$FF9F], a
        ld   a, b
        and  $F0
        add  a, $10
        ldh  [$FF99], a
        ldh  [$FFA0], a
        ret
    """ % (ownrooms_.HRAM + 1, WARP_LISTS, MORE + 48, MORE + roompuzzles.MORE + 9, MORE + roompuzzles.MORE + 19, roomsongs.STATE + 0x20), 0x4000))
    bank[:len(code)] = code
    for room, here in rom.own_rooms.items():
        part = here.part()
        data = b"".join(_warp(part, cell) for cell in part.drawing.warps if part.has(cell)) if part else b""
        picture = [cell for rule in part.drawing.rules if rule.when == "F" for cell in rule.cells if part.has(cell)] if part else []
        order = [cell for rule in part.drawing.rules if rule.when == "C" for cell in rule.cells if part.has(cell)] if part else []
        lands = [(hole, spot) for hole, spot in part.drawing.lands.items() if part.has(spot)] if part else []
        songs = roomsongs.data(part, cellOf)
        if data or order or picture or lands or len(songs) > 1:
            data += b"\xFF" + bytes(cellOf(part.local(cell)) for cell in order) + b"\xFF" + (bytes(cellOf(part.local(cell)) for cell in picture) or b"\xFF" * 4) + songs + bytes(cell for hole, spot in lands for cell in (part.drawing.number(hole) % 100 // 10 * 16 + part.drawing.number(hole) % 10, cellOf(part.local(spot)))) + b"\xFF"
            if data not in lists:
                assert at + len(data) <= WARP_LISTS_TO, "too many warp tiles"
                bank[at - 0x4000:at - 0x4000 + len(data)] = data
                lists[data] = at
                at += len(data)
            bank[WARP_LISTS - 0x4000 + (room & 0xFF) * 2:WARP_LISTS - 0x4000 + (room & 0xFF) * 2 + 2] = lists[data].to_bytes(2, "little")


def _warp(part, cell):
    """What V_WARPS has for this cell"""
    drawing = part.drawing
    return bytes((cellOf(part.local(cell)), cellOf(part.local(drawing.warps[cell])), drawing.tiles[cell], 1 << roomdraw.WARPS.index(drawing.tiles[cell]), 1))


def cellOf(cell):
    return cell // 10 << 4 | cell % 10


def addLists(rom, tiles, colors, solids):
    """Once patches/roomrules.py finish made its bank, for all the rooms of the game: one more for those that players drew (drawnLists)"""
    from patches.crossed import _stub
    from patches.roomrules import NEW_LIST, PHYSICS
    drawn = rom.banks[banks.DRAWN_TILES]
    drawn[:] = rom.banks[0x08]
    drawn[NEW_LIST - 0x4000:NEW_LIST - 0x4000 + 0x400] = tiles
    drawn[PHYSICS:PHYSICS + 0x100] = solids
    for map_nr, those in enumerate(colors):
        rom.banks[banks.DRAWN_COLORS][map_nr * 0x400:map_nr * 0x400 + 0x400] = those
    if wanted():
        rom.banks[BANK][TILES - 0x4000:TILES - 0x4000 + 0x400] = tiles
        rom.banks[BANK][SOLIDS - 0x4000:SOLIDS - 0x4000 + 0x100] = solids
        rom.banks[BANK][FLAGS - 0x4000:FLAGS - 0x4000 + 0x100] = bytes((solids[n] == 0) | (n in roomdraw.THIEF_GOES) << 1 | (n in roomdraw.TOPS) << 2 for n in range(0x100))
    assert banks.DRAWN_TILES == banks.OBJECT_TILES + 1 and DRAWN_MAP == ownrooms_.mapOf(0x501)
    # hOwnMap says it
    _stub(rom, 0x00, SWITCH_STUB, "ldh a, [$%04X]\njp $%04X" % (ownrooms_.HRAM, SWITCH_STUB_2 + 2))
    rom.patch(0x00, SWITCH_STUB_2, "00" * 9, ASM("jr over\ncp $%02X\nsbc a, a\njp $%04X\nnop\nover:" % (DRAWN_MAP, SWITCH + 9), SWITCH_STUB_2))
    rom.patch(0x00, SWITCH, "FAA5DBA720043E1A18023E08EA0021C9", ASM("ld a, [$DBA5]\nand a\njp nz, $%04X\nld a, $%02X\nadd a, $%02X\nld [$2100], a\nret" % (SWITCH_STUB, 0x1A - banks.DRAWN_TILES & 0xFF, banks.DRAWN_TILES)), fill_nop=True)
    rom.patch(0x00, GET_PHYSICS, "3E08EA002121D44AF0F7FEFF200321D44B197EC9", ASM("""
        ld   hl, $4AD4
        ldh  a, [$FFF7]
        inc  a
        jr   nz, no
        inc  h
    no:
        call $%04X
        add  hl, de
        ld   a, [hl]
        ret
    """ % SWITCH_STUB, GET_PHYSICS), fill_nop=True)
    # GetBGAttributesAddressForObject (1A:6630)
    _stub(rom, 0x1A, COLORS_STUB, """
        add  hl, bc
        ld   c, [hl]
        inc  hl
        ld   b, [hl]
        ld   a, [$DBA5]
        and  a
        jr   z, game
        ldh  a, [$%04X]
        cp   $%02X
        jr   c, game
        ld   a, $%02X
        ldh  [$FFDF], a
        ldh  a, [$FFF7]
        add  a, a
        add  a, a
        add  a, $40
        ld   b, a
        ld   c, $00
    game:
        push bc
        pop  hl
        jp   $6636
    """ % (ownrooms_.HRAM, DRAWN_MAP, banks.DRAWN_COLORS))
    rom.patch(0x1A, 0x2630, "094E2346C5E1", ASM("jp $%04X" % COLORS_STUB), fill_nop=True)
