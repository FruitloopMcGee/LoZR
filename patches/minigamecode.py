"""The minigames themselves (patches/minigames.py has their rooms): the code of ENTITY, which is in each of these rooms. In the hall it opens the doors, in a game's room it is who
runs it: it stands there, takes the rupees, and the game is its own doing, too.

A game's sprites are 8 pictures of 8x16, which the LoZR core takes straight from the ROM in the place of the sprites $F0 to $FF (patches/roompieces.py Pictures asks GamePictures)."""
from patches import banks, chestgame, lensgame, minigameart

BANK, CODE = banks.MINIGAMES, 0x5000
SPRITES_BANK = banks.MINIGAME_SPRITES           # the sprites' pictures, sets of $100 (and the next two banks)
ABOVE, ABOVE_LOOKS, SOLID = 0x4600, 0x4700, 0x4800  # the gallery: what is above the screen (tiles, their attributes), what Link can walk on while he plays and else
FRONT, FRONT_LOOKS = 0x4900, 0x4A00             # and the upper half of the front room, with the drapes
ENTITY = 0x1D                                   # the game does not use it
LIKE = 0xD3                                     # to the game it is as the animals of the village: Link can't walk through it, nothing harms it
STATE = 0xB5D0                                  # save memory, free: 48 bytes
TEXT_IDS = {"hello": 0x241, "more": 0x248, "again": 0x228, "thanks": 0x229, "challenge": 0x22A, "business": 0x240, "no": 0x141, "poor": 0x242, "won": 0x243, "aww": 0x244, "full": 0x142,
            "good": 0x245, "lost": 0x247, "leaves": 0x143}
TEXTS = {
    "hello": ("Hey kid! Welcome to the Shooting Gallery! 20 {RUPEES} gets you a bow and some arrows. Break 10 targets and win a prize! Whattaya say, give it a try?", "Yes  No"),
    "more": ("Hey kid, play again? Only 20 {RUPEES}!", "Yes  No"),              # from the second time on
    "again": ("...Again?", "Yes  No"),                                          # once he has won the hard game
    "thanks": ("Thanks kid!", None),                                            # he pays. The first prize is still there
    "challenge": ("Heh heh... Thanks kid, I made it more of a challenge this time!", None),
    "business": ("C'mon kid, don't put me out of business...", None),
    "no": ("Too bad. Maybe later.", None),
    "poor": ("Thanks kid!\n...\nWait a sec... you don't have enough {RUPEES}! Come back later with some more money, kid.", None),
    "won": ("WOW! Nice shooting, kid! Take your prize!", None),
    "aww": ("Aww man! Here's your prize...", None),                             # the hard game
    "full": ("Aww man! Here's your prize...\nWait a sec, you can't carry all this! Take your 20 {RUPEES} back and we'll call it even!", None),
    "good": ("So close, kid! Here's 30 {RUPEES} for trying!", None),
    "lost": ("Ha ha! Better luck next time, kid!", None),
    "leaves": ("Hey kid, don't you want your prize?", None),                    # he goes to the door without it
}
# The targets roll along the upper rail, to the left, without an end. In front of them Shy Guys walk to the right, and an arrow doesn't get past these. All as fast: a pixel a frame.
# In the hard game there are two lines of them, farther apart: the one in front goes to the left.
# The pixels from one to the next: at least so many, and up to 63 more, by chance. There are never more than three of each (with more there are too many sprites)
APART = 18
# A Boo comes out behind the targets now and then, until he is hit. In between he wanders, and comes back at another place: how long he stays, what he is worth, how long he fades when he is hit,
# and how many frames each of the three steps takes when he comes and goes
BOO_STAYS, BOO_PRIZE, BOO_FADES, BOO_STEP = 150, 20, 32, 7
ARROWS, PERFECT, GOOD = 12, 10, 8
PRICE, GOOD_PRIZE = 20, 30
# Once the prize is won it is always the hard game, which is never a check: it pays rupees
HARD_ARROWS, HARD_PRIZE = 15, 200
PLAYED, BEATEN = 3, 6                           # bits of the room's status that nothing else here uses: he has played, he has won the hard game
TABLE = 0x60                                    # the height of the second one of ENTITY in the gallery, above who runs it: the table with the prize. It draws the marks, too, and how many arrows there are

