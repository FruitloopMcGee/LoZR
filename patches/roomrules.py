"""The rules of rooms that somebody drew (roomrules.py), and the lever that starts a room over, in the game.

A bank of its own has the code, each room's rules, and the pictures of four things the game does not have (roomdraw.py MARK, BUTTON, LEVER).
Load runs as Link comes in, once the room's objects are there and before they are drawn. Frame runs in each frame, before the doors' code
(patches/doors.py), and does the doors of a room with rules, too. The lever warps Link to the room he is in: everything is as it was."""
import roomdraw
import roomrules
from assembler import ASM, Assembler
from patches import banks, ownrooms

BANK = banks.ROOM_RULES
CODE, TILES, DIRECTORY, DATA, PICTURES = 0x4000, 0x4C00, 0x5000, 0x5400, 0x7F00  # in it: the code, the 4 tiles of each object, where each
# room's rules are (0: none), the rules, the pictures
STATE = 0xBF00                                   # save memory: nothing else uses it. How it stands in the room Link is in
STUB, TILE_STUB = 0x7E94, 0x0D36                 # free: bank 2, bank 0 (where patches/ownrooms.py made space)
FOR_METATILES, PHYSICS = (0x08, 0x03B0), 0x0BD4  # by object: its 4 tiles, how solid it is
SOLVED = 0x20                                    # the room's status: all rules are done
# What the four look like: a quarter (8x8), the rest is its mirror image, or a left half (8x16). 0-3 are the colors
PRESSED_ART = """
    22222222 22221111 22113333 21331111 21311111 13111111 13111111 13111111
"""
MARK_ART = """
    11111111 13333311 13222211 13211111 13211111 13211111 11111111 11111111
"""
LEVER_ART = """
    33333333 30000000 30222222 30221133 30213000 30213022 30213022 30213222
    30221333 30222132 30222132 30222133 30222222 30222222 30000000 33333333
"""
PULLED_ART = """
    33333333 30000000 30222222 30222133 30222132 30222132 30222132 30222132
    30221132 30213333 30213000 30213022 30213022 30221333 30000000 33333333
"""
FLIP_X, FLIP_Y = 0x20, 0x40
QUARTER = (0, FLIP_X, FLIP_Y, FLIP_X | FLIP_Y)
# {object: (its tiles, their flips, the object with the same colors, is it solid?)}
OBJECTS = {
    roomdraw.BUTTON: ((0x14, 0x15, 0x16, 0x17), (0, 0, 0, 0), 0xAA, 0x00),
    roomdraw.PRESSED: ((0x04,) * 4, QUARTER, 0xAA, 0x00),
    roomdraw.MARK: ((0x05,) * 4, QUARTER, 0x0D, 0x00),
    roomdraw.LEVER: ((0x06, 0x06, 0x07, 0x07), (0, FLIP_X, 0, FLIP_X), 0xA7, 0x01),
    roomdraw.PULLED: ((0x08, 0x08, 0x09, 0x09), (0, FLIP_X, 0, FLIP_X), 0xA7, 0x01),
}

