"""The stats of a run, rolling up the screen in the ending like ALttPR's: after Link wakes at sea, before he sits on the raft (the
scene with TIME, DEATH and CHECKS), and the thanks.

Watch (STATS_BANK, called every frame from 00:0091 instead of patches/core.py's timer, which it keeps) compares the game's memory with
the frame before, and counts in the save memory (STATS): as the timer, for one run, whatever is loaded or lost. It looks at one line
of TIMED each frame: the first time that is there, its time is noted.

Roll (ROLL_BANK, from the staff roll's scene, 17:6E6F) draws the rows the script (_script) lists, one by one, below the screen.
"""
import binascii
from assembler import Assembler, ASM
from patches import banks
from patches.checkcount import Checks, addCheckCount
from locations.pot import Pot

STATS = 0xBC00           # save memory: the game uses none after $AC07, LADXR $B000-$B020, LoZR $B300-$BB10
SIGN, MODE, ROLLED, NEXT_TIMED = STATS, STATS + 1, STATS + 2, STATS + 3
LAST = STATS + 0x10      # what the last frame had
COUNTERS = STATS + 0x150  # 3 bytes each
MENU_TIME, MAP_TIME = STATS + 0x60, STATS + 0x68  # 1/32 seconds, then as the timer: seconds, minutes, hours
FOUND = STATS + 0x70     # 3 bytes for each line of TIMED: seconds (bit 7: there is a time), minutes, hours
KILLED = 0xCE5D          # (the game uses none of $C5E0-$CE7F) enemies beaten in this frame
KILL_STUB = 0x009A       # bank 0, after the call of Watch
NAMES = ("ROOMS", "JUMPS", "BONKS", "WARPS", "LOADS", "KILLS", "HURT", "REVIVES", "FALLS", "SWINGS", "RUPEES_FOUND", "RUPEES_SPENT",
         "BOMBS", "ARROWS", "POWDER", "TRAP_HURT", "AMBUSHES", "RUPOORS", "ROBBED", "BOMBS_LOST", "ARROWS_LOST", "POWDER_LOST")
LOST = 0xCE5C            # ... health units Link lost in this frame
LOST_STUB = 0x00A7
FROZEN_TIME, REVERSED_TIME, LOCKED_TIME = STATS + 0x140, STATS + 0x144, STATS + 0x148  # as MENU_TIME
OWED = STATS + 0x14C     # health units the traps are still to take
COUNTER = {name: COUNTERS + n * 3 for n, name in enumerate(NAMES)}

DUNGEONS = {1: "Tail Cave", 2: "Bottle Grotto", 3: "Key Cavern", 4: "Angler Tunnel", 5: "Catfish's Maw", 6: "Face Shrine",
            7: "Eagle's Tower", 8: "Turtle Rock", 0: "Color Dungeon"}
BOSS_FLAGS = {1: (0xD906, 0x20), 2: (0xD92B, 0x20), 3: (0xD95A, 0x20), 4: (0xD966, 0x20), 5: (0xD985, 0x20), 6: (0xD9BC, 0x20),
              7: (0xDA2E, 0x20), 8: (0xDA34, 0x20), 0: (0xDDE1, 0x10)}


def trapConstants():
    """For patches/traps.py, which counts what its traps do"""
    return "".join("%s := $%04X\n" % item for item in (
        ("S_OWED", OWED), ("S_AMBUSHES", COUNTER["AMBUSHES"]), ("S_RUPOORS", COUNTER["RUPOORS"]), ("S_ROBBED", COUNTER["ROBBED"]),
        ("S_SPENT", COUNTER["RUPEES_SPENT"]), ("S_BOMBS_LOST", COUNTER["BOMBS_LOST"]),
        ("S_ARROWS_LOST", COUNTER["ARROWS_LOST"]), ("S_POWDER_LOST", COUNTER["POWDER_LOST"]), ("S_LAST_BOMBS", LAST + 8)))


def _timed():
    """[(name (11 letters fit), icon (trackerData.ICONS), address, mask, at least; address None: the inventory has the item mask)]"""
    has = lambda name, icon, item: (name, icon, None, item, 0)
    level = lambda name, icon, address, count: [("%s %d" % (name, n), icon, address, 0xFF, n) for n in range(1, count + 1)]
    result = level("Sword", "sword", 0xDB4E, 4) + level("Shield", "shield", 0xDB44, 2) + level("Bracelet", "bracelet", 0xDB43, 2)
    result += [has("Bow", "bow", 5), has("Hookshot", "hookshot", 6), has("Magic Rod", "rod", 7), has("Boots", "boots", 8),
               has("Ocarina", "ocarina", 9), has("Feather", "feather", 0x0A), has("Shovel", "shovel", 0x0B),
               has("Powder", "powder", 0x0C), has("Bombs", "bomb", 2), has("Boomerang", "boomerang", 0x0D),
               has("Toadstool", "toadstool", 0x0E), has("Rooster", "rooster", 0x0F),
               ("Flippers", "flippers", 0xDB3E, 0xFF, 1), ("Silver Bow", "silverarrows", 0xDB6D, 4, 4),
               ("Red Mail", "redtunic", 0xDB6D, 1, 1), ("Blue Mail", "bluetunic", 0xDB6D, 2, 2),
               ("Ballad", "song1", 0xDB49, 4, 4), ("Mambo", "song2", 0xDB49, 2, 2), ("Frog Song", "song3", 0xDB49, 1, 1)]
    for n, name in enumerate(("Tail", "Angler", "Face", "Bird", "Slime")):
        result.append((name + " Key", name.lower() + "key", 0xDB11 + n, 0xFF, 1))
    for n, name in enumerate(("Cello", "Conch Horn", "Sea Bell", "Surf Harp", "Marimba", "Triangle", "Organ", "Drum")):
        result.append((name, "instrument%d" % (n + 1), 0xDB65 + n, 2, 2))
    for n, name in enumerate(("Yoshi Doll", "Ribbon", "Dog Food", "Bananas", "Stick", "Honeycomb", "Pineapple", "Hibiscus", "Letter",
                              "Broom", "Fish Hook", "Necklace", "Scale", "Lens")):
        result.append((name, "trade%d" % (n + 1), 0xDB40 if n < 8 else 0xDB7F, 1 << n % 8, 1 << n % 8))
    for n in DUNGEONS:
        result.append(("Boss %d" % n if n else "Color Boss", "heartcontainer", BOSS_FLAGS[n][0], BOSS_FLAGS[n][1], BOSS_FLAGS[n][1]))
    return result


TIMED = _timed()


def setConstants():
    import assembler
    assembler.const("RUN_STATS_BANK", banks.RUN_STATS)


assert FOUND + 3 * len(TIMED) <= FROZEN_TIME and COUNTERS + 3 * len(NAMES) <= STATS + 0x200 and len(TIMED) < 0x100

