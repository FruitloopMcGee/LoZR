"""The minigames' house: Animal Village's big blue one (locations: animal_house1), where nobody lives. Behind its door is a hall now, four screens wide, with
the free camera whatever the setting says (patches/freecamera.py indoorWorlds). Each game has a door there, and its picture over it (patches/minigameart.py).

The hall is in four rooms that the game has but does not use, side by side. They are rooms of a house to the game (its map $10), with pictures and colors of
their own: PICTURES ($100 bytes for each, in the place of their tileset) and a set of palettes each."""
from patches import banks, minigameart

HALL = (0x26C, 0x26D, 0x26E, 0x26F)
MAP, HOUSE, BESIDE = 0x10, 0x2DB, 0x2DC         # the map of the houses, the room that was behind the door and the one next to it
GAMES = {"g": "gallery", "l": "lens", "c": "chests", "p": "pots", "o": "copycat", "m": "maze", "u": "cuccos", "d": "digging", "b": "bowling", "s": "slots", "r": "roulette"}
DOORS = (2, 5, 9, 12, 16, 20, 23, 27, 30, 34, 37)  # the column of each game's door, in the order of GAMES
WIDTH, WAY_IN = 40, 18                          # columns. The way out has two
LAMPS = (7, 14, 25, 32)
BANK, PICTURES = banks.MINIGAMES, 0x4000
# Numbers in the game's list of objects that no house uses. Those of OWN and DOOR have the 16 tiles of the room's own tileset
OWN, DOOR = {"red": 0x86, "brown": 0x87, "blue": 0x91}, 0xDE
# No room of the game has these, and no piece of the room builder: {name: (number, its four tiles, their palettes)}. A pillar can be in the middle of a
# square, or between two
WALLS = {"paper": (0x18, (0x6E,) * 4, (7,) * 4), "panel": (0x19, (0x39, 0x39, 0x2A, 0x2A), (0,) * 4), "pillar": (0x1A, (0x47, 0x44) * 2, (0,) * 4),
         "paper <": (0x7A, (0x6E, 0x47) * 2, (7, 0) * 2), "paper >": (0x89, (0x44, 0x6E) * 2, (0, 7) * 2),
         "panel <": (0x92, (0x39, 0x47, 0x2A, 0x47), (0,) * 4), "panel >": (0x9D, (0x44, 0x39, 0x44, 0x2A), (0,) * 4)}
RUG = (0xCC, (0x18, 0x19, 0x1A, 0x1B), (2,) * 4)  # the houses' other one is blue
OBJECT_TILES, OBJECT_SOLID = (0x08, 0x03B0), 0x0BD4  # by object: its tiles, how solid it is
SLOTS = {"red": (5, minigameart.RED), "brown": (3, minigameart.BROWN), "blue": (6, minigameart.BLUE)}  # the palettes of OWN, and their two colors. (The status bar has 1, too)
PAPER_SLOT, PAPER = 7, ((23, 30, 21), (20, 28, 18), (17, 25, 15))  # the wallpaper (the slot of the stools, but there are none)
ATTRIBUTES = (0x24, 0x0000)                     # by object, of the houses (BGAttributes)
FRAME = (0x2D, 0x1800)                          # the tiles of a house's tileset
PALETTE_OF, SETS = (0x21, 0x0785), 0x043F       # which palettes a room of a house has, and where each set of them is
SET = 7                                         # only the blue house had that set


def games(settings):
    """The letters of the games that are there"""
    if settings.overworld != "normal":  # (elsewhere that house is not where people look for it, or not at all)
        return ""
    return {"on": "".join(GAMES), "choose": "".join(letter for letter in GAMES if letter in settings.minigameslist)}.get(settings.minigames, "")