CODE_ASM = """
BANK_SELF   := $%02X
TILES       := $%04X
DIRECTORY   := $%04X
OWN_MAP     := $%04X            ; hOwnMap, hOwnRoom (patches/ownrooms.py)
OWN_ROOM    := $%04X
REC_MAP     := $%04X            ; the slot of the game that it is in, and where its chest is
REC_ROOM    := $%04X
REC_SPOT    := $%04X
R_ON        := $%04X            ; $5A: this room has rules or a lever
R_FLAGS     := R_ON + 1         ; bit 0: it has rules, 1: it shuts as Link comes in, 2: a rule wants an arrow
R_LEVER     := R_ON + 2         ; its cell (y, x: a digit each), $FF: none
R_COUNT     := R_ON + 3
R_ALL       := R_ON + 4         ; a bit for each rule
R_RULES     := R_ON + 5         ; where they are
R_DONE      := R_ON + 7         ; a bit for each that is done
R_DOOR      := R_ON + 8         ; 0: open, 1: they shut once Link is in, 2: shut
R_ROW       := R_ON + 9
R_DO        := R_ON + 10        ; what is being done (0: nothing)
R_STEP      := R_ON + 12        ; and how much of it is
R_SOLVED    := R_ON + 13
R_LAST      := R_ON + 14        ; the cell Link stood on in the last frame
R_X         := R_ON + 15        ; where he came in
R_Y         := R_ON + 16
R_WRONG     := R_ON + 17        ; the rule (from 1) whose buttons come up again
R_STARTED   := R_ON + 18
R_PRESSED   := R_ON + $18       ; for each rule, a bit for each of its buttons
R_FIXED     := R_ON + $20       ; a bit for each cell with a block that can't be pushed (a word for each row)
BLOCK       := $%02X
PUSH_BLOCK  := $%02X
LIT         := $%02X
FLOOR       := $%02X
CHEST       := $%02X
BUTTON      := $%02X
PRESSED     := $%02X
PULLED      := $%02X
OBJECTS     := $D711            ; wRoomObjects: rows are 16 apart

; A rule: 0 its length, 1 WHEN, 2 the bits of the rules it waits for, 3 where in it is what it does, 4 how many cells, 5 the cells
; (y, x: a digit each), for G also what is there at first. Then what it does: 1 D, 2 C, 3 L, 4 F (tile, how many, cells), 5 E, 0: the end
""" % (BANK, TILES, DIRECTORY, ownrooms.HRAM, ownrooms.HRAM + 1, ownrooms.RECORD, ownrooms.RECORD + 1, ownrooms.RECORD + ownrooms.SPOT, STATE,
       roomdraw.BLOCK, roomdraw.PUSH_BLOCK, roomdraw.LIT, roomdraw.FLOOR, roomdraw.CHEST, roomdraw.BUTTON, roomdraw.PRESSED, roomdraw.PULLED) + """
    jp   Frame                  ; +0
    jp   Load                   ; +3

; -> [hMultiPurpose0]: 1: the doors here are not for patches/doors.py
Frame:
    call $27D0                  ; EnableSRAM (the game turns it off in each frame)
    ld   a, [R_ON]
    cp   $5A
    ld   a, $00
    jr   nz, .set
    call Run
    ld   a, [R_FLAGS]
    and  $01
.set:
    ldh  [$FFD7], a
    ret

Run:
    ld   a, [R_STARTED]
    and  a
    jr   nz, .started
    inc  a
    ld   [R_STARTED], a
    ldh  a, [$FF98]             ; hLinkPositionX, Y
    ld   [R_X], a
    ldh  a, [$FF99]
    ld   [R_Y], a
.started:
    call Lever
    ld   a, [R_FLAGS]
    rra
    ret  nc
    call Doors
    call Torches
    ld   a, [R_SOLVED]
    and  a
    ret  nz
    call Blocks
    ld   a, [R_FLAGS]
    bit  2, a
    jr   z, .noArrow
    ld   a, $0F                 ; wRoomEvent: TRIGGER_SHOOT_STATUE_EYE, and nothing happens
    ld   [$C18E], a
.noArrow:
    ld   a, [R_DO + 1]
    and  a
    jp   nz, Act
    ld   a, [R_WRONG]
    and  a
    jp   nz, Wrong
    call Buttons
    jp   Rules

; b -> a: 1 << b. Keeps bc, de, hl
BitOf:
    push bc
    ld   a, $01
    inc  b
.next:
    dec  b
    jr   z, .done
    add  a, a
    jr   .next
.done:
    pop  bc
    ret

; e: a cell -> hl: the object there. Keeps bc, de
Object:
    ld   h, HIGH(OBJECTS)
    ld   a, e
    add  a, LOW(OBJECTS)
    ld   l, a
    ret

; b -> hl: that rule. Keeps bc
Rule:
    push bc
    ld   a, [R_RULES]
    ld   l, a
    ld   a, [R_RULES + 1]
    ld   h, a
    inc  b
.next:
    dec  b
    jr   z, .done
    ld   e, [hl]
    ld   d, $00
    add  hl, de
    jr   .next
.done:
    pop  bc
    ret

; a: an object, e: a cell -> it is there, on the screen, too. Keeps nothing
Put:
    ld   c, a
    ld   a, e
    and  $0F
    swap a
    ldh  [$FFCE], a             ; hIntersectedObjectLeft, Top
    ld   a, e
    and  $F0
    ldh  [$FFCD], a
    call Object
    ld   a, c
    ld   [hl], a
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

; ---- Link comes in
Load:
    call $27D0
    ld   hl, R_ON
    ld   b, $40
    xor  a
.clear:
    ld   [hl+], a
    dec  b
    jr   nz, .clear
    ldh  a, [OWN_MAP]
    and  $01
    ld   h, a
    ldh  a, [OWN_ROOM]
    ld   l, a
    add  hl, hl
    ld   de, DIRECTORY
    add  hl, de
    ld   a, [hl+]
    ld   h, [hl]
    ld   l, a
    or   h
    ret  z
    ld   de, R_ON
    ld   a, $5A
    ld   [de], a
    inc  e
    ld   b, $04                 ; R_FLAGS, R_LEVER, R_COUNT, R_ALL
.head:
    ld   a, [hl+]
    ld   [de], a
    inc  e
    dec  b
    jr   nz, .head
    ld   e, LOW(R_FIXED)
    ld   b, $10
.fixed:
    ld   a, [hl+]
    ld   [de], a
    inc  e
    dec  b
    jr   nz, .fixed
    ld   a, l
    ld   [R_RULES], a
    ld   a, h
    ld   [R_RULES + 1], a
    ld   a, $FF
    ld   [R_LAST], a
    ld   a, [R_FLAGS]
    ld   b, a
    and  $01
    ret  z
    ldh  a, [$FFF8]             ; hRoomStatus
    and  $%02X
    jr   nz, .solved
    ld   a, b
    rra
    and  $01
    ld   [R_DOOR], a
    ret
.solved:                        ; all of it is as he left it
    ld   a, $01
    ld   [R_SOLVED], a
    ld   b, $00
.rule:
    ld   a, [R_COUNT]
    cp   b
    ret  z
    call Rule
    push bc
    ld   d, h
    ld   e, l
    inc  hl
    ld   a, [hl+]
    inc  hl
    ld   c, [hl]                ; (where what it does is)
    inc  hl
    cp   $02                    ; U, O: its buttons
    jr   z, .buttons
    cp   $03
    jr   nz, .does
.buttons:
    push de
    ld   b, [hl]
    inc  hl
.button:
    ld   a, [hl+]
    ld   e, a
    push hl
    call Object
    ld   [hl], PRESSED
    pop  hl
    dec  b
    jr   nz, .button
    pop  de
.does:
    ld   l, c
    ld   h, $00
    add  hl, de
.do:
    ld   a, [hl+]
    and  a
    jr   z, .next
    cp   $02
    jr   z, .chest
    cp   $04
    jr   c, .do
    ld   c, a
    ld   a, [hl+]               ; the tile
    ld   d, a
    ld   b, [hl]
    inc  hl
.cell:
    ld   a, [hl+]
    ld   e, a
    ld   a, c
    cp   $04
    jr   nz, .enemy
    push hl
    call Object
    ld   [hl], d
    pop  hl
.enemy:
    dec  b
    jr   nz, .cell
    jr   .do
.chest:
    ldh  a, [$FFF8]
    and  $10                    ; (he has what was in it: the game shows it open)
    jr   nz, .do
    push hl
    ld   a, [REC_SPOT]
    ld   e, a
    call Object
    ld   [hl], CHEST
    pop  hl
    jr   .do
.next:
    pop  bc
    inc  b
    jr   .rule

; ---- The lever
Lever:
    ld   a, [R_LEVER]
    cp   $FF
    ret  z
    ld   e, a
    ld   a, [$C11C]             ; wLinkMotionState
    ld   b, a
    ldh  a, [$FFA2]             ; hLinkPositionZ
    or   b
    ret  nz
    ldh  a, [$FF9E]             ; hLinkDirection: up
    cp   $02
    ret  nz
    ld   a, e
    swap a
    and  $F0
    add  a, $08
    ld   b, a
    ldh  a, [$FF98]
    sub  b
    add  a, $07
    cp   $0F
    ret  nc
    ld   a, e
    and  $F0
    add  a, $16
    ld   b, a
    ldh  a, [$FF99]
    sub  b
    cp   $0B
    ret  nc
    ld   a, $02                 ; wItemUsageContext: his items wait
    ld   [$C1AD], a
    ldh  a, [$FFCC]             ; hJoypadState: A or B
    and  $30
    ret  z
    ld   a, PULLED
    call Put
    ld   a, [REC_ROOM]          ; wEntitiesClearedRooms: its enemies come back
    ld   l, a
    ld   h, $CF
    ld   [hl], $00
    ld   hl, $D401              ; wWarp0MapCategory, Map, Room, DestinationX, Y
    ld   a, $01
    ld   [hl+], a
    ldh  [$FFBC], a             ; hContinueMusicAfterWarp
    ldh  a, [OWN_MAP]
    ld   [hl+], a
    ldh  a, [OWN_ROOM]
    ld   [hl+], a
    ld   a, [R_X]
    ld   [hl+], a
    ld   a, [R_Y]
    ld   [hl], a
    ld   a, $11                 ; NOISE_SFX_RUMBLE
    ldh  [$FFF4], a
    jp   $0C9E                  ; (the screen fades, and Link warps)

; ---- The doors, as patches/doors.py
Doors:
    ld   a, [R_DOOR]
    dec  a
    ret  nz
    ld   a, [$C188]             ; wDoorsOpeningOrClosing
    and  a
    ret  nz
    ldh  a, [$FF98]
    sub  $11
    cp   $7E
    ret  nc
    ldh  a, [$FF99]
    sub  $16
    cp   $5E
    ret  nc
    ld   a, $02
    ld   [R_DOOR], a
    dec  a
    ld   [$C18D], a             ; wEnqueueDoorsClosing
    ld   [$C190], a             ; wShutterDoorEventExecuted
    ld   a, $04
    ld   [$C111], a
    ld   a, $10                 ; NOISE_SFX_DOOR_CLOSED
    ldh  [$FFF4], a
    ret

; ---- Torches that Link lit burn on
Torches:
    ld   de, $000F
.next:
    ld   hl, $C280              ; wEntitiesStatusTable
    add  hl, de
    ld   a, [hl]
    and  a
    jr   z, .no
    ld   hl, $C3A0              ; wEntitiesTypeTable: magic powder, the magic rod's flame
    add  hl, de
    ld   a, [hl]
    cp   $08
    jr   z, .flame
    cp   $04
    jr   nz, .no
.flame:
    ld   hl, $C290              ; wEntitiesStateTable
    add  hl, de
    ld   a, [hl]
    dec  a
    jr   nz, .no
    ld   hl, $C450              ; wEntitiesSlowTransitionCountdownTable
    add  hl, de
    ld   [hl], $80
.no:
    dec  e
    bit  7, e
    jr   z, .next
    ret

; ---- A block that was pushed can be pushed again (the game makes it a solid one). A row in each frame
Blocks:
    ld   a, [R_ROW]
    inc  a
    and  $07
    ld   [R_ROW], a
    ld   c, a
    add  a, a
    add  a, LOW(R_FIXED)
    ld   l, a
    ld   h, HIGH(R_FIXED)
    ld   e, [hl]
    inc  l
    ld   d, [hl]
    ld   a, c
    swap a
    add  a, LOW(OBJECTS)
    ld   l, a
    ld   h, HIGH(OBJECTS)
    ld   b, $0A
.next:
    srl  d
    rr   e
    jr   c, .no
    ld   a, [hl]
    cp   BLOCK
    jr   nz, .no
    ld   [hl], PUSH_BLOCK
.no:
    inc  l
    dec  b
    jr   nz, .next
    ret

; ---- The buttons
; Link steps on one
Buttons:
    ldh  a, [$FFA2]
    ld   b, a
    ld   a, [$C11C]
    or   b
    ret  nz
    ldh  a, [$FF98]
    swap a
    and  $0F
    ld   b, a
    ldh  a, [$FF99]
    sub  $08
    and  $F0
    or   b
    ld   e, a
    ld   hl, R_LAST
    cp   [hl]
    ret  z
    ld   [hl], a
    call Object
    ld   a, [hl]
    cp   BUTTON
    ret  nz
    ld   b, $00
.rule:
    ld   a, [R_COUNT]
    cp   b
    jr   z, .show
    push de
    call Rule
    pop  de
    inc  hl
    ld   a, [hl+]
    ld   d, a
    sub  $02
    cp   $02
    jr   nc, .next
    inc  hl
    inc  hl
    ld   c, [hl]
    inc  hl
    push bc
    ld   b, $00
.cell:
    ld   a, [hl+]
    cp   e
    jr   z, .found
    inc  b
    dec  c
    jr   nz, .cell
    pop  bc
.next:
    inc  b
    jr   .rule
.found:
    call BitOf                    ; this button's bit
    pop  bc
    ld   c, a
    ld   a, b
    add  a, LOW(R_PRESSED)
    ld   l, a
    ld   h, HIGH(R_PRESSED)
    ld   a, d
    cp   $03
    jr   nz, .press
    ld   a, c                   ; O: all before it, and no other?
    dec  a
    cp   [hl]
    jr   z, .press
    ld   a, b
    inc  a
    ld   [R_WRONG], a
    ld   a, $1D                 ; JINGLE_WRONG_ANSWER
    ldh  [$FFF2], a
    jr   .show
.press:
    ld   a, [hl]
    or   c
    ld   [hl], a
    jr   .next
.show:
    ld   a, $0E                 ; WAVE_SFX_FLOOR_SWITCH
    ldh  [$FFF3], a
    ld   a, PRESSED
    jp   Put

; The wrong one: those of this rule come up again, one in each frame
Wrong:
    dec  a
    ld   b, a
    call Rule
    ld   de, $0004
    add  hl, de
    ld   c, [hl]
    inc  hl
.next:
    ld   a, [hl+]
    ld   e, a
    push hl
    call Object
    ld   a, [hl]
    pop  hl
    cp   PRESSED
    jr   z, .up
    dec  c
    jr   nz, .next
    ld   a, b
    add  a, LOW(R_PRESSED)
    ld   l, a
    ld   h, HIGH(R_PRESSED)
    xor  a
    ld   [hl], a
    ld   [R_WRONG], a
    ret
.up:
    ld   a, BUTTON
    jp   Put

; ---- Is a rule due?
Rules:
    ld   b, $00
.next:
    ld   a, [R_COUNT]
    cp   b
    jr   z, .none
    call BitOf
    ld   c, a
    ld   a, [R_DONE]
    and  c
    jr   nz, .no
    call Rule
    inc  hl
    ld   d, [hl]                ; WHEN
    inc  hl
    ld   e, [hl]                ; the rules before it
    ld   a, [R_DONE]
    and  e
    cp   e
    jr   nz, .no
    inc  hl
    inc  hl
    push bc
    ld   c, [hl]
    inc  hl
    call Test
    pop  bc
    jr   c, .due
.no:
    inc  b
    jr   .next
.none:
    xor  a
    ld   [$C18F], a             ; wRoomEventEffectExecuted: (an arrow that nobody waits for)
    ret
.due:
    ld   a, [R_DONE]
    or   c
    ld   [R_DONE], a
    call Rule
    ld   d, h
    ld   e, l
    inc  hl
    inc  hl
    inc  hl
    ld   a, [hl]
    add  a, e
    ld   [R_DO], a
    ld   a, d
    adc  a, $00
    ld   [R_DO + 1], a
    xor  a
    ld   [R_STEP], a
    ld   a, $02                 ; JINGLE_PUZZLE_SOLVED
    ldh  [$FFF2], a
    ret

; d: WHEN, b: the rule, c: how many cells, hl: these -> carry: so it is
Test:
    ld   a, d
    and  a
    jr   z, .enemies
    dec  a
    jr   z, .blocks
    dec  a
    jp   z, .buttons
    dec  a
    jp   z, .pressed
    dec  a
    jr   z, .torches
    dec  a
    jr   z, .gone
; S: an arrow hit a statue. This one?
    ld   a, [$C18F]
    and  a
    ret  z
    ld   e, [hl]
    ld   bc, $000F
.arrow:
    ld   hl, $C3A0              ; wEntitiesTypeTable: an arrow
    add  hl, bc
    ld   a, [hl]
    and  a
    jr   nz, .noArrow
    ld   hl, $C200              ; wEntitiesPosXTable
    add  hl, bc
    ld   a, e
    swap a
    and  $F0
    add  a, $08
    sub  [hl]
    add  a, $0A
    cp   $15
    jr   nc, .noArrow
    ld   hl, $C210              ; wEntitiesPosYTable
    add  hl, bc
    ld   a, [hl]
    sub  $04
    ld   d, a
    ld   a, e
    and  $F0
    ld   h, a
    ld   a, d
    sub  h
    cp   $20
    jr   nc, .noArrow
    xor  a
    ld   [$C18F], a
    scf
    ret
.noArrow:
    dec  c
    bit  7, c
    jr   z, .arrow
    and  a
    ret
; K (as 02:5FFC)
.enemies:
    ld   bc, $000F
.enemy:
    ld   hl, $C280              ; wEntitiesStatusTable
    add  hl, bc
    ld   a, [hl]
    and  a
    jr   z, .beaten
    ld   hl, $C430              ; wEntitiesOptions1Table: ENTITY_OPT1_EXCLUDED_FROM_KILL_ALL
    add  hl, bc
    ld   a, [hl]
    and  $02
    ret  z
.beaten:
    dec  c
    bit  7, c
    jr   z, .enemy
    scf
    ret
; B
.blocks:
    call .there
    cp   PUSH_BLOCK
    jr   z, .block
    cp   BLOCK
    jr   nz, .not
.block:
    dec  c
    jr   nz, .blocks
    scf
    ret
; T
.torches:
    call .there
    cp   LIT
    jr   nz, .not
    dec  c
    jr   nz, .torches
    scf
    ret
; G
.gone:
    ld   b, c
.thing:
    call .there
    push hl
    push af
    ld   a, l
    add  a, b
    dec  a
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    pop  af
    cp   [hl]
    pop  hl
    jr   z, .not
    dec  c
    jr   nz, .thing
    scf
    ret
; U: a block can lie on one, too
.buttons:
    ld   d, $01
    ld   e, c
.button:
    push de
    call .there
    pop  de
    cp   PUSH_BLOCK
    jr   z, .weight
    cp   BLOCK
    jr   nz, .noWeight
.weight:
    push hl
    call .bits
    or   d
    ld   [hl], a
    pop  hl
.noWeight:
    sla  d
    dec  e
    jr   nz, .button
; O
.pressed:
    ld   a, $01
.all:
    add  a, a
    dec  c
    jr   nz, .all
    dec  a
    ld   d, a
    call .bits
    cp   d
    scf
    ret  z
.not:
    and  a
    ret
.bits:
    ld   a, b
    add  a, LOW(R_PRESSED)
    ld   l, a
    ld   h, HIGH(R_PRESSED)
    ld   a, [hl]
    ret
.there:                         ; hl: a cell -> a: what is there, hl: the next one
    ld   a, [hl+]
    ld   e, a
    push hl
    call Object
    ld   a, [hl]
    pop  hl
    ret

; ---- What it does, a bit in each frame
Act:
    ld   h, a
    ld   a, [R_DO]
    ld   l, a
    ld   a, [hl+]
    and  a
    jr   z, .end
    dec  a
    jr   z, .open
    dec  a
    jr   z, .chest
    dec  a
    jr   z, .shut
    dec  a
    jp   z, .tiles
    jp   .enemies
.end:
    xor  a
    ld   [R_DO + 1], a
    ld   a, [R_DONE]
    ld   b, a
    ld   a, [R_ALL]
    cp   b
    ret  nz
    ld   [R_SOLVED], a          ; all of them: it stays so
    ld   a, [R_FLAGS]
    bit  2, a
    jr   z, .status
    xor  a
    ld   [$C18E], a
.status:
    ld   a, [REC_ROOM]
    ld   l, a
    ld   h, $D9                 ; wIndoorARoomStatus, B
    ld   a, [REC_MAP]
    cp   $06
    jr   c, .first
    inc  h
.first:
    set  5, [hl]
    ld   a, [hl]
    ldh  [$FFF8], a
    ret
.done:                          ; hl: what comes next
    ld   a, l
    ld   [R_DO], a
    ld   a, h
    ld   [R_DO + 1], a
    xor  a
    ld   [R_STEP], a
    ret
.open:
    ld   a, [$C188]             ; (they are still moving)
    ld   b, a
    ld   a, [$C18D]
    or   b
    ret  nz
    ld   a, [R_DOOR]
    ld   b, a
    xor  a
    ld   [R_DOOR], a
    ld   a, b
    cp   $02
    jr   nz, .done
    ld   a, $01
    ld   [$C190], a
    ld   [$C18C], a             ; wEnqueueDoorsOpening
    ld   a, $04                 ; NOISE_SFX_DOOR_UNLOCKED
    ldh  [$FFF4], a
    jr   .done
.shut:
    ld   a, [$C188]
    and  a
    ret  nz
    ld   a, [R_DOOR]
    and  a
    jr   nz, .done
    inc  a
    ld   [R_DOOR], a
    jr   .done
.chest:
    ldh  a, [$FFF8]             ; (he has it already)
    and  $10
    jr   nz, .done
    push hl
    xor  a                      ; (patches/ownrooms.py addChests knows where: as 02:5ECC, but it is in bank 2)
    call .spot
    ld   a, $03                 ; TRANSCIENT_VFX_CHEST_APPEARS
    call $0CC7                  ; AddTranscientVfx
    pop  hl
    jr   .done
.spot:
    ld   a, [REC_SPOT]
    ld   b, a
    swap a
    and  $F0
    ld   c, a
    ld   a, b
    and  $F0
    ld   b, a
    ldh  a, [$FF99]             ; one down if Link is there
    sub  b
    sub  $08
    cp   $10
    jr   nc, .free
    ldh  a, [$FF98]
    sub  c
    add  a, $08
    cp   $20
    jr   nc, .free
    ld   a, b
    add  a, $10
    ld   b, a
.free:
    ld   a, c
    add  a, $08
    ldh  [$FFD7], a
    ld   a, b
    add  a, $10
    ldh  [$FFD8], a
    ret
; F: a square in each frame
.tiles:
    call .which
    jp   nc, .done
    ld   a, d
    cp   FLOOR
    jr   z, .put
    cp   $20                    ; (something solid: not on Link)
    jr   z, .solid
    cp   BLOCK
    jr   c, .put
    cp   PUSH_BLOCK + 1
    jr   nc, .put
.solid:
    ld   a, e
    swap a
    and  $F0
    ld   b, a
    ldh  a, [$FF98]
    sub  b
    add  a, $07
    cp   $1E
    jr   nc, .put
    ld   a, e
    and  $F0
    ld   b, a
    ldh  a, [$FF99]
    sub  b
    cp   $20
    ret  c
.put:
    ld   hl, R_STEP
    inc  [hl]
    ld   a, d
    cp   BLOCK
    call z, .fix
    ld   a, d
    jp   Put
.fix:                           ; (nobody pushes this one)
    push de
    ld   a, e
    swap a
    and  $0F
    add  a, a
    add  a, LOW(R_FIXED)
    ld   l, a
    ld   h, HIGH(R_FIXED)
    ld   a, e
    and  $0F
    cp   $08
    jr   c, .low
    inc  l
    sub  $08
.low:
    ld   b, a
    call BitOf
    or   [hl]
    ld   [hl], a
    pop  de
    ret
; E: an enemy in each frame
.enemies:
    call .which
    jp   nc, .done
    ld   hl, R_STEP
    inc  [hl]
    push de
    ld   a, d
    ld   bc, $0000
    call $3B86                  ; SpawnNewEntity_trampoline: de
    pop  bc
    ret  c
    ld   hl, $C460              ; wEntitiesLoadOrderTable: (the game does not remember whether it was beaten)
    add  hl, de
    ld   [hl], $FF
    ld   a, c
    swap a
    and  $F0
    add  a, $08
    ldh  [$FFD7], a
    ld   hl, $C200              ; wEntitiesPosXTable
    add  hl, de
    ld   [hl], a
    ld   a, c
    and  $F0
    add  a, $10
    ldh  [$FFD8], a
    ld   hl, $C210              ; wEntitiesPosYTable
    add  hl, de
    ld   [hl], a
    ld   hl, $C310              ; wEntitiesPosZTable
    add  hl, de
    ld   [hl], $00
    ld   a, $02                 ; TRANSCIENT_VFX_POOF
    jp   $0CC7
.which:                         ; hl: number, how many, cells -> d: the number, carry: e: the cell that is next. Else hl: what comes next
    ld   d, [hl]
    inc  hl
    ld   b, [hl]
    inc  hl
    ld   a, [R_STEP]
    cp   b
    jr   nc, .all
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ld   e, [hl]
    scf
    ret
.all:
    ld   c, b
    ld   b, $00
    add  hl, bc
    and  a
    ret
""" % SOLVED