WATCH = """
    jp   Watch                  ; $4000 every frame
    jp   Clear                  ; $4003 a new run
    jp   AllTimed               ; $4006

Watch:
    ld   a, [$DB95]             ; wGameplayType
    dec  a
    ret  z                      ; the ending: everything stops
    call $27D0                  ; EnableSRAM
    ld   a, [SIGN]
    cp   $5A
    call nz, Clear
    xor  a
    ld   [ROLLED], a
    ld   hl, $FF0F              ; the timer: 32 a second
    bit  2, [hl]
    jr   z, .noTick
    res  2, [hl]
    ld   hl, $B000
    call Tick
    ld   a, [$DB95]
    ld   hl, MENU_TIME
    cp   $0C                    ; GAMEPLAY_INVENTORY
    jr   z, .also
    ld   hl, MAP_TIME
    cp   $07                    ; GAMEPLAY_WORLD_MAP
    jr   z, .also
TRAP_TIMES
    jr   .noTick
.also:
    call Tick
.noTick:
    ld   a, [$DB95]
    cp   $06                    ; the title and the file screens: what is loaded after them is no change
    jr   c, .outside
    cp   $0B                    ; GAMEPLAY_WORLD
    ret  nz
    ld   a, [$DB96]
    cp   $07
    ret  nz
    ld   a, [MODE]              ; 1: as the frame before, 0: a file was loaded, 2: a new run
    dec  a
    jr   z, Compare
    inc  a
    ld   hl, LOADS
    call z, Count
    ld   a, $01
    ld   [MODE], a
    xor  a
    ld   [KILLED], a
    ld   [LOST], a
    jp   Remember
.outside:
    ld   a, [MODE]
    dec  a
    ret  nz
    ld   [MODE], a
    ret

; hl: 1/32 seconds, then seconds, minutes, hours (BCD)
Tick:
    ld   a, [hl]
    inc  a
    cp   $20
    ld   [hl], a
    ret  nz
    xor  a
    ldi  [hl], a
.next:
    ld   a, [hl]
    inc  a
    daa
    ld   [hl], a
    cp   $60
    ret  nz
    xor  a
    ldi  [hl], a
    jr   .next

Clear:
    call $27D0
    ld   hl, STATS
.byte:
    xor  a
    ldi  [hl], a
    ld   a, h
    cp   HIGH(STATS) + 2
    jr   nz, .byte
    ld   a, $5A
    ld   [SIGN], a
    ld   a, $02
    ld   [MODE], a
    ret

; hl: a counter: one more
Count:
    inc  [hl]
    ret  nz
    inc  hl
    inc  [hl]
    ret  nz
    inc  hl
    inc  [hl]
    ret

; hl: a counter: de more
CountMany:
    ld   a, [hl]
    add  a, e
    ldi  [hl], a
    ld   a, [hl]
    adc  a, d
    ldi  [hl], a
    ret  nc
    inc  [hl]
    ret

Compare:
    ld   a, [KILLED]
    and  a
    jr   z, .noKill
    ld   e, a
    ld   d, $00
    xor  a
    ld   [KILLED], a
    ld   hl, KILLS
    call CountMany
.noKill:
    ld   hl, LAST               ; another room
    ldh  a, [$FFF6]
    cp   [hl]
    jr   nz, .room
    inc  hl
    ldh  a, [$FFF7]
    cp   [hl]
    jr   nz, .room
    inc  hl
    ld   a, [$DBA5]
    cp   [hl]
    jr   z, .sameRoom
.room:
    ld   hl, ROOMS
    call Count
.sameRoom:
    ld   a, [$D360]             ; the jingle this frame starts (1F:7F80 took it from hJingle just before)
    ld   hl, JUMPS
    cp   $0D                    ; JINGLE_FEATHER_JUMP
    call z, Count
    ld   a, [$D360]
    ld   hl, WARPS
    cp   $2C                    ; JINGLE_MANBO_WARP
    call z, Count
    ld   a, [$D360]
    cp   $0B                    ; JINGLE_STRONG_BUMP, while he ran
    jr   nz, .noBonk
    ld   a, [LAST + 3]
    and  a
    ld   hl, BONKS
    call nz, Count
.noBonk:
    ld   hl, LAST + 4           ; the sword starts to swing
    ld   a, [$C137]
    and  a
    jr   z, .noSwing
    ld   a, [hl]
    and  a
    ld   hl, SWINGS
    call z, Count
.noSwing:
    ld   a, [$C11C]             ; wLinkMotionState: he falls
    cp   $06
    jr   nz, .noFall
    ld   a, [LAST + 5]
    cp   $06
    ld   hl, FALLS
    call nz, Count
.noFall:
    ld   a, [LOST]              ; the health he lost, first what the traps are to take
    and  a
    jr   z, .hurtDone
    ld   e, a
    ld   d, $00
    ld   hl, HURT
    call CountMany
    ld   hl, OWED
    ld   a, [LOST]
    ld   e, a
    ld   a, [hl]
    sub  e
    jr   nc, .traps
    ld   e, [hl]
    xor  a
.traps:
    ld   [hl], a
    ld   hl, TRAP_HURT
    call CountMany
    xor  a
    ld   [LOST], a
.hurtDone:
    ld   a, [$DB94]             ; wSubtractHealthBuffer: nothing more to take (all of it, or he died)
    and  a
    jr   nz, .owing
    ld   [OWED], a
.owing:
    ld   de, LAST + 7
    ld   hl, REVIVES
    ld   a, [$DB3F]
    call Less
    ld   de, LAST + 8
    ld   hl, BOMBS
    ld   a, [$DB4D]
    call Less
    ld   de, LAST + 9
    ld   hl, ARROWS
    ld   a, [$DB45]
    call Less
    ld   de, LAST + 10
    ld   hl, POWDER
    ld   a, [$DB4C]
    call Less
    ld   hl, LAST + 11          ; the rupees
    ld   a, [$DB5D]
    cp   [hl]
    jr   nz, .rupees
    inc  hl
    ld   a, [$DB5E]
    cp   [hl]
    jr   z, .rupeesDone
.rupees:
    ld   a, [LAST + 11]
    ld   d, a
    ld   a, [LAST + 12]
    ld   e, a
    call Binary
    push hl
    ld   a, [$DB5D]
    ld   d, a
    ld   a, [$DB5E]
    ld   e, a
    call Binary
    pop  de                     ; hl: now, de: before
    ld   a, l
    sub  e
    ld   c, a
    ld   a, h
    sbc  a, d
    ld   b, a
    jr   c, .spent
    ld   d, b
    ld   e, c
    ld   hl, RUPEES_FOUND
    call CountMany
    jr   .rupeesDone
.spent:
    xor  a
    sub  c
    ld   e, a
    ld   a, $00
    sbc  a, b
    ld   d, a
    ld   hl, RUPEES_SPENT
    call CountMany
.rupeesDone:
    ld   a, [NEXT_TIMED]
    ld   c, a
    inc  a
    cp   TIMED_COUNT
    jr   c, .timed
    xor  a
.timed:
    ld   [NEXT_TIMED], a
    call Timed
Remember:
    ld   hl, LAST
    ldh  a, [$FFF6]
    ldi  [hl], a
    ldh  a, [$FFF7]
    ldi  [hl], a
    ld   a, [$DBA5]
    ldi  [hl], a
    ld   a, [$C14A]             ; wIsRunningWithPegasusBoots
    ldi  [hl], a
    ld   a, [$C137]
    ldi  [hl], a
    ld   a, [$C11C]
    ldi  [hl], a
    inc  hl
    ld   a, [$DB3F]
    ldi  [hl], a
    ld   a, [$DB4D]
    ldi  [hl], a
    ld   a, [$DB45]
    ldi  [hl], a
    ld   a, [$DB4C]
    ldi  [hl], a
    ld   a, [$DB5D]
    ldi  [hl], a
    ld   a, [$DB5E]
    ld   [hl], a
    ret

; a: how many there are now, de: where the frame before's are, hl: counts one if there are less
Less:
    ld   b, a
    ld   a, [de]
    cp   b
    ret  z
    ret  c
    jp   Count

; de: 4 digits (BCD). hl: the number
Binary:
    ld   hl, $0000
    ld   a, d
    call .digits
    ld   a, e
.digits:
    ld   c, a
    swap a
    call .digit
    ld   a, c
.digit:
    and  $0F
    push de
    add  hl, hl                 ; times 10
    ld   d, h
    ld   e, l
    add  hl, hl
    add  hl, hl
    add  hl, de
    pop  de
    add  a, l
    ld   l, a
    ret  nc
    inc  h
    ret

; c: a line of TIMED: its time, if it has none yet and it is there now. Keeps c
Timed:
    ld   b, $00
    ld   hl, FOUND
    add  hl, bc
    add  hl, bc
    add  hl, bc
    bit  7, [hl]
    ret  nz
    push hl
    ld   hl, Table
    add  hl, bc
    add  hl, bc
    add  hl, bc
    add  hl, bc
    ldi  a, [hl]
    ld   e, a
    ldi  a, [hl]
    ld   d, a
    ldi  a, [hl]
    ld   b, a
    ld   a, [hl]
    and  a
    jr   z, .inventory
    ld   h, a
    ld   a, [de]
    and  b
    cp   h
    pop  hl
    ret  c
.there:
    ld   a, [$B001]
    or   $80
    ldi  [hl], a
    ld   a, [$B002]
    ldi  [hl], a
    ld   a, [$B003]
    ld   [hl], a
    ret
.inventory:
    ld   hl, $DB00
    ld   e, $10
.slot:
    ldi  a, [hl]
    cp   b
    jr   z, .has
    dec  e
    jr   nz, .slot
    pop  hl
    ret
.has:
    pop  hl
    jr   .there

AllTimed:
    call $27D0
    ld   c, $00
.line:
    call Timed
    inc  c
    ld   a, c
    cp   TIMED_COUNT
    jr   c, .line
    ret

Table:
"""


