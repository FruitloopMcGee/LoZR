"""The minigames' house: Animal Village's big blue one (locations: animal_house1), where nobody lives. Behind its door is a hall now, four screens wide, with
the free camera whatever the setting says (patches/freecamera.py indoorWorlds). Each game has a door there, and its picture over it (patches/minigameart.py).

The hall is in four rooms that the game has but does not use, side by side. They are rooms of a house to the game (its map $10), with pictures and colors of
their own: PICTURES ($100 bytes for each, in the place of their tileset) and a set of palettes each."""
from patches import banks, chestgame, lensgame, minigameart, minigamecode

HALL = (0x26C, 0x26D, 0x26E, 0x26F)
ROOMS = {"gallery": 0x277, "lens": 0x278, "chests": chestgame.ROOMS[2]}                      # the room of each game that is there so far: others that the game does not use
MAP, HOUSE, BESIDE = 0x10, 0x2DB, 0x2DC         # the map of the houses, the room that was behind the door and the one next to it
GAMES = {"g": "gallery", "l": "lens", "c": "chests", "p": "pots", "o": "copycat", "m": "maze", "u": "cuccos", "d": "digging", "b": "bowling", "s": "slots", "r": "roulette"}
DOORS = (2, 5, 9, 12, 16, 20, 23, 27, 30, 34, 37)  # the column of each game's door, in the order of GAMES
WIDTH, WAY_IN = 40, 18                          # columns. The way out has two
LAMPS = (7, 14, 25, 32)
BANK, PICTURES = banks.MINIGAMES, 0x4000
# Numbers in the game's list of objects that no house uses. Those of OWN and DOOR have the 16 tiles of the room's own tileset
OWN, DOOR, BRICK = {"red": 0x86, "brown": 0x87, "blue": 0x91}, 0xDE, 0x90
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
LENS_SET, LENS_COLORS = 0x59, 0x3F50             # (26C's place)
GALLERY_SET, GALLERY_COLORS = 0x5F, 0x3F00      # its place in that list is that of a room which is not there (278: map $0A never has it). Free
# In the lists of which set a room has on a map: where there are none of that map's rooms
CHEST_SET, CHEST_COLORS = 0x5A, 0x0E18
KEY_SET, KEY_COLORS = 0x3E, 0x0B90              # the hall's first screen: with the lens game's picture
SET, ANIMATION = 7, 0x0C                        # only the blue house had that set. What moves in a house


def games(settings):
    """The letters of the games that are there"""
    if settings.overworld != "normal":  # (elsewhere that house is not where people look for it, or not at all)
        return ""
    return {"on": "".join(GAMES), "choose": "".join(letter for letter in GAMES if letter in settings.minigameslist)}.get(settings.minigames, "")