def cellOf(cell):
    return cell // 10 << 4 | cell % 10


def compiled(drawing):
    """A room's bytes for the game"""
    fixed = b"".join(sum(1 << x for x in range(10) if drawing.tiles[y * 10 + x] == roomdraw.BLOCK).to_bytes(2, "little") for y in range(8))
    rules = drawing.rules
    shut = bool(rules) and roomrules.Player(drawing).locked
    lever = drawing.tiles.index(roomdraw.LEVER) if roomdraw.LEVER in drawing.tiles else None
    data = bytearray((bool(rules) | shut << 1 | any(rule.when == "S" for rule in rules) << 2, 0xFF if lever is None else cellOf(lever), len(rules), (1 << len(rules)) - 1)) + fixed
    for rule in rules:
        cells = rule.cells if rule.when != "K" else []
        head = bytes((roomrules.WHEN.index(rule.when), 1 << rule.after if rule.after is not None else 0))
        body = bytes((len(cells), *map(cellOf, cells))) + (bytes(drawing.tiles[cell] for cell in cells) if rule.when == "G" else b"")
        does = b"".join(bytes((roomrules.DO.index(letter) + 1, *((number, len(cells_), *map(cellOf, cells_)) if number is not None else ()))) for letter, number, cells_ in rule.do) + b"\0"
        data += bytes((len(body) + len(does) + 4,)) + head + bytes((len(body) + 4,)) + body + does
    return bytes(data)


