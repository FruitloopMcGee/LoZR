"""The minigame with the lens (patches/minigames.py): five rooms with two chests each. One has the key to the next room, the other one some rupees, and that is the end.
The Magnifying Lens shows which is right. In the sixth room is the prize.

It is all one room of the game, LENS. The others are only drawn: the background has space for two screens, one above the other, and the view goes up to the
one that was drawn last (patches/minigamecode.py has the gallery, and what both use)."""
from patches import minigameart

HOST, EASEL = (0x68, 0x48), (0x84, 0x58)  # where the painter of Animal Village is, and his easel next to him, as in his house (but larger: 24x40, there are things that are 16 wide). The prize is painted on it: Link reads it from below
AMOUNTS = (1, 5, 10, 20, 50)    # what is in the wrong chest of each room
AGAIN = 100                     # the last chest, once the prize is gone
COLORS = {"green": ((18, 28, 18), (3, 18, 8), (1, 10, 5)), "blue": ((18, 25, 31), (5, 13, 28), (2, 6, 16)), "red": ((31, 25, 21), (28, 4, 6), (15, 1, 4)),
          "purple": ((28, 22, 31), (17, 7, 25), (9, 2, 14)), "gold": ((31, 31, 21), (29, 22, 4), (19, 12, 1))}
ROOMS = ("green", "blue", "blue", "red", "purple", "gold")
KEY, RUPEES = 0x1A, (0x73, 0x74, 0x74, 0x1C, 0x1B, 0x1D)  # what comes out of the chests, as the game shows it: a key, 1, 5 (10 looks the same), 20, 50 and 100 rupees
STAR = ((31, 31, 31), (31, 31, 26), (31, 28, 10), (0, 0, 0))  # the sparkle has the sprite palette 7
GOLD_FLOOR = ((31, 31, 21), (25, 18, 5), (21, 14, 2), (11, 7, 1))
CHEST = ((31, 31, 17), (23, 0, 5), (8, 0, 4), (0, 0, 0))
EASEL_TILES, FLOOR_TILES = (0x32, 0x0E60), (0x2D, 0x0E00)  # the game's easel: the left half, 8x32. And the floor of a house, 16x16
EASEL_COLORS = ((31, 31, 31), (29, 23, 11), (21, 13, 5), (0, 0, 0))  # of the easel in the room (the gold floor's, until the last room)
CHEST_TILES = 0x2D, (0x0400, 0x0420, 0x0500)  # the game's chest: the left half of its lid, closed and open, and of what is below
CHEST_X, CHEST_Y = (3, 6), 3    # the chests' squares
SHOUT = {"lost": 0xE1, "won": 0xE2, "left": 0xE3}  # G_STEP as he comes back to the painter

TEXT_IDS = {"lens_hello": 0x144, "lens_more": 0x145, "lens_paid": 0x146, "lens_no": 0x147, "lens_poor": 0x148, "lens_lost": 0x149, "lens_won": 0x14A, "lens_leaves": 0x14B}
TEXTS = {
    "lens_hello": ("Bonjour, mon ami! Would you like to try my little game? Only 20 {RUPEES}!", "Yes  No"),
    "lens_more": ("Ah, mon ami! Care to play again?", "Yes  No"),
    "lens_paid": ("Magnifique! One chest holds a key, the other some {RUPEES}. Find 5 keys in a row, and win this prize I've painted a picture of! Bonne chance!", None),
    "lens_no": ("I see, I see. C'est la vie!", None),
    "lens_poor": ("Oh, pardon, mon ami, but it seems you don't have enough {RUPEES}. Come back later with more money!", None),
    "lens_lost": ("Ah, quel dommage! Talk to me if you want to play again, mon ami.", None),
    "lens_won": ("Sacrebleu! You did it! Say... you don't happen to have a fancy lens or anything... do you...?", None),
    "lens_leaves": ("Attendez! You don't want your prize?", None),
}
# 8x8 each: the front of the platform, its stairs
TILES = ("""
    33333333 11111111 22222223 22222223 22222223 22222223 22222223 33333333""", """
    00000000 11111111 11111111 22222222 00000000 11111111 11111111 22222222""")
SPRITE_SET = 144                # its set of sprites (patches/minigamecode.py Sprites)
STAR_SPRITE = """
    ........ ........ ........ ...2.... ...1.... ..212... 2111112. ..212... ...1.... ...2.... ........ ........ ........ ........ ........ ........"""

PAGES = 0x7000                  # $100 each: the tiles of the front room, of a room with two chests and of the last one (two each: its upper and lower half), then the attributes of the
                                # front room, of the rooms with the carpet in palette 6, in 7, and of the last one
SOLID = 0x7E00                  # $80 each, of these three
PICTURES = 0x4500
EASEL_TILE = 9                  # its tiles there: the left side, the middle (the other side is as the left one)

