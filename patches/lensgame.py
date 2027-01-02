"""The minigame with the lens (patches/minigames.py): five rooms with two chests each. One has the key to the next room, the other one some rupees, and that is the end.
The Magnifying Lens shows which is right. In the sixth room is the prize.

It is all one room of the game, LENS. The others are only drawn: the background has space for two screens, one above the other, and the view goes up to the
one that was drawn last (patches/minigamecode.py has the gallery, and what both use)."""
from patches import minigameart

HOST, TABLE = (0x80, 0x68), 0x50  # where the bear is, and the height of his table above him (a text at the top covers neither)
AMOUNTS = (1, 5, 10, 20, 50)    # what is in the wrong chest of each room
AGAIN = 100                     # the last chest, once the prize is gone
COLORS = {"green": ((18, 28, 18), (3, 18, 8), (1, 10, 5)), "blue": ((18, 25, 31), (5, 13, 28), (2, 6, 16)), "red": ((31, 25, 21), (28, 4, 6), (15, 1, 4)),
          "purple": ((28, 22, 31), (17, 7, 25), (9, 2, 14)), "gold": ((31, 31, 21), (29, 22, 4), (19, 12, 1))}
ROOMS = ("green", "blue", "blue", "red", "purple", "gold")
RUPEES = (0, 3, 3, 2, 5)        # the sprite palettes of these rupees. 5 gets the purple of PURPLE
PURPLE = ((31, 31, 31), (0, 0, 0), (20, 6, 28), (31, 23, 17))
STAR = ((31, 31, 31), (31, 31, 26), (31, 28, 10), (0, 0, 0))  # the sparkle has 7
GOLD_FLOOR = ((31, 31, 21), (25, 18, 5), (21, 14, 2), (11, 7, 1))
WOOD = ((29, 19, 8), (18, 8, 2), (8, 3, 1), (0, 0, 0))
CHEST_X, CHEST_Y = (3, 6), 3    # the chests' squares
SHOUT = {"lost": 0xE1, "won": 0xE2, "left": 0xE3}  # G_STEP as he comes back to the bear

TEXT_IDS = {"lens_hello": 0x144, "lens_more": 0x145, "lens_paid": 0x146, "lens_no": 0x147, "lens_poor": 0x148, "lens_lost": 0x149, "lens_won": 0x14A, "lens_leaves": 0x14B}
TEXTS = {
    "lens_hello": ("Mmm, hello, little one! Five rooms, two chests in each. Pick the right ones, and my treasure is yours! 20 {RUPEES}! Hungry for it?", "Yes  No"),
    "lens_more": ("Mmm, back for seconds? 20 {RUPEES}!", "Yes  No"),
    "lens_paid": ("Yum, thank you! The door is open. Follow your nose!", None),
    "lens_no": ("No? More honey for me, then.", None),
    "lens_poor": ("Ohh... your purse is as empty as my belly. Come back with more {RUPEES}!", None),
    "lens_lost": ("Aww, that was a bad apple! Cheer up, little one.", None),
    "lens_won": ("Mmm! What a nose you have!", None),
    "lens_leaves": ("Ohh? You don't want your treat?", None),
}
# 8x8 each: the left half of a chest: its closed and its open lid, and what is below. The front of the platform, its stairs
TILES = ("""
    33333333 30000000 30000000 30000000 30000000 31111111 33333333 30000033""", """
    33333333 31111111 32222222 32222222 32222222 33333333 33333333 30000033""", """
    30000030 30000033 30000000 30000000 31111111 33333333 22222222 33333333""", """
    33333333 11111111 22222223 22222223 22222223 22222223 22222223 33333333""", """
    00000000 11111111 11111111 22222222 00000000 11111111 11111111 22222222""")
TABLE_SET = 144                 # its set of sprites (patches/minigamecode.py Sprites)
SPRITES = ("""
    ........ ........ ........ ...2.... ...1.... ..212... 2111112. ..212... ...1.... ...2.... ........ ........ ........ ........ ........ ........""", """
    ........ ..3333.. .311113. 31133113 313..313 31133113 .311113. ..3113.. ...313.. ...3113. ...3133. ...3113. ...3133. ...333.. ........ ........""", """
    ...11... ..1331.. .133221. 13322221 13222221 13222221 13222221 13222221 13222221 13222221 13222221 .122221. ..1221.. ...11... ........ ........""")

