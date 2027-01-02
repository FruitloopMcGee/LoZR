"""The minigames themselves (patches/minigames.py has their rooms): the code of ENTITY, which is in each of these rooms. In the hall it opens the doors, in a game's room it is who
runs it: it stands there, takes the rupees, and the game is its own doing, too.

A game's sprites are 8 pictures of 8x16, which the LoZR core takes straight from the ROM in the place of the sprites $F0 to $FF (patches/roompieces.py Pictures asks GamePictures)."""
from patches import banks, minigameart

BANK, CODE = banks.MINIGAMES, 0x5000
SPRITES = 0x6000                                # the sprites' pictures, $100 for each game that has any
ENTITY = 0x1D                                   # the game does not use it
LIKE = 0xD3                                     # to the game it is as the rabbits of the village: Link can't walk through it, nothing harms it
STATE = 0xB5D0                                  # save memory, free: 48 bytes
TEXT_IDS = {"gallery": 0x241, "poor": 0x242, "won": 0x243, "again": 0x244, "good": 0x245, "lost": 0x247}
TEXTS = {
    "gallery": ("Shooting gallery! Hit all 10 targets for the big prize! Mind the hands! 12 arrows for 20 {RUPEES}!", "Play No"),
    "poor": ("You can't pay for that!", None),
    "won": ("Perfect! The big prize is yours!", None),
    "again": ("Perfect, again! Here are 100 {RUPEES}!", None),
    "good": ("Well done! Here are 30 {RUPEES}!", None),
    "lost": ("Not this time. Come on, one more!", None),
}
# The targets roll along the upper rail, to the left. In front of them, on the lower one, hands go to the right, and an arrow doesn't get past these. All as fast: a pixel a frame.
# The pixels from one to the next
TARGETS_APART, HANDS_APART = 48, 44
ARROWS, PERFECT, GOOD = 12, 10, 8
PRICE, GOOD_PRIZE, AGAIN_PRIZE = 20, 30, 100

CONSTANTS = """
G_STEP      := $%04X            ; 0: nothing, 1: he was asked, 2: Link plays, 3: it is over
G_TIME      := G_STEP + 1
G_NEXT      := G_STEP + 2       ; the next target
G_HITS      := G_STEP + 3
G_LEFT      := G_STEP + 4       ; arrows
G_WAIT      := G_STEP + 5       ; until he can shoot again
G_DONE      := G_STEP + 6       ; so many targets are gone
G_SET       := G_STEP + 7       ; where the sprites' pictures are (high byte), and for how many more frames
G_SHOWN     := G_STEP + 8
G_PIPS      := G_STEP + 9       ; (10) each target: 0: to come, 1: hit, 2: missed
G_TARGETS   := G_STEP + 20      ; (4 times 4) its number + 1 (0: none), x, and a part of a pixel, how long it still bursts
G_ARROWS    := G_STEP + 36      ; (3 times 2) x, y (0: none)
G_HAND      := G_STEP + 42      ; how far the first hand is
""" % STATE

