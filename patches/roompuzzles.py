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
V_HOP       := V_AX + 47        ; Link hops off a block: how long he did so, and to which cell
V_HOPTO     := V_AX + 48
V_DROPS     := V_AX + 49        ; blocks that fell to another floor: how many bytes, then for each its screen, cell and object
V_FALL      := V_AX + 74        ; how long the block at V_X, V_Y still falls
V_MANY      := V_AX + 75        ; how many crystals are here
V_CAME      := V_AX + 76        ; 1: Link just came in, 2: he fell
DROPS_MOST  := 24
V_PHASE     := $B930            ; what the thief thinks about now: 0: nothing yet, 1: how far Link has to everywhere, 2, 3: where it can go, 4: the way there
V_QIN       := $B931            ; its queue: where the next one goes, where the next one is
V_QOUT      := $B932
V_BEST      := $B933            ; the best place so far: how good, where
V_BESTAT    := $B934
V_REST      := $B935            ; how long it still rests
V_FEAR      := $B936            ; not 0: it runs from Link
V_BOX       := $B937            ; it is boxed in: for so long it does nothing, then it gives up
V_DANGER    := $B938            ; a block comes to this cell, for so long
V_DTIME     := $B939
V_FEW       := $B93A            ; (5) cells
V_TOP       := $B93F            ; 1: Link came from above and is on top of blocks
QUEUE       := $B9E0            ; (32 bytes)
FAR         := $BE10            ; for each cell inside how many squares Link has to there ($FF: no way), and the thief: later $80 + which way it goes on from here
WAYS        := $BE70
FLAGS       := $%(flags)02X      ; (high byte) for each object: 1: Link can walk there, 2: the thief can, 4: a block that Link can be on top of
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
    ld   a, [V_TOP]
    and  a
    jr   nz, .stops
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
    call Occupied
    jr   z, .no
    ld   a, e                   ; (the thief does not go there now)
    ld   [V_DANGER], a
    ld   a, $30
    ld   [V_DTIME], a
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

; ---- The thief with the key. It stays away from Link: as he has 4 squares or less to go to it, it runs, faster than he does, to where he has the longest way, if it
; gets past him. Else it rests, and goes to another corner now and then. Where blocks leave it only 4 squares it gives up
LoadThief:
    ld   a, [$D475]             ; (not 0: he falls there from above)
    and  a
    ld   a, $01
    jr   z, .walked
    inc  a
.walked:
    ld   [V_CAME], a
    xor  a
    ld   [V_FALL], a
    ld   [V_MANY], a
    ld   hl, V_PHASE
    ld   b, $10
.none:
    ld   [hl+], a
    dec  b
    jr   nz, .none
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
    ld   [hl], FLOOR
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
    ld   a, $08
    ld   [V_REST], a
    ld   a, [V_TCELL]
    call .way
    ld   [hl], $00
    ret
.way:
    add  a, LOW(WAYS)
    ld   l, a
    ld   h, HIGH(WAYS)
    ret

Thief:
    ld   hl, V_FALL             ; (a block that falls)
    ld   a, [hl]
    and  a
    jr   z, .noFall
    dec  [hl]
.noFall:
    ld   hl, V_DTIME
    ld   a, [hl]
    and  a
    jr   z, .noDanger
    dec  [hl]
.noDanger:
    ld   a, [V_THIEF]
    cp   $01
    ret  nz
    ld   hl, V_BOX
    ld   a, [hl]
    and  a
    jr   z, .free
    dec  [hl]
    jp   z, .caught
    ret
.free:
    ldh  a, [$FF98]             ; does Link touch it?
    ld   b, a
    ld   a, [V_TPX]
    sub  b
    add  a, $0A
    cp   $15
    jr   nc, .apart
    ldh  a, [$FF99]
    ld   b, a
    ld   a, [V_TPY]
    sub  b
    add  a, $0A
    cp   $15
    jp   c, .caught
.apart:
    call Think
    ld   a, [V_TLEFT]
    and  a
    jr   z, .stands
    ld   c, a                   ; it runs 3 pixels in 2 frames, and walks 3 in 4
    ld   a, [V_FEAR]
    and  a
    ld   a, [P_COUNT]
    jr   z, .walks
    and  $01
    inc  a
    jr   .goes
.walks:
    and  $03
    ret  z
    ld   a, $01
.goes:
    cp   c
    jr   c, .enough
    ld   a, c
.enough:
    ld   b, a
    ld   a, c
    sub  b
    ld   [V_TLEFT], a
    ld   a, [V_TDIR]
    ld   hl, V_TPX
    bit  1, a
    jr   z, .across
    inc  hl
