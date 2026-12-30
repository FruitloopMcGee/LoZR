"""Can the rooms of ownrooms.COPIES be copied? Every exit has to reach every other on plain floor, and what is left out of a copy
must not be needed. Lists the rooms that could be there as well.

    python3 tests/copies.py zelda.gbc
"""
import sys

import common  # (finds LoZR's files)
import crossed
import doorrando
import ownrooms
import patches.crossed
from places import SOLID
from roomEditor import ObjectWarp, RoomEditor
from romTables import ROMWithTables
from tiles import PHYSICS

OPEN_DOORS = {0x43, 0x44, 0x8C, 0x08, 0x09, 0x0A, 0x0B, 0x0C}
FIGHTS = {0x5E, 0x81, 0x87, 0x88, 0x89, 0x8E, 0x90, 0x92, 0xB1, 0xBC, 0xBD}  # minibosses and other fights
ODD = {0x46, 0x47, 0x48, 0x49, 0x53, 0x69, 0x98, 0x9A}                        # moving blocks, horse heads, flying tiles...


def problem(rom, p, room):
    """Why this room can't be copied, or None"""
    block, home = p.block[room], p.home[room]
    module = doorrando.DUNGEONS[home]
    if home == 0:
        return "Color Dungeon"
    if len(p.blocks[block]) > 1 or len(p.parts[p.part[block]]) > 1 or p.part[block] in p.fixed or block in p.dealt:
        return "belongs to other rooms or to its dungeon"
    if room in {end[1] for end in p.ends} or room in p.lock_rooms or room in p.shadows or room in getattr(module, "PITS", ()):
        return "stairs, key blocks, pits that lead somewhere"
    if not p.doors[room] or not all(moves for *_, moves in p.halves[room]) or any(room in doorway[:2] for doorway in getattr(module, "OTHER_OPENINGS", ())):
        return "doorways"
    if room in patches.crossed.BG_SETS or room in patches.crossed.SPRITE_SETS:
        return "colors of its own"
    editor = RoomEditor(rom, room)
    tiles = editor.getTileArray()
    if any(isinstance(obj, ObjectWarp) for obj in editor.objects):
        return "a warp"
    if any(entity[2] in FIGHTS | ODD for entity in editor.entities):
        return "a fight, or something that moves"
    free = [obj in OPEN_DOORS or rom.banks[0x08][PHYSICS + obj] == 0 and obj not in SOLID.get(room, ()) and obj != 0x03 for obj in tiles]
    cells = {"N": lambda at: (at, at + 1), "S": lambda at: (70 + at, 71 + at), "W": lambda at: (at * 10, at * 10 + 10), "E": lambda at: (at * 10 + 9, at * 10 + 19)}
    exits = [cell for side, at in p.doors[room].items() for cell in cells[side](at)]
    for cell in exits:
        free[cell] = True
    seen, todo = {exits[0]}, [exits[0]]
    while todo:
        cell = todo.pop()
        for step in (1, -1, 10, -10):
            other = cell + step
            if 0 <= other < 80 and (abs(step) == 10 or other // 10 == cell // 10) and free[other] and other not in seen:
                seen.add(other)
                todo.append(other)
    return None if seen.issuperset(exits) else "not every exit can be reached on foot"


if __name__ == "__main__":
    with open(sys.argv[1], "rb") as f:
        rom = ROMWithTables(f)
    p = crossed.pieces(tuple(range(9)), True)
    bad = {room: problem(rom, p, room) for room in ownrooms.COPIES if problem(rom, p, room)}
    for room, why in bad.items():
        print("BAD %03X: %s" % (room, why))
    more = [room for room in p.block if room not in ownrooms.COPIES and not problem(rom, p, room)]
    print("%d rooms can be copied, %d of them can't really. Others that could be: %s" % (len(ownrooms.COPIES), len(bad), " ".join("%03X" % room for room in more) or "none"))
    sys.exit(bool(bad))
