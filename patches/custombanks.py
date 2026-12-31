"""The second half of the ROM: 2 MB more, only in a seed with rooms that somebody drew, and only for these (roomdraw.py, roomrules.py).

A bank there has a number of 9 bits: the low 8 as ever ($2100), the 9th at $3000. The game and all else only know the first 256
banks, so the 9th bit is off but for these moments:
  ENTER      ... code there runs: a: the bank's low byte, de: where. Before that push the own bank (af), then LEAVE
  OUT        ... that code calls a routine of bank 0 that switches banks: push BACK, push the routine, then jp OUT. Keeps af, bc, de, hl
  HIGH_COPY  ... patches/freecamera.py's FARCOPY copies from there
(An interrupt while the game works on a frame switches no bank: patches/core.py.)"""
from assembler import ASM
from patches import banks

FIRST, END = 0x100, 0x180  # (6 MB. The header can only say 8: what is not in the file reads as nothing)
# By their low byte. $01-$40: data that the free camera copies. Its other banks have higher numbers, so it can tell them apart
MAPS, IMAGES, ROOMS, NEEDS, LAYOUTS, COPIED_END = 0x01, 0x17, 0x2D, 0x35, 0x3D, 0x41  # the screens' pictures, the same as it remembers them, their tables, their sprites, the big rooms' layouts
RULES, RULES_END = 0x41, 0x59   # patches/roomrules.py: its code and the rules, in as many of these as they take
PAGES, PAGES_END = 0x59, 0x65   # patches/ownrooms.py: the rooms
# ($65-$7F are free)

ENTER, LEAVE, OUT, BACK, HIGH_COPY = 0x31B5, 0x385F, 0x0051, 0x0043, 0x2EAB  # bank 0: where patches/ownrooms.py addHooks and patches/core.py made space, and between the interrupts


def wanted():
    """Is there a room that somebody drew?"""
    import ownrooms
    return any(ownrooms.drawingOf(name) for name in ownrooms.names)


def expand(rom):
    from patches.freecamera import expandRom
    if wanted():
        expandRom(rom)
        if len(rom.banks) < END:
            rom.banks += [bytearray(0x4000) for _ in range(END - len(rom.banks))]
            rom.banks[0][0x148] = 0x08


def addHelpers(rom):
    """Once addHooks made space"""
    from patches.crossed import _stub
    _stub(rom, 0x00, ENTER, "call $080C\nld hl, $3001\nld [hl], l\npush de\nret")
    _stub(rom, 0x00, LEAVE, "ld hl, $3000\nld [hl], l\npop af\njp $080C")
    _stub(rom, 0x00, OUT, "push af\nxor a\nld [$3000], a\npop af\nret")
    _stub(rom, 0x00, BACK, "ld hl, $3001\nld [hl], l\nret")


def addCopy(rom, farcopy):
    from patches.crossed import _stub
    _stub(rom, 0x00, HIGH_COPY, "push hl\nld hl, $3001\nld [hl], l\npop hl\ncall $%04X\nxor a\nld [$3000], a\nret" % farcopy)


def enter(target, bank, own):
    """asm: what is at target there, bank: asm that has its low byte in a and keeps the stack, own: the bank this is in. It ends with a jump"""
    return "ld a, %s\npush af\nld hl, $%04X\npush hl\nld de, $%04X\n%s\njp $%04X\n" % (own, LEAVE, target, bank, ENTER)
