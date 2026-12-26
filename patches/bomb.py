from assembler import ASM


def bombDropsNeedBag(rom):
    # A bomb drop never gives the bombs to use, only the bomb bag does (patches/bank3e.asm/chest.asm GiveBombBag). The drops are
    # there without it too, as rupees are without a wallet: nothing gained
    rom.patch(0x03, 0x2385, ASM("ld d, $02\ncall $6472"), "", fill_nop=True)
    # The game's own chest code, which nothing runs anymore: room for others (patches/freecamera.py)
    rom.patch(0x03, 0x10B2, 0x112A, "", fill_nop=True)
