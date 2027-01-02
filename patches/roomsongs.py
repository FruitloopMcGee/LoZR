"""Songs that Link plays himself: with the directions, and with whichever of A and B the ocarina is not on. Five notes: D5, F5, A5, B5, D6.

In a room of the room builder a tile (roomdraw.py SONG) wants one: he brings up the ocarina there (rule R, roomrules.py). Anywhere else he does so with the fourth choice in
the ocarina's menu, or as long as he knows no song. The world waits, and so does the music. The code is in the bank of patches/roompieces.py and goes on with its names. What each bank's own code calls: addHooks"""
import roomdraw
from patches import banks, pickups
from assembler import ASM

NOTES = "BDRLU"                                  # from the lowest: the button, down, right, left, up
MOST = 4                                         # songs in a room
STATE = 0xB580                                   # save memory, free: 32 bytes, then the songs of this screen, 10 bytes each (and $FF)
WAVE, FREQUENCIES = (0x1F, 0x171C), (0x21, 0x44, 0x6B, 0x7B, 0x90)  # the sound of the game's ocarina (16 bytes. Bank $1F, WaveSfx 9), and how high each is (+ $700): 131072 / (2048 - that) Hz
ARROW_UP, ARROW_RIGHT, NOTE = pickups.NUMBER_TILE, pickups.NUMBER_TILE + 2, 0x0E  # sprites: two of ours, in the place of the number over his head (Arrows), the game's note
START, FRAME, MENU, HELPER_CODE = 0x4012, 0x4015, 0x4018, 0x401B  # where the bank's code begins
HELPER = 0x4C                                    # an entity that the game does not have: it draws the notes (each one has space for 24 sprites)

UP = """
    ........ ........ ........ ...11... ..1221.. .122221. 12222221 12222221
    11122111 ..1221.. ..1221.. ..1221.. ..1111.. ........ ........ ........
"""
RIGHT = """
    ........ ........ ........ ........ ...111.. ...1221. 11112221 12222221
    12222221 11112221 ...1221. ...111.. ........ ........ ........ ........
"""

CONSTANTS = """
S_MODE      := $%(songs)04X            ; $51: he plays, $52: a short sound first, $53: the tile plays, $54: that was it
S_COUNT     := S_MODE + 1       ; how many notes are there, and these (8)
S_NOTES     := S_MODE + 2
S_TIME      := S_MODE + 10
S_HELD      := S_MODE + 11      ; the button of the note that sounds, 0: none. And how long it fades out
S_FADE      := S_MODE + 12
S_NEXT      := S_MODE + 13      ; the tile's next note
S_SUNG      := S_MODE + 14      ; not 0: it has played in this room
S_WON       := S_MODE + 15      ; the bit of the song
S_BACK      := S_MODE + 16      ; not 0: he holds the ocarina: it is his turn after the tile
S_ON        := S_MODE + 17      ; the cell of the tile he stood on last
S_LETTER    := S_MODE + 18      ; 0: A plays the lowest note, 1: B
S_OUT       := S_MODE + 20      ; the music fades out: so many frames more
S_AT        := S_MODE + 22      ; (two) where the helper is on the screen
HELPER      := $%(helper)02X
S_MUSIC     := S_MODE + 21      ; wActiveMusicIndex: which music waits
S_NOTE      := S_MODE + 24      ; the last note, and how far a stick bends it: 0 (half a step lower) to $20 (higher), $10: not
S_BEND      := S_MODE + 25
S_BIG       := S_MODE + 19      ; not 0: the notes are drawn big (the helper did so just now)
SONGS       := S_MODE + $20     ; each: its tile's cell, how many notes (+ $80: the tile plays it first), 8 notes
SONG        := $%(song)02X
GAMES_BANK  := $%(games)02X
"""

