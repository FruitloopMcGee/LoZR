"""Setting potsword: a sword of level 1 or 2 breaks the pots of dungeons, caves and houses, like the bushes outside.

The sword's hit on what stands in the room (CheckStaticSwordCollision, 00:15AF) goes on for indoor crystals only; now for pots
too, also those with a button under them. All the rest is the game's own: the piece of the room goes away
(RevealObjectUnderObject, where a pot's check pops out: patches/pots.py), and it breaks. The logic: requirements.py pot.
"""
from assembler import ASM
from patches import banks
import patches.freecamera


def swordBreaksPots(rom, level):
    # c: the sprite variant of what broke (0 indoors: a pot; 1: a bush, $FF: grass), $80: not a thing the sword breaks
    code = ASM("""
        ld   a, [$DBA5]         ; wIsIndoor
        and  a
        ldh  a, [$FFAF]         ; hObjectUnderEntity
        jr   z, outside
        ld   c, $00
        cp   $DD                ; a crystal
        ret  z
        cp   $20                ; a pot
        jr   z, pot
        cp   $8E                ; a pot on a button
        jr   nz, no
    pot:
        ld   a, [$DB4E]         ; wSwordLevel
        cp   %d
        ret  nc
    no:
        ld   c, $80
        ret
    outside:
        ld   c, $01
        cp   $D3
        ret  z
        cp   $5C
        ret  z
        ld   c, $FF
        cp   $0A
        ret  z
        jr   no
    """ % level, 0x4000)
    patches.freecamera.expandRom(rom)
    bank = rom.banks[banks.SWORD_POTS]
    assert not any(bank[:len(code) // 2])
    rom.patch(banks.SWORD_POTS, 0x0000, "00" * (len(code) // 2), code)
    rom.patch(0x00, 0x161A, 0x1637, ASM("""
        ld   a, %d
        ld   [$2100], a
        call $4000
        call $081D              ; ReloadSavedBank
        ld   a, c
        cp   $80
        ret  z
        jp   $1637
    """ % banks.SWORD_POTS, 0x161A), fill_nop=True)
