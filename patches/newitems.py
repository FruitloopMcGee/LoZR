"""Items that the game does not have, each with a setting: the Raft, the Cane of Somaria, the Ice Rod (locations/items.py NEW_ITEMS).

Raft: outside, on deep water, Link rides on it by himself, much faster than he swims. The game thinks that he swims (its motion state 1); a stub
there steers instead (Raft). He can't dive with it: with the Flippers, too, B leaves it behind until he is on land, A brings it back.

Their pictures are in patches/pieceart.py. Giving, drawing and naming them: bank3e.asm/chest.asm, itemnames.asm."""
from assembler import ASM, Assembler
from locations.items import ICE_ROD, SEA_RAFT, SOMARIA
from patches import banks, pieceart

BANK = banks.NEW_ITEMS
RAFT_BIT, TOADSTOOL_BIT = 5, 6                  # in $DB6D (wCollectedTunics, patches/swords.py): he has the raft, and a toadstool that had no place
WITCH = 0x7F70                                  # bank 5: 144 free bytes
STATE, PLATFORM, HIT = 0xC5FC, 0xC5FD, 0xC5FE     # 4 free bytes of WRAM
ENTITY = 0x8D                                   # the game does not use it
PHYSICS = 0x7E00                                # in our bank: how solid each object is (outside, inside)
SOLID_IN, SOLID_OUT = 0xA6, 0x05                # objects that nobody gets through, inside and outside
TIME, SHAKES = 0x78, 0x18                       # so long an enemy is ice: 8 seconds (every fourth frame). It shakes when so much is left
ICONS = 0x7F84                                  # bank 20: free up to patches/mapbar.py COMPASS_STUB
ICON_COLORS = {"somaria": 2, "icerod": 1}         # palettes of the inventory
HAS_STUB, HAS_END = 0x7E26, 0x7E40              # bank 2: free, between patches/eggpath.py's stub and patches/ownrooms.py's
SWIM_STUB, SWIM_END = 0x7CC4, 0x7CEC            # bank 2: free, between patches/wallets.py's and patches/music.py's
WATER = 0x692B, 0x7713                          # bank 2: does he have the Flippers? (jumping in, walking in)
SWIM = 0x4F6D                                   # bank 2: in LinkMotionSwimmingHandler, what B does