CODE_ASM = """
; ---- Songs. What UseOcarina does (bank 2)
SongStart:
    push bc
    call $27D0
    xor  a
    ld   [S_MODE], a
    ld   [S_COUNT], a
    ld   [S_HELD], a
    ld   [S_FADE], a
    ld   b, $52
    call OnSong
    jr   c, .plays
    ld   b, $51
    ld   a, [$DB4A]             ; wSelectedSongIndex
    cp   $03
    jr   z, .plays
    ld   a, [$DB49]             ; wOcarinaSongFlags
    and  $07
    jr   nz, .asEver
.plays:
    ld   a, b
    ld   [S_MODE], a
    sub  $52                    ; (without the short sound: that he pressed the button for this does not end it)
    jr   z, .time
    ld   a, $04
.time:
    ld   [S_TIME], a
    xor  a
    inc  a
    ld   [S_BACK], a
    ld   a, $80
    ld   [$C166], a             ; wLinkPlayingOcarinaCountdown
    call SongButtons
    ld   a, e
    cp   $10
    ld   a, $00
    jr   z, .isA
    inc  a
.isA:
    ld   [S_LETTER], a
    call Starts
    pop  bc
    ret
.asEver:                        ; one of the game's songs: how long he plays, WAVE_SFX_OCARINA_...
    ld   a, [$DB4A]
    ld   bc, $DC09
    and  a
    jr   z, .song
    ld   bc, $D00B
    dec  a
    jr   z, .song
    ld   bc, $BB0A
.song:
    ld   a, b
    ld   [$C166], a
    ld   a, c
    ldh  [$FFF3], a
    pop  bc
    ret

; -> carry: he is on such a tile, with a song that is not played yet. hl: behind its cell in SONGS, b: its bit. Else keeps b
OnSong:
#IF ROOM_PIECES
    ldh  a, [$%(own_map)04X]
    cp   $%(drawn_map)02X
    ccf
    ret  nc
    push bc
    call Here
    ld   c, a
    ld   hl, SONGS
    ld   b, $10
.song:
    ld   a, [hl+]
    cp   $FF
    jr   z, .none
    cp   c
    jr   nz, .next
    ld   a, [V_MEET]
    and  b
    jr   z, .found
.next:
    push bc
    ld   bc, $0009
    add  hl, bc
    pop  bc
    sla  b
    jr   nc, .song
.none:
    pop  bc
    and  a
    ret
.found:
    pop  af
    ld   c, b
    ld   b, a
    ld   a, c
    ld   [S_WON], a
    scf
    ret
#ELSE
    and  a
    ret
#ENDIF

; The world stops, and the music fades out first
Starts:
    ld   a, $0E
    ld   [S_OUT], a
    xor  a                      ; (the save memory can have anything there)
    ld   [S_BIG], a
    ld   [S_NOTE], a
    ld   a, [$DBAF]             ; wCurrentBank: the game's routine comes back to it
    push af
    ld   a, $%(bank)02X
    ld   [$DBAF], a
    push bc
    ld   bc, $0000
    ld   a, HELPER
    call $3B86                  ; SpawnNewEntity_trampoline: de
    pop  bc
    pop  hl                     ; (h: that bank. The carry stays)
    ld   a, h
    ld   [$DBAF], a
    jr   c, SmallArrows         ; (no space: the small ones)
    push de
    call HasPictures            ; (another core)
    call nz, SmallArrows
    pop  de
    ld   hl, $C200              ; in the upper left corner
    add  hl, de
    ld   [hl], $08
    ld   hl, $C210
    add  hl, de
    ld   [hl], $10
    ret

; The small arrows' pictures. (The number comes back by itself: patches/pickups.py)
SmallArrows:
    push bc
    xor  a
    ld   [$%(number_in)04X], a
    ld   hl, .pictures
    ld   de, $%(small_at)04X
    ld   b, 32
.copy:
    di
    ld   a, $01
    ldh  [$FF4F], a             ; rVBK
.wait:
    ldh  a, [$FF41]             ; rSTAT: not while the LCD reads the VRAM
    and  $02
    jr   nz, .wait
    ld   a, [hl+]
    ld   [de], a
    inc  de
    ld   a, [hl+]
    ld   [de], a
    inc  de
    xor  a
    ldh  [$FF4F], a
    ei
    dec  b
    jr   nz, .copy
    pop  bc
    ret
.pictures:
    db   %(small)s

; The helper. c: which entity it is
SongHelper:
    call $27D0
    ld   a, [$C166]
    and  a
    jr   z, .gone
    ld   a, [S_MODE]
    sub  $51
    cp   $04
    jr   nc, .gone
    push bc
    xor  a
    ldh  [$FFF1], a             ; hActiveEntitySpriteVariant, hActiveEntityFlipAttribute
    ldh  [$FFED], a
    ldh  a, [$FFEE]
    ld   [S_AT], a
    ldh  a, [$FFEC]
    ld   [S_AT + 1], a
    call BigNotes
    pop  bc
    ret
.gone:
    ld   hl, $C280              ; wEntitiesStatusTable
    ld   b, $00
    add  hl, bc
    ld   [hl], b
    ret

#IF MINIGAMES
; -> carry: a minigame has sprites of its own now (patches/minigamecode.py), a: where (high byte). Keeps hl
GamePictures:
    push hl
    ld   hl, $%(game_shown)04X
    ld   a, [hl]
    and  a
    jr   z, .none
    dec  [hl]
    ld   a, [$DBA5]             ; (the save memory can have anything there)
    and  a
    jr   z, .none
    ldh  a, [$FFF7]
    cp   $10
    jr   nz, .none
    dec  hl
    ld   a, [hl]
    pop  hl
    scf
    ret
.none:
    pop  hl
    xor  a
    ret
#ENDIF

; -> carry: the round buttons are needed now, a: where (high byte). Keeps hl
SongPictures:
    ld   a, [$C166]
    and  a
    ret  z
    ld   a, [S_MODE]
    sub  $51
    cp   $04
    ret  nc
    ld   a, [S_BIG]
    and  a
    ret  z
    push bc
    ld   a, [S_LETTER]          ; for A or for B, with each picture of the thief
    ld   b, a
    add  a, a
    add  a, b
    add  a, HIGH(PART_SETS) + 10
    ld   b, a
#IF ROOM_PIECES
    ld   a, [V_STUCK]
    and  a
    ld   a, $02
    jr   nz, .withThief
    ld   a, [V_TLEFT]
    rra
    rra
    rra
    and  $01
.withThief:
    add  a, b
    ld   b, a
#ENDIF
    ld   a, b
    pop  bc
    scf
    ret

; It goes on fading. -> z: that is done
FadesOut:
    ld   hl, S_OUT
    ld   a, [hl]
    and  a
    ret  z
    dec  [hl]
    jr   z, Quiet
    rra
    jr   c, .not
    ldh  a, [$FFA9]             ; hVolumeRight, hVolumeLeft
    and  a
    jr   z, .right
    dec  a
    ldh  [$FFA9], a
.right:
    ldh  a, [$FFAA]
    and  a
    jr   z, .not
    sub  $10
    ldh  [$FFAA], a
.not:
    or   $01
    ret

; The music waits, where it is
Quiet:
    ld   a, [$D369]             ; wActiveMusicIndex: 0: none goes on
    ld   [S_MUSIC], a
    xor  a
    ld   [$D369], a
    ldh  [$FFA8], a             ; hMusicFadeOutTimer, hMusicFadeInTimer
    ldh  [$FFAB], a
    ld   hl, $D31F              ; wMusicChannel1.loopCounter, ...: the sound is not the music's
    ld   de, $0010
    ld   a, $04
.channel:
    set  7, [hl]
    add  hl, de
    dec  a
    jr   nz, .channel
    xor  a
    ldh  [$FF12], a             ; rNR12, rNR22, rNR42
    ldh  [$FF17], a
    ldh  [$FF21], a
    ldh  [$FF1A], a             ; rNR30
    ld   hl, .wave              ; the ocarina
    ld   c, $30
.byte:
    ld   a, [hl+]
    ldh  [c], a
    inc  c
    ld   a, c
    cp   $40
    jr   nz, .byte
    ld   a, $07                 ; (as loud as ever, for him)
    ldh  [$FFA9], a
    ld   a, $70
    ldh  [$FFAA], a
    or   a
    ret
.wave:
    db   %(wave)s

; It goes on, and fades in
Loud:
    ld   a, [S_OUT]             ; (it was not that far yet)
    and  a
    jr   nz, .in
    ld   a, [$D369]             ; (something else may have begun)
    and  a
    jr   nz, .other
    ld   a, [S_MUSIC]
    ld   [$D369], a
.other:
    xor  a
    ldh  [$FFA9], a
    ldh  [$FFAA], a
    ld   hl, $D31F
    ld   de, $0010
    ld   a, $04
.channel:
    res  7, [hl]
    add  hl, de
    dec  a
    jr   nz, .channel
    xor  a
    ldh  [$FF17], a
    ldh  [$FF1A], a
    inc  a
    ld   [$D3E7], a             ; (with its own sound again)
.in:
    xor  a
    ld   [S_OUT], a
    ld   a, $38
    ldh  [$FFAB], a             ; hMusicFadeInTimer
    ret

; a: a note (0-4)
SongSound:
    ld   [S_NOTE], a
    call Stick
    call High
    ld   a, $80
    ldh  [$FF1A], a
    xor  a
    ldh  [$FF1B], a
    ld   a, $20
    ldh  [$FF1C], a
    ld   a, d
    ldh  [$FF1D], a
    ld   a, $C7                 ; (a second at most)
    ldh  [$FF1E], a
    ld   a, $80                 ; (as in the game: the same on channel 2, very low)
    ldh  [$FF16], a
    ld   a, $20
    ldh  [$FF17], a
    ld   a, d
    ldh  [$FF18], a
    ld   a, $C7
    ldh  [$FF19], a
    xor  a
    ld   [S_FADE], a
    ret

; Where the analog sticks are, if he plays (LoZR core: FF79. It polls them only as long as this asks) -> [S_BEND]
Stick:
    ld   a, [S_MODE]
    cp   $51
    jr   nz, .middle
    ldh  a, [$FF79]
    cp   $21
    jr   c, .set
.middle:
    ld   a, $10
.set:
    ld   [S_BEND], a
    ret

; -> d: how high the note is now
High:
    ld   a, [S_NOTE]
    ld   hl, .high
    ld   de, 33
.note:
    and  a
    jr   z, .bend
    add  hl, de
    dec  a
    jr   .note
.bend:
    ld   a, [S_BEND]
    ld   e, a
    add  hl, de
    ld   d, [hl]
    ret
.high:
    db   %(high)s

; In each frame as he plays: the note that sounds goes with the stick
Bends:
    ld   a, [S_MODE]
    cp   $51
    ret  nz
    ld   a, [S_BEND]
    ld   b, a
    call Stick
    cp   b
    ret  z
    call High
    ld   a, d
    ldh  [$FF1D], a
    ldh  [$FF18], a
    ret

; The sound fades out
Fades:
    ld   hl, S_FADE
    ld   a, [hl]
    and  a
    ret  z
    dec  [hl]
    ld   b, $40
    cp   $08
    jr   nc, .set
    ld   b, $60
    cp   $02
    jr   nc, .set
    ld   b, $00
.set:
    ld   a, b
    ldh  [$FF1C], a
    xor  a
    ldh  [$FF17], a
    ret

; While he plays, in each frame, in any room (bank 2, LinkPlayingOcarinaHandler) -> [$FFD7]: not 0: it is this way
SongFrame:
    push bc
    call $27D0
    xor  a
    ldh  [$FFD7], a
    ld   a, [S_MODE]
    sub  $51
    cp   $04
    jp   nc, .not
    ldh  [$FFD8], a
    ld   a, $01
    ldh  [$FFD7], a
    inc  a
    ldh  [$FFA1], a             ; hLinkInteractiveMotionBlocked
    ld   [$C111], a             ; (2) nobody else moves (wC1A8, in the next frame)
    xor  a
    ldh  [$FFA6], a             ; hAnimatedTilesFrameCount
    ld   a, $80
    ld   [$C166], a
    call $178E                  ; ClearLinkPositionIncrement
    call $0CAF                  ; ResetSpinAttack
    call Fades
    call Bends
    ld   a, [S_BACK]            ; he holds it: two pictures, another one with each note
    and  a
    jr   z, .stands
    ld   a, [S_COUNT]
    and  $01
    add  a, $75
    ldh  [$FF9D], a             ; hLinkAnimationState
.stands:
    call FadesOut
    jr   nz, .done2
    ld   a, [S_MODE]
    sub  $52
    jr   c, .plays
    jp   z, .first
    dec  a
    jp   z, .tile
    jp   .won
.not:
    pop  bc
    ret
.done2:
.done:
    call ShowNotes
    pop  bc
    ret
.waits:
    dec  [hl]
    jp   .done
.plays:
    ld   hl, S_TIME
    ld   a, [hl]
    and  a
    jr   nz, .waits
    call SongButtons                ; d: that of the ocarina, e: the other one
    ld   a, [$C124]             ; (the room changes, or something else happens to him)
    ld   b, a
    ld   a, [$C11C]
    or   b
    jp   nz, .stops
    ldh  a, [$FFCC]             ; hJoypadState
    ld   b, a
    and  d
    jp   nz, .stops
    ld   c, $00
    ld   a, b
    and  e
    jr   nz, .note
    ld   e, $08                 ; down, right, left, up
    inc  c
    ld   a, b
    and  e
    jr   nz, .note
    ld   e, $01
    inc  c
    ld   a, b
    and  e
    jr   nz, .note
    ld   e, $02
    inc  c
    ld   a, b
    and  e
    jr   nz, .note
    ld   e, $04
    inc  c
    ld   a, b
    and  e
    jr   nz, .note
    ld   hl, S_HELD             ; does he still hold it?
    ld   a, [hl]
    and  a
    jp   z, .done
    ld   b, a
    ldh  a, [$FFCB]             ; hPressedButtonsMask
    and  b
    jp   nz, .done
    ld   [hl], $00
    ld   a, $10
    ld   [S_FADE], a
    jp   .done
.note:
    ld   a, e
    ld   [S_HELD], a
    ld   a, c
    call SongSound
    ld   a, [S_COUNT]
    cp   $08
    jr   c, .space
    ld   a, [S_SUNG]            ; 8 notes, and none of it was right: from the start
    and  a
    jr   z, .from
    call OnSong                 ; (and the tile plays it again)
    jr   nc, .from
    bit  7, [hl]
    jr   z, .from
    xor  a
    ld   [S_COUNT], a
    ld   [S_NEXT], a
    ld   a, $20
    ld   [S_TIME], a
    ld   a, $53
    ld   [S_MODE], a
    ld   a, $1D                 ; JINGLE_WRONG_ANSWER
    ldh  [$FFF2], a
    jp   .done
.from:
    xor  a
.space:
    ld   hl, S_NOTES
    add  a, l
    ld   l, a
    ld   [hl], c
    ld   a, l
    sub  LOW(S_NOTES) - 1
    ld   [S_COUNT], a
    call RightSong
    jp   nc, .done
    ld   a, $54
    ld   [S_MODE], a
    ld   a, $68
    ld   [S_TIME], a
    jp   .done
.stops:
    xor  a
    ld   [S_MODE], a
    ld   [S_HELD], a
    ld   [$C166], a
    ld   [$C167], a
    call Loud
    pop  bc
    ret
.first:                         ; as he brings it up on the tile: three notes, fast
    ld   hl, S_TIME
    ld   a, [hl]
    inc  [hl]
    cp   $00
    ld   b, $01
    jr   z, .quick
    cp   $05
    ld   b, $02
    jr   z, .quick
    cp   $0A
    ld   b, $04
    jr   z, .quick
    cp   $18
    jp   c, .done
    ld   [hl], $00
    ld   a, $51
    ld   [S_MODE], a
    ld   a, $10
    ld   [S_FADE], a
    jp   .done
.quick:
    ld   a, b
    call SongSound
    jp   .done
.tile:                          ; the tile plays it
    ld   hl, S_TIME
    ld   a, [hl]
    and  a
    jr   z, .next
    dec  [hl]
    cp   $07
    jp   nz, .done
    ld   a, $07
    ld   [S_FADE], a
    jp   .done
.next:
    ld   [hl], $14
    call OnSong
    jr   nc, .sung
    ld   a, [hl+]
    and  $7F
    ld   b, a
    ld   a, [S_NEXT]
    cp   b
    jr   nc, .sung
    ld   c, a
    inc  a
    ld   [S_NEXT], a
    ld   [S_COUNT], a
    ld   b, $00
    add  hl, bc
    ld   a, [hl]
    ld   hl, S_NOTES
    add  hl, bc
    ld   [hl], a
    call SongSound
    jp   .done
.sung:
    xor  a
    ld   [S_COUNT], a
    inc  a
    ld   [S_SUNG], a
    ld   a, $51
    ld   [S_MODE], a
    ld   a, [S_BACK]
    and  a
    jp   z, .stops
    jp   .done
.won:
    ld   hl, S_TIME
    ld   a, [hl]
    dec  [hl]
    cp   $58
    jr   nz, .notYet
    ld   a, $10
    ld   [S_FADE], a
.notYet:
    cp   $48
    jr   nz, .later
    ld   a, $02                 ; JINGLE_PUZZLE_SOLVED
    ldh  [$FFF2], a
.later:
    and  a
    jp   nz, .done
    ld   a, [S_WON]
    ld   b, a
    ld   a, [V_MEET]
    or   b
    ld   [V_MEET], a
    jp   .stops

; -> d: the button that the ocarina is on, e: the other one of A and B. (On neither: B puts it away)
SongButtons:
    ld   de, $2010
    ld   a, [$DB00]             ; what B has, what A has
    cp   $09
    ret  z
    ld   a, [$DB01]
    cp   $09
    ret  nz
    ld   de, $1020
    ret

; Are the last notes those of a song of this tile? -> carry
RightSong:
    ld   hl, SONGS
    ld   b, $10
.song:
    ld   a, [hl]
    cp   $FF
    ret  z
    push hl
    push bc
    ld   c, a
    call Here
    cp   c
    jr   nz, .no
    pop  bc
    push bc
    ld   a, [V_MEET]
    and  b
    jr   nz, .no
    inc  hl
    ld   a, [hl+]
    and  $7F
    ld   c, a
    ld   a, [S_COUNT]
    sub  c
    jr   c, .no
    add  a, LOW(S_NOTES)
    ld   e, a
    ld   d, HIGH(S_NOTES)
.same:
    ld   a, [de]
    cp   [hl]
    jr   nz, .no
    inc  hl
    inc  e
    dec  c
    jr   nz, .same
    pop  bc
    pop  hl
    ld   a, b
    ld   [S_WON], a
    scf
    ret
.no:
    pop  bc
    pop  hl
    ld   de, $000A
    add  hl, de
    sla  b
    jr   nc, .song
    and  a
    ret

; The notes as round buttons. With the LoZR core (their pictures are in the ROM: Pictures)
BigNotes:
    ld   a, [S_MODE]
    sub  $51
    cp   $04
    ret  nc
    call HasPictures
    ret  nz
    ld   a, $03
    ld   [S_BIG], a
    call ShowNotes.count
    ret  z
    ld   a, [S_COUNT]           ; the first one's place: they are in the middle above him (there is space for 4 at least)
    ld   b, a
    cp   $04
    jr   nc, .wide
    ld   a, $04
.wide:
    add  a, a
    add  a, a
    add  a, a
    ld   c, a                   ; half of their width
    ldh  a, [$FF98]
    sub  c
    jr   c, .left
    cp   $04
    jr   nc, .notLeft
.left:
    ld   a, $04
.notLeft:
    ld   d, a
    ld   a, c
    add  a, a
    add  a, d
    cp   $9D
    jr   c, .notRight
    ld   a, $9C
    sub  c
    sub  c
    ld   d, a
.notRight:
    ld   a, d
    add  a, $08
    ld   d, a
    ldh  a, [$FF99]
    sub  $14
    cp   $1C
    jr   nc, .above
    add  a, $34
.above:
    ld   e, a
    ld   hl, S_NOTES
.note:
    ld   a, [hl+]
    push hl
    push bc
    push de
    ld   b, a
    add  a, a
    add  a, b
    ld   b, a                   ; 3 pixels for each
    ld   a, e
    sub  b
    ld   e, a
    call .times
    ld   hl, .looks
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    push hl
    ld   a, [S_AT]
    add  a, d
    sub  $08
    ldh  [$FFEE], a
    ld   a, [S_AT + 1]
    add  a, e
    sub  $10
    ldh  [$FFEC], a
    pop  hl
    ld   a, b
    and  a
    jr   nz, .arrow
    ld   a, [S_LETTER]
    and  a
    jr   z, .arrow
    ld   hl, .b
.arrow:
    ld   d, h
    ld   e, l
    call Draw.draw
    pop  de
    ld   a, d
    add  a, $10
    ld   d, a
    pop  bc
    pop  hl
    dec  b
    jr   nz, .note
    ret
.looks:                         ; A, down, right, left, up
    db   $FC, $0B, $FE, $0B
    db   $F6, $49, $F6, $69
    db   $F8, $09, $FA, $09
    db   $FA, $29, $F8, $29
    db   $F6, $09, $F6, $29
.b:
    db   $FC, $08, $FE, $08
.times:                         ; b: 3 for each -> a: 4 for each
    push bc
    ld   a, b
    ld   c, $FF
.third:
    inc  c
    sub  $03
    jr   nc, .third
    ld   a, c
    add  a, b
    pop  bc
    ret

; The notes, above him (or below, if there is no space)
ShowNotes:
    ld   hl, S_BIG
    ld   a, [hl]
    and  a
    jr   z, .small
    dec  [hl]
    ret
.count:                         ; -> z: nothing to show. b: how many
    ld   a, [S_MODE]            ; (it was right: they flash)
    cp   $54
    jr   nz, .all
    ld   a, [S_TIME]
    cpl
    and  $04
    ret  z
.all:
    ld   a, [S_COUNT]
    ld   b, a
    and  a
    ret
.small:
    call .count
    ret  z
    ldh  a, [$FF98]             ; the first one's place
    sub  $24
    jr   nc, .left
    xor  a
.left:
    cp   $08
    jr   nc, .left2
    ld   a, $08
.left2:
    cp   $50
    jr   c, .right
    ld   a, $50
.right:
    ld   c, a
    ldh  a, [$FF99]
    sub  $20
    cp   $20
    jr   nc, .above
    add  a, $3E
.above:
    ld   d, a                   ; (how high the lowest is)
    ld   hl, S_NOTES
.note:
    push bc
    ld   a, [hl+]
    push hl
    push de
    ld   e, a
    add  a, a
    add  a, e                   ; 3 pixels for each
    ld   b, a
    ld   a, d
    sub  b
    ld   d, a                   ; its y
    ld   a, e
    add  a, a
    ld   hl, .looks
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    push hl
    db   $F8, $07               ; ld hl, sp+7 (b: how many are left)
    ld   a, [S_COUNT]
    sub  [hl]
    add  a, a
    add  a, a
    add  a, $10
    ld   l, a
    ld   h, $C0                 ; wOAMBuffer: 8 behind Link
    ld   a, d
    ld   [hl+], a
    ld   a, c
    ld   [hl+], a
    pop  de
    ld   a, [de]
    ld   [hl+], a
    inc  de
    ld   a, [de]
    ld   [hl], a
    pop  de
    pop  hl
    pop  bc
    ld   a, c
    add  a, $0A
    ld   c, a
    dec  b
    jr   nz, .note
    ret
.looks:                         ; the button, down, right, left, up: a sprite, its attributes
    db   $%(note)02X, $03, $%(up)02X, $49, $%(right)02X, $09, $%(right)02X, $29, $%(up)02X, $09

; In each frame of the room: he steps on a tile that plays its song
SongTile:
    call Here
    ld   hl, S_ON
    cp   [hl]
    ret  z
    ld   [hl], a
    ld   b, a
    ldh  a, [$FFA2]
    and  a
    jr   z, .low
    ld   [hl], $FF              ; (not as he jumps)
    ret
.low:
    ld   a, [S_SUNG]
    ld   c, a
    ld   a, [$C166]
    or   c
    ret  nz
    call OnSong
    ret  nc
    bit  7, [hl]
    ret  z
    xor  a
    ld   [S_COUNT], a
    ld   [S_NEXT], a
    ld   [S_BACK], a
    ld   [S_HELD], a
    ld   [S_FADE], a
    ld   a, $0C
    ld   [S_TIME], a
    ld   a, $53
    ld   [S_MODE], a
    ld   a, $80
    ld   [$C166], a
    call SongButtons
    ld   a, e
    cp   $10
    ld   a, $00
    jr   z, .isA
    inc  a
.isA:
    ld   [S_LETTER], a
    jp   Starts

; As the room loads. (Its songs come with its warp tiles)
LoadSongs:
    ld   hl, S_MODE
    ld   b, $20
    xor  a
.none:
    ld   [hl+], a
    dec  b
    jr   nz, .none
    ld   [hl], $FF
    dec  a
    ld   [S_ON], a
    ret

; The ocarina's menu is open (bank $20) -> [$FFD7]: not 0: another song
SongMenu:
    push bc
    xor  a
    ldh  [$FFD7], a
    ldh  a, [$FFCC]
    and  $%(switch)02X
    jr   z, .same
    ld   a, $01
    ldh  [$FFD7], a
.next:
    ld   hl, $DB4A              ; wSelectedSongIndex
    inc  [hl]
    ld   a, [hl]
    cp   $03
    jr   z, .same
    jr   c, .song
    xor  a
    ld   [hl], a
.song:
    ld   b, $04                 ; does he know it?
    and  a
    jr   z, .bit
    srl  b
    dec  a
    jr   z, .bit
    srl  b
.bit:
    ld   a, [$DB49]
    and  b
    jr   z, .next
.same:
    ld   a, [$DB4A]
    and  $03
    swap a
    add  a, $50
    ld   b, a
    ld   hl, $C010              ; the arrow
    ld   de, .arrow
    call .two
    ld   b, $80                 ; the fourth one
    ld   hl, $C08C
    ld   de, .free
    ld   a, $28
    ld   [hl+], a
    ld   a, b
    add  a, $04
    ld   [hl+], a
    ld   a, $%(note)02X
    ld   [hl+], a
    ld   a, $01
    ld   [hl+], a
    call .two
    call .two
    pop  bc
    ret
.two:
    ld   c, $02
.half:
    ld   a, [de]
    inc  de
    ld   [hl+], a
    ld   a, [de]
    inc  de
    add  a, b
    ld   [hl+], a
    ld   a, [de]
    inc  de
    ld   [hl+], a
    ld   a, [de]
    inc  de
    ld   [hl+], a
    dec  c
    jr   nz, .half
    ret
.arrow:
    db   $38, $00, $28, $06, $38, $08, $28, $26
.free:
    db   $28, $00, $20, $00, $28, $08, $20, $00, $38, $00, $20, $00, $38, $08, $20, $00
"""


