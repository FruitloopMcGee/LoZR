"""Plays whole seeds with Crossed doors: starts with nothing and takes every item in reach, until all checks are done.

The logic decides what is in reach in the overworld and what a check takes. In the dungeons Link must also be able to walk there on
the ROM's own tiles (tiles.py), with only the items and keys found so far. So a dungeon the logic is wrong about shows up as BAD.

    python3 tests/play_seeds.py zelda.gbc
    python3 tests/play_seeds.py zelda.gbc --chain --seconds 300 -s insane=many -s dungeonfloors=4
"""
import os
import random

import common
from places import FIGHTS, LAST_ROOM, PLACES, STAYS_OPEN, TOWER_AFTER

ITEMS = ("FEATHER", "PEGASUS_BOOTS", "HOOKSHOT", "FLIPPERS", "BOMB", "SWORD", "BOW", "MAGIC_ROD", "BOOMERANG", "MAGIC_POWDER", "POWER_BRACELET", "SOMARIA", "ICE_ROD", "OCARINA")


def settingsFor(number, args):
    r = random.Random(number)
    settings = {
        "seed": "play%d" % number, "crossdoors": r.choice(["contained", "contained", "stairs"]), "doorrando": r.random() < .7,
        "dungeon_keys": r.choice(["", "", "keysanity", "removed"]), "nightmare_keys": r.choice(["", "keysanity"]), "logic": r.choice(["casual", "", ""]),
        "bosssouls": r.random() < .3, "entranceshuffle": r.choice(["none", "none", "simple", "split"]),
        "vanilladungeons": r.choice(["", "", "random"]),
        "insane": r.choice(["", "rare", "common", "many", "random"]), "dungeonfloors": r.choice(["", "2", "4"]),
    }
    settings["customrooms"] = random.Random("custom %d" % number).choice(["", "rare", "common", "many", "random"])
    new = random.Random("new items %d" % number)
    settings.update({key: new.random() < .5 for key in ("somaria", "icerod", "raft")})
    if args.chain:
        settings.update(overworld="dungeonchain", entranceshuffle="none", dungeonchainlength=r.choice("345678"))
    return common.withSettings(settings, args)