CONSTANTS = """
L_ROOM      := G_STEP + 20      ; which room he is in: 0: the painter's, 1 to 6
L_RIGHT     := G_STEP + 21      ; 0: the left chest has the key, 1: the right one
L_TIME      := G_STEP + 22
L_HALF      := G_STEP + 23      ; the half of the background that is in view: 0: the upper one, $80: the lower one
L_OPEN      := G_STEP + 24      ; bit 0, 1: this chest is open, 2: the door
L_FLOATS    := G_STEP + 25      ; what comes out of a chest: 0: nothing, 1: a key, 2: rupees, 3: the prize, 4: and he has got it. Where it is
L_X         := G_STEP + 26
L_Y         := G_STEP + 27
L_BACK      := G_STEP + 28      ; he was brought back here: SHOUT
L_KEY       := G_STEP + 29      ; he has a key
L_PUSHES    := G_STEP + 30      ; for so many frames he pushes against the door
"""

# Steps (G_STEP): 0: he walks around, 1: a text with more to come (G_HARD), 2: the next room is drawn, 3: the view goes up, 4: a chest opens, 5: he has lost
CODE = """
Lens:
    ldh  a, [$FFEE]             ; hActiveEntityPosX
    cp   %(easel_x)d
    jp   z, LensEasel
    cp   $88                    ; (the easel as it comes)
    jr   nz, .host
    ld   hl, $C200
    add  hl, bc
    ld   [hl], %(easel_x)d
    ld   hl, $C210
    add  hl, bc
    ld   [hl], %(easel_y)d
    ret
.host:
    ld   hl, $C290              ; wEntitiesStateTable
    add  hl, bc
    ld   a, [hl]
    and  a
    jr   nz, .later
    ld   a, [G_STEP]
    push af
    call First
    pop  af
    cp   %(s_lost)d
    jr   c, .new
    cp   %(s_left)d + 1
    jr   nc, .new
    ld   [L_BACK], a
    jr   .old
.new:
    call Status
    bit  4, [hl]
    jr   nz, .old
    ld   a, [hl]                ; he has not got the prize: all as the first time
    and  $FF - $20 - (1 << %(played)d) - (1 << %(beaten)d)
    ld   [hl], a
    ldh  [$FFF8], a             ; hRoomStatus
.old:
    ld   hl, $C200
    add  hl, bc
    ld   [hl], %(host_x)d
    ld   hl, $C210
    add  hl, bc
    ld   [hl], %(host_y)d
    xor  a
    ldh  [$FF97], a             ; hBaseScrollY
    ld   [$C167], a
    call LensFloor
    ret
.later:
    ld   a, %(set)d
    call Sprites
    ld   a, [L_ROOM]            ; (by the chests A opens them)
    and  a
    jr   z, .items
    cp   $06
    jr   nz, .noItems
    ld   a, [L_OPEN]
    and  a
    jr   z, .noItems
.items:
    call Items
.noItems:
    call LensPictures
    call LensDraws
    call $3D8A                  ; CopyEntityPositionToActivePosition
    call LensHost
    call Runs
    ret  nz
    ld   a, [L_ROOM]
    ld   hl, G_STEP
    or   [hl]
    jr   z, .front
    ld   a, $01                 ; wC167: no map, no menu
    ld   [$C167], a
.front:
    ld   a, [G_STEP]
    and  a
    jp   z, LensWalks
    dec  a
    jp   z, LensTalks
    dec  a
    jp   z, LensLoads
    dec  a
    jp   z, LensPans
    dec  a
    jp   z, LensOpens
    ld   hl, L_TIME             ; he has lost
    dec  [hl]
    ret  nz
    ld   a, %(s_lost)d
; He is back with the painter. a: SHOUT
LensBack:
    ld   [G_STEP], a
    ld   a, $78
    ld   [$D403], a             ; wWarp0
    ld   a, $01
    ld   [$D401], a
    ldh  [$FFBC], a             ; hContinueMusicAfterWarp
    ld   a, $10
    ld   [$D402], a
    ld   a, $50
    ld   [$D404], a
    ld   a, $58
    ld   [$D405], a
    jp   $0C83                  ; ApplyMapFadeOutTransition

; ---- The painter. He goes down with the room as the view goes up
LensHost:
    ld   a, [L_ROOM]
    and  a
    ret  nz
    ldh  [$FFF1], a             ; hActiveEntitySpriteVariant
    ld   hl, LensPainter
    ldh  a, [$FFE7]             ; he paints something
    and  $20
    jr   z, .looks
    ld   hl, LensPainter + 25
.looks:
    ld   a, $05
    call LensSprites
    call $3D8A                  ; CopyEntityPositionToActivePosition
    ld   a, [G_PAN]
    and  a
    ret  nz
LensSolid:
    call $3B5A                  ; CheckLinkCollisionWithEnemy
    ret  nc
    call $0CBE                  ; CopyLinkFinalPositionToPosition
    jp   $0CB6                  ; ResetPegasusBoots
; a: how many sprites, hl: each: the height of its lower edge, then y, x, tile, attributes. They go down with the room
LensSprites:
.sprite:
    push af
    ld   a, [G_PAN]
    add  a, [hl]
    inc  hl
    push hl
    cp   $81                    ; (not on the status bar)
    jr   nc, .hidden
    ldh  [$FFEC], a             ; hActiveEntityVisualPosY
    ld   c, $01
    call $3CE6                  ; RenderActiveEntitySpritesRect
    ld   a, $01
    call $3DA0
.hidden:
    pop  hl
    ld   de, $0004
    add  hl, de
    pop  af
    dec  a
    jr   nz, .sprite
    ld   a, [$C123]             ; wActiveEntityIndex
    ld   c, a
    ld   b, $00
    ret
LensPainter:                    ; (19:6FD9) he looks to the right, and as he paints
    db   %(host_y)d - 8, $00, $00, $5E, $22, %(host_y)d - 8, $00, $08, $5C, $22, %(host_y)d - 8, $00, $10, $5A, $22, %(host_y)d + 8, $00, $00, $62, $22, %(host_y)d + 8, $00, $08, $60, $22
    db   %(host_y)d, $00, $10, $50, $22, %(host_y)d - 8, $00, $00, $54, $22, %(host_y)d - 8, $00, $08, $52, $22, %(host_y)d + 8, $00, $00, $58, $22, %(host_y)d + 8, $00, $08, $56, $22

; What he can win is on the easel until he has got it. (The easel is a part of the room's picture: easel)
LensEasel:
    ld   a, [L_ROOM]
    and  a
    ret  nz
    ld   a, [$C19F]             ; wDialogState: with a text below it is not in view
    cp   $81
    jr   nc, .empty
    call Status
    bit  4, [hl]
    jr   nz, .empty
    ld   a, [G_PAN]
    add  a, %(easel_y)d - 13
    ld   e, a
    ld   hl, $C3B0              ; wEntitiesSpriteVariantTable: what it is
    add  hl, bc
    ld   a, [hl]
    cp   $A7                    ; (three hearts: a small one, in the lower half)
    ld   a, e
    jr   nz, .high
    sub  $04
.high:
    cp   $81
    jr   nc, .empty
    ldh  [$FFEC], a
    ld   a, $04                 ; RenderDroppedKey
    rst  8
.empty:
    call $3D8A
    ld   a, [G_PAN]
    and  a
    ret  nz
    ldh  a, [$FF98]             ; hLinkPositionX: he does not walk into it (it is larger than an entity)
    sub  %(easel_x)d - 17
    cp   $23
    jr   nc, .beside
    ldh  a, [$FF99]
    sub  %(easel_y)d - 38
    cp   $2E
    jr   nc, .beside
    call $0CBE                  ; CopyLinkFinalPositionToPosition
    call $0CB6                  ; ResetPegasusBoots
.beside:
    call Runs
    ret  nz
    ld   a, [G_STEP]
    and  a
    ret  nz
    call LensReads
    ret  nc
    ldh  a, [$FFCC]             ; A
    and  $10
    ret  z
    call Status
    bit  4, [hl]
    ret  nz
    ld   a, $4E                 ; PrizeMessage (patches/bank3e.asm/message.asm)
    rst  8
    ret

; -> carry: Link stands before the easel and looks at it
LensReads:
    ldh  a, [$FF9E]             ; hLinkDirection: up
    cp   $02
    jr   nz, .no
    ldh  a, [$FF98]
    sub  %(easel_x)d - 9
    cp   $13
    ret  nc
    ldh  a, [$FF99]
    sub  %(easel_y)d + 6
    cp   $12
    ret
.no:
    and  a
    ret

; ---- He walks around
LensWalks:
    ld   a, [L_ROOM]
    and  a
    jr   nz, .room
    ld   a, [L_BACK]            ; he was brought back
    and  a
    jr   z, .door
    ld   e, a
    ld   a, [G_LOAD]            ; (not before the room is drawn)
    and  a
    ret  nz
    ld   [L_BACK], a
    ld   a, e
    cp   %(s_lost)d
    ld   a, %(lens_lost)d
    jp   z, Says
    ld   a, e
    cp   %(s_won)d
    ld   a, %(lens_won)d
    jp   z, Says
    ret
.door:
    ldh  a, [$FF99]
    cp   $18
    jp   c, LensUp
    call LensReads
    ret  c
    ld   a, [L_OPEN]            ; he has paid
    and  a
    ret  nz
    call Talks
    ret  nc
    xor  a
    ld   [G_HARD], a
    inc  a
    ld   [G_STEP], a
    call Status
    ld   a, [hl]
    and  $10 + (1 << %(played)d)
    ld   a, %(lens_hello)d
    jp   z, Says
    ld   a, %(lens_more)d
    jp   Says
.room:
    ldh  a, [$FF99]
    cp   $18
    jp   c, LensUp
    ld   hl, L_PUSHES           ; he opens the door with the key: he pushes against it
    ld   a, [L_KEY]
    and  a
    jr   z, .noPush
    ldh  a, [$FF99]
    cp   $23
    jr   nc, .noPush
    ldh  a, [$FF98]
    sub  $46
    cp   $15
    jr   nc, .noPush
    ldh  a, [$FFCB]             ; hPressedButtonsMask: up
    and  $04
    jr   z, .noPush
    inc  [hl]
    ld   a, [hl]
    cp   $08
    ret  c
    xor  a
    ld   [L_KEY], a
    jp   LensDoor
.noPush:
    ld   [hl], $00
    ldh  a, [$FF99]
    cp   $80
    jr   nc, LensLeaves
    jp   LensChests

; He goes back
LensLeaves:
    ld   a, $7E
    ldh  [$FF99], a
    ld   a, [L_ROOM]
    cp   $06
    ld   a, %(s_left)d
    jp   nz, LensBack
    ld   a, [L_OPEN]
    and  $03
    ld   a, %(s_won)d
    jp   nz, LensBack
    ld   hl, G_ASKED
    ld   a, [hl]
    and  a
    ld   a, %(s_left)d
    jp   nz, LensBack
    inc  [hl]
    ld   a, $7A
    ldh  [$FF99], a
    ld   a, %(lens_leaves)d
    jp   Says

LensTalks:
    xor  a
    ld   [G_STEP], a
    ld   a, [G_HARD]
    cp   $02
    jr   z, .opens
    ld   a, [$C177]             ; wDialogAskSelectionIndex
    and  a
    ld   a, %(lens_no)d
    jp   nz, Says
    call Pay
    ld   a, %(lens_poor)d
    jp   c, Says
    ld   a, $02
    ld   [G_HARD], a
    dec  a
    ld   [G_STEP], a
    call Status
    set  %(played)d, [hl]
    ld   a, [hl]
    ldh  [$FFF8], a
    ld   a, %(lens_paid)d
    jp   Says
.opens:
    ld   a, $02                 ; JINGLE_PUZZLE_SOLVED
    ldh  [$FFF2], a
LensDoor:
    ld   hl, L_OPEN
    set  2, [hl]
    ld   a, $04                 ; NOISE_SFX_DOOR_UNLOCKED
    ldh  [$FFF4], a
    jp   LensChanged

; ---- The chests. Is he before one, and opens it?
LensChests:
    ld   a, [$FF9E]             ; hLinkDirection: up
    cp   $02
    ret  nz
    ldh  a, [$FFCC]             ; A
    and  $10
    ret  z
    ld   a, [L_ROOM]
    cp   $06
    jr   z, .last
    ldh  a, [$FF99]
    sub  $48
    cp   $10
    ret  nc
    ldh  a, [$FF98]
    ld   de, $0138              ; d: its bit, e: its x
    sub  $2E
    cp   $15
    jr   c, .this
    ldh  a, [$FF98]
    ld   de, $0268
    sub  $5E
    cp   $15
    ret  nc
.this:
    ld   a, [L_OPEN]
    and  a                      ; (only one of them)
    ret  nz
    ld   a, d
    ld   [L_OPEN], a
    ld   a, e
    ld   [L_X], a
    ld   a, $3C
    ld   [L_Y], a
    ld   a, d                   ; 1: the left one, 2: the right one
    dec  a
    ld   hl, L_RIGHT
    cp   [hl]
    ld   a, $01
    jr   z, .key
    inc  a
.key:
    ld   [L_FLOATS], a
    ld   a, $04
    ld   [G_STEP], a
    ld   a, $30
    ld   [L_TIME], a
    ld   a, $04                 ; NOISE_SFX_DOOR_UNLOCKED: a chest, too
    ldh  [$FFF4], a
    ld   a, [L_FLOATS]
    dec  a
    jr   nz, .rupees
    inc  a                      ; JINGLE_TREASURE_FOUND
    ldh  [$FFF2], a
.rupees:
    jp   LensChanged
.last:
    ldh  a, [$FF99]
    sub  $38
    cp   $10
    ret  nc
    ldh  a, [$FF98]
    sub  $46
    cp   $15
    ret  nc
    ld   a, [L_OPEN]
    and  a
    ret  nz
    inc  a
    ld   [L_OPEN], a
    ld   a, $04
    ldh  [$FFF4], a
    call LensChanged
    call Status
    bit  4, [hl]
    push af
    ld   a, $50
    ld   [L_X], a
    ld   a, $2C
    ld   [L_Y], a
    pop  af
    ld   a, $02
    jr   nz, .again
    inc  a
.again:
    ld   [L_FLOATS], a
    ld   a, $04
    ld   [G_STEP], a
    ld   a, $30
    ld   [L_TIME], a
    ld   a, $01                 ; JINGLE_TREASURE_FOUND
    ldh  [$FFF2], a
    ld   a, [L_FLOATS]
    cp   $03
    ret  z
    ld   a, %(lens_again)d
    jp   Gets

; It comes out
LensOpens:
    ld   a, $02                 ; hLinkInteractiveMotionBlocked
    ldh  [$FFA1], a
    ld   hl, L_TIME
    dec  [hl]
    jr   z, .out
    ld   a, [hl]
    cp   $24                    ; (up to right above it)
    ret  c
    ld   hl, L_Y
    dec  [hl]
    ret
.out:
    ld   hl, L_FLOATS
    ld   a, [hl]
    cp   $03
    jr   nz, .over
    inc  [hl]                   ; (it is there until the text is over)
    ld   a, $0C
    ld   [L_TIME], a
    jp   GivesPrize
.over:
    xor  a
    ld   [G_STEP], a
    ld   a, [L_ROOM]
    cp   $06
    jr   nz, .two
    xor  a
    ld   [L_FLOATS], a
    ret
.two:
    ld   hl, L_FLOATS
    ld   a, [hl]
    dec  a
    jr   nz, .wrong
    ld   [hl], a                ; he has the key
    inc  a
    ld   [L_KEY], a
    ret
.wrong:
    ld   a, $05
    ld   [G_STEP], a
    ld   a, $50
    ld   [L_TIME], a
    ld   a, $1D                 ; JINGLE_WRONG_ANSWER
    ldh  [$FFF2], a
    ld   a, [L_ROOM]
    ld   e, a
    ld   d, $00
    ld   hl, .amounts - 1
    add  hl, de
    ld   a, [hl]
    jp   Gets
.amounts:
    db   %(amounts)s

; ---- The next room
LensUp:
    ld   a, $02
    ld   [G_STEP], a
    ld   a, $04                 ; (G_LOAD: its four parts, see LensPictures)
    ld   [G_LOAD], a
    ld   a, [L_ROOM]
    inc  a
    ld   e, a                   ; the colors of the carpet: in 6 or 7, so that both rooms have theirs
    push bc
    push de
    call LensColors
    pop  de
    pop  bc
    call $280D                  ; GetRandomByte
    rrca
    rrca
    and  $01
    ld   [L_RIGHT], a
    jp   Stands
; e: for which room
LensColors:
    push de
    ld   a, e
    cp   $06
    ld   hl, .floor
    ld   de, $DC10 + 3 * 8
    call z, .sprites
    pop  de
    ld   a, e
    dec  a
    add  a, a
    add  a, a
    add  a, a
    ld   hl, .colors
    ld   c, a
    ld   b, $00
    add  hl, bc
    bit  0, e
    ld   de, $DC10 + 6 * 8      ; wBGPal1
    jr   nz, .slot
    ld   de, $DC10 + 7 * 8
.slot:
    ld   b, $08
.color:
    ld   a, [hl+]
    ld   [de], a
    inc  de
    dec  b
    jr   nz, .color
    ld   hl, .star
    ld   de, $DC50 + 7 * 8      ; wObjPal1
    call .sprites
    ld   hl, $DDD1              ; wPaletteDataFlags
    ld   a, [hl]
    or   $03
    ld   [hl], a
    ret
.sprites:
    ld   b, $08
.byte:
    ld   a, [hl+]
    ld   [de], a
    inc  de
    dec  b
    jr   nz, .byte
    ret
.colors:
    db   %(colors)s
.star:
    db   %(star)s
.floor:
    db   %(gold_floor)s

LensLoads:
    call Stands
    ld   a, [G_LOAD]
    and  a
    ret  nz
    ld   a, $03
    ld   [G_STEP], a
    xor  a
    ld   [G_PAN], a
    ld   [L_FLOATS], a
    ld   hl, L_ROOM             ; (the painter and his table are the last room's still: LensPans)
    ret

LensPans:
    call Stands
    ldh  a, [$FFE7]
    and  $08
    jr   z, .step
    ld   a, $05
    ldh  [$FF9D], a
.step:
    ld   hl, G_PAN
    inc  [hl]
    inc  [hl]
    ld   e, [hl]
    ld   a, [L_HALF]
    sub  e
    ldh  [$FF97], a             ; hBaseScrollY
    ld   a, e                   ; he gets from $14 to $7C as the view goes $80 up
    srl  a
    srl  a
    srl  a
    ld   d, a
    srl  a
    add  a, d
    ld   d, a
    ld   a, e
    sub  d
    add  a, $14
    ldh  [$FF99], a
    ldh  a, [$FF98]             ; and to the middle
    cp   $50
    jr   z, .middle
    inc  a
    jr   c, .toMiddle
    sub  $02
.toMiddle:
    ldh  [$FF98], a
.middle:
    ld   a, e
    cp   $80
    ret  nz
    xor  a                      ; he is there
    ld   [G_PAN], a
    ld   [G_STEP], a
    ld   [L_OPEN], a
    ld   [L_KEY], a
    ld   hl, L_ROOM
    inc  [hl]
    ld   a, [L_HALF]
    xor  $80
    ld   [L_HALF], a
    ldh  [$FF97], a

; What Link can walk on in this room, and its door
LensFloor:
    ld   a, [L_ROOM]
    ld   hl, $%(lens_solid)04X
    and  a
    jr   z, .copy
    ld   l, $80
    cp   $06
    jr   nz, .copy
    inc  h
    ld   l, $00
.copy:
    call Floor
    ld   a, [L_OPEN]
    bit  2, a
    ret  z
    ld   a, $0D
    ld   [$D715], a             ; wRoomObjects + 4
    ld   [$D716], a
    ret

; Something opened: the walls are others, and the picture
LensChanged:
    call LensFloor
    jp   LensCells

; ---- The pictures: the tiles of this game, and the room that is next (G_STEP 2) or the one in view again (after a text, or if something else was on the screen)
LensPictures:
    ld   hl, $C2B0              ; wEntitiesPrivateState1Table: the last frame
    add  hl, bc
    ldh  a, [$FFE7]
    ld   e, a
    sub  [hl]
    ld   [hl], e
    cp   $02
    jr   c, .same
    ld   a, $05
    ld   [G_LOAD], a
.same:
    ld   a, [G_LOAD]
    ld   e, a
    ld   a, [$C19F]             ; wDialogState
    and  a
    jr   z, .noText
    ld   a, e
    cp   $04
    ret  nc
    ld   a, $04
    ld   [G_LOAD], a
    ret
.noText:
    ld   a, e
    and  a
    ret  z
    ldh  a, [$FF44]             ; rLY: there has to be time for 16 lines
    cp   $74
    ret  nc
    ld   hl, G_LOAD
    dec  [hl]
    ld   a, e
    cp   $05
    jr   nz, .part
    ld   h, HIGH($%(lens_pictures)04X)
    ld   d, $90
    xor  a
    jr   LensCopies
.part:                          ; 4: the tiles of the upper half, 3: of the lower one, 2, 1: their attributes
    ld   a, [L_ROOM]
    ld   d, a
    ld   a, [L_HALF]
    ld   h, a
    ld   a, [G_STEP]
    cp   $02
    jr   nz, .here
    inc  d                      ; the next one, in the other half
    ld   a, h
    xor  $80
    ld   h, a
.here:
    ld   a, h                   ; $98 or $9A
    rlca
    rlca
    and  $02
    add  a, $98
    ld   h, a
    push hl
    ld   a, d                   ; its tiles are the 0, 1, 2 of PAGES, its attributes the 3 to 6
    ld   hl, .looks
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ld   d, [hl]
    pop  hl
    ld   a, e
    cp   $03
    jr   nc, .tiles
    ld   a, d
    swap a
    ld   d, a
.tiles:
    ld   a, d
    and  $0F
    add  a, a
    add  a, HIGH($%(lens_pages)04X)
    ld   d, h
    ld   h, a
    bit  0, e                   ; the lower half
    jr   z, .upper
    inc  h
    inc  d
.upper:
    ld   a, e
    cp   $03
    ld   a, $00
    jr   nc, .bank
    inc  a
.bank:
    call LensCopies
    ld   a, [G_LOAD]
    and  a
    ret  nz
    ld   a, [G_STEP]
    cp   $02
    ret  z
    jp   LensCells
.looks:
    db   $30, $41, $51, $41, $51, $41, $62

; $100 bytes from page h to page d of the video memory, a: its bank
LensCopies:
    push de
    di
    ldh  [$FF4F], a             ; rVBK
    ld   a, h
    ldh  [$FF51], a             ; rHDMA1 to 5
    xor  a
    ldh  [$FF52], a
    ld   a, d
    ldh  [$FF53], a
    xor  a
    ldh  [$FF54], a
    ld   a, $8F
    ldh  [$FF55], a
.wait:
    ldh  a, [$FF55]
    inc  a
    jr   nz, .wait
    xor  a
    ldh  [$FF4F], a
    ei
    dec  a                      ; hWorldTileset: what the game loads next are other pictures
    ldh  [$FF94], a
    pop  de
    ret

; What is open in the room in view
LensCells:
    push bc
    ld   a, [L_OPEN]
    bit  2, a
    jr   z, .closed
    ld   de, $1109              ; d: the tile, e: where (row * 32 + column)
    call .cell
    ld   de, $100A
    call .cell
    ld   de, $1329
    call .cell
    ld   de, $122A
    call .cell
.closed:
    ld   a, [L_ROOM]
    cp   $06
    jr   z, .last
    ld   a, [L_OPEN]
    bit  0, a
    jr   z, .notFirst
    ld   de, $05C6
    call .cell
    ld   de, $05C7
    call .cell
.notFirst:
    ld   a, [L_OPEN]
    bit  1, a
    jr   z, .done
    ld   de, $05CC
    call .cell
    ld   de, $05CD
    call .cell
    jr   .done
.last:
    ld   a, [L_OPEN]
    bit  0, a
    jr   z, .done
    ld   de, $0589
    call .cell
    ld   de, $058A
    call .cell
.done:
    pop  bc
    ret
.cell:
    ld   l, e
    ld   a, [L_HALF]
    rlca
    rlca
    and  $02
    add  a, $98
    ld   h, a
    di
.wait:
    ldh  a, [$FF41]             ; rSTAT
    and  $02
    jr   nz, .wait
    ld   [hl], d
    ei
    ret

; ---- The sprites
LensDraws:
    ld   a, $40                 ; (One takes the gallery's view: no shift with this)
    ld   hl, G_PAN
    ld   d, [hl]
    push de
    push hl
    ld   [hl], a
    call .draws
    pop  hl
    pop  de
    ld   [hl], d
    ret
.draws:
    ld   a, [G_STEP]
    cp   $03
    ret  z
    ld   a, [L_FLOATS]
    and  a
    jr   z, .sparkles
    dec  a
    ld   a, %(key)d
    jr   z, .item
    ld   a, [L_FLOATS]
    cp   $03
    jr   c, .amount
    call RoomItem
    jr   .item
.amount:
    ld   a, [L_ROOM]
    ld   e, a
    ld   d, $00
    ld   hl, .rupees - 1
    add  hl, de
    ld   a, [hl]
.item:                          ; the game draws it, as if it came out of one of its chests
    ldh  [$FFF1], a
    ld   a, [L_X]
    ldh  [$FFEE], a
    ld   a, [L_Y]
    ldh  [$FFEC], a
    ld   a, [$C123]
    ld   c, a
    ld   b, $00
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
    ld   a, [$C123]
    ld   c, a
    ld   b, $00
    ret
.rupees:
    db   %(rupee_items)s
.sparkles:
    ld   a, [L_ROOM]
    and  a
    ret  z
    cp   $06
    ret  z
    ld   a, [L_OPEN]
    and  a
    ret  nz
    ld   a, [G_STEP]
    and  a
    ret  nz
    ld   a, [$DB7F]             ; wTradeSequenceItem2: the Magnifying Lens
    and  $20
    ret  z
    ld   a, [L_RIGHT]
    and  a
    ld   d, $38
    jr   z, .left
    ld   d, $68
.left:
    ld   h, $00                 ; two stars, at two corners, then at the others
    call .star
    ld   h, $20
.star:
    push de
    ldh  a, [$FFE7]
    add  a, h
    ld   e, a
    push hl
    and  $0C
    jr   z, .none
    ld   a, e
    rra
    rra
    rra
    rra
    and  $03
    add  a, a
    ld   hl, .where
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ld   a, [hl+]
    add  a, d
    ld   d, a
    ld   e, [hl]
    ld   a, $0F
    call One
.none:
    pop  hl
    pop  de
    ret
.where:
    db   $F8, $3E, $08, $3F, $09, $48, $F9, $49
"""


