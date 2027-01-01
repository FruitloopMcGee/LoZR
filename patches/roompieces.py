"""The big puzzle pieces of rooms that somebody drew, in the game: light and mirrors (roomdraw.py LIGHTS, MIRRORS...). What they look like: patches/pieceart.py.

A bank of its own. patches/roomrules.py calls Load as Link comes in (before the room is drawn) and Frame in each frame, in rooms that have such a piece.
Light: every other frame Light goes from each lamp from square to square, and one square that does not look as it has to is drawn.
So the light runs through the room. A beam is an object of its own, on the floor or over a pit.
Carts: Link pushes against one, hops in and rides along the rails to the next station. If they lead nowhere he comes back. While he rides, the
cart is a picture of patches/roomrules.py's drawer (Gems).
Ice blocks slide to the next thing in their way, warp tiles take Link and blocks to the other one of their color, and the statue goes a square the other
way for each that Link goes (Ice, Warps, Twin). What moves is a picture of the same drawer (Draw).

The LoZR core takes the pictures from here (its command 20): the video memory has no space for them. Any other core: LoadArt puts them where the
trade items' sprites are (patches/bank3f.py), which look wrong then.

Their objects have numbers that mean something else in the game's rooms. So for the rooms that players drew the game reads what objects look like, their
colors, and how solid they are, in other banks (addLists)."""
import binascii

import roomdraw
from assembler import ASM, Assembler
from patches import banks, pieceart
from patches import ownrooms as ownrooms_

BANK = banks.ROOM_PIECES
CODE, TILES, KIND, PASS, ENDS, SOLIDS, BALLS, SETS, BALL_LISTS = 0x4000, 0x5C00, 0x6000, 0x6100, 0x6200, 0x6300, 0x6400, 0x6800, 0x5000  # the code, each object's 4 tiles, which kind it is,
# does light go on there, where rails lead, how solid it is, the balls' lists, all pictures for each dungeon (its floor is behind the light)
SET_SIZE = 0x300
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
V_TAKEN     := V_ICE + 6        ; a bit for each warp tile: this block went through there already (or the one on the other end)
V_WARPED    := V_ICE + 7        ; the cell of the one that Link came out of, + 1: he has to step off it first
V_LAST      := V_ICE + 8        ; the cell Link was on, for the statue ($FF: not known)
V_TWIN      := V_ICE + 9        ; the statue's ($FF: there is none)
V_STEPS     := V_ICE + 10       ; how many pixels it still has to go, which way, where its picture is
V_TWAY      := V_ICE + 11
V_TX        := V_ICE + 12
V_TY        := V_ICE + 13
V_MANY      := V_ICE + 14       ; how many steps it still has to make, and these (ways)
V_QUEUE     := V_ICE + 15
QUEUE_SIZE  := $08
V_STAYS     := V_ICE + 23       ; a bit for each warp tile: what is on it came out there, and stays
V_WARPS     := V_ICE + 24       ; the cells of the warp tiles, always two that belong together ($FF: none)
V_UNDER     := V_ICE + 32       ; 8 times: the cell of an ice block or the statue ($FF: none), and what is under it
ICE_BLOCK   := $%(ice_block)02X
WARP        := $%(warp)02X      ; (3 of them)
TWIN        := $%(twin)02X
SETS        := $%(sets)04X     ; the pictures
SET_SIZE    := $%(set_size)04X
BALLS       := $%(balls)04X     ; for each room of our own the address of its warp tiles (6 bytes), then its balls: the cell, how many turn, these. $FF: no more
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

Frame:
    call Cart
    call Turn
    call Ball
    call Ice
    call Warps
    call Twin
    ld   hl, P_COUNT
    inc  [hl]
    bit  0, [hl]
    ret  nz
    jp   Light

Load:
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

; a: an object -> carry: it can turn, a: what it is then. Keeps de
Turned:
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
    dec  a
    ld   [B_LEFT], a
    ld   a, [B_NEXT]
    ld   l, a
    ld   a, [B_NEXT + 1]
    ld   h, a
    ld   a, [hl+]
    ld   e, a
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
    ld   b, $18
    xor  a
.clear:
    ld   [hl+], a
    dec  b
    jr   nz, .clear
    ld   b, $18
    dec  a
.none:
    ld   [hl+], a
    dec  b
    jr   nz, .none
    ld   [V_LAST], a
    ld   [V_TWIN], a
    ld   [V_STAYS], a           ; (what is on one already stays there)
    ld   a, [B_LIST + 1]        ; its warp tiles come before its balls
    and  a
    jr   z, .noWarps
    ld   h, a
    ld   a, [B_LIST]
    ld   l, a
    ld   de, V_WARPS
    ld   b, $06