def buttons():
    """{sprite: its picture}, for A and for B: half an arrow up, the two halves of one to the right, those of the letter"""
    letters = ("...11... ...11... ..1111.. ..1..1.. .11..11. .11..11. .111111. .111111. 11....11 11....11".split(),
               "111111.. 1111111. 11...11. 11...11. 111111.. 1111111. 11...11. 11...11. 1111111. 111111..".split())

    def button(x, y, inside):
        far = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** .5
        return 0 if far > 7.9 else 1 if far > 6.6 or inside(x, y) else 3 if far > 5.4 and x + y < 9 else 2
    up = lambda x, y: 3 <= y < 8 and abs(x - 7.5) <= y - 2.5 or 8 <= y < 12 and abs(x - 7.5) < 2
    draw = lambda inside, left: ["".join(str(button(x, y, inside)) for x in range(left, left + 8)) for y in range(16)]
    right = lambda x, y: up(y, 15 - x)
    found = []
    for letter in letters:
        written = lambda x, y, letter=letter: 4 <= x < 12 and 3 <= y < 13 and letter[y - 3][x - 4] == "1"
        found.append({0xF6: draw(up, 0), 0xF8: draw(right, 0), 0xFA: draw(right, 8), 0xFC: draw(written, 0), 0xFE: draw(written, 8)})
    return found