.across:
    dec  a                      ; (left: 0, up: 1)
    cp   $02
    ld   a, [hl]
    jr   c, .less
    add  a, b
    ld   [hl], a
    ret
.less:
    sub  b
    ld   [hl], a
    ret
.stands:
    ld   a, [V_TCELL]           ; (did something come down on it? Then it goes beside that)
    ld   e, a
    call Flags
    bit  1, a
    jr   nz, .whole
    ld   b, $04
.out:
    push de
    ld   a, b
    dec  a
    call Next
    call Flags
    bit  1, a
    jr   nz, .beside
    pop  de
    dec  b
    jr   nz, .out
    jp   .caught
.beside:
    pop  hl
    jr   .starts
.whole:
    ld   a, [P_COUNT]
    and  $07
    jr   nz, .roams
    call Boxed
    jr   nc, .roams
    ld   a, $3C
    ld   [V_BOX], a
    ld   a, $01
    ld   [V_STUCK], a
    ret
.roams:
    ld   a, [V_PHASE]           ; (it does not know the way yet)
    cp   $03
    ret  nc
    ld   a, [V_TCELL]
    ld   e, a
    call LoadThief.way
    ld   a, [hl]
    bit  7, a
    ret  z
    ld   [hl], $00
    and  $03
    ld   b, a
    inc  b
    call Next
    ld   a, e
    call MayGo
    ret  nc
    push bc
    call Here
    pop  bc
    cp   e
    ret  z
.starts:
    ld   a, b
    dec  a
    ld   [V_TDIR], a
    ld   a, e
    ld   [V_TCELL], a
    ld   a, $10
    ld   [V_TLEFT], a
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

; e: a cell (or none) -> a: what its object is (FLAGS), 0: no cell. Keeps bc, de
Flags:
    call There
    ld   a, $00
    ret  nc
    ld   a, [hl]
    ld   l, a
    ld   h, FLAGS
    ld   a, [hl]
    ret

; e: a cell -> carry: it is not at the edge. Keeps all but a
Inside:
    ld   a, e
    and  $0F
    dec  a
    cp   $08
    ret  nc
    ld   a, e
    swap a
    and  $0F
    dec  a
    cp   $06
    ret

; e: a cell -> carry: the thief can go there. Keeps bc, de
MayGo:
    call Inside
    ret  nc
    call Flags
    and  $02                    ; (no carry)
    ret  z
    ld   a, [V_DTIME]
    and  a
    scf
    ret  z
    ld   a, [V_DANGER]
    cp   e
    scf
    ret  nz
    and  a
    ret

; Is the thief on e, or does it come from there? -> z. Keeps bc, de
Occupied:
    ld   a, [V_THIEF]
    cp   $01
    ret  nz
    ld   a, [V_TCELL]
    cp   e
    ret  z
    ld   a, [V_TLEFT]
    and  a
    jr   z, .no
    push de
    ld   d, e
    ld   a, [V_TCELL]
    ld   e, a
    ld   a, [V_TDIR]
    xor  $01
    call Next
    ld   a, e
    cp   d
    pop  de
    ret
.no:
    inc  a
    ret

; -> carry: it has 4 squares or less
Boxed:
    ld   hl, V_FEW
    ld   a, [V_TCELL]
    ld   [hl], a
    ld   bc, $0100              ; b: how many, c: which one is next
.cell:
    ld   a, c
    cp   b
    jr   c, .next
    scf
    ret
.next:
    add  a, LOW(V_FEW)
    ld   l, a
    ld   h, HIGH(V_FEW)
    ld   e, [hl]
    inc  c
    ld   d, $04
.way:
    push de
    ld   a, d
    dec  a
    call Next
    call Inside
    jr   nc, .no
    call Flags
    bit  1, a
    jr   z, .no
    ld   hl, V_FEW
    ld   d, b
.known:
    ld   a, [hl+]
    cp   e
    jr   z, .no
    dec  d
    jr   nz, .known
    ld   a, b
    cp   $04
    jr   z, .many
    ld   [hl], e
    inc  b
.no:
    pop  de
    dec  d
    jr   nz, .way
    jr   .cell
.many:
    pop  de
    and  a
    ret

; A bit of it in each frame
Think:
    ld   a, [V_PHASE]
    and  a
    jr   z, .begins
    dec  a
    jr   z, .links
    dec  a
    jp   z, .plans
    dec  a
    jp   z, .ways
    jp   .picks
.begins:
    ld   hl, FAR + $10
    call .clear
    call Here                   ; (from a doorway: from the square before it)
    ld   e, a
    ld   d, $00
    and  $0F
    jr   nz, .notLeft
    inc  e
