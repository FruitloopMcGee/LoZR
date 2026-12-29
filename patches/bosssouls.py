from assembler import ASM

# Boss souls: a boss only appears once Link has his soul. Without him there is no heart container and no instrument.
# patches/bossdoors.py locks the door before him. Souls are items $69-$70 (patches/bank3e.asm/chest.asm AddBossSoul), one bit each
# in $DAFF. BossSoulCheck (same file) decides who loads. Logic: logic/requirements.py.


def addBossSouls(rom):
    # EntityInitHandler (03:48B5): a boss does not load when its room's boss is beaten. Ask bank $3E instead
    # (BossSoulCheck), for every entity: it also checks the boss's soul, and the instrument.
    rom.patch(0x03, 0x08B5, "2130C4097EE680285AF0F8E6302803C38D3F", ASM("""
        ld   a, $1D ; BossSoulCheck
        rst  8
        dec  l
        jp   z, $3F8D ; l = 1: UnloadEntityAndReturn
        dec  l
        jp   z, $4918 ; l = 2: not a boss, .callEntityInitHandler
    """), fill_nop=True)  # l = 0: a boss, on to the special cases after this (03:48C7)
