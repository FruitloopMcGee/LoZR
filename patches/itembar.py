"""Items on the status bar (setting itembar): the items of A, B, X and Y (and L and R) at once, each with a badge of its
button, in colours of their own; swords and shields coloured by their level. And these colours everywhere (setting
gearcolors): the sword Link swings, swords and shields to find, the pause screen. And the pause screen's list of the dungeons
(keysanity; patches/inventory.py advancedInventorySubscreen has the plain one), as a table: its number, gold with the
nightmare key; the checks left in it (setting checksleft), once Link has its compass; its small keys. And on the world map,
with shuffled entrances, the number of a dungeon at its door, once Link has its map.

The LoZR core does all of it, from the table below (the signature at the start of bank ITEM_BAR): once a frame it looks up
which item is on each button, and it draws them over the bar's two item boxes, in the world and on the pause screen
(display.c lozr_items_line, lozr_gear_look). The game's own bar stays as it is in its memory: any other core shows that one.
"""
import zlib

from patches import banks
from patches.checksleft import CHECK_ROWS

SIGNATURE = b"LoZR item bar  1"
SLOTS, SPRITES, COLORS, ITEMS, KEYS, DOORS, PICTURES, PIXELS = 0x20, 0x68, 0x80, 0x100, 0x210, 0x240, 0x280, 0x600
ITEM_COUNT, SLOT_SIZE, ITEM_SIZE = 0x11, 12, 16

# Which item a slot shows: the game's B and A, an extra button's (patches/controls.asm wBind: X, Y, L1, R1, L2, R2), or the
# boots of the dash button (once Link has them, or always)
B, A, BIND, BOOTS, BOOTS_ALWAYS = 0, 1, 2, 8, 9
EXTRA = ("x", "y", "l1", "r1", "l2", "r2")
SWORD, BRACELET, SHIELD, ROOSTER = 0x01, 0x03, 0x04, 0x0F

BADGES = {"Y": (0, 136, 48), "X": (32, 80, 208), "B": (208, 136, 0), "A": (200, 24, 40), "L": (96, 96, 104), "R": (96, 96, 104)}
INK, WHITE = (16, 16, 16), (248, 248, 248)
KEY_BADGE, KEY_GOLD, PALE, DONE = (40, 64, 128), (240, 176, 32), (184, 168, 128), (16, 136, 40)  # the dungeon list
# The item palettes of the pause screen, as 1-3
GAME = {1: ((136, 136, 160), (40, 48, 80), (0, 0, 0)), 2: ((248, 56, 88), (112, 0, 32), (0, 0, 0)), 3: ((200, 112, 32), (112, 48, 32), (0, 0, 0))}
# Blade (or shield), its dark side, hilt, per level
SWORDS = (((176, 104, 48), (112, 60, 20), (64, 32, 12)), ((208, 224, 248), (72, 120, 208), (56, 72, 160)),
          ((248, 72, 56), (184, 16, 24), (88, 12, 20)), ((255, 232, 112), (224, 152, 16), (168, 88, 8)))
