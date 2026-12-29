; patches/bosssouls.py (moved out of chest.asm: bank $3E's main section is full)
BossSoulCheck:
    ; EntityInitHandler (03:48B5, patches/bosssouls.py) -> l: 0: load the boss, 1: don't load the entity, 2: load another one.
    ; A beaten boss or one without his soul stays away. Then the dungeon is noted ($DD7A-$DD7B), so its instrument does, too
    push de
    ld   hl, $4000          ; BossSoulCheckMain (bosssoulcheck.asm, in its own bank): l comes back
    ld   a, BOSS_SOULS_BANK
    call FarBank
    pop  de
    ret
