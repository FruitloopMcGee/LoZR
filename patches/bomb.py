from assembler import ASM


def dropsNeedBag(rom):
    # A drop never gives the bombs or powder to use, only their bags do (patches/bank3e.asm/chest.asm GiveBag). The drops are
    # there without them too, as rupees are without a wallet: nothing gained
    rom.patch(0x03, 0x2354, ASM("ld d, $0C\ncall $6472"), "", fill_nop=True)  # powder
    rom.patch(0x06, 0x3BBF, ASM("ld d, $0C\ncall $3E6B"), "", fill_nop=True)  # powder in the air
    rom.patch(0x03, 0x2385, ASM("ld d, $02\ncall $6472"), "", fill_nop=True)
    # The game's own chest code, which nothing runs anymore: room for others (patches/freecamera.py)
    rom.patch(0x03, 0x10B2, 0x112A, "", fill_nop=True)
