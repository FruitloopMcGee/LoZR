"""The pieces of the room builder's Puzzles that patches/roompieces.py has no space for: its code goes on here, in the same bank, with the same names.

Covered tiles show how many pits are around them, arrows let Link go one way only, switches with symbols want their order, and cards turn over in pairs.
What patches/roomrules.py waits for is in V_MEET."""
MORE = 48 + 31                                   # where in roompieces.py MORE this begins (behind V_WARPS)

CONSTANTS = """
V_AX        := V_ICE + 79       ; where Link was, for the arrows
V_AY        := V_AX + 1
V_SCAN      := V_AX + 2         ; the cell that is looked at next
V_CLOSED    := V_AX + 3         ; not 0: one that is still covered was there since the last time around
V_CARD      := V_AX + 4         ; the first open card, and the second one if they do not match: cell + 1
V_CARD2     := V_AX + 5
V_TURN      := V_AX + 6         ; how long they still stay open
V_NEXT      := V_AX + 7         ; how many switches of the combination are right
V_RESET     := V_AX + 8         ; how many still have to go out again
V_ORDER     := V_AX + 9         ; up to 8 cells, $FF
V_MEET      := V_AX + 18        ; what is done here: 1: the combination, 2: all pairs, 4: the picture, 8: the thief (patches/roomrules.py Test)
V_PICTURE   := V_AX + 19        ; where its four parts belong
V_KIND      := V_AX + 23        ; what V_ICE moves: an ice block, or a part of a picture: that goes one cell only
PICTURE     := $%(picture)02X
V_FIRES     := V_AX + 24        ; up to 8 squares that burn: the cell + 1 (0: free), how long until it does something (bit 7: it was a keg)
V_THIEF     := V_AX + 40        ; the thief: 0: there is none, 1: it is about, 2: caught
V_TCELL     := V_AX + 41        ; the cell it is in or gets to, which way, how many pixels that still is, where its picture is
V_TDIR      := V_AX + 42
V_TLEFT     := V_AX + 43
V_TPX       := V_AX + 44
V_TPY       := V_AX + 45
V_STUCK     := V_AX + 46        ; not 0: it can't get away any more
V_LAST      := V_AX + 47        ; the square Link was on as it moved last, and the one of the grid he goes to now: cell + 1, 0: none
V_TO        := V_AX + 48
V_DROPS     := V_AX + 49        ; blocks that fell to another floor: how many bytes, then for each its screen, cell and object
V_FALL      := V_AX + 74        ; how long the block at V_X, V_Y still falls
V_MANY      := V_AX + 75        ; how many crystals are here
V_CAME      := V_AX + 76        ; 1: Link just came in
DROPS_MOST  := 24
GRID        := $%(grid)02X
SOLID_LIST  := $%(solid)02X      ; (high byte) how solid each object is
R_HERE      := $BF61            ; patches/roomrules.py: which screen of a big room this is
HOLE        := $%(hole)02X
TRAIL       := $%(trail)02X
FIRE        := $%(fire)02X
KEG         := $%(keg)02X
THIEF       := $%(thief)02X
CRACKED     := $A9
UNLIT       := $AB
RED         := $%(red)02X      ; (up, + 1: down)
BLUE        := $%(blue)02X
FIELD       := $%(field)02X
FIELD_PIT   := $%(field_pit)02X
NUMBERS     := $%(numbers)02X
ARROWS      := $%(arrows)02X
SYMBOLS     := $%(symbols)02X
SYMBOLS_LIT := $%(symbols_lit)02X
PLATES      := $%(plates)02X
CARDS       := $%(cards)02X
"""