SHIELDS = (((216, 152, 88), (136, 80, 32), (96, 56, 24)), ((216, 224, 240), (120, 136, 176), (64, 80, 128)))
# Link's pictures with a shield (bank 2C, from 5800 on), by tile: the picture's CRC32 and which pixels of its 16 rows are the
# shield. The core draws these in the shield's colours (lozr_shield_look); other pictures (a graphics pack's) stay as they are
SHIELD_PICTURES = {
    0x80: (0x860B24AA, "00000000000000404040404040000000"),
    0x82: (0xFC96420D, "00000000000000006070707070300000"),
    0x84: (0x6A1630B4, "000000000000000000363e223e3e1c00"),
    0x88: (0xE2515DBF, "0000000000000000363e223e3e1c0000"),
    0x8C: (0x5B6C75FF, "00000000000000007f737f7f7f7f3f00"),
    0x8E: (0x3816AA74, "00000000000000008080808080800000"),
    0x90: (0x222CF6CB, "000000000000007f737f7f7f7f3f0000"),
    0x92: (0x3453A20E, "00000000000000808080808080000000"),
    0x94: (0x49C3179A, "00000000000040400040404040400000"),
    0x98: (0x4E1F58B3, "00000000000000404000404040400000"),
    0x9E: (0x81C41769, "00000000000002020002020202020000"),
    0xA2: (0x15776010, "00000000000000020200020202020000"),
    0xA4: (0xBD48E7AC, "0000000000000000006c7c447c7c3800"),
    0xA6: (0x93D42EA0, "000000000000000000363e223e3e1c00"),
    0xA8: (0xB830ED76, "000000000000001f1c1f1f1f1f0f0000"),
    0xAA: (0xF251469B, "00000000000000e0e0e0e0e0e0c00000"),
    0xAC: (0x91E45745, "000000000000003f393f3f3f3f1f0000"),
    0xAE: (0xDC5BFB67, "00000000000000c0c0c0c0c0c0800000"),
    0xB2: (0xCE212F10, "00021e02020202020000000000000000"),
    0xB6: (0xE3B001E4, "0000020e020202020200000000000000"),
    0xC0: (0xC0675E79, "00000000000002020202020202000000"),
    0xC2: (0xBA089F31, "00000000000000020606060606040000"),
}
ART_COLORS = {"K": INK, "G": (112, 120, 160), "L": (200, 208, 232), "O": (240, 120, 24), "P": (248, 56, 104), "Q": (168, 24, 64),
              "D": (48, 64, 112), "B": (152, 72, 16), "W": (248, 248, 240), "N": (40, 56, 104), "T": (248, 176, 72)}

FONT = {"0": "757", "Y": "55222", "X": "55255", "B": "65656", "A": "25755", "L": "44447", "R": "65655", "C": "74447", "?": "71202"}
DIGITS = ("75557", "26227", "71747", "71317", "55711", "74717", "74757", "71222", "75757", "75717")

SMALL_KEY = "KKKK. KGGK. KGGK. KKKK. .KG.. .KGG. .KKK."

# The small pictures that are not the game's own lying on their side
ART = {
    "sword": ".....KKK ....KLLK ...KLGK. K.KLGK.. KKLGK... .KDK.... KDKKK... KK......",
    "shield": "KKKKKKK. KGLGLGK. KLGKGLK. KGKDKGK. KLKDKLK. KGGKGGK. .KLGLK.. ..KKK...",
    0x02: ".....KK. ....K... ..KKKK.. .KLLKKK. .KLKKKK. .KKKKDK. .KKKDDK. ..KKKK..",
    0x05: "...KKKK. ..KOK.K. .KOK..K. .KOK..K. .KOK..K. .KOK..K. ..KOK.K. ...KKKK.",
    0x08: ".KKKKKK. .KTTOOK. .KKKKKK. ..KTOBK. .KKTOBK. KTOOOBK. KOOOOBKK KKKKKKKK",
    0x0C: ".K.K.K.. .KTTTK.. ..KKK... .KOOOK.. KOTOOOK. KOOOOBK. KOOOBBK. .KKKKK..",
    0x0D: "....KKK. ...KPPK. ..KPQK.. .KPQK... .KPQK... ..KPQK.. ...KPPK. ....KKK.",
    0x0E: "..KKK... .KQQQK.. KQWQQQK. KQQQWQK. KKKKKKK. ..KTK... ..KTK... ..KKK...",
    0x0F: "..QQ..K. .KNNK.KK KKWNKKNK OKNNNNNK .KNLNNK. .KNNNNK. ..KKKK.. ..O.O...",
    0x10: ".KKKKK.. KLLLGGK. KLLGGGK. .KKKKK.. ...KBK.. ...KBK.. ...KBK.. ...KKK..",
}


def _rgb(color):
    return color[0] >> 3 | (color[1] >> 3) << 5 | (color[2] >> 3) << 10