def behind(rom, room):
    """The room behind the door that has this one in the game (entranceInfo.py). rom: a finished one, or None"""
    return HALL[WAY_IN // 10] if room == HOUSE and rom is not None and len(rom.banks) > BANK and any(rom.banks[BANK][:0x400]) else room


def _layout(chosen):
    """The hall's objects, [row][column], and what is over each door: {column: the game}"""
    rows = [[0x0D] * WIDTH for _ in range(8)]
    rows[0], rows[7] = [0x21] * WIDTH, [0x22] * WIDTH
    for row, name in ((1, "paper"), (2, "panel")):
        rows[row] = [WALLS[name][0]] * WIDTH
        for left, right in zip(DOORS, DOORS[1:]):
            middle = (left + right) // 2
            if (left + right) % 2:
                rows[row][middle:middle + 2] = WALLS[name + " <"][0], WALLS[name + " >"][0]
            else:
                rows[row][middle] = WALLS["pillar"][0]
    rows[4], rows[5] = [RUG[0]] * WIDTH, [RUG[0]] * WIDTH
    for column in LAMPS:
        rows[0][column] = 0xC7
    for y, (left, right) in enumerate([(0x25, 0x26)] + [(0x23, 0x24)] * 6 + [(0x27, 0x28)]):
        rows[y][0], rows[y][-1] = left, right
    rows[7][WAY_IN:WAY_IN + 2] = 0xC1, 0xC2
    doors = {column: name for column, (letter, name) in zip(DOORS, GAMES.items()) if letter in chosen}
    for column, name in doors.items():
        rows[1][column], rows[2][column] = OWN[minigameart.ICONS[name][0]], DOOR
    return rows, doors


def addObjects(rom):
    """Early: some patches copy the game's lists of objects"""
    bank = rom.banks[OBJECT_TILES[0]]
    for number, tiles, _ in (*WALLS.values(), RUG):
        bank[OBJECT_TILES[1] + number * 4:OBJECT_TILES[1] + number * 4 + 4] = bytes(tiles)
        bank[OBJECT_SOLID + number] = number != RUG[0]


def addHall(rom, chosen):
    """Once the doors of all houses lead where they do in this seed"""
    from roomEditor import Object, ObjectHorizontal, RoomEditor
    rows, doors = _layout(chosen)
    _addPictures(rom, doors)
    out = RoomEditor(rom, HOUSE).getWarps()[0]
    for screen, room in enumerate(HALL):
        editor = RoomEditor(rom, room)
        editor.entities, editor.objects = [], []
        editor.animation_id, editor.floor_object, editor.tileset_index = RoomEditor(rom, HOUSE).animation_id, 0x9D, 0x08
        for y, row in enumerate(rows):  # (the game's bank for these is nearly full: a whole row of what there is most, then what is on it)
            part = row[screen * 10:screen * 10 + 10]
            most = max(part, key=part.count)
            if most != 0x0D:
                editor.objects.append(ObjectHorizontal(0, y, most, 10))
            editor.objects += [Object(x, y, number) for x, number in enumerate(part) if number != most]
        if screen == WAY_IN // 10:
            editor.objects.append(out.copy())
        editor.store(rom)
        rom.room_sprite_data_indoor[room - 0x100] = bytes(rom.room_sprite_data_indoor[HOUSE - 0x100])
        rom.banks[0x14][(room & 0xFF) + 0x100] = 0  # nothing happens there
    _turn(rom)
    for room in (HOUSE, BESIDE):  # (nobody gets there now: their space is for the hall)
        editor = RoomEditor(rom, room)
        editor.entities, editor.objects = [], editor.getWarps()
        editor.store(rom)
    rom.hall = HALL


def _turn(rom):
    """What led to the house's first room leads to the hall"""
    from roomEditor import RoomEditor
    for room in range(0x200 + len(rom.rooms_indoor_b)):
        editor = RoomEditor(rom, room)
        ways = [warp for warp in editor.getWarps() if warp.room == HOUSE]
        for warp in ways:
            warp.room, warp.target_x = HALL[WAY_IN // 10], WAY_IN % 10 * 16 + 16  # (between the door's two halves)
        if ways:
            editor.store(rom)


def _addPictures(rom, doors):
    bank, sets, attributes = rom.banks[BANK], rom.banks[PALETTE_OF[0]], rom.banks[ATTRIBUTES[0]]
    assert not any(bank), "in use"
    for number, slot in (*((OWN[name], SLOTS[name][0]) for name in OWN), (DOOR, 0)):
        attributes[ATTRIBUTES[1] + number * 4:ATTRIBUTES[1] + number * 4 + 4] = bytes([slot] * 4)
    for number, _, slots in (*WALLS.values(), RUG):
        attributes[ATTRIBUTES[1] + number * 4:ATTRIBUTES[1] + number * 4 + 4] = bytes(slots)
    at = int.from_bytes(sets[SETS + SET * 2:SETS + SET * 2 + 2], "little") - 0x4000
    def color(slot, colors):
        sets[at + slot * 8:at + slot * 8 + 8] = b"".join((r | g << 5 | b << 10).to_bytes(2, "little") for r, g, b in colors)
    for slot, colors in SLOTS.values():
        color(slot, (PAPER[0], *colors, (0, 0, 0)))
    color(PAPER_SLOT, (*PAPER, (0, 0, 0)))
    for screen, room in enumerate(HALL):
        sets[PALETTE_OF[1] + (room & 0xFF)] = SET
        here = PICTURES - 0x4000 + screen * 0x100
        for column, name in doors.items():
            if column // 10 == screen:
                n = list(OWN).index(minigameart.ICONS[name][0])
                assert not any(bank[here + n * 64:here + n * 64 + 64]), "two pictures with the same colors on a screen"
                bank[here + n * 64:here + n * 64 + 64] = minigameart.icon(rom, name)
        if screen == WAY_IN // 10:  # (its frame has the tiles of "red")
            assert not any(bank[here:here + 64]), "a red picture on the screen with the way out"
            bank[here:here + 64] = rom.banks[FRAME[0]][FRAME[1]:FRAME[1] + 64]
        bank[here + 192:here + 256] = minigameart.tiles(minigameart.rows(minigameart.DOOR))


def tileset(room):
    """Where a room of the hall has its tiles: the bank, the high byte of the address. The LoZR core takes them from there (patches/freecamera.py bgRow)"""
    return bytes([BANK, (PICTURES >> 8) + HALL.index(room)])