TRAP_TIMES = """
    cp   $0B                    ; the traps' time goes by as in patches/traps.py TrapJoypad: in the world, no text open
    jr   nz, .noTick
    ld   a, [$C19F]
    and  a
    jr   nz, .noTick
    ld   a, [$B900]             ; T_FREEZE, T_INVERT, T_LOCK
    and  a
    ld   hl, FROZEN_TIME
    call nz, Tick
    ld   a, [$B901]
    and  a
    ld   hl, REVERSED_TIME
    call nz, Tick
    ld   a, [$B902]
    and  a
    ld   hl, LOCKED_TIME
    call nz, Tick
"""

ROLL = """
R_SCROLL := $CD00               ; pixels rolled (2 bytes)
R_NEXT   := $CD02               ; the next row to draw (2)
R_AT     := $CD04               ; where the script is (2)
R_BLANK  := $CD06               ; empty rows still to come
R_ITEM   := $CD07               ; the line of R_ORDER being drawn, its half
R_HALF   := $CD08
R_COUNT  := $CD09               ; how many lines R_ORDER has
R_END    := $CD0A               ; the script is over: frames left
R_LCDC   := $CD0B
R_ENDS   := $CD0C
R_PART   := $CD0D               ; of a pixel
R_BCD    := $CD10               ; 4 bytes, and 3 of a number
R_NUMBER := $CD14
R_ORDER  := $CD20               ; the lines of TIMED with a time, the first one first

R_CELLS  := $CD68               ; 12 cells (half a tile each: 0-9, 10 a colon, 11 a slash, 12 nothing) that end in column 18

TILES_OUT := $D601              ; wDrawCommand, wDrawCommandVRAM1
ATTRS_OUT := $DC91

; every frame of the staff roll's scene, until ROLLED is 2
Roll:
    ld   a, [ROLLED]
    and  a
    jp   z, Start
    ld   a, [R_ENDS]
    and  a
    jr   nz, .last
    ldh  a, [$FFCB]             ; hPressedButtonsMask: any of them is held: 8 times as fast
    and  a
    ld   c, $04
    jr   nz, .move
    ld   hl, R_PART
    ld   a, [hl]
    add  a, 115                 ; 0.45 pixels a frame
    ld   [hl], a
    ret  nc
    ld   c, $01
.move:
    ld   hl, R_SCROLL
    ld   a, [hl]
    add  a, c
    ldi  [hl], a
    ldh  [$FF97], a             ; hBaseScrollY
    jr   nc, .noCarry
    inc  [hl]
.noCarry:
    ld   a, [R_SCROLL]          ; the row that comes in at the bottom
    ld   l, a
    ld   a, [R_SCROLL + 1]
    ld   h, a
    ld   a, l
    and  $F8
    ld   l, a
    srl  h
    rr   l
    srl  h
    rr   l
    srl  h
    rr   l
    ld   de, 19
    add  hl, de                 ; one more than what shows
    ld   a, [R_NEXT]
    ld   e, a
    ld   a, [R_NEXT + 1]
    ld   d, a
    ld   a, l
    sub  e
    ld   a, h
    sbc  a, d
    ret  c                      ; (R_NEXT is still further down)
    ld   a, [R_END]
    and  a
    jp   z, Row
    ld   [R_ENDS], a
    ret
.last:                          ; the last rows stay: 6 seconds, or until a button is pressed
    dec  a
    ld   [R_ENDS], a
    jr   z, Finish
    ldh  a, [$FFCC]             ; hJoypadState: just pressed
    and  a
    ret  z
Finish:
    xor  a
    ldh  [$FF40], a
    call Wipe
    xor  a
    ldh  [$FF97], a
    ld   [$D00E], a             ; wCreditsSubscene
    ld   a, [R_LCDC]
    ld   [$D6FD], a
    ldh  [$FF40], a
    ld   a, $02
    ld   [ROLLED], a
    ret

; both maps' tiles and attributes: 0
Wipe:
    ld   a, $01
    ldh  [$FF4F], a
    call .map
    xor  a
    ldh  [$FF4F], a
.map:
    ld   hl, $9800
.byte:
    xor  a
    ldi  [hl], a
    ld   a, h
    cp   $A0
    jr   nz, .byte
    ret

Start:
    ld   a, $01
    ld   [ROLLED], a
    xor  a
    ldh  [$FF40], a
    ldh  [$FF96], a
    ldh  [$FF97], a
    ld   [$C155], a             ; (no shaking)
    ld   [$C156], a
    ld   [$C1BF], a             ; wScrollXOffset
    call Wipe
    ld   hl, Letters
    ld   de, $8000
    ld   bc, LETTERS_SIZE
    call Copy
    ld   a, $01
    ldh  [$FF4F], a
    ld   hl, Pairs
    ld   de, $8000
    ld   bc, PAIRS_SIZE
    call Copy
    xor  a
    ldh  [$FF4F], a
    ld   hl, Colors
    ld   de, $DC10              ; wBGPal1
    ld   bc, $0040
    call Copy
    xor  a
    ld   [$DDD3], a             ; wPalettePartialCopyColorIndexStart
    ld   a, $20
    ld   [$DDD4], a
    ld   a, $01
    ld   [$DDD1], a             ; wPaletteDataFlags
    ld   hl, R_SCROLL
    ld   c, $20
    xor  a
.clear:
    ldi  [hl], a
    dec  c
    jr   nz, .clear
    ld   a, [$D6FD]             ; wLCDControl
    ld   [R_LCDC], a
    ld   a, 18
    ld   [R_NEXT], a
    ld   a, LOW(Script)
    ld   [R_AT], a
    ld   a, HIGH(Script)
    ld   [R_AT + 1], a
    ld   hl, $4006              ; AllTimed: what the last moments gave
    ld   a, STATS_BANK
    call Far
    call Sort
    ld   a, $91
    ld   [$D6FD], a
    ldh  [$FF40], a
    ret

; hl in bank a, then back here. bc and de as they are
Far:
    ld   [R_NUMBER], a
    ld   a, ROLL_BANK
    push af
    ld   a, [R_NUMBER]
    jp   $3FF5

Copy:
    ldi  a, [hl]
    ld   [de], a
    inc  de
    dec  bc
    ld   a, b
    or   c
    jr   nz, Copy
    ret

; R_ORDER: each line with a time goes before the first one that is later
Sort:
    ld   c, $00
.line:
    ld   a, c
    call TimeOf
    bit  7, [hl]
    jr   z, .next
    ld   b, $00                 ; its place
.look:
    ld   a, [R_COUNT]
    cp   b
    jr   z, .here
    ld   hl, R_ORDER
    ld   e, b
    ld   d, $00
    add  hl, de
    ld   a, [hl]
    call Later
    jr   c, .here
    inc  b
    jr   .look
.here:                          ; the ones from there move on
    ld   a, [R_COUNT]
    ld   e, a
    ld   d, $00
    ld   hl, R_ORDER
    add  hl, de
    sub  b
    jr   z, .put
    ld   e, a
.shift:
    dec  hl
    ldi  a, [hl]
    ld   [hl], a
    dec  hl
    dec  e
    jr   nz, .shift
.put:
    ld   [hl], c
    ld   hl, R_COUNT
    inc  [hl]
.next:
    inc  c
    ld   a, c
    cp   TIMED_COUNT
    jr   c, .line
    ret

; a: a line of TIMED. hl: its time (seconds, minutes, hours)
TimeOf:
    ld   e, a
    ld   d, $00
    ld   hl, FOUND
    add  hl, de
    add  hl, de
    add  hl, de
    ret

; carry: line a is later than line c. Keeps bc
Later:
    push bc
    push af
    ld   a, c
    call TimeOf
    ld   d, h
    ld   e, l
    pop  af
    push de
    call TimeOf
    pop  de                     ; de: c's, hl: a's
    ld   b, $03
    and  a
.byte:
    ld   a, [de]
    inc  de
    ld   c, a
    ldi  a, [hl]
    push af
    pop  af
    call .less
    dec  b
    jr   nz, .byte
    pop  bc
    ret
.less:                          ; carry: c - a - carry (a: hl's byte)
    push hl
    ld   h, a
    ld   a, c
    sbc  a, h
    pop  hl
    ret

; The next row: into the draw commands the game runs in the next VBlank
Row:
    ld   a, [R_NEXT]
    ld   e, a
    and  $1F
    swap a
    ld   l, a
    and  $0F
    ld   h, a
    ld   a, l
    and  $F0
    ld   l, a
    add  hl, hl                 ; 32 a row
    ld   de, $9800
    add  hl, de
    ld   a, h
    ld   [TILES_OUT], a
    ld   [ATTRS_OUT], a
    ld   a, l
    ld   [TILES_OUT + 1], a
    ld   [ATTRS_OUT + 1], a
    ld   a, 19                  ; (20 bytes)
    ld   [TILES_OUT + 2], a
    ld   [ATTRS_OUT + 2], a
    xor  a
    ld   [TILES_OUT + 23], a
    ld   [ATTRS_OUT + 23], a
    ld   hl, R_NEXT
    inc  [hl]
    jr   nz, .counted
    inc  hl
    inc  [hl]
.counted:
    ld   a, [R_BLANK]
    and  a
    jp   z, RowScript
    dec  a
    ld   [R_BLANK], a
Empty:
    ld   hl, TILES_OUT + 3
    call .fill
    ld   hl, ATTRS_OUT + 3
.fill:
    ld   c, 20
    xor  a
.byte:
    ldi  [hl], a
    dec  c
    jr   nz, .byte
    ret

RowScript:
    ld   a, [R_AT]
    ld   l, a
    ld   a, [R_AT + 1]
    ld   h, a
    ldi  a, [hl]
    dec  a
    jr   z, .blanks
    dec  a
    jr   z, .text
    dec  a
    jr   z, .field
    dec  a
    jr   z, .items
    ld   a, 255                 ; the end
    ld   [R_END], a
    jr   Empty
.blanks:
    ldi  a, [hl]
    dec  a
    ld   [R_BLANK], a
    call .at
    jr   Empty
.text:
    call .letters
.at:
    ld   a, l
    ld   [R_AT], a
    ld   a, h
    ld   [R_AT + 1], a
    ret
.field:                         ; 20 tiles, then the kind, how many digits (of all the checks), 2 bytes
    call .letters
    ldi  a, [hl]
    ld   b, a
    ldi  a, [hl]
    ld   c, a
    ldi  a, [hl]
    ld   e, a
    ldi  a, [hl]
    ld   d, a
    call .at
    jp   Field
.letters:                       ; 20 tiles: palette 0
    push hl
    call Empty
    pop  hl
    ld   de, TILES_OUT + 3
    jr   .part
.part:
    ld   c, 20
.byte:
    ldi  a, [hl]
    ld   [de], a
    inc  de
    dec  c
    jr   nz, .byte
    ret

.items:                         ; 3 rows each: the picture in all of them, in the middle one the name and the time
    ld   a, [R_COUNT]
    ld   e, a
    ld   a, [R_ITEM]
    cp   e
    jr   c, .item
    call .at                    ; all of them: what comes next
    jp   RowScript
.item:
    push af
    call Empty
    pop  af
    ld   b, a
    ld   hl, R_ORDER
    ld   e, a
    ld   d, $00
    add  hl, de
    ld   e, [hl]
    push de                     ; the line of TIMED
    ld   l, e
    ld   h, $00
    add  hl, hl                 ; 16 bytes each: the picture, its attributes, the name
    add  hl, hl
    add  hl, hl
    add  hl, hl
    ld   de, Items
    add  hl, de
    ldi  a, [hl]
    ld   c, a
    ldi  a, [hl]
    ld   [ATTRS_OUT + 3 + 1], a
    ld   [ATTRS_OUT + 3 + 2], a
    push hl                     ; (its name)
    ; the picture's 2 tiles of this row: into the 6 of its place (of 8: what left at the top is no longer there)
    ld   a, b
    and  $07
    ld   b, a
    add  a, a
    add  a, b
    ld   b, a                   ; 3 pairs of tiles each
    ld   a, [R_HALF]
    add  a, b
    add  a, a
    add  a, ICON_TILES
    ld   [TILES_OUT + 3 + 1], a
    inc  a
    ld   [TILES_OUT + 3 + 2], a
    dec  a
    ld   l, a
    ld   h, $08                 ; $8000 + 16 a tile
    add  hl, hl
    add  hl, hl
    add  hl, hl
    add  hl, hl
    ld   a, h
    ld   [TILES_OUT + 23], a
    ld   a, l
    ld   [TILES_OUT + 24], a
    ld   a, 31
    ld   [TILES_OUT + 25], a
    xor  a
    ld   [TILES_OUT + 26 + 32], a
    ld   l, c                   ; the picture: 96 bytes
    ld   h, $00
    ld   d, h
    ld   e, l
    add  hl, hl
    add  hl, de
    ld   a, [R_HALF]
    ld   e, a
    ld   d, $00
    add  hl, de
    add  hl, hl
    add  hl, hl
    add  hl, hl
    add  hl, hl
    add  hl, hl
    ld   de, Icons
    add  hl, de
    ld   de, TILES_OUT + 26
    ld   c, 32
    call .byte
    pop  hl
    ld   a, [R_HALF]
    inc  a
    ld   [R_HALF], a
    cp   $02
    jr   z, .middle
    pop  de
    cp   $03
    ret  nz
    xor  a
    ld   [R_HALF], a
    ld   hl, R_ITEM
    inc  [hl]
    ret
.middle:
    ld   de, TILES_OUT + 3 + 4
    ld   c, 11
    call .byte
    pop  de
    ld   a, e
    call TimeOf
    ld   d, h
    ld   e, l
    ld   b, 1

; What a row shows that the run decides: b: the kind, c: how many digits (of all the checks), de: where it is
Field:
    ld   hl, R_CELLS
    ld   a, 12
.clear:
    ldi  [hl], a
    bit  2, l                   ; ($CD68-$CD73)
    jr   z, .clear
    bit  4, l
    jr   z, .clear
    dec  hl
    dec  b
    jr   z, .time
    dec  b
    jp   z, .number
    dec  b
    jp   z, .hearts
    dec  b
    jp   z, .digits
    dec  b
    jp   z, .byte
    dec  b
    jp   z, .checks
    dec  b
    jp   z, .pair
    ; yes or no
    ld   a, [de]
    and  a
    ld   de, No
    jr   z, .word
    ld   de, Yes
.word:
    ld   hl, TILES_OUT + 3 + 18
.letter:
    ld   a, [de]
    and  a
    ret  z
    ldd  [hl], a
    inc  de
    jr   .letter

.time:                          ; seconds, minutes, hours
    ld   a, [de]
    and  $7F
    call .two
    inc  de
    ld   a, [de]
    call .two
    inc  de
    ld   a, [de]
    ld   b, a
    and  $0F
    ldd  [hl], a
    ld   a, b
    swap a
    and  $0F
    jr   z, .show
    ldd  [hl], a
    jr   .show
.two:
    ld   b, a
    and  $0F
    ldd  [hl], a
    ld   a, b
    swap a
    and  $0F
    ldd  [hl], a
    ld   a, 10
    ldd  [hl], a
    ret

.show:                          ; the cells, two a tile (of VRAM bank 1), from the right
    ld   hl, R_CELLS + 11
    ld   de, TILES_OUT + 3 + 18
.tile:
    ldd  a, [hl]
    ld   c, a
    ldd  a, [hl]
    ld   b, a
    cp   12
    jr   nz, .some
    cp   c
    ret  z                      ; both empty: the rest too
.some:
    add  a, a                   ; 13 * b + c
    add  a, b
    add  a, a
    add  a, a
    add  a, b
    add  a, c
    ld   [de], a
    push hl
    ld   hl, ATTRS_OUT - TILES_OUT
    add  hl, de
    ld   [hl], $08
    pop  hl
    dec  de
    ld   a, l
    cp   LOW(R_CELLS) - 1
    jr   nz, .tile
    ret

.byte:                          ; 1 byte
    ld   a, [de]
    inc  a                      ; ($FF: the golden leaves, once Kanalet's lord was paid: 06:40B8)
    jr   nz, .leaves
    ld   a, 6
.leaves:
    dec  a
    ld   [R_NUMBER], a
    xor  a
    ld   [R_NUMBER + 1], a
    ld   [R_NUMBER + 2], a
    jr   .decimal
.pair:                          ; 1 byte of BCD
    ld   a, [de]
    ld   [R_BCD], a
    xor  a
    jr   .high
.digits:                        ; 2 bytes of BCD, the low one first
    ld   a, [de]
    ld   [R_BCD], a
    inc  de
    ld   a, [de]
.high:
    ld   [R_BCD + 1], a
    xor  a
    ld   [R_BCD + 2], a
    ld   [R_BCD + 3], a
    jr   .write
.number:                        ; 3 bytes
    call .take
    jr   .decimal
.hearts:                        ; 3 bytes, 8 a heart
    call .take
    ld   c, $03
.eighth:
    ld   a, [R_NUMBER + 2]
    srl  a
    ld   [R_NUMBER + 2], a
    ld   a, [R_NUMBER + 1]
    rra
    ld   [R_NUMBER + 1], a
    ld   a, [R_NUMBER]
    rra
    ld   [R_NUMBER], a
    dec  c
    jr   nz, .eighth
.decimal:                       ; R_NUMBER to R_BCD
    xor  a
    ld   [R_BCD], a
    ld   [R_BCD + 1], a
    ld   [R_BCD + 2], a
    ld   [R_BCD + 3], a
    push hl
    ld   c, 24
.bit:
    ld   hl, R_NUMBER
    sla  [hl]
    inc  hl
    rl   [hl]
    inc  hl
    rl   [hl]
    ld   hl, R_BCD
    ld   b, $04
.double:
    ld   a, [hl]
    adc  a, a
    daa
    ldi  [hl], a
    dec  b
    jr   nz, .double
    dec  c
    jr   nz, .bit
    pop  hl
.write:                         ; R_BCD, from the last digit
    ld   a, [R_BCD]
    and  $0F
    ldd  [hl], a
    push hl
    ld   c, $04
.shift:                         ; one digit less
    ld   hl, R_BCD + 3
    and  a
    rr   [hl]
    dec  hl
    rr   [hl]
    dec  hl
    rr   [hl]
    dec  hl
    rr   [hl]
    dec  c
    jr   nz, .shift
    ldi  a, [hl]
    or   [hl]
    inc  hl
    or   [hl]
    inc  hl
    or   [hl]
    pop  hl
    jr   nz, .write
    jp   .show
.take:
    push hl
    ld   hl, R_NUMBER
    ld   c, $03
.taken:
    ld   a, [de]
    inc  de
    ldi  [hl], a
    dec  c
    jr   nz, .taken
    pop  hl
    ret

.checks:                        ; list e of patches/checkcount.py: "done/all", the slashes of a section (c digits) below each other
    push hl
    push bc
    ld   b, 0
    ld   d, 11
    ld   hl, $4000
    ld   a, COUNT_BANK
    call Far
    ld   b, $00
    ld   hl, $DEDA              ; wCountText
    add  hl, bc
    ld   d, h
    ld   e, l
    pop  bc
    ld   b, c
    pop  hl
.all:                           ; the last digits
    dec  de
    ld   a, [de]
    cp   11
    jr   z, .slash
    ldd  [hl], a
    dec  b
    jr   .all
.slash:
    ld   a, b
    and  a
    jr   z, .done
    dec  b
    ld   a, 12
    ldd  [hl], a
    jr   .slash
.done:
    ld   a, 11
.digit:                         ; the slash, then the digits before it
    ldd  [hl], a
    ld   a, e
    cp   $DA
    jp   z, .show
    dec  de
    ld   a, [de]
    jr   .digit
"""