CODE_ASM = """
; As the room loads. (Its V_ORDER comes with its warp tiles)
LoadPuzzles:
    ld   hl, V_FIRES
    ld   b, $19
    xor  a
.none:
    ld   [hl+], a
    dec  b
    jr   nz, .none
    call LoadThief
    call Lands
    ld   hl, OBJECTS
.hole:
    ld   a, [hl]
    cp   HOLE
    call z, Below
    inc  l
    ld   a, l
    cp   LOW(OBJECTS) + $7A
    jr   nz, .hole
    ld   hl, V_SCAN
    ld   b, $07
    xor  a
.clear:
    ld   [hl+], a
    dec  b
    jr   nz, .clear
    ld   [V_MEET], a
    ldh  a, [$FF98]
    ld   [V_AX], a
    ldh  a, [$FF99]
    ld   [V_AY], a
    ld   de, V_ORDER            ; those of the combination that are right already (a big room that he comes back to)
.order:
    ld   a, [de]
    cp   $FF
    ret  z
    add  a, LOW(OBJECTS)
    ld   l, a
    ld   h, HIGH(OBJECTS)
    ld   a, [hl]
    sub  SYMBOLS_LIT
    cp   $04
    ret  nc
    ld   hl, V_NEXT
    inc  [hl]
    inc  e
    ld   a, [de]
    inc  a
    jr   nz, .order
    ld   a, $01
    ld   [V_MEET], a
    ret

; A hole leads to the next screen: the game takes him there, to the same place (its pits of this kind use the first warp). Keeps hl
Below:
    push hl
    ld   hl, $D401              ; wWarp0MapCategory, Map, Room
    ld   a, $01
    ld   [hl+], a
    ldh  a, [$FF81]
    ld   [hl+], a
    ldh  a, [$FF82]
    inc  a
    ld   [hl], a
    pop  hl
    ret

; As he leaves: what is only open for a moment is as it was
LeavePuzzles:
    ld   hl, OBJECTS            ; what burns is gone
.burns:
    ld   a, [hl]
    cp   FIRE
    jr   nz, .not
    ld   [hl], FLOOR
.not:
    inc  l
    ld   a, l
    cp   LOW(OBJECTS) + $7A
    jr   nz, .burns
    ld   a, [V_ICE]             ; an ice block slides: it stays where it is
    and  a
    jr   z, .cards
    ld   a, [V_CELL]
    ld   e, a
    call There
    ld   a, [V_KIND]
    ld   [hl], a
.cards:
    ld   a, [V_CARD]
    call .closes
    ld   a, [V_CARD2]
.closes:
    and  a
    ret  z
    dec  a
    ld   e, a
    call There
    sub  PLATES - CARDS
    ld   [hl], a
    ret

; The game lets Link push a stone block over everything that is not solid. Here it only goes where the room check has it go
Guard:
    ld   hl, $C191              ; how long he pushes
    ld   a, [hl]
    and  a
    ret  z
    call Ahead
    ret  nc
    cp   PUSH_BLOCK
    ret  nz
    push de
    ldh  a, [$FF9E]
    call Next
    call There
    jr   nc, .fine              ; (to another screen)
    call Open
    jr   nc, .no
    push de                     ; a warp tile takes no rolling blocks and mirrors
    call Warp
    pop  de
    jr   nc, .fine
    pop  de
    call IsDie
    ret  nc
    jr   .stops
.fine:
    pop  de
    ret
.no:
    pop  de
.stops:
    xor  a
    ld   [$C191], a
    ret

; ---- Arrows: who is on one can only leave it that way
Arrows:
    ldh  a, [$FF98]
    ld   d, a
    ldh  a, [$FF99]
    ld   e, a
    ld   a, [V_AX]
    ld   b, a
    ld   a, [V_AY]
    ld   c, a
    ld   a, d                   ; (he can get to another place at once: a warp)
    sub  b
    add  a, $08
    cp   $11
    jr   nc, .stays
    ld   a, e
    sub  c
    add  a, $08
    cp   $11
    jr   nc, .stays
    push de
    ld   d, b
    ld   e, c
    call CellOf
    call There
    pop  de
    jr   nc, .stays
    sub  ARROWS
    cp   $04
    jr   nc, .stays
    ld   l, a
    ld   a, d                   ; to another column? (Held back a bit before that: nothing there may happen)
    cp   b
    jr   z, .column
    ld   h, $00                 ; (to the right)
    ld   a, $03
    jr   nc, .across
    inc  h
    ld   a, $FD
.across:
    add  a, d
    xor  b
    and  $F0
    jr   z, .column
    ld   a, h
    cp   l
    jr   z, .column
    ld   d, b
    ld   a, b
    ldh  [$FF98], a
    ldh  [$FF9F], a
.column:
    ld   a, e                   ; to another row?
    cp   c
    jr   z, .stays
    ld   h, $03                 ; (down)
    ld   a, $FB
    jr   nc, .down
    dec  h
    ld   a, $F5
.down:
    add  a, e
    push bc
    ld   b, a
    ld   a, c
    sub  $08
    xor  b
    pop  bc
    and  $F0
    jr   z, .stays
    ld   a, h
    cp   l
    jr   z, .stays
    ld   e, c
    ld   a, c
    ldh  [$FF99], a
    ldh  [$FFA0], a
.stays:
    ld   a, d
    ld   [V_AX], a
    ld   a, e
    ld   [V_AY], a
    ret

; d, e: a place -> e: its cell
CellOf:
    ld   a, d
    swap a
    and  $0F
    ld   d, a
    ld   a, e
    sub  $08
    and  $F0
    or   d
    ld   e, a
    ret

; ---- What he steps on
Tread:
    call Around
    call Cards
    ldh  a, [$FFA2]             ; hLinkPositionZ
    and  a
    ret  nz
    call Here
    ld   e, a
    call There
    ret  nc
    cp   FIELD
    jr   z, .field
    cp   FIELD_PIT
    jr   z, .pit
    sub  CARDS
    cp   $06
    ret  nc
    jp   Cards.opens
.pit:
    ld   a, PIT
    jp   Put
.field:
    ld   a, $0E                 ; WAVE_SFX_FLOOR_SWITCH
    ldh  [$FFF3], a

; e: a covered tile -> it shows how many pits are around it
Uncover:
    ld   bc, $0800              ; c: how many
    ld   hl, .around
.one:
    push hl
    ld   a, [hl]
    add  a, e
    ld   d, e
    ld   e, a
    call There
    ld   e, d
    jr   nc, .no
    ld   hl, .pits
.pit:
    cp   [hl]
    jr   z, .is
    ld   d, a
    ld   a, [hl+]
    inc  a
    ld   a, d
    ld   d, e
    jr   nz, .pit
    jr   .no
.is:
    inc  c
.no:
    pop  hl
    inc  hl
    dec  b
    jr   nz, .one
    ld   a, c
    add  a, NUMBERS
    jp   Put
.around:
    db   $EF, $F0, $F1, $FF, $01, $0F, $10, $11
.pits:
    db   FIELD_PIT, PIT, $AE, $AF, $B0, $D8, $FF

; A few cells in each frame: around a tile without a pit beside it all others open, too. And is there a card that is still closed?
Around:
    ld   b, $08
.cell:
    push bc
    ld   a, [V_SCAN]
    ld   e, a
    call There
    jr   nc, .next
    ld   c, a
    sub  CARDS
    cp   $06
    jr   nc, .noCard
    ld   a, $01
    ld   [V_CLOSED], a
.noCard:
    ld   a, c
    cp   NUMBERS
    jr   nz, .next
    ld   b, $08
    ld   hl, Uncover.around
.beside:
    push hl
    ld   a, [hl]
    add  a, e
    ld   d, e
    ld   e, a
    call There
    jr   nc, .no
    cp   FIELD
    jr   nz, .no
    pop  hl
    pop  bc
    jp   Uncover                ; (one in each frame: that is how it spreads)
.no:
    ld   e, d
    pop  hl
    inc  hl
    dec  b
    jr   nz, .beside
.next:
    pop  bc
    ld   hl, V_SCAN
    inc  [hl]
    bit  7, [hl]
    jr   z, .more
    ld   [hl], $00              ; once around
    ld   a, [V_CLOSED]
    ld   hl, V_CARD
    or   [hl]
    ld   hl, V_MEET
    res  1, [hl]
    jr   nz, .closed
    set  1, [hl]
.closed:
    xor  a
    ld   [V_CLOSED], a
    push bc
    call Picture
    pop  bc
.more:
    dec  b
    jr   nz, .cell
    ret

; Are its parts where they belong?
Picture:
    ld   bc, V_PICTURE
    ld   d, PICTURE
.part:
    ld   a, [bc]
    add  a, LOW(OBJECTS)
    ld   l, a
    ld   h, HIGH(OBJECTS)
    ld   a, [hl]
    cp   d
    ret  nz
    inc  c
    inc  d
    ld   a, d
    cp   PICTURE + 4
    jr   nz, .part
    ld   hl, V_MEET
    set  2, [hl]
    ret

; ---- Cards: two that do not match turn back once he is off them, one after the other
Cards:
    ld   a, [V_TURN]
    cp   $FF
    jr   z, .first
    ld   a, [V_CARD2]
    and  a
    ret  z
    dec  a
    ld   e, a
    call Here
    cp   e
    ret  z
    ld   hl, V_TURN
    dec  [hl]
    ret  nz
    ld   [hl], $FF
    ld   hl, V_CARD2
    jr   .back
.first:
    xor  a
    ld   [V_TURN], a
    ld   hl, V_CARD
.back:
    ld   e, [hl]
    ld   [hl], $00
    dec  e
    ld   a, $0E
    ldh  [$FFF3], a
    call There
    sub  PLATES - CARDS
    jp   Put
.opens:                         ; a: what is on the one under him, e: its cell
    ld   d, a
    ld   a, [V_TURN]            ; two are open: these turn back first
    cp   $FF
    ret  z
    ld   a, [V_CARD2]
    and  a
    jr   z, .free
    ld   a, $01
    ld   [V_TURN], a
    ret
.free:
    ld   a, $0E
    ldh  [$FFF3], a
    ld   a, [V_CARD]
    and  a
    jr   nz, .second
    ld   a, e
    inc  a
    ld   [V_CARD], a
    jr   .shows
.second:
    dec  a
    ld   b, e
    ld   e, a
    call There
    ld   e, b
    sub  PLATES
    cp   d
    jr   nz, .wrong
    xor  a
    ld   [V_CARD], a
    ld   a, $02                 ; JINGLE_PUZZLE_SOLVED
    ldh  [$FFF2], a
    jr   .shows
.wrong:
    ld   a, e
    inc  a
    ld   [V_CARD2], a
    ld   a, $18
    ld   [V_TURN], a
.shows:
    ld   a, d
    add  a, PLATES
    jp   Put

; ---- The combination. e: a switch with a symbol that was hit
Combination:
    ld   a, [V_RESET]
    and  a
    jp   nz, There              ; (it stays as it is)
    ld   a, [V_NEXT]
    ld   b, a
    add  a, LOW(V_ORDER)
    ld   l, a
    ld   h, HIGH(V_ORDER)
    ld   a, [hl+]
    cp   e
    jr   nz, .wrong
    ld   a, b
    inc  a
    ld   [V_NEXT], a
    ld   a, [hl]
    inc  a
    jr   nz, .more
    ld   a, $01
    ld   hl, V_MEET
    or   [hl]
    ld   [hl], a
.more:
    call There
    sub  SYMBOLS - SYMBOLS_LIT
    ret
.wrong:
    ld   a, $1D                 ; JINGLE_WRONG_ANSWER
    ldh  [$FFF2], a
    ld   a, b
    ld   [V_RESET], a
    xor  a
    ld   [V_NEXT], a
    jp   There

; After the wrong one all others go out, one in each frame
GoOut:
    ld   a, [V_RESET]
    and  a
    ret  z
    dec  a
    ld   [V_RESET], a
    add  a, LOW(V_ORDER)
    ld   l, a
    ld   h, HIGH(V_ORDER)
    ld   e, [hl]
    call There
    add  a, SYMBOLS - SYMBOLS_LIT
    jp   Put

; ---- A trail of powder. Fire runs along it, sets off kegs and lights torches
Fires:
    call Lights
    ld   hl, V_FIRES            ; all burn on, and one does something
    ld   b, $08
    ld   de, $0000
.fire:
    ld   a, [hl+]
    and  a
    jr   z, .next
    ld   a, [hl]                ; (bit 6: it has done all it could)
    and  $3F
    jr   z, .ready
    dec  [hl]
    jr   .next
.ready:
    ld   d, h
    ld   e, l
.next:
    inc  l
    dec  b
    jr   nz, .fire
    ld   a, d
    and  a
    ret  z
    ld   h, d
    ld   l, e
    ld   a, [hl-]               ; was it a keg?
    ld   c, a
    ld   a, [hl]
    dec  a
    ld   e, a
    push hl
    ld   b, $04
.beside:
    push de
    ld   a, b
    dec  a
    call Next
    call There
    jr   nc, .no
    cp   TRAIL
    jr   z, .burns
    cp   KEG
    jr   z, .keg
    cp   UNLIT
    jr   z, .torch
    bit  7, c
    jr   z, .no
    cp   CRACKED
    jr   z, .breaks
.no:
    pop  de
    dec  b
    jr   nz, .beside
    pop  hl
    bit  6, c                   ; nothing is left to do here: it goes out, a bit later
    jr   nz, .out
    inc  l
    ld   a, c
    or   $4C
    ld   [hl], a
    ret
.out:
    ld   [hl], $00
    ld   a, FLOOR
    jp   Put
.burns:
    pop  hl
    pop  hl
    ld   b, $05
    jr   Ignite
.keg:
    pop  hl
    pop  hl
    ld   b, $9E
    jr   Ignite
.torch:
    pop  hl
    pop  hl
    xor  a                      ; (the room is not dark any more)
    ld   [$C3CD], a
    ld   a, $12                 ; (as a torch)
    ldh  [$FFF4], a
    ld   a, $AC
    jp   Put
.breaks:
    pop  hl
    pop  hl
    call Poof
    ld   a, $0C                 ; NOISE_SFX_EXPLOSION
    ldh  [$FFF4], a
    ld   a, FLOOR
    jp   Put

; e: a cell, b: how long -> it burns
Ignite:
    ld   hl, V_FIRES
    ld   c, $08
.slot:
    ld   a, [hl]
    and  a
    jr   z, .free
    inc  l
    inc  l
    dec  c
    jr   nz, .slot
    ret                         ; (too many: that one waits)
.free:
    ld   a, e
    inc  a
    ld   [hl+], a
    ld   [hl], b
    ld   a, $0D                 ; (as fire)
    bit  7, b
    jr   z, .small
    ld   a, $0C
    push af
    push de
    call Poof
    pop  de
    pop  af
.small:
    ldh  [$FFF4], a
    ld   a, FIRE
    jp   Put

; e: a cell -> smoke there
Poof:
    push de
    ld   a, e
    call Place
    ld   a, b
    ldh  [$FFD7], a
    ld   a, c
    ldh  [$FFD8], a
    ld   a, $02                 ; TRANSCIENT_VFX_POOF
    call $0CC7                  ; AddTranscientVfx
    pop  de
    ret

; Does powder, or the Magic Rod's fire, touch the trail?
Lights:
    ld   c, $0F
.entity:
    ld   b, $00
    ld   hl, $C280              ; wEntitiesStatusTable
    add  hl, bc
    ld   a, [hl]
    and  a
    jr   z, .next
    ld   hl, $C3A0              ; wEntitiesTypeTable
    add  hl, bc
    ld   a, [hl]
    cp   $08
    jr   z, .fire
    cp   $04
    jr   nz, .next
.fire:
    ld   hl, $C200
    add  hl, bc
    ld   a, [hl]
    dec  a
    swap a
    and  $0F
    ld   e, a
    ld   hl, $C210
    add  hl, bc
    ld   a, [hl]
    sub  $09
    and  $F0
    or   e
    ld   e, a
    call There
    jr   nc, .next
    cp   TRAIL
    ld   b, $07
    jr   z, .lit
    cp   KEG
    ld   b, $9E
    jr   z, .lit
.next:
    dec  c
    bit  7, c
    jr   z, .entity
    ret
.lit:
    jp   Ignite

; ---- The thief with the key. On its grid Link goes one square at a time. For each square that he goes, there or beside it, the thief goes one, too: to where he is farther away. In a dead end it is caught
LoadThief:
    ld   a, $01
    ld   [V_CAME], a
    xor  a
    ld   [V_FALL], a
    ld   [V_MANY], a
    ld   hl, OBJECTS
.cell:
    ld   a, [hl]
    cp   THIEF
    jr   z, .found
    inc  l
    ld   a, l
    cp   LOW(OBJECTS) + $7A
    jr   nz, .cell
    ret
.found:
    ld   [hl], GRID
    ld   a, l
    sub  LOW(OBJECTS)
    ld   [V_TCELL], a
    call Place
    ld   a, b
    ld   [V_TPX], a
    ld   a, c
    ld   [V_TPY], a
    ld   a, $01
    ld   [V_THIEF], a
    ret

Thief:
    ld   hl, V_FALL             ; (a block that falls)
    ld   a, [hl]
    and  a
    jr   z, .noFall
    dec  [hl]
.noFall:
    ld   a, [V_THIEF]
    cp   $01
    ret  nz
    ld   a, [V_TLEFT]
    and  a
    jr   z, .stands
    sub  $02                    ; it gets to its square. Link waits
    ld   [V_TLEFT], a
    call Here
    ld   e, a
    call There
    cp   GRID
    jr   nz, .walks
    ld   a, $01
    ldh  [$FFA1], a             ; hLinkInteractiveMotionBlocked
.walks:
    ld   a, [V_TDIR]
    ld   hl, V_TPX
    bit  1, a
    jr   z, .across
    inc  hl
.across:
    dec  a                      ; (left: 0, up: 1)
    cp   $02
    ld   b, $02
    jr   nc, .more
    ld   b, $FE
.more:
    ld   a, [hl]
    add  a, b
    ld   [hl], a
    ret
.stands:
    ldh  a, [$FFA2]             ; hLinkPositionZ, wLinkMotionState
    ld   b, a
    ld   a, [$C11C]
    or   b
    ret  nz
    call Here
    ld   e, a
    ld   a, [V_TCELL]
    cp   e
    jp   z, .caught
    ld   a, [V_TO]
    and  a
    jr   nz, .steps
    call There
    cp   GRID
    jr   nz, .arrives           ; (beside the grid he walks as always)
    ld   a, [V_LAST]            ; a new square: to its middle first
    dec  a
    cp   e
    jr   nz, .there
    ldh  a, [$FFCB]             ; hPressedButtonsMask: right, left, up, down
    and  $0F
    jr   z, .there
    ld   c, $FF
.way:
    inc  c
    srl  a
    jr   nc, .way
    ld   a, c
    push de
    call Next
    call There
    jr   nc, .blocked
    ld   l, a
    ld   h, SOLID_LIST
    ld   a, [hl]
    and  a
    jr   nz, .blocked
    pop  hl
    ld   a, c
    ldh  [$FF9E], a             ; hLinkDirection
    jr   .there
.blocked:                       ; (as always: he pushes what is there)
    pop  de
    ret
.there:
    ld   a, e
    inc  a
    ld   [V_TO], a
.steps:
    ld   a, [V_TO]
    dec  a
    ld   e, a
    call Place                  ; b, c: its middle
    ld   d, $00                 ; how many of the two are right
    ld   hl, $FF98
    ld   a, b
    call .nears
    inc  hl
    ld   a, c
    call .nears
    ld   a, d
    cp   $02
    jr   z, .arrives
    ld   a, $01
    ldh  [$FFA1], a
    ldh  a, [$FF9E]             ; he walks: two pictures for each way
    ld   hl, .looks
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ld   b, [hl]
    ld   a, [P_COUNT]
    rra
    rra
    rra
    and  $01
    add  a, b
    ldh  [$FF9D], a             ; hLinkAnimationState
    ret
.looks:
    db   $0A, $06, $04, $00
.arrives:
    xor  a
    ld   [V_TO], a
    ld   a, e
    inc  a
    ld   hl, V_LAST
    cp   [hl]
    ret  z
    ld   [hl], a
    ld   a, [V_TCELL]
    cp   e
    jr   z, .caught
    ; its turn
    ld   d, e
    ld   e, a
    call .distance
    ld   [V_STUCK], a           ; (beside it: then it is stuck, if no way is found)
    inc  a
    ld   c, a
    ld   b, $04
    ld   h, $FF
.try:
    push hl
    push de
    ld   a, b
    dec  a
    call Next
    call There
    jr   nc, .no
    cp   GRID
    jr   nz, .no
    call .distance
    cp   c
    jr   nz, .no
    ld   a, e
    ld   [V_TCELL], a
    pop  de
    pop  hl
    ld   h, b
    push hl
    push de
.no:
    pop  de
    pop  hl
    dec  b
    jr   nz, .try
    ld   a, h
    inc  a
    jr   z, .stuck
    ld   a, h
    dec  a
    ld   [V_TDIR], a
    ld   a, $10
    ld   [V_TLEFT], a
    xor  a
    ld   [V_STUCK], a
    ret
.stuck:
    ld   a, [V_STUCK]
    cp   $01
    ret  z
    xor  a
    ld   [V_STUCK], a
    ret
.caught:
    ld   a, $02
    ld   [V_THIEF], a
    ld   hl, V_MEET
    set  3, [hl]
    ld   a, $01                 ; JINGLE_TREASURE_FOUND
    ldh  [$FFF2], a
    ld   a, [V_TPX]
    ldh  [$FFD7], a
    ld   a, [V_TPY]
    ldh  [$FFD8], a
    ld   a, $02
    jp   $0CC7
; hl: where Link is, a: where he should be: one nearer. d: + 1 if he is there
.nears:
    cp   [hl]
    jr   z, .right
    jr   c, .back
    inc  [hl]
    ret
.back:
    dec  [hl]
    ret
.right:
    inc  d
    ret
; d, e: cells -> a: how many squares that is. Keeps bc, de
.distance:
    push bc
    ld   a, d
    and  $0F
    ld   b, a
    ld   a, e
    and  $0F
    sub  b
    jr   nc, .plus
    cpl
    inc  a
.plus:
    ld   b, a
    ld   a, d
    swap a
    and  $0F
    ld   c, a
    ld   a, e
    swap a
    and  $0F
    sub  c
    jr   nc, .plus2
    cpl
    inc  a
.plus2:
    add  a, b
    pop  bc
    ret

; ---- Two floors: what is pushed into a hole is on the next screen then. Blocks that fell here
Lands:
    ld   hl, V_DROPS
    ld   a, [hl+]
    and  a
    ret  z
    cp   DROPS_MOST + 1
    ret  nc
    ld   b, a
.one:
    ld   a, [R_HERE]
    cp   [hl]
    jr   nz, .not
    ld   [hl], $FF
    push hl
    push bc
    inc  hl
    ld   a, [hl+]
    ld   e, a
    ld   d, [hl]
    push de
    call Open
    pop  de
    jr   nc, .no
    push de
    call Cover
    pop  de
    call There
    ld   [hl], d
.no:
    pop  bc
    pop  hl
.not:
    inc  hl
    inc  hl
    inc  hl
    dec  b
    dec  b
    dec  b
    jr   nz, .one
    ret

; He fell onto a block: he comes down beside it, where there is space. With none around the block breaks
Beside:
    ld   hl, V_CAME
    ld   a, [hl]
    and  a
    ret  z
    ld   [hl], $00
    call Here
    ld   e, a
    call There
    ret  nc
    cp   PUSH_BLOCK
    jr   z, .block
    cp   ICE_BLOCK
    ret  nz
.block:
    ld   b, $04                 ; down, up, left, right
.way:
    push de
    ld   a, b
    dec  a
    call Next
    push bc
    call Open
    pop  bc
    jr   c, .found
    pop  de
    dec  b
    jr   nz, .way
    push de
    call Poof
    pop  de
    ld   a, FLOOR
    jp   Put
.found:
    ld   a, e
    pop  de
    call Place
    ld   a, b
    ldh  [$FF98], a             ; hLinkPositionX, hLinkFinalPositionX, and Y
    ldh  [$FF9F], a
    ld   a, c
    ldh  [$FF99], a
    ldh  [$FFA0], a
    ret

; V_KIND falls into the hole at e
Falls:
    ld   hl, V_DROPS
    ld   a, [hl]
    cp   DROPS_MOST
    jr   nc, .full
    ld   c, a
    add  a, $03
    ld   [hl+], a
    ld   b, $00
    add  hl, bc
    ld   a, [R_HERE]
    inc  a
    ld   [hl+], a
    ld   a, e
    ld   [hl+], a
    ld   a, [V_KIND]
    ld   [hl], a
.full:
    ld   a, $18
    ld   [V_FALL], a
    ld   a, $0C                 ; WAVE_SFX_LINK_FALL
    ldh  [$FFF3], a
    ret
"""


def names():
    import roomdraw as d
    return {"grid": d.GRID, "hole": d.HOLE, "trail": d.TRAIL, "fire": d.FIRE, "keg": d.KEG, "thief": d.THIEF, "picture": d.PICTURE[0], "red": d.COLORED[0], "blue": d.COLORED[2], "field": d.FIELD, "field_pit": d.FIELD_PIT, "numbers": d.NUMBERS[0], "arrows": d.ARROWS[0], "symbols": d.SYMBOLS[0], "symbols_lit": d.SYMBOLS_LIT[0], "plates": d.PLATES[0], "cards": d.CARDS[0]}
