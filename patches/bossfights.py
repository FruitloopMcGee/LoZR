"""Insane Mode: bosses in ordinary rooms (doorrando.Doors.fights: {room: the number of a boss of patches/enemies.py BOSS_ENTITIES, or a miniboss's
name of its MINIBOSS_ENTITIES}).

Once Link is in, the room shuts, what lives there goes up in smoke, the boss's sprites and colours are loaded and there he is. Beaten, he
leaves the check instead of a heart container, the doors open and the room has its own sprites and colours again. Its own event (a chest, a
key...) waits until then; its enemies are back on the next visit. He is in none of the room's lists: the game and the free camera know
nothing of him until the doors are shut. A miniboss leaves nothing: his doors open.

That he is beaten and that the item was taken are two bits of the pots' (patches/pots.py): saved as those are, and the room's own status
(a chest, an owl, a key) is not touched. The numbers: the items' go on after the enemies' (firstItem), the other ones count down from the last.

BOSSES bank: the code at $4000 (each frame, before the room's event: from the stub of patches/doors.py, whose code it calls at the end);
ROOMS: by room, 1xx 2xx 3xx, which fight (1 on, 0 none); FIGHTS: 32 bytes each; PALETTES: 16 bytes a set.
$C190 (wShutterDoorEventExecuted, 0 as a room loads) holds how far it is: $10 to $40.
"""
import binascii

import entityData
from assembler import ASM
from doorrando import DOORWAYS, HOME
from locations.pot import POT_BANK
from fights import ROOMS as FIGHT_ROOMS
from patches import banks
from patches.enemies import BOSS_ENTITIES, BOSS_ROOMS, MINIBOSS_ENTITIES
from roomEditor import RoomEditor, Object, ObjectHorizontal, ObjectWarp

BANK = banks.BOSSES
FIGHTS, ROOMS, PALETTES = 0x5000, 0x7000, 0x7300
SIGN, SIGN_ADDR = b"BOSS", 0x4FF0
MOST = (ROOMS - FIGHTS) // 32
LAST = 2047             # the pots' numbers end here
LOAD_STUB = 0x7FF5      # bank 3: its free end

DIALOGS = {0: 0xB0, 1: 0xB4, 2: 0xB1, 4: 0xB3, 5: 0, 7: 0xBC, 8: 0}  # what he says as he comes (00:3EDF, there by map; 0: nothing, or he says it himself)
HOME_MAPS = {8: 0xFF}   # the map he is from (else his number)
HOMES = {"ROLLING_BONES": (0, 0x111), "AVALAUNCH": (0xFF, 0x30C), "GIANT_BUZZ_BLOB": (0xFF, 0x303)}  # the minibosses whose room has colours of its own
TEXTS = {"GRIM_CREEPER": 0x26}
MUSIC_BOSS, MUSIC_MINIBOSS = 0x19, 0x50
NO_ITEM = 0xFFFF
SECOND_ORDER = 0xFE     # the load order of who comes with him. None of the room's, and not $FF as his: the Dodongos remember their ways by its last
#   two bits (05:6893)
COME_BACK = 0x42, 0x66   # the owl statue, the crystal switch
OPTIONS1, EXCLUDED = 0x02F1, 0x02       # bank 3: by entity (Options1ForEntity): does not count when a room asks for all enemies

