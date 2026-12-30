"""Checks on map: a 2-line bar on the overworld map with the area under the cursor and its checks. Also the dungeon pages.

The map moves down 8 pixels, so background rows 31 and 0 show the bar.

Outdoor checks count for their own cell, indoor checks for the door that leads to them (shuffled entrances too).
An area is one of the game's named regions, with its shops, houses and dungeon doors. Dungeon checks count on the dungeon's page.
A check is done when its room flag is set, the same flags the Magpie tracker reads.

Start flips to the dungeons whose map you have. Inside one, the map opens on its page. Up and Down flip through its floors.
The pages work without the bar, too.

The code is at the end of bank $3D. Two trampolines before $0100 call it at the start and end of every map frame."""
import binascii
import assembler
from assembler import ASM, Assembler
from entranceInfo import ENTRANCE_INFO
from checkMetadata import checkMetadataTable
from locations.keyLocation import KeyLocation
from locations.pot import Pot
import ownrooms
from patches import banks
from patches.ownrooms import FIRST as OWN_FIRST, STATUS as OWN_STATUS
from roomEditor import RoomEditor
from patches.checkcount import Checks, addCheckCount
from patches.dungeon import CHAIN_ADDR
from patches.fishingMinigame import FISH_JUNK, FISH_STATUS

BANK = 0x3D
ADDR = 0x6550
END = 0x8000

FONT_BANK, FONT_ADDR = 0x0F, 0x5000
CODEPOINT_MAP_BANK, CODEPOINT_MAP_ADDR = 0x1C, 0x4641

WIDTH = 20
# The dialog font has no "/": ours, in its style (rows of letter pixels)
SLASH_ROWS = [0x03, 0x06, 0x06, 0x0C, 0x18, 0x30, 0x60, 0x00]
CHECK_ROWS = [0x00, 0x01, 0x03, 0x06, 0xCC, 0x78, 0x30, 0x00]  # a check mark
CHECK, LINK = "\x01", "\xf3"  # (an arrow: where Link is)


def _fontGlyph(font, codepoint_map, c):
    if c in ("/", CHECK):
        return bytes(b ^ 0xFF for row in (SLASH_ROWS if c == "/" else CHECK_ROWS) for b in (row, row))
    tile = codepoint_map[ord(c)]
    return bytes(font[tile * 16:tile * 16 + 16])
PAGES_BANK, PAGES_ADDR = 0x3C, 0x7000  # the dungeon map pages (free end of bank $3C)
FARCALL_RAM = 0xDE7E    # RAM free while the bar is on (map notes then show in the bar, not in a text box)
MINIMAP_RAM = 0xDE70
CHAIN_WIDTH = 16  # the chain's page: a mark, and 15 letters
COLUMN_DUNGEONS = [1, 2, 3, 4, 5, 6, 7, 8, 0]  # the dungeon pages of the map, in this order
TRAMPOLINE_ADDR = 0x00CC
HOLE_STUB = 0x7FB0  # bank $19, free end
# Sprite tiles $F2/$F3 in VRAM bank 1 (8x16 sprites): a small diamond in the top tile, the bottom tile empty
MARKER_TILE = [0x00, 0x00, 0x18, 0x18, 0x3C, 0x24, 0x7E, 0x42, 0x7E, 0x42, 0x3C, 0x24, 0x18, 0x18, 0x00, 0x00] + [0] * 16
BAR_ATTR = 0x08 | 0x01  # VRAM bank 1 tiles, palette 1 (the palette of the map's text box: white on black)

# Names that do not fit in 20 letters (text id -> name)
SHORT_NAMES = {
    0x61: "House O' Bananas",
    0x66: "Marin's House",
    0x6C: "Tal Tal Mountains",
    0x7D: "Madam MeowMeow's",
    0x17D: "Camera Shop",
    0x7E: "Ulrira's House",
    0x80: "Crazy Tracy's Spa",
}

# Flags the game sets when a check is done (see the Magpie tracker): default room status + $10
MASK_OVERRIDES = {
    '0x106': 0x20, '0x12B': 0x20, '0x15A': 0x20, '0x166': 0x20, '0x185': 0x20, '0x1E4': 0x20, '0x1BC': 0x20,
    '0x1E0': 0x20, '0x1E1': 0x20, '0x1E2': 0x20, '0x223': 0x20, '0x234': 0x20, '0x2A3': 0x20, '0x2FD': 0x20,
    '0x1F5': 0x06, '0x301-0': 0x10, '0x301-1': 0x10,
}
ADDRESS_OVERRIDES = {
    '0x1F5': 0xDB7D, '0x223': 0xDA2E, '0x169': 0xD97C,
}
ALTERNATE_ADDRESSES = {'0x0F2': 0xD8B2}
UNTRACKED = {'None', '0x2A1-2'}


def checkFlag(name_id):
    """(address, mask, alternate address or 0) of a check, None if it cannot be tracked."""
    if name_id in UNTRACKED or name_id not in checkMetadataTable:
        return None
    room = ownrooms.roomOf(name_id.split('-')[0])
    if room >= OWN_FIRST:
        address = OWN_STATUS + room - OWN_FIRST
    elif room >= 0x300:
        address = 0xDDE0 + room - 0x300  # color dungeon
    else:
        address = 0xD800 + room
    address = ADDRESS_OVERRIDES.get(name_id, address)
    second_shop_item = 0x200 <= room < 0x300 and name_id.endswith('-1')  # (patches/shop.py)
    mask = 0x20 if ('Trade' in name_id or 'Owl' in name_id or second_shop_item) else 0x10
    mask = MASK_OVERRIDES.get(name_id, mask)
    return address, mask, ALTERNATE_ADDRESSES.get(name_id, 0)


# The mermaid statue moves away: its stairs are not in the room's data
STATUE_CAVE = {0x297: 0xE9}
# Where a fall outside leads into a cave, the same with shuffled entrances: the pit in the mountains, Lanmola's sinkhole
DROPS = {0x1E: "heartpiece_swim_cave", 0xCE: "desert_cave"}


def checkCells(rom, logic):
    """Map cell of every check: where you go on the overworld to reach it (the first door, if there are several)."""
    return {item: min(cells) for item, cells in checkDoors(rom, logic, drops=False).items()}


def doorsInRom(rom, mapping):
    """[(cell, an interior its door leads to)], for worlds that are not Koholint. mapping: the shuffled entrances, not in the ROM yet"""
    names = {}
    for name, info in ENTRANCE_INFO.items():
        if info.target is not None:
            names.setdefault(info.target, []).append(name + ":inside")
    return sorted({(room, mapping.get(name[:-7], name)) for room in range(0x100) for warp in RoomEditor(rom, room).getWarps() for name in names.get(warp.room, ())})


def checkDoors(rom, logic, drops=True, koholint=True, through=None, shuffled=False):
    """The map cells of every check: its own, or all doors and pits that lead to it. koholint: the doors are where the game has them.
    through: gets {(check, cell): the interiors that this cell's doors lead to} (patches/zoommap.py). shuffled: the ROM's doors are, by now"""
    through = {} if through is None else through
    world = logic.world
    entrances = getattr(world, "entrances", {})
    mapping = getattr(logic.world_setup, "entrance_mapping", None) or {}
    outside = {e.location for n, e in entrances.items() if not n.endswith(":inside") and e.location}
    # The ways from one interior into another the wild modes make: another door's business, if it has one
    crossings = {(entrances[source].location, entrances[target].location) for source, target in mapping.items()
                 if source.endswith(":inside") and target.endswith(":inside") and source in entrances and target in entrances}
    door_of_target = {}  # interior entrance name -> cell of the door that leads to it
    cells = {}   # check -> the cells of the doors into its interior
    beyond = {}  # check -> the cell of the first door that leads there through other interiors
    ways = [(ENTRANCE_INFO[source].room, target) for source, target in mapping.items()
            if source in ENTRANCE_INFO and target.endswith(":inside")]
    if not koholint:
        ways, drops = [(door, target) for door, target in doorsInRom(rom, {} if shuffled else mapping) if target in entrances], False
    for door, target in sorted(ways) + ([(cell, name + ":inside") for cell, name in DROPS.items()] if drops else []):
        door_of_target.setdefault(target[:-7], door)
        start = entrances[target].location if target in entrances else None
        if start is None:
            continue
        for past in (False, True):
            seen = {start}
            todo = [start]
            while todo:
                location = todo.pop()
                for item in location.items:
                    through.setdefault((item, door), set()).add(target[:-7])
                    if past:
                        beyond.setdefault(item, door)
                    else:
                        cells.setdefault(item, set()).add(door)
                for other, _ in location.connections:
                    if other not in seen and other not in outside and (past or (location, other) not in crossings):
                        seen.add(other)
                        todo.append(other)
    for item, door in beyond.items():
        cells.setdefault(item, {door})

    result = {}
    for item in logic.iteminfo_list:
        if isinstance(item, KeyLocation) or item.room is None:
            continue
        if item.room < 0x100:
            result[item] = {item.room}
        elif item in cells:
            result[item] = cells[item]
        else:
            # Reached in another way (a hole, a jump): the door of the interior with this room
            for name, info in ENTRANCE_INFO.items():
                if info.target == item.room and name in door_of_target:
                    result[item] = {door_of_target[name]}
                    break
            else:
                if not koholint:
                    continue
                for name, info in ENTRANCE_INFO.items():
                    if info.target == item.room:
                        result[item] = {info.room}
                        break
    # Doors that never shuffle and that the logic does not know (well, fishing pond, fisher under the bridge): use the rooms' own data
    lost = [item for item in logic.iteminfo_list if not isinstance(item, KeyLocation) and item.room is not None and item not in result
            and (item.location is None or item.location.dungeon is None)]
    if lost:
        doors = dict(STATUE_CAVE)
        for room in range(0x100):
            for warp in RoomEditor(rom, room).getWarps():
                doors.setdefault(warp.room, room)
        for item in lost:
            if item.room not in doors:
                doors.update({item.room: warp.room for warp in RoomEditor(rom, item.room).getWarps() if warp.room < 0x100})
            if item.room in doors:
                result[item] = {doors[item.room]}
    return result