def names():
    """For the code's %(...)"""
    data = lambda colors: ", ".join(str(n) for r, g, b in colors for n in (r | g << 5 | b << 10).to_bytes(2, "little"))
    return {**{"s_" + name: n for name, n in SHOUT.items()}, "host_x": HOST[0], "host_y": HOST[1], "set": SPRITE_SET, "easel_x": EASEL[0], "easel_y": EASEL[1], "lens_again": AGAIN, "amounts": ", ".join(map(str, AMOUNTS)),
            "colors": ", ".join(data((*COLORS[name], (0, 0, 0))) for name in ROOMS), "star": data(STAR), "gold_floor": data(GOLD_FLOOR), "key": KEY, "rupee_items": ", ".join(map(str, RUPEES)), "lens_solid": SOLID, "lens_pictures": PICTURES, "lens_pages": PAGES}


def easel(rom):
    """Tiles of the easel as background: with the floor behind it, and a white canvas. The left side: its top, the canvas, the canvas' end, then the middle: its top, the canvas' end;
    what is below: the left side, the middle"""
    def pixels(number, at, rows):
        data = rom.banks[number][at:at + rows * 2]
        return [[data[y * 2] >> 7 - x & 1 | (data[y * 2 + 1] >> 7 - x & 1) * 2 for x in range(8)] for y in range(rows)]
    number, at = FLOOR_TILES
    floor = [[*pixels(number, at + n, 8), *pixels(number, at + n + 0x20, 8)] for n in (0, 0x10)]
    left = pixels(*EASEL_TILES, 32)
    middle = [[row[7]] * 8 if y < 26 else [0] * 8 for y, row in enumerate(left)]  # (its legs are at the sides)
    def tile(part, first):
        # its colors: 1 black, 2 orange (the canvas: rows 8 to 21), 3 light. The floor's: 0 light, 1 the wood, 2 dark
        behind = floor[part is left]
        canvas = first in (8, 16)  # (the floor's lightest color is the white there)
        return "".join(str({0: max(under, 1) if canvas else under, 1: 3, 2: 0 if 8 <= y < 22 else 2, 3: 2}[color])
                       for y in range(first, first + 8) for color, under in zip(part[y], behind[y % 8 + 8 * (first in (8, 16))]))
    def eight(text):
        return " ".join(text[n:n + 8] for n in range(0, 64, 8))
    return b"".join(minigameart.small(eight(tile(part, first))) for part, first in ((left, 0), (left, 8), (left, 16), (middle, 0), (middle, 16), (left, 24), (middle, 24)))


