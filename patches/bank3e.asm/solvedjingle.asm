SolvedJingleMain:
    ; MarkTriggerAsResolved (00:0C71, patches/core.py quietSolvedRooms): no jingle when Link comes back to a solved room:
    ; its event is done, or all its enemies were dead already. Else as in the game: the jingle unless wC19D
    ldh  a, [$FFF8]         ; hRoomStatus: the event done before
    and  $10
    ret  nz
    ld   a, [$C18E]         ; wRoomEvent: a kill-all trigger
    and  $1F
    dec  a
    jr   nz, .own
    ld   a, [$DBB5]         ; wKillCount: the room's enemies killed this visit
    and  a
    jr   nz, .own
    ld   a, [$C113]         ; wEnemyWasKilled: any enemy (and the ones it split into)
    and  a
    ret  z
.own:
    ld   a, [$C19D]         ; the game's own reason (wC19D)
    and  a
    ret  nz
    ld   a, $02             ; JINGLE_PUZZLE_SOLVED
    ldh  [$FFF2], a         ; hJingle
    ret