def _cellNameIds(rom):
    """The region name (text id) of every cell. Shops, houses and dungeon doors belong to the region around them"""
    names = rom.banks[1][0x18C9:0x18C9 + 64]
    result = []
    for cell in range(256):
        if cell in (0x24, 0x34):
            text_id = 0x76  # Goponga Swamp (like the game's own exception)
        else:
            text_id = names[((cell >> 1) & 7) | ((cell >> 2) & 0x38)]
        result.append(text_id)
    return result


def _name(rom, text_id):
    if text_id in SHORT_NAMES:
        return SHORT_NAMES[text_id]
    text = rom.texts[text_id]
    if isinstance(text, int):
        return ""
    text = bytes(text).split(b"\xff")[0].decode("latin1").replace("^", "'")
    text = " ".join(text.split())
    while len(text) > WIDTH:
        text = text.rsplit(" ", 1)[0] if " " in text else text[:WIDTH]
    return text


def _db(data, per_line=16):
    data = list(data)
    return "\n".join("    db   " + ", ".join("$%02X" % b for b in data[i:i + per_line]) for i in range(0, len(data), per_line))


WARP_HOLES = [(0x01, "Turtle Rock Hole"), (0x2C, "Waterfall Hole"), (0x95, "Ukuku Hole"), (0xEC, "Village Hole")]
DUNGEON_NAMES = {"d1": "D1 Tail Cave", "d2": "D2 Bottle Grotto", "d3": "D3 Key Cavern", "d4": "D4 Angler's Tunnel",
                 "d5": "D5 Catfish's Maw", "d6": "D6 Face Shrine", "d7": "D7 Eagle's Tower", "d8": "D8 Turtle Rock",
                 "d0": "D0 Color Dungeon"}
DUNGEONS = ["d1", "d2", "d3", "d4", "d5", "d6", "d7", "d8", "d0"]


def _roomStatus(room):
    if room >= 0x300:
        return 0xDDE0 + room - 0x300
    return 0xD800 + room


def dungeonDoor(mapping, name):
    """The overworld door that leads to this dungeon. In wild modes it can be another building's door"""
    door = next((source for source, target in mapping.items() if target == name + ":inside"), name)
    return door[:-len(":inside")] if door.endswith(":inside") else door


def shuffledDungeonDoors(logic):
    """The map cell of the door to each dungeon of COLUMN_DUNGEONS ($FF: none); None if they are where they always are"""
    mapping = getattr(logic.world_setup, "entrance_mapping", None) or {}
    doors = {n: dungeonDoor(mapping, "d%d" % n) for n in COLUMN_DUNGEONS}
    if all(door == "d%d" % n for n, door in doors.items()):
        return None
    return [ENTRANCE_INFO[doors[n]].room if doors[n] in ENTRANCE_INFO else 0xFF for n in COLUMN_DUNGEONS]


def warpDestinations(rom, logic, dungeons):
    """(cell, unlock address or 0, unlock mask, category, map, room, x, y, position tile, z, name)"""
    result = [(0x45, 0, 0, 0x00, 0x00, 0x45, 0x38, 0x60, 0x53, 0, "Manbo's Pond")]  # Manbo's pond, like the song does
    for cell, name in WARP_HOLES:  # found when the screen was visited, like the warp holes themselves
        result.append((cell, 0xD800 + cell, 0x80, 0x00, 0x00, cell, 0x68, 0x70, 0x66, 0x78, name))
    if dungeons:
        mapping = getattr(logic.world_setup, "entrance_mapping", None) or {}
        for name in DUNGEONS:
            door = dungeonDoor(mapping, name)
            info = ENTRANCE_INFO[name]
            rooms = [info.room] + ([info.alt_room] if info.alt_room is not None else [])
            warp = next(w for room in rooms for w in RoomEditor(rom, room).getWarps() if w.room == info.target)
            tile = ((warp.target_y - 8) & 0xF0) | (warp.target_x >> 4)
            # unlocked when the first room of the dungeon was visited
            result.append((ENTRANCE_INFO[door].room, _roomStatus(info.target), 0x80, warp.warp_type, warp.map_nr,
                           info.target & 0xFF, warp.target_x, warp.target_y, tile, 0, DUNGEON_NAMES[name]))
    return result