class _Table:
    def __init__(self):
        self.colors, self.pictures, self.known = [], [], {}
        self.pixels = bytearray()

    def color(self, rgb):
        value = _rgb(rgb)
        if value not in self.colors:
            self.colors.append(value)
        return self.colors.index(value) + 1

    def picture(self, rows, trim=True):
        """rows of colours (None: the bar shows through); empty columns at the sides are left out. Its number, from 1"""
        used = [x for x in range(len(rows[0])) if any(row[x] is not None for row in rows)] if trim else [0, 7]
        used = used or [0]
        rows = [row[used[0]:used[-1] + 1] for row in rows]
        data = bytes(0 if c is None else self.color(c) for row in rows for c in row)
        key = (len(rows[0]), data)
        if key not in self.known:
            self.pictures.append((len(rows[0]), len(rows), 0x4000 + PIXELS + len(self.pixels)))
            self.pixels += data
            self.known[key] = len(self.pictures)
        return self.known[key]


def _art(text, colors=None):
    colors = {**ART_COLORS, **(colors or {})}
    return [[colors.get(c) for c in row] for row in text.split()]


def _letter(font, ink, paper=None):
    """3x5 pixels; on paper: with a pixel around"""
    rows = [[ink if int(c) >> (2 - x) & 1 else paper for x in range(3)] for c in font]
    if paper is None:
        return rows
    return [[paper] * 5] + [[paper] + row + [paper] for row in rows] + [[paper] * 5]


def _gameItem(rom, item):
    """The game's own picture of an item, as tile values 0-3 and palettes (the inventory's tables, patches/inventory.py)"""
    attributes, tiles = rom.banks[0x20][0x1C14 + item * 2:0x1C16 + item * 2], rom.banks[0x20][0x1C36 + item * 6:0x1C3C + item * 6]
    rows = []
    for half in range(2):
        attribute = attributes[half]
        for y in range(8):
            row = []
            for tile in tiles[half * 3:half * 3 + 2]:
                if tile < 0x80 or tile >= 0xB0:
                    continue
                bank, start = (0x3F, 0x3000) if attribute & 0x08 else (0x2C, 0x0800)
                at = start + (tile - 0x80) * 16 + (7 - y if attribute & 0x40 else y) * 2
                low, high = rom.banks[bank][at:at + 2]
                bits = range(8) if attribute & 0x20 else range(7, -1, -1)
                row += [((low >> bit & 1) | (high >> bit & 1) << 1, attribute & 7) for bit in bits]
            rows.append(row)
    return rows


def _gameColors(rows):
    return [[None if not value else GAME.get(palette, GAME[1])[value - 1] for value, palette in row] for row in rows]


def _bigSword(rows, colors):
    light, dark, hilt = colors
    result = []
    for y, row in enumerate(rows):
        result.append([])
        for x, (value, _) in enumerate(row):
            if value == 3:
                color = GAME[1][2]
            elif not value and not (y < 11 and x in (3, 4)):  # (the blade's light side is the bar's own yellow in the game)
                color = None
            else:
                color = (light if x <= 3 else dark) if y < 11 else dark if y < 13 else hilt
            result[-1].append(color)
    return result


def _bigShield(rows, colors):
    return [[(None, colors[1], colors[2], GAME[1][2])[value] for value, _ in row] for row in rows]


def _lying(rows):
    return [[rows[15 - x][y] for x in range(16)] for y in range(8)]


def _slots(layout, buttons, dash, always_boots):
    """(button, what it shows, x, y, width) of each slot"""
    names = ["Y", "X", "B", "A"]
    if not buttons:
        names = ["B", "A"]
    elif layout == "six":
        names = ["Y", "X", "L", "B", "A", "R"]
    slots = []
    for n, name in enumerate(names):
        key = {"L": "l1", "R": "r1"}.get(name, name.lower())
        source = {"B": B, "A": A}.get(name)
        if source is None:
            source = BIND + EXTRA.index(key)
        if key == dash:
            source = BOOTS_ALWAYS if always_boots else BOOTS
        if layout == "big":
            x, y, width = (2 + n * 17, 0, 17) if buttons else (2 + n * 34, 0, 34)
        elif not buttons:
            x, y, width = 4 + n * 33, 4, 33
        elif layout == "six":
            x, y, width = n % 3 * 23, n // 3 * 8, 23
        else:
            x, y, width = 4 + n % 2 * 33, n // 2 * 8, 33
        slots.append((name, source, x, y, width))
    return slots


