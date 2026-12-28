"""Bombable caves (setting bombcaves): which of the overworld's rocky cave entrances are cracked walls (worldSetup.bomb_caves).

The game does the rest: a bomb makes the wall an opening for good, with one status bit per room for all its walls (so one wall per
room). Link can always come out of a cave whose wall is still there; it stays shut behind him. The wall is the tile in the room's
objects and in its overlay: read tells the tracker and the spoiler log which caves the seed picked."""
from roomEditor import RoomEditor

OPEN, WALL = 0xE1, 0xBA
# name (entranceInfo.py): room, x, y
GAME = {  # walls in the game
    "boomerang_cave": (0xF4, 1, 1), "prairie_left_cave2": (0x86, 1, 3), "prairie_left_fairy": (0x87, 2, 0), "armos_fairy": (0x8D, 3, 1),
    "right_fairy": (0x1F, 3, 4), "fire_cave_entrance": (0x13, 5, 0), "animal_cave": (0xCD, 8, 1),
}
# Not here: obstacle_cave_outside_chest, multichest_top, richard_maze, right_taltal_connector5 (nothing but the cave leads away from
# there), prairie_right_cave_top and prairie_right_cave_high (the bombers there would open them), and what isn't rock (houses, phones, stairs, dungeons, water)
CAVES = {**GAME,
    "fire_cave_exit": (0x03, 4, 4), "left_taltal_entrance": (0x15, 8, 3), "obstacle_cave_entrance": (0x17, 3, 2), "obstacle_cave_exit": (0x18, 8, 0),
    "papahl_entrance": (0x19, 8, 3), "papahl_exit": (0x0A, 1, 6), "bird_cave": (0x0A, 7, 6), "multichest_left": (0x1D, 1, 2),
    "multichest_right": (0x1D, 7, 4), "right_taltal_connector1": (0x1E, 3, 0), "right_taltal_connector2": (0x1F, 2, 0),
    "right_taltal_connector3": (0x1E, 7, 0), "right_taltal_connector4": (0x1F, 5, 3),
    "writes_cave_left": (0x20, 8, 2), "writes_cave_right": (0x21, 1, 2), "moblin_cave": (0x35, 6, 4), "raft_return_enter": (0x8F, 0, 1),
    "prairie_left_cave1": (0x84, 9, 5), "prairie_right_cave_bottom": (0xC8, 2, 4), "d6_connector_exit": (0x9C, 5, 0), "desert_cave": (0xCF, 5, 0),
}
CHANCE = 1 / 3  # (about 9 walls)


def pick(rnd):
    walls, rooms = set(), set()
    names = list(CAVES)
    rnd.shuffle(names)
    for name in names:
        room = CAVES[name][0]
        if rnd.random() < CHANCE and room not in rooms:
            walls.add(name)
            rooms.add(room)
    return walls


def _door(editor, x, y):
    # (not changeObject: other objects can start at the same tile)
    return next((obj for obj in editor.objects if type(obj).__name__ == "Object" and (obj.x, obj.y) == (x, y) and obj.type_id in (OPEN, WALL)), None)


def store(rom, walls):
    for name, (room, x, y) in CAVES.items():
        editor, tile = RoomEditor(rom, room), WALL if name in walls else OPEN
        door = _door(editor, x, y)
        assert door and editor.overlay[x + y * 10] == door.type_id, name
        if door.type_id != tile:
            door.type_id = editor.overlay[x + y * 10] = tile
            editor.store(rom)


def read(rom):
    walls = set()
    for name, (room, x, y) in CAVES.items():
        door = _door(RoomEditor(rom, room), x, y)
        if door.type_id == WALL if door else name in GAME:
            walls.add(name)
    return walls


def spoilerLines(rom):
    walls = read(rom)
    return ["Bombable cave: " + name for name in sorted(walls)] + ["Open cave: " + name for name in sorted(GAME) if name not in walls]