CODE_ASM = """
BANK_SELF   := $%(bank)02X
N_RIDE      := $%(state)04X     ; 1: he is on the raft, 2: he left it to dive
N_PLATFORM  := N_RIDE + 1       ; the cell of the cane's platform + 1, 0: there is none (patches/roompieces.py)
N_HIT       := N_RIDE + 2       ; a shot of its block hit this cell (+ 1), 0: none (patches/roompieces.py, patches/roomrules.py)
N_ICE       := N_RIDE + 3       ; not 0: Link swings the Ice Rod
OBJECTS     := $D711            ; wRoomObjects: rows are 16 apart
R_ON        := $%(rules)04X     ; patches/roomrules.py: $5A: a room that somebody drew, with something of ours
R_FIXED     := R_ON + $20
C_ON        := $%(cart)04X      ; patches/roompieces.py
OURS        := $%(ours)02X      ; the entity: its state says what it is
A_BLOCK     := $00              ; the cane's block
A_PLATFORM  := $01              ; ... its platform
A_ICE_SHOT  := $02
A_FROZEN    := $03              ; the ice around an enemy
A_SHOT      := $04              ; what the block bursts into
A_RAFT      := $05
CELL        := $C2B0            ; (tables of the game for its entities) the cell where it stands (y, x: a digit each) + 1, 0: nowhere. A shot: what it hit
UNDER       := $C2C0            ; what is under it
ENEMY       := $C2D0            ; who is in the ice
WAY         := $C380            ; as hLinkDirection: right, left, up, down
LEFT        := $C440            ; how far it still slides
PUSHED      := $C390            ; how long he pushes
OPEN        := $C360            ; not 0: the ice is not solid for a moment (Through)
PHYSICS     := $%(physics)04X   ; each object, outside and inside: 0: floor
SHOT_TILE   := $36
SPEED       := $03

    jp   Frame                  ; +0
    jp   Raft                   ; +3
    jp   Use                    ; +6
    jp   Entity                 ; +9
    jp   Flame                  ; +12

; d: an item -> Link has it (03:6472, which the game's trampoline 00:3E6B calls). If all 16 places are taken, the toadstool goes out of its
; one: he only has it for the witch
Give:
    ld   hl, $DB00              ; wInventoryItems
    ld   e, $10
.has:
    ld   a, [hl+]
    cp   d
    ret  z
    dec  e
    jr   nz, .has
    ld   hl, $DB00
    ld   e, $10
.empty:
    ld   a, [hl]
    and  a
    jr   z, .here
    inc  hl
    dec  e
    jr   nz, .empty
    ld   a, d
    cp   $0E
    jr   z, .away
    ld   hl, $DB00
    ld   e, $10
.toadstool:
    ld   a, [hl]
    cp   $0E
    jr   z, .place
    inc  hl
    dec  e
    jr   nz, .toadstool
    ret
.here:
    ld   [hl], d
    ret
.place:
    ld   [hl], d
.away:
    ld   hl, $DB6D
    set  %(toadstool)d, [hl]
    ret

; ---- In each frame of the world, once all is drawn (patches/bank3e.asm/multiworld.asm)
Frame:
#IF FREE_CAMERA
    ; (what is still there of ours in another room goes)
    ld   bc, $000F
    ldh  a, [$FFF6]             ; hMapRoom
    ld   d, a
.other:
    ld   hl, $C3A0              ; wEntitiesTypeTable, wEntitiesRoomTable
    add  hl, bc
    ld   a, [hl]
    cp   OURS
    jr   nz, .mine
    ld   hl, $C3E0
    add  hl, bc
    ld   a, [hl]
    cp   d
    jr   z, .mine
    ld   hl, $C280
    add  hl, bc
    ld   [hl], b
.mine:
    dec  c
    bit  7, c
    jr   z, .other
#ENDIF
#IF ICE_ROD
    call Rod
#ENDIF
#IF SOMARIA
    ; is the platform still there?
    ld   hl, $C3A0              ; wEntitiesTypeTable
    ld   bc, $0010
.one:
    ld   a, [hl]
    cp   OURS
    jr   nz, .no
    push hl
    ld   a, l
    sub  $A0
    ld   l, a
    ld   h, $C2
    push hl
    ld   de, $0080
    add  hl, de
    ld   a, [hl]                ; wEntitiesStatusTable
    pop  hl
    and  a
    jr   z, .gone
    ld   de, $0090
    add  hl, de
    ld   a, [hl]                ; wEntitiesStateTable
    cp   A_PLATFORM
    jr   nz, .gone
    pop  hl
    jr   .there
.gone:
    pop  hl
.no:
    inc  hl
    dec  c
    jr   nz, .one
    xor  a
    ld   [N_PLATFORM], a
.there:
#ENDIF
#IF RAFT_ITEM
    ld   a, [$C11C]             ; wLinkMotionState
    dec  a
    jr   z, .water
    xor  a
    ld   [N_RIDE], a
    ret
.water:
    ld   a, [N_RIDE]
    dec  a
    ret  nz
    ; the raft under him is an entity
    ld   d, A_RAFT
    call Find
    ret  c
    ld   a, [$DBAF]             ; wCurrentBank
    push af
    ld   a, BANK_SELF
    ld   [$DBAF], a
    ld   a, OURS
    ld   bc, $0000
    call $3B86                  ; SpawnNewEntity_trampoline
    jr   c, .full
    ld   c, e
    ld   hl, $C290
    add  hl, bc
    ld   [hl], A_RAFT
    call Looks
    ld   hl, $C340              ; four sprites
    add  hl, bc
    ld   [hl], $C4
.full:
    pop  af
    ld   [$DBAF], a
    ret
#ELSE
    ret
#ENDIF

; -> z: this core takes pictures from the ROM (LoZR's)
Pictures:
    ldh  a, [$FF7E]
    cp   $5A
    ret  nz
    ldh  a, [$FF7A]
    cp   $01
    ret

#IF ICE_ROD
; The rod in his hand is blue
Rod:
    ld   a, [N_ICE]
    and  a
    ret  z
    ld   a, [$C19B]             ; wLinkAttackStepAnimationCountdown
    bit  7, a
    jr   nz, .swings
    xor  a
    ld   [N_ICE], a
    ret
.swings:
    ld   hl, $C013
    call .blue
    ld   hl, $C017
.blue:
    ld   a, [hl]
    and  $F8
    or   $03
    ld   [hl], a
    ret

; What flies out of it is a flame, for the game (its handler comes here first). c: which entity
Flame:
    ld   hl, $C2B0              ; (this one is not used by it)
    add  hl, bc
    ld   a, [hl]
    and  a
    jr   nz, .game
    inc  [hl]
    ld   a, [N_ICE]
    and  a
    jr   z, .game
    ld   [hl], b
    ld   hl, $C3A0
    add  hl, bc
    ld   [hl], OURS
    ld   hl, $C290
    add  hl, bc
    ld   [hl], A_ICE_SHOT
    jp   Looks
.game:
    ld   hl, $69B2              ; MagicRodFireballEntityHandler
    push hl
    ld   a, $03
    jp   $080C                  ; SwitchBank
#ELSE
Flame:
    ret
#ENDIF

; ---- Link uses the cane, the Ice Rod or the hammer (that one is the game map's with another overworld). c: which one
Use:
    ld   a, [$DBAF]             ; wCurrentBank: the game's own routines come back to it
    push af
    ld   a, BANK_SELF
    ld   [$DBAF], a
    call .use
    pop  af
    ld   [$DBAF], a
    ret
.use:
    ld   b, $00
    ld   a, c
    cp   $10
    jr   z, .hammer
    ld   a, [$C137]             ; wSwordAnimationState, wLinkAttackStepAnimationCountdown
    ld   hl, $C19B
    or   [hl]
    ret  nz
    ld   a, c
    cp   $12
    jr   nz, .cane
    ld   a, [$C14D]             ; wActiveProjectileCount
    cp   $02
    ret  nc
    ld   a, $8E                 ; (as the Magic Rod, 00:12E8)
    ld   [hl], a
    ld   [N_ICE], a
    ret
.hammer:
    ld   a, $B7
    call $3B86                  ; SpawnNewEntity_trampoline
    ld   hl, $C290
    add  hl, de
    inc  [hl]
    ret
.cane:
#IF SOMARIA
    ldh  a, [$FFA2]             ; not in the air or in the water
    ld   hl, $C146
    or   [hl]
    ld   hl, $C11C
    or   [hl]
    ret  nz
#IF ROOM_PIECES
    call $27D0                  ; EnableSRAM
    ld   a, [N_PLATFORM]        ; (nor while he rides)
    and  a
    jr   z, .stands
    ld   a, [C_ON]
    and  a
    ret  nz
.stands:
#ENDIF
    ld   a, $0C
    ld   [$C19B], a
    ld   d, A_BLOCK
    call Find
    jp   c, Burst
    ld   d, A_PLATFORM
    call Find
    ld   d, $00                 ; d: where the platform was
    jr   nc, .none
    ld   hl, CELL
    add  hl, bc
    ld   d, [hl]
    push de
    call Vanish
    pop  de
    xor  a
    ld   [N_PLATFORM], a
.none:
    call Here
    ld   e, a
#IF ROOM_PIECES
    ld   a, [R_ON]
    cp   $5A
    jr   nz, .block
    push de
    call Ahead                  ; a station of the rails, before him or under him?
    call Station
    jr   c, .platform
    pop  de
    push de
    call Station
    jr   c, .platform
    pop  de
.block:
#ENDIF
    call Leaves                 ; (it would be gone at once)
    jr   c, .cannot
    call Ahead
    call MayStand
    jr   nc, .cannot
    ld   d, A_BLOCK
    call Make
    ret  c
    call Enter
.appears:
    ld   a, $0D                 ; NOISE_SFX_MAGIC_ROD
    ldh  [$FFF4], a
    jp   Puff
.cannot:
    ld   a, $07                 ; JINGLE_SWORD_POKING
    ldh  [$FFF2], a
    ret
#IF ROOM_PIECES
.platform:
    pop  hl                     ; (h: the old one's)
    ld   a, e
    inc  a
    cp   h
    ret  z
    ld   d, A_PLATFORM
    call Make
    ret  c
    ld   hl, CELL
    add  hl, bc
    ld   a, [hl]
    ld   [N_PLATFORM], a
    jr   .appears

; e: a cell -> carry: carts stop there, and none is there
Station:
    ld   a, e
    cp   $80
    ret  nc
    call Object
    ld   a, [hl]
    sub  $%(station)02X
    sub  $01
    ret
#ENDIF

; e: a cell, d: what it is to be -> c: the entity, nc: it is there, in the middle of that cell
Make:
    push de
    ld   a, OURS
    ld   bc, $0000
    call $3B86                  ; SpawnNewEntity_trampoline
    ld   c, e
    pop  de
    ret  c
    ld   hl, $C290
    add  hl, bc
    ld   [hl], d
    ld   hl, CELL
    add  hl, bc
    ld   [hl], e
    inc  [hl]
    call Middle
    call Looks
    and  a
    ret

; It bursts: a shot each way
Burst:
    push bc
    call Vanish
    pop  bc
    ld   a, $13                 ; NOISE_SFX_ENEMY_DESTROYED
    ldh  [$FFF4], a
    ld   d, $03
.next:
    push de
    push bc
    ld   a, OURS
    call $3B86
    ld   a, e
    pop  bc
    pop  de
    ret  c
    push bc
    ld   e, a                   ; e: the new one, d: its way
    ld   hl, $C200              ; wEntitiesPosXTable, Y
    call .same
    ld   hl, $C210
    call .same
    ld   c, e
    ld   hl, $C290
    add  hl, bc
    ld   [hl], A_SHOT
    ld   hl, WAY
    add  hl, bc
    ld   [hl], d
    ld   hl, CELL
    add  hl, bc
    ld   [hl], b
    ld   hl, UNDER
    add  hl, bc
    ld   [hl], b
    push de
    call Looks
    pop  de
    pop  bc
    dec  d
    bit  7, d
    jr   z, .next
    ret
.same:
    push hl
    add  hl, bc
    ld   a, [hl]
    pop  hl
    push de
    ld   d, b
    add  hl, de
    pop  de
    ld   [hl], a
    ret

#ELSE
    ret
#ENDIF

; d: a state -> carry: c: an entity of ours that has it. Keeps d
Find:
    ld   bc, $000F
.next:
    ld   hl, $C280
    add  hl, bc
    ld   a, [hl]
    and  a
    jr   z, .no
    ld   hl, $C3A0
    add  hl, bc
    ld   a, [hl]
    cp   OURS
    jr   nz, .no
    ld   hl, $C290
    add  hl, bc
    ld   a, [hl]
    cp   d
    scf
    ret  z
.no:
    dec  c
    bit  7, c
    jr   z, .next
    ld   c, b
    and  a
    ret

; c: ours -> two sprites, nobody touches it, it is no enemy
Looks:
    ld   hl, $C340              ; wEntitiesPhysicsFlagsTable
    add  hl, bc
    ld   [hl], $C2
    ld   hl, $C430              ; wEntitiesOptions1Table
    add  hl, bc
    ld   [hl], $02
    ld   hl, LEFT
    add  hl, bc
    ld   [hl], b
    ld   hl, PUSHED
    add  hl, bc
    ld   [hl], b
    ld   hl, OPEN
    add  hl, bc
    ld   [hl], b
    ret

; c: an entity, e: a cell -> it is in the middle of it. Keeps de
Middle:
    ld   a, e
    swap a
    and  $F0
    add  a, $08
    ld   hl, $C200
    add  hl, bc
    ld   [hl], a
    ld   a, e
    and  $F0
    add  a, $10
    ld   hl, $C210
    add  hl, bc
    ld   [hl], a
    ret

; c: an entity: a cloud where it is. Keeps bc
Puff:
    ld   hl, $C200
    add  hl, bc
    ld   a, [hl]
    ldh  [$FFD7], a
    ld   hl, $C210
    add  hl, bc
    ld   a, [hl]
    ldh  [$FFD8], a
    push bc
    ld   a, $02                 ; TRANSCIENT_VFX_POOF
    call $0CC7                  ; AddTranscientVfx
    pop  bc
    ret

; -> a: the cell Link stands on. Keeps all but b, which is 0
Here:
    ldh  a, [$FF98]             ; hLinkPositionX, Y
    swap a
    and  $0F
    ld   b, a
    ldh  a, [$FF99]
    sub  $08
    and  $F0
    or   b
    ld   b, $00
    ret

; -> e: the one before him
Ahead:
    call Here
    ld   e, a
    ldh  a, [$FF9E]             ; hLinkDirection
; e: a cell, a: which way -> e: the next one, may be none. Keeps bc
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
Steps:
    db   $01, $FF, $F0, $10

; e: a cell -> hl: what is there. Keeps all else but a
Object:
    ld   a, e
    add  a, LOW(OBJECTS)
    ld   l, a
    ld   h, HIGH(OBJECTS)
    ret

; e: may be a cell -> carry: a block can stand there. Keeps bc, de. (In a room that somebody drew: roomdraw.py FREE)
MayStand:
    ld   a, e
    cp   $80
    ret  nc
    and  $0F
    cp   $0A
    ret  nc
    call Object
    ld   a, [hl]
#IF OWN_RULES
    ld   h, a
    ld   a, [R_ON]
    cp   $5A
    ld   a, h
    jr   nz, .game
    ld   hl, .free
    push bc
    ld   b, a
.other:
    ld   a, [hl+]
    and  a
    jr   z, .none
    cp   b
    jr   nz, .other
    scf
.none:
    pop  bc
    ret
.free:
    db   %(free)s, 0
.game:
#ENDIF
    ld   l, a
    ld   h, HIGH(PHYSICS)
    ld   a, [$DBA5]             ; wIsIndoor
    and  a
    jr   z, .outside
    inc  h
.outside:
    ld   a, [hl]
    sub  $01                    ; (carry: 0)
    ret

; e: a cell -> z: its bit in R_FIXED is changed as c is: 0 off, else on: patches/roomrules.py makes a block that the game can push of others
#IF OWN_RULES
Fixed:
    ld   a, [R_ON]
    cp   $5A
    ret  nz
    push bc
    push de
    ld   a, e
    and  $0F
    ld   b, a
    ld   a, e
    swap a
    and  $07
    add  a, a
    add  a, LOW(R_FIXED)
    ld   l, a
    ld   h, HIGH(R_FIXED)
    ld   a, b
    cp   $08
    jr   c, .low
    inc  l
    sub  $08
.low:
    ld   b, a
    ld   a, $01
    inc  b
.shift:
    dec  b
    jr   z, .bit
    add  a, a
    jr   .shift
.bit:
    ld   b, a
    ld   a, c
    and  a
    jr   z, .off
    ld   a, [hl]
    or   b
    jr   .set
.off:
    ld   a, b
    cpl
    and  [hl]
.set:
    ld   [hl], a
    pop  de
    pop  bc
    ret
#ENDIF

; -> a: the object that is there then: a solid one
Solid:
    ld   a, [$DBA5]
    and  a
    ld   a, $%(solid_out)02X
    ret  z
    ld   a, $%(solid_in)02X
    ret

; c: an entity, e: a cell -> it stands there. Keeps bc, de
Enter:
    ld   hl, CELL
    add  hl, bc
    ld   [hl], e
    inc  [hl]
    call Object
    ld   d, [hl]
    call Solid
    ld   [hl], a
    ld   hl, UNDER
    add  hl, bc
    ld   [hl], d
#IF OWN_RULES
    push bc
    ld   c, $01
    call Fixed
    pop  bc
#ENDIF
    ret

; c: an entity -> what was under it is there again (or what a rule put there). Keeps bc, de
Leave:
    ld   hl, CELL
    add  hl, bc
    ld   a, [hl]
    and  a
    ret  z
    push de
    ld   [hl], b
    dec  a
    ld   e, a
    ld   hl, OPEN
    add  hl, bc
    ld   a, [hl]
    ld   [hl], b
    and  a
    jr   nz, .open
    ld   hl, UNDER
    add  hl, bc
    ld   d, [hl]
    call Solid
    push af
    call Object
    pop  af
    cp   [hl]
    jr   nz, .changed
    ld   [hl], d
.changed:
#IF OWN_RULES
    push bc
    ld   c, $00
    call Fixed
    pop  bc
#ENDIF
.open:
    pop  de
    ret

; ---- An entity of ours. c: which one
Entity:
#IF OWN_RULES
    call $27D0                  ; EnableSRAM
#ENDIF
    xor  a
    ldh  [$FFF1], a             ; hActiveEntitySpriteVariant, hActiveEntityFlipAttribute
    ldh  [$FFED], a
    ldh  a, [$FFF0]             ; hActiveEntityState
#IF RAFT_ITEM
    cp   A_RAFT
    jp   z, Under
#ENDIF
#IF SOMARIA
    and  a
    jp   z, Block
    cp   A_PLATFORM
    jp   z, Platform
    cp   A_SHOT
    jp   z, Shot
#ENDIF
#IF ICE_ROD
    cp   A_FROZEN
    jp   z, Frozen
    cp   A_ICE_SHOT
    jp   z, Shot
#ENDIF
    jp   $3F8D                  ; UnloadEntity

; -> nz: everything stands still now
Rests:
    ld   a, [$DB95]             ; wGameplayType: the world
    sub  $0B
    ret  nz
    ld   a, [$C124]             ; wRoomTransitionState
    ld   hl, $C19F              ; wDialogState
    or   [hl]
    ret

; -> carry: Link is about to leave the room
Leaves:
    ldh  a, [$FF98]
    sub  $05
    cp   $96
    ccf
    ret  c
    ldh  a, [$FF99]
    sub  $0C
    cp   $79
    ccf
    ret

; It is gone, what was under it is there again
Vanish:
    call Leave
    call Puff
    jp   $3F8D                  ; UnloadEntity

#IF SOMARIA
Block:
    ld   de, .picture
    call Pictures
    jr   z, .draw
    ld   de, .elsewhere
.draw:
    call $3BC0                  ; RenderActiveEntitySpritesPair
    call Rests
    ret  nz
    call Leaves
    jp   c, Vanish
    jp   Stands
.picture:
    db   $%(block)02X, $0A, $%(block)02X, $2A
.elsewhere:
    db   $%(elsewhere)02X, $02, $%(elsewhere)02X, $22

Platform:
#IF ROOM_PIECES
    ld   a, [N_PLATFORM]
    and  a
    jp   z, $3F8D
    ld   hl, CELL
    add  hl, bc
    ld   [hl], a
    dec  a
    ld   e, a
    call Middle
    ld   a, [C_ON]
    and  a
    jr   z, .rests
    ldh  a, [$FF98]             ; with him
    ld   hl, $C200
    add  hl, bc
    ld   [hl], a
    ldh  a, [$FF99]
    ld   hl, $C210
    add  hl, bc
    ld   [hl], a
.rests:
    call $3D8A                  ; CopyEntityPositionToActivePosition
    ld   de, .picture
    call Pictures
    jr   z, .draw
    ld   de, Block.elsewhere
.draw:
    call $3BC0
    call Rests
    ret  nz
    call Leaves
    ret  nc
#ENDIF
    jp   $3F8D
.picture:
    db   $%(platform)02X, $0A, $%(platform)02X, $2A
#ENDIF

; What stands in the way: does he push it? Does it slide?
Stands:
    ld   hl, CELL
    add  hl, bc
    ld   a, [hl]
    and  a
    ret  z
    dec  a
    ld   e, a
    ; (a rule put something else there)
    call Solid
    ld   d, a
    call Object
    ld   a, [hl]
    cp   d
    jp   nz, Vanish
    ld   hl, LEFT
    add  hl, bc
    ld   a, [hl]
    and  a
    jr   z, .still
    dec  [hl]
    ld   hl, WAY
    add  hl, bc
    ld   a, [hl]
    ld   d, $01
    jp   Move
.still:
    ldh  a, [$FFA2]
    ld   hl, $C11C
    or   [hl]
    jr   nz, .no
    ld   a, [$C133]             ; wCollisionType
    and  a
    jr   z, .no
    ldh  a, [$FF9E]
    ld   hl, .bits
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ldh  a, [$FFCB]             ; hPressedButtonsMask: only this way
    and  $0F
    cp   [hl]
    jr   nz, .no
    ld   d, e
    call Ahead
    ld   a, e
    cp   d
    jr   nz, .no
    ld   hl, PUSHED
    add  hl, bc
    inc  [hl]
    ld   a, [hl]
    cp   $0C
    ret  c
    ld   [hl], b
    ldh  a, [$FF9E]
    call Next
    call MayStand
    ret  nc
    call Leave
    call Enter
    ld   hl, LEFT
    add  hl, bc
    ld   [hl], $10
    ldh  a, [$FF9E]
    ld   hl, WAY
    add  hl, bc
    ld   [hl], a
    ld   a, $11                 ; NOISE_SFX_BLOCK_RUMBLE
    ldh  [$FFF4], a
    ret
.no:
    ld   hl, PUSHED
    add  hl, bc
    ld   [hl], b
    ret
.bits:
    db   1, 2, 4, 8

; c: an entity, a: which way, d: how far. Keeps bc
Move:
    ld   hl, $C210
    bit  1, a
    jr   nz, .y
    ld   hl, $C200
.y:
    add  hl, bc
    ; right 0, left 1, up 2, down 3
    cp   $01
    jr   z, .less
    cp   $02
    jr   z, .less
    ld   a, [hl]
    add  a, d
    ld   [hl], a
    ret
.less:
    ld   a, [hl]
    sub  d
    ld   [hl], a
    ret

; ---- What flies: a shot of the block, or the Ice Rod's
Shot:
    ld   hl, $C14D              ; wActiveProjectileCount
    inc  [hl]
    ld   hl, $C2E0              ; wEntitiesTransitionCountdownTable: it hit something
    add  hl, bc
    ld   a, [hl]
    and  a
    jr   z, .flies
#IF SOMARIA
    ld   e, a
    ld   hl, CELL               ; (one that the rules look at: they take one at a time)
    add  hl, bc
    ld   d, [hl]
    ld   a, [N_HIT]
    and  a
    jr   nz, .wait
    ld   a, d
    ld   [N_HIT], a
    ld   [hl], b
    ld   hl, UNDER              ; (its own one)
    add  hl, bc
    ld   [hl], d
.wait:
    ld   a, e
#ENDIF
    dec  a
    ret  nz
#IF SOMARIA
    ld   hl, UNDER              ; nobody wanted it
    add  hl, bc
    ld   a, [N_HIT]
    cp   [hl]
    jr   nz, .over
    ld   [hl], b
    ld   a, b
    ld   [N_HIT], a
.over:
#ENDIF
    jp   $3F8D
.flies:
    ld   de, .red
    ldh  a, [$FFF0]
    cp   A_SHOT
    jr   z, .mine
    ld   de, .blue
.mine:
    ldh  a, [$FFE7]             ; hFrameCounter
    and  $04
    jr   z, .draw
    ld   a, $01
    ldh  [$FFF1], a
.draw:
    call $3BC0
    call Rests
    ret  nz
    ld   hl, WAY
    add  hl, bc
    ld   a, [hl]
    ld   d, SPEED
    call Move
    ld   hl, $C200              ; out of the room?
    add  hl, bc
    ld   a, [hl]
    cp   $A0
    jp   nc, $3F8D
    ld   hl, $C210
    add  hl, bc
    ld   a, [hl]
    sub  $04
    cp   $88
    jp   nc, $3F8D
    call $3D8A                  ; CopyEntityPositionToActivePosition
#IF ICE_ROD
    ldh  a, [$FFF0]
    cp   A_ICE_SHOT
    jr   nz, .hurts
    call Freeze
    jr   c, .ends
    jr   .goesOn
.hurts:
#ENDIF
    ld   a, $01                 ; wAttackDamageType: as the second sword
    ld   [$C19E], a
    call $3B7B
.goesOn:
    call $3B2E                  ; ApplySwordIntersectionWithObjects
    ld   hl, $C2A0              ; wEntitiesCollisionsTable
    add  hl, bc
    ld   a, [hl]
    and  a
    ret  z
.ends:
    call Puff
    ld   hl, CELL
    add  hl, bc
    ld   [hl], b
    ld   d, $02
#IF ROOM_SWITCHES
    ldh  a, [$FFF0]
    cp   A_SHOT
    jr   nz, .nothing
    ld   a, [R_ON]
    cp   $5A
    jr   nz, .nothing
    ldh  a, [$FFAF]             ; hObjectUnderEntity
    ld   d, a
    ld   hl, .switches
.which:
    ld   a, [hl+]
    and  a
    ld   e, a
    ld   a, d
    ld   d, $02
    jr   z, .nothing
    ld   d, a
    cp   e
    jr   nz, .which
    ldh  a, [$FFE9]             ; hIndexOfObjectBelowLink: its cell
    inc  a
    ld   hl, CELL
    add  hl, bc
    ld   [hl], a
    ld   d, $20
.nothing:
#ENDIF
    ld   hl, $C2E0
    add  hl, bc
    ld   [hl], d
    ret
.switches:                      ; roomdraw.py SWITCH, BALL, TURN_SLASH, TURN_BACK
    db   %(switches)s, 0
.red:
    db   SHOT_TILE, $02, SHOT_TILE, $22, SHOT_TILE, $01, SHOT_TILE, $21
.blue:
    db   SHOT_TILE, $03, SHOT_TILE, $23, SHOT_TILE, $00, SHOT_TILE, $20

#IF ICE_ROD
; An enemy near the shot c is ice now -> carry
Freeze:
    ld   de, $000F
.next:
    ld   hl, $C280
    add  hl, de
    ld   a, [hl]
    cp   $05                    ; ENTITY_STATUS_ACTIVE
    jr   nz, .no
    ld   hl, $C3A0              ; (a Like Like is harmless, for the game)
    add  hl, de
    ld   a, [hl]
    cp   $23
    jr   z, .harms
    ld   hl, $C340              ; wEntitiesPhysicsFlagsTable: harmless, or it flies through all
    add  hl, de
    ld   a, [hl]
    and  $C0
    jr   nz, .no
.harms:
    ld   hl, $C430              ; wEntitiesOptions1Table: a boss, a miniboss, or not one of "all enemies" (sparks, traps)
    add  hl, de
    ld   a, [hl]
    and  $86
    jr   nz, .no
    ld   hl, $C200
    add  hl, de
    ldh  a, [$FFEE]             ; hActiveEntityPosX, hActiveEntityVisualPosY
    sub  [hl]
    add  a, $0C
    cp   $18
    jr   nc, .no
    ld   hl, $C210
    add  hl, de
    ld   a, [hl]
    ld   hl, $C310              ; wEntitiesPosZTable
    add  hl, de
    sub  [hl]
    ld   hl, $FFEC
    sub  [hl]
    add  a, $0C
    cp   $18
    jr   c, .hit
.no:
    dec  e
    bit  7, e
    jr   z, .next
    and  a
    ret
.hit:
    push bc
    push de
    ld   a, OURS
    call $3B86
    ld   c, e
    pop  de                     ; c: the ice, e: the enemy
    jr   c, .full
    ld   hl, $C280
    add  hl, de
    ld   [hl], $06              ; ENTITY_STATUS_STUNNED
    ld   hl, $C310              ; on the ground
    add  hl, de
    ld   [hl], b
    ld   hl, $C320
    add  hl, de
    ld   [hl], b
    ld   hl, $C290
    add  hl, bc
    ld   [hl], A_FROZEN
    ld   hl, CELL
    add  hl, bc
    ld   [hl], b
    ld   hl, ENEMY
    add  hl, bc
    ld   [hl], e
    ld   hl, $C450              ; wEntitiesSlowTransitionCountdownTable: every fourth frame
    add  hl, bc
    ld   [hl], TIME
    push de
    call Looks
    pop  de
    ld   hl, $C200
    add  hl, de
    ld   a, [hl]
    ld   hl, $C200
    add  hl, bc
    ld   [hl], a
    swap a
    and  $0F
    ld   l, a
    push hl
    ld   hl, $C210
    add  hl, de
    ld   a, [hl]
    ld   hl, $C210
    add  hl, bc
    ld   [hl], a
    pop  hl
    sub  $08
    and  $F0
    or   l
    ld   e, a                   ; the cell it is on: is there space for a block?
    call Leaves
    jr   c, .stays
    call Here
    cp   e
    jr   z, .stays
    call MayStand
    jr   nc, .stays
    call Enter
    call Middle
.stays:
    ld   a, $03                 ; JINGLE_ENEMY_HIT
    ldh  [$FFF2], a
.full:
    pop  bc
    scf
    ret

Frozen:
    call Shakes
    ldh  a, [$FFEE]             ; hActiveEntityPosX
    add  a, e
    ldh  [$FFEE], a
    ld   de, .picture
    call Pictures
    jr   z, .draw
    ld   de, .elsewhere
.draw:
    call $3BC0
    ld   hl, ENEMY
    add  hl, bc
    ld   e, [hl]
    ld   d, b
    ld   hl, $C280              ; beaten, or lifted
    add  hl, de
    ld   a, [hl]
    cp   $06
    jp   nz, .gone
    ld   hl, $C300              ; wEntitiesPrivateCountdown2Table: how long it is stunned
    add  hl, de
    ld   [hl], $20
    call Rests
    ret  nz
    ld   hl, $C450
    add  hl, bc
    ld   a, [hl]
    and  a
    jr   z, .gone
    call Leaves
    jr   c, .gone
    push de
    call Through
    call nc, Stands
    pop  de
    ld   hl, $C280              ; (a rule put something there: it is gone already)
    add  hl, bc
    ld   a, [hl]
    and  a
    ret  z
    ld   hl, $C210              ; the enemy is in it
    add  hl, bc
    ld   a, [hl]
    ld   hl, $C210
    add  hl, de
    ld   [hl], a
    push de
    call Shakes
    ld   a, e
    pop  de
    ld   hl, $C200
    add  hl, bc
    add  a, [hl]
    ld   hl, $C200
    add  hl, de
    ld   [hl], a
    ret
.gone:
    call Leave
    jp   $3F8D
.picture:
    db   $%(ice)02X, $0B, $%(ice)02X, $2B
.elsewhere:
    db   $%(elsewhere)02X, $03, $%(elsewhere)02X, $23

; c: the ice -> e: how far it is to the side now: 0, and 1 or -1 just before the enemy gets free
Shakes:
    ld   e, b
    ld   hl, $C450
    add  hl, bc
    ld   a, [hl]
    cp   SHAKES
    ret  nc
    ldh  a, [$FFE7]             ; hFrameCounter
    and  $02
    dec  a
    ld   e, a
    ret

; c: the ice -> carry: something that Link shot is near. It has to reach the enemy: so long there is nothing solid. (The game only looks at every
; other frame who is hit, and before that it would stop at the block)
Through:
    ld   hl, CELL
    add  hl, bc
    ld   a, [hl]
    and  a
    ret  z                      ; (it is not solid anyway)
    ld   de, $000F
.next:
    ld   hl, $C280
    add  hl, de
    ld   a, [hl]
    and  a
    jr   z, .no
    ld   hl, $C3A0              ; an arrow, the boomerang, the hookshot, a flame
    add  hl, de
    ld   a, [hl]
    cp   $02
    jr   c, .shot
    cp   $03
    jr   z, .shot
    cp   $04
    jr   nz, .no
.shot:
    ld   hl, $C200
    call .far
    jr   nc, .no
    ld   hl, $C210
    call .far
    jr   c, .near
.no:
    dec  e
    bit  7, e
    jr   z, .next
    ; nobody: solid again, if it was not
    ld   hl, OPEN
    add  hl, bc
    ld   a, [hl]
    and  a
    ret  z
    ld   [hl], b
    ld   hl, CELL
    add  hl, bc
    ld   e, [hl]
    dec  e
    call Enter
    and  a
    ret
.near:
    ld   hl, OPEN
    add  hl, bc
    ld   a, [hl]
    and  a
    scf
    ret  nz
    ld   hl, LEFT               ; (not while it slides)
    add  hl, bc
    ld   a, [hl]
    and  a
    ret  nz
    ld   hl, CELL
    add  hl, bc
    ld   d, [hl]
    push hl
    call Leave
    pop  hl
    ld   [hl], d
    ld   hl, OPEN
    add  hl, bc
    ld   [hl], $01
    scf
    ret
; hl: wEntitiesPosXTable or Y -> carry: e and c are close there
.far:
    push hl
    add  hl, de
    ld   a, [hl]
    pop  hl
    add  hl, bc
    sub  [hl]
    add  a, $20
    cp   $40
    ret
#ENDIF

#IF RAFT_ITEM
; ---- The raft, under Link
Under:
    ld   a, [N_RIDE]
    dec  a
    jp   nz, $3F8D              ; UnloadEntity
    ldh  a, [$FF98]
    ld   hl, $C200
    add  hl, bc
    ld   [hl], a
    ldh  a, [$FF99]
    ld   hl, $C210
    add  hl, bc
    ld   [hl], a
    call $3D8A                  ; CopyEntityPositionToActivePosition
    call Pictures               ; (its picture is in the ROM: only the LoZR core shows it)
    ret  nz
    ld   de, .side
    ldh  a, [$FF9E]             ; hLinkDirection: right, left, up, down
    bit  1, a
    jr   z, .next
    ld   de, .ahead
.next:                          ; each sprite: where (from Link), its tile and attributes
    ld   a, [de]
    cp   $80
    ret  z
    inc  de
    ld   hl, $C200
    add  hl, bc
    add  a, [hl]
    ldh  [$FFEE], a             ; hActiveEntityPosX, hActiveEntityVisualPosY
    ld   a, [de]
    inc  de
    ld   hl, $C210
    add  hl, bc
    add  a, [hl]
    ldh  [$FFEC], a
    push de
    call $3C77                  ; RenderActiveEntitySprite
    pop  de
    inc  de
    inc  de
    jr   .next
.side:
    db   $F8, $06, $%(raft_1)02X, $09, $00, $06, $%(raft_2)02X, $09, $08, $06, $%(raft_3)02X, $09, $80
.ahead:
    db   $FC, $02, $%(raft_1)02X, $09, $04, $02, $%(raft_1)02X, $29, $FC, $0A, $%(raft_2)02X, $09, $04, $0A, $%(raft_2)02X, $29, $80

; ---- He steers the raft
Raft:
    ldh  a, [$FFCC]             ; hJoypadState
    ld   b, a
    ld   a, [N_RIDE]
    cp   $02
    jr   nz, .on
    bit  4, b                   ; he left it. A: back on it, if he is not under water
    ret  z
    ldh  a, [$FF9C]             ; hLinkPhysicsModifier
    and  a
    ret  nz
    jr   .rides
.on:
    bit  5, b                   ; B: he leaves it, if he can swim. Then he dives
    jr   z, .rides
    ld   a, [$DB3E]
    and  a
    jr   z, .rides
    ld   a, $02
    ld   [N_RIDE], a
    ret
.rides:
    ld   a, $01
    ld   [N_RIDE], a
    call .steer
    ldh  a, [$FF9E]
    ld   e, a
    ld   d, $00
    ld   hl, .stands
    add  hl, de
    ld   a, [hl]
    ldh  [$FF9D], a             ; hLinkAnimationState
    ret
.stands:
    db   $0A, $06, $04, $00
.steer:
    xor  a
    ldh  [$FF9C], a             ; hLinkPhysicsModifier: not under water
    ld   [$C183], a
    ldh  a, [$FFCB]             ; hPressedButtonsMask: right, left, up, down
    and  $0F
    ld   c, a
    ld   b, $00
    ld   hl, .across
    add  hl, bc
    ld   e, [hl]
    ld   hl, $FF9A              ; hLinkSpeedX
    call .faster
    ld   hl, .updown
    add  hl, bc
    ld   e, [hl]
    ld   hl, $FF9B              ; hLinkSpeedY
    call .faster
    ; he looks where he goes, and goes on looking there while that key is down
    ldh  a, [$FF9E]             ; hLinkDirection
    ld   e, a
    ld   d, $00
    ld   hl, .bits
    add  hl, de
    ld   a, [hl]
    and  c
    ret  nz
    ld   hl, .looks
    add  hl, bc
    ld   a, [hl]
    cp   $FF
    ret  z
    ldh  [$FF9E], a
    ret
.faster:                        ; [hl] goes to e, a step in each frame. Keeps bc
    ld   a, e
    sub  [hl]
    ret  z
    bit  7, a
    jr   nz, .less
    cp   $04
    jr   c, .there
    ld   a, [hl]
    add  a, $04
    ld   [hl], a
    ret
.less:
    cp   $FD
    jr   nc, .there
    ld   a, [hl]
    sub  $04
    ld   [hl], a
    ret
.there:
    ld   [hl], e
    ret
.across:                        ; by keys
    db   0, FAST, 256 - FAST, 0, 0, SLANT, 256 - SLANT, 0, 0, SLANT, 256 - SLANT, 0, 0, 0, 0, 0
.updown:
    db   0, 0, 0, 0, 256 - FAST, 256 - SLANT, 256 - SLANT, 0, FAST, SLANT, SLANT, 0, 0, 0, 0, 0
.looks:
    db   $FF, 0, 1, $FF, 2, 0, 1, 2, 3, 0, 1, 3, $FF, 0, 1, $FF
.bits:
    db   1, 2, 4, 8
#ELSE
Raft:
    ret
#ENDIF
"""
FAST, SLANT = 0x14, 0x0F        # (as swimming: 8, with the boost 16. Walking: 16, with the Pegasus Boots 32)