def _picture(text):
    """8x8 tiles, one under the other"""
    rows = text.split()
    return b"".join(bytes((sum((int(color) & 1) << 7 - x for x, color in enumerate(row)), sum((int(color) >> 1) << 7 - x for x, color in enumerate(row)))) for row in rows)


def addObjects(rom):
    """What they look like. (The crystal has the same place in the video memory: roomdraw.py CRYSTAL_TILESET)"""
    from patches import bossdoors
    from roomInfo import RoomInfo
    doors = {number for pair in bossdoors.NIGHTMARE_DOORS for number in pair}
    bank = rom.banks[BANK]
    pictures = bytes(rom.banks[0x2D][0x1000 + roomdraw.CRYSTAL_TILESET * 0x100:][:0x100])
    ours = _picture(PRESSED_ART) + _picture(MARK_ART) + _picture(LEVER_ART) + _picture(PULLED_ART)
    bank[PICTURES - 0x4000:PICTURES - 0x4000 + 0x100] = pictures[:0x40] + ours + pictures[0x40 + len(ours):]
    for number, (tiles, flips, like, solid) in OBJECTS.items():
        assert number not in doors, "%02X is a door of patches/bossdoors.py" % number
        at = FOR_METATILES[1] + number * 4
        rom.banks[FOR_METATILES[0]][at:at + 4] = bytes(tiles)
        rom.banks[8][PHYSICS + number] = solid
        for map_nr in range(8):
            info = RoomInfo(rom, ownrooms.SLOTS[2 if map_nr >= 6 else 1][0], map_nr, False)
            attributes, start = rom.banks[info.attribute_bank], info.attribute_addr & 0x3FFF
            attributes[start + number * 4:start + number * 4 + 4] = bytes(color & 0x07 | flip for color, flip in zip(attributes[start + like * 4:start + like * 4 + 4], flips))