.warp:
    ld   a, [hl+]
    ld   [de], a
    inc  e
    dec  b
    jr   nz, .warp
    ld   a, l
    ld   [B_LIST], a
    ld   a, h
    ld   [B_LIST + 1], a
.noWarps:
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
    call Here
    cp   e
    ld   a, c
    scf
    ret  nz
    and  a
    ret
.free:
    db   %(free)s, $%(pressed)02X, BEAM, BEAM + 1, BEAM + 2, WARP, WARP + 1, WARP + 2, 0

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
    cp   ICE_BLOCK
    jr   nz, .no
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
    ld   a, [V_WAY]
    ld   hl, V_X
    call Glide
    ld   hl, V_ICE
    dec  [hl]
    dec  [hl]
    ret  nz
    ; it is in the middle of a cell: a warp tile?
    ld   a, [V_CELL]
    ld   e, a
    call Other
    jr   nc, .over
    ld   hl, V_TAKEN
    ld   a, [hl]
    and  d
    jr   nz, .over
    call Here                   ; (not if he is in its way there)
    cp   e
    jr   z, .over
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
    ld   a, [V_CELL]            ; it stays here
    ld   e, a
    call Cover
    ld   a, $09                 ; JINGLE_BUMP
    ldh  [$FFF2], a
    ld   a, ICE_BLOCK
    jp   Put
.on:
    ld   [V_ICE], a
    ret
.goes:                          ; -> carry: V_CELL is the next one now
    ld   a, [V_CELL]
    ld   e, a
    ld   a, [V_WAY]
    call Next
    call Free
    ret  nc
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

; e: a cell -> carry: a warp tile is there, and the one it leads to is free: e: that one, d: the bits of both. Else e stays
Other:
    ld   hl, V_WARPS
    ld   d, $03
.one:
    ld   a, [hl+]
    cp   e
    jr   z, .second
    ld   a, [hl+]
    cp   e
    jr   z, .first
    sla  d
    sla  d
    ld   a, l
    cp   LOW(V_WARPS) + 6
    jr   nz, .one
.no:
    and  a
    ret
.first:
    dec  l
    dec  l
.second:                        ; hl: the cell of the other one
    ld   b, e
    ld   e, [hl]
    push hl
    call There
    pop  hl
    ld   c, a
    ld   a, e
    cp   $FF
    jr   z, .back
    ld   a, c
    sub  WARP
    cp   $03
    ret  c
.back:
    ld   e, b
    jr   .no

; ---- Warp tiles
Warps:
    ld   hl, V_WARPS
    ld   bc, $0100              ; b: its bit, c: which one
.tile:
    ld   a, [hl]
    cp   $FF
    jr   z, .next
    ld   e, a
    push hl
    push bc
    call There
    pop  bc
    cp   FLOOR
    jr   z, .bare
    cp   PUSH_BLOCK
    jr   z, .block
    cp   BLOCK
    jr   z, .block
    sub  WARP
    cp   $03
    jr   nc, .same
    ld   hl, V_STAYS            ; nothing is on it
    ld   a, b
    cpl
    and  [hl]
    ld   [hl], a
.same:
    pop  hl
.next:
    inc  hl
    sla  b
    inc  c
    ld   a, c
    cp   $06
    jr   nz, .tile
    jp   .link
.bare:                          ; a block was pushed off it: the game leaves floor
    pop  hl
    ld   a, c
    srl  a
    add  a, WARP
    jp   Put
.block:
    ld   a, [V_STAYS]
    and  b
    jr   nz, .same
    push bc
    call IsDie
    pop  bc
    jr   c, .same
    ld   hl, V_STAYS
    ld   a, [hl]
    or   b
    ld   [hl], a
    push bc
    call Other                  ; e: where it gets to, d: the bits of both
    jr   nc, .stays
    call Here
    cp   e
    jr   z, .stays
    ld   hl, V_STAYS
    ld   a, [hl]
    or   d
    ld   [hl], a
    ld   a, PUSH_BLOCK
    call Put
    call Sound
    pop  bc
    pop  hl
    ld   e, [hl]
    ld   a, c
    srl  a
    add  a, WARP
    jp   Put
.stays:
    pop  bc
    jr   .same