# bc: 2 or 6 for each item -> hl: what the table has for it. a: c, as before
ICONS_ASM = """
Colors:
    ld   a, c
    ld   hl, $5C14
    cp   2 * $11
    jr   c, .game
    ldh  a, [$FF7A]             ; (their pictures are in the ROM: another core than LoZR's shows the Magic Rod)
    cp   $01
    ld   a, c
    ld   hl, $5C14 + 2 * $07
    ret  nz
    ld   hl, .new - 2 * $11
.game:
    add  hl, bc
    ret
.new:
    db   %s, %s
Lower:
    call Upper
    inc  hl
    inc  hl
    inc  hl
    ret
Upper:
    ld   a, c
    ld   hl, $5C36
    cp   6 * $11
    jr   c, .game
    ldh  a, [$FF7A]
    cp   $01
    ld   a, c
    ld   hl, $5C36 + 6 * $07
    ret  nz
    ld   hl, .new - 6 * $11
.game:
    add  hl, bc
    ret
.new:
    db   %s
    db   %s
"""


def wanted(settings):
    return bool(settings.somaria or settings.icerod or settings.raft)


def setConstants(settings):
    import assembler
    from patches import roompieces, roomrules
    pieces = roompieces.wanted()
    assembler.const("NEW_ITEMS", 1 if wanted(settings) else 0)
    assembler.const("NEW_ITEMS_BANK", BANK)
    assembler.const("SOMARIA", 1 if settings.somaria else 0)
    assembler.const("ICE_ROD", 1 if settings.icerod else 0)
    assembler.const("RAFT_ITEM", 1 if settings.raft else 0)
    assembler.const("OWN_RULES", 1 if roomrules.wanted() else 0)
    assembler.const("ROOM_SWITCHES", 1 if settings.somaria and roomrules.wanted() else 0)
    assembler.const("ROM_PICTURES", 1)  # (patches/roomsongs.py: in every seed)
    assembler.const("ROM_TILES", 1 if wanted(settings) or pieces else 0)
    assembler.const("ROOM_PIECES_BANK", roompieces.BANK)
    sprites = pieceart.pool().sprites
    for name in ("somaria", "icerod", "raft"):
        assembler.const("SPRITE_" + name.upper(), sprites[name])