def addItemBar(rom, layout, buttons, dash="", always_boots=False, colors=False, sword_levels=2,
               dungeon_list=False, small_keys=False, checks_left=False, doors=None, map_pages=False):
    """layout: big, small, six or '' (the game's own bar). colors: swords and shields everywhere. buttons: the extra item buttons are on. After everything that changes the item pictures"""
    import patches.freecamera
    patches.freecamera.expandRom(rom)
    table = _Table()
    big = layout == "big"
    data = bytearray(PIXELS)
    data[0:len(SIGNATURE)] = SIGNATURE
    digits = [table.picture(_letter(font, INK)) for font in DIGITS]
    assert digits == list(range(1, 11))

    slots = _slots(layout, buttons, dash, always_boots) if layout else []
    data[0x10] = len(slots)
    for n, (name, source, x, y, width) in enumerate(slots):
        badge = table.picture(_letter(FONT[name], WHITE, BADGES[name]))
        # badge, item (its place, and the height it is centred in), number of 2 digits, of 1, the end of the slot
        places = (x + 9, y, x, y, 16, x + 9, y + 9, x + 10) if big else (x, y, x + 6, y, 8, 0, y + 2, 0)
        data[SLOTS + n * SLOT_SIZE:SLOTS + (n + 1) * SLOT_SIZE] = bytes((source, badge, *places, x + width, 0))

    # Where the game keeps an item's number, and how: 1 a level, 2 an amount (BCD), 3 the ocarina's song
    numbers = {0x01: (0xDB4E, 1), 0x02: (0xDB4D, 2), 0x03: (0xDB43, 1), 0x04: (0xDB44, 1), 0x05: (0xDB45, 2), 0x09: (0xDB4A, 3),
               0x0C: (0xDB4C, 2)}
    for item in range(1, ITEM_COUNT):
        rows = _gameItem(rom, item)
        if item in (SWORD, SHIELD):
            colors = SWORDS if item == SWORD else SHIELDS
            paint, art = (_bigSword, "sword") if item == SWORD else (_bigShield, "shield")
            levels = [table.picture(paint(rows, c) if big else _art(ART[art], dict(zip("LGD", c)))) for c in colors]
        elif item in ART and (not big or item == ROOSTER or not any(value for row in rows for value, _ in row)):
            # (the rooster is too wide; the hammer's picture is only there on the ALttP map)
            levels = [table.picture(_art(ART[item]))]
        else:
            levels = []
            for level in (1, 2) if item == BRACELET else (0,):  # (the game's bracelet is red at level 2)
                colored = _gameColors([[(value, level or palette) for value, palette in row] for row in rows])
                levels.append(table.picture(colored if big else _lying(colored)))
        levels += levels[-1:] * (4 - len(levels))
        address, kind = numbers.get(item, (0, 0))
        data[ITEMS + item * ITEM_SIZE:ITEMS + item * ITEM_SIZE + 7] = address.to_bytes(2, "little") + bytes([kind, *levels])

    if colors:
        data[0x12] = 1
        for n, (item, paint, levels) in enumerate(((SWORD, _bigSword, SWORDS), (SHIELD, _bigShield, SHIELDS))):
            for level, c in enumerate(levels):
                data[0x13 + n * 4 + level] = table.picture(paint(_gameItem(rom, item), c), trim=False)
                pair = c[0::2] if n and level else c[:2]
                at = SPRITES + (n * 4 + level) * 4
                data[at:at + 4] = b"".join(_rgb(color).to_bytes(2, "little") for color in pair)
        data[0x19:0x1B] = bytes((sword_levels, 2))
        shield = bytearray(b"".join(_rgb(color).to_bytes(2, "little") for level in SHIELDS for color in level[:2]))
        for tile, (crc, rows) in SHIELD_PICTURES.items():
            picture = rom.banks[0x2C][0x1800 + tile * 16:0x1820 + tile * 16]
            if zlib.crc32(picture) == crc:
                shield += picture + bytes.fromhex(rows)
        data[0x1B] = len(shield) // 48
    if dungeon_list or doors:
        if dungeon_list:
            data[0x12] |= 2 | (4 if small_keys else 0) | (8 if checks_left else 0)
        if doors:  # the map cell of the door to each dungeon (1-8, the Color Dungeon), $FF: none
            data[0x12] |= 0x10 | (0x20 if map_pages else 0)
            data[DOORS:DOORS + 9] = bytes(doors)
        question = [[PALE if int(c) >> (2 - x) & 1 else None for x in range(3)] for c in FONT["?"]]
        pictures = [table.picture(_art(SMALL_KEY)), table.picture(_art(SMALL_KEY, {"K": PALE, "G": None})), table.picture([[INK]] * 5),
                    table.picture([row + [None] + row for row in question]),
                    table.picture([[DONE if row >> (7 - x) & 1 else None for x in range(8)] for row in CHECK_ROWS[1:7]]),
                    table.picture(_letter(DIGITS[0], PALE))]
        for ink, paper in ((WHITE, KEY_BADGE), (INK, KEY_GOLD)):  # dungeons 1-8 and the Color Dungeon: without its nightmare key, with
            for font in (*DIGITS[1:9], FONT["C"]):
                pictures.append(table.picture([[paper] * 7] + [[paper, *row, paper] for row in _letter(font, ink, paper)[1:6]] + [[paper] * 7]))
        pictures += [table.picture([[KEY_BADGE]] * 5), *(table.picture(_letter(font, KEY_BADGE)) for font in DIGITS)]  # (every second column)
        assert KEYS + len(pictures) <= DOORS
        data[KEYS:KEYS + len(pictures)] = bytes(pictures)
    assert len(table.colors) <= (ITEMS - COLORS) // 2 and len(table.pictures) * 4 <= PIXELS - PICTURES
    for n, color in enumerate(table.colors):
        data[COLORS + n * 2:COLORS + n * 2 + 2] = color.to_bytes(2, "little")
    data[0x11] = len(table.pictures)
    for n, (width, height, address) in enumerate(table.pictures):
        data[PICTURES + n * 4:PICTURES + n * 4 + 4] = bytes((width, height)) + address.to_bytes(2, "little")
    data += table.pixels
    if colors:
        data[0x1C:0x1E] = len(data).to_bytes(2, "little")
        data += shield
    bank = rom.banks[banks.ITEM_BAR]
    assert len(data) <= 0x4000 and not any(bank[:len(data)]), "item bar: %d bytes" % len(data)
    bank[:len(data)] = data
    # The Piece of Power's flash on the sword of the game's own bar, in the world (20:6352) and on the pause screen (its first
    # two places, patches/inventory.py): it would be in the wrong place
    if layout:
        assert rom.banks[0x20][0x2352] == 0xFA
        rom.banks[0x20][0x2352] = 0xC9
        assert rom.banks[0x20][0x3E73:0x3E75] == b"\x0E\x0E"
        rom.banks[0x20][0x3E73:0x3E75] = b"\x00\x00"