CODE_ASM = CONSTANTS + """
    jp   Entity                 ; +0

; c: which entity it is
Entity:
    call $27D0                  ; EnableSRAM
    ldh  a, [$FFF6]             ; hMapRoom
    sub  $%(hall)02X
    cp   $04
    jp   c, Hall
    cp   $%(gallery)02X - $%(hall)02X
    jp   z, Gallery
    ret

; z: the game runs (no text, no menu, the room does not change)
Runs:
    ld   a, [$DB95]
    cp   $0B
    ret  nz
    ld   a, [$C16B]
    cp   $04
    ret  nz
    ld   a, [$C19F]             ; wDialogState
    ld   hl, $C1A8
    or   [hl]
    ld   hl, $C14F
    or   [hl]
    ld   hl, $C124
    or   [hl]
    ret

; The first time in this room -> z
First:
    ld   hl, $C290              ; wEntitiesStateTable
    add  hl, bc
    ld   a, [hl]
    and  a
    ret  nz
    inc  [hl]
    ld   hl, G_STEP
    ld   e, 43
.none:
    ld   [hl+], a
    dec  e
    jr   nz, .none
    ldh  a, [$FFBF]             ; hNextDefaultMusicTrack: that of the other minigames
    cp   $02
    jr   z, .music
    ld   a, $02
    ldh  [$FFBF], a
    ld   [$D368], a
.music:
    xor  a
    ret

; ---- The hall: he walks against a door
Hall:
    push af
    call First
    call Runs
    pop  de                     ; (d: the screen)
    ret  nz
    ldh  a, [$FFCB]             ; hPressedButtonsMask: up
    and  $04
    ret  z
    ldh  a, [$FF99]             ; hLinkPositionY
    cp   $%(door_y)02X
    ret  nc
    ld   a, d
    add  a, a
    ld   e, a
    add  a, a
    add  a, e
    ld   e, a
    ld   d, $00
    ld   hl, .doors
    add  hl, de
    ld   e, $03
.door:
    ld   a, [hl+]
    ld   d, a
    ldh  a, [$FF98]
    sub  d
    add  a, $07
    cp   $0F
    ld   a, [hl+]
    jr   nc, .next
    and  a
    jr   nz, Enter
.next:
    dec  e
    jr   nz, .door
    ret
.doors:
    db   %(doors)s

; He goes into room a
Enter:
    ld   [$D403], a             ; wWarp0
    ld   a, $01
    ld   [$D401], a
    ldh  [$FFBC], a             ; hContinueMusicAfterWarp
    ld   a, $10
    ld   [$D402], a
    ld   a, $50
    ld   [$D404], a
    ld   a, $7C
    ld   [$D405], a
    jp   $0C83                  ; ApplyMapFadeOutTransition

; ---- What all games have
; The sprites' pictures: a: which set
Sprites:
    add  a, HIGH($%(sprites)04X)
    ld   [G_SET], a
    ld   a, $03
    ld   [G_SHOWN], a
    ld   a, $02                 ; wBlockItemUsage: no items here
    ld   [$C50A], a
    ret

; Who runs the game: a rabbit. It hops as he plays
Host:
    ld   a, [G_STEP]
    cp   $02
    ld   a, $00
    jr   nz, .looks
    ldh  a, [$FFE7]             ; hFrameCounter
    rra
    rra
    rra
    rra
    and  $01
.looks:
    ldh  [$FFF1], a             ; hActiveEntitySpriteVariant
    ld   hl, $C340              ; (see One)
    add  hl, bc
    ld   [hl], $82
    ld   de, .variants
    call $3BC0                  ; RenderActiveEntitySpritesPair
    call $3B5A                  ; CheckLinkCollisionWithEnemy
    ret  nc
    call $0CBE                  ; CopyLinkFinalPositionToPosition
    jp   $0CB6                  ; ResetPegasusBoots
.variants:
    db   $50, $01, $52, $01, $52, $21, $50, $21

; -> carry: Link talks to him
Talks:
    ldh  a, [$FF99]
    ld   hl, $FFEF
    sub  [hl]
    add  a, $16
    cp   $2C
    ret  nc
    ldh  a, [$FF98]
    ld   hl, $FFEE
    sub  [hl]
    add  a, $16
    cp   $2C
    ret  nc
    ld   a, $01
    ld   [$C1AD], a             ; wItemUsageContext
    ld   a, [$C134]             ; wDialogCooldown
    ld   hl, $C146              ; wIsLinkInTheAir
    or   [hl]
    jr   nz, .no
    ldh  a, [$FFCC]
    and  $10
    jr   z, .no
    scf
    ret
.no:
    and  a
    ret

; Link pays %(price)d -> carry: he does not have that
Pay:
    ld   a, [$DB5D]             ; wRupeeCountHigh
    and  a
    jr   nz, .pays
    ld   a, [$DB5E]
    cp   $%(price)02d
    ret  c
.pays:
    ld   hl, $DB92              ; wSubstractRupeeBuffer
    jr   Count
; He gets a
Gets:
    ld   hl, $DB90              ; wAddRupeeBuffer
    jr   Count.more
Count:
    ld   a, %(price)d
.more:
    add  a, [hl]
    ld   [hl-], a
    jr   nc, .done
    inc  [hl]
.done:
    and  a
    ret

; The big prize lies on the floor (as what a room's enemies leave behind, patches/droppedKey.py)
Prize:
    push bc
    ld   a, $30                 ; ENTITY_KEY_DROP_POINT
    call $3B86                  ; SpawnNewEntity_trampoline
    jr   c, .full
    ld   hl, $C200
    add  hl, de
    ld   [hl], $50
    ld   hl, $C210
    add  hl, de
    ld   [hl], $70
.full:
    pop  bc
    ret

; -> z: it still lies there
Lies:
    ld   hl, $C3A0
    ld   de, $C280
    ld   a, $10
.entity:
    push af
    ld   a, [de]
    and  a
    jr   z, .next
    ld   a, [hl]
    cp   $30
    jr   z, .found
.next:
    pop  af
    inc  hl
    inc  de
    dec  a
    jr   nz, .entity
    inc  a
    ret
.found:
    pop  af
    xor  a
    ret

; The room's status -> hl
Status:
    ld   h, $DA                 ; wIndoorBRoomStatus
    ldh  a, [$FFF6]
    ld   l, a
    ret

; A sprite: a: which of ONES, d, e: where its middle and its lower edge are. Keeps hl, bc
One:
    push hl
    push bc
    ldh  [$FFF1], a
    ld   a, d
    ldh  [$FFEE], a
    ld   a, e
    ldh  [$FFEC], a
    ld   a, [$C123]             ; wActiveEntityIndex
    ld   c, a
    ld   b, $00
    ld   hl, $C340              ; wEntitiesPhysicsFlagsTable: the game counts so many sprites for it
    add  hl, bc
    ld   [hl], $81
    ld   de, .looks
    call $3C77                  ; RenderActiveEntitySprite
    pop  bc
    pop  hl
    ret
.looks:
    db   $F4, $09, $FA, $08, $FC, $08, $FC, $48, $FE, $0B, $F0, $0A, $F0, $2A, $F6, $09, $F8, $09
; Two beside each other: a: which of PAIRS
Two:
    push hl
    push bc
    ldh  [$FFF1], a
    ld   a, d
    ldh  [$FFEE], a
    ld   a, e
    ldh  [$FFEC], a
    ld   a, [$C123]             ; wActiveEntityIndex
    ld   c, a
    ld   b, $00
    ld   hl, $C340
    add  hl, bc
    ld   [hl], $82
    ld   de, .looks
    call $3BC0
    pop  bc
    pop  hl
    ret
.looks:
    db   $F0, $0A, $F0, $2A, $F2, $0C, $F2, $2C, $F6, $09, $F8, $09

; ---- The shooting gallery
Gallery:
    call First
    jr   nz, .later
    call Status
    ld   a, [hl]
    and  $30                    ; won, but not taken with him
    cp   $20
    call z, Prize
    ld   hl, .colors            ; (the back is dark green here)
    ld   de, $DC10 + 6 * 8      ; wBGPal1
    push bc
    ld   b, $08
.color:
    ld   a, [hl+]
    ld   [de], a
    inc  de
    dec  b
    jr   nz, .color
    pop  bc
    ld   hl, $DDD1              ; wPaletteDataFlags
    set  0, [hl]
.later:
    ld   a, [G_LEFT]            ; (there is a set for each number of arrows)
    call Sprites
    call GalleryDraws
    call $3D8A                  ; CopyEntityPositionToActivePosition
    call Host                   ; (last: the game itself counts these two sprites)
    call Runs
    ret  nz
    ld   a, [G_STEP]
    and  a
    jr   z, .waits
    dec  a
    jr   z, .asked
    dec  a
    jp   z, GalleryPlays
    ld   hl, G_TIME             ; it is over
    dec  [hl]
    ret  nz
    jp   GalleryEnds
.waits:
    call Talks
    ret  nc
    call Lies
    ld   a, $%(won)02X
    jp   z, $237C               ; OpenDialogInTable2
    ld   a, $01
    ld   [G_STEP], a
    ld   a, $%(text)02X
    jp   $237C
.asked:
    xor  a
    ld   [G_STEP], a
    ld   a, [$C177]             ; wDialogAskSelectionIndex
    and  a
    ret  nz
    call Pay
    ld   a, $%(poor)02X
    jp   c, $237C
    ld   hl, G_NEXT
    ld   e, 41
    xor  a
.none:
    ld   [hl+], a
    dec  e
    jr   nz, .none
    ld   a, %(arrows)d
    ld   [G_LEFT], a
    ld   a, $14
    ld   [G_WAIT], a
    ld   [G_TIME], a
    ld   a, $02
    ld   [G_STEP], a
    ld   a, $13                 ; JINGLE_VALIDATE
    ldh  [$FFF2], a
    ret

.colors:
    db   %(colors)s

GalleryEnds:
    xor  a
    ld   [G_STEP], a
    ld   a, [G_HITS]
    cp   %(perfect)d
    jr   z, .all
    cp   %(good)d
    jr   nc, .most
    ld   a, $1D                 ; JINGLE_WRONG_ANSWER
    ldh  [$FFF2], a
    ld   a, $%(lost)02X
    jp   $237C
.most:
    ld   a, %(good_prize)d
    call Gets
    ld   a, $%(good_text)02X
    jp   $237C
.all:
    call Status
    bit  4, [hl]
    jr   nz, .again
    set  5, [hl]
    ld   a, [hl]
    ldh  [$FFF8], a             ; hRoomStatus
    ld   a, $02                 ; JINGLE_PUZZLE_SOLVED
    ldh  [$FFF2], a
    call Prize
    ld   a, $%(won)02X
    jp   $237C
.again:
    ld   a, %(again_prize)d
    call Gets
    ld   a, $%(again)02X
    jp   $237C

GalleryPlays:
    push bc
    call .comes
    call .shoots
    call .fly
    call .move
    pop  bc
    ld   a, [G_DONE]
    cp   %(perfect)d
    ret  nz
    ld   a, $03
    ld   [G_STEP], a
    ld   a, $38
    ld   [G_TIME], a
    ret

; The next target comes
.comes:
    ld   a, [G_NEXT]
    cp   %(perfect)d
    ret  nc
    ld   hl, G_TIME
    dec  [hl]
    ret  nz
    inc  [hl]                   ; (if there is no space: in the next frame)
    inc  a
    ld   d, a
    ld   hl, G_TARGETS
    ld   bc, $0004
    ld   e, c
.place:
    ld   a, [hl]
    and  a
    jr   z, .here
    add  hl, bc
    dec  e
    jr   nz, .place
    ret
.here:
    ld   a, d
    ld   [hl+], a
    ld   [G_NEXT], a
    ld   a, $90
    ld   [hl+], a
    xor  a
    ld   [hl+], a
    ld   [hl], a
    ld   a, %(targets_apart)d
    ld   [G_TIME], a
    ret

; A or B
.shoots:
    ld   hl, G_WAIT
    ld   a, [hl]
    and  a
    jr   z, .ready
    dec  [hl]
    ret
.ready:
    ldh  a, [$FFCC]
    and  $30
    ret  z
    ld   a, [G_LEFT]
    and  a
    jr   z, .empty
    ld   hl, G_ARROWS + 1
    ld   e, $03
.arrow:
    ld   a, [hl]
    and  a
    jr   z, .free
    inc  hl
    inc  hl
    dec  e
    jr   nz, .arrow
    ret
.empty:
    ld   a, $09                 ; JINGLE_BUMP
    ldh  [$FFF2], a
    ret
.free:
    ldh  a, [$FF99]
    sub  $08
    ld   [hl-], a
    ldh  a, [$FF98]
    ld   [hl], a
    ld   hl, G_LEFT
    dec  [hl]
    ld   a, $0C
    ld   [G_WAIT], a
    ld   [$C14C], a             ; wIsShootingArrow
    ld   a, $02                 ; he looks up
    ldh  [$FF9E], a
    ld   a, $0A                 ; NOISE_SFX_SHOOT_ARROW
    ldh  [$FFF4], a
    ret

; The arrows
.fly:
    ld   hl, G_ARROWS
    ld   e, $03
.each:
    push de
    push hl
    ld   a, [hl+]
    ld   b, a                   ; b, c: where it is
    ld   a, [hl]
    and  a
    jr   z, .flown
    sub  $05
    cp   $28
    jr   nc, .on
    xor  a
.on:
    ld   [hl], a
    ld   c, a
    and  a
    call nz, .strikes
.flown:
    pop  hl
    pop  de
    inc  hl
    inc  hl
    dec  e
    jr   nz, .each
    ret
; b, c: where it is, hl: its y. Does a hand stop it, or does it hit a target?
.strikes:
    ld   a, $4E                 ; the lower edge of that rail - the arrow's tip, which is 14 above its own lower edge
    sub  c
    cp   $10
    jr   nc, .past
    push hl
    ld   a, [G_HAND]
    add  a, $10
.hand:
    ld   d, a
    sub  b
    add  a, $09
    cp   $13
    jr   c, .stopped
    ld   a, d
    add  a, %(hands_apart)d
    cp   $91
    jr   c, .hand
    pop  hl
    ret
.stopped:
    ld   a, $16                 ; JINGLE_SHIELD_TING
    ldh  [$FFF2], a
    pop  hl
    ld   [hl], $00
    ret
.past:
    ld   a, $3E
    sub  c
    cp   $10
    ret  nc
    push hl
    ld   hl, G_TARGETS
    ld   e, $04
.one:
    push hl
    ld   a, [hl+]
    and  a
    jr   z, .no
    ld   d, a                   ; (which, + 1)
    ld   a, [hl+]
    sub  b
    add  a, $08
    cp   $11
    jr   nc, .no
    inc  hl
    ld   a, [hl]
    and  a
    jr   nz, .no                ; (it bursts already)
    ld   [hl], $0C              ; hit
    ld   e, d
    ld   d, $00
    ld   hl, G_PIPS - 1
    add  hl, de
    ld   [hl], $01
    ld   hl, G_HITS
    inc  [hl]
    ld   hl, G_DONE
    inc  [hl]
    ld   a, $03                 ; JINGLE_ENEMY_HIT
    ldh  [$FFF2], a
    pop  hl
    pop  hl
    ld   [hl], $00
    ret
.no:
    pop  hl
    ld   a, l
    add  a, $04
    ld   l, a
    dec  e
    jr   nz, .one
    pop  hl
    ret

; The hands and the targets
.move:
    ld   hl, G_HAND
    inc  [hl]
    ld   a, [hl]
    cp   %(hands_apart)d
    jr   c, .hands
    ld   [hl], $00
.hands:
    ld   hl, G_TARGETS
    ld   e, $04
.target:
    push hl
    ld   a, [hl]
    and  a
    jr   z, .moved
    ld   d, a
    inc  hl
    inc  hl
    inc  hl
    ld   a, [hl]
    and  a
    jr   z, .rolls
    dec  [hl]
    jr   nz, .moved
    jr   .gone                  ; it has burst
.rolls:
    dec  hl
    dec  hl
    dec  [hl]
    ld   a, [hl]
    cp   $10
    jr   nz, .moved
    push de                     ; it got away
    ld   e, d
    ld   d, $00
    ld   hl, G_PIPS - 1
    add  hl, de
    ld   [hl], $02
    ld   hl, G_DONE
    inc  [hl]
    pop  de
.gone:
    pop  hl
    push hl
    ld   [hl], $00
.moved:
    pop  hl
    ld   a, l
    add  a, $04
    ld   l, a
    dec  e
    jr   nz, .target
    ret

GalleryDraws:
    ld   a, [G_STEP]
    cp   $02
    ret  c
    push bc
    ld   a, [G_HAND]            ; the hands (the first ones are in front)
    add  a, $10
.hand:
    ld   d, a
    push de
    ld   e, $40
    ld   bc, $0207              ; (which pair, which halves)
    call Sides
    pop  de
    ld   a, d
    add  a, %(hands_apart)d
    cp   $91
    jr   c, .hand
    ld   hl, G_TARGETS          ; the targets
    ld   b, $04
.target:
    push hl
    push bc
    ld   a, [hl+]
    and  a
    jr   z, .drawn
    ld   a, [hl+]
    ld   d, a
    ld   e, $30
    inc  hl
    ld   a, [hl]
    and  a
    jr   nz, .bursts
    ld   bc, $0005
    call Sides
    jr   .drawn
.bursts:
    ld   a, $01
    call Two
.drawn:
    pop  bc
    pop  hl
    ld   a, l
    add  a, $04
    ld   l, a
    dec  b
    jr   nz, .target
    ld   hl, G_ARROWS           ; those that fly
    ld   b, $03
.arrow:
    ld   a, [hl+]
    ld   d, a
    ld   a, [hl+]
    ld   e, a
    and  a
    ld   a, $00
    call nz, One
    dec  b
    jr   nz, .arrow
    ld   hl, G_PIPS             ; a mark for each one he hit: 5 above, 5 below, two in a sprite
    ld   d, $40
    ld   b, $05
.mark:
    push hl
    push de
    ld   a, [hl]
    cp   $01
    ld   e, $00
    jr   nz, .above
    ld   e, $01
.above:
    ld   a, l
    add  a, $05
    ld   l, a
    ld   a, [hl]
    cp   $01
    jr   nz, .below
    set  1, e
.below:
    ld   a, e
    and  a
    jr   z, .noMark
    ld   hl, .marks - 1
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ld   a, [hl]
    ld   e, $20
    call One
.noMark:
    pop  de
    pop  hl
    inc  hl
    ld   a, d
    add  a, $08
    ld   d, a
    dec  b
    jr   nz, .mark
    ld   de, $1850              ; how many arrows he still has, on the counter
    xor  a
    call One
    ld   de, $2250
    ld   a, $04
    call One
    pop  bc
    ret
.marks:
    db   $02, $03, $01

; Something 16 wide comes out at the sides of the room: there only the half that is out. d, e: where, b: which of PAIRS, c: which of ONES its left half is (then the right one)
Sides:
    ld   a, d
    cp   $18
    jr   c, .left
    cp   $89
    ld   a, b
    jp   c, Two
    ld   a, d
    sub  $04
    ld   d, a
    ld   a, c
    jp   One
.left:
    add  a, $04
    ld   d, a
    ld   a, c
    inc  a
    jp   One
"""