def wanted():
    """Does the seed have such rooms?"""
    import ownrooms as own
    return any(own.drawingOf(name) and own.drawingOf(name).engine() for name in own.names)


def addRules(rom):
    """Once patches/crossed.py put the rooms there"""
    if not wanted():
        return
    from patches.crossed import _stub
    from patches.doors import STUB_ADDR
    asm = Assembler()
    asm.process(CODE_ASM, base_address=CODE, bank=BANK)
    asm.link()
    code = list(asm.getSections())[0].data
    bank = rom.banks[BANK]
    addObjects(rom)
    assert not any(bank[:TILES - 0x4000]) and CODE + len(code) <= TILES, len(code)
    bank[0:len(code)] = code
    bank[TILES - 0x4000:TILES - 0x4000 + 0x400] = rom.banks[FOR_METATILES[0]][FOR_METATILES[1]:FOR_METATILES[1] + 0x400]
    at, there = DATA, {}
    for room, own in rom.own_rooms.items():
        if not own.drawing or not roomdraw.Drawing(own.drawing).engine():
            continue
        if own.drawing not in there:
            data = compiled(roomdraw.Drawing(own.drawing))
            assert at + len(data) <= PICTURES, "too many rules"
            bank[at - 0x4000:at - 0x4000 + len(data)] = data
            there[own.drawing] = at
            at += len(data)
        bank[DIRECTORY - 0x4000 + (room - ownrooms.FIRST) * 2:DIRECTORY - 0x4000 + (room - ownrooms.FIRST) * 2 + 2] = there[own.drawing].to_bytes(2, "little")
    # In each frame, before the doors (patches/doors.py has a stub there)
    _stub(rom, 0x02, STUB, """
        ldh  a, [$%04X]         ; hOwnMap
        and  a
        jp   z, $%04X
        call far
        ldh  a, [$FFD7]
        and  a
        jp   z, $%04X
        ld   a, [$C18E]         ; (what was at 02:5D4F)
        ret
    far:
        ld   a, $02
        push af
        ld   hl, $4000
        ld   a, $%02X
        jp   $3FF5
    """ % (ownrooms.HRAM, STUB_ADDR, STUB_ADDR, BANK))
    rom.patch(0x02, 0x1D4F, ASM("call $%04X" % STUB_ADDR), ASM("call $%04X" % STUB))
    # The pictures: tileset $2F is in this bank (00:062F, 00:2F60)
    assert not any(rom.banks[0][TILE_STUB:TILE_STUB + 15]), "bank 0 in use"
    end = ownrooms.STUB_0 + len(bytes.fromhex(ASM("add hl, de\nld a, $00\nld [$2100], a\ncall $0000\nld a, $20").decode()))
    assert bytes(rom.banks[0][end:end + 4]) == bytes.fromhex(ASM("ld [$2100], a\nret").decode())
    stub = bytes.fromhex(ASM("""
        jr   after
        ldh  a, [$FF94]         ; hWorldTileset
        add  a, $50
        ld   h, a
        cp   $%02X
        ret  nz
        ld   a, $%02X
        jp   $%04X
    after:
    """ % (PICTURES >> 8, BANK, end), TILE_STUB).decode())
    rom.banks[0][TILE_STUB:TILE_STUB + len(stub)] = stub
    rom.patch(0x00, 0x062F, ASM("ldh a, [$FF94]\nadd a, $50\nld h, a"), ASM("call $%04X" % (TILE_STUB + 2)), fill_nop=True)
    rom.patch(0x00, 0x2F60, ASM("add a, $50\nld h, a"), ASM("call $%04X" % (TILE_STUB + 2)))