def addItems(rom, settings):
    if not wanted(settings):
        return
    import roomdraw
    from patches import roompieces, roomrules
    from patches.crossed import _stub
    sprites = pieceart.pool().sprites
    asm = Assembler()
    source = CODE_ASM.replace("256 - FAST", str(256 - FAST)).replace("256 - SLANT", str(256 - SLANT)).replace("FAST", str(FAST)).replace("SLANT", str(SLANT)).replace("TIME\n", "%d\n" % TIME).replace("SHAKES\n", "%d\n" % SHAKES)
    asm.process(source % {"bank": BANK, "state": STATE, "rules": roomrules.STATE, "cart": roompieces.STATE + 12, "ours": ENTITY, "toadstool": TOADSTOOL_BIT, "physics": PHYSICS,
                          "raft_1": sprites["raft 1"], "raft_2": sprites["raft 2"], "raft_3": sprites["raft 3"], "block": sprites["block"], "platform": sprites["platform"], "ice": sprites["ice"],
                          "elsewhere": 0x36, "station": roomdraw.STATION, "solid_in": SOLID_IN, "solid_out": SOLID_OUT,
                          "free": ", ".join(map(str, roomdraw.FREE)), "switches": ", ".join(map(str, (roomdraw.SWITCH, roomdraw.BALL, roomdraw.TURN_SLASH, roomdraw.TURN_BACK)))},
                base_address=0x4000, bank=BANK)
    asm.link()
    code = list(asm.getSections())[0].data
    assert not any(rom.banks[BANK]) and 0x4000 + len(code) <= roompieces.SPRITES
    rom.banks[BANK][0:len(code)] = code
    if not roompieces.wanted():
        roompieces.addPictures(rom)
    _addToGame(rom)
    _addPlace(rom, asm.getLabel("Give")[0])
    if settings.icerod:
        rom.banks[0x20][0x04 * 3:0x04 * 3 + 3] = bytes((12, 0x40, BANK))
    if settings.raft:
        _addRaft(rom, _stub)