class Player:
    def __init__(self, rom, logic, settings):
        import patches.doors
        import tiles
        self.logic, self.doors = logic, patches.doors.readDoors(rom)
        self.dungeons = self.doors.crossed
        self.chain = [dungeon for dungeon in logic.world_setup.dungeon_chain or [] if dungeon in self.dungeons]  # (the logic decides about vanilla ones)
        who = {**self._ownMinibosses(rom), **self.doors.fights}
        self.fights = {room: FIGHTS[name] for room, name in who.items()}
        self.graph = tiles.Graph(rom, self.doors, self.fights, careful=settings["logic"] in ("", "casual"))
        self.keys = self.graph.keysFor(self.dungeons)
        if settings["crossdoors"] == "contained":  # (each dungeon has only its own entrance)
            for dungeon in self.dungeons:
                own = self.graph.keysFor((dungeon,))
                self.keys.update({lock: count for lock, count in own.items() if self.graph.locks[lock] == dungeon})

    def _ownMinibosses(self, rom):
        """{room: name}: who is in the dungeons' own miniboss rooms"""
        from patches.enemies import MINIBOSS_ENTITIES, MINIBOSS_ROOMS
        from roomEditor import RoomEditor
        result = {}
        for room in MINIBOSS_ROOMS.values():
            if room in self.doors.rooms:
                there = {entity[2] for entity in RoomEditor(rom, room).entities}
                result.update({room: name for name, entities in MINIBOSS_ENTITIES.items() if name in FIGHTS and entities[0][2] in there})
        return result

    def tilesOf(self, check):
        """The tiles from where Link can take a check"""
        import fights
        rooms = self.graph.rooms
        before = {after: room for room, after in TOWER_AFTER.items()}
        room = before.get(check.room, check.room)
        if room in rooms.side:
            return [(room, 0)]
        own = rooms.rom.own_rooms.get(room)
        if own and own.drawing:  # (its chest: as tiles.py _drawn has it)
            drawing = own.part().drawing
            before = drawing.chest + drawing.wide
            screens = [other for other, its in rooms.rom.own_rooms.items() if its.drawing and (its.id & 0xFF, its.number) == (own.id & 0xFF, own.number)]
            return [(screens[drawing.screen[before]], drawing.parts()[drawing.screen[before]].local(before))]
        ground = [(room, tile) for tile in range(80) if rooms.free[room][tile] and not self.graph.isGap((room, tile))]
        if type(check).__name__ == "BossFight":  # (his item lies somewhere on the floor of the fight)
            x1, y1, x2, y2 = fights.ROOMS[check.room]["floor"]
            return [place for place in ground if x1 <= place[1] % 10 <= x2 and y1 <= place[1] // 10 <= y2] or ground
        known = [(at, x + y * 10) for at, x, y in PLACES.get(check._location.name, ()) if at == room]
        chests = [tile for tile in range(80) if rooms.tiles[room][tile] == 0xA0]
        beside = [(room, chest + step) for chest in chests for step in (10, -1, 1)]
        return [place for place in known if not self.graph.isGap(place)] or [place for place in beside if place in ground] or ground

    def play(self):
        """Returns (the checks he could not take, can he finish the seed?, rounds)"""
        import explorer
        from locations.keyLocation import KeyLocation
        checks = {check: check.item for check in self.logic.iteminfo_list
                  if type(check) is not KeyLocation and check.room in self.doors.rooms and check.item is not None}
        tiles = {check: self.tilesOf(check) for check in checks}
        entrances = self._entrances()
        taken, rounds = set(), 0
        while True:
            rounds += 1
            for check, item in checks.items():
                check.item = item if check in taken else None
            player = explorer.Explorer()
            player.visit(self.logic.start)
            inventory, places = player._Explorer__inventory, player.getAccessableLocations()  # (with how many of each)
            self.has = {item for item in ITEMS if item in inventory} | ({"MIRROR"} if inventory.get("SHIELD", 0) > 1 else set())
            areas = self._walk([dungeon for dungeon, place in entrances.items() if place in places], inventory)
            new = {check for check in checks if check not in taken and check._location in places and self._canWin(check.room)
                   and any(self.graph.reached(areas, tile) for tile in tiles[check])}
            if not new:
                break
            taken |= new
        won = self.logic.windfish in places
        if self.chain:
            won = won and self._inLastRoom(areas, self.chain[-1])
        for check, item in checks.items():
            check.item = item
        return [check for check in checks if check not in taken], won, rounds

    def _canWin(self, room):
        return room not in self.fights or any(items <= self.has for items in self.fights[room])

    def _entrances(self):
        """{dungeon: its entrance in the logic}"""
        seen, todo = {self.logic.start}, [self.logic.start]
        while todo:
            for place, _ in todo.pop().connections:
                if place not in seen:
                    seen.add(place)
                    todo.append(place)
        names = {"D%d Entrance" % dungeon: dungeon for dungeon in self.dungeons}
        return {names[place.name]: place for place in seen if place.name in names}

    def _inLastRoom(self, areas, dungeon):
        room = LAST_ROOM[dungeon]
        return any(self.graph.reached(areas, (room, tile)) for tile in range(80) if self.graph.rooms.free[room][tile])

    def _walk(self, dungeons, inventory):
        def can(need):
            if need.items is not None and not any(items <= self.has for items in need.items):
                return False
            if need.lock is not None:
                return inventory.get("KEY%d" % self.graph.locks[need.lock], 0) >= self.keys[need.lock]
            if need.nightmare is not None:
                return "NIGHTMARE_KEY%d" % need.nightmare in inventory
            if need.boss is not None:  # (it takes no key if the nightmare door is another one. The Color Dungeon's never does)
                return bool(self.doors.nightmare(need.boss)) or need.boss == 0 or "NIGHTMARE_KEY%d" % need.boss in inventory
            return True
        if not self.chain:
            return self.graph.flood(dungeons, can)
        # Dungeon chain: he starts in the first dungeon. The last room of each leads to the next, also if he gets there by stairs
        starts = [dungeon for dungeon in self.chain[:1] if dungeon in dungeons]
        while True:
            areas = self.graph.flood(starts, can)
            more = [after for dungeon, after in zip(self.chain, self.chain[1:])
                    if after not in starts and after in dungeons and self._inLastRoom(areas, dungeon)]
            if not more:
                return areas
            starts += more


def test(number, args):
    from romTables import ROMWithTables
    settings = settingsFor(number, args)
    filename = "test_play%d.gbc" % args.part
    try:
        logic = common.makeSeed(args.rom, settings, filename)
    except common.NoSeed as e:
        return None, "%s %s" % (e, common.describe(settings))
    if not logic.world_setup.doors.links:
        return None, "all of its dungeons are vanilla %s" % common.describe(settings)
    with open(filename, "rb") as f:
        player = Player(ROMWithTables(f), logic, settings)
    left, won, rounds = player.play()
    os.remove(filename)
    text = "rounds %d, checks left %d, %s, %s" % (rounds, len(left), "won" if won else "NOT WON", common.describe(settings))
    if left:
        text += " first left: %s, he has %s" % ([check.nameId for check in left[:5]], sorted(player.has))
    unshut = ["%03X/%d" % place for place in sorted(player.graph.unshut - STAYS_OPEN) if place[0] in player.doors.fights]
    if unshut:
        text += " doorways of fights that don't shut: %s" % unshut
    return won and not left and not unshut, text


if __name__ == "__main__":
    common.run(common.arguments(__doc__, chain={"action": "store_true", "help": "Dungeon chain"}), test)
