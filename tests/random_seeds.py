"""Makes seeds with all kinds of settings, reads them back from the ROM and compares.

For every seed:
- it can be won, and no order of opening doors leaves Link without a key (logic/keyorder.py)
- the ROM holds the same doors, rooms, stairs and fights as the randomizer picked, and the same item in every check
- the spoiler log and the tracker agree with that, and dungeon items are in the right dungeon
- with Crossed doors, Link can walk to every room (tiles.py)

    python3 tests/random_seeds.py zelda.gbc
    python3 tests/random_seeds.py zelda.gbc -s crossdoors=contained -s insane=many
"""
import argparse
import contextlib
import io
import os
import random
import re

import common


def settingsFor(number, args):
    r = random.Random("random%d" % number)
    crossed, chain = r.random() < .7, r.random() < .2
    settings = {
        "seed": "random%d" % number,
        "logic": r.choice(["casual", "", "", "hard", "glitched", "hell"]),
        "accessibility": r.choice(["all", "all", "goal"]),
        "itempool": r.choice(["", "", "casual", "pain", "keyup"]),
        "goal": r.choice(["vanilla", "instruments", "seashells", "bingo", "open", "triforce"]),
        # Where things are
        "entranceshuffle": r.choice(["none", "none", "simple", "split", "mixed", "wild", "chaos", "insane", "madness"]),
        "dungeonshuffle": r.random() < .5, "randomstartlocation": r.random() < .3,
        "boss": r.choice(["default", "shuffle", "random"]), "miniboss": r.choice(["default", "shuffle", "random"]),
        # Dungeons
        "crossdoors": r.choice(["contained", "contained", "stairs"]) if crossed else "",
        "insane": r.choice(["", "rare", "common", "many", "random"]) if crossed else "",
        "dungeonfloors": r.choice(["", "2", "4"]) if crossed else "",
        "vanilladungeons": r.choice(["", "", "random"]),
        "doorrando": r.random() < .5, "bosssouls": r.random() < .3, "keyrings": r.random() < .2,
        "dungeon_keys": r.choice(["", "", "keysanity", "removed"]), "nightmare_keys": r.choice(["", "", "keysanity", "removed"]),
        "dungeon_maps": r.choice(["", "keysanity"]),
        # More checks
        "heartpiece": r.random() < .8, "seashells": r.random() < .7, "tradequest": r.random() < .7, "owlstatues": r.choice(["", "both"]),
        "potsanity": r.choice(["", "", "rare", "many"]), "enemysanity": r.choice(["", "", "rare", "many"]), "bushsanity": r.choice(["", "", "common"]),
        # The rest
        "freecamera": r.random() < .3, "bombcaves": r.random() < .3, "lostwoods": r.random() < .5, "rooster": r.random() < .6,
        "hpmode": r.choice(["default", "default", "5hit", "1", "low"]), "traps": r.choice(["", "", "many"]), "checksleft": r.random() < .5,
    }
    settings["customrooms"] = random.Random("custom %d" % number).choice(["", "rare", "common", "many", "random"]) if crossed else ""
    new = random.Random("new items %d" % number)
    settings.update({key: new.random() < .4 for key in ("somaria", "icerod", "raft")})
    looks = random.Random("looks %d" % number)  # (what shares the free places in the ROM and the sprites)
    settings.update(wallets=looks.choice(["", "on", "nowallet"]), mysteryitems=looks.random() < .5, music=looks.choice(["", "random", "shifted"]), enemymarker=looks.choice(["none", "star", "question", "item"]),
                    minigames=looks.choice(["", "on", "choose"]), minigameslist="".join(letter for letter in "glcpomudbsr" if looks.random() < .5))
    if chain:
        settings.update(overworld="dungeonchain", entranceshuffle="none", randomstartlocation=False, dungeonshuffle=False,
                        dungeonchainlength=r.choice("345678"), goal=r.choice(["instruments", "bingo"]), potsanity="", enemysanity="", bushsanity="")
    return common.withSettings(settings, args)


def checksOf(logic):
    from locations.keyLocation import KeyLocation
    return {check.nameId: check for check in logic.iteminfo_list if type(check) is not KeyLocation}