# 5 x 7 pixels each: a row a number (bit 4: the left one)
FONT = {
    " ": "00000000000000", "!": "04040404000004", '"': "0A0A0A00000000", "#": "0A0A1F0A1F0A0A", "$": "040F140E051E04", "%": "18190204081303",
    "&": "0C12140815120D", "'": "0C040800000000", "(": "02040808080402", ")": "08040202020408", "*": "0004150E150400", "+": "0004041F040400",
    ",": "000000000C0408", "-": "0000001F000000", ".": "00000000000C0C", "/": "00010204081000", "0": "0E11131519110E", "1": "040C040404040E",
    "2": "0E11010204081F", "3": "1F02040201110E", "4": "02060A121F0202", "5": "1F101E0101110E", "6": "0608101E11110E", "7": "1F010204080808",
    "8": "0E11110E11110E", "9": "0E11110F01020C", ":": "000C0C000C0C00", ";": "000C0C000C0408", "<": "02040810080402", "=": "00001F001F0000",
    ">": "08040201020408", "?": "0E110102040004", "@": "0E11010D15150E", "A": "0E11111F111111", "B": "1E11111E11111E", "C": "0E11101010110E",
    "D": "1E11111111111E", "E": "1F10101E10101F", "F": "1F10101E101010", "G": "0E11101711110F", "H": "1111111F111111", "I": "0E04040404040E",
    "J": "0702020202120C", "K": "11121418141211", "L": "1010101010101F", "M": "111B1515111111", "N": "11111915131111", "O": "0E11111111110E",
    "P": "1E11111E101010", "Q": "0E11111115120D", "R": "1E11111E141211", "S": "0F10100E01011E", "T": "1F040404040404", "U": "1111111111110E",
    "V": "11111111110A04", "W": "1111111515150A", "X": "11110A040A1111", "Y": "11110A04040404", "Z": "1F01020408101F", "[": "0E08080808080E",
    "\\": "00100804020100", "]": "0E02020202020E", "^": "040A1100000000", "_": "0000000000001F", "`": "08040200000000", "a": "00000E010F110F",
    "b": "10101E1111111E", "c": "00000E1010110E", "d": "01010F1111110F", "e": "00000E111F100E", "f": "0609081C080808", "g": "000F11110F010E",
    "h": "10101619111111", "i": "04000C0404040E", "j": "0200060202120C", "k": "10101214181412", "l": "0C04040404040E", "m": "00001A15151111",
    "n": "00001619111111", "o": "00000E1111110E", "p": "00001E111E1010", "q": "00000D130F0101", "r": "00001619101010", "s": "00000E100E011E",
    "t": "08081C08080906", "u": "0000111111130D", "v": "00001111110A04", "w": "0000111115150A"[:14], "x": "0000110A040A11", "y": "000011110F010E",
    "z": "00001F0204081F", "{": "02040408040402", "|": "04040404040404", "}": "08040402040408", "~": "00000815020000",
}
FONT["w"] = "0000111115150A"
# The numbers are half as wide: 3 x 7 pixels, a row a digit (bit 2: the left one). As the cells of the roll: a colon, a slash, nothing
NUMBERS = ("2555552", "2622227", "6112447", "6112116", "5557111", "7446116", "3446552", "7112222", "2552552", "2553116",
           "0220220", "1122244", "0000000")