def _small():
    """The small arrows, up and to the right"""
    rows = [row for art in (UP, RIGHT) for row in art.replace(".", "0").split()]
    return b"".join(bytes(sum((int(c) >> plane & 1) << 7 - x for x, c in enumerate(row)) for plane in (0, 1)) for row in rows)


def _bent():
    """Each note, half a step lower to half a step higher, in 32 parts"""
    return [2048 - round((0x100 - low) * 2 ** -((bend - 16) / 16 / 12)) & 0xFF for low in FREQUENCIES for bend in range(33)]


def names(rom):
    bank, at = WAVE
    return {"songs": STATE, "song": roomdraw.SONG, "games": banks.MINIGAME_SPRITES, "game_shown": 0xB5D0 + 8, "helper": HELPER, "number_in": pickups.NUMBER_IN, "small_at": 0x8000 + ARROW_UP * 16, "small": ", ".join(map(str, _small())), "bank": banks.ROOM_PIECES, "wave": ", ".join(map(str, rom.banks[bank][at:at + 16])), "high": ", ".join(map(str, _bent())), "note": NOTE,
            "up": ARROW_UP, "right": ARROW_RIGHT, "switch": 0x40}


def add(rom):
    """In every seed: he can play anywhere"""
    from patches import roompieces
    if not any(rom.banks[roompieces.BANK]):
        roompieces.addPictures(rom)
    addHooks(rom)