CODE = """
BE := $BE00                 ; save memory, free: while a fight goes on
B_FIGHT  := BE + 0          ; its entry in FIGHTS (2 bytes)
B_TIMER  := BE + 2
B_EVENT  := BE + 3          ; the room's own event (wRoomEvent), 0 while the fight goes on
B_SHEETS := BE + 4          ; the room's sprite sheets (4),
B_PALS   := BE + 8          ; its last two sprite palettes (16)
B_GONE   := BE + 24         ; how long no boss has been there
B_STATUS := BE + 25         ; the room's status, bit 5: most minibosses set it as they die, but here it is the owl statue's
B_DRESSED := BE + 26        ; $5A: his sprites and colours are there
B_LAST   := BE + 27         ; where he was last (X, Y)
STATE    := $C190

F_ITEM   := 0               ; the entry: the number of the item's bit ($FFFF: a miniboss, no item),
F_FLAG   := 2               ; of the bit that he is beaten,
F_SHEET  := 4               ; his sprite sheets ($FF: the room's stays),
F_PAL    := 8               ; the number of his palettes, + $80: he has no pots to throw (Facade)
F_TEXT   := 9
F_MUSIC  := 10
F_BOSS   := 11              ; his entity, where he comes: X, Y
F_SPOT   := 14              ; where the item lies on a later visit: X, Y
F_GOES   := 16              ; which of the room's entities go for the fight (a bit each, by load order; 2 bytes)
F_SECOND := 18              ; who comes with him ($00: nobody): entity, X, Y
F_OUT    := 21              ; the way out of the dungeon the room is in (Blaino's punch): map, room
F_OWN    := 23              ; $20: the room has a miniboss of its own in the game: gone for good too (the room's status, bit 5)
F_BACK   := 24              ; its owl statue and its crystal switch ($00: none): entity, X, Y each. They go for the fight, as his sprites take their
                            ; place, and come back after it

Main:
    ld   a, [STATE]
    cp   $10
    jr   nc, .fight
    call $27D0                  ; EnableSRAM
    ld   a, [B_DRESSED]
    cp   $5A
    call z, Left
    call RoomFight
    jp   z, Doors
    call Session
    call Beaten
    jp   nz, .after
    ld   a, $10
    ld   [STATE], a
    ld   a, [$C18E]             ; wRoomEvent
    ld   [B_EVENT], a
    xor  a
    ld   [$C18E], a
    ret
.fight:
    call $27D0                  ; EnableSRAM
    ld   a, [STATE]
    cp   $20
    jr   c, Wait
    jp   z, Come
    jp   Fight

.after:                         ; beaten before. The doors stay open (so not to Doors: it would shut them until the room's own event is done)
    ld   a, [$C18E]
    cp   $21                    ; beat them all: the doors open. They stay open for good now
    jr   nz, .event
    xor  a
    ld   [$C18E], a
    inc  a
    ld   [$C18F], a             ; wRoomEventEffectExecuted: done (else the free camera waits for them to shut, and stays in the room)
.event:                         ; beat them all: a chest, a key, stairs. The fight was that: they are there if Link left without them, not only once
    ld   a, [$C18E]             ; the room's enemies are beaten too (the logic asks for the fight alone)
    and  $1F
    dec  a
    jr   nz, .item
    ldh  a, [$FFF8]             ; hRoomStatus: he had them
    and  $10
    call z, $0C60               ; MarkTriggerAsResolved
.item:
    call ItemWaits
    ret  z
    ld   a, F_SPOT              ; not taken then: it lies there
    call Field
    ld   e, a
    inc  hl
    ld   d, [hl]
    jp   SpawnItem

; -> z: the room has no fight. Else B_FIGHT its entry
RoomFight:
    ldh  a, [$FFF7]             ; hMapId
    ld   h, HIGH(ROOMS_)
    cp   $06
    jr   c, .page
    inc  h
    cp   $08
    jr   c, .page
    inc  h
    inc  a                      ; ($FF: the Color Dungeon)
    jr   z, .page
    xor  a
    ret
.page:
    ldh  a, [$FFF6]             ; hMapRoom
    ld   l, a
    ld   a, [hl]
    and  a
    ret  z
    dec  a
    ld   l, a
    ld   h, $00
    add  hl, hl
    add  hl, hl
    add  hl, hl
    add  hl, hl
    add  hl, hl
    ld   de, FIGHTS_
    add  hl, de
    call $27D0                  ; EnableSRAM
    ld   a, l
    ld   [B_FIGHT], a
    ld   a, h
    ld   [B_FIGHT + 1], a
    and  a
    ret

; a: a field. hl: its address in the fight's entry, a: what is there. Keeps bc, de
Field:
    ld   hl, B_FIGHT
    add  a, [hl]                ; (32 bytes each: never past the page)
    push af
    inc  hl
    ld   h, [hl]
    pop  af
    ld   l, a
    ld   a, [hl]
    ret

; Once Link is in (as CloseDoors, 02:5E7B)
Wait:
    ldh  a, [$FF98]             ; hLinkPositionX
    sub  $11
    cp   $7E
    ret  nc
    ldh  a, [$FF99]
    sub  $16
    cp   $5E
    ret  nc
    ld   a, [$C11C]             ; wLinkMotionState: not while he falls in
    cp   $02
    ret  nc
    ld   a, $20
    ld   [STATE], a
    ld   a, [$C18A]             ; wShutterDoorsMask
    and  a
    jr   z, .noDoors
    ld   [$C18B], a             ; wShutterDoorsMask2: all of them (patches/freecamera.py DoorBack: he left in the middle of the fight)
    ld   a, $01
    ld   [$C18D], a             ; wEnqueueDoorsClosing
    ld   a, $04
    ld   [$C111], a
    ld   a, $10                 ; NOISE_SFX_DOOR_CLOSED
    ldh  [$FFF4], a
.noDoors:
    ld   a, 40
    ld   [B_TIMER], a
    xor  a
    ld   [B_GONE], a
    call Clear
    ld   hl, $C193              ; wLoadedEntitySpritesheets
    ld   de, B_SHEETS
    ld   c, 4
.keep:
    ld   a, [hl+]
    ld   [de], a
    inc  de
    dec  c
    jr   nz, .keep
    call KeepPalettes
    jp   Dress

; The doors shut, the sprites load
Come:
    ld   hl, B_TIMER
    ld   a, [hl]
    and  a
    jr   z, .now
    dec  [hl]
    ret
.now:
    ldh  a, [$FF91]             ; hNeedsUpdatingEntityTilesA, B
    ld   hl, $C10E
    or   [hl]
    ld   hl, $C188              ; wDoorsOpeningOrClosing
    or   [hl]
    ret  nz
    ld   a, F_BOSS
    call Spawn
    ret  c
    ld   a, F_PAL
    call Field
    rla
    jr   nc, .throws
    ld   hl, $C2D0              ; wEntitiesPrivateState3Table: his four pots are thrown (04:52DC)
    add  hl, de
    ld   [hl], $04
.throws:
    ld   a, F_SECOND
    call Field
    and  a
    jr   z, .alone
    ld   a, F_SECOND
    call Spawn
    jr   c, .alone
    ld   hl, $C460              ; (SECOND_ORDER)
    add  hl, de
    ld   [hl], ORDER_
.alone:
    ld   hl, $FFF8              ; hRoomStatus
    ld   a, [hl]
    and  $20
    ld   [B_STATUS], a
    res  5, [hl]
    xor  a
    ld   [$C18F], a             ; wRoomEventEffectExecuted
    ld   a, $30
    ld   [STATE], a
    ld   a, 34
    ld   [B_TIMER], a
    ret

; a: a field with an entity, X and Y. -> de: it. Carry: no place for it.
; In the first free place: what he leaves behind takes the last one, and has its turn after ours
Spawn:
    ld   b, a
    ld   de, $0000
.slot:
    ld   hl, $C280              ; wEntitiesStatusTable
    add  hl, de
    ld   a, [hl]
    and  a
    jr   z, .free
    inc  e
    bit  4, e
    jr   z, .slot
    scf
    ret
.free:
    push bc
    ld   a, b
    call Field
    ld   bc, $0000
    push de
    call $3B98                  ; SpawnNewEntityInRange_trampoline
    pop  de
    pop  bc
    ret  c
    ld   a, b
    inc  a
    call Field
    ld   c, a
    inc  hl
    ld   b, [hl]
    ld   hl, $C200
    add  hl, de
    ld   [hl], c
    ld   hl, $C210
    add  hl, de
    ld   [hl], b
    xor  a
    ld   hl, $C220              ; (not of the other side of the room's edge)
    add  hl, de
    ld   [hl], a
    ld   hl, $C230
    add  hl, de
    ld   [hl], a
    ld   hl, $C370              ; (patches/freecamera.py SHEET_ROOM: this room's)
    add  hl, de
    ld   [hl], a
    ldh  a, [$FFF6]
    ld   hl, $C3E0              ; wEntitiesRoomTable
    add  hl, de
    ld   [hl], a
    ld   hl, $C460              ; wEntitiesLoadOrderTable: none of the room's
    add  hl, de
    ld   [hl], $FF
    ld   hl, $C280
    add  hl, de
    ld   [hl], $04              ; ENTITY_STATUS_INIT: 03:48B5
    and  a
    ret

Fight:
    call Look
    ld   a, $01                 ; wDidBossIntro: BossIntro (00:3EE8) says what the boss of this map says, and only for the last one that came
    ld   [$C1BD], a
    ld   hl, B_TIMER
    ld   a, [hl]
    and  a
    jr   z, .on
    dec  [hl]
    jr   nz, .on
    ld   a, F_MUSIC
    call Field
    ld   [$D368], a             ; wMusicTrackToPlay
    ldh  [$FFBD], a             ; hDefaultMusicTrackAlt
    ld   a, F_TEXT
    call Field
    and  a
    jr   z, .on
    call $2385                  ; OpenDialogInTable0
.on:
    call RoomStatus
    ld   a, [B_STATUS]
    res  5, [hl]
    or   [hl]
    ld   [hl], a
    ld   a, F_BOSS
    call Field
    ld   b, a
    cp   $BC                    ; ENTITY_GRIM_CREEPER
    call z, Bats
    ld   a, b
    cp   $BE                    ; ENTITY_BLAINO
    call z, Punch
    ld   a, b
    cp   $60                    ; ENTITY_DODONGO_SNAKE
    call z, Bombs
    ld   a, b
    cp   $5A                    ; ENTITY_FACADE
    call z, Bombs
    ld   c, $00                 ; c: is one there?
    ld   de, $000F
.next:
    ld   hl, $C280
    add  hl, de
    ld   a, [hl]
    and  a
    jr   z, .not
    ld   hl, $C3A0              ; wEntitiesTypeTable
    add  hl, de
    ld   a, [hl]
    cp   $36                    ; ENTITY_HEART_CONTAINER
    jr   z, Won
    cp   b
    jr   nz, .not
    inc  c
    ld   hl, $C200
    add  hl, de
    ld   a, [hl]
    ld   [B_LAST], a
    ld   hl, $C210
    add  hl, de
    ld   a, [hl]
    ld   [B_LAST + 1], a
    ld   hl, $C430              ; wEntitiesOptions1Table: ENTITY_OPT1_NO_GROUND_INTERACTION. The game's own rooms for him have no pits or deep water:
    add  hl, de                 ; here he, or the Smasher's ball, would be gone
    set  4, [hl]
.not:
    dec  e
    bit  7, e
    jr   z, .next
    ld   hl, B_GONE
    ld   a, c
    and  a
    jr   z, .gone
    ld   [hl], $00
    ret
.gone:                          ; he went some other way
    inc  [hl]
    ld   a, [hl]
    cp   60
    ret  c
    ld   e, $FF

; de: the heart container he left ($FF: none)
Won:
    push de
    call Session
    ld   a, F_FLAG
    call BitOf
    or   [hl]
    ld   [hl], a
    pop  de
    bit  7, e
    jr   nz, .last
    ld   hl, $C280
    add  hl, de
    ld   [hl], $00
    ld   hl, $C200
    add  hl, de
    ld   a, [hl]
    ld   hl, $C210
    add  hl, de
    ld   d, [hl]
    ld   e, a
    jr   .item
.last:                          ; (the Hardhit Beetle leaves a fairy)
    ld   a, [B_LAST]
    ld   e, a
    ld   a, [B_LAST + 1]
    ld   d, a
.item:
    push de
    call Clear
    pop  de
    call ItemWaits              ; (keeps de)
    call nz, SpawnItem
    ld   hl, B_SHEETS
    call Sheets
    ld   hl, B_PALS
    call Palettes
    xor  a
    ld   [B_DRESSED], a
    ld   a, F_BACK
    call Back
    ld   a, F_BACK + 3
    call Back
    ld   a, F_OWN
    call Field
    ld   b, a
    call RoomStatus
    ld   a, b
    or   [hl]
    ld   [hl], a
    ld   hl, $FFF8              ; hRoomStatus
    ld   a, [B_STATUS]
    or   b
    res  5, [hl]
    or   [hl]
    ld   [hl], a
    xor  a
    ld   [$C18F], a             ; wRoomEventEffectExecuted
    ld   [$C1BE], a             ; wInBossBattle
    ldh  a, [$FFB0]             ; hDefaultMusicTrack
    ld   [$D368], a
    ldh  [$FFBD], a
    ldh  [$FFBF], a
    ld   a, [B_EVENT]
    ld   [$C18E], a
    ld   a, $01
    ld   [STATE], a             ; (as if the room's own event had shut the doors: they stay open now)
    ld   a, [$C18A]             ; wShutterDoorsMask
    and  a
    ret  z
    ld   a, $01
    ld   [$C18C], a             ; wEnqueueDoorsOpening
    ld   a, $04                 ; NOISE_SFX_DOOR_UNLOCKED
    ldh  [$FFF4], a
    ret

; a: a field with what comes back, or nothing
Back:
    ld   c, a
    call Field
    and  a
    ret  z
    ld   a, c
    jp   Spawn

; The Grim Creeper flees once the room's event is done (18:6FF1), when all of his bats are beaten: here that is not the room's own event.
; Keeps b (his bats are entities of his kind, marked for the event as he is until all of them are there)
Bats:
    ld   de, $000F
    ld   c, $00
.next:
    ld   hl, $C280
    add  hl, de
    ld   a, [hl]
    and  a
    jr   z, .not
    ld   hl, $C3A0
    add  hl, de
    ld   a, [hl]
    cp   b
    jr   nz, .not
    inc  c
    ld   hl, $C430              ; wEntitiesOptions1Table: ENTITY_OPT1_EXCLUDED_FROM_KILL_ALL
    add  hl, de
    bit  1, [hl]
    ret  z
.not:
    dec  e
    bit  7, e
    jr   z, .next
    ld   a, c
    and  a
    ret  z
    ld   a, $01
    ld   [$C18F], a             ; wRoomEventEffectExecuted
    ret

; Blaino's punch sends Link by the room's first warp: to the dungeon's entrance, whatever warp the room has. Keeps b
Punch:
    ld   a, [$C11C]             ; wLinkMotionState
    cp   $0A
    ret  nz
    ld   a, F_OUT
    call Field
    ld   de, $D401              ; wWarp0MapCategory, Map, Room, DestinationX, DestinationY
    ld   a, $01
    ld   [de], a
    inc  de
    ld   a, [hl+]
    ld   [de], a
    inc  de
    ld   a, [hl]
    ld   [de], a
    inc  de
    ld   a, $50
    ld   [de], a
    inc  de
    ld   [de], a
    ret

; Only bombs hurt him, and the room is shut: when Link has run out of them, one lies where he came in. Keeps b
Bombs:
    ldh  a, [$FFE7]             ; hFrameCounter
    and  a
    ret  nz
    ld   a, [$DB4D]             ; wBombCount
    and  a
    ret  nz
    ld   de, $000F
.next:
    ld   hl, $C280
    add  hl, de
    ld   a, [hl]
    and  a
    jr   z, .not
    ld   hl, $C3A0
    add  hl, de
    ld   a, [hl]
    cp   $38                    ; ENTITY_DROPPABLE_BOMBS
    ret  z
.not:
    dec  e
    bit  7, e
    jr   z, .next
    push bc
    ld   bc, $0000
    ld   a, $38
    call $3B86                  ; SpawnNewEntity_trampoline
    pop  bc
    ret  c
    ld   a, F_BOSS + 1
    call Field
    ld   c, a
    inc  hl
    ld   a, [hl]
    ld   hl, $C210
    add  hl, de
    ld   [hl], a
    ld   hl, $C200
    add  hl, de
    ld   [hl], c
    ld   hl, $C450              ; wEntitiesSlowTransitionCountdownTable: how long they lie there (0: they are gone at once)
    add  hl, de
    ld   [hl], $80
    ret

; The room is done (its status, bit 5): what some minibosses have for this only knows the maps they are on in the game (minibossFixes)
MarkRoom:
    call RoomStatus
    ld   a, [$DBA5]             ; wIsIndoor
    and  a
    jr   nz, .inside
    ld   h, $D8
.inside:
    set  5, [hl]
    ld   a, [hl]
    ldh  [$FFF8], a             ; hRoomStatus
    ret

; -> hl: the room's status
RoomStatus:
    ldh  a, [$FFF6]
    ld   l, a
    ldh  a, [$FFF7]
    ld   h, $D9
    cp   $06
    ret  c
    cp   $1A                    ; MAP_INDOORS_B_END
    jr   nc, .after
    inc  h
    ret
.after:
    inc  a
    ret  nz
    ld   a, l
    add  a, $E0
    ld   l, a
    ld   h, $DD
    ret

; The room's entities that go (F_GOES), and whatever came later that can hurt Link; at the end also all that is left of the boss
Clear:
    ld   de, $000F
.next:
    ld   hl, $C280
    add  hl, de
    ld   a, [hl]
    and  a
    jr   z, .keep
    ldh  a, [$FFF6]
    ld   hl, $C3E0              ; (with the free camera: not the ones of the rooms around)
    add  hl, de
    cp   [hl]
    jr   nz, .keep
    ld   hl, $C460              ; wEntitiesLoadOrderTable
    add  hl, de
    ld   a, [hl]
    cp   $10
    jr   nc, .later
    ld   b, a
    and  $07
    ld   c, a
    ld   a, b
    rrca
    rrca
    rrca
    and  $01
    add  a, F_GOES
    call Field
    inc  c
.shift:
    dec  c
    jr   z, .bit
    rrca
    jr   .shift
.bit:
    and  $01
    jr   z, .keep
    jr   .goes
.later:
    ld   hl, $C3A0
    add  hl, de
    ld   b, [hl]
    ld   a, b
    cp   $6D                    ; ENTITY_BOW_WOW: he counts as one that hurts, but he is Link's sword (setting bowwow)
    jr   z, .keep
    ld   a, F_BOSS
    call Field
    cp   b
    jr   z, .goes
    ld   hl, $C430              ; wEntitiesOptions1Table: ENTITY_OPT1_IS_BOSS (the ball of a Smasher who lives there)
    add  hl, de
    bit  7, [hl]
    jr   nz, .goes
    ld   hl, $C340              ; wEntitiesPhysicsFlagsTable: ENTITY_PHYSICS_HARMLESS
    add  hl, de
    bit  7, [hl]
    jr   nz, .keep
.goes:
    ld   hl, $C280
    add  hl, de
    ld   [hl], $00
    ld   hl, $C200
    add  hl, de
    ld   a, [hl]
    ldh  [$FFD7], a
    ld   hl, $C210
    add  hl, de
    ld   a, [hl]
    ld   hl, $C310              ; (as high as it was)
    add  hl, de
    sub  [hl]
    ldh  [$FFD8], a
    push de
    ld   a, $02                 ; TRANSCIENT_VFX_POOF
    call $0CC7                  ; AddTranscientVfx
    pop  de
.keep:
    dec  e
    bit  7, e
    jr   z, .next
    ret

; The menu and the map leave the room's own sprites and colours behind: the boss's again
Look:
    ld   a, F_SHEET
    call Field
    ld   de, $C193              ; wLoadedEntitySpritesheets
    ld   c, 4
.next:
    ld   a, [hl+]
    cp   $FF
    jr   z, .same
    ld   b, a
    ld   a, [de]
    cp   b
    jr   nz, Dress
.same:
    inc  de
    dec  c
    jr   nz, .next
    ret

; Link left in the middle of a fight (by a locked door, stairs...). The new room has loaded its sprites, but the last two sprite palettes
; can stay as they are from room to room: if they are still his, the room's again. (Not after a warp, which loads all of them)
Left:
    xor  a
    ld   [B_DRESSED], a
    ld   a, [$C125]             ; wRoomTransitionDirection
    cp   $04
    ret  z
    call Colors
    ld   de, $DC80
    ld   c, 16
.next:
    di                          ; (as KeepPalettes)
    ld   a, $02
    ldh  [$FF70], a
    ld   a, [de]
    ld   b, a
    ld   a, $01
    ldh  [$FF70], a
    ei
    ld   a, [hl+]
    cp   b
    ret  nz
    inc  de
    dec  c
    jr   nz, .next
    ld   hl, B_PALS
    jp   Palettes

; hl: his palettes
Colors:
    ld   a, F_PAL
    call Field
    and  $7F
    swap a                      ; (at most 15)
    ld   l, a
    ld   h, HIGH(PALETTES_)
    ret

; The boss's sprites and colours
Dress:
    ld   a, $5A
    ld   [B_DRESSED], a
    ld   a, F_SHEET
    call Field
    call Sheets
    call Colors
    jp   Palettes

; hl: 4 sprite sheets to load ($FF: the one that is there). Slot by slot, a frame each (patches/aesthetics.py)
Sheets:
    ld   de, $C193
    ld   c, 4
.next:
    ld   a, [hl+]
    cp   $FF
    jr   z, .same
    ld   [de], a
.same:
    inc  de
    dec  c
    jr   nz, .next
    xor  a
    ld   [$C197], a             ; from the first slot
    ld   a, $03
    ld   [$C10D], a             ; to the last
    ld   a, $01
    ld   [$C10E], a
    ldh  [$FF91], a
    ret

; The game's own copy of the last two sprite palettes (WRAM bank 2: the first can be in the middle of a fade)
KeepPalettes:
    ld   hl, $DC80
    ld   de, B_PALS
    ld   c, 16
.next:
    di                          ; (the stack is in the bank that goes)
    ld   a, $02
    ldh  [$FF70], a
    ld   b, [hl]
    ld   a, $01
    ldh  [$FF70], a
    ei
    ld   a, b
    ld   [de], a
    inc  hl
    inc  de
    dec  c
    jr   nz, .next
    ret

; hl: 16 bytes: the last two sprite palettes
Palettes:
    ld   de, $DC80
    ld   c, 16
.next:
    ld   a, [hl+]
    ld   [de], a
    ld   b, a
    di
    ld   a, $02
    ldh  [$FF70], a
    ld   a, b
    ld   [de], a
    ld   a, $01
    ldh  [$FF70], a
    ei
    inc  de
    dec  c
    jr   nz, .next
    ld   hl, $DDD1              ; wPaletteDataFlags
    set  1, [hl]
    ret

; The bits of the pots (patches/pots.py): this session's
Session:
    ld   hl, POT_SESSION_
    ld   a, $3E
    jr   Far

; The room's event, as patches/doors.py has it
Doors:
    ld   a, [$C18A]             ; wShutterDoorsMask
    and  a
    ret  z
    ld   hl, $4000
    ld   a, DOORS_BANK_
Far:                            ; the routine hl of bank a, with bc and de
    ldh  [$FFD7], a             ; (hMultiPurpose0)
    ld   a, BANK_
    push af
    ldh  a, [$FFD7]
    jp   $3FF5                  ; FarCall37

; a: a field with a bit's number. hl: its byte ($B300 on), a: the bit. Keeps bc, de
BitOf:
    push de
    call Field
    ld   e, a
    inc  hl
    ld   d, [hl]
    push de
    srl  d
    rr   e
    srl  d
    rr   e
    srl  d
    rr   e
    ld   hl, $B300
    add  hl, de
    pop  de
    ld   a, e
    and  $07
    ld   e, a
    inc  e
    ld   a, $80
.shift:
    rlca
    dec  e
    jr   nz, .shift
    pop  de
    ret

; -> nz: he is beaten
Beaten:
    ld   a, F_FLAG
    call BitOf
    and  [hl]
    ret

; -> nz: the item is neither taken nor there. Keeps de
ItemWaits:
    push de
    ld   a, F_ITEM + 1
    call Field
    inc  a
    jr   z, .no                 ; a miniboss
    ld   a, F_ITEM
    call BitOf
    cpl
    or   [hl]
    inc  a
    jr   z, .no                 ; taken
    ld   a, F_ITEM
    call Field
    ld   c, a
    inc  hl
    ld   b, [hl]
    set  7, b
    ld   de, $000F
.next:
    ld   hl, $C280
    add  hl, de
    ld   a, [hl]
    and  a
    jr   z, .not
    ld   hl, $C3A0
    add  hl, de
    ld   a, [hl]
    cp   $30                    ; ENTITY_KEY_DROP_POINT
    jr   nz, .not
    ld   hl, $C2B0
    add  hl, de
    ld   a, [hl]
    cp   b
    jr   nz, .not
    ld   hl, $C440
    add  hl, de
    ld   a, [hl]
    cp   c
    jr   z, .no
.not:
    dec  e
    bit  7, e
    jr   z, .next
    pop  de
    xor  a
    inc  a
    ret
.no:
    pop  de
    xor  a
    ret

; The item at X e, Y d, or on the floor nearest to there (patches/lostchecks.py FightItem)
SpawnItem:
    push de
    ld   a, F_ITEM
    call Field
    ld   c, a
    inc  hl
    ld   b, [hl]
    pop  de
    ld   hl, $4009
    ld   a, LOST_BANK_
    jp   Far
"""