SKY, INK, GOLD, WHITE = (24, 72, 160), (0, 16, 56), (255, 216, 72), (255, 255, 255)
ICON_PALETTE = {0: 1, 1: 2, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7}  # of a sprite's (trackerData.ICONS): 0 is the letters'
ICON_TILES = 0xD0        # 8 pictures of 6 tiles


def _tile(pixels, left=0, top=0):
    return bytes(sum((pixels[top + y][left + x] >> plane & 1) << (7 - x) for x in range(8)) for y in range(8) for plane in (0, 1))


def _drawn(rows, wide, color, at, pixels):
    """Color it with a shadow (1)"""
    for value, d in ((1, 1), (color, 0)):
        for y, row in enumerate(rows):
            for x in range(wide):
                if row >> (wide - 1 - x) & 1:
                    pixels[y + d][at + x + d] = value


class Letters:
    """The letters the roll uses, a tile each: white (color 3) or yellow (2)"""
    def __init__(self):
        self.tiles, self.numbers = bytearray(16), {(" ", 0): 0}
        rule = [[0] * 8 for _ in range(8)]
        rule[1], rule[2] = [2] * 8, [1] * 8
        self.rule = self._add(rule)

    def _add(self, pixels):
        self.tiles += _tile(pixels)
        assert len(self.tiles) <= ICON_TILES * 16
        return len(self.tiles) // 16 - 1

    def get(self, c, yellow):
        if c not in FONT:
            c = "?"
        key = (c, 0 if c == " " else 2 if yellow else 3)
        if key not in self.numbers:
            pixels = [[0] * 9 for _ in range(9)]
            _drawn(bytes.fromhex(FONT[c]), 5, key[1], 1, pixels)
            self.numbers[key] = self._add(pixels)
        return self.numbers[key]

    def text(self, text, yellow=False):
        return bytes(self.get(c, yellow) for c in text)