.notLeft:
    cp   $09
    jr   c, .notRight
    dec  e
.notRight:
    ld   a, e
    cp   $10
    jr   nc, .notTop
    add  a, $10
.notTop:
    cp   $70
    jr   c, .notBottom
    sub  $10
.notBottom:
    ld   e, a
    call .far
    ld   [hl], $00
.queue:                         ; only e is in the queue, and on to the next phase
    xor  a
    ld   [V_QIN], a
    ld   [V_QOUT], a
    call .push
.next:
    ld   hl, V_PHASE
    inc  [hl]
    ret
.clear:
    ld   b, $5A
    ld   a, $FF
.fill:
    ld   [hl+], a
    dec  b
    jr   nz, .fill
    ret
.far:
    ld   a, e
    add  a, LOW(FAR)
    ld   l, a
    ld   h, HIGH(FAR)
    ret
.push:
    ld   a, [V_QIN]
    ld   l, a
    inc  a
    and  $1F
    ld   [V_QIN], a
    ld   a, l
    or   LOW(QUEUE)
    ld   l, a
    ld   h, HIGH(QUEUE)
    ld   [hl], e
    ret
.pop:                           ; -> z: it is empty. Else e
    ld   a, [V_QIN]
    ld   l, a
    ld   a, [V_QOUT]
    cp   l
    ret  z
    ld   l, a
    inc  a
    and  $1F
    ld   [V_QOUT], a
    ld   a, l
    or   LOW(QUEUE)
    ld   l, a
    ld   h, HIGH(QUEUE)
    ld   e, [hl]
    or   $01
    ret
; 1: how far everything is from Link
.links:
    ld   c, $07
.link:
    call .pop
    jr   z, .linked
    call .far
    ld   d, [hl]
    inc  d
    ld   b, $04
.step:
    push de
    ld   a, b
    dec  a
    call Next
    call Inside
    jr   nc, .stepped
    call Flags
    rra
    jr   nc, .stepped
    call .far
    ld   a, [hl]
    inc  a
    jr   nz, .stepped
    ld   [hl], d
    call .push
.stepped:
    pop  de
    dec  b
    jr   nz, .step
    dec  c
    jr   nz, .link
    ret
.linked:
    ld   a, [V_TCELL]
    ld   e, a
    call .far
    ld   a, [hl]
    cp   $05
    jr   nc, .calm
    ld   a, $01
    ld   [V_FEAR], a
    push de                     ; it stays on its way, as long as Link is not near that
    ld   a, e
    call LoadThief.way
    ld   a, [hl]
    bit  7, a
    jr   z, .plan
    and  $03
    call Next
    call .far
    ld   a, [hl]
    cp   $03
    jr   c, .plan
    pop  de
    jr   .again
.plan:
    pop  de
    jp   .next
.calm:
    ld   a, [V_TLEFT]           ; it goes on, if it is on its way
    and  a
    jr   nz, .again
    ld   a, e
    call LoadThief.way
    bit  7, [hl]
    jr   nz, .again
    xor  a
    ld   [V_FEAR], a
    ld   [V_STUCK], a
    ld   hl, V_REST
    ld   a, [hl]
    and  a
    jr   z, .strolls
    dec  [hl]
.again:
    xor  a
    ld   [V_PHASE], a
    ret
.strolls:
    call $280D                  ; GetRandomByte
    and  $0F
    add  a, $06
    ld   [V_REST], a
    jp   .next
; 2, 3: where it can get to before Link does
.plans:
    ld   hl, WAYS + $10
    call .clear
    ld   a, [V_TCELL]
    ld   e, a
    ld   [V_BESTAT], a
    call LoadThief.way
    xor  a
    ld   [hl], a
    ld   [V_BEST], a
    jp   .queue
.ways:
    ld   c, $04
.place:
    call .pop
    jp   z, .next
    push bc
    ld   c, $00                 ; (how many sides are closed)
    ld   a, e
    call LoadThief.way
    ld   d, [hl]
    inc  d
    ld   b, $04
.side:
    push de
    ld   a, b
    dec  a
    call Next
    call MayGo
    jr   c, .isOpen
    inc  c
    jr   .sided
.isOpen:
    ld   a, e
    call LoadThief.way
    ld   a, [hl]
    inc  a
    jr   nz, .sided
    push hl
    call .far
    ld   a, [hl]
    pop  hl
    cp   $02
    jr   c, .sided
    cp   $3C
    jr   c, .near
    ld   a, $3C