.link:
    call Stands
    ret  nc
    call Here
    ld   e, a
    ld   hl, V_WARPED
    inc  a
    cp   [hl]
    ret  z                      ; (he came out here)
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
    call Other
    ret  nc
    ld   a, e
    inc  a
    ld   [V_WARPED], a
    push de
    call Cloud
    pop  de
    ld   a, e
    ld   [V_LAST], a
    call Place
    ld   a, b
    ldh  [$FF98], a
    ldh  [$FF9F], a             ; hLinkFinalPositionX, Y: where a wall puts him back to
    ld   a, c
    ldh  [$FF99], a
    ldh  [$FFA0], a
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

; ---- The statue goes the other way than Link, a cell for each that he goes
Twin:
    ld   a, [V_TWIN]
    cp   $FF
    ret  z
    call Here
    ld   e, a
    ld   b, a                   ; (not while he is in a door)
    and  $0F
    jr   z, .door
    cp   $09
    jr   z, .door
    ld   a, b
    and  $F0
    jr   z, .door
    cp   $70
    jr   c, .inside
.door:
    ld   e, $FF
.inside:
    ld   a, [V_LAST]
    cp   e
    jr   z, .walks
    ld   d, a
    ld   a, e
    ld   [V_LAST], a
    cp   $FF
    jr   z, .walks
    ld   a, d
    cp   $FF
    jr   z, .walks
    ; d: where he was, e: where he is: one further, at most, across and up or down
    ld   a, e
    and  $0F
    ld   b, a
    ld   a, d
    and  $0F
    sub  b                      ; 1: he went left, the statue goes right
    ld   b, a
    ld   a, e
    swap a
    and  $0F
    ld   c, a
    ld   a, d
    swap a
    and  $0F
    sub  c                      ; 1: he went up, it goes down
    ld   c, a
    ld   a, b
    inc  a
    cp   $03
    jr   nc, .walks
    ld   a, c
    inc  a
    cp   $03
    jr   nc, .walks
    ld   a, b
    and  a
    jr   z, .updown
    dec  a                      ; (1: right, $FF: left)
    jr   z, .right
    ld   a, $01
.right:
    push bc
    call .queue
    pop  bc
.updown:
    ld   a, c
    and  a
    jr   z, .walks
    dec  a
    ld   a, $03
    jr   z, .down
    dec  a
.down:
    call .queue
.walks:
    ld   a, [V_STEPS]
    and  a
    jr   z, .stands
    ld   a, [V_TWAY]
    ld   hl, V_TX
    call Glide
    ld   hl, V_STEPS
    dec  [hl]
    dec  [hl]
    ret
.stands:
    ld   hl, V_MANY
    ld   a, [hl]
    and  a
    ret  z
    dec  [hl]
    ld   hl, V_QUEUE            ; the first one, and the others move up
    ld   d, [hl]
    ld   b, QUEUE_SIZE - 1
.up:
    inc  hl
    ld   a, [hl]
    dec  hl
    ld   [hl+], a
    dec  b
    jr   nz, .up
    ld   a, d
    ld   [V_TWAY], a
    ld   a, [V_TWIN]
    ld   e, a
    push de
    ld   a, d
    call Next
    call Free
    ld   a, e
    pop  de
    ret  nc
    ld   d, a                   ; e: from here, d: to there. (Nothing is drawn: it is a sprite)
    call There
    cp   TWIN
    push de
    call z, .leave
    pop  de
    ld   e, d
    push de
    call Cover
    pop  de
    ld   a, e
    ld   [V_TWIN], a
    call There
    ld   [hl], TWIN
    ld   a, $10
    ld   [V_STEPS], a
    ret
.leave:
    call Lift
    ld   b, a
    call There
    ld   [hl], b
    ret
.queue:                         ; a: a way
    ld   d, a
    ld   hl, V_MANY
    ld   a, [hl]
    cp   QUEUE_SIZE
    ret  nc
    inc  [hl]
    add  a, LOW(V_QUEUE)
    ld   l, a
    ld   [hl], d
    ret

; ---- Their pictures. An entity in the room's corner calls this (it moves as the room comes in)
Draw:
    ld   a, [$DBAF]             ; wCurrentBank: the game's routines come back to it
    push af
    ld   a, BANK_SELF
    ld   [$DBAF], a
    call $27D0
    ldh  a, [$FFEE]             ; hActiveEntityPosX, hActiveEntityVisualPosY
    push af
    ldh  a, [$FFEC]
    push af
    push bc
    xor  a
    ldh  [$FFF1], a
    ldh  [$FFED], a
    ld   a, [V_ICE]
    and  a
    jr   z, .noIce
    ld   hl, V_X
    ld   de, .ice
    call .show
