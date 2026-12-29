; Layered hearts: the STAT interrupt that colors the bar (patches/hearts.py). HeartsTick copies it to WRAM bank 4 at $DC00.
;
; Way in: the game's handler (00:0388) gets to 00:03FC with registers saved and WRAM bank 1 on. 00:005B jumps to Entry with
; WRAM bank 4 on, b = wGameplayType. Way out: 00:0043, which turns WRAM bank 1 on again.
; Never switch ROM banks here: the interrupt can come while the game is reading one.
;
; The bar is the window's first 16 lines, from T = WY (128 in the world, 0 in the inventory). Its hearts use color sets 6 and 7:
; line T-2     put the bar's colors in, in the HBlanks of lines T-1 and T. (Starting at T-1 was a line too late)
; line T+14    put the room's back. Line 28 for a bar at the top, as the game has an effect on line 16
; line 143     put the room's back for the world's bar, before the VBlank: the LoZR core reads the colors there
; line 145     in the VBlank: put the room's back if still needed and write SCX again (the core reads the colors then).
;              For a bar at the top, put the bar's in
;
; SAVE holds the room's sets 6 and 7 as the game last copied them (hearts.py PalSave). Reading them from the hardware is not safe:
; the game can change them any time, and in mode 3 they read as $FF.

EXIT    := $0043

    db   $4C, $5A       ; (HeartsTick: the code is here. hearts.py puts a sum of the code in its place)

Entry:
    ld   a, b
    cp   $0B
    jr   z, .bar
    cp   $0C
    jr   z, .bar
    sub  $06            ; the save screen, the map: the room fades out first, with its bar, until all is white
    cp   $02
    jr   nc, .off
    ld   a, [BAR_ON]
    and  a
    jr   z, .off
    ld   a, [SAVE + 6]
    and  $1F
    cp   $1F
    jr   nz, .on
.off:
    xor  a
    ld   [BAR_ON], a
    ldh  a, [$FFFF]     ; elsewhere: off (HeartsTick turns it on again)
    and  $FD
    ldh  [$FFFF], a
    xor  a
    ldh  [$FF43], a     ; (what the game's handler does here)
    jp   EXIT
.bar:
    ld   a, 1
    ld   [BAR_ON], a
.on:
    ldh  a, [$FF40]     ; (the screen turned off since the interrupt came)
    bit  7, a
    jp   z, EXIT
    push bc
    call Stat
    pop  bc
    jp   EXIT

Stat:
    ldh  a, [$FF4A]
    ld   d, a           ; d = T
    ldh  a, [$FF45]
    ld   e, a           ; e = this interrupt's line
    cp   145
    jr   z, .vblank
    ld   a, [SWAPPED]
    and  a
    jr   nz, .back
    ; the bar's colours (line T-2, for T-1's HBlank)
    ld   a, d
    cp   130            ; (the bar out of sight)
    jr   nc, .atVBlank
    sub  2
    cp   e
    jr   nz, .atVBlank
.before:
    ldh  a, [$FF44]
    inc  a
    cp   d
    jr   c, .before
    call SwapIn
.end:
    ; The line to put the room's colors back: T+14, 28 for a bar at the top, 145 for the world's
    ld   a, d
    cp   2
    ld   a, 28
    jr   c, .setLine
    ld   a, d
    add  14
    cp   142
    jr   c, .setLine
    inc  a              ; the world's: after its last line (T+15), before the VBlank
    cp   144
    jr   nc, .atVBlank
.setLine:
    ldh  [$FF45], a
    ret
.atVBlank:
    ld   a, 145
    jr   .setLine

.back:
    ; the room's colours back, after this line
    call SwapOut
    ldh  a, [$FF44]     ; (this interrupt came late, past line 145: that line's work now)
    cp   145
    jr   c, .atVBlank

.vblank:
    call SwapOut
    call Fade
    call Ground
    ldh  a, [$FF43]     ; SCX again, as it is: the LoZR core takes the room's colours at SCX writes (per-room BG,
    ldh  [$FF43], a     ; command 8), and the game's VBlank handler wrote it while the bar's were in
    ld   a, d
    cp   2
    jr   nc, .lower
    call SwapIn         ; a bar at the top: now
    jr   .end
.lower:
    cp   130
    jr   nc, .atVBlank
    sub  2
    jr   .setLine