def firstItem(world_setup):
    """The number of the first boss's item: they share the numbering of the pots and the enemies"""
    return len(world_setup.pots or ()) + len(world_setup.enemies or ())


def bossItems(world_setup):
    """[(room, the boss, the number of his item)]"""
    fights = world_setup.doors.fights if world_setup.doors else {}
    bosses = [(room, boss) for room, boss in sorted(fights.items()) if isinstance(boss, int)]
    return [(room, boss, firstItem(world_setup) + n) for n, (room, boss) in enumerate(bosses)]


def _sheets(entity, re):
    """His sprite sheets, by slot ($FF: any), in this room"""
    data, sheets = entityData.SPRITE_DATA[entity], [0xFF] * 4
    if callable(data):  # (some are elsewhere in Turtle Rock)
        data = data(re)
    for slot, sheet in zip(data[::2], data[1::2]):
        sheets[slot] = next(iter(sheet)) if isinstance(sheet, set) else sheet
    return bytes(sheets)


def _palettes(rom, boss):
    from patches import slide
    home = (HOME_MAPS.get(boss, boss), BOSS_ROOMS[boss]) if isinstance(boss, int) else HOMES.get(boss, (1, 0x128))
    return b"".join(slide.roomPalettes(rom, *home)[1])


STAIRS = {0xBE, 0xBF, 0xCB, 0xA2, 0xA3}