def data(part, cell_of):
    """What a screen has of them (SONGS)"""
    songs = [rule for rule in part.drawing.rules if rule.when == "R"] if part else []
    return b"".join(bytes((cell_of(part.local(rule.cells[0])) if part.has(rule.cells[0]) else 0xFE, len(rule.notes) | rule.sings << 7, *(NOTES.index(note) for note in rule.notes.ljust(8, "B"))))
                    for rule in songs) + b"\xFF"


def addHooks(rom):
    """Where the game uses the ocarina, plays it and shows its menu"""
    from patches import controls
    controls.addFarCall37(rom)

    def put(bank, at, end, code):
        code = bytes.fromhex(ASM(code + """far:
            ld   a, $%02X
            push af
            ld   hl, $%04X
            ld   a, $%02X
            jp   $3FF5
        """ % (bank, {0x421C: FRAME, 0x61A7: MENU}.get(at, START), banks.ROOM_PIECES), at).decode())
        assert at + len(code) <= end
        rom.banks[bank][at & 0x3FFF:end & 0x3FFF] = code.ljust(end - at, b"\0")
    # UseOcarina is a lot shorter then: what LinkPlayingOcarinaHandler needs is in its place
    assert bytes(rom.banks[0x02][0x0211:0x0218]) == bytes.fromhex("FA49DBE6072829"), "the ocarina was changed"
    put(0x02, 0x4211, 0x421C, "")
    put(0x02, 0x421C, 0x424B, """
        call far
        ldh  a, [$FFD7]
        and  a
        ld   a, [$C166]
        ld   hl, $FFA1
        ret  z
        pop  hl
        ret
    """)
    rom.patch(0x02, 0x0A1B, ASM("ld hl, $FFA1"), ASM("call $421C"))  # LinkPlayingOcarinaHandler
    put(0x20, 0x61A7, 0x6214, """
        call far
        ldh  a, [$FFD7]
        and  a
        call nz, $6039
        ret
    """)
    rom.banks[0x20][HELPER * 3:HELPER * 3 + 3] = bytes((HELPER_CODE & 0xFF, HELPER_CODE >> 8, banks.ROOM_PIECES))
    rom.banks[3][HELPER], rom.banks[3][0x02F1 + HELPER] = 0x82, 0x02  # harmless, not one of "all enemies"