def _pairs():
    tiles = bytearray()
    for a in NUMBERS:
        for b in NUMBERS:
            pixels = [[0] * 9 for _ in range(9)]
            for at, number in ((0, a), (4, b)):
                _drawn([int(row) for row in number], 3, 2, at, pixels)
            tiles += _tile(pixels)
    return bytes(tiles)


def _picture(rom, name):
    """(96 bytes, palette): the item's picture in the middle of 16 x 24 pixels, 3 rows of 2 tiles"""
    import trackerData
    source = [[0] * 16 for _ in range(16)]
    for n, (tile, attributes) in enumerate(trackerData.ICONS[name]):
        data = trackerData._tile(rom, tile & 0xFE, attributes & 0x08) + trackerData._tile(rom, tile | 1, attributes & 0x08)
        for y in range(16):
            for x in range(8):
                bit = x if attributes & 0x20 else 7 - x
                source[y][n * 8 + x] = data[y * 2] >> bit & 1 | (data[y * 2 + 1] >> bit & 1) << 1
    xs = [x for y in range(16) for x in range(16) if source[y][x]]
    ys = [y for y in range(16) for x in range(16) if source[y][x]]
    dx, dy = (16 - (max(xs) - min(xs) + 1)) // 2 - min(xs), (24 - (max(ys) - min(ys) + 1)) // 2 - min(ys)
    pixels = [[0] * 16 for _ in range(24)]
    for y in range(16):
        for x in range(16):
            if source[y][x]:
                pixels[y + dy][x + dx] = source[y][x]
    palette = 4 if name.startswith("instrument") else ICON_PALETTE[trackerData.ICONS[name][0][1] & 7]
    return b"".join(_tile(pixels, x, y) for y in (0, 8, 16) for x in (0, 8)), palette