def _addToGame(rom):
    """The entity, the two items in the inventory"""
    rom.banks[0x20][ENTITY * 3:ENTITY * 3 + 3] = bytes((9, 0x40, BANK))
    rom.banks[3][ENTITY] = 0xC2                 # physics: harmless, nothing hits it, 2 sprites
    rom.banks[3][0x02F1 + ENTITY] = 0x02        # not one of "all enemies"
    # What each item does (patches/inventory.py moreSlots): two more, and the hammer's is in our bank
    jumps = rom.banks[0][0x129E:0x129E + 2 * 0x10]
    use = 0x129E + 2 * 0x13
    rooster = use + 4
    assert jumps[0x1E:0x20] == bytes((0xC0, 0x12)) and rom.banks[0][0x12C0:0x12C2] == b"\x3E\x01"
    code = bytes(jumps[:0x1E]) + rooster.to_bytes(2, "little") + use.to_bytes(2, "little") * 3 + bytes((0x3E, 0x4D, 0xCF, 0xC9)) + bytes(rom.banks[0][0x12C0:0x12CD])
    assert 0x129E + len(code) <= 0x12D8
    rom.banks[0][0x129E:0x12D8] = code.ljust(0x12D8 - 0x129E, b"\0")
    # Their pictures in the inventory: the game's tables go on elsewhere
    icons, asm = pieceart.pool().icons, Assembler()
    colors = ["%d, %d" % ((ICON_COLORS[name] | 0x18,) * 2) for name in ("somaria", "icerod")]
    tiles = ["%d, $7F, $7F, %d, $7F, $7F" % (icons[name], icons[name] + 1) for name in ("somaria", "icerod")]
    asm.process(ICONS_ASM % (*colors, *tiles), base_address=ICONS, bank=0x20)
    asm.link()
    code, at = list(asm.getSections())[0].data, ICONS - 0x4000
    assert not any(rom.banks[0x20][at:at + len(code)]) and ICONS + len(code) <= 0x7FE0
    rom.banks[0x20][at:at + len(code)] = code
    for place, table, name in ((0x1BE1, 0x5C14, "Colors"), (0x1CDB, 0x5C36, "Upper"), (0x1D0D, 0x5C39, "Lower")):
        rom.patch(0x20, place, ASM("ld hl, $%04X\nadd hl, bc" % table), ASM("call $%04X\nnop" % asm.getLabel(name)[0]))