.noIce:
    ld   a, [V_TWIN]
    inc  a
    jr   z, .noTwin
    ld   hl, V_TX
    ld   de, .twin
    ld   a, [V_TWAY]
    and  a
    jr   nz, .looksLeft
    ld   de, .right
.looksLeft:
    call .show
.noTwin:
    pop  bc
    pop  af
    ldh  [$FFEC], a
    pop  af
    ldh  [$FFEE], a
    pop  af
    ld   [$DBAF], a
    ret
.show:                          ; hl: where, de: its two halves, for LoZR's core and for others
    push hl
    db   $F8, $06               ; ld hl, sp+6 (behind two return addresses and bc: the corner)
    ld   a, [hl+]
    ld   a, [hl+]
    ld   c, a
    inc  hl
    ld   b, [hl]
    pop  hl
    ld   a, [hl+]
    sub  $08
    add  a, b
    ldh  [$FFEE], a
    ld   a, [hl]
    sub  $10
    add  a, c
    ldh  [$FFEC], a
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
.ice:
    db   $%(ice_sprite)02X, $1B, $%(ice_sprite)02X, $3B, $36, $03, $36, $23
.twin:
    db   $%(twin_sprite)02X, $18, $%(twin_sprite)02X + 2, $18, $36, $00, $36, $20
.right:
    db   $%(twin_sprite)02X + 2, $38, $%(twin_sprite)02X, $38, $36, $00, $36, $20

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
; Where they are. (In each frame: a state from another core does not know)
Pictures:
    call HasPictures
    ret  nz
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
    ld   a, BANK_SELF
    ld   [hl+], a
    ld   a, $%(first)02X
    ld   [hl+], a
    ld   a, $%(count)02X
    ld   [hl+], a
    xor  a
    ld   [hl+], a
    ld   a, [$DBA5]             ; wIsIndoor
    and  a
    jr   z, .outside
#IF ROOM_PIECES
    call $27D0                  ; EnableSRAM
    ld   a, [C_ON]
    cp   $02
    ld   a, HIGH($%(sprites)04X)
    jr   z, .inside
    ld   a, [V_TWIN]            ; the statue: one set for each way it can look (the last time there was one, in rooms that are not ours)
    inc  a
    jr   z, .noTwin
    ld   a, [V_TWAY]            ; (0-3: right, left, up, down)
    xor  $03
    cp   $02
    jr   c, .looks
    ld   a, $02
.looks:
    add  a, HIGH($%(sprites)04X) + 6
    jr   .inside
.noTwin:
#ENDIF
    ld   a, HIGH($%(sprites)04X) + 5
    jr   .inside
.outside:
    ld   a, HIGH($%(sprites)04X)
    inc  a
#IF RAFT_ITEM
    ld   b, a
    ld   a, [N_RIDE]            ; on the raft: it bobs, and lies as he looks
    dec  a
    ld   a, b
    jr   nz, .inside
    ldh  a, [$FFE7]             ; hFrameCounter
    swap a
    and  $01
    add  a, b
    ld   b, a
    ldh  a, [$FF9E]             ; hLinkDirection: right, left, up, down
    bit  1, a
    ld   a, b
    jr   nz, .inside
    add  a, $02
#ENDIF
.inside:
    ld   [hl+], a
    ld   [hl], $%(sprite_bank)02X
    ld   a, 20
    ldh  [$FF7F], a
    ret

; ---- As a dungeon's tiles load, the screen is off
LoadArt:
    call HasPictures
    ret  z
    ld   a, $01
    ldh  [$FF4F], a             ; rVBK
    ldh  a, [$FFF7]             ; hMapId
    and  $07
    ld   hl, SETS
    ld   bc, SET_SIZE
    inc  a
    jr   .map2
.map:
    add  hl, bc
.map2:
    dec  a
    jr   nz, .map
    ld   de, $%(vram)04X
    call $2914                  ; CopyData
    xor  a
    ldh  [$FF4F], a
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
    bank, pool = rom.banks[BANK], pieceart.pool()
    for map_nr in range(8):
        data, at = (pool.beams(_floorOf(rom, map_nr)) if pieces else bytes(0xC0)) + pool.data(), SETS - 0x4000 + map_nr * SET_SIZE
        assert len(data) <= SET_SIZE and at + SET_SIZE <= 0x4000
        bank[at:at + len(data)] = data
    inside, outside, other = pool.spriteData()
    data = inside + b"".join(raft + outside[0x60:] for raft in pool.raft(rom)) + other
    at = (pool.sprites["twin"] - pieceart.SPRITE_TILE) * 16
    data += b"".join(other[:at] + pieceart.twinTiles(rom, look) + other[at + 0x40:] for look in range(3))  # (no platform where the statue is)
    assert SPRITES + len(data) <= 0x7E00
    rom.banks[banks.NEW_ITEMS][SPRITES - 0x4000:SPRITES - 0x4000 + len(data)] = data