def floorOf(rom, room):
    """The cells with floor that Link comes to from the room's doorways, without the room's edge and its stairs"""
    from patches.enemydrops import FLOOR_PHYSICS
    at = 0x0CD4 if room >= 0x300 else 0x0BD4
    floor = {(n % 10, n // 10) for n, tile in enumerate(RoomEditor(rom, room).getTileArray()) if rom.banks[8][at + tile] in FLOOR_PHYSICS and tile not in STAIRS}
    todo = []
    for a, b, way, at_a, at_b, _ in DOORWAYS[HOME[room]]:
        for here, end, place in ((a, True, at_a), (b, False, at_b)):
            if here == room:
                for n in (place, place + 1):  # (the first floor behind the door)
                    column = [(8 - k if end else 1 + k, n) if way == "h" else (n, 6 - k if end else 1 + k) for k in range(4)]
                    todo += [cell for cell in column if cell in floor][:1]
    cells = set()
    while todo:
        x, y = todo.pop()
        if (x, y) in floor and (x, y) not in cells and 0 < x < 9 and 0 < y < 7:
            cells.add((x, y))
            todo += (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)
    return cells


def _nearest(floor, x, y):
    """The cell nearest to x, y, with floor around it if there is such a one"""
    around = lambda cell: sum((cell[0] + a, cell[1] + b) in floor for a in (-1, 0, 1) for b in (-1, 0, 1))
    return min(floor, key=lambda cell: (around(cell) < 6, abs(cell[0] - x) + abs(cell[1] - y), cell))


def _goes(rom, entity):
    """Does it leave the room for the fight? Enemies do, and what needs sprites of its own: the boss's take their place"""
    return not rom.banks[3][OPTIONS1 + entity] & EXCLUDED or entityData.SPRITE_DATA[entity] is not None


def _own(rom, room):
    """F_OWN and F_BACK"""
    entities = RoomEditor(rom, room).entities
    back = b"".join(bytes([entity, x * 16 + 8, y * 16 + 16]) for x, y, entity, *_ in entities if entity in COME_BACK)
    assert len(back) <= 6
    return bytes([0x20 if any(rom.banks[3][OPTIONS1 + enemy[2]] & 0x80 for enemy in entities) else 0]) + back


def bossFight(rom, room, boss, item, flag, palettes):
    """An entry of FIGHTS"""
    x, y, entity = BOSS_ENTITIES[boss]
    floor = floorOf(rom, room)
    pixels = lambda cell: (cell[0] * 16 + 8, cell[1] * 16 + 16)
    goes = sum(1 << n for n, enemy in enumerate(RoomEditor(rom, room).entities) if _goes(rom, enemy[2]))
    data = item.to_bytes(2, "little") + flag.to_bytes(2, "little") + _sheets(entity, RoomEditor(rom, room)) + bytes([
        palettes | (0x80 if boss == 5 else 0), DIALOGS[boss], MUSIC_BOSS, entity, *pixels(_nearest(floor, x, y)),
        *pixels(_nearest(floor, 4, 4))]) + goes.to_bytes(2, "little") + bytes(5) + _own(rom, room)
    return data.ljust(32, b"\0")


def _ways(doors, room):
    """The cells just inside of the room's doorways"""
    ways = []
    for a, b, way, at_a, at_b, _ in DOORWAYS[HOME[room]]:
        if room in (a, b) and not doors.walled(HOME[room], room, b if room == a else a):
            at, first = (at_a, True) if room == a else (at_b, False)
            ways += [((8 if first else 1), at + n) if way == "h" else (at + n, 6 if first else 1) for n in (0, 1)]
    return ways


def _placeMini(floor, cells, ways, x, y, needs, taken=None):
    """The one of these cells nearest to x, y with floor around it, not where Link comes in or where the other one is. needs: what has to be floor
    too, from there"""
    around = lambda cell: sum((cell[0] + a, cell[1] + b) in floor for a in (-1, 0, 1) for b in (-1, 0, 1))
    near = lambda cell, others, far: any(abs(cell[0] - a) + abs(cell[1] - b) < far for a, b in others)
    return min(cells, key=lambda cell: (near(cell, [taken] if taken else (), 2), sum((cell[0] + a, cell[1] + b) not in floor for a, b in needs),
                                        near(cell, ways, 3), max(0, 7 - around(cell)), abs(cell[0] - x) + abs(cell[1] - y), cell))


def minibossRoom(rom, room, name):
    """What of him is there all the time"""
    if name == "CUE_BALL":  # he goes round this block
        re = RoomEditor(rom, room)
        warps = [obj for obj in re.objects if isinstance(obj, ObjectWarp)]
        re.objects = [obj for obj in re.objects if obj not in warps] + [
            Object(3, 3, 0x2C), ObjectHorizontal(4, 3, 0x22, 2), Object(6, 3, 0x2B),
            Object(3, 4, 0x2A), ObjectHorizontal(4, 4, 0x21, 2), Object(6, 4, 0x29)] + warps
        re.store(rom)


def minibossFight(rom, room, name, flag, palettes, doors):
    """An entry of FIGHTS, as bossFight"""
    re = RoomEditor(rom, room)
    x0, y0, x1, y1 = FIGHT_ROOMS[room]["floor"]
    cells = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1) if name != "CUE_BALL" or not (3 <= x <= 6 and 3 <= y <= 4)]
    floor, ways = floorOf(rom, room) | set(cells), _ways(doors, room)
    pixels = lambda cell: (cell[0] * 16 + 8, cell[1] * 16 + 16)
    needs = [(1, 0), (2, 0), (2, 1)] if name == "SMASHER" else ()  # (his ball lies there: 06:4521)
    places = []
    for x, y, entity in MINIBOSS_ENTITIES[name]:
        cell = _placeMini(floor, cells, ways, x, y, needs, places[0][1] if places else None)
        places.append((entity, cell))
    (entity, cell), *second = places
    goes = sum(1 << n for n, enemy in enumerate(re.entities) if _goes(rom, enemy[2]))
    left = 8 if name == "AVALAUNCH" else 0  # (he comes 8 pixels further left: patches/enemies.py)
    now = doors.rooms[room] - 1 & 0xFF
    out = bytes([now, rom.banks[0x14][0x0DF1 + (now & 0x0F) * 5 + 2]])  # (as patches/crossed.py has the entrances)
    data = NO_ITEM.to_bytes(2, "little") + flag.to_bytes(2, "little") + _sheets(entity, re) + bytes([
        palettes, TEXTS.get(name, 0), MUSIC_MINIBOSS, entity, pixels(cell)[0] + left, pixels(cell)[1], 0, 0]) + goes.to_bytes(2, "little") + \
        (bytes([second[0][0], *pixels(second[0][1])]) if second else bytes(3)) + out + _own(rom, room)
    return data.ljust(32, b"\0")