CONSTANTS = """
G_STEP      := $%04X            ; 0: nothing, 1: he was asked, 2: Link walks to the counter, 3: the view goes up, 4: he plays, 5: it is over, 6: the view goes down
G_TIME      := G_STEP + 1       ; until the next target comes
G_NEXT      := G_STEP + 2
G_HITS      := G_STEP + 3
G_LEFT      := G_STEP + 4       ; arrows
G_WAIT      := G_STEP + 5       ; until he can shoot again
G_OVER      := G_STEP + 6       ; when the game is over: until the view goes down. Then how many rupees he gets
G_SET       := G_STEP + 7       ; where the sprites' pictures are (high byte), and for how many more frames
G_SHOWN     := G_STEP + 8
G_ROW2      := G_STEP + 9       ; (every fourth of 9) the other line of Shy Guys: x (0: none)
G_GUY2      := G_STEP + 10      ; until the next one of them comes
G_ASKED     := G_STEP + 12      ; not 0: he was asked at the door if he does not want his prize
G_HARD      := G_STEP + 11      ; 1: the hard game. While there is a text: 2: then the game starts, 3: then he gets G_OVER rupees
G_TARGETS   := G_STEP + 20      ; (4 times 4) 1 (0: none), x, how long it still bursts. The third of each four is a Shy Guy's: his x (0: none)
G_ARROWS    := G_STEP + 36      ; (3 times 2) x, y (0: none)
G_GUY       := G_STEP + 42      ; until the next Shy Guy comes
G_PAN       := G_STEP + 43      ; how far up the view is: 0 to 64
G_BOO       := G_STEP + 44      ; where the Boo is ($FF: he was hit), how long he stays there or hides, how long he still fades. BooState has the rest
G_BOO_TIME  := G_STEP + 45
G_BOO_FADES := G_STEP + 46
G_LOAD      := G_STEP + 47      ; what of the room's pictures still has to get to the video memory: 5 to 1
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
    cp   $%(lens)02X - $%(hall)02X
    jp   z, Lens
    ldh  a, [$FFF6]
    cp   %(chest_tl)d
    jp   z, Chests
    cp   %(chest_tr)d
    jp   z, Chests
    cp   %(chest_main)d
    jp   z, Chests
    cp   %(chest_br)d
    jp   z, Chests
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
    ld   e, 47
.none:
    ld   [hl+], a
    dec  e
    jr   nz, .none
    ld   a, $05                 ; (all its pictures)
    ld   [G_LOAD], a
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
    add  a, $40
    ld   [G_SET], a
    ld   a, $03
    ld   [G_SHOWN], a
    ld   a, $02                 ; wBlockItemUsage: no items here
    ld   [$C50A], a
    ret

; He has the prize, and no game runs: he can use his items again (what he took may be an ambush)
Items:
    ld   a, [G_STEP]
    and  a
    ret  nz
    call Status
    bit  4, [hl]
    ret  z
    xor  a
    ld   [$C50A], a
    ret

; Who runs the game: a rabbit, like those of the village (18:51D8): it looks at Link, and hops a little
Host:
    ld   hl, $C380              ; wEntitiesDirectionTable: where it looks
    add  hl, bc
    ldh  a, [$FFE7]             ; hFrameCounter
    and  $3F
    jr   nz, .looks
    push hl
    ldh  a, [$FF98]
    ld   hl, $FFEE
    sub  [hl]
    ld   d, $06                 ; right
    jr   nc, .across
    cpl
    inc  a
    ld   d, $04                 ; left
.across:
    ld   e, a
    ldh  a, [$FF99]
    ld   hl, $FFEF
    sub  [hl]
    ld   h, $00                 ; down
    jr   nc, .along
    cpl
    inc  a
    ld   h, $02                 ; up
.along:
    cp   e
    ld   a, d
    jr   c, .turned
    ld   a, h
.turned:
    pop  hl
    ld   [hl], a
.looks:
    ldh  a, [$FFE7]
    rra
    rra
    rra
    rra
    and  $01
    add  a, [hl]
    ldh  [$FFF1], a             ; hActiveEntitySpriteVariant
    ldh  a, [$FFE7]             ; the hop: 12 frames of 32
    and  $1F
    cp   $0C
    jr   nc, .stands
    ld   hl, .hop
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ldh  a, [$FFEC]             ; hActiveEntityVisualPosY
    sub  [hl]
    ldh  [$FFEC], a
.stands:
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
    db   $50, $01, $52, $01, $52, $21, $50, $21, $54, $01, $56, $01, $56, $21, $54, $21, $58, $01, $5A, $01, $58, $01, $5A, $01, $5A, $21, $58, $21, $5A, $21, $58, $21
.hop:
    db   1, 1, 2, 2, 3, 3, 3, 3, 2, 2, 1, 1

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

; Link pays -> carry: he does not have that
Pay:
    ld   a, [$DB5D]             ; wRupeeCountHigh
    and  a
    jr   nz, .pays
    ld   a, [$DB5E]
    cp   $%(price)02d
    ret  c
.pays:
    ld   hl, $DB92              ; wSubstractRupeeBuffer
    ld   a, %(price)d
    jr   Count
; He gets a
Gets:
    ld   hl, $DB90              ; wAddRupeeBuffer
Count:
    add  a, [hl]
    ld   [hl-], a
    jr   nc, .done
    inc  [hl]
.done:
    and  a
    ret

; -> carry: he has as many rupees as he can carry, or the price of a game less
Full:
#IF WALLETS
    ld   a, [$DB59]             ; wWallet (patches/wallets.asm)
    ld   e, $99
    cp   $03
    jr   nc, .most
    ld   e, $09
    cp   $02
    jr   nc, .most
    ld   e, $00
.most:
#ELSE
    ld   e, $09
#ENDIF
    ld   a, [$DB5D]
    cp   e
    jr   nz, .no
    ld   a, [$DB5E]
    cp   $%(nearly)02d
    ccf
    ret
.no:
    and  a
    ret

; a: which text (TEXT_IDS, in that order)
Says:
    add  a, a
    ld   e, a
    ld   d, $00
    ld   hl, .texts
    add  hl, de
    ld   a, [hl+]
    ld   d, [hl]
    push de
    call $2385                  ; OpenDialogInTable0
    pop  de
    ld   a, d
    ld   [$C112], a             ; wDialogIndexHi
    ret
.texts:
    db   %(texts)s

; Link takes the prize: it is where he is, and from there on it is as what a room's enemies leave behind (patches/droppedKey.py)
Prize:
    push bc
    ld   a, $30                 ; ENTITY_KEY_DROP_POINT
    call $3B86                  ; SpawnNewEntity_trampoline
    jr   c, .full
    ld   hl, $C200
    add  hl, de
    ldh  a, [$FF98]
    ld   [hl], a
    ld   hl, $C210
    add  hl, de
    ldh  a, [$FF99]
    ld   [hl], a
.full:
    pop  bc
    ret

; What came out of a chest is his now: it says what it is
GivesPrize:
    call Status
    set  4, [hl]
    ld   a, [hl]
    ldh  [$FFF8], a             ; hRoomStatus
    push bc
    ld   a, $0E                 ; GiveItemAndMessageForRoom (patches/bank3e.asm/chest.asm)
    rst  8
    pop  bc
    ret
; -> a: the item that this room has
RoomItem:
    push bc
    ld   a, $12                 ; GetRoomItem
    rst  8
    pop  bc
    ldh  a, [$FFF1]
    ret

; -> carry: Link stands at the table and looks at it, from the left or from above
AtTable:
    ldh  a, [$FF9E]             ; hLinkDirection
    ld   d, a
    ldh  a, [$FF98]
    ld   e, a
    ldh  a, [$FF99]
    ld   h, a
    ld   a, d
    and  a
    jr   z, .right
    cp   $03
    jr   nz, .no
    ld   a, e
    sub  $80
    cp   $11
    ret  nc
    ld   a, h
    sub  %(table)d - $1A
    cp   $12
    ret
.right:
    ld   a, e
    sub  $6C
    cp   $16
    ret  nc
    ld   a, h
    sub  %(table)d - 8
    cp   $0F
    ret
.no:
    and  a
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
    ld   a, [G_PAN]             ; (64: the view is up)
    sub  $40
    add  a, e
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
    db   $F4, $09, $FE, $0B, $FA, $08, $FC, $08, $FC, $48, $F0, $0A, $F0, $2A, $6A, $22, $68, $22, $6E, $22, $6C, $22, $68, $02, $6A, $02, $6C, $02, $6E, $02
    db   $F2, $0F               ; (patches/lensgame.py)
; Two beside each other: a: which of PAIRS
Two:
    push hl
    push bc
    ldh  [$FFF1], a
    ld   a, d
    ldh  [$FFEE], a
    ld   a, [G_PAN]             ; (64: the view is up)
    sub  $40
    add  a, e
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
    db   $F0, $0A, $F0, $2A, $F2, $0C, $F2, $2C, $6A, $22, $68, $22, $6E, $22, $6C, $22, $7C, $00, $7E, $00, $F6, $08, $F8, $08, $68, $02, $6A, $02, $6C, $02, $6E, $02, $F0, $0E, $F0, $2E

; ---- The shooting gallery
Gallery:
    ldh  a, [$FFEF]             ; hActiveEntityPosY
    cp   %(table)d
    jp   z, GalleryTable
    call First
    jr   nz, .later
    call Status
    bit  4, [hl]
    jr   nz, .taken
    ld   a, [hl]                ; he has not taken the prize: all as the first time
    and  $FF - $20 - (1 << %(played)d) - (1 << %(beaten)d)
    ld   [hl], a
    ldh  [$FFF8], a             ; hRoomStatus
.taken:
    xor  a
    ldh  [$FF97], a             ; hBaseScrollY
.later:
    call Pictures
    call BooLooks               ; the sets: for each number of arrows, and so again for each look of the Boo
    cp   $08                    ; (they come a frame late: what he looks like next is there before, and nothing before he comes)
    jr   nz, .look
    ld   a, $05
.look:
    ld   e, a
    ld   a, [G_PAN]             ; (while one sees the table: with that. Nothing that is above is in view then)
    cp   $21
    jr   nc, .above
    ld   e, $08
.above:
    inc  e
    ld   a, [G_LEFT]
    sub  %(sets)d
.step:
    add  a, %(sets)d
    dec  e
    jr   nz, .step
    call Sprites
    call Items
    call GalleryDraws
    call $3D8A                  ; CopyEntityPositionToActivePosition
    ld   a, [G_PAN]
    cp   $11
    call c, Host                ; (last: the game itself counts these two sprites. Lower he would be on the status bar)
    call Runs
    ret  nz
    ld   a, [G_STEP]
    and  a
    jr   z, .waits
    dec  a
    jr   z, .asked
    ld   d, a
    ld   a, $01                 ; wC167: no map, no menu
    ld   [$C167], a
    ld   a, d
    dec  a
    jp   z, GalleryWalks
    dec  a
    jp   z, GalleryUp
    dec  a
    jp   z, GalleryPlays
    dec  a
    jp   nz, GalleryDown
    call GalleryRolls           ; it is over
    ld   hl, G_OVER
    dec  [hl]
    ret  nz
    ld   a, $06
    ld   [G_STEP], a
    ret
.waits:
    call Status
    ld   a, [hl]
    and  $30                    ; won, but not taken with him
    cp   $20
    jr   nz, .talks
    ld   hl, G_ASKED
    ld   a, [hl]
    and  a
    jr   nz, .talks
    ldh  a, [$FF99]             ; he goes to the door
    cp   $7A
    jr   c, .talks
    ld   [hl], a
    ld   a, $78
    ldh  [$FF99], a
    ld   a, %(leaves)d
    jp   Says
.talks:
    call AtTable
    ret  c
    call Talks
    ret  nc
    xor  a
    ld   [G_HARD], a
    inc  a
    ld   [G_STEP], a
    call Status
    ld   a, %(again)d
    bit  %(beaten)d, [hl]
    jp   nz, Says
    ld   a, [hl]
    and  $30 + (1 << %(played)d)
    ld   a, %(hello)d
    jp   z, Says
    ld   a, %(more)d
    jp   Says
.asked:
    xor  a
    ld   [G_STEP], a
    ld   a, [G_HARD]
    cp   $02
    jr   z, .starts
    cp   $03
    jr   nz, .answers
    ld   a, [G_OVER]
    jp   Gets
.answers:
    ld   a, [$C177]             ; wDialogAskSelectionIndex
    and  a
    ld   a, %(no)d
    jp   nz, Says
    call Pay
    ld   a, %(poor)d
    jp   c, Says
    ld   a, $02
    ld   [G_HARD], a
    dec  a
    ld   [G_STEP], a
    call Status
    ld   a, %(business)d
    bit  %(beaten)d, [hl]
    jp   nz, Says
    ld   a, [hl]
    and  $30
    ld   a, %(thanks)d
    jp   z, Says
    ld   a, %(challenge)d
    jp   Says
.starts:
    call Status
    ld   d, $00
    ld   a, [hl]
    and  $30                    ; he has won the prize: the hard game
    jr   z, .easy
    inc  d
.easy:
    set  %(played)d, [hl]
    ld   a, [hl]
    ldh  [$FFF8], a             ; hRoomStatus
    ld   hl, G_NEXT
    ld   e, 41
    xor  a
.none:
    ld   [hl+], a
    dec  e
    jr   nz, .none
    ld   a, d
    ld   [G_HARD], a
    and  a
    ld   a, %(arrows)d
    jr   z, .arrows
    ld   a, %(hard_arrows)d
.arrows:
    ld   [G_LEFT], a
    ld   a, $14
    ld   [G_WAIT], a
    call $280D                  ; some of both are there already
    and  $1F
    add  a, $18
    ld   hl, G_TARGETS
    ld   d, $03
.there:
    ld   [hl], $01
    inc  hl
    ld   [hl+], a
    inc  hl
    inc  hl
    call Follows
    jr   c, .there
    ld   [G_TIME], a
    push bc
    ld   hl, G_TARGETS + 2
    ld   c, $01
    call GuysStart
    ld   [G_GUY], a
    ld   hl, G_ROW2
    ld   c, $00
    ld   a, [G_HARD]
    and  a
    call nz, GuysStart
    ld   [G_GUY2], a
    pop  bc
    call $280D                  ; GetRandomByte
    and  $3F
    add  a, $40
    ld   [G_BOO_TIME], a
    ld   [G_BOO], a
    call BooState
    ld   [hl], $00
    ld   a, $02
    ld   [G_STEP], a
    ld   a, $13                 ; JINGLE_VALIDATE
    ldh  [$FFF2], a
    ret

; A line of Shy Guys that is there already: hl: the line, c: 1: they go to the right -> a: until the next one
GuysStart:
    ld   d, $03
    call $280D
    and  $1F
    add  a, $18
.guy:
    ld   e, a                   ; (counted from the side they go to)
    bit  0, c
    jr   z, .here
    ld   a, $A0
    sub  e
.here:
    ld   [hl+], a
    inc  hl
    inc  hl
    inc  hl
    ld   a, e
    call Follows
    jr   c, .guy
    ret

; a: where one is -> carry: a: where the one behind it is, else: a: until it comes
Follows:
    ld   e, a
    call Gap
    add  a, e
    dec  d
    jr   z, .later
    cp   $90
    ret  c
.later:
    sub  $8F
    jr   z, .now
    ret  nc
.now:
    ld   a, $01                 ; (there is space once one of the three is gone)
    and  a
    ret

; The room's own pictures, and what is above the screen: five times $100 bytes to the video memory, a frame each. Again if something else was on the screen
Pictures:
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
    ld   a, [$C19F]             ; wDialogState: after a text the game draws what was behind it, but not the drapes
    and  a
    jr   z, .noText
    ld   a, e
    cp   $02
    ret  nc
    ld   a, $02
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
    ld   a, [hl]
    add  a, a
    add  a, [hl]
    ld   e, a
    ld   d, $00
    ld   hl, .what
    add  hl, de
    di
    ld   a, [hl+]
    ldh  [$FF4F], a             ; rVBK
    ld   a, [hl+]
    ld   d, [hl]
    ld   e, $00
    ldh  [$FF51], a             ; rHDMA1 to 5
    xor  a
    ldh  [$FF52], a
    ld   a, d
    ldh  [$FF53], a
    ld   a, e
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
    ret
.what:                          ; the bank there, from, to
    db   1, HIGH($%(front_looks)04X), $98, 0, HIGH($%(front)04X), $98, 1, HIGH($%(above_looks)04X), $9B, 0, HIGH($%(above)04X), $9B, 0, HIGH($%(pictures)04X), $90

; What Link can walk on: hl: 8 rows
Floor:
    push bc
    ld   de, $D710              ; wRoomObjects - 1
    ld   b, $80
.byte:
    ld   a, [hl+]
    ld   [de], a
    inc  de
    dec  b
    jr   nz, .byte
    pop  bc
    ret

Stands:
    ld   a, $02                 ; hLinkInteractiveMotionBlocked, and he looks up
    ldh  [$FFA1], a
    ldh  [$FF9E], a
    ld   a, $04
    ldh  [$FF9D], a             ; hLinkAnimationState
    ret

; He walks to the counter by himself
GalleryWalks:
    call Stands
    ldh  a, [$FFE7]
    and  $08
    jr   z, .step
    ld   a, $05
    ldh  [$FF9D], a
.step:
    ldh  a, [$FF99]
    cp   $3B
    jr   c, .there
    dec  a
    ldh  [$FF99], a
    ret
.there:
    ld   a, $03
    ld   [G_STEP], a
    ld   hl, $%(solid)04X
    jp   Floor

GalleryUp:
    call Stands
    call GalleryRolls
    ld   hl, G_PAN
    inc  [hl]
    ldh  a, [$FF99]
    inc  a
    jr   GalleryPans
GalleryDown:
    call Stands
    call GalleryRolls
    ld   hl, G_PAN
    dec  [hl]
    ldh  a, [$FF99]
    dec  a
GalleryPans:
    ldh  [$FF99], a
    ld   e, [hl]
    xor  a
    sub  e
    ldh  [$FF97], a             ; hBaseScrollY
    ld   hl, $C210              ; who runs it goes down, too
    add  hl, bc
    ld   a, $70
    add  a, e
    ld   [hl], a
    ld   a, e
    and  $3F
    ret  nz
    ld   a, $04
    ld   [G_STEP], a
    ld   a, e
    and  a
    ret  nz
    ld   [G_BOO_FADES], a
    ld   [$C167], a
    ld   hl, $%(solid)04X + $80
    call Floor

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
    ld   a, %(lost)d
    jp   Says
.most:
    ld   de, %(good_prize)d * $100 + %(good_text)d
.pays:                          ; d: so many rupees, after text e
    ld   a, d
    ld   [G_OVER], a
    ld   a, $03
    ld   [G_HARD], a
    ld   a, $01
    ld   [G_STEP], a
    ld   a, e
    jp   Says
.all:
    call Status
    ld   a, [G_HARD]
    and  a
    jr   nz, .hard
    set  5, [hl]
    ld   a, [hl]
    ldh  [$FFF8], a             ; hRoomStatus
    ld   a, $02                 ; JINGLE_PUZZLE_SOLVED
    ldh  [$FFF2], a
    ld   a, %(won)d
    jp   Says
.hard:
    set  %(beaten)d, [hl]
    ld   a, [hl]
    ldh  [$FFF8], a
    call Full
    ld   de, %(hard_prize)d * $100 + %(aww)d
    jr   nc, .pays
    ld   de, %(price)d * $100 + %(full)d
    jr   .pays

; -> a: how far the next one is behind it. Keep hl, de
Gap:
    call $280D
    and  $3F
    add  a, %(apart)d
    ret

; What goes on when he doesn't play, too
GalleryRolls:
    push bc
    call GalleryPlays.comes
    call GalleryPlays.move
    ld   a, [G_STEP]
    cp   $04
    call nc, GalleryPlays.boo
    pop  bc
    ret

GalleryPlays:
    push bc
    call .comes
    call .shoots
    call .fly
    call .move
    call .boo
    pop  bc
    ldh  a, [$FF99]             ; he stays on the strip
    cp   $7E
    jr   c, .strip
    ld   a, $7D
    ldh  [$FF99], a
.strip:
    ld   a, [G_HITS]
    cp   %(perfect)d
    jr   nc, .over
    ld   a, [G_LEFT]
    ld   hl, G_ARROWS + 1       ; (none flies any more)
    or   [hl]
    inc  hl
    inc  hl
    or   [hl]
    inc  hl
    inc  hl
    or   [hl]
    ret  nz
.over:
    xor  a
    ld   [G_ARROWS + 1], a
    ld   [G_ARROWS + 3], a
    ld   [G_ARROWS + 5], a
    ld   a, $05
    ld   [G_STEP], a
    ld   a, $38
    ld   [G_OVER], a
    ret

; The next target comes
.comes:
    ld   hl, G_TIME
    dec  [hl]
    ret  nz
    inc  [hl]                   ; (if there is no space: in the next frame)
    ld   hl, G_TARGETS
    ld   bc, $0004
    ld   e, $03
.place:
    ld   a, [hl]
    and  a
    jr   z, .here
    add  hl, bc
    dec  e
    jr   nz, .place
    ret
.here:
    ld   a, $01
    ld   [hl+], a
    ld   a, $90
    ld   [hl+], a
    inc  hl
    ld   [hl], $00
    call Gap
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
    sub  $04
    cp   $14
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
; b, c: where it is, hl: its y. Does a Shy Guy stop it, or does it hit something?
.strikes:
    call FirstLine              ; (the lower edge of a line + $0E is where the arrow's tip gets to it)
    ld   a, e
    add  a, $0E
    sub  c
    cp   $10
    jr   nc, .other
    push hl
    ld   hl, G_TARGETS + 2
    jr   .line
.other:
    ld   a, [G_HARD]
    and  a
    jr   z, .past
    ld   a, $6E
    sub  c
    cp   $10
    jr   nc, .past
    push hl
    ld   hl, G_ROW2
.line:
    call GuysStop
    pop  hl
    ret  nc
    ld   a, $16                 ; JINGLE_SHIELD_TING
    ldh  [$FFF2], a
    ld   [hl], $00
    ret
.past:
    ld   a, $2E
    sub  c
    cp   $10
    ret  nc
    ld   a, [G_HITS]            ; (two at once, and that was it)
    cp   %(perfect)d
    ret  nc
    push hl
    ld   hl, G_TARGETS
    ld   e, $04
.one:
    push hl
    ld   a, [hl+]
    and  a
    jr   z, .no
    ld   a, [hl]                ; (not behind a drape)
    sub  $18
    cp   $71
    jr   nc, .no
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
    ld   hl, G_HITS
    inc  [hl]
    ld   a, $09                 ; NOISE_SFX_POT_SMASHED
    ldh  [$FFF4], a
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
    ld   a, [G_BOO]             ; the Boo?
    sub  b
    add  a, $08
    cp   $11
    ret  nc
    ld   a, [G_BOO_FADES]
    and  a
    ret  nz
    push hl
    call BooState
    bit  0, [hl]
    pop  hl
    ret  z
    push hl
    call BooLooks
    pop  hl
    cp   $08
    jr   z, .hitBoo
    cp   $05
    ret  nz                     ; (there is not much of him)
.hitBoo:
    ld   [hl], $00
    ld   a, %(boo_fades)d
    ld   [G_BOO_FADES], a
    ld   a, $13                 ; NOISE_SFX_ENEMY_DESTROYED
    ldh  [$FFF4], a
    ld   a, %(boo_prize)d
    jp   Gets

; The Boo
.boo:
    ld   hl, G_BOO_FADES
    ld   a, [hl]
    and  a
    jr   z, .whole
    dec  [hl]
    ret  nz
    ld   a, $FF                 ; that was it with him
    ld   [G_BOO], a
    ret
.whole:
    ld   a, [G_BOO]
    inc  a
    ret  z
    ld   hl, G_BOO_TIME
    dec  [hl]
    call BooState               ; (keeps the flags)
    jr   nz, .wanders
    bit  0, [hl]
    jr   nz, .changes
    set  4, l                   ; wEntitiesPrivateState3Table: where he was the last time. Not there again
    ld   a, [G_BOO]
    sub  [hl]
    jr   nc, .far
    cpl
    inc  a
.far:
    cp   $18
    jr   nc, .comes2
    res  4, l
    call $280D                  ; (too near: he goes on for a while)
    and  $0F
    inc  a
    ld   [G_BOO_TIME], a
    jr   .wanders
.comes2:
    ld   a, [G_BOO]
    ld   [hl], a
    res  4, l
.changes:
    ld   a, [hl]
    xor  $01
    ld   [hl], a
    rra
    ld   a, %(boo_stays)d
    jr   c, .out
    call $280D
    and  $7F
    add  a, $50
.out:
    ld   [G_BOO_TIME], a
    ret
.wanders:
    bit  0, [hl]                ; (he stands still while he is out)
    ret  nz
    call $280D
    and  $1F
    jr   nz, .asBefore          ; he turns around now and then
    ld   a, [hl]
    xor  $02
    ld   [hl], a
.asBefore:
    ld   a, [G_BOO]
    cp   $28
    jr   nc, .notFirst
    set  1, [hl]
.notFirst:
    cp   $79
    jr   c, .notLast
    res  1, [hl]
.notLast:
    sub  $02
    bit  1, [hl]
    jr   z, .left
    add  a, $04
.left:
    ld   [G_BOO], a
    ret

; The Shy Guys and the targets
.move:
    ld   hl, G_TARGETS + 2
    ld   de, G_GUY
    ld   c, $01
    call GuysMove
    ld   hl, G_ROW2
    ld   de, G_GUY2
    ld   c, $FF
    ld   a, [G_HARD]
    and  a
    call nz, GuysMove
.hands:
    ld   hl, G_TARGETS
    ld   e, $04
.target:
    push hl
    ld   a, [hl]
    and  a
    jr   z, .moved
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

; -> hl: bit 0: the Boo is out, bit 1: he goes to the right (wEntitiesPrivateState2Table). Keeps the flags
BooState:
    push af
    ld   a, [$C123]             ; wActiveEntityIndex
    or   $C0
    ld   l, a
    ld   h, $C2
    pop  af
    ret

; -> a: how the Boo looks: 0: he is not there, 1 to 4: black, and fading (he was hit), 5 to 7: half of him and less, he comes or goes, 8: as ever. hl, de are lost
BooLooks:
    ld   a, [G_BOO_FADES]
    and  a
    jr   z, .whole
    dec  a
    rrca
    rrca
    rrca
    and  $03
    xor  $03
    inc  a
    ret
.whole:
    call BooState
    bit  0, [hl]
    ret  z                      ; (a is 0)
    ld   a, [G_BOO_TIME]
    ld   e, a
    ld   a, %(boo_stays)d
    sub  e
    cp   e
    jr   c, .less
    ld   a, e
.less:
    ld   de, $0308
.step:
    dec  e
    sub  %(boo_step)d
    jr   c, .found
    dec  d
    jr   nz, .step
    ld   a, $08
    ret
.found:
    ld   a, e
    ret

; The lines of Shy Guys: three x in each, every fourth byte
; hl: the line, de: until the next one comes, c: 1 or -1: where they go
GuysMove:
    push de
    ld   de, $0003              ; d: a free place
.walks:
    ld   a, [hl]
    and  a
    jr   z, .free
    add  a, c
    ld   [hl], a
    cp   $10
    jr   c, .gone
    cp   $91
    jr   c, .next
.gone:
    ld   [hl], $00
.free:
    ld   d, l
.next:
    ld   a, l
    add  a, $04
    ld   l, a
    dec  e
    jr   nz, .walks
    ld   a, d
    pop  hl
    dec  [hl]
    ret  nz
    inc  [hl]
    and  a
    ret  z
    ld   d, h
    ld   e, a
    ld   a, $10
    bit  7, c
    jr   z, .comes
    ld   a, $90
.comes:
    ld   [de], a
    call Gap
    ld   [hl], a
    ret
; hl: the line, b: where an arrow is -> carry: one stops it
GuysStop:
    ld   e, $03
.guy:
    ld   a, [hl]
    and  a
    jr   z, .none
    sub  b
    add  a, $07
    cp   $0F
    ret  c
.none:
    ld   a, l
    add  a, $04
    ld   l, a
    dec  e
    jr   nz, .guy
    and  a
    ret
; hl: the line, e: its lower edge, b: which of PAIRS, c: which of ONES (their first foot, then the other)
GuysDraw:
    ldh  a, [$FFE7]
    and  $08
    jr   z, .foot
    inc  b
    inc  c
    inc  c
.foot:
    ld   a, $03
.guy:
    push af
    push hl
    push bc
    push de
    ld   a, [hl]
    ld   d, a
    and  a
    call nz, Sides
    pop  de
    pop  bc
    pop  hl
    ld   a, l
    add  a, $04
    ld   l, a
    pop  af
    dec  a
    jr   nz, .guy
    ret
; -> e: the lower edge of the line behind
FirstLine:
    ld   e, $2F
    ld   a, [G_HARD]
    and  a
    ret  z
    ld   e, $40
    ret

; The second entity: the table. What he can win is on it until he has taken it
GalleryTable:
    ld   a, [G_PAN]
    cp   $21
    jr   nc, GalleryMarks
    ld   a, [$C19F]             ; wDialogState: with a text below the table is not in view
    cp   $81
    jr   nc, .empty
    ld   hl, $C290              ; wEntitiesStateTable: 1: he has just taken it
    add  hl, bc
    ld   a, [hl]
    and  a
    jr   nz, .empty
    call Status
    bit  4, [hl]
    jr   nz, .empty
    ld   a, [G_PAN]
    add  a, %(table)d - 10
    ldh  [$FFEC], a             ; hActiveEntityVisualPosY
    ld   a, $04                 ; RenderDroppedKey (patches/bank3e.asm/chest.asm)
    rst  8
.empty:
    ld   d, $88
    ld   e, %(table)d + $40
    ld   a, $08
    call Two
    call $3D8A                  ; CopyEntityPositionToActivePosition
    ld   a, [G_PAN]
    and  a
    jr   nz, GalleryArrows
    call $3B5A                  ; CheckLinkCollisionWithEnemy
    jr   nc, .beside
    call $0CBE                  ; CopyLinkFinalPositionToPosition
    call $0CB6                  ; ResetPegasusBoots
.beside:
    call Runs
    jr   nz, GalleryArrows
    ld   a, [G_STEP]
    and  a
    jr   nz, GalleryArrows
    call AtTable
    ret  nc
    ldh  a, [$FFCC]             ; A
    and  $10
    ret  z
    call Status
    ld   a, [hl]
    and  $30
    cp   $20
    jr   z, .takes
    bit  4, a
    ret  nz                     ; (the table is empty)
    ld   a, $4E                 ; PrizeMessage (patches/bank3e.asm/message.asm): what it is. Not once he has won: he takes it
    rst  8
    ret
.takes:
    ld   hl, $C290
    add  hl, bc
    ld   a, [hl]
    and  a
    ret  nz
    inc  [hl]
    jp   Prize

; A mark for each one he hit (5 above, 5 below, two in a sprite), and how many arrows he still has, on the counter
GalleryArrows:
    ld   a, [G_STEP]
    cp   $03
    ret  c
    push bc
    jr   GalleryMarks.marked
GalleryMarks:
    push bc
    ld   d, $40
    ld   c, $00
.mark:
    ld   a, [G_HITS]
    sub  c
    jr   z, .marked
    cp   $06
    ld   a, $02
    jr   nc, .both
    inc  a
.both:
    ld   e, $10
    push de
    call One
    pop  de
    ld   a, d
    add  a, $08
    ld   d, a
    inc  c
    ld   a, c
    cp   $05
    jr   nz, .mark
.marked:
    ld   de, $1870
    xor  a
    call One
    ld   de, $2270
    ld   a, $01
    call One
    pop  bc
    ret

GalleryDraws:
    ld   a, [G_STEP]
    cp   $03
    ret  c
    push bc
    ld   a, [G_HARD]            ; the Shy Guys
    and  a
    jr   z, .oneLine
    ld   hl, G_ROW2
    ld   e, $60
    ld   bc, $060B
    call GuysDraw
.oneLine:
    call FirstLine
    ld   hl, G_TARGETS + 2
    ld   bc, $0207
    call GuysDraw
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
    ld   e, $20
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
    call BooState               ; the Boo is behind them
    bit  0, [hl]
    jr   z, .noBoo
    ld   a, [G_BOO]
    ld   d, a
    inc  a
    jr   z, .noBoo
    push de
    call BooLooks
    pop  de
    cp   $08
    ld   a, $04
    jr   z, .booLooks
    inc  a                      ; the picture is in the set
.booLooks:
    ld   e, $20
    call Two
.noBoo:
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
    pop  bc
    ret

; Something 16 wide comes out at the sides of the room: there only the half that is out (behind the drapes, see patches/minigames.py). d, e: where, b: which of PAIRS, c: which of ONES its left half is (then the right one)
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
    listed = [n for screen in doors for x, room in (*screen, *((0, None),) * (3 - len(screen))) for n in (x, (room or 0) & 0xFF)]
    text_ids, texts = {**TEXT_IDS, **lensgame.TEXT_IDS, **chestgame.TEXT_IDS}, {**TEXTS, **lensgame.TEXTS, **chestgame.TEXTS}
    asm = Assembler()
    asm.process((CODE_ASM + lensgame.CONSTANTS + lensgame.CODE + chestgame.CONSTANTS + chestgame.CODE) % {**lensgame.names(), **chestgame.names(rom), "lens": rooms["lens"] & 0xFF,
                            "hall": 0x6C, "gallery": rooms["gallery"] & 0xFF, "door_y": 0x44, "doors": ", ".join(map(str, listed)), "price": PRICE, "nearly": 99 - PRICE, "played": PLAYED, "beaten": BEATEN, "good_text": list(text_ids).index("good"),
                            "texts": ", ".join(str(n) for number in text_ids.values() for n in (number & 0xFF, number >> 8)),
                            **{name: n for n, name in enumerate(text_ids) if name != "good"},
                            "arrows": ARROWS, "perfect": PERFECT, "good": GOOD, "good_prize": GOOD_PRIZE,
                            "apart": APART, "boo_step": BOO_STEP, "sets": HARD_ARROWS + 1, "hard_arrows": HARD_ARROWS, "hard_prize": HARD_PRIZE, "table": TABLE, "front": FRONT, "front_looks": FRONT_LOOKS, "boo_stays": BOO_STAYS, "boo_prize": BOO_PRIZE,
                            "boo_fades": BOO_FADES, "above": ABOVE, "above_looks": ABOVE_LOOKS, "solid": SOLID, "pictures": 0x4400}, base_address=CODE, bank=BANK)
    asm.link()
    code, bank = list(asm.getSections())[0].data, rom.banks[BANK]
    assert not any(bank[CODE - 0x4000:lensgame.PAGES - 0x4000]) and CODE + len(code) <= lensgame.PAGES
    bank[CODE - 0x4000:CODE - 0x4000 + len(code)] = code
    assert not any(any(rom.banks[SPRITES_BANK + n]) for n in range(3)), "in use"
    target, burst, arrow, marks, mark = (minigameart.sprite(text) for text in minigameart.GALLERY_SPRITES)
    table = minigameart.sprite(minigameart.TABLE)
    for look in range(9):  # (BooLooks. 8: while one sees the table: that, the arrows, and what of the new items may lie on it)
        for left in range(HARD_ARROWS + 1):
            n = look * (HARD_ARROWS + 1) + left
            page = rom.banks[SPRITES_BANK + n // 0x40]
            page[n % 0x40 * 0x100:n % 0x40 * 0x100 + 0x100] = (table + burst + arrow + burst + minigameart.newItems() if look == 8 else target + burst + arrow + minigameart.boo(rom, look) + marks + mark) + minigameart.sprite(minigameart.number(left))
    for n, data in ((lensgame.SPRITE_SET, lensgame.sprites()), *enumerate(chestgame.spriteSets(rom), chestgame.SPRITE_SETS)):
        rom.banks[SPRITES_BANK + n // 0x40][n % 0x40 * 0x100:n % 0x40 * 0x100 + 0x100] = data
    for name, number in text_ids.items():
        assert bytes(rom.texts[number]) in (b"", b"\xFF"), "text %03X is in use" % number
        text, ask = texts[name]
        rom.texts[number] = formatText(text, ask=ask)
    rom.banks[0x20][ENTITY * 3:ENTITY * 3 + 3] = bytes((CODE & 0xFF, CODE >> 8, BANK))
    for table in (0x0000, 0x00FB, 0x01F6, 0x02F1, 0x03EC):  # by entity: physics, hitbox, what hits it, options
        rom.banks[3][table + ENTITY] = rom.banks[3][table + LIKE]