SwapIn:
    ; the bar's colours (from the next HBlank, or now in the VBlank)
    ld   a, 1
    ld   [SWAPPED], a
    ld   hl, HeartColors
    jp   Copy16

Fade:
    ; HeartColors, faded like the game's own. While the screen fades (wTransitionSequenceCounter 0-3) the room's black
    ; (SAVE: set 6, color 3) tells how far. Only when that changed. Keeps d
    ld   hl, SAVE + 6
    ld   a, [hl+]
    ld   c, a
    and  $1F
    ld   b, a
    ld   a, [hl]
    or   $80
    and  c
    inc  a
    jr   z, .level
    ld   a, [$C16B]
    cp   4
    jr   c, .level
    ld   b, 0
.level:
    ld   hl, LEVEL
    ld   a, [hl]
    cp   b
    ret  z
    ld   [hl], b
    jr   nc, .colors
    set  7, b           ; lighter than before: out
.colors:
    push de
    ld   hl, HeartChannels
    ld   de, HeartColors
.color:
    ld   a, [hl+]       ; red
    call Channel
    ld   c, a
    ld   a, [hl+]       ; green
    call Channel
    rrca
    rrca
    rrca
    ld   [GREEN], a
    and  $E0
    or   c
    ld   [de], a
    inc  de
    ld   a, [hl+]       ; blue
    call Channel
    add  a, a
    add  a, a
    ld   c, a
    ld   a, [GREEN]
    and  $03
    or   c
    ld   [de], a
    inc  de
    ld   a, LOW(HeartColors + 16)
    cp   e
    jr   nz, .color
    pop  de
    ret

Ground:
    ; behind the hearts: what the bar has behind the rest (GROUND, not read from the hardware, like SAVE)
    ld   a, [GROUND]
    ld   [HeartColors], a
    ld   [HeartColors + 8], a
    ld   a, [GROUND + 1]
    ld   [HeartColors + 1], a
    ld   [HeartColors + 9], a
    ret

Channel:
    ; a, at the level b (bit 7: that much lighter, else that at least). Keeps b
    bit  7, b
    jr   z, .least
    add  a, b
    and  $7F
    cp   32
    ret  c
    ld   a, 31
    ret
.least:
    cp   b
    ret  nc
    ld   a, b
    ret

SwapOut:
    ; the room's colours back (SAVE), unless the game put its own since (then nothing). Carry: SAVE went back
    ld   a, [SWAPPED]
    and  a
    ret  z
    xor  a
    ld   [SWAPPED], a
    call WaitAccess
    ld   hl, HeartColors + 2
    ld   a, $32         ; set 6, colour 1
    ldh  [$FF68], a
    ldh  a, [$FF69]
    cp   [hl]
    jr   nz, .theirs
    inc  hl
    ld   a, $33
    ldh  [$FF68], a
    ldh  a, [$FF69]
    cp   [hl]
    jr   nz, .theirs
    ld   hl, SAVE
    call Copy16
    scf
    ret
.theirs:
    and  a
    ret

Copy16:
    ; hl -> colour sets 6 and 7: 10 bytes in an HBlank, 6 in the next (or all now, in the VBlank)
    call WaitAccess
    ld   a, $80 | $30
    ldh  [$FF68], a     ; BCPS: set 6, colour 0, then on
    ld   c, $69
    COPY10
    call WaitAccess
    COPY6
    ret

WaitAccess:
    ; the start of the next HBlank, or now in the VBlank (the colours can be read and written then)
    ldh  a, [$FF44]
    cp   144
    ret  nc
    ldh  a, [$FF41]
    and  $03
    cp   $03
    jr   nz, WaitAccess
.hblank:
    ldh  a, [$FF41]
    and  $03
    jr   nz, .hblank
    ret

HeartColors:
    ; set 6: blue, set 7: gold (colour 0 the bar's: Ground; 3 black, like the red hearts' set 2)
    dw   $47FF, BLUE_LIGHT, BLUE_DARK, $0000
    dw   $47FF, GOLD_LIGHT, GOLD_DARK, $0000
HeartChannels:          ; the same, red, green, blue
    db   HEART_CHANNELS
SAVE:
    ds   16
GROUND:                 ; set 1's colour 0 (the room's, or the inventory's), as SAVE (PalSave)
    ds   2
SWAPPED:
    db   $00
LEVEL:                  ; Fade: HeartColors are faded this far
    db   $00
GREEN:
    db   $00
BAR_ON:                 ; the bar is on the screen
    db   $00