def minibossFixes(rom, names, mark_room):
    """What minibosses need outside of their own rooms, once each (more is in patches/enemies.py changeMiniBosses, in every seed)"""
    if "ROLLING_BONES" in names:
        # The bar notes that it is gone by its load order, which is none here: the room's enemies would be, too (his own rooms' marks do without)
        rom.patch(0x06, 0x2F27, ASM("ld hl, $C460"), "1813", fill_nop=True)
    # Those of the dungeons' own miniboss rooms are random in Insane Mode, too. The Grim Creeper and Blaino came back in the Color Dungeon (SetRoomStatus20
    # did not know its map), Avalaunch and the Giant Buzz Blob know no other one: they wrote over other memory (in 0x130 Zols came out of nowhere)
    for bank, addr, old in ((0x18, 0x3FB9, "2100D8F0F65FFAA5DB57F0F7FE1A3005FE06380114197EF62077E0F8C9"), (0x36, 0x1C80, "21E0DDF0F65F5019CBEEC9")):
        rom.patch(bank, addr, old, ASM("""
            ld   a, $%02X
            push af
            ld   hl, $%04X
            ld   a, $%02X
            jp   $3FF5          ; FarCall37
        """ % (bank, mark_room, BANK)), fill_nop=True)


def addBossFights(rom, world_setup, first_flag=LAST):
    """After patches/doors.py and patches/pots.py; the room's enemies have to be in it"""
    from patches import bank3e
    if not world_setup.doors.fights:
        return
    fights = [(room, boss) for room, boss in sorted(world_setup.doors.fights.items()) if BOSS_ENTITIES.get(boss, True)]  # (3 and 6: patches/sidefights.py)
    code = CODE
    for name, value in (("POT_SESSION_", bank3e.POT_SESSION), ("FIGHTS_", FIGHTS), ("ROOMS_", ROOMS), ("PALETTES_", PALETTES)):
        code = code.replace(name, "$%04X" % value)
    for name, value in (("DOORS_BANK_", banks.DOORS), ("LOST_BANK_", banks.LOST_CHECKS), ("BANK_", BANK), ("ORDER_", SECOND_ORDER)):
        code = code.replace(name, "$%02X" % value)
    labels = {}
    code, bank = binascii.unhexlify(ASM(code, 0x4000, labels)), rom.banks[BANK]
    assert not any(bank) and len(code) <= SIGN_ADDR - 0x4000 and len(fights) <= MOST
    bank[:len(code)] = code
    bosses = {boss for _, boss in fights}
    palettes = {boss: _palettes(rom, boss) for boss in bosses}
    sets = sorted(set(palettes.values()))  # (most minibosses share one)
    assert len(sets) <= 16
    for n, colors in enumerate(sets):
        bank[PALETTES - 0x4000 + n * 16:PALETTES - 0x4000 + n * 16 + 16] = colors
    items = {room: item for room, _, item in bossItems(world_setup)}
    assert firstItem(world_setup) + len(items) <= first_flag - len(fights) + 1, "too many pots and enemies with a check"
    for n, (room, boss) in enumerate(fights):
        at = FIGHTS - 0x4000 + n * 32
        if room in items:
            bank[at:at + 32] = bossFight(rom, room, boss, items[room], first_flag - n, sets.index(palettes[boss]))
        else:
            minibossRoom(rom, room, boss)
            bank[at:at + 32] = minibossFight(rom, room, boss, first_flag - n, sets.index(palettes[boss]), world_setup.doors)
        bank[ROOMS - 0x4000 + room - 0x100] = n + 1
    bank[SIGN_ADDR - 0x4000:SIGN_ADDR - 0x4000 + len(SIGN)] = SIGN

    minibossFixes(rom, bosses, next(addr for name, addr in labels.items() if name.upper() == "MARKROOM"))

    # No item on stairs: Link would be gone before he has it (patches/lostchecks.py KINDS, indoors and the Color Dungeon: he walks there, no more)
    from patches import lostchecks
    for page in (1, 2):
        for tile in STAIRS:
            at = lostchecks.KINDS - 0x4000 + page * 0x100 + tile
            rom.banks[banks.LOST_CHECKS][at] = max(1, rom.banks[banks.LOST_CHECKS][at])

    # Each frame, before the room's event: the stub of patches/doors.py (02:6240) calls this instead of its own code, in every room
    from patches import doors
    stub = bytes.fromhex("FA8AC1A7C4%02X%02XFA8EC1C93E02F52100403E%02XC3F53F" % ((doors.STUB_ADDR + 11) & 0xFF, doors.STUB_ADDR + 11 >> 8, banks.DOORS))
    at = doors.STUB_ADDR - 0x4000
    assert bytes(rom.banks[2][at:at + len(stub)]) == stub
    rom.banks[2][at:at + len(stub)] = bytes.fromhex("00000000CD") + stub[5:18] + bytes([BANK]) + stub[19:]

    if 5 in bosses:
        # Facade's tiles fly out of the floor of his room and leave another one (04:5628): not in other rooms
        # (two of the ways to 04:5628 do the same: one is enough, and there is room for the question)
        rom.patch(0x04, 0x1566, "C32356", ASM("jp $561C"))
        for at, old, new in ((0x160C, "181A", "1813"), (0x1613, "1813", "180C"), (0x161A, "180C", "1805")):  # (to change)
            rom.patch(0x04, at, old, new)
        rom.patch(0x04, 0x161C, "11F7553E0D180511F3553E0DE0D7D5", ASM("""
            ld   de, $55F3
            ld   a, $0D
        change:
            ldh  [$FFD7], a
            ld   a, [$C190]     ; (STATE)
            cp   $30
            ret  z
            push de
        """), fill_nop=True)
    if 4 in bosses:
        for room in [room for room, boss in fights if boss == 4]:  # the tiles of the Slime Eel's holes in the walls (as changeBosses)
            rom.banks[0x20][0x2EB3 + room - 0x100] = 0x06

    # A boss does not load in a room that has something done (03:48BE, with boss souls patches/bank3e.asm/bosssoulcheck.asm): here he does
    init = bytes.fromhex("F0F8E6302803C38D3F")
    if bytes(rom.banks[3][0x08BE:0x08BE + len(init)]) == init:
        rom.patch(0x03, LOAD_STUB - 0x4000, "00" * 11, ASM("""
            ldh  a, [$FFF8]     ; hRoomStatus
            and  $30
            ret  z
            ld   a, [$C190]     ; (STATE)
            cp   $30
            ret
        """))
        rom.patch(0x03, 0x08BE, init.hex(), ASM("call $%04X" % LOAD_STUB) + bytes.fromhex("2804C38D3F00").hex().encode())


def hasFights(rom):
    return len(rom.banks) > BANK and bytes(rom.banks[BANK][SIGN_ADDR - 0x4000:SIGN_ADDR - 0x4000 + len(SIGN)]) == SIGN


def readBossFights(rom):
    """{room: the boss}, from a ROM"""
    if not hasFights(rom):
        return {}
    bank, numbers = rom.banks[BANK], {place[2]: boss for boss, place in BOSS_ENTITIES.items() if isinstance(boss, int) and place}
    numbers.update({places[0][2]: name for name, places in MINIBOSS_ENTITIES.items() if not name.startswith("NIGHTMARE")})
    return {0x100 + n: numbers[bank[FIGHTS - 0x4000 + (fight - 1) * 32 + 11]] for n, fight in enumerate(bank[ROOMS - 0x4000:ROOMS - 0x4000 + 0x300]) if fight}