def picks(doors):
    return (doors.kinds, doors.kill_rooms, doors.links, doors.layouts, doors.stairs, doors.new_stairs, doors.fights) if doors else None


def readBack(rom, settings):
    """The spoiler log, made from the ROM alone"""
    import spoilerLog
    arguments = argparse.Namespace(dump=None, test=False, spoilerformat="console")
    with contextlib.redirect_stdout(io.StringIO()):
        return spoilerLog.SpoilerLog(settings, arguments, rom)


def problems(logic, filename, rom, settings):
    """What is wrong with the seed, as a list of texts. logic: the randomizer's, with its items"""
    import explorer
    import patches.doors
    import trackerData
    from logic.keyorder import KeyOrder
    bad = []
    if settings.logic != "nologic":
        player = explorer.Explorer()
        player.visit(logic.start)
        if logic.windfish not in player.getAccessableLocations():
            bad.append("can't be won")
        bad += ["can get stuck with %s" % key for key in KeyOrder(logic).stuck()]

    log = readBack(rom, settings)
    doors, made, read = patches.doors.readDoors(rom), checksOf(logic), checksOf(log.logic)
    if settings.overworld == "dungeondive" and log.logic.world_setup.entrance_mapping != logic.world_setup.entrance_mapping:
        bad.append("the dungeons' doors lead elsewhere in the ROM")
    if picks(doors) != picks(logic.world_setup.doors):
        bad.append("other doors in the ROM")
    if not settings.nothing:
        if set(made) != set(read):
            bad.append("other checks in the spoiler log: %s" % sorted(set(made) ^ set(read))[:5])
        if log.inaccessibleItems and settings.accessibility == "all" and settings.logic != "nologic":
            bad.append("spoiler log: %d items out of reach" % len(log.inaccessibleItems))
    dungeon_of = {name: check._location.dungeon for name, check in made.items()}
    for name in made:
        if name in read and type(made[name]).__name__ != "StartItem" and (made[name].item, dungeon_of[name]) != (read[name].item, read[name]._location.dungeon):
            bad.append("%s: %s in the seed, %s in the ROM" % (name, made[name].item, read[name].item))
    with open(filename, "rb") as f:
        tracker = trackerData.fromRom(f.read())
    bad += ["tracker: %s in the wrong dungeon" % check["id"] for check in tracker["checks"] if check["id"] in made and check["dungeon"] != dungeon_of[check["id"]]]
    for name, check in made.items():
        item = re.fullmatch(r"(KEY|KEYRING|NIGHTMARE_KEY|MAP|COMPASS)(\d)", check.item or "")
        if item:
            setting = {"MAP": "dungeon_maps", "COMPASS": "dungeon_maps", "NIGHTMARE_KEY": "nightmare_keys"}.get(item[1], "dungeon_keys")
            if getattr(settings, setting) == "" and dungeon_of[name] != int(item[2]):
                bad.append("%s is outside of its dungeon: %s" % (item[0], name))
    if doors and not settings.race:
        bad += lockedDoors(rom, doors, settings)
    if doors and doors.links:
        bad += walkingProblems(made, doors, rom, settings)
    if doors and settings.vanilladungeons == "random" and settings.overworld == "normal" and not 1 <= sum(n in range(9) for n in doors.kinds) <= 8:  # (the drawn rooms are none)
        bad.append("%s change" % sorted(doors.kinds))
    if settings.freecamera and settings.overworld == "normal" and not (doors and doors.links):
        bad += noCamera(rom)
    return bad


def noCamera(rom):
    """Every dungeon has rooms for the free camera"""
    from patches.freecamera import DUNGEON_MAPS, INDOOR_MAPS, ROOMS_BANK
    rooms = rom.banks[ROOMS_BANK]
    return ["no free camera in dungeon map %02X" % map_id for n, map_id in enumerate(DUNGEON_MAPS, len(INDOOR_MAPS)) if not any(rooms[n * 0x100:n * 0x100 + 0x100])]


