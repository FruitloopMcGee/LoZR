import assembler
from patches.enemydrops import QUESTION_TILE, _putTiles, _tileData

# Mystery items (setting mysteryitems): an item on the ground or in the air shows as "?" until Link has it (RenderChestItem,
# patches/bank3e.asm/chest.asm). Chests and the shop show theirs. Items he does not hold up show over his head for a moment (MysteryReveal).
# A trap stays "?", a rupoor turns black. The enemies' item marker (patches/enemydrops.py) is the "?", too.

MYSTERY_TILE = QUESTION_TILE  # sprite tiles in VRAM bank 1: the enemies' question mark is this one then
MYSTERY_ATTR = 0x1C  # VRAM bank 1, palette 4 (gold), as the keys

GLYPH = [
    " 1111 ",
    "111112",
    "112 12",
    "    12",
    "   112",
    "  112 ",
    "  12  ",
    "      ",
    "  12  ",
    "  12  ",
]


def setConstants(settings):
    assembler.const("MYSTERY_ITEMS", 1 if settings.mysteryitems else 0)
    assembler.const("MYSTERY_TILE", MYSTERY_TILE)
    assembler.const("MYSTERY_ATTR", MYSTERY_ATTR)


def mysteryRows():
    # the glyph with a black outline, 8x16, standing on the ground
    grid = [[" "] * 8 for _ in range(16)]
    top = 15 - len(GLYPH)
    for y, row in enumerate(GLYPH):
        for x, ch in enumerate(row):
            grid[top + y][x + 1] = ch
    outline = [(y, x) for y in range(16) for x in range(8) if grid[y][x] == " " and any(
        0 <= y + dy < 16 and 0 <= x + dx < 8 and grid[y + dy][x + dx] in "12" for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))]
    for y, x in outline:
        grid[y][x] = "3"
    return ["".join(row) for row in grid]


def addMysteryItems(rom):
    _putTiles(rom, MYSTERY_TILE, _tileData(mysteryRows(), " 123"))
