from roomEditor import RoomEditor, ObjectWarp
import worldSetup
from patches import minigames


def changeEntrances(rom, mapping):
    warp_to = {}
    warp_from_rooms = {}
    warp_vanilla = {}
    for key in mapping.keys():
        if key.endswith(":inside"):
            continue
        info = worldSetup.ENTRANCE_INFO[key]
        re = RoomEditor(rom, info.alt_room if info.alt_room is not None else info.room)
        warp = re.getWarps()[info.index if info.index not in (None, "all") else 0]
        warp_to[f"{key}:inside"] = warp
        warp_vanilla[key] = warp.room
        assert info.target == warp.room, "%s != %03x" % (key, warp.room)
        warp_from_rooms[f"{key}:inside"] = [info.target]
        if info.instrument_room:
            warp_from_rooms[f"{key}:inside"].append(info.instrument_room)

        re = RoomEditor(rom, warp.room)
        for warp in re.getWarps():
            if warp.room == info.room:
                warp_to[key] = warp
                warp_vanilla[f"{key}:inside"] = warp.room
        assert key in warp_to, "Missing warp to outdoor on %s" % (key)

        warp_from_rooms[key] = [info.room]
        if info.alt_room:
            warp_from_rooms[key].append(info.alt_room)

    # First collect all the changes we need to do per room
    changes_per_room = {}
    def addChange(source_room, target_room, new_warp):
        if source_room not in changes_per_room:
            changes_per_room[source_room] = {}
        changes_per_room[source_room][target_room] = new_warp
    for key, target in mapping.items():
        # Change the entrance to point to the new indoor room
        for room in warp_from_rooms[key]:
            addChange(room, warp_vanilla[key], warp_to[target])

    # Finally apply the changes, we need to do this once per room to prevent A->B->C issues.
    for room, changes in changes_per_room.items():
        re = RoomEditor(rom, room)
        for idx, obj in enumerate(re.objects):
            if isinstance(obj, ObjectWarp) and obj.room in changes:
                re.objects[idx] = changes[obj.room].copy()
        re.store(rom)


def readEntrances(rom):
    result = {}
    for key, info in worldSetup.ENTRANCE_INFO.items():
        re = RoomEditor(rom, info.alt_room if info.alt_room is not None else info.room)
        index = info.index if info.index not in (None, "all") else 0
        warps = re.getWarps()
        if index >= len(warps):
            continue
        warp = warps[index]
        if warp.room == minigames.behind(rom, minigames.HOUSE):
            warp.room = minigames.HOUSE
        for other_key, other_info in worldSetup.ENTRANCE_INFO.items():
            if warp.room == other_info.target:
                result[key] = f"{other_key}:inside"
            if (warp.room == other_info.room
                and (other_info.x == None
                     or (other_info.x == warp.target_x
                         and other_info.y == warp.target_y))):
                result[key] = other_key

        re = RoomEditor(rom, info.target)
        warps = re.getWarps()
        if not warps:
            continue
        warp = warps[0]
        for other_key, other_info in worldSetup.ENTRANCE_INFO.items():
            if warp.room == other_info.target:
                result[f"{key}:inside"] = f"{other_key}:inside"
            if (warp.room == other_info.room
                and (other_info.x == None
                     or (other_info.x == warp.target_x
                         and other_info.y == warp.target_y))):
                result[f"{key}:inside"] = other_key
    return result


# Dungeon dive: the room of each dungeon's door
DIVE_DOORS = {0: 0xA3, 1: 0xA1, 2: 0x91, 3: 0x93, 4: 0x81, 5: 0x83, 6: 0x73, 7: 0x62, 8: 0x71}


def _diveTargets():
    return {n: worldSetup.ENTRANCE_INFO["d%d" % n].target for n in DIVE_DOORS}


def changeDiveDoors(rom, mapping):
    """As changeEntrances, for Dungeon dive's 9 doors. The dungeons' side doors stay"""
    inside, outside = {}, {}
    for n, room in DIVE_DOORS.items():
        target = _diveTargets()[n]
        inside[n] = next(warp for warp in RoomEditor(rom, room).getWarps() if warp.room == target).copy()
        outside[n] = next(warp for warp in RoomEditor(rom, target).getWarps() if warp.room == room).copy()
    leads = {n: int(mapping["d%d" % n][1:-len(":inside")]) for n in DIVE_DOORS}

    def replace(room, old, new):
        re = RoomEditor(rom, room)
        for index, obj in enumerate(re.objects):
            if isinstance(obj, ObjectWarp) and obj.room == old:
                re.objects[index] = new.copy()
        re.store(rom)
    for n, dungeon in leads.items():
        replace(DIVE_DOORS[n], _diveTargets()[n], inside[dungeon])
        info = worldSetup.ENTRANCE_INFO["d%d" % dungeon]
        for room in {info.target, info.instrument_room} - {None}:
            replace(room, DIVE_DOORS[dungeon], outside[n])


def readDiveDoors(rom):
    """changeDiveDoors' mapping, from the ROM. Another world without Koholint's doors: each door leads to its own dungeon"""
    dungeon_of, leads = {target: n for n, target in _diveTargets().items()}, {}
    for n, room in DIVE_DOORS.items():
        for warp in RoomEditor(rom, room).getWarps():
            if warp.room in dungeon_of:
                leads[n] = dungeon_of[warp.room]
    if sorted(leads.values()) != sorted(DIVE_DOORS):
        leads = {n: n for n in DIVE_DOORS}
    mapping = {"d%d" % n: "d%d:inside" % dungeon for n, dungeon in leads.items()}
    mapping.update({"d%d:inside" % dungeon: "d%d" % n for n, dungeon in leads.items()})
    return mapping