def _addPlace(rom, give):
    """17 items can be in 16 places (Give)"""
    from patches.crossed import _stub
    rom.patch(0x00, 0x3E6B, "2100213603CD7264", ASM("ld hl, $2100\nld [hl], $%02X\ncall $%04X" % (BANK, give)))
    # The witch takes it without his hands, too, as he talks to her
    _stub(rom, 0x05, WITCH, """
        call $5506                  ; ShouldLinkTalkToEntity_05
        push af
        ld   a, [$DB6D]
        bit  %d, a
        jr   z, no
        pop  af
        ld   e, $00
        ret  nc
        ld   hl, $DB6D
        res  %d, [hl]
        pop  hl
        jp   $4853
    no:
        pop  af
        ret
    """ % (TOADSTOOL_BIT, TOADSTOOL_BIT))
    rom.patch(0x05, 0x0820, ASM("call $5506"), ASM("call $%04X" % WITCH))


def finish(rom, settings):
    """Once no other patch changes what objects are"""
    if not wanted(settings):
        return
    from patches.roomrules import PHYSICS as GAME
    bank = rom.banks[BANK]
    bank[PHYSICS - 0x4000:PHYSICS - 0x4000 + 0x200] = rom.banks[8][GAME - 0x100:GAME + 0x100]
    assert bank[PHYSICS - 0x4000 + SOLID_OUT] and bank[PHYSICS - 0x4000 + 0x100 + SOLID_IN]


