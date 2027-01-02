# Colors for things with a check, in the LoZR core (command 15): pots, bushes, rocks, trees, chests.
# Their tiles have attribute bit 4, which the hardware ignores, and the core takes their colors from our table. This needs no
# palette, so it works in every room. Other emulators: patches/spotcolors.py, patches/chestcolors.py.
import binascii
import assembler
from assembler import ASM
from patches import banks

MARK = 0x10         # the attribute bit
OWN = 0x8000        # a color of the tile's own palette
MAX_ENTRIES = 48    # (LOZR_MARKS; 16 up to v0.20, whose cores do not read $01 at FF7C: they get the entries without the trees')
OLD_ENTRIES = 16
TREE_TILES = tuple(range(0x20, 0x2A)) + tuple(range(0x30, 0x34))  # a tree's leaves (the trunk keeps its colors)
METATILES = {0: (0x1A, 0x6B1D), 1: (0x08, 0x43B0), 2: (0x08, 0x43B0), 3: (0x08, 0x4760)}  # an object's 4 tiles, by room >> 8

# In a routine of any bank: z: this core draws them
HAS_CORE = """
    ldh  a, [$FF7E]             ; the LoZR core
    cp   $5A
    ret  nz
    ldh  a, [$FF7F]             ; with command 15
    cp   $0F
    ret
"""


def setConstants(on):
    assembler.const("TILE_COLORS", 1 if on else 0)
    assembler.const("TILE_COLORS_BANK", banks.TILE_COLORS)


def _rgb15(color):
    r, g, b = color
    return r | g << 5 | b << 10


def addTileColors(rom, pots, colors, chest_entries, *more, late={}):
    """The tables: per map (inside: pots and a cave's rocks have the same tiles, but no map has both) the tiles of the
    objects that can hold a check, with their colors. more: {map: {(tile, attributes): colors}} of other things.
    late: the same, for things that older cores show in the room's colors."""
    from patches import chestcolors, spotcolors
    from patches.pots import spotTiles
    maps, _ = chestcolors._roomMaps(rom)
    chests = {}
    if chest_entries:
        for tile in (0x60, 0x70):
            for cat, sets in chestcolors.CATEGORY_COLORS.items():  # (the palette bits tell which: no color is its own)
                chests[(tile, cat)] = tuple(_rgb15(c) for c in sets) + (0,)
    trees = {key: n for entries in late.values() for n, key in enumerate(entries)}  # the trees' entries, and those: last in the table, in this order
    tables = {None: dict(chests)}  # map (None: outside): {(tile, attributes: palette and VRAM bank, or $80 | VRAM bank): colors}
    for room, x, y, index, dungeon, kind in spotTiles(pots, rom):
        if not colors.get(kind) or room >= 0x100 and maps.get(room) is None:
            continue
        obj = chestcolors.displayObjects(rom, room)[x + y * 10]
        bank, addr = METATILES[room >> 8]
        tiles = rom.banks[bank][addr - 0x4000 + obj * 4:addr - 0x4000 + obj * 4 + 4]
        bank, addr = chestcolors.attributeTable(rom, room, maps.get(room) if room >= 0x100 else None)
        attrs = rom.banks[bank][addr - 0x4000 + obj * 4:addr - 0x4000 + obj * 4 + 4]
        light, dark = spotcolors.COLOR_SETS[colors[kind]]
        want = (OWN, _rgb15(light), _rgb15(dark), OWN)
        table = tables.setdefault(maps[room] if room >= 0x100 else None, dict(chests))
        for tile, attr in zip(tiles, attrs):
            if kind == "tree":
                if tile not in TREE_TILES:
                    continue
                trees.setdefault((tile, 0x80 | attr & 8), 0)
            assert table.setdefault((tile, 0x80 | attr & 8), want) == want, "two kinds of checks with tile %02X in map %s" % (tile, maps.get(room))
    for number, entries in (item for one in (*more, late) for item in one.items()):
        table = tables.setdefault(number, dict(chests))
        assert not set(table) & set(entries)
        table.update(entries)
    bank = rom.banks[banks.TILE_COLORS]
    assert not any(bank), "bank $%02X in use" % banks.TILE_COLORS
    pages = {}  # a table's bytes (their number first): its page

    def page(table):
        assert len(set(table) - set(trees)) <= OLD_ENTRIES, len(table)
        listed = sorted(table.items(), key=lambda kv: (trees.get(kv[0], -1), kv[0]))[:MAX_ENTRIES]  # (if there are more: what comes last has the room's colors)
        data = bytes([len(listed)]) + b"".join(bytes(key) + b"".join(bytes([c & 0xFF, c >> 8]) for c in want) for key, want in listed)
        if data not in pages:
            pages[data] = 0x42 + sum(-(-len(other) // 0x100) for other in pages)  # (each from a new page on)
            at = pages[data] - 0x40 << 8
            assert not any(bank[at:at + len(data)]) and at + len(data) <= 0x4000
            bank[at:at + len(data)] = data
        return pages[data]

    outside, other = page(tables[None]), page(chests)
    first = len(set(tables[None]) - set(trees))
    bank[0x100:0x200] = bytes(page(tables[m]) if m in tables else other for m in range(256))
    code = binascii.unhexlify(ASM("""
    ; each frame in the world (MainLoop, patches/bank3e.asm/multiworld.asm)
        ldh  a, [$FF7E]
        cp   $5A
        ret  nz
        ld   d, $%02X
        ld   a, [$DBA5]             ; wIsIndoor
        and  a
        jr   z, table
        ldh  a, [$FFF7]             ; hMapId
        ld   e, a
        ld   d, $41
        ld   a, [de]
        ld   d, a
    table:
        ld   e, $00
        ld   a, [de]
        inc  e
        ld   b, a
        ld   a, d
        cp   $%02X                    ; outside, an older core: not the trees
        jr   nz, count
        ldh  a, [$FF7C]
        cp   $01
        jr   z, count
        ld   b, $%02X
    count:
        ld   hl, $DDB0              ; the core's parameters
        ld   a, e
        ld   [hl+], a
        ld   a, d
        ld   [hl+], a
        ld   a, $%02X
        ld   [hl+], a
        ld   [hl], b
        ld   a, 15
        ldh  [$FF7F], a
        ret
    """ % (outside, outside, first, banks.TILE_COLORS), 0x4000))
    assert len(code) <= 0x100
    bank[0:len(code)] = code