def addRooms(rom, bank, frame, look):
    """The pictures and what Link can walk on. look: an object's four tiles and their attributes"""
    def put(at, data):
        assert not any(bank[at - 0x4000:at - 0x4000 + len(data)]), "in use"
        bank[at - 0x4000:at - 0x4000 + len(data)] = data
    number, places = CHEST_TILES
    put(PICTURES, frame + b"".join(bytes(rom.banks[number][at:at + 16]) for at in places) + b"".join(minigameart.small(text) for text in TILES) + easel(rom))
    def mixed(numbers):  # a door in the wall: only the two inner columns are the door's
        (left, l), (right, r) = (look(n) for n in numbers)
        outer, o = look(0x21 if numbers[0] in (0x2D, 0x43) else 0x22)
        return [([outer[0], left[1], outer[2], left[3]], [o[0], l[1], o[2], l[3]]), ([right[0], outer[1], right[2], outer[3]], [r[0], o[1], r[2], o[3]])]
    wall = lambda y: [look(0x23), *[look(0x0D)] * 8, look(0x24)]
    def frameOf(top, bottom):
        rows = [[look(0x25), *[look(0x21)] * 8, look(0x26)], *(wall(y) for y in range(1, 7)), [look(0x27), *[look(0x22)] * 8, look(0x28)]]
        rows[0][2] = rows[0][7] = look(0xC7)
        if top:
            rows[0][4:6] = mixed(top)
        rows[7][4:6] = mixed(bottom) if bottom[0] != 0xC1 else [look(0xC1), look(0xC2)]
        return rows
    colored = lambda number, slot: (look(number)[0], [slot] * 4)
    chest = ([4, 4, 6, 6], [5, 0x25, 5, 0x25])
    def carpets(slot):
        rows = frameOf((0x2D, 0x2E), (0x8C, 0x08))
        for y in range(2, 6):
            rows[y][2:8] = [colored(0xCC, slot)] * 6
        for x in CHEST_X:
            rows[CHEST_Y][x] = chest
        return rows
    last = frameOf(None, (0x8C, 0x08))
    for y in range(1, 7):
        last[y][1:9] = [colored(0xDA, 3)] * 8
    for y in (2, 3):
        last[y][3:7] = [colored(0xCC, 7)] * 4
    front, stairs = ([7] * 4, [7] * 4), ([8] * 4, [7] * 4)
    last[4][3:7] = [front, stairs, stairs, front]
    def cells(rows, which):
        data = bytearray(0x200)
        for y, row in enumerate(rows):
            for x, what in enumerate(row):
                for n in range(4):
                    data[(y * 2 + n // 2) * 32 + x * 2 + n % 2] = what[which][n]
        return data
    def middle(data, tiles):  # the last room's chest is between two squares
        for n, tile in enumerate(tiles):
            data[(4 + n // 2) * 32 + 9 + n % 2] = tile
        return data
    first = frameOf((0x2D, 0x2E), (0xC1, 0xC2))
    pages = [cells(first, 0), cells(carpets(6), 0), middle(cells(last, 0), chest[0]), cells(first, 1), cells(carpets(6), 1), cells(carpets(7), 1), middle(cells(last, 1), chest[1])]
    white = 0x7F                # (a tile with color 0 only)
    top, canvas, end, middle_top, middle_end, legs, middle_legs = range(EASEL_TILE, EASEL_TILE + 7)
    for y, (left, middle) in enumerate(((top, middle_top), (canvas, white), (canvas, white), (end, middle_end), (legs, middle_legs))):
        for x, tile in enumerate((left, middle, left)):
            at = (EASEL[1] // 8 - 5 + y) * 32 + EASEL[0] // 8 - 1 + x
            pages[0][at], pages[3][at] = tile, (0x20 if x == 2 else 0) | (0 if y in (0, 4) else 3)  # (the floor's colors, or those with white)
    for n, data in enumerate(pages):
        bank[PAGES - 0x4000 + n * 0x200:PAGES - 0x4000 + n * 0x200 + 0x200] = data
    solid, floor = 0xDE, 0x0D
    def walls(bottom, things):
        rows = [[0x25, *[0x21] * 8, 0x26], *([0x23, *[floor] * 8, 0x24] for _ in range(6)), [0x27, 0x22, 0x22, 0x22, *bottom, 0x22, 0x22, 0x22, 0x28]]
        rows[0][4:6] = [solid] * 2
        for x, y in things:
            rows[y][x] = solid
        return b"".join(bytes([0xFF, *row, *[0xFF] * 5]) for row in rows)
    put(SOLID, walls((0xC1, 0xC2), ()) + walls((floor, floor), [(x, CHEST_Y) for x in CHEST_X]) + walls((floor, floor), [(4, 2), (5, 2), *((x, y) for x in (3, 6) for y in (2, 3, 4))]))


def sprites():
    return ((bytes(0x20) + minigameart.sprite(STAR_SPRITE)).ljust(0x80, b"\0") + minigameart.newItems()).ljust(0x100, b"\0")