def _addRaft(rom, _stub):
    from patches import controls
    controls.addFarCall37(rom)
    # Water carries him, too, if he has the raft (outside). nz: it does
    has = HAS_STUB
    code = """
        ld   a, [$DB3E]
        and  a
        ret  nz
        ld   a, [$DBA5]             ; wIsIndoor
        and  a
        jr   nz, no
        ld   a, [$DB6D]
        and  $%02X
        ret
    no:
        xor  a
        ret
    """ % (1 << RAFT_BIT)
    assert has + len(bytes.fromhex(ASM(code, has).decode())) <= HAS_END
    _stub(rom, 0x02, has, code)
    for at in WATER:
        rom.patch(0x02, at - 0x4000, ASM("ld a, [$DB3E]\nand a"), ASM("call $%04X\nnop" % has))
    # He swims: with the raft it is steered (Raft), and he stands on it
    swim = SWIM_STUB
    code = """
        call $%04X                  ; (the last half of that: outside, with the raft)
        jr   z, swims
        call far
        ld   a, [$%04X]             ; N_RIDE
        dec  a
        jr   nz, swims
        pop  hl
        jp   $5008                  ; (what is left of swimming: he moves)
    swims:
        ldh  a, [$FFCC]
        and  $20
        ret
    far:
        ld   a, $02
        push af
        ld   hl, $4003
        ld   a, $%02X
        jp   $3FF5                  ; (patches/controls.py)
    """ % (has + 5, STATE, BANK)
    assert swim + len(bytes.fromhex(ASM(code, swim).decode())) <= SWIM_END
    _stub(rom, 0x02, swim, code)
    rom.patch(0x02, SWIM - 0x4000, "F0CCE6202813", ASM("call $%04X\ndb $28, $14\nnop" % swim))
