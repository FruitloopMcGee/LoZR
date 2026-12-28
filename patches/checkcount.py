"""How many checks of a list are done, as "done/checks" (bank banks.CHECK_COUNT): for the map's bar, the dungeon pages and
the pause screen's compass count (patches/mapbar.py). A check is done when its flag is set; a pot, bush, rock, tree or enemy
when its bit is (cartridge RAM, patches/bank3e.asm/pots.asm).
"""
from assembler import Assembler
from patches import banks


class Checks:
    def __init__(self):
        self.flags, self.spots = [], set()

    def addFlag(self, flag):
        self.flags.append(flag)

    def addSpot(self, index):
        self.spots.add(index)

    def data(self):
        """How many (2 bytes); the flags, 255 at a time: how many, then address, mask, another address (low byte, page $D8; 0: none); 0;
        the bytes with the spots' bits: how many, then number, mask"""
        masks = {}
        for index in self.spots:
            masks[index >> 3] = masks.get(index >> 3, 0) | 1 << (index & 7)
        body = list((len(self.flags) + len(self.spots)).to_bytes(2, "little"))
        for n, (address, mask, alternate) in enumerate(self.flags):
            if n % 255 == 0:
                body.append(min(len(self.flags) - n, 255))
            body += [address & 0xFF, address >> 8, mask, alternate & 0xFF if alternate else 0]
        body.append(0)
        body.append(len(masks))
        for number, mask in sorted(masks.items()):
            body += [number, mask]
        return body


CODE = """
; e: the list, b: the tile of "0" (1-9 after it), d: the tile of "/". wCountText: "done/checks" (at most 9 tiles)
; -> c: how many tiles (0: the list has no checks)
wCountText  := $DEDA    ; (wBarLine of the map's bar)
wCountLeft  := $DEE4    ; 2 bytes, 0 again after it
wCountZero  := $DEE6
wCountSlash := $DEE7
wCountPage  := $DEE8    ; where the spots' bits are: $B3 this session's, $B4 the saved ones, 0: none is taken yet

CountText:
    ld   a, b
    ld   [wCountZero], a
    ld   a, d
    ld   [wCountSlash], a
    ld   d, $00
    ld   hl, Lists
    add  hl, de
    add  hl, de
    ldi  a, [hl]
    ld   h, [hl]
    ld   l, a
    ldi  a, [hl]
    ld   c, a
    ldi  a, [hl]
    ld   b, a
    or   c
    ld   c, a
    jp   z, .end
    dec  hl
    dec  hl
    ld   c, [hl]
    inc  hl
    inc  hl
    push bc                 ; how many checks
    xor  a
    ld   [wCountLeft], a
    ld   [wCountLeft + 1], a
.flags:
    ldi  a, [hl]
    ld   b, a
    and  a
    jr   z, .flagsDone
.flag:
    ldi  a, [hl]
    ld   e, a
    ldi  a, [hl]
    ld   d, a
    ldi  a, [hl]
    ld   c, a               ; mask
    ld   a, [de]
    and  c
    ldi  a, [hl]            ; (another address)
    jr   nz, .nextFlag
    and  a
    jr   z, .notDone
    ld   e, a
    ld   d, $D8
    ld   a, [de]
    and  c
    jr   nz, .nextFlag
.notDone:
    call AddLeft
.nextFlag:
    dec  b
    jr   nz, .flag
    jr   .flags
.flagsDone:
    ldi  a, [hl]
    and  a
    jr   z, .spotsDone
    ld   b, a
    call $27D0              ; EnableSRAM
    ld   a, [$B501]         ; POT_SIGN
    cp   $A5
    ld   d, $00
    jr   nz, .page
    ld   d, $B3             ; POT_PEND
    ld   a, [$D9DE]         ; POT_SESSION
    ld   e, a
    ld   a, [$B500]         ; POT_TAG
    cp   e
    jr   z, .page
    inc  d                  ; POT_SAVED
.page:
    ld   a, d
    ld   [wCountPage], a
.spots:
    ldi  a, [hl]
    ld   e, a
    ld   a, [wCountPage]
    ld   d, a
    and  a
    jr   z, .bits
    ld   a, [de]
.bits:
    cpl
    and  [hl]               ; the ones left
    inc  hl
.bit:
    and  a
    jr   z, .nextSpots
    add  a, a
    jr   nc, .bit
    ld   c, a
    call AddLeft
    ld   a, c
    jr   .bit
.nextSpots:
    dec  b
    jr   nz, .spots
.spotsDone:
    pop  bc
    push bc
    ld   a, [wCountLeft]
    ld   e, a
    ld   a, c
    sub  e
    ld   e, a
    ld   a, [wCountLeft + 1]
    ld   d, a
    ld   a, b
    sbc  a, d
    ld   d, a               ; de: done
    ld   hl, wCountText
    call Number
    ld   a, [wCountSlash]
    ldi  [hl], a
    pop  de
    call Number
    ld   a, l
    sub  LOW(wCountText)
    ld   c, a
.end:
    xor  a
    ld   hl, wCountLeft
    ldi  [hl], a
    ldi  [hl], a
    ldi  [hl], a
    ldi  [hl], a
    ld   [hl], a
    ret

AddLeft:
    ld   a, [wCountLeft]
    inc  a
    ld   [wCountLeft], a
    ret  nz
    ld   a, [wCountLeft + 1]
    inc  a
    ld   [wCountLeft + 1], a
    ret

; de (0-9999) -> hl: its tiles
Number:
    ld   b, $00             ; thousands
.thousand:
    ld   a, e
    sub  LOW(1000)
    ld   c, a
    ld   a, d
    sbc  a, HIGH(1000)
    jr   c, .thousandsDone
    ld   d, a
    ld   e, c
    inc  b
    jr   .thousand
.thousandsDone:
    ld   a, b
    push af
    and  a
    jr   z, .noThousands
    push de
    call .digit
    pop  de
.noThousands:
    ld   b, $00             ; hundreds
.hundred:
    ld   a, e
    sub  100
    ld   c, a
    ld   a, d
    sbc  a, $00
    jr   c, .tens
    ld   d, a
    ld   e, c
    inc  b
    jr   .hundred
.tens:
    ld   c, $00
    ld   a, e
.ten:
    cp   10
    jr   c, .write
    sub  10
    inc  c
    jr   .ten
.write:
    ld   e, a
    pop  af
    or   b
    jr   z, .noHundreds
    ld   a, b
    call .digit
    jr   .tensToo
.noHundreds:
    ld   a, c
    and  a
    jr   z, .units
.tensToo:
    ld   a, c
    call .digit
.units:
    ld   a, e
.digit:
    ld   d, a
    ld   a, [wCountZero]
    add  a, d
    ldi  [hl], a
    ret
"""


def addCheckCount(rom, lists, number=banks.CHECK_COUNT):
    """lists: Checks. The number of a list is its place"""
    import patches.freecamera
    patches.freecamera.expandRom(rom)
    data = "Lists:\n" + "\n".join("    dw   List%d" % n for n in range(len(lists))) + "\n"
    for n, checks in enumerate(lists):
        body = checks.data()
        data += "List%d:\n" % n + "\n".join("    db   " + ", ".join("$%02X" % b for b in body[i:i + 16]) for i in range(0, len(body), 16)) + "\n"
    asm = Assembler()
    asm.process(CODE + data, base_address=0x4000, bank=number)
    asm.link()
    code = list(asm.getSections())[0].data
    bank = rom.banks[number]
    assert len(code) <= 0x4000 and not any(bank[:len(code)])
    bank[:len(code)] = code