def _color(rgb):
    r, g, b = (c * 31 // 255 for c in rgb)
    return (r | g << 5 | b << 10).to_bytes(2, "little")


def _plain(text):
    """What the letters can show of it"""
    import unicodedata
    return "".join(c if " " <= c <= "~" else "?" for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))


THANKS = (
    ("LADXR", "daid", "and contributors"),
    ("LADX-Disassembly", "the zladx team"),
    ("SameBoy", "LIJI32"),
    ("Magpie tracker", "kbranch"),
    ("RetroArch", "the libretro team"),
    ("Pyodide", "the Pyodide team"),
    ("Link's pictures", "AhziDahaka", "Jill", "Linker", "LuckwurstJoe", "Madam Materia", "MoonSuccubus", "Mystical", "Nekoni",
     "Noelle-Holiday", "PK Kim", "Rebecca", "Spikey-Valentine", "Swordy", "Techokami", "Thunder Wool", "WildCard78", "Zero Meaning"),
)
KINDS = (
    ("Chests", ("Chest", "DungeonChest")), ("Pots, bushes", ("Pot",)), ("Enemies", ("EnemyDrop", "BossFight")), ("Trees", ("tree",)),
    ("Shops", ("ShopItem",)), ("Trades", ("TradeSequenceItem",)), ("Owl statues", ("OwlStatue",)),
)
TIME, NUMBER, HEARTS, DIGITS, BYTE, CHECKS, PAIR, YES = range(1, 9)


def _lists(item_list, skip_fishing):
    """{name: Checks}: all of them, by kind, by dungeon"""
    from locations.keyLocation import KeyLocation
    from patches.fishingMinigame import FISH_JUNK, FISH_STATUS
    from patches.mapbar import checkFlag
    lists = {}
    for spot in item_list:
        if isinstance(spot, KeyLocation) or spot.room is None:
            continue
        kind = "tree" if isinstance(spot, Pot) and spot.kind == "tree" else type(spot).__name__
        names = ["all", next((name for name, kinds in KINDS if kind in kinds), "Others")]
        dungeon = spot.location.dungeon if spot.location is not None else None
        if dungeon in DUNGEONS:
            names.append(DUNGEONS[dungeon])
        flag = None if isinstance(spot, Pot) else checkFlag(spot.nameId)
        for name in names:
            checks = lists.setdefault(name, Checks())
            if isinstance(spot, Pot):
                checks.addSpot(spot.index)
            elif flag is not None:
                checks.addFlag(flag)
                if skip_fishing and spot.nameId == "0x2B1":  # his other 4 fish
                    for mask in FISH_JUNK:
                        checks.addFlag((FISH_STATUS, mask, 0))
    return {name: checks for name, checks in lists.items() if checks.flags or checks.spots}


