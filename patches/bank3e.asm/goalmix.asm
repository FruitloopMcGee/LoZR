; Mix and match goal (patches/goal.py setMixGoal): each frame, count the goals done. With all of them (GOAL_MIX_ANY: one)
; open the egg, or win right away (GOAL_MIX_WIN). $D9AF, a saved unused room: bit 7: the egg is open, bit 0: the bingo board is done
GoalMixCheck:
    ld   a, [$D9AF]
    bit  7, a
    ret  nz
    push bc
    ld   hl, $4000          ; GoalMixCount (goalmixcount.asm, in its own bank): d goals done, e goals
    ld   a, GOAL_MIX_BANK
    call FarBank
    pop  bc
    ld   a, d
#IF GOAL_MIX_ANY
    and  a
    ret  z
#ELSE
    cp   e
    ret  nz
#ENDIF
#IF GOAL_MIX_WIN
    ; Won: the credits
    xor  a
    ld   [$DB96], a
    inc  a
    ld   [$DB95], a
    ret
#ELSE
    ; The egg opens (as the Ballad would), with the sound of a dungeon opening and a message
    ld   hl, $D9AF
    set  7, [hl]
    ld   hl, $D806
    set  4, [hl]
    ld   a, $23             ; JINGLE_DUNGEON_OPENED
    ldh  [$FFF2], a
    ld   hl, M"The Wind Fish's egg has opened!"
    ld   de, wCustomMessage
    call MessageCopyString
    ld   a, $C9
    jp   OpenDialogInTable0
#ENDIF
