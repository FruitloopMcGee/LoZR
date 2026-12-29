"""The world map's picture, for worlds that are not Koholint: each of its 16x16 squares is that room, seen from far above.

The game has a hand drawn map of Koholint only. The rooms are drawn as mapexport.py does, then made 8x8 pixels small. The map
has 8 sets of 4 colors: 6 are picked for this world. The most similar rooms share a tile, as there is not room for 256."""
import contextlib
import io
from dataclasses import dataclass
from assembler import ASM
from entranceInfo import ENTRANCE_INFO
from patches import banks
from roomEditor import RoomEditor

# ALttP: a letter a room, and the area it stands for
ALTTP = """
LLLLJJMMMMTMMMMM
LLLLJJMMMMMMMMMM
LLLLJJMMMMMMMMZZ
LLLLJJMMMMRRRRZZ
LLLFF..SGGRRZZZZ
KKFFF..SGGRRWWWW
KKKKBBHHHHRREEEE
KKKKBBHHHHRREEEE
KKKKBBHHHHPPEEEE
KKKKBBHHHHPPEEEE
KKKKOOONNNQQQ...
KKKKOOONNNQQQ...
DDDD...UUUIIIIII
DDDD...UUUIIIIII
DDDD...UUUIIIIII
DDDD...UUUIIIIII"""
ALTTP_NAMES = {
    "L": "Lost Woods", "J": "Lumberjacks", "M": "Death Mountain", "T": "Tower of Hera", "Z": "Zora's Falls", "R": "Hyrule River",
    "F": "Fortune Teller", "S": "Sanctuary", "G": "Graveyard", "W": "Witch's Hut", "K": "Kakariko Village", "B": "Blacksmith",
    "H": "Hyrule Castle", "E": "Eastern Palace", "P": "Eastern Hills", "O": "Haunted Grove", "N": "Link's House", "Q": "Stone Bridge",
    "D": "Desert of Mystery", "U": "Great Swamp", "I": "Lake Hylia", ".": "Hyrule",
}

# The game's own (bank, address)
SPECIAL = (0x01, 0x5959)  # MapSpecialLocationNamesTable: a byte a room, the houses, shops and owls the cursor shows
TILEMAP, ATTRIBUTES = (0x20, 0x568B), (0x20, 0x578B)  # a byte a room (20:58AD draws them, the rooms Link has not seen as UNSEEN)
PALETTES = (0x21, 0x786E)
LOAD_TILES = 0x2DE9  # LoadWorldMapTiles
UNSEEN = 0x2C
BORDER = {0x3B, 0x3C, 0xFC} | set(range(0x4B, 0x54))
BORDER_SET, BAR_SET = 4, 1  # color sets that stay: the sea around, the rooms not seen (and the bar)
# Tiles the map can have in VRAM bank 0. $80-$EF: a text box's, so the names must be in the bar. Not $F0-$F9 (the cursor), $70-$7F
TILES = [t for t in [*range(0x80, 0xF0), *range(0xFA, 0x100), *range(0x70)] if t not in BORDER and t != UNSEEN]
WIDTH, SIZE = 16, 8
DUNGEON_OF_MAP = {**{n: n + 1 for n in range(8)}, 0xFF: 0}


@dataclass
class World:
    """What the map's bar shows of a world that is not Koholint (patches/mapbar.py)"""
    names: list    # the area of each room
    doors: list    # (room, the dungeon its door leads to)
    secret: bool   # only show a door's dungeon with that dungeon's map


def readWorld(rom, overworld, mapping):
    """mapping: the shuffled entrances (patches/entrances.py puts them in the ROM later)"""
    names = [ALTTP_NAMES[c] for c in "".join(ALTTP.split())] if overworld == "alttp" else ["Koholint Island"] * 256
    assert len(names) == 256
    def leadsTo(dungeon):
        return int(mapping.get("d%d" % dungeon, "d%d:inside" % dungeon)[1:-len(":inside")])
    doors = set()
    for room in range(256):
        for warp in RoomEditor(rom, room).getWarps():
            if warp.warp_type == 1 and warp.map_nr in DUNGEON_OF_MAP:
                dungeon = DUNGEON_OF_MAP[warp.map_nr]  # (a dungeon's side doors are not shuffled)
                doors.add((room, leadsTo(dungeon) if warp.room == ENTRANCE_INFO["d%d" % dungeon].target else dungeon))
    shuffled = any(leadsTo(dungeon) != dungeon for dungeon in range(9))
    return World(names, sorted(doors), overworld == "random" or shuffled)