.near:
    push bc
    ld   b, a
    ld   a, [V_FEAR]
    and  a
    jr   z, .strolling
    ld   a, b                   ; (it is 3 squares on while he goes 2)
    srl  a
    add  a, b
    dec  a
    dec  a
    cp   d
    jr   .checked
.strolling:
    ld   a, b
    cp   $06
.checked:
    pop  bc
    jr   c, .sided
    ld   [hl], d
    call .push
.sided:
    pop  de
    dec  b
    jr   nz, .side
    call .rates
    pop  bc
    dec  c
    jr   nz, .place
    ret
.rates:                         ; how good is e?
    call $280D
    ld   b, a
    ld   a, [V_FEAR]
    and  a
    jr   z, .restful
    call .far
    ld   a, [hl]
    cp   $0F
    jr   c, .notFar
    ld   a, $0F
.notFar:
    add  a, a
    add  a, a
    ld   c, a
    ld   a, b
    and  $03
    add  a, c
    jr   .rated
.restful:                       ; (any place, rather one in a corner)
    ld   a, [V_TCELL]
    cp   e
    ret  z
    ld   a, c
    add  a, a
    add  a, a
    ld   c, a
    ld   a, b
    and  $07
    add  a, c
    inc  a
.rated:
    ld   hl, V_BEST
    cp   [hl]
    ret  c
    ld   [hl+], a
    ld   [hl], e
    ret
; 4: back from there to where it is
.picks:
    xor  a
    ld   [V_PHASE], a
    ld   a, [V_TCELL]
    ld   c, a
    ld   a, [V_BESTAT]
    ld   e, a
    cp   c
    jr   nz, .leads
    call LoadThief.way          ; it stays. Is it cornered?
    ld   [hl], $00
    call .far
    ld   a, [hl]
    cp   $03
    ld   a, $00
    jr   nc, .calmly
    inc  a
.calmly:
    ld   [V_STUCK], a
    ret
.leads:
    call LoadThief.way
    ld   d, [hl]
    ld   [hl], $00              ; (there it ends)
.back:
    dec  d
    ld   b, $04
.from:
    push de
    ld   a, b
    dec  a
    call Next
    call Inside
    jr   nc, .notFrom
    ld   a, e
    call LoadThief.way
    ld   a, [hl]
    cp   d
    jr   z, .from2