def lockedDoors(rom, doors, settings):
    """The locked doors in the ROM's rooms (a nightmare door is one, too): are they where the seed has them?"""
    from patches.bossdoors import nightmareSides
    from patches.doors import OBJECTS
    from doorrando import KEY
    from roomEditor import RoomEditor
    there = {(room, obj.type_id - OBJECTS[KEY]) for room in set(doors.rooms) for obj in RoomEditor(rom, room).objects
             if obj.type_id in range(OBJECTS[KEY], OBJECTS[KEY] + 4)}
    drawn = {room: own.part() for room, own in rom.own_rooms.items() if own.drawing}  # (where a room is only a way in, it has a shutter)
    nightmare = {(room, side) for room, side in nightmareSides(doors) if room in doors.rooms and not (room in drawn and "NSWE"[side] in drawn[room].only_in)}
    bad = ["the nightmare door in %03X is no door" % room for room, _ in sorted(nightmare - there)]
    if settings.dungeon_keys == "removed":
        bad += ["%03X still has a small key door" % room for room, _ in sorted(there - nightmare)]
    return bad


def walkingProblems(checks, doors, rom, settings):
    import tiles
    from places import TOWER_AFTER
    bad, graph = [], tiles.Graph(rom, doors, careful=settings.logic in ("", "casual"))
    dungeons = doors.crossed
    everywhere = graph.roomsOf(graph.flood(dungeons, lambda need: True))
    whole = {room: (own.id & 0xFF, own.number) for room, own in rom.own_rooms.items() if own.drawing}  # (tiles.py only looks at the exits of a big room)
    there = {whole[room] for room in everywhere if room in whole}
    everywhere |= {room for room in whole if whole[room] in there}
    missing = set(graph.rooms.at) - everywhere - tiles.BOSS_VIEWS
    if missing:
        bad.append("no way into %s" % " ".join("%03X" % room for room in sorted(missing)))
    if settings.crossdoors != "contained" or settings.dungeon_keys or settings.keyrings or settings.nothing or settings.accessibility != "all" \
            or settings.logic in ("glitched", "hell", "nologic"):
        return bad  # (keys can be elsewhere, or there are ways past the doors)
    before = {after: room for room, after in TOWER_AFTER.items()}
    for dungeon in dungeons:
        found = lambda item: [before.get(check.room, check.room) for check in checks.values() if check.item == item + str(dungeon) and check._location.dungeon == dungeon]
        problem = outOfKeys(graph, dungeon, found("KEY"), found("NIGHTMARE_KEY"))
        if problem:
            bad.append("dungeon %d: %s" % (dungeon, problem))
    return bad


def outOfKeys(graph, dungeon, key_rooms, nightmare_rooms, most=60):
    """Opens the dungeon's doors in any order (up to most situations): does Link ever stand at a door without a key?"""
    todo, done = [frozenset()], set()
    while todo and len(done) < most:
        opened = todo.pop()
        if opened in done:
            continue
        done.add(opened)
        nightmare = not nightmare_rooms
        while True:
            areas = graph.flood((dungeon,), lambda need: (need.lock is None or need.lock in opened) and (need.nightmare is None or nightmare))
            rooms = graph.roomsOf(areas)
            if nightmare or not rooms & set(nightmare_rooms):
                break
            nightmare = True
        # (only its own doors: in a Dungeon chain its entrance leads back into the dungeon before)
        closed = {lock for area in areas for lock in graph.near[area] if graph.locks[lock] == dungeon} - opened
        keys = sum(room in rooms for room in key_rooms)
        if closed and keys <= len(opened):
            return "no key left after %d doors" % len(opened)
        todo += [opened | {lock} for lock in closed]
    return None


def test(number, args):
    from romTables import ROMWithTables
    from settings import Settings
    settings = settingsFor(number, args)
    filename = "test_random%d.gbc" % args.part
    try:
        logic = common.makeSeed(args.rom, settings, filename)
    except common.NoSeed as e:
        return None, "%s %s" % (e, common.describe(settings))
    with open(filename, "rb") as f:
        rom = ROMWithTables(f)
    used = Settings()  # (as the seed has them: some settings change others)
    used.loadShortString(rom.readShortSettings())
    bad = problems(logic, filename, rom, used)
    os.remove(filename)
    return not bad, "%s %s" % ("; ".join(bad[:8]), common.describe(settings))


if __name__ == "__main__":
    common.run(common.arguments(__doc__), test)