def _picture(rom):
    """The whole world, 8x8 pixels a room"""
    import mapexport
    import PIL.Image
    import PIL.ImageEnhance
    with contextlib.redirect_stdout(io.StringIO()):
        export = mapexport.MapExport(rom, underworld=False, dungeons=False, entities=False, use_overlay=True)
    result = PIL.Image.new("RGB", (WIDTH * SIZE, WIDTH * SIZE))
    for room in range(256):
        small = export.buildRoom(room).resize((SIZE, SIZE), PIL.Image.BOX)
        result.paste(small, (room % WIDTH * SIZE, room // WIDTH * SIZE))
    return PIL.ImageEnhance.Color(result).enhance(1.4)  # (so that a roof counts for something)


def _errors(picture, colors):
    """The picture in these 4 colors (which of them each pixel has), and how far off each room is"""
    import PIL.Image
    import PIL.ImageChops
    palette = PIL.Image.new("P", (1, 1))
    palette.putpalette([v for color in colors for v in color] + list(colors[0]) * 252)
    drawn = picture.quantize(palette=palette, dither=0)
    off = PIL.ImageChops.difference(picture, drawn.convert("RGB")).point([min(255, v * v // 40) for v in range(256)] * 3)
    r, g, b = (channel.resize((WIDTH, WIDTH), PIL.Image.BOX).tobytes() for channel in off.split())
    return drawn.tobytes(), [3 * x + 4 * y + 2 * z for x, y, z in zip(r, g, b)]


def _cell(data, room):
    at = room // WIDTH * SIZE * WIDTH * SIZE + room % WIDTH * SIZE
    return b"".join(data[at + y * WIDTH * SIZE:at + y * WIDTH * SIZE + SIZE] for y in range(SIZE))


def _colorSets(picture, fixed, count):
    """fixed and count more sets of 4 colors that fit the rooms best, and the set of each room"""
    import PIL.Image
    crops = [picture.crop((r % WIDTH * SIZE, r // WIDTH * SIZE, r % WIDTH * SIZE + SIZE, r // WIDTH * SIZE + SIZE)) for r in range(256)]

    def best(rooms):
        strip = PIL.Image.new("RGB", (SIZE, SIZE * len(rooms)))
        for n, r in enumerate(rooms):
            strip.paste(crops[r], (0, n * SIZE))
        flat = strip.quantize(4, method=PIL.Image.Quantize.MEDIANCUT, kmeans=4).getpalette()[:12]
        flat += flat[:3] * ((12 - len(flat)) // 3)
        return [tuple(v & 0xF8 for v in flat[n:n + 3]) for n in range(0, 12, 3)]

    means = [crop.resize((1, 1), PIL.Image.BOX).getpixel((0, 0)) for crop in crops]
    found = None
    for way in ((2, 1, -3), (1, -3, 1), (3, -2, -2), (1, 1, 1)):  # (what it starts from decides what it ends with: the best of a few)
        order = sorted(range(256), key=lambda r: sum(x * y for x, y in zip(way, means[r])))
        sets = [best(order[n * 256 // count:(n + 1) * 256 // count]) for n in range(count)]
        for _ in range(8):
            errors = [_errors(picture, colors)[1] for colors in fixed + sets]
            of = [min(range(len(errors)), key=lambda n: errors[n][r]) for r in range(256)]
            for n in range(count):
                rooms = [r for r in range(256) if of[r] == len(fixed) + n]
                if not rooms:  # (nobody wants it: the room that is off the most gets it)
                    rooms = [max(range(256), key=lambda r: min(e[r] for e in errors))]
                sets[n] = best(rooms)
        errors = [_errors(picture, colors)[1] for colors in fixed + sets]
        off = sum(min(e[r] for e in errors) for r in range(256))
        if found is None or off < found[0]:
            found = (off, sets)
    sets = found[1]
    return fixed + sets


def _share(tiles, colors, count):
    """tiles: per room (color set, 64 pixels). At most count different ones: the most similar pairs of a set become one"""
    used = {}
    for tile in tiles:
        used[tile] = used.get(tile, 0) + 1
    distance = [[[sum((x - y) ** 2 for x, y in zip(a, b)) for b in of] for a in of] for of in colors]
    become = {}
    if len(used) > count:
        keys = sorted(used)
        pairs = []
        for i, a in enumerate(keys):
            for b in keys[i + 1:]:
                if a[0] != b[0]:
                    break
                d = distance[a[0]]
                pairs.append((sum(d[x][y] for x, y in zip(a[1], b[1])) * min(used[a], used[b]), a, b))
        left = len(used)
        for _, a, b in sorted(pairs):
            if left <= count:
                break
            if a in become or b in become or a in become.values() or b in become.values():
                continue
            if used[a] < used[b]:
                a, b = b, a
            become[b] = a
            left -= 1
        assert left <= count, "the map has too many different rooms"
    return [become.get(tile, tile) for tile in tiles]


def addWorldMap(rom):
    """Call it once all rooms are as they stay"""
    picture = _picture(rom)
    at = PALETTES[1] - 0x4000
    raw = rom.banks[PALETTES[0]][at:at + 64]
    words = [raw[n] | raw[n + 1] << 8 for n in range(0, 64, 2)]
    game = [[((w & 31) << 3, (w >> 5 & 31) << 3, (w >> 10 & 31) << 3) for w in words[n:n + 4]] for n in range(0, 32, 4)]
    fixed_at = [BAR_SET, BORDER_SET]
    sets = _colorSets(picture, [game[n] for n in fixed_at], 6)
    drawn = [_errors(picture, colors) for colors in sets]
    tiles = []
    for room in range(256):
        n = min(range(8), key=lambda n: drawn[n][1][room])
        tiles.append((n, bytes(min(v, 3) for v in _cell(drawn[n][0], room))))
    tiles = _share(tiles, sets, len(TILES))
    number = {tile: TILES[n] for n, tile in enumerate(dict.fromkeys(tiles))}
    set_at = fixed_at + [n for n in range(8) if n not in fixed_at]
    for n, colors in enumerate(sets):
        for k, (r, g, b) in enumerate(colors):
            word = r >> 3 | (g >> 3) << 5 | (b >> 3) << 10
            rom.banks[PALETTES[0]][at + set_at[n] * 8 + k * 2:at + set_at[n] * 8 + k * 2 + 2] = [word & 0xFF, word >> 8]
    rom.banks[TILEMAP[0]][TILEMAP[1] - 0x4000:TILEMAP[1] - 0x4000 + 256] = bytes(number[tile] for tile in tiles)
    rom.banks[ATTRIBUTES[0]][ATTRIBUTES[1] - 0x4000:ATTRIBUTES[1] - 0x4000 + 256] = bytes(set_at[n] for n, _ in tiles)
    # The tiles as VRAM has them from $8800 on. What is not ours comes from the game's sheet ($8F00-$96FF of it)
    bank = rom.banks[banks.WORLD_MAP]
    sheet = bytearray(0x1000)
    sheet[0x700:0xF00] = rom.banks[0x2C][0x3800:0x4000]
    for (_, pixels), tile in number.items():
        to = (tile ^ 0x80) * 16
        for y in range(8):
            row = pixels[y * 8:y * 8 + 8]
            sheet[to + y * 2] = sum((v & 1) << 7 - x for x, v in enumerate(row))
            sheet[to + y * 2 + 1] = sum((v >> 1) << 7 - x for x, v in enumerate(row))
    bank[:0xF00] = sheet[:0xF00]
    rom.patch(0x00, LOAD_TILES, "3E0CCD130821007811008F010008CD1429", ASM("""
        ld   a, $%02X
        call $080C          ; switch bank
        ld   hl, $4000
        ld   de, $8800
        ld   bc, $0F00
        call $2914          ; CopyData
    """ % banks.WORLD_MAP), fill_nop=True)
    rom.banks[SPECIAL[0]][SPECIAL[1] - 0x4000:SPECIAL[1] - 0x4000 + 256] = bytes(256)
    return picture, tiles, sets
