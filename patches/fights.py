"""Insane Mode (fights.py) in the ROM: doorrando.Doors.fights: {room: a boss's number or a miniboss's name}"""
import fights
import patches.bossfights
import patches.sidefights
from patches.doors import KILL_ALL, NOTHING, OPENS, _event, _setEvent, _shorten
from roomEditor import RoomEditor, Object, ObjectWarp

# What a room's event asks for (14:4000, its low 5 bits) that is no more once the fight has taken the room's enemies away
KILL_IN_ORDER, HORSE_HEADS = 0x06, 0x0C


def fightRoom(rom, room):
    """The room made ready for a fight (fights.ROOMS): first of all, before the boss or miniboss goes in"""
    re = RoomEditor(rom, room)
    cuts = {(int(x), int(y)): tile for tile, cells in fights.ROOMS[room].get("cuts", {}).items() for x, y in cells.split()}
    if cuts:
        warps = [obj for obj in re.objects if isinstance(obj, ObjectWarp)]
        re.objects = [obj for obj in re.objects if not isinstance(obj, ObjectWarp) and (type(obj) is not Object or (obj.x, obj.y) not in cuts)]
        re.objects += [Object(x, y, tile) for (x, y), tile in cuts.items()] + warps  # (warps last: patches/doors.py _shorten)
        _shorten(re)
        re.store(rom)
    event = _event(rom, room)
    if event == NOTHING or event & 0xE0 == OPENS:  # (a button or a block that opened the doors: now the fight does)
        _setEvent(rom, room, KILL_ALL | OPENS)
    elif event & 0x1F in (KILL_IN_ORDER, HORSE_HEADS):
        _setEvent(rom, room, event & 0xE0 | KILL_ALL)


def addFights(rom, world_setup):
    """-> where the stairs to the fish and the eagle go (patches/sidefights.py sideFightRooms), for patches/stairs.py"""
    for room in sorted(world_setup.doors.fights):
        fightRoom(rom, room)
    spots = patches.sidefights.sideFightRooms(rom, world_setup.doors, patches.sidefights.sideFights(world_setup.doors))
    patches.bossfights.addBossFights(rom, world_setup)
    return spots


def readFights(rom):
    return {**patches.bossfights.readBossFights(rom), **patches.sidefights.readSideFights(rom)}