.notFrom:
    pop  de
    dec  b
    jr   nz, .from
    ret                         ; (can't be)
.from2:
    ld   a, b
    dec  a
    xor  $01
    or   $80
    ld   [hl], a
    pop  hl
    ld   a, e
    cp   c
    jr   nz, .back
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

; e: floor -> carry: from there he gets to a door, or to the next screen, if he pushes what can be pushed. Not if it is one square only. Or there are 12
; squares or more (an exit that leads nowhere is a wall in the game). Keeps e
WayOut:
    push de
    ld   hl, FAR + $10
    call Think.clear
    xor  a
    ld   [V_QIN], a
    ld   [V_QOUT], a
    call Think.far
    ld   [hl], $00
    call Think.push
    ld   d, $00                 ; how many squares he gets to
.cell:
    call Think.pop
    jr   z, .none
    ld   b, $04
.way:
    push de
    ld   a, b
    dec  a
    call Next
    call There
    jr   nc, .closed
    cp   $03
    jr   z, .closed
    sub  $21                    ; (walls)
    cp   $0C
    jr   c, .closed
    call Inside
    jr   nc, .out
    call Flags
    rra
    jr   c, .open
    ld   a, d
    and  a
    jr   z, .closed
    call There
    cp   PUSH_BLOCK
    jr   z, .open
    cp   ICE_BLOCK
    jr   nz, .closed
.open:
    call Think.far
    ld   a, [hl]
    inc  a
    jr   nz, .closed
    ld   [hl], a
    call Think.push
.closed:
    pop  de
    dec  b
    jr   nz, .way
    inc  d
    jr   .cell
.out:
    pop  de
    pop  de
    scf
    ret
.none:
    ld   a, d
    pop  de
    cp   $0C
    ccf
    ret

; ---- Who falls onto a block, or between blocks with no floor around, is on top of them: he walks over them until there is floor, and hops down
Top:
    ld   a, [V_CAME]
    and  a
    jr   z, .came
    call Here
    ld   e, a
    call Flags
    bit  2, a
    jr   nz, .lands
    ld   a, [V_CAME]            ; did he fall?
    cp   $02
    jr   nz, .not
    call WayOut                 ; floor: can he get away from there?
    jr   nc, .lands
.not:
    xor  a
    ld   [V_CAME], a
    ret
.lands:
    ld   a, e
    call .middle
    ldh  a, [$FFA2]
    and  a
    ret  nz
    xor  a
    ld   [V_CAME], a
    ld   [V_HOP], a
    inc  a
    ld   [V_TOP], a
.came:
    ld   a, [V_TOP]
    and  a
    ret  z
    ld   a, $01
    ldh  [$FFA1], a             ; hLinkInteractiveMotionBlocked
    ld   a, [V_HOP]
    and  a
    jp   nz, .hops
    ldh  a, [$FFCB]             ; hPressedButtonsMask: right, left, up, down
    and  $0F
    ret  z
    ld   b, a
    ld   c, $00
.way:
    srl  b
    jr   nc, .other
    push bc
    call .goes
    pop  bc
    ld   a, [V_HOP]
    and  a
    ret  nz
.other:
    inc  c
    ld   a, c
    cp   $04
    jr   nz, .way
.looks:                         ; he walks: two pictures for each way
    ldh  a, [$FF9E]
    ld   hl, .pictures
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
.pictures:
    db   $0A, $06, $04, $00
; c: which way he goes, by one pixel
.goes:
    ld   a, c
    ldh  [$FF9E], a             ; hLinkDirection
    ldh  a, [$FF98]
    ld   d, a
    ldh  a, [$FF99]
    ld   e, a
    ld   a, c
    and  a
    jr   nz, .notRight
    inc  d
.notRight:
    dec  a
    jr   nz, .notLeft
    dec  d
.notLeft:
    dec  a
    jr   nz, .notUp
    dec  e
.notUp:
    dec  a
    jr   nz, .notDown
    inc  e
.notDown:
    push de
    call CellOf
    call Here
    cp   e
    jr   z, .same
    call Flags
    bit  2, a
    jr   nz, .same
    rra
    jr   nc, .no
    push bc
    push de
    call WayOut
    pop  de
    pop  bc
    jr   nc, .same              ; (he walks over that, too)
    pop  hl
    ld   a, e
    ld   [V_HOPTO], a
    ld   a, $01
    ld   [V_HOP], a
    ret
.no:
    pop  de
    ret
.same:                          ; he gets as near to a wall as on the floor
    pop  de
    push de
    ld   hl, .nearest
    ld   a, c
    add  a, a
    add  a, l
    ld   l, a
    jr   nc, .here
    inc  h
.here:
    ld   a, [hl+]
    add  a, d
    ld   d, a
    ld   a, [hl]
    add  a, e
    ld   e, a
    call CellOf
    call Flags
    pop  de
    and  $05
    ret  z
.at:
    ld   a, d
    ldh  [$FF98], a
    ldh  [$FF9F], a             ; hLinkFinalPositionX, Y
    ld   a, e
    ldh  [$FF99], a
    ldh  [$FFA0], a
    ret
.nearest:
    db   $03, $00, $FC, $00, $00, $FE, $00, $07
.middle:                        ; a: a cell
    call Place
    ld   d, b
    ld   e, c
    jr   .at
.hops:                          ; to the middle of that cell
    ld   hl, V_HOP
    inc  [hl]
    ld   a, [hl]
    cp   $04
    jr   c, .up
    ld   a, $04
.up:
    ldh  [$FFA2], a
    ld   a, [V_HOPTO]
    call Place
    ld   d, $00
    ld   hl, $FF98
    ld   a, b
    call .nears
    inc  hl
    ld   a, c
    call .nears
    ldh  a, [$FF98]
    ldh  [$FF9F], a
    ldh  a, [$FF99]
    ldh  [$FFA0], a
    ld   a, d
    cp   $02
    ret  nz
    xor  a
    ldh  [$FFA2], a
    ld   [V_TOP], a
    ld   [V_HOP], a
    ret
; hl: where Link is, a: where he should be: one nearer. d: + 1 if he is there
.nears:
    cp   [hl]
    jr   z, .there
    jr   c, .less
    inc  [hl]
    ret
.less:
    dec  [hl]
    ret
.there:
    inc  d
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
    return {"hole": d.HOLE, "trail": d.TRAIL, "fire": d.FIRE, "keg": d.KEG, "thief": d.THIEF, "picture": d.PICTURE[0], "red": d.COLORED[0], "blue": d.COLORED[2], "field": d.FIELD, "field_pit": d.FIELD_PIT, "numbers": d.NUMBERS[0], "arrows": d.ARROWS[0], "symbols": d.SYMBOLS[0], "symbols_lit": d.SYMBOLS_LIT[0], "plates": d.PLATES[0], "cards": d.CARDS[0]}