def addMapBar(rom, logic, *, show_checks=True, warps=None, notes=False, skip_fishing=False, world=None, chain=None, zoom=False, page_names=None):
    """show_checks: show the bar. warps: None, "holes" or "dungeons": Manbo's Mambo opens the map to warp. notes: map notes are on
    world: patches/worldmap.py World, when it is not Koholint: always with the bar
    zoom: with patches/zoommap.py. The names are in the bar then, as A zooms in. page_names: other names of dungeons
    chain: Dungeon chain's steps (patches/dungeon.py chainPage), whose page takes the world map's place"""
    if world:
        group_names = sorted(set(world.names))
        group_of_cell = [group_names.index(name) for name in world.names]
    else:
        name_ids = _cellNameIds(rom)
        groups = sorted(set(name_ids))
        group_of_cell = [groups.index(i) for i in name_ids]
        group_names = [_name(rom, i) for i in groups]

    checks = [Checks() for _ in group_names]
    dungeon_checks = {n: Checks() for n in COLUMN_DUNGEONS}
    cells = checkDoors(rom, logic, koholint=not world) if show_checks else {}
    for item in logic.iteminfo_list if show_checks else ():
        if isinstance(item, KeyLocation) or item.room is None:
            continue
        dungeon = item.location.dungeon if item.location is not None else None
        if dungeon in dungeon_checks:
            lists = [dungeon_checks[dungeon]]  # counted on the dungeon's own map page
        else:  # (a cave with doors in two areas counts in both)
            lists = [checks[area] for area in {group_of_cell[cell] for cell in cells.get(item, ())}]
        for of in lists:
            if isinstance(item, Pot):  # pots, bushes, rocks, trees, enemies
                of.addSpot(item.index)
                continue
            flag = checkFlag(item.nameId)
            if flag is not None:
                of.addFlag(flag)
            if skip_fishing and item.nameId == "0x2B1":  # his other 4 fish
                for mask in FISH_JUNK:
                    of.addFlag((FISH_STATUS, mask, 0))
    if show_checks:  # (the lists: the dungeons as COLUMN_DUNGEONS, then the areas)
        addCheckCount(rom, [dungeon_checks[n] for n in COLUMN_DUNGEONS] + checks)

    # Glyphs: tile 0 is the space
    line2_texts = []
    destinations = warpDestinations(rom, logic, warps == "dungeons") if warps else []
    warp_names = [("< %s >" if len(d[10]) + 4 <= WIDTH else "<%s>") % d[10] for d in destinations]
    for n in warp_names:
        assert len(n) <= WIDTH, n
    # Work in dialog codepoints: the font has ' at ^ and the arrows at $F0-$F3
    def codepoints(text):
        return "".join({"'": "^", "<": "\xf2", ">": "\xf3"}.get(c, c) for c in text)
    dungeon_names = {n: (page_names or {}).get(n, DUNGEON_NAMES["d%d" % n]) for n in COLUMN_DUNGEONS}
    door_names = list(dungeon_names.values())  # (the dungeon pages' names: DoorNames)
    layouts = getattr(getattr(logic.world_setup, "doors", None), "layouts", None) or {}
    floors = [len(layouts.get(n, ())) // 64 or 1 for n in COLUMN_DUNGEONS]
    used = set(codepoints("".join(group_names + line2_texts + warp_names + door_names)) + "0123456789/")
    if max(floors) > 1:
        used |= set("Floor")
    if chain:
        used |= set(codepoints("".join(step.name for step in chain) + "Dungeon Chain?") + CHECK + LINK)
    if notes:
        import patches.mapnotes
        used |= set(patches.mapnotes.CHARSET)
    charset = " " + "".join(sorted(used - {" "}))
    assert len(charset) <= 0x60, len(charset)  # $60-$7F: the minimap tiles of the dungeon pages
    tile_of = {c: n for n, c in enumerate(charset)}
    codepoint_map = rom.banks[CODEPOINT_MAP_BANK][CODEPOINT_MAP_ADDR - 0x4000:CODEPOINT_MAP_ADDR - 0x4000 + 256]
    font = rom.banks[FONT_BANK][FONT_ADDR - 0x4000:]
    glyphs = b""
    for c in charset:
        glyphs += _fontGlyph(font, codepoint_map, c)

    def tiles(text):
        return [tile_of[c] for c in codepoints(text)]

    def centered(text):
        left = (WIDTH - len(text)) // 2
        return [0] * left + tiles(text) + [0] * (WIDTH - left - len(text))

    data = []
    data.append("GroupOfCell:\n" + _db(group_of_cell))
    data.append("GroupNames:\n" + "\n".join("    dw   GroupName%d" % n for n in range(len(group_names))))
    for n, name in enumerate(group_names):
        data.append("GroupName%d:\n" % n + _db([len(name)] + tiles(name)))
    data.append("BarGlyphs:\n" + _db(glyphs))
    data.append("WarpNames:\n" + "\n".join("    dw   WarpName%d" % n for n in range(len(warp_names))))
    for n, name in enumerate(warp_names):
        data.append("WarpName%d:\n" % n + _db([len(name)] + tiles(name)))
    body = []
    for n, (cell, address, mask, category, map_nr, room, x, y, tile, z, name) in enumerate(destinations):
        body += [cell, address & 0xFF, address >> 8, mask, category, map_nr, room, x, y, tile, z, n]
    data.append("WarpTable:\n" + _db(body + [0xFF]))
    data.append("MarkerTile:\n" + _db(MARKER_TILE))
    # The cell of the door that leads into each dungeon (shuffled entrances too)
    mapping = getattr(logic.world_setup, "entrance_mapping", None) or {}
    doors = []
    for index, n in enumerate(COLUMN_DUNGEONS):
        name = "d%d" % n
        source = dungeonDoor(mapping, name)
        if source in ENTRANCE_INFO and not world:
            doors += [ENTRANCE_INFO[source].room, index]
    for cell, n in world.doors if world else ():
        doors += [cell, COLUMN_DUNGEONS.index(n)]
    data.append("DungeonDoors:\n" + _db(doors + [0xFF]))
    data.append("DoorNames:\n" + "\n".join("    dw   DoorName%d" % n for n in COLUMN_DUNGEONS))
    for n in COLUMN_DUNGEONS:
        name = dungeon_names[n]
        data.append("DoorName%d:\n" % n + _db([len(name)] + tiles(name)))
    if show_checks:
        changed = getattr(logic.world_setup, "doors", None)
        addCompassCount(rom, 0xFE if changed and 7 in changed.links else 0x06)  # (Eagle's Tower. Crossed doors shows it like the others)
    farcall = binascii.unhexlify(ASM("""
        ld   [$2100], a
        call jumpHL
        ld   a, $%02X
        ld   [$2100], a
        ret
    jumpHL:
        jp   hl
    """ % BANK, FARCALL_RAM))
    data.append("FarCallRam:\n" + _db(farcall))
    data.append("PageFloors:\n" + _db(floors))
    data.append("CodepointToTile:\n" + _db(tile_of.get(chr(n), 0) for n in range(256)))
    constants = "".join("%s := %d\n" % item for item in [
        ("SLASH", tile_of["/"]), ("CHECK_COUNT", banks.CHECK_COUNT), ("MAP_BANK", BANK),
        ("DIGIT0", tile_of["0"]), ("GLYPH_BYTES", len(glyphs)), ("BAR_ATTR", BAR_ATTR), ("WIDTH", WIDTH),
        ("CHECKS_ON", 1 if show_checks or world or zoom else 0), ("WORLD_BUTTONS", 0x6F if show_checks or world or zoom else 0x7F),
        ("ZOOM_BANK", banks.ZOOM_MAP), ("ZOOM_CODE", 0x70), ("WARP_COUNT", max(1, len(destinations))), ("PAGE_BUTTONS", 0xA0 if notes else 0xE0), ("NOTES_ON", 1 if notes else 0), ("NOTE_LINE", 15),
        ("MINI_TILE0", 0x60), ("FARCALL_RAM", FARCALL_RAM), ("FARCALL_RAM_SIZE", len(farcall)), ("PAGES_BANK", PAGES_BANK), ("PAGES_ADDR", PAGES_ADDR), ("COLUMN_COUNT", len(COLUMN_DUNGEONS)),
        ("SCROLL_X", 0), ("SHIFT_X", 0), ("SHIFT_X_UNDO", 0), ("BAR_ROW1", 0x9BE0), ("BAR_ROW2", 0x9800)])

    assembler.const("DOORS_SHUFFLED", 1 if (world.secret if world else shuffledDungeonDoors(logic)) else 0)
    assembler.const("CHECKS_COUNTED", 1 if show_checks else 0)
    assembler.const("FLOORS", 1 if max(floors) > 1 else 0)
    assembler.const("CHAIN", 1 if chain else 0)
    assembler.const("ZOOM", 1 if zoom else 0)
    asm = Assembler()
    asm.process(constants + CODE + "\n".join(data) + "\n", base_address=ADDR, bank=BANK)
    asm.link()
    sections = list(asm.getSections())
    assert len(sections) == 1
    code = sections[0].data
    assert ADDR + len(code) <= (CHAIN_ADDR + 0x4000 if chain else END), "map bar too large: %d bytes" % len(code)
    bank = rom.banks[BANK]
    assert all(b == 0 for b in bank[ADDR - 0x4000:ADDR - 0x4000 + len(code)]), "bank $3D space for the map bar is not free"
    bank[ADDR - 0x4000:ADDR - 0x4000 + len(code)] = code
    pages_data = []
    pages_data.append("PageMapIds:\n" + _db([0, 1, 2, 3, 4, 5, 6, 7, 0xFF]))
    pages_data.append("PageFloors:\n" + _db(floors))
    pages_data.append("FloorName:\n" + _db(tiles("Floor ") if max(floors) > 1 else [0]))
    pages_data.append("PageNames:\n" + "\n".join("    dw   PageName%d" % n for n in COLUMN_DUNGEONS))
    for n in COLUMN_DUNGEONS:
        name = dungeon_names[n]
        pages_data.append("PageName%d:\n" % n + _db([len(name)] + tiles(name)))
    # the pause screen minimap tiles the game uses: $D0-$DF (rooms by their doorways), $ED-$EF (chest, boss, room)
    pages_data.append("MinimapTiles:\n" + _db(rom.banks[0x32][0x3E00:0x3F00] + rom.banks[0x32][0x3FD0:0x4000]))
    trampoline = ASM("""
        ld   a, $02
        ld   [$2100], a
        call $6709          ; LoadMinimap
        ld   a, $%02X
        ld   [$2100], a
        ret
    """ % PAGES_BANK, MINIMAP_RAM)
    trampoline = binascii.unhexlify(trampoline)
    pages_data.append("MinimapTrampoline:\n" + _db(trampoline))
    if chain:
        pages_data.append("ChainSteps:\n" + "\n".join("    db   $%02X, $%02X, $%02X, $%02X\n    dw   ChainName%d" % (
            step.status & 0xFF, step.status >> 8, step.map, step.room, n) for n, step in enumerate(chain)))
        for n, name in enumerate([step.name for step in chain] + ["???"]):
            assert len(name) <= CHAIN_WIDTH - 1, name
            pages_data.append("ChainName%d:\n" % n + _db(tiles(name) + [0] * (CHAIN_WIDTH - 1 - len(name))))
        pages_data.append("ChainTitle:\n" + _db([13] + tiles("Dungeon Chain")))
    constants_pages = "".join("%s := %d\n" % item for item in [
        ("DIGIT0", tile_of["0"]), ("SLASH", tile_of["/"]), ("MINI_TILE0", 0x60), ("MINIMAP_TRAMPOLINE_SIZE", len(trampoline)), ("BAR_ATTR", BAR_ATTR),
        ("WIDTH", WIDTH), ("BAR_ROW1", 0x9BE0), ("BAR_ROW2", 0x9800), ("MINIMAP_RAM", MINIMAP_RAM),
        ("COLUMN_COUNT", len(COLUMN_DUNGEONS)), ("CHAIN_WIDTH", CHAIN_WIDTH), ("CHECK_TILE", tile_of.get(CHECK, 0)), ("LINK_TILE", tile_of.get(LINK, 0)),
        ("CHAIN_STEPS", len(chain or ())), ("CHAIN_ROWS", 1 if len(chain or ()) > 7 else 2)])
    pages = Assembler()
    pages.process(constants_pages + "    jp   DrawPageFar\n" + PAGES_CODE + (CHAIN_CODE.replace("ChainUnknown", "ChainName%d" % len(chain)) if chain else "") + DRAW_PAGE_CODE + "\n".join(pages_data) + "\n", base_address=PAGES_ADDR, bank=PAGES_BANK)
    pages.link()
    pages_code = list(pages.getSections())[0].data
    assert PAGES_ADDR + len(pages_code) <= 0x8000, "map pages too large"
    pbank = rom.banks[PAGES_BANK]
    assert all(b == 0 for b in pbank[PAGES_ADDR - 0x4000:PAGES_ADDR - 0x4000 + len(pages_code)])
    pbank[PAGES_ADDR - 0x4000:PAGES_ADDR - 0x4000 + len(pages_code)] = pages_code

    start_hook, _ = asm.getLabel("MapBarStart")
    end_hook, _ = asm.getLabel("MapBarEnd")
    song_hook, _ = asm.getLabel("SongHook")

    # Bank 0 trampolines in the unused bytes before $0100 (patches/core.py's frame counter ends at $00CC)
    tramp_addr = TRAMPOLINE_ADDR
    tramp = binascii.unhexlify(ASM("""
    start:
        ld   a, $%(bank)02X
        ld   [$2100], a
        call $%(start)04X
        ld   a, $01
        ld   [$2100], a
        ld   a, [$0005]     ; the instruction the call replaced
        ret  nc
        pop  hl             ; carry: we warp, skip the rest of the map handler
        ret
    end:
        call $5C49          ; the call the jump replaced
        ld   a, $%(bank)02X
        ld   [$2100], a
        call $%(end)04X
        ld   a, $01
        ld   [$2100], a
        ret
    song:
        ld   a, $%(bank)02X
        ld   [$2100], a
        call $%(song)04X
        push af
        ld   a, $02
        ld   [$2100], a
        pop  af
        ret
    """ % {"bank": BANK, "start": start_hook, "end": end_hook, "song": song_hook}, tramp_addr))
    assert tramp_addr + len(tramp) <= 0x100, "no room for the map bar trampolines"
    assert all(b == 0 for b in rom.banks[0][tramp_addr:tramp_addr + len(tramp)])
    rom.banks[0][tramp_addr:tramp_addr + len(tramp)] = tramp
    end_tramp = tramp_addr + 19
    song_tramp = end_tramp + 17

    # WorldMapInteractiveHandler: "ld a, [ROM_DebugTool3]" at the start, "call func_001_5C49" at the end
    rom.patch(0x01, 0x171C, ASM("ld a, [$0005]"), ASM("call $%04X" % tramp_addr))
    rom.patch(0x01, 0x181E, ASM("call $5C49"), ASM("jp $%04X" % end_tramp))
    # WorldMapState4Handler (the map fades in): the same start, for the first page. The bytes are a debug feature's, off
    rom.patch(0x01, 0x1722, "F0CCCB7F2809AF", ASM("call $%04X\nld a, [$C16B]\nret" % tramp_addr))
    rom.patch(0x01, 0x170E, ASM("ld a, [$C16B]"), ASM("call $5722"))
    # WorldMapState0Handler, a new visit: no page yet (the save menu can end a visit)
    rom.patch(0x01, 0x1729, "EA96DB3CEA95DBC9", ASM("xor a\nld [$DEF2], a\njp $44D6"), fill_nop=True)
    rom.patch(0x01, 0x1648, ASM("call $44D6"), ASM("call $5729"))
    if warps:
        # The ocarina: "ld a, [wSelectedSongIndex]" before Manbo's Mambo starts its warp
        rom.patch(0x02, 0x0AB6, ASM("ld a, [$DB4A]"), ASM("call $%04X" % song_tramp))
        # A warp hole (bank $19 func_019_5DAC, Link lifted up): open the warp menu instead of going to the next
        # visited hole. B there goes back out of the same hole.
        hole = ASM("""
            ld   a, $A5
            ld   [$DEEE], a     ; wWarpMenu
            ld   a, $5A
            ld   [$DEEF], a
            ld   a, $FF
            ld   [$DEF0], a     ; wWarpSel: the hole, chosen on the map
            ld   a, $01
            ld   [$DEF4], a     ; wWarpFromHole
            ld   [$D45F], a     ; a new visit of the map (map notes)
            xor  a
            ld   [$C16B], a
            ld   [$C16C], a
            ld   [$DB96], a
            ld   [$C167], a
            ld   [$C11C], a     ; wLinkMotionState: normal again
            ldh  [$FF9C], a     ; hLinkPhysicsModifier
            ld   a, $07         ; GAMEPLAY_WORLD_MAP
            ld   [$DB95], a
            ret
        """, HOLE_STUB)
        start = HOLE_STUB - 0x4000
        assert all(b == 0 for b in rom.banks[0x19][start:start + len(hole) // 2]), "bank $19 space for the warp holes is not free"
        rom.patch(0x19, start, "00" * (len(hole) // 2), hole)
        rom.patch(0x19, 0x1DBC, 0x1DF7, ASM("jp $%04X" % HOLE_STUB), fill_nop=True)

COMPASS_BANK, COMPASS_ADDR, COMPASS_END = 0x37, 0x6800, 0x6C00
COMPASS_STUB = 0x7FE0  # bank $20
COMPASS_TILE = 0x50  # 12 tiles in VRAM bank 1 ($9500): 0-9, "/", empty


def addCompassCount(rom, split_map):
    """With a dungeon's compass, the pause screen shows "3/12" (checks done/checks) above its map (patches/checkcount.py).
    split_map: the map that is shown in four parts, up to that row ($FE: none). There it is between them"""
    import patches.controls
    codepoint_map = rom.banks[CODEPOINT_MAP_BANK][CODEPOINT_MAP_ADDR - 0x4000:CODEPOINT_MAP_ADDR - 0x4000 + 256]
    font = rom.banks[FONT_BANK][FONT_ADDR - 0x4000:]
    glyphs = b""
    for c in "0123456789/":
        glyphs += bytes(b ^ 0xFF for b in _fontGlyph(font, codepoint_map, c))  # dark letters like the pause screen digits
    glyphs += bytes(16)  # empty
    data = []
    data.append("CompassGlyphs:\n" + _db(glyphs))
    asm = Assembler()
    asm.process("COMPASS_TILE := %d\nSPLIT_MAP := %d\n" % (COMPASS_TILE, split_map) + "CHECK_COUNT := %d\n" % banks.CHECK_COUNT + COMPASS_CODE + "\n".join(data) + "\n",
                base_address=COMPASS_ADDR, bank=COMPASS_BANK)
    asm.link()
    code = list(asm.getSections())[0].data
    assert COMPASS_ADDR + len(code) <= COMPASS_END, "compass count too large: %d bytes" % len(code)
    bank = rom.banks[COMPASS_BANK]
    assert all(b == 0 for b in bank[COMPASS_ADDR - 0x4000:COMPASS_ADDR - 0x4000 + len(code)])
    bank[COMPASS_ADDR - 0x4000:COMPASS_ADDR - 0x4000 + len(code)] = code
    entry, _ = asm.getLabel("CompassCount")
    patches.controls.addFarCall37(rom)
    stub = ASM("""
        call $5EB5          ; the call this replaces
        ld   hl, $%04X
        jp   $%04X          ; FarCall37
    """ % (entry, patches.controls.FARCALL_ADDR), COMPASS_STUB)
    rom.patch(0x20, COMPASS_STUB - 0x4000, "00" * (len(stub) // 2), stub)
    # InventoryInteractiveHandler, every frame of the pause screen
    rom.patch(0x20, 0x23C4, ASM("call $5EB5"), ASM("call $%04X" % COMPASS_STUB))


COMPASS_CODE = """
COUNT_PLACE     := $9C00 + 7 * 32 + 11
SPLIT_PLACE     := $9C00 + 11 * 32 + 11
COUNT_WIDTH     := 7

CompassCount:
    ld   a, [$DBA5]         ; wIsIndoor
    and  a
    ret  z
    ldh  a, [hDungeonNow]   ; (patches/crossed.py)
    cp   $FF
    jr   z, .color
    cp   $08
    ret  nc
    ld   c, a
    ld   l, a
    ld   h, $00
    ld   d, h
    ld   e, l
    add  hl, hl
    add  hl, hl
    add  hl, de             ; * 5
    ld   de, $DB17          ; wDungeonItemFlags + 1: compass
    add  hl, de
    ld   a, [hl]
    jr   .haveCompass
.color:
    ld   c, $08
    ld   a, [$DDDB]         ; color dungeon compass
.haveCompass:
    and  a
    ret  z
    push bc                 ; c: the dungeon's list
    ; digits and "/" once: tiles and attributes
    ld   a, $01
    ldh  [$FF4F], a
    call CountPlace
    call WaitVRAM
    ld   a, [hl]
    cp   $09
    jr   z, .tilesThere
    ld   hl, CompassGlyphs
    ld   de, $9000 + COMPASS_TILE * 16
    ld   bc, 12 * 16
.glyph:
    call WaitVRAM
    ldi  a, [hl]
    ld   [de], a
    inc  de
    dec  bc
    ld   a, b
    or   c
    jr   nz, .glyph
    call CountPlace
    ld   b, COUNT_WIDTH
.attr:
    call WaitVRAM
    ld   a, $09             ; VRAM bank 1, palette 1
    ldi  [hl], a
    dec  b
    jr   nz, .attr
.tilesThere:
    xor  a
    ldh  [$FF4F], a
    ; "done/checks" in a buffer, then to the screen
    ld   hl, $DEDA
    ld   d, COUNT_WIDTH
    ld   a, COMPASS_TILE + 11 ; empty
.fill:
    ldi  [hl], a
    dec  d
    jr   nz, .fill
    pop  bc
    ld   e, c
    ld   b, COMPASS_TILE
    ld   d, COMPASS_TILE + 10 ; "/"
    ld   a, [$DE04]         ; wFarcallReturnBank
    push af
    ld   a, CHECK_COUNT
    ld   [$DE01], a
    ld   a, $40
    ld   [$DE02], a
    xor  a
    ld   [$DE03], a
    ld   a, $37
    ld   [$DE04], a
    call $0BD7              ; Farcall
    pop  af
    ld   [$DE04], a
    call CountPlace
    ld   d, h
    ld   e, l
    ld   hl, $DEDA
    ld   b, COUNT_WIDTH
.write:
    call WaitVRAM
    ldi  a, [hl]
    ld   [de], a
    inc  de
    dec  b
    jr   nz, .write
    ret

CountPlace:                 ; -> hl
    ldh  a, [hDungeonNow]
    cp   SPLIT_MAP
    ld   hl, COUNT_PLACE
    ret  nz
    ld   hl, SPLIT_PLACE
    ret

WaitVRAM:
    ldh  a, [$FF41]
    and  $02
    jr   nz, WaitVRAM
    ret
"""


CODE = """
wBarShifted     := $DED8    ; 1: the sprites in the OAM buffer were moved down
wBarCell        := $DED9    ; cell shown in the bar, $FF: draw again
wBarLine        := $DEDA    ; 20 tiles
wWarpMenu       := $DEEE    ; $A5 (and $5A in wWarpMenu2): the map was opened by Manbo's Mambo, A warps
wWarpMenu2      := $DEEF
wWarpSel        := $DEF0    ; selected warp, $FF: not yet
wWarpFromHole   := $DEF4    ; 1: the warp menu was opened by falling into a warp hole
hPressedMask    := $FFCB
hBaseScrollY    := $FF97
hBaseScrollX    := $FF96
wMapPage        := $DEF2    ; 0: the world map, 1-9: the map of D1-D8, D0
wMapFloor       := $DEF1    ; the floor of it that is shown, from 0
wPageDirty      := $DEF3    ; 1: draw the page. PAGE_BACK: Start brought the world map back
PAGE_BACK       := $80
wZoomLevel      := $DEF7    ; (patches/zoommap.py)
wZoomCell       := $DEF8
hIsSideScrolling := $FFF9
wDialogState    := $C19F
hJoypad         := $FFCC
hFrameCounter   := $FFE7
hLinkPositionX  := $FF98
hLinkPositionY  := $FF99
wCursor         := $DBB4
wGameplayType   := $DB95
wGameplaySub    := $DB96
wSelectHeld     := $D45F
rSTAT           := $FF41
rVBK            := $FF4F
ApplyMapFadeOutTransitionWithNoise := $0C7D

; Manbo's Mambo was played (bank 2). Outside of dungeons, open the map to pick a warp. a = 0 ends the song's own effect
SongHook:
    ld   a, [$DB4A]         ; wSelectedSongIndex
    cp   $01
    ret  nz
    ld   a, [$DBA5]         ; wIsIndoor
    and  a
    jr   z, .open
    ldh  a, [$FFF7]         ; hMapId: in a dungeon the song goes to its entrance, like normal
    cp   $FF
    jr   z, .normal
    cp   $0A
    jr   c, .normal
.open:
    xor  a
    ld   [$C16B], a         ; wTransitionSequenceCounter
    ld   [$C16C], a
    ld   [wGameplaySub], a
    ld   a, $07             ; GAMEPLAY_WORLD_MAP
    ld   [wGameplayType], a
    ld   a, $A5
    ld   [wWarpMenu], a
    ld   a, $5A
    ld   [wWarpMenu2], a
    ld   a, $FF
    ld   [wWarpSel], a
    xor  a
    ld   [wWarpFromHole], a
    ld   a, $01
    ld   [wSelectHeld], a   ; a new visit of the map (map notes)
    xor  a
    ret
.normal:
    ld   a, $01
    ret

; Start of a map frame: move the sprites back up. Carry: Link warps, skip the rest of the map handler
MapBarStart:
    ld   a, [wGameplaySub]
    cp   $04
    jr   z, FirstPage
    xor  a
    ldh  [hBaseScrollY], a
    ldh  [hBaseScrollX], a  ; the end of the frame moves the map down again (not in the note editor)
    ld   a, [wBarShifted]
    and  a
    jr   z, .notShifted
    xor  a
    ld   [wBarShifted], a
    ld   b, $F8
    ld   d, SHIFT_X_UNDO
    call ShiftSprites
.notShifted:
    ; The map notes editor is open: its buttons are its own
    ld   a, NOTES_ON
    and  a
    jr   z, .noEditor
    ld   a, [$DE40]         ; wNoteState (patches/mapnotes.asm): 2 = editor
    cp   $02
    jr   nz, .noEditor
    and  a                  ; no carry
    ret
.noEditor:
    call InWarpMenu
    jp   z, MapPages
    ld   a, [wWarpSel]
    cp   $FF
    jr   nz, .selected
    call HoleEntry          ; fell into a warp hole: that hole, else Manbo's Pond (always there)
    ld   a, c
    ld   [wWarpSel], a
    call SelectCursor
.selected:
    ; The D-pad and A are ours: left/right pick a warp, A warps. The cursor does not move by itself.
    ldh  a, [hJoypad]
    ld   b, a
    and  $E0
    ldh  [hJoypad], a
    bit  4, b
    jr   nz, .warp
    bit  5, b               ; B after falling into a warp hole: back out of the same hole
    jr   z, .noBack
    ld   a, [wWarpFromHole]
    and  a
    jr   z, .noBack
    call HoleEntry
    ld   a, c
    ld   [wWarpSel], a
    jr   .warp
.noBack:
    bit  0, b
    call nz, NextWarp
    bit  1, b
    call nz, PrevWarp
    and  a
    ret
.warp:
    call SelectedEntry
    jp   Warp

; The map fades in: in a dungeon whose map you have, its page comes first. No carry.
FirstPage:
#IF ZOOM
    xor  a
    ld   [wZoomLevel], a
#ENDIF
    ld   a, [wPageDirty]
    cp   PAGE_BACK
    jr   z, .done
    call InWarpMenu
    jr   z, .noWarps
    ld   a, [wWarpSel]
    inc  a
    jr   z, .done
    xor  a                  ; left from a visit that the save menu ended
    ld   [wWarpMenu], a
.noWarps:
    ld   a, [wMapPage]
    and  a
    jr   nz, .done
    call CurrentPage
#IF CHAIN
    jr   c, .chain
#ELSE
    jr   c, .done
#ENDIF
    call PageThere
#IF CHAIN
    jr   nz, .page
.chain:
    ld   c, COLUMN_COUNT + 1
.page:
#ELSE
    jr   z, .done
#ENDIF
    ld   a, c
    ld   [wMapPage], a
#IF FLOORS
    call FirstFloor
#ENDIF
    xor  a
    ld   [wPageDirty], a
    ld   a, $F8
    ldh  [hBaseScrollY], a
    call SetUpBar
    call DrawPage
.done:
    and  a
    ret

; c: the page of the dungeon Link is in. Carry: he is in none.
CurrentPage:
    ld   a, [$DBA5]         ; wIsIndoor
    and  a
    jr   z, .none
    ldh  a, [hDungeonNow]
    ld   c, COLUMN_COUNT
    inc  a                  ; ($FF: the Color Dungeon, the last page)
    ret  z
    ld   c, a
    cp   COLUMN_COUNT
    ccf
    ret
.none:
    scf
    ret

; c: index of the warp table entry of the room Link is in when he fell into a warp hole, else 0
HoleEntry:
    ld   c, $00
    ld   a, [wWarpFromHole]
    and  a
    ret  z
    ld   a, [$DB54]         ; the overworld room
    ld   e, a
    ld   hl, WarpTable
.loop:
    ld   a, [hl]
    cp   $FF
    jr   z, .none
    cp   e
    ret  z
    push de
    ld   de, 12
    add  hl, de
    pop  de
    inc  c
    jr   .loop
.none:
    ld   c, $00
    ret

; hl: the entry of the selected warp
SelectedEntry:
    ld   a, [wWarpSel]
    ld   l, a
    ld   h, $00
    add  hl, hl
    add  hl, hl
    ld   d, h
    ld   e, l
    add  hl, hl
    add  hl, de             ; * 12
    ld   de, WarpTable
    add  hl, de
    ret

; Put the map cursor on the selected warp
SelectCursor:
    call SelectedEntry
    ld   a, [hl]
    ld   [wCursor], a
    ret

; The next/previous warp that was found (keeps b)
NextWarp:
    ld   c, WARP_COUNT
.loop:
    ld   a, [wWarpSel]
    inc  a
    cp   WARP_COUNT
    jr   c, .inRange
    xor  a
.inRange:
    ld   [wWarpSel], a
    call SelectedEntry
    call WarpFound
    jr   nc, SelectCursor
    dec  c
    jr   nz, .loop
    ret

PrevWarp:
    ld   c, WARP_COUNT
.loop:
    ld   a, [wWarpSel]
    and  a
    jr   nz, .inRange
    ld   a, WARP_COUNT
.inRange:
    dec  a
    ld   [wWarpSel], a
    call SelectedEntry
    call WarpFound
    jr   nc, SelectCursor
    dec  c
    jr   nz, .loop
    ret

; Start: next page. On a dungeon page, Left/Right: other dungeons, Up/Down: floors. No carry
MapPages:
    ld   a, [wDialogState]
    and  a
    jr   nz, .done          ; (without the bar: a name or a note is shown)
#IF ZOOM
    xor  a                  ; ZoomButtons
    call ZoomCall
#ENDIF
    ldh  a, [hJoypad]
    ld   b, a
    ld   a, [wMapPage]
    and  a
    ld   a, b
    jr   z, .world
    and  PAGE_BUTTONS       ; a dungeon page: only B (close) and Start, and Select (close) without notes
.world:
    and  WORLD_BUTTONS      ; Start is ours; with the bar no location name text box on A (it shows the name)
    ldh  [hJoypad], a
    ld   a, [wMapPage]
    and  a
    jr   z, .start
    bit  0, b               ; right
    jr   z, .notRight
    ld   e, $01
    call OtherDungeonPage
    jr   .done
.notRight:
    bit  1, b               ; left
    jr   z, .notLeft
    ld   e, $FF
    call OtherDungeonPage
    jr   .done
.notLeft:
#IF FLOORS
#IF CHAIN
    cp   COLUMN_COUNT + 1   ; (the chain's page has no floors)
    jr   z, .start
#ENDIF
    ld   a, b
    and  $0C                ; up: the next floor, down: the one before
    jr   z, .start
    ld   hl, PageFloors - 1
    ld   a, [wMapPage]
    add  a, l
    ld   l, a
    ld   a, h
    adc  a, $00
    ld   h, a
    ld   a, [wMapFloor]
    bit  2, b
    jr   z, .down
    inc  a
    inc  a
.down:
    dec  a
    cp   [hl]               ; (below the first: $FF)
    jr   nc, .done
    ld   [wMapFloor], a
    call ShowFloor
    jr   .done
#ENDIF
.start:
    bit  7, b
    jr   z, .done
    xor  a
    ldh  [hJoypad], a       ; (not B as well)
    call NextPage
.done:
    and  a
    ret

#IF FLOORS
; c: the page. Its floor that comes first: Link's in his dungeon, else the entrance's
FirstFloor:
    push bc
    ld   b, c
    call CurrentPage
    jr   c, .first
    ld   a, b
    cp   c
    jr   nz, .first
    ld   a, [$DBAE]         ; wIndoorRoom: the floor in bits 6 and 7
    rlca
    rlca
    and  $03
    jr   .set
.first:
    xor  a
.set:
    ld   [wMapFloor], a
    pop  bc
    ret
#ENDIF

NextPage:
    ld   a, [wMapPage]
    ld   c, a
#IF CHAIN
    cp   COLUMN_COUNT + 1
    jr   nz, .loop
    ld   c, $00
#ENDIF
.loop:
    inc  c
    ld   a, c
    cp   COLUMN_COUNT + 1
    jr   nc, PageToWorld
    call PageThere
    jr   z, .loop
ShowPage:
    ld   a, c
    ld   [wMapPage], a
#IF FLOORS
    call FirstFloor
#ENDIF
ShowFloor:
    ld   a, $01
    ld   [wPageDirty], a
    ld   a, $0A             ; the sound of a page (JINGLE_MOVE_SELECTION; some other jingles stop the music)
    ldh  [$FFF2], a
    ret
PageToWorld:
    ld   a, [wMapPage]
#IF CHAIN
    ld   c, COLUMN_COUNT + 1
    cp   c
    jr   nz, ShowPage
    ret
#ENDIF
    and  a
    ret  z                  ; no dungeon maps yet
    xor  a
    ld   [wMapPage], a
    ld   a, PAGE_BACK
    ld   [wPageDirty], a
    ld   a, $04             ; load the world map screen again
    ld   [$C16B], a
    ld   a, $01
    ld   [wGameplaySub], a
    ld   [wSelectHeld], a
    ret

; e: +1 / -1. The next / previous dungeon page (going round) whose map you have.
OtherDungeonPage:
    ld   a, [wMapPage]
    ld   c, a
    ld   b, COLUMN_COUNT
.loop:
    ld   a, c
    add  e
    jr   nz, .notBelow
    ld   a, COLUMN_COUNT
.notBelow:
    cp   COLUMN_COUNT + 1
    jr   c, .inRange
    ld   a, $01
.inRange:
    ld   c, a
    push de
    call PageThere
    pop  de
    jr   nz, ShowPage
    dec  b
    jr   nz, .loop
    ret

; c: a page (1-9) -> nz: it can be opened: Link has the map (with the zoom map: or was in the dungeon). Keeps bc
PageThere:
#IF ZOOM
    ld   a, $03             ; PageOpen
    call ZoomCall
    ld   a, [wZoomCell]
#ELSE
    push bc
    ld   a, c
    dec  a
    call PageFlags
    pop  bc
    ld   a, [hl]
#ENDIF
    and  a
    ret

#IF ZOOM
; a: a routine of patches/zoommap.py
ZoomCall:
    ld   [$DE03], a
    ld   a, [$DE04]         ; wFarcallReturnBank
    push af
    ld   a, ZOOM_BANK
    ld   [$DE01], a
    ld   a, ZOOM_CODE
    ld   [$DE02], a
    ld   a, MAP_BANK
    ld   [$DE04], a
    call $0BD7              ; Farcall
    pop  af
    ld   [$DE04], a
    ret
#ENDIF

; a: page - 1 (D1-D8, D0) -> hl: its dungeon item flags (map, then compass)
PageFlags:
    cp   $08
    jr   nz, .normal
    ld   hl, $DDDA
    ret
.normal:
    ld   l, a
    ld   h, $00
    ld   d, h
    ld   e, l
    add  hl, hl
    add  hl, hl
    add  hl, de
    ld   de, $DB16
    add  hl, de
    ret

; Blinking marker on Link's room, on the page of his dungeon (not in side view)
DrawPlace:
    call CurrentPage
    ret  c
    ld   a, [wMapPage]
    cp   c
    ret  nz
    ldh  a, [hIsSideScrolling]
    and  a
    ret  nz
#IF FLOORS
    ld   a, [$DBAE]
    rlca
    rlca
    and  $03
    ld   b, a
    ld   a, [wMapFloor]
    cp   b
    ret  nz
#ENDIF
    ldh  a, [hFrameCounter]
    and  $10
    ret  z
    ld   a, [$DBAE]         ; wIndoorRoom: row * 8 + column
    ld   b, a
    and  $38
    add  a, 16 + 6 * 8      ; (rows 5-12, all one row down for the bar)
    ld   hl, $C000
    ldi  [hl], a
    ld   a, b
    and  $07
    add  a, a
    add  a, a
    add  a, a
    add  a, 8 + 6 * 8
    ldi  [hl], a
    ld   a, $F2
    ldi  [hl], a
    ld   [hl], $08          ; VRAM bank 1, palette 0
    ret

; Draw the page of dungeon [wMapPage] (bank $3C, through a far call in RAM)
DrawPage:
    ld   hl, FarCallRam
    ld   de, FARCALL_RAM
    ld   c, FARCALL_RAM_SIZE
.copy:
    ldi  a, [hl]
    ld   [de], a
    inc  de
    dec  c
    jr   nz, .copy
    ld   a, PAGES_BANK
    ld   hl, PAGES_ADDR
    call FARCALL_RAM
    ; line 2: the checks of this dungeon, "done/checks"
    ld   a, [wMapPage]
    dec  a
    call CountLine
    ld   hl, wBarLine
    ld   de, BAR_ROW2
    ld   bc, WIDTH
    jp   CopyVRAM

; z: not in the warp menu (also when the RAM was never set)
InWarpMenu:
    ld   a, [wWarpMenu]
    cp   $A5
    jr   nz, .no
    ld   a, [wWarpMenu2]
    cp   $5A
    jr   nz, .no
    or   a                  ; nz
    ret
.no:
    xor  a                  ; z
    ret

; hl: warp table entry
Warp:
    push hl
    ld   a, $0B             ; GAMEPLAY_WORLD
    ld   [wGameplayType], a
    call ApplyMapFadeOutTransitionWithNoise
    pop  hl
    ld   de, $0004
    add  hl, de
    ldi  a, [hl]
    ld   [$D401], a         ; wWarp0MapCategory
    ldi  a, [hl]
    ld   [$D402], a         ; wWarp0Map
    ldi  a, [hl]
    ld   [$D403], a         ; wWarp0Room
    ldi  a, [hl]
    ld   [$D404], a         ; wWarp0DestinationX
    ldh  [hLinkPositionX], a
    ldi  a, [hl]
    ld   [$D405], a         ; wWarp0DestinationY
    ldh  [hLinkPositionY], a
    ldi  a, [hl]
    ld   [$D416], a         ; wWarp0PositionTileIndex
    ld   a, [hl]
    ld   [$DBC8], a         ; wMapEntrancePositionZ: fall in from above at a warp hole
    ld   a, $07
    ld   [wGameplaySub], a
    xor  a
    ld   [wWarpMenu], a
    ld   [wWarpFromHole], a
    scf
    ret

; hl: warp table entry -> no carry when found (keeps bc, de, hl)
WarpFound:
    push de
    push hl
    inc  hl
    ld   e, [hl]
    inc  hl
    ld   d, [hl]
    inc  hl
    ld   a, d
    or   e
    jr   z, .yes
    ld   a, [de]
    and  [hl]
    jr   nz, .yes
    pop  hl
    pop  de
    scf
    ret
.yes:
    pop  hl
    pop  de
    and  a
    ret

; Blinking markers on the warps that were found (sprite slots 0-11 and 14-15; 12-13 are the map's)
DrawWarpMarkers:
    ld   hl, WarpTable
    ld   de, $C000
.loop:
    ld   a, [hl]
    cp   $FF
    ret  z
    call WarpFound
    jr   c, .next
    ldh  a, [hFrameCounter]
    and  $10
    jr   z, .next
    ld   a, e
    cp   $30
    jr   nz, .slotOk
    ld   e, $38
.slotOk:
    cp   $40
    ret  nc
    ld   a, [hl]
    and  $F0
    rra
    add  a, 24
    ld   [de], a
    inc  de
    ld   a, [hl]
    and  $0F
    add  a, a
    add  a, a
    add  a, a
    add  a, 24
    ld   [de], a
    inc  de
    ld   a, $F2
    ld   [de], a
    inc  de
    ld   a, $08             ; VRAM bank 1, palette 0
    ld   [de], a
    inc  de
.next:
    push de
    ld   de, 12
    add  hl, de
    pop  de
    jr   .loop

; End of a map frame
MapBarEnd:
    ld   a, [wGameplaySub]
    cp   $05
    jr   z, .open
    xor  a                  ; the map closes
    ldh  [hBaseScrollY], a
    ldh  [hBaseScrollX], a
    ld   [wMapPage], a
    call InWarpMenu
    jr   z, .noSong
    ld   a, [wWarpFromHole]
    and  a
    jr   nz, .noSong
    ldh  a, [$FFB0]         ; hDefaultMusicTrack: Manbo's Mambo stopped it
    ld   [$D368], a         ; wMusicTrackToPlay
.noSong:
    xor  a
    ld   [wWarpMenu], a
    ld   hl, wBarLine       ; the row above the screen: empty again
    ld   c, WIDTH
    ld   a, $7E
.empty:
    ldi  [hl], a
    dec  c
    jr   nz, .empty
    ld   hl, wBarLine
    ld   de, BAR_ROW1
    ld   bc, WIDTH
    call CopyVRAM
    ld   a, $01
    ldh  [rVBK], a
    ld   hl, BAR_ROW1
    ld   b, WIDTH
.attrs:
    ldh  a, [rSTAT]
    and  $02
    jr   nz, .attrs
    ldi  [hl], a
    dec  b
    jr   nz, .attrs
    ldh  [rVBK], a          ; (0)
    ret
.open:
    ld   a, [wMapPage]
    and  a
    jr   nz, .bar           ; (a dungeon page has the bar, with its name)
    ld   [wPageDirty], a
    call InWarpMenu
    jr   nz, .bar
    ld   a, CHECKS_ON
    and  a
    ret  z                  ; no bar
.bar:
    call InWarpMenu
    jr   z, .noWarpMenu
    ld   a, [wWarpSel]
    cp   $FF
    call nz, SelectCursor   ; the cursor stays on the selected warp (holding a direction moves it in the game)
    call DrawWarpMarkers
.noWarpMenu:
    ld   a, $F8
    ldh  [hBaseScrollY], a
    ld   a, SCROLL_X
    ldh  [hBaseScrollX], a
    ld   a, $01
    ld   [wBarShifted], a
    ld   b, $08
    ld   d, SHIFT_X
    call ShiftSprites

    call SetUpBar

#IF ZOOM
    ld   a, [wZoomLevel]
    and  a
    call nz, HideSprites
#ENDIF
    ; A dungeon page: no sprites, drawn once
    ld   a, [wMapPage]
    and  a
    jr   z, .worldPage
    call HideSprites
    call DrawPlace
    ld   a, [wPageDirty]
    and  a
    ret  z
    xor  a
    ld   [wPageDirty], a
    jp   DrawPage
.worldPage:

    ld   a, [wCursor]
    ld   hl, wBarCell
    cp   [hl]
    ret  z
    ld   [hl], a

    ; Warp menu: line 1 the selected warp, line 2 empty
    call InWarpMenu
    jr   z, .areaName
    call SelectedEntry
    ld   de, 11
    add  hl, de
    ld   l, [hl]            ; name index
    ld   h, $00
    add  hl, hl
    ld   de, WarpNames
    add  hl, de
    ldi  a, [hl]
    ld   h, [hl]
    ld   l, a
    call CenterLine
    ld   hl, wBarLine
    ld   de, BAR_ROW1
    ld   bc, WIDTH
    call CopyVRAM
    ld   hl, wBarLine
    ld   b, WIDTH
    xor  a
.clearWarp:
    ldi  [hl], a
    dec  b
    jr   nz, .clearWarp
    ld   hl, wBarLine
    ld   de, BAR_ROW2
    ld   bc, WIDTH
    jp   CopyVRAM

.areaName:
    ; A map note on this cell: its 2 lines
    ld   a, NOTES_ON
    and  a
    jr   z, .noNote
    ld   a, [wCursor]
    call NoteInSram
    jr   c, .noNote
    push hl
    ld   b, 2 * NOTE_LINE
.anyChar:
    ldi  a, [hl]
    and  a
    jr   nz, .hasNote
    dec  b
    jr   nz, .anyChar
    pop  hl
    xor  a
    ld   [$4000], a         ; cartridge RAM bank 0 again
    jr   .noNote
.hasNote:
    pop  hl
    push hl
    call NoteLine
    ld   hl, wBarLine
    ld   de, BAR_ROW1
    ld   bc, WIDTH
    call CopyVRAM
    pop  hl
    ld   de, NOTE_LINE
    add  hl, de
    call NoteLine
    xor  a
    ld   [$4000], a
    ld   hl, wBarLine
    ld   de, BAR_ROW2
    ld   bc, WIDTH
    jp   CopyVRAM

.noNote:
    ; A door into a dungeon: the dungeon and its checks
    ld   a, [wCursor]
    ld   c, a
    ld   hl, DungeonDoors
.door:
    ldi  a, [hl]
    cp   $FF
    jr   z, .noDoor
    cp   c
    ld   a, [hl]
    inc  hl
    jr   nz, .door
#IF DOORS_SHUFFLED
    ; (only known with the dungeon's map)
    push af
    push hl
    call PageFlags
    ld   a, [hl]
    pop  hl
    pop  de
    and  a
    jr   z, .door           ; (another door can be in the same cell)
    ld   a, d
#ENDIF
    push af
    ld   l, a
    ld   h, $00
    add  hl, hl
    ld   de, DoorNames
    add  hl, de
    ldi  a, [hl]
    ld   h, [hl]
    ld   l, a
    call CenterLine
    ld   hl, wBarLine
    ld   de, BAR_ROW1
    ld   bc, WIDTH
    call CopyVRAM
    pop  af
    call CountLine
    ld   hl, wBarLine
    ld   de, BAR_ROW2
    ld   bc, WIDTH
    jp   CopyVRAM

.noDoor:
    ; Line 1: the name of the area
    ld   a, [wCursor]
    ld   e, a
    ld   d, $00
    ld   hl, GroupOfCell
    add  hl, de
    ld   a, [hl]
    push af
    ld   l, a
    ld   h, $00
    add  hl, hl
    ld   de, GroupNames
    add  hl, de
    ldi  a, [hl]
    ld   h, [hl]
    ld   l, a
    call CenterLine
    ld   hl, wBarLine
    ld   de, BAR_ROW1
    ld   bc, WIDTH
    call CopyVRAM

    ; Line 2: how many checks are left
    pop  af
    ld   b, a
.checks:
    ld   a, b
    add  a, COLUMN_COUNT    ; (after the dungeons' lists)
    call CountLine
    ld   hl, wBarLine
    ld   de, BAR_ROW2
    ld   bc, WIDTH
    jp   CopyVRAM

; hl = the note of cell a in cartridge RAM (map notes: bank of the save slot, 30 bytes per cell at $A100).
; Set back cartridge RAM bank 0 afterwards. Carry: no notes for this file (RAM bank 0 already set back).
NoteInSram:
    push af
    ld   a, $0A
    ld   [$0000], a
    ld   a, [$DBA6]         ; wSaveSlot
    and  $03
    inc  a
    ld   [$4000], a
    ; The notes are for this file (header: magic, file name), else there are none
    ld   hl, $A0F0
    ldi  a, [hl]
    cp   $4E
    jr   nz, .invalid
    ld   de, $DB4F          ; wName
    ld   b, 5
.name:
    ld   a, [de]
    cp   [hl]
    jr   nz, .invalid
    inc  de
    inc  hl
    dec  b
    jr   nz, .name
    pop  af
    ld   l, a
    ld   h, $00
    ld   d, h
    ld   e, l
    add  hl, hl
    add  hl, hl
    add  hl, hl
    add  hl, hl             ; * 16
    add  hl, hl             ; * 32
    ld   a, l               ; - 2 * cell = * 30
    sub  e
    ld   l, a
    ld   a, h
    sbc  d
    ld   h, a
    ld   a, l
    sub  e
    ld   l, a
    ld   a, h
    sbc  d
    ld   h, a
    ld   de, $A100
    add  hl, de
    and  a
    ret
.invalid:
    pop  af
    xor  a
    ld   [$4000], a
    scf
    ret

; hl: length, then tiles -> wBarLine, centered
CenterLine:
    push hl
    ld   hl, wBarLine
    ld   b, WIDTH
    xor  a
.clear:
    ldi  [hl], a
    dec  b
    jr   nz, .clear
    pop  hl
    ld   b, [hl]
    inc  hl
    ld   a, WIDTH
    sub  b
    srl  a
    ld   de, wBarLine
    add  a, e
    ld   e, a
    jr   nc, .noCarry
    inc  d
.noCarry:
    ld   a, b
    and  a
    ret  z
.copy:
    ldi  a, [hl]
    ld   [de], a
    inc  de
    dec  b
    jr   nz, .copy
    ret

; hl: 15 note characters (codepoints, 0: none) -> wBarLine, centered
NoteLine:
    push hl
    ld   b, $00             ; length: up to the last character
    ld   c, $00
.length:
    ldi  a, [hl]
    inc  c
    and  a
    jr   z, .empty
    ld   b, c
.empty:
    ld   a, c
    cp   NOTE_LINE
    jr   nz, .length
    ld   hl, wBarLine
    ld   c, WIDTH
    xor  a
.clear:
    ldi  [hl], a
    dec  c
    jr   nz, .clear
    ld   a, WIDTH
    sub  b
    srl  a
    ld   e, a
    ld   d, $00
    ld   hl, wBarLine
    add  hl, de
    ld   d, h
    ld   e, l
    pop  hl
    ld   a, b
    and  a
    ret  z
.copy:
    ldi  a, [hl]
    push hl
    ld   hl, CodepointToTile
    add  a, l
    ld   l, a
    jr   nc, .noCarry
    inc  h
.noCarry:
    ld   a, [hl]
    pop  hl
    ld   [de], a
    inc  de
    dec  b
    jr   nz, .copy
    ret

; a: the list (patches/checkcount.py) -> wBarLine: "done/checks", centered; empty without checks (or the setting)
CountLine:
    push af
    ld   hl, wBarLine
    ld   b, WIDTH
    xor  a
.clear:
    ldi  [hl], a
    dec  b
    jr   nz, .clear
    pop  af
#IF CHECKS_COUNTED
    ld   e, a
    ld   b, DIGIT0
    ld   d, SLASH
    ld   a, [$DE04]         ; wFarcallReturnBank
    push af
    ld   a, CHECK_COUNT
    ld   [$DE01], a
    ld   a, $40
    ld   [$DE02], a
    xor  a
    ld   [$DE03], a
    ld   a, MAP_BANK
    ld   [$DE04], a
    call $0BD7              ; Farcall
    pop  af
    ld   [$DE04], a
    ld   a, c
    and  a
    ret  z
    ; to the middle: c tiles, b to the right, from the last one
    ld   a, WIDTH
    sub  c
    srl  a
    ld   b, a
    ld   hl, wBarLine
    ld   a, c
    dec  a
    add  a, l
    ld   l, a
    ld   a, h
    adc  a, $00
    ld   h, a               ; hl: the last tile
.move:
    ld   a, [hl]
    ld   [hl], $00
    push hl
    ld   d, a
    ld   a, l
    add  a, b
    ld   l, a
    ld   a, h
    adc  a, $00
    ld   h, a
    ld   [hl], d
    pop  hl
    dec  hl
    dec  c
    jr   nz, .move
#ENDIF
    ret

HideSprites:
    ld   hl, $C000
    ld   b, 40
.hide:
    xor  a
    ld   [hl], a
    ld   a, l
    add  a, 4
    ld   l, a
    dec  b
    jr   nz, .hide
    ret

; b: added to Y ($08 down, $F8 up), d: added to X. Sprites at Y 0 are hidden and stay so.
ShiftSprites:
    ld   hl, $C000
    ld   c, 40
.loop:
    ld   a, [hl]
    and  a
    jr   z, .next
    add  a, b
    ld   [hl], a
    inc  hl
    ld   a, [hl]
    add  a, d
    ld   [hl], a
    dec  hl
.next:
    ld   a, l
    add  a, 4
    ld   l, a
    dec  c
    jr   nz, .loop
    ret

; The bar is set up when row 0 has our attributes (after the map is loaded, it does not)
SetUpBar:
    ld   a, $01
    ldh  [rVBK], a
    ld   hl, BAR_ROW2
    call WaitVRAM
    ld   a, [hl]
    cp   BAR_ATTR
    jr   z, .ready
    ld   hl, BarGlyphs
    ld   de, $9000
    ld   bc, GLYPH_BYTES
    call CopyVRAM
    ld   hl, MarkerTile
    ld   de, $8F20
    ld   bc, 32
    call CopyVRAM
    ld   hl, BAR_ROW2
    call FillAttrs
    ld   hl, BAR_ROW1
    call FillAttrs
    ld   a, $FF
    ld   [wBarCell], a
.ready:
    xor  a
    ldh  [rVBK], a
    ret

; Copy bc bytes from hl to VRAM de while the LCD lets us
CopyVRAM:
.loop:
    ldh  a, [rSTAT]
    and  $02
    jr   nz, .loop
    ldi  a, [hl]
    ld   [de], a
    inc  de
    dec  bc
    ld   a, b
    or   c
    jr   nz, .loop
    ret

; 20 bytes of BAR_ATTR to VRAM hl
FillAttrs:
    ld   b, WIDTH
.loop:
    ldh  a, [rSTAT]
    and  $02
    jr   nz, .loop
    ld   a, BAR_ATTR
    ldi  [hl], a
    dec  b
    jr   nz, .loop
    ret

WaitVRAM:
    ldh  a, [rSTAT]
    and  $02
    jr   nz, WaitVRAM
    ret

"""


DRAW_PAGE_CODE = """
; Draw the page of dungeon [wMapPage]: its name in the bar, its minimap in the middle
DrawPageFar:
#IF CHAIN
    ld   a, [wMapPage]
    cp   COLUMN_COUNT + 1
    jp   z, DrawChain
#ENDIF
    ; the minimap tiles, in VRAM bank 1 after the bar glyphs
    ld   a, $01
    ldh  [rVBK], a
    ld   hl, MinimapTiles
    ld   de, $9000 + MINI_TILE0 * 16
    ld   bc, 19 * 16
    call CopyVRAM
    ; the game builds the minimap of that dungeon (bank 2 LoadMinimap) as if we were in it
    ld   hl, MinimapTrampoline
    ld   de, MINIMAP_RAM
    ld   c, MINIMAP_TRAMPOLINE_SIZE
.copyTrampoline:
    ldi  a, [hl]
    ld   [de], a
    inc  de
    dec  c
    jr   nz, .copyTrampoline
    ldh  a, [hDungeonNow]
    push af
    ldh  a, [$FFF6]         ; hMapRoom
    push af
#IF FLOORS
    ld   a, [$DBAE]         ; wIndoorRoom: LoadMinimap takes the floor of it (patches/crossed.py)
    push af
    ld   a, [wMapFloor]
    rrca
    rrca
    ld   [$DBAE], a
#ENDIF
    ld   a, [$DBCC]         ; wHasDungeonMap, wHasDungeonCompass
    ld   b, a
    ld   a, [$DBCD]
    ld   c, a
    push bc
    ld   a, [wMapPage]
    dec  a
    ld   e, a
    ld   d, $00
    ld   hl, PageMapIds
    add  hl, de
    ld   a, [hl]
    ldh  [hDungeonNow], a
    xor  a
    ldh  [$FFF6], a
    ld   a, e
    call PageFlags
    ldi  a, [hl]
    ld   [$DBCC], a
    ld   a, [hl]
    ld   [$DBCD], a
    ld   a, [$DBAF]         ; LoadMinimap calls a bank 0 routine that comes back to the bank in wCurrentBank
    push af
    ld   a, $02
    ld   [$DBAF], a
    call MINIMAP_RAM
    pop  af
    ld   [$DBAF], a
    pop  bc
    ld   a, b
    ld   [$DBCC], a
    ld   a, c
    ld   [$DBCD], a
#IF FLOORS
    pop  af
    ld   [$DBAE], a
#ENDIF
    pop  af
    ldh  [$FFF6], a
    pop  af
    ldh  [hDungeonNow], a

    ; the map area: empty (rows 1-16, columns 2-17)
    ld   a, $01
    ldh  [rVBK], a
    ld   e, BAR_ATTR
    call FillMapArea
    xor  a
    ldh  [rVBK], a
    ld   e, $00
    call FillMapArea
    ; the 8x8 minimap, in the middle
    ld   hl, $D480          ; wDungeonMinimap
    ld   de, $9800 + 5 * 32 + 6
    ld   b, 8
.row:
    ld   c, 8
.cell:
    ld   a, [hl]
    sub  $D0
    cp   $10
    jr   c, .tile
    sub  $ED - $D0 - $10    ; $ED-$EF after $D0-$DF
    cp   $10
    jr   c, .notRoom
    cp   $13
    jr   c, .tile
.notRoom:
    ld   a, $100 - MINI_TILE0 ; not a room: empty
.tile:
    add  a, MINI_TILE0
    push af
.wait:
    ldh  a, [rSTAT]
    and  $02
    jr   nz, .wait
    pop  af
    ld   [de], a
    inc  hl
    inc  de
    dec  c
    jr   nz, .cell
    ld   a, e
    add  a, 32 - 8
    ld   e, a
    jr   nc, .noCarry
    inc  d
.noCarry:
    dec  b
    jr   nz, .row
#IF FLOORS
    ; "Floor 1/2" above it
    ld   hl, PageFloors - 1
    ld   a, [wMapPage]
    ld   e, a
    ld   d, $00
    add  hl, de
    ld   a, [hl]
    dec  a
    jr   z, .oneFloor
    push af
    ld   hl, FloorName
    ld   de, $9800 + 3 * 32 + 6
    ld   bc, 6
    call CopyVRAM
    ld   hl, wBarLine
    ld   a, [wMapFloor]
    add  a, DIGIT0 + 1
    ldi  [hl], a
    ld   a, SLASH
    ldi  [hl], a
    pop  af
    add  a, DIGIT0 + 1
    ld   [hl], a
    ld   hl, wBarLine
    ld   bc, 3
    call CopyVRAM
.oneFloor:
#ENDIF
    ; the bar: the name of the dungeon
    ld   a, [wMapPage]
    dec  a
    ld   l, a
    ld   h, $00
    add  hl, hl
    ld   de, PageNames
    add  hl, de
    ldi  a, [hl]
    ld   h, [hl]
    ld   l, a
    call CenterLine
    ld   hl, wBarLine
    ld   de, BAR_ROW1
    ld   bc, WIDTH
    call CopyVRAM
    ld   hl, wBarLine
    ld   b, WIDTH
    xor  a
.clear:
    ldi  [hl], a
    dec  b
    jr   nz, .clear
    ld   hl, wBarLine
    ld   de, BAR_ROW2
    ld   bc, WIDTH
    jp   CopyVRAM

; e to rows 1-16, columns 2-17 (current VRAM bank)
FillMapArea:
    ld   hl, $9800 + 32 + 2
    ld   c, 16
.row:
    ld   b, 16
.tile:
    ldh  a, [rSTAT]
    and  $02
    jr   nz, .tile
    ld   [hl], e
    inc  hl
    dec  b
    jr   nz, .tile
    ld   a, l
    add  a, 32 - 16
    ld   l, a
    jr   nc, .noCarry
    inc  h
.noCarry:
    dec  c
    jr   nz, .row
    ret

"""


PAGES_CODE = """
wMapPage        := $DEF2
wMapFloor       := $DEF1

wBarLine        := $DEDA
rSTAT           := $FF41
rVBK            := $FF4F

CopyVRAM:
.loop:
    ldh  a, [rSTAT]
    and  $02
    jr   nz, .loop
    ldi  a, [hl]
    ld   [de], a
    inc  de
    dec  bc
    ld   a, b
    or   c
    jr   nz, .loop
    ret

CenterLine:
    push hl
    ld   hl, wBarLine
    ld   b, WIDTH
    xor  a
.clear:
    ldi  [hl], a
    dec  b
    jr   nz, .clear
    pop  hl
    ld   b, [hl]
    inc  hl
    ld   a, WIDTH
    sub  b
    srl  a
    ld   de, wBarLine
    add  a, e
    ld   e, a
    jr   nc, .noCarry
    inc  d
.noCarry:
    ld   a, b
    and  a
    ret  z
.copy:
    ldi  a, [hl]
    ld   [de], a
    inc  de
    dec  b
    jr   nz, .copy
    ret

PageFlags:
    cp   $08
    jr   nz, .normal
    ld   hl, $DDDA
    ret
.normal:
    ld   l, a
    ld   h, $00
    ld   d, h
    ld   e, l
    add  hl, hl
    add  hl, hl
    add  hl, de
    ld   de, $DB16
    add  hl, de
    ret

"""


CHAIN_CODE = """
; The page of Dungeon chain: a line a step
DrawChain:
    ld   a, $01
    ldh  [rVBK], a
    ld   e, BAR_ATTR
    call FillMapArea
    xor  a
    ldh  [rVBK], a
    ld   e, $00
    call FillMapArea
    ld   hl, ChainTitle
    call CenterLine
    ld   hl, wBarLine
    ld   de, BAR_ROW1
    ld   bc, WIDTH
    call CopyVRAM
    ld   de, $9800 + 32 * 2 + 2
    ld   hl, ChainSteps
    ld   b, CHAIN_STEPS
.step:
    push bc
    push de
    call StepReached
    push hl
    push af                 ; nz: he was there
    call StepMark
    pop  bc                 ; (its flags in c)
    pop  hl
    push hl
    ld   de, wBarLine
    ld   [de], a
    inc  de
    ld   a, l
    add  a, 4
    ld   l, a
    jr   nc, .noCarry
    inc  h
.noCarry:
    ldi  a, [hl]
    ld   h, [hl]
    ld   l, a
    bit  7, c               ; z
    jr   z, .known
    ld   hl, ChainUnknown
.known:
    ld   b, CHAIN_WIDTH - 1
.name:
    ldi  a, [hl]
    ld   [de], a
    inc  de
    dec  b
    jr   nz, .name
    pop  hl
    pop  de
    push de
    push hl
    ld   hl, wBarLine
    ld   bc, CHAIN_WIDTH
    call CopyVRAM
    pop  hl
    ld   de, 6
    add  hl, de
    pop  de
    ld   a, e
    add  a, 32 * CHAIN_ROWS
    ld   e, a
    jr   nc, .sameHigh
    inc  d
.sameHigh:
    pop  bc
    dec  b
    jr   nz, .step
    ret

; hl: a step. nz: Link was in its first room. Keeps hl
StepReached:
    push hl
    ldi  a, [hl]
    ld   h, [hl]
    ld   l, a
    ld   a, [hl]
    pop  hl
    and  $80
    ret

; hl: a step, b: how many are left with it -> a: the tile in front of it: an arrow (Link is there), a check mark (he was in the next one), or nothing
StepMark:
    ld   a, [$DBA5]         ; wIsIndoor
    and  a
    jr   z, .notHere
    push hl
    inc  hl
    inc  hl
    ldi  a, [hl]
    cp   $08                ; a dungeon: which one its rooms are of now (patches/crossed.py)
    ld   e, a
    jr   c, .dungeon
    cp   $FF
    jr   z, .dungeon
    ldh  a, [$FFF7]         ; hMapId
    jr   .map
.dungeon:
    ldh  a, [hDungeonNow]
.map:
    cp   e
    ld   a, [hl]
    pop  hl
    jr   nz, .notHere
    and  a                  ; two steps of one map: by the room
    jr   z, .here
    ld   e, a
    ldh  a, [$FFF6]         ; hMapRoom
    cp   e
    jr   nz, .notHere
.here:
    ld   a, LINK_TILE
    ret
.notHere:
    call StepReached
    jr   z, .none
    dec  b
    jr   z, .none
    ld   de, 6
    add  hl, de
    call StepReached
    jr   z, .none
    ld   a, CHECK_TILE
    ret
.none:
    xor  a
    ret

"""