def _script(settings, seed_name, lists, letters):
    """The rows. Everything starts in column 1 and ends in column 18"""
    from patches.traps import harmKinds, DAMAGE_KIND, FREEZE_KIND, INVERT_KIND, AMBUSH_KIND, LOCK_KIND
    names = list(lists)
    out = bytearray()

    def blank(rows=1):
        out.extend((1, rows))

    def row(tiles, column=1):
        assert column + len(tiles) <= 19, tiles
        out.append(2)
        out.extend(bytes(column) + tiles + bytes(20 - column - len(tiles)))

    def text(text, yellow=False):
        row(letters.text(text, yellow))

    def middle(text, yellow=False):
        assert len(text) % 2 == 0, text  # (else it is half a letter off)
        row(letters.text(text, yellow), 10 - len(text) // 2)

    def head(title):
        blank(4)
        text(title, True)
        row(bytes([letters.rule]) * 18)

    def line(label, kind, where, digits=0):
        blank()
        tiles = letters.text(label)
        cells = {TIME: 8, CHECKS: digits * 2 + 1}.get(kind, 6)
        assert len(label) + 1 + (cells + 1) // 2 <= 18, label
        out.append(3)
        out.extend(bytes(1) + tiles + bytes(19 - len(tiles)))
        out.extend((kind, digits, where & 0xFF, where >> 8))

    def counts(entries):
        entries = [(label, name) for label, name in entries if name in lists]
        digits = max((len(str(len(lists[name].flags) + len(lists[name].spots))) for _, name in entries), default=0)
        for label, name in entries:
            line(label, CHECKS, names.index(name), digits)

    middle("LoZR", True)
    blank()
    middle("Link's Awakening")
    blank()
    middle("Randomizer")
    head("YOUR RUN")
    line("Time", TIME, 0xB001)
    counts([("Checks", "all")])
    line("Deaths", DIGITS, 0xDB57)
    head("WHAT YOU FOUND")
    out.append(4)
    head("YOUR CHECKS")
    counts([(name, name) for name, _ in KINDS + (("Others", ()),)])
    head("DUNGEONS")
    counts([(name, name) for name in DUNGEONS.values()])
    head("FIGHTS")
    line("Enemies beaten", NUMBER, COUNTER["KILLS"])
    line("Sword swings", NUMBER, COUNTER["SWINGS"])
    line("Hearts lost", HEARTS, COUNTER["HURT"])
    line("Medicine used", NUMBER, COUNTER["REVIVES"])
    line("Falls", NUMBER, COUNTER["FALLS"])
    if settings.traps:
        kinds = harmKinds(settings) or [DAMAGE_KIND]
        head("TRAPS")
        line("Traps found", BYTE, 0xDAC4)
        if DAMAGE_KIND in kinds or FREEZE_KIND in kinds or settings.trapminus:
            line("Life lost", HEARTS, COUNTER["TRAP_HURT"])
        if FREEZE_KIND in kinds:
            line("Time frozen", TIME, FROZEN_TIME + 1)
        if INVERT_KIND in kinds:
            line("Time reversed", TIME, REVERSED_TIME + 1)
        if LOCK_KIND in kinds:
            line("Items locked", TIME, LOCKED_TIME + 1)
        if AMBUSH_KIND in kinds:
            line("Ambushes", NUMBER, COUNTER["AMBUSHES"])
        if settings.traprupoor != "off":
            line("Rupoors", NUMBER, COUNTER["RUPOORS"])
            line("Rupees robbed", NUMBER, COUNTER["ROBBED"])
        if settings.trapminus:
            line("Bombs lost", NUMBER, COUNTER["BOMBS_LOST"])
            line("Arrows lost", NUMBER, COUNTER["ARROWS_LOST"])
            line("Magic lost", NUMBER, COUNTER["POWDER_LOST"])
    head("ON THE ROAD")
    line("Rooms", NUMBER, COUNTER["ROOMS"])
    line("Jumps", NUMBER, COUNTER["JUMPS"])
    line("Bonks", NUMBER, COUNTER["BONKS"])
    line("Mambo warps", NUMBER, COUNTER["WARPS"])
    line("Save and quits", NUMBER, COUNTER["LOADS"])
    line("Menu time", TIME, MENU_TIME + 1)
    line("Map time", TIME, MAP_TIME + 1)
    head("BAGS AND POCKETS")
    line("Rupees found", NUMBER, COUNTER["RUPEES_FOUND"])
    line("Rupees spent", NUMBER, COUNTER["RUPEES_SPENT"])
    line("Bombs used", NUMBER, COUNTER["BOMBS"])
    line("Arrows shot", NUMBER, COUNTER["ARROWS"])
    line("Powder used", NUMBER, COUNTER["POWDER"])
    line("Seashells", PAIR, 0xDB41)
    line("Golden leaves", BYTE, 0xDB42)
    if settings.steal != "never":
        line("Stole", YES, 0xDB6E)
    head("THANK YOU")
    for n, (name, *who) in enumerate(THANKS):
        blank(2 if n else 1)
        text(name, True)
        for person in who:
            blank()
            text(person)
    head("THIS SEED")
    blank()
    if settings.race:
        text("A race seed")
    else:
        name, code = _plain(seed_name), settings.getShortString(seed=False)
        for n in range(0, len(name), 18):
            if n:
                blank()
            text(name[n:n + 18])
        blank(2)
        text("Settings", True)
        for n in range(0, len(code), 18):
            blank()
            text(_plain(code[n:n + 18]))
    blank(9)
    middle("THANKS FOR PLAYING", True)
    blank(8)
    out.append(5)
    return bytes(out)


def _db(data):
    data = bytes(data)
    return "".join("    db   " + ", ".join("$%02X" % b for b in data[n:n + 16]) + "\n" for n in range(0, len(data), 16))


def _write(rom, bank, code, constants):
    asm = Assembler()
    asm.process("".join("%s := %d\n" % item for item in constants.items()) + code, base_address=0x4000, bank=bank)
    asm.link()
    data = list(asm.getSections())[0].data
    assert len(data) <= 0x4000 and not any(rom.banks[bank]), (len(data), bank)
    rom.banks[bank][:len(data)] = data


def addRunStats(rom, settings, item_list, seed_name):
    import trackerData
    import patches.freecamera
    patches.freecamera.expandRom(rom)
    constants = dict(COUNTER, LOST=LOST, OWED=OWED, FROZEN_TIME=FROZEN_TIME, REVERSED_TIME=REVERSED_TIME,
                     LOCKED_TIME=LOCKED_TIME, STATS=STATS, SIGN=SIGN, MODE=MODE, ROLLED=ROLLED, NEXT_TIMED=NEXT_TIMED, LAST=LAST, MENU_TIME=MENU_TIME,
                     MAP_TIME=MAP_TIME, FOUND=FOUND, KILLED=KILLED, TIMED_COUNT=len(TIMED), STATS_BANK=banks.RUN_STATS,
                     ROLL_BANK=banks.STATS_ROLL, COUNT_BANK=banks.STATS_COUNT)
    table = b"".join((address or 0).to_bytes(2, "little") + bytes([mask, least]) for _, _, address, mask, least in TIMED)
    _write(rom, banks.RUN_STATS, WATCH.replace("TRAP_TIMES\n", TRAP_TIMES if settings.traps else "") + _db(table), constants)

    letters, items, icons = Letters(), bytearray(), {}
    for name, icon, *_ in TIMED:
        assert len(name) <= 11, name
        if icon not in icons:
            icons[icon] = (len(icons),) + _picture(rom, icon)
        number, _, palette = icons[icon]
        items += bytes([number, palette]) + letters.text(name).ljust(14, b"\0")
    palettes = trackerData._palettes(rom)
    colors = _color(SKY) + _color(INK) + _color(GOLD) + _color(WHITE)
    for n in range(1, 8):
        source = palettes[next(p for p, to in reversed(ICON_PALETTE.items()) if to == n)]
        colors += _color(SKY) + b"".join(_color(c) for c in source[1:])

    lists = _lists(item_list, bool(settings.skipfishing))
    addCheckCount(rom, list(lists.values()), banks.STATS_COUNT)
    script = _script(settings, seed_name, lists, letters)
    pairs = _pairs()
    word = lambda text: _db(letters.text(text[::-1], True) + b"\0")
    words = "Yes:\n" + word("Yes") + "No:\n" + word("No")
    constants.update(LETTERS_SIZE=len(letters.tiles), PAIRS_SIZE=len(pairs), ICON_TILES=ICON_TILES)
    _write(rom, banks.STATS_ROLL, ROLL + words + "Colors:\n" + _db(colors) + "Letters:\n" + _db(letters.tiles) +
           "Pairs:\n" + _db(pairs) + "Icons:\n" + _db(b"".join(data for _, data, _ in icons.values())) +
           "Items:\n" + _db(items) + "Script:\n" + _db(script), constants)

    # 00:0091, every frame (patches/core.py addFrameCounter: the call at 00:0367, which then sets its own bank): Watch does the
    # timer too. After it a beaten enemy (DidKillEnemy, 00:3F5E) is counted
    rom.banks[0][0x0091:0x00CC] = bytes(0xCC - 0x91)
    rom.patch(0x00, 0x0091, "00" * 8, ASM("ld a, $%02X\ncall $080C\njp $4000" % banks.RUN_STATS))
    rom.patch(0x00, KILL_STUB, "00" * 13, ASM("ld hl, $%04X\ninc [hl]\nld hl, $C460\nadd hl, bc\nld a, [hl]\nret" % KILLED), fill_nop=True)
    rom.patch(0x00, 0x3F5E, ASM("ld hl, $C460\nadd hl, bc\nld a, [hl]"), ASM("call $%04X" % KILL_STUB), fill_nop=True)
    # Each health unit the game takes (02:6396; the layered hearts: hearts.asm)
    hit = 8 if settings.hpmode == "5hit" else 1  # (there each hit takes 8 at once, with code of its own: patches/health.py)
    rom.patch(0x00, LOST_STUB, "00" * 12, ASM("ld [$DB5A], a\nld a, [$%04X]\nadd a, $%02X\nld [$%04X], a\nret" % (LOST, hit, LOST)), fill_nop=True)
    if hit == 8:
        rom.patch(0x02, 0x2396, ASM("ld [hl], a\ncall $6414\nnop\nnop"), ASM("call $%04X\ncall $6414" % LOST_STUB))
    else:
        rom.patch(0x02, 0x2396, ASM("ld [$DB5A], a"), ASM("call $%04X" % LOST_STUB))
    # 17:4B36, the staff roll's scene: Roll first. Then its own, with a shorter wait on the raft (17:6EF9: 16 frames each). The names of
    # the staff, blank but with their time, set how long it is ($D00A: which one): after the first come the last 14
    rom.patch(0x17, 0x3FBB, "00" * 40, ASM("""
        call $27D0
        ld   a, [$%04X]
        cp   $02
        jr   nz, roll
        ld   hl, $D00A
        ld   a, [hl]
        dec  a
        jr   nz, scene
        ld   [hl], $19
    scene:
        jp   $6E6F
    roll:
        ld   a, $17
        push af
        ld   hl, $4000
        ld   a, $%02X
        jp   $3FF5
    """ % (ROLLED, banks.STATS_ROLL), 0x7FBB), fill_nop=True)
    rom.patch(0x17, 0x0B36, "6F6E", "BB7F")
    rom.patch(0x17, 0x2EF9, "3EFF", "3E48")