def addCode(rom, rooms, doors):
    """rooms: {game: its room}. doors: for each screen of the hall [(x, the room behind it)]"""
    from assembler import Assembler
    from utils import formatText
    low = lambda name: TEXT_IDS[name] & 0xFF
    listed = [n for screen in doors for x, room in (*screen, *((0, None),) * (3 - len(screen))) for n in (x, (room or 0) & 0xFF)]
    asm = Assembler()
    asm.process(CODE_ASM % {"hall": 0x6C, "gallery": rooms["gallery"] & 0xFF, "door_y": 0x44, "doors": ", ".join(map(str, listed)), "sprites": SPRITES, "price": PRICE, "won": low("won"),
                            "text": low("gallery"), "poor": low("poor"), "arrows": ARROWS, "perfect": PERFECT, "good": GOOD, "lost": low("lost"), "good_prize": GOOD_PRIZE, "good_text": low("good"),
                            "again_prize": AGAIN_PRIZE, "again": low("again"), "targets_apart": TARGETS_APART, "hands_apart": HANDS_APART,
                            "colors": ", ".join(str(n) for color in minigameart.GALLERY_BACK for n in (color[0] | color[1] << 5 | color[2] << 10).to_bytes(2, "little"))}, base_address=CODE, bank=BANK)
    asm.link()
    code, bank = list(asm.getSections())[0].data, rom.banks[BANK]
    assert not any(bank[CODE - 0x4000:]) and CODE + len(code) <= SPRITES
    bank[CODE - 0x4000:CODE - 0x4000 + len(code)] = code
    for left in range(ARROWS + 1):
        data = b"".join(minigameart.sprite(text) for text in (*minigameart.GALLERY_SPRITES, minigameart.number(left)))
        assert len(data) == 0x100
        bank[SPRITES - 0x4000 + left * 0x100:SPRITES - 0x4000 + left * 0x100 + len(data)] = data
    for name, number in TEXT_IDS.items():
        assert bytes(rom.texts[number]) in (b"", b"\xFF"), "text %03X is in use" % number
        text, ask = TEXTS[name]
        rom.texts[number] = formatText(text, ask=ask)
    rom.banks[0x20][ENTITY * 3:ENTITY * 3 + 3] = bytes((CODE & 0xFF, CODE >> 8, BANK))
    for table in (0x0000, 0x00FB, 0x01F6, 0x02F1, 0x03EC):  # by entity: physics, hitbox, what hits it, options
        rom.banks[3][table + ENTITY] = rom.banks[3][table + LIKE]
