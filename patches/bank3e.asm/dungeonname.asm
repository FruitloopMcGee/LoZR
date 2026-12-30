; rst 8 $2B, from OpenDungeonNameDialog (01:61EE): show a dungeon's name only the first time in a save.
; A bit per map in the saved status of two unused rooms: $1DF (maps 0-7), $22F (maps 8-9). With rooms of our own Link is in
; those (patches/ownrooms.py): then two that the Color Dungeon does not have
DungeonNameOnce:
    ld   a, [$C11C]             ; wLinkMotionState (as the game: only with Link free)
    and  a
    ret  nz
    ld   a, [$C17B]             ; wFreeMovementMode
    and  a
    ret  nz
    ldh  a, [hDungeonNow]       ; the map
#IF OWN_ROOMS
    ld   hl, $DDF8
#ELSE
    ld   hl, $D9DF
#ENDIF
    cp   $08
    jr   c, .bit
#IF OWN_ROOMS
    ld   hl, $DDF9
#ELSE
    ld   hl, $DA2F
#ENDIF
    sub  $08
.bit:
    ld   d, $01
    and  a
    jr   z, .mask
.shift:
    sla  d
    dec  a
    jr   nz, .shift
.mask:
    ld   a, [hl]
    and  d
    ret  nz
    ld   a, [hl]
    or   d
    ld   [hl], a
    ldh  a, [hDungeonNow]
    add  $56
    jp   $2385                  ; OpenDialogInTable0