def tileAt(number, map_nr):
    """(bank, where in it) of this tile: one of the video memory's bank 1"""
    return BANK, SETS - 0x4000 + map_nr * SET_SIZE + (number - pieceart.FIRST_TILE) * 16


def isPiece(number):
    return number in SOLID or number in pieceart.EXTRA and number != roomdraw.TWIN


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
    return {number: found for number in range(8)}


def addPictures(rom):
    """The bank, in a seed that only has the new items (patches/newitems.py)"""
    addCode(rom)
    addArt(rom, pieces=False)


def addCode(rom):
    from patches import ownrooms
    from patches.roomrules import PHYSICS
    from patches import newitems
    names = {"bank": BANK, "pressed": roomdraw.PRESSED, "more": MORE, "ice_block": roomdraw.ICE_BLOCK, "warp": roomdraw.WARPS[0], "twin": roomdraw.TWIN, "free": ", ".join(map(str, roomdraw.FREE)), "ice_sprite": pieceart.pool().sprites["ice block"], "twin_sprite": pieceart.pool().sprites["twin"], "platform": newitems.PLATFORM, "hit": newitems.HIT, "ride": newitems.STATE, "sprite_bank": banks.NEW_ITEMS, "tiles": TILES, "kind": KIND >> 8, "pass": PASS >> 8, "state": STATE, "floor": roomdraw.FLOOR, "block": roomdraw.BLOCK, "push": roomdraw.PUSH_BLOCK, "mirror": roomdraw.MIRROR_SLASH,
             "turn_slash": roomdraw.TURN_SLASH, "turn_back": roomdraw.TURN_BACK, "sun": roomdraw.SUN, "sun_lit": roomdraw.SUN_LIT, "beam": roomdraw.BEAMS[0], "pit_beam": roomdraw.PIT_BEAMS[0],
             "light_down": roomdraw.LIGHT_DOWN, "light_up": roomdraw.LIGHT_UP, "light_left": roomdraw.LIGHT_LEFT, "light_right": roomdraw.LIGHT_RIGHT,
             "ends": ENDS >> 8, "solid": SOLIDS >> 8, "points": roomdraw.POINTS["ES"], "station": roomdraw.STATION, "cart": roomdraw.CART, "balls": BALLS, "ball": roomdraw.BALL, "ball_hit": roomdraw.SWITCH, "own_map": 0xFF00 | ownrooms.HRAM & 0xFF, "sets": SETS, "set_size": SET_SIZE, "vram": VRAM, "sprites": SPRITES, "first": pieceart.FIRST_TILE, "count": len(pieceart.pool().tiles)}
    asm = Assembler()
    asm.process(CODE_ASM % names, base_address=CODE, bank=BANK)
    asm.link()
    code, bank = list(asm.getSections())[0].data, rom.banks[BANK]
    assert not any(bank) and CODE + len(code) <= BALL_LISTS, len(code)
    bank[0:len(code)] = code


def addPieces(rom):
    """Its bank"""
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
    at, lists = BALL_LISTS, {}
    for room, here in rom.own_rooms.items():
        part = here.part()
        balls = [(ball, cells) for ball, cells in part.drawing.balls.items() if part.has(ball)] if part else ()
        warps = {part.drawing.tiles[one]: bytes((cellOf(part.local(one)), cellOf(part.local(other)))) for one, other in part.drawing.warp_pairs if part.has(one)} if part else {}
        if balls or warps:  # (its warp tiles, two of each color, then the balls)
            data = b"".join(warps.get(number, b"\xFF\xFF") for number in roomdraw.WARPS) + b"".join(bytes((cellOf(part.local(ball)), len(cells), *(cellOf(part.local(cell)) for cell in cells))) for ball, cells in balls) + b"\xFF"
            if data not in lists:
                assert at + len(data) <= TILES, "too many crystal balls and warp tiles"
                bank[at - 0x4000:at - 0x4000 + len(data)] = data
                lists[data] = at
                at += len(data)
            place = BALLS - 0x4000 + (room - ownrooms.FIRST) * 2
            bank[place:place + 2] = lists[data].to_bytes(2, "little")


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