def behind(rom, room):
    """The room behind the door that has this one in the game (entranceInfo.py). rom: a finished one, or None"""
    return HALL[WAY_IN // 10] if room == HOUSE and rom is not None and len(rom.banks) > BANK and any(rom.banks[BANK][:0x400]) else room


def checks(settings):
    """The rooms of the games with a prize (locations/minigame.py)"""
    return [ROOMS[GAMES[letter]] for letter in games(settings) if GAMES[letter] in ROOMS]


def needs(room, options, r):
    """What the logic wants for a game's prize. The host lends what it takes, and a game costs next to nothing"""
    return r.shuffled_magnifier if room == ROOMS["lens"] and options.logic == "casual" else None  # (by luck he gets it without the lens, too: 1 in 32)


def setConstants(settings):
    import assembler
    assembler.const("MINIGAMES", 1 if games(settings) else 0)  # patches/roomsongs.py GamePictures
    for n, room in enumerate(chestgame.ROOMS):
        assembler.const("CHEST_ROOM_%d" % n, room & 0xFF)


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


# The gallery: its upper half is above the screen. There is no wall in the back here: that is where the view goes as he plays
GALLERY = [[0x23, *[what] * 8, 0x24] for what in (BRICK, BRICK, DOOR, 0x0D, 0x0D, 0x0D, 0x0D)] + [[0x27, 0x22, 0x22, 0x22, 0xC1, 0xC2, 0x22, 0x22, 0x22, 0x28]]


# The game with the lens: patches/lensgame.py draws its rooms. Here is only the way out (the game's bank for rooms is full)
LENS = [[0x0D] * 10 for _ in range(7)] + [[0x0D] * 4 + [0xC1, 0xC2] + [0x0D] * 4]


def addObjects(rom):
    """Early: some patches copy the game's lists of objects"""
    bank = rom.banks[OBJECT_TILES[0]]
    for number, tiles, _ in (*WALLS.values(), RUG):
        bank[OBJECT_TILES[1] + number * 4:OBJECT_TILES[1] + number * 4 + 4] = bytes(tiles)
        bank[OBJECT_SOLID + number] = number != RUG[0]
    bank[OBJECT_TILES[1] + BRICK * 4:OBJECT_TILES[1] + BRICK * 4 + 4] = bytes([0x08, 0x09, 0x09, 0x08])


def addHall(rom, chosen):
    """Once the doors of all houses lead where they do in this seed"""
    from roomEditor import ObjectWarp, RoomEditor
    rows, doors = _layout(chosen)
    _addPictures(rom, doors)
    out = RoomEditor(rom, HOUSE).getWarps()[0]
    for screen, room in enumerate(HALL):
        _store(rom, room, [row[screen * 10:screen * 10 + 10] for row in rows], [(0, 0, minigamecode.ENTITY)], [out.copy()] if screen == WAY_IN // 10 else [])
    _addColors(rom, KEY_SET, KEY_COLORS, {SLOTS["blue"][0]: minigameart.KEY})
    rom.banks[PALETTE_OF[0]][PALETTE_OF[1] + (HALL[0] & 0xFF)] = KEY_SET
    _turn(rom)
    for room in (HOUSE, BESIDE):  # (nobody gets there now: their space is for the hall)
        editor = RoomEditor(rom, room)
        editor.entities, editor.objects = [], editor.getWarps()
        editor.store(rom)
    behind_doors = {name: (ROOMS[name], column) for column, name in doors.items() if name in ROOMS}
    _addGallery(rom)
    _addLens(rom)
    chestgame.addTiles(rom, rom.banks[BANK], rom.banks[FRAME[0]][FRAME[1]:FRAME[1] + 64])
    places = {"gallery": ((8, 6), (8, minigamecode.TABLE // 16 - 1)), "lens": ((6, 3), (8, lensgame.EASEL[1] // 16 - 1))}  # the host, the table or the easel
    for name, layout, colors, sheets in (("gallery", GALLERY, GALLERY_SET, (0xFF, minigameart.HOST, minigameart.SHY_GUY, minigameart.BOO[0])), ("lens", LENS, LENS_SET, (0xFF, *minigameart.PAINTER, 0xFF))):
        if name in behind_doors:
            room, column = behind_doors[name]
            _store(rom, room, layout, [(*place, minigamecode.ENTITY) for place in places[name]], [ObjectWarp(1, MAP, HALL[column // 10] & 0xFF, column % 10 * 16 + 8, 0x42)])
            rom.banks[PALETTE_OF[0]][PALETTE_OF[1] + (room & 0xFF)] = colors
            rom.room_sprite_data_indoor[room - 0x100] = bytes(sheets)
    _addChests(rom, behind_doors.get("chests"))
    minigamecode.addCode(rom, ROOMS,
                         [[(column % 10 * 16 + 8, behind_doors.get(name, (0,))[0]) for column, name in doors.items() if column // 10 == screen] for screen in range(len(HALL))])
    rom.hall, rom.minigame_rooms = HALL, HALL  # (the free camera does not have the gallery: it moves the view itself)


def _store(rom, room, rows, entities, warps):
    from roomEditor import Object, ObjectHorizontal, RoomEditor
    editor = RoomEditor(rom, room)
    editor.entities, editor.objects = entities, []
    editor.animation_id, editor.floor_object, editor.tileset_index = ANIMATION, 0x9D, 0x08
    for y, row in enumerate(rows):  # (the game's bank for these is nearly full: a whole row of what there is most, then what is on it)
        most = max(row, key=row.count)
        if most != 0x0D:
            editor.objects.append(ObjectHorizontal(0, y, most, 10))
        editor.objects += [Object(x, y, number) for x, number in enumerate(row) if number != most]
    editor.objects += warps
    editor.store(rom)
    rom.room_sprite_data_indoor[room - 0x100] = bytes(rom.room_sprite_data_indoor[HOUSE - 0x100])
    rom.banks[0x14][(room & 0xFF) + 0x100] = 0  # nothing happens there
    rom.banks[PALETTE_OF[0]][PALETTE_OF[1] + (room & 0xFF)] = SET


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
    for number, slot in (*((OWN[name], SLOTS[name][0]) for name in OWN), (DOOR, 0), (BRICK, 6)):
        attributes[ATTRIBUTES[1] + number * 4:ATTRIBUTES[1] + number * 4 + 4] = bytes([slot] * 4)
    for number, _, slots in (*WALLS.values(), RUG):
        attributes[ATTRIBUTES[1] + number * 4:ATTRIBUTES[1] + number * 4 + 4] = bytes(slots)
    at = int.from_bytes(sets[SETS + SET * 2:SETS + SET * 2 + 2], "little") - 0x4000
    def color(slot, colors):
        sets[at + slot * 8:at + slot * 8 + 8] = b"".join((r | g << 5 | b << 10).to_bytes(2, "little") for r, g, b in colors)
    for slot, colors in SLOTS.values():
        color(slot, (PAPER[0], *colors, (0, 0, 0)))
    color(PAPER_SLOT, (*PAPER, (0, 0, 0)))
    frame = rom.banks[FRAME[0]][FRAME[1]:FRAME[1] + 64]
    for screen in range(len(HALL)):
        here = PICTURES - 0x4000 + screen * 0x100
        for column, name in doors.items():
            if column // 10 == screen:
                n = list(OWN).index(minigameart.ICONS[name][0])
                assert not any(bank[here + n * 64:here + n * 64 + 64]), "two pictures with the same colors on a screen"
                bank[here + n * 64:here + n * 64 + 64] = minigameart.icon(rom, name)
        if screen == WAY_IN // 10:  # (its frame has the tiles of "red")
            assert not any(bank[here:here + 64]), "a red picture on the screen with the way out"
            bank[here:here + 64] = frame
        bank[here + 192:here + 256] = minigameart.tiles(minigameart.rows(minigameart.DOOR))


def _addGallery(rom):
    bank = rom.banks[BANK]
    at = PICTURES - 0x4000 + len(HALL) * 0x100
    frame = rom.banks[FRAME[0]][FRAME[1]:FRAME[1] + 64]
    curtain = minigameart.tiles(minigameart.rows(minigameart.CURTAIN))  # (its left half is as its right one)
    assert curtain[:16] == curtain[16:32] and curtain[32:48] == curtain[48:]
    bank[at:at + 256] = (frame + curtain[:16] + minigameart.small(minigameart.DRAPE[0]) + curtain[32:48] + minigameart.small(minigameart.DRAPE[1]) + b"".join(minigameart.small(text) for text in (*minigameart.BRICK[0], *minigameart.BACK[0]))
                         + minigameart.tiles(minigameart.rows(minigameart.COUNTER)))
    look = lambda number: _look(rom, number)
    back, curtain = ([0x0A, 0x0A, 0x0B, 0x0B], [7, 0x27, 7, 0x27]), ([4, 4, 6, 6], [SLOTS["red"][0]] * 4)
    def draw(at, looks_at, rows, drapes):  # drapes: {row: tile}: they are in front of the sprites ($80): what comes and goes does so behind them
        for y, row in enumerate(rows):
            for x, (tiles, attributes) in enumerate(row):
                for n in range(4):
                    cell = (y * 2 + n // 2) * 32 + x * 2 + n % 2
                    bank[at - 0x4000 + cell], bank[looks_at - 0x4000 + cell] = tiles[n], attributes[n]
        for y, tile in drapes.items():
            for column, flip in ((2, 0), (17, 0x20)):
                bank[at - 0x4000 + y * 32 + column], bank[looks_at - 0x4000 + y * 32 + column] = tile, SLOTS["red"][0] | 0x80 | flip
    draw(minigamecode.ABOVE, minigamecode.ABOVE_LOOKS, [[look(0x23), *[what] * 8, look(0x24)] for what in (curtain, back, back, look(BRICK))], {y: 5 for y in range(2, 8)})
    draw(minigamecode.FRONT, minigamecode.FRONT_LOOKS, [[look(number) for number in row] for row in GALLERY[:4]], {0: 5, 1: 5, 2: 5, 3: 7})
    plays = [[0x23, *[what] * 8, 0x24] for what in (BRICK,) * 6 + (DOOR, 0x0D)]
    for n, row in enumerate(plays + GALLERY):
        bank[minigamecode.SOLID - 0x4000 + n * 16:minigamecode.SOLID - 0x4000 + n * 16 + 16] = bytes([0xFF, *row, *[0xFF] * 5])
    _addColors(rom, GALLERY_SET, GALLERY_COLORS, {6: minigameart.BRICK[1], 7: minigameart.BACK[1]})


def _look(rom, number):
    """An object's four tiles and their attributes"""
    tiles, attributes = rom.banks[OBJECT_TILES[0]], rom.banks[ATTRIBUTES[0]]
    return list(tiles[OBJECT_TILES[1] + number * 4:OBJECT_TILES[1] + number * 4 + 4]), list(attributes[ATTRIBUTES[1] + number * 4:ATTRIBUTES[1] + number * 4 + 4])


def _addColors(rom, number, place, own):
    """A set of palettes for a game's room: the hall's, but for these"""
    sets, entry = rom.banks[PALETTE_OF[0]], SETS + number * 2
    assert not any(sets[entry:entry + 2]) and not any(sets[place:place + 0x50]), "in use"
    sets[entry:entry + 2] = (0x4000 + place).to_bytes(2, "little")
    at = int.from_bytes(sets[SETS + SET * 2:SETS + SET * 2 + 2], "little") - 0x4000
    colors = bytearray(sets[at:at + 0x50])
    for slot, some in own.items():
        colors[slot * 8:slot * 8 + 8] = b"".join((r | g << 5 | b << 10).to_bytes(2, "little") for r, g, b in some)
    sets[place:place + 0x50] = colors


def _addLens(rom):
    lensgame.addRooms(rom, rom.banks[BANK], rom.banks[FRAME[0]][FRAME[1]:FRAME[1] + 64], lambda number: _look(rom, number))
    carpet = lambda name: (*lensgame.COLORS[name], (0, 0, 0))
    _addColors(rom, LENS_SET, LENS_COLORS, {3: lensgame.EASEL_COLORS, 5: lensgame.CHEST, 6: carpet("green"), 7: carpet("blue")})


def _addChests(rom, door):
    """The chest game's four screens. Without that game: nothing, but for what the code wants to know"""
    for room in chestgame.ROOMS:
        rom.banks[0x3E][0x3800 + room] = rom.banks[0x3E][0x3800 + ROOMS["chests"]]  # (the prize is in all of them: the game gives what the screen has)
    rom.loose_rooms, rom.loose_pictures = {}, {}
    if not door:
        return
    from patches.freecamera import indoorTiles
    from roomEditor import ObjectWarp
    chestgame.joinRooms(rom)
    _addColors(rom, CHEST_SET, CHEST_COLORS, chestgame.COLORS)
    for place, (room, rows) in zip(chestgame.PLACES, chestgame.objects().items()):
        way = [ObjectWarp(1, MAP, HALL[door[1] // 10] & 0xFF, door[1] % 10 * 16 + 8, 0x42)] if room == ROOMS["chests"] else []
        _store(rom, room, [[number if number in (0xC1, 0xC2) else 0x0D for number in row] for row in rows], [(4, 3, minigamecode.ENTITY)], way)
        rom.banks[PALETTE_OF[0]][PALETTE_OF[1] + (room & 0xFF)] = CHEST_SET
        rom.room_sprite_data_indoor[room - 0x100] = bytes([0xFF] * 4)
        found = [number for row in rows for number in row]
        rom.loose_pictures[room] = (found, *chestgame.picture(room, *indoorTiles(rom, MAP, found)))
        rom.loose_rooms[room] = place


def tileset(room):
    """Where one of our rooms has its tiles: the bank, the high byte of the address. The LoZR core takes them from there (patches/freecamera.py bgRow)"""
    return bytes([BANK, (PICTURES >> 8) + HALL.index(room) if room in HALL else chestgame.TILES >> 8])