# For the settings page (www/js/preview.js): where the original ROM has the pictures (a tile and the one below it), their palettes
_ORIGINAL = {0x01: (0x0840, 1, 1), 0x02: (0x0800, 1, 1), 0x03: (0x0820, 1, 1), 0x04: (0x0860, 1, 1), 0x05: (0x0880, 3, 3),
             0x06: (0x08A0, 1, 2), 0x07: (0x08C0, 2, 1), 0x08: (0x0980, 3, 3), 0x09: (0x0900, 2, 2), 0x0A: (0x0920, 3, 3),
             0x0B: (0x0960, 3, 1), 0x0C: (0x08E0, 3, 3), 0x0D: (0x0A40, 2, 2)}


def previewData():
    """What www/js/itembar.js holds (android/prepare_assets.py): this bar's pictures and places"""
    from patches.checksleft import CHEST_ROWS, NARROW_DIGITS
    slots = {}
    for layout in ("big", "small", "six"):
        for buttons in (False, True):
            for dash in ("",) + (EXTRA if buttons else ()):
                slots["%s|%d|%s" % (layout, buttons, dash)] = _slots(layout, buttons, dash, False)
    return {"slots": slots, "font": FONT, "digits": DIGITS, "badges": BADGES, "game": GAME, "swords": SWORDS, "shields": SHIELDS,
            "art": {str(k): v.split() for k, v in ART.items()}, "artColors": ART_COLORS, "original": _ORIGINAL,
            "chest": CHEST_ROWS, "check": CHECK_ROWS, "narrow": NARROW_DIGITS.hex()}