PAGES = 0x7000                  # $100 each: the tiles of the front room, of a room with two chests and of the last one (two each: its upper and lower half), then the attributes of the
                                # front room, of the rooms with the carpet in palette 6, in 7, and of the last one
SOLID = 0x7E00                  # $80 each, of these three
PICTURES = 0x4500

CONSTANTS = """
L_ROOM      := G_STEP + 20      ; which room he is in: 0: the bear's, 1 to 6
L_RIGHT     := G_STEP + 21      ; 0: the left chest has the key, 1: the right one
L_TIME      := G_STEP + 22
L_HALF      := G_STEP + 23      ; the half of the background that is in view: 0: the upper one, $80: the lower one
L_OPEN      := G_STEP + 24      ; bit 0, 1: this chest is open, 2: the door
L_FLOATS    := G_STEP + 25      ; what comes out of a chest: 0: nothing, 1: a key, 2: rupees. Where it is
L_X         := G_STEP + 26
L_Y         := G_STEP + 27
L_BACK      := G_STEP + 28      ; he was brought back here: SHOUT
"""

# Steps (G_STEP): 0: he walks around, 1: a text with more to come (G_HARD), 2: the next room is drawn, 3: the view goes up, 4: a chest opens, 5: he has lost
CODE = """
Lens:
    ldh  a, [$FFEE]             ; hActiveEntityPosX: the table's entity is farther right
    cp   $88
    jp   z, LensTable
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
    call LensBear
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
; He is back with the bear. a: SHOUT
LensBack:
    ld   [G_STEP], a
    ld   a, $78
    ld   [$D403], a             ; wWarp0
    ld   a, $01
    ld   [$D401], a
    ldh  [$FFBC], a             ; hContinueMusicAfterWarp
    ld   a, $10
    ld   [$D402], a
    ld   a, $60
    ld   [$D404], a
    ld   a, $68
    ld   [$D405], a
    jp   $0C83                  ; ApplyMapFadeOutTransition

; ---- The bear. He goes down with the room as the view goes up
LensBear:
    ld   a, [L_ROOM]
    and  a
    ret  nz
    ldh  [$FFF1], a             ; hActiveEntitySpriteVariant
    ldh  a, [$FFE7]             ; he stirs
    and  $20
    ld   hl, .stirs
    jr   z, .upper
    ld   hl, .stirs2
.upper:
    ld   a, [G_PAN]
    add  a, %(host_y)d - 8
    cp   $81
    jr   nc, .hidden
    ldh  [$FFEC], a             ; hActiveEntityVisualPosY
    push hl
    ld   c, $03
    call $3CE6                  ; RenderActiveEntitySpritesRect
    pop  hl
    ld   a, $03
    call $3DA0
.hidden:
    ld   a, [$C123]
    ld   c, a
    ld   b, $00
    ld   a, [G_PAN]
    add  a, %(host_y)d + 8
    cp   $81
    jr   nc, .gone
    ldh  [$FFEC], a
    ld   hl, .stands
    ld   c, $03
    call $3CE6
    ld   a, $03
    call $3DA0
.gone:
    ld   a, [$C123]
    ld   c, a
    ld   b, $00
    call $3D8A
    ld   a, [G_PAN]
    and  a
    ret  nz
    call $3B5A                  ; CheckLinkCollisionWithEnemy
    ret  nc
    call $0CBE                  ; CopyLinkFinalPositionToPosition
    jp   $0CB6                  ; ResetPegasusBoots
.stirs:
    db   $00, $00, $70, $03, $00, $08, $72, $03, $00, $10, $74, $03
.stirs2:
    db   $00, $00, $70, $03, $00, $08, $74, $23, $00, $10, $72, $23
.stands:
    db   $00, $00, $76, $03, $00, $08, $78, $03, $00, $10, $78, $23

; The table, as the gallery's
LensTable:
    ld   a, [L_ROOM]
    and  a
    ret  nz
    ld   a, [G_PAN]
    cp   $31
    ret  nc
    ld   a, [$C19F]             ; wDialogState: with a text below the table is not in view
    cp   $81
    jr   nc, .empty
    call Status
    bit  4, [hl]
    jr   nz, .empty
    ld   a, [G_PAN]
    add  a, %(lens_table)d - 10
    ldh  [$FFEC], a
    ld   a, $04                 ; RenderDroppedKey
    rst  8
.empty:
    ld   d, $88
    ld   e, %(lens_table)d + $40
    ld   a, $09
    call Two
    call $3D8A
    ld   a, [G_PAN]
    and  a
    ret  nz
    call $3B5A
    jr   nc, .beside
    call $0CBE
    call $0CB6
.beside:
    call Runs
    ret  nz
    ld   a, [G_STEP]
    and  a
    ret  nz
    call AtTable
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

; ---- He walks around
LensWalks:
    ld   a, [L_ROOM]
    and  a
    jr   nz, .room
    ld   a, [L_BACK]            ; he was brought back
    and  a
    jr   z, .door
    ld   e, a
    xor  a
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
    call AtTable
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
    ld   hl, L_OPEN
    set  2, [hl]
    ld   a, $04                 ; NOISE_SFX_DOOR_UNLOCKED
    ldh  [$FFF4], a
    ld   a, $02                 ; JINGLE_PUZZLE_SOLVED
    ldh  [$FFF2], a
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
    jp   z, Prize
    ld   a, $50
    ld   [L_X], a
    ld   a, $2C
    ld   [L_Y], a
    ld   a, $02
    ld   [L_FLOATS], a
    ld   a, $04
    ld   [G_STEP], a
    ld   a, $30
    ld   [L_TIME], a
    ld   a, $01                 ; JINGLE_TREASURE_FOUND
    ldh  [$FFF2], a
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
    cp   $1C
    ret  c
    ld   hl, L_Y
    dec  [hl]
    ret
.out:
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
    ld   [hl], a                ; the key opens the door
    ld   hl, L_OPEN
    set  2, [hl]
    ld   a, $04
    ldh  [$FFF4], a
    ld   a, $02                 ; JINGLE_PUZZLE_SOLVED
    ldh  [$FFF2], a
    jp   LensChanged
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
    ld   hl, .purple
    ld   de, $DC50 + 5 * 8      ; wObjPal1
    call .sprites
    ld   de, $DC50 + 7 * 8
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
.purple:
    db   %(purple)s, %(star)s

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
    ld   hl, L_ROOM             ; (the bear and his table are the last room's still: LensPans)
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
    ld   e, a
    ld   a, [L_X]
    ld   d, a
    ld   a, [L_Y]
    ld   h, a
    ld   a, e
    dec  a
    ld   e, h
    ld   a, $0F + 1
    jr   z, .one
    ld   a, [L_ROOM]
    add  a, $10
.one:
    jp   One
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
    return {**{"s_" + name: n for name, n in SHOUT.items()}, "host_x": HOST[0], "host_y": HOST[1], "set": TABLE_SET, "lens_table": TABLE, "lens_again": AGAIN, "amounts": ", ".join(map(str, AMOUNTS)),
            "colors": ", ".join(data((*COLORS[name], (0, 0, 0))) for name in ROOMS), "purple": data(PURPLE), "star": data(STAR), "lens_solid": SOLID, "lens_pictures": PICTURES, "lens_pages": PAGES}


def addRooms(rom, bank, frame, look):
    """The pictures and what Link can walk on. look: an object's four tiles and their attributes"""
    def put(at, data):
        assert not any(bank[at - 0x4000:at - 0x4000 + len(data)]), "in use"
        bank[at - 0x4000:at - 0x4000 + len(data)] = data
    put(PICTURES, frame + b"".join(minigameart.small(text) for text in TILES))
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
    table = minigameart.sprite(minigameart.TABLE)
    return (table + b"".join(minigameart.sprite(text) for text in SPRITES)).ljust(0x100, b"\0")
