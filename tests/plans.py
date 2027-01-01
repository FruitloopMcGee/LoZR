"""Makes seeds from random plans (plandoMaker.py) with all kinds of settings, and reads the ROM: is every item where the plan has it?
And the bosses, minibosses, entrances and doors that some of the plans choose (planworld.py)?

    python3 tests/plans.py zelda.gbc
    python3 tests/plans.py zelda.gbc --seconds 300 -s crossdoors=contained
"""
import argparse
import contextlib
import io
import json
import os
import random
import re

import common
from random_seeds import checksOf, lockedDoors, settingsFor, walkingProblems


def drawRoom(r):
    """A random room (roomdraw.py) that works, as text"""
    import roomdraw
    while True:
        look, group = r.randint(1, 8), r.choice(("", "", "water", "lava", "conveyor belts", "spikes"))
        tiles = [roomdraw.OUTSIDE if n < 10 or n >= 70 or n % 10 in (0, 9) else roomdraw.FLOOR for n in range(80)]
        pieces = [roomdraw.POT, roomdraw.BLOCK, roomdraw.PUSH_BLOCK, roomdraw.CRACKED_BLOCK, roomdraw.CRYSTAL, roomdraw.STATUE, roomdraw.UNLIT, roomdraw.LIT, roomdraw.FLOOR_2, roomdraw.CRUMBLES, roomdraw.ICE, roomdraw.HIDDEN_FLOOR, roomdraw.HIDDEN_PIT]
        pieces += [tile for tile, of in roomdraw.GROUPS.items() if of == group]
        inside = [n for n in range(80) if tiles[n] == roomdraw.FLOOR]
        for _ in range(r.choice((0, 1, 2))):  # a row of something, from side to side
            tile, y = r.choice((roomdraw.PITS[0], roomdraw.POT, 0x21, 0x22, roomdraw.BLOCK, *pieces[10:])), r.randint(2, 5)
            tiles[y * 10 + 1:y * 10 + 9] = [tile] * 8
        for n in r.sample(inside, r.choice((0, 3, 8, 14))):
            tiles[n] = r.choice(pieces)
        if r.random() < .6:
            tiles[r.choice(inside)] = roomdraw.CHEST
        rules, event = "", r.choice(("-", "R", "R", "R", "KD", "KC", "KDC", "PD", "PC", "TD", "TDC", "SD", "SC"))
        exits = ",".join(side + str(r.choice((4, 4, 4, 1, 6)) if side in "NS" else r.choice((3, 3, 3, 4))) + ("!" if r.random() < .15 else "") for side in r.sample("NESW", r.randint(1, 4)))
        enemies = ",".join("%02X.%d" % (r.choice([enemy for enemy in roomdraw.ENEMIES if enemy not in (roomdraw.FILLER, roomdraw.HANDLE)]), n) for n in r.sample(inside, r.choice((0, 1, 2, 4))))
        if r.random() < .3:
            top = [n for n in range(1, 9) if tiles[n + 10] in roomdraw.WALK]
            tiles[r.choice(top) if top else 0] = roomdraw.LEVER if top else roomdraw.OUTSIDE
        if event == "R":
            some = [entry for entry in enemies.split(",") if entry]
            try:
                rules = drawRules(r, tiles, inside, some)
            except IndexError:  # (no more squares)
                continue
            enemies = ",".join(some)
        if r.random() < .4:
            puzzles(r, tiles, [n for n in inside if tiles[n] == roomdraw.FLOOR])
        if r.random() < .5:
            raised(r, tiles, [n for n in inside if tiles[n] == roomdraw.FLOOR])
        if event == "R" and rules and r.random() < .4:
            rules = morePuzzles(r, tiles, [n for n in inside if tiles[n] == roomdraw.FLOOR], rules)
        turning, balls = [n for n in range(80) if tiles[n] in roomdraw.TURNS and tiles[n] not in roomdraw.COLORED], []
        for ball in r.sample([n for n in inside if tiles[n] == roomdraw.FLOOR], r.randint(1, 3)) if turning and tiles.count(roomdraw.FLOOR) > 9 and r.random() < .6 else ():
            tiles[ball] = roomdraw.BALL
            balls.append("%d:%s" % (ball, ".".join(map(str, r.sample(turning, r.randint(1, len(turning)))[:16]))))
        text = "/".join((str(look), event, exits, bytes(tiles).hex().upper(), enemies, "ROOM %d" % r.randint(1, 999))) + ("/" + rules if rules else "")
        if balls:
            text += "/" * (9 - text.count("/")) + ",".join(balls)
        try:
            roomdraw.Drawing(text).check()
            return text
        except roomdraw.Problem:
            continue


def drawnRooms(rom):
    """Is everything in the rooms that somebody drew where they drew it?"""
    import roomdraw
    from roomEditor import RoomEditor
    bad = []
    for room, own in rom.own_rooms.items():
        if own.drawing:
            part, there = own.part(), RoomEditor(rom, room)
            drawing, tiles = part.drawing, there.getTileArray()
            for cell, tile in enumerate(part.inRom()):
                inside = part.cells[cell] not in drawing.border
                if (inside or tile == roomdraw.LEVER) and tiles[cell] != tile:
                    bad.append("%s: %02X at %d, not %02X" % (own.drawing[-30:], tiles[cell], cell, tile))
            if len(there.entities) != len(part.enemies) + any(tile in roomdraw.DRAWN for tile in part.tiles):
                bad.append("%s: %d enemies" % (own.drawing[-30:], len(there.entities)))
            for enemy, cell in drawing.enemiesOn(part.n, drawing.allEnemies()):  # (is its picture there?)
                for slot, sheets in roomdraw.spritesOf(enemy).items():
                    if own.sheets[slot] not in sheets:
                        bad.append("%s: no picture for %02X" % (own.drawing[-30:], enemy))
    return bad


def puzzles(r, tiles, free):
    """Ice blocks and warp tiles, or the statue"""
    import roomdraw
    free, take = list(free), lambda: free.pop(r.randrange(len(free)))
    if len(free) < 10:
        return
    if r.random() < .3:
        tiles[take()] = roomdraw.TWIN
    for _ in range(0 if roomdraw.TWIN in tiles else r.choice((0, 1, 2))):
        tiles[take()] = roomdraw.ICE_BLOCK
    for tile in roomdraw.WARPS[:r.choice((0, 1, 1, 2, 3))]:
        tiles[take()] = tiles[take()] = tile


def raised(r, tiles, free):
    """A raised floor with stairs"""
    import roomdraw
    wide, high = r.randint(1, 4), r.randint(1, 2)
    x, y = r.randint(2, 8 - wide), r.randint(2, 6 - high)
    rim = {cx + cy * 10: {(0, 0): 0x2C, (1, 0): 0x22, (2, 0): 0x2B, (0, 1): 0x24, (2, 1): 0x23, (0, 2): 0x2A, (1, 2): 0x21, (2, 2): 0x29}.get(
        ((cx >= x) + (cx >= x + wide), (cy >= y) + (cy >= y + high)), roomdraw.FLOOR_2) for cx in range(x - 1, x + wide + 1) for cy in range(y - 1, y + high + 1)}
    if all(cell in free for cell in rim):
        edges = [cell for cell, tile in rim.items() if tile in roomdraw.LEDGES]
        for cell in r.sample(edges, r.choice((0, 1, 1, 2))):
            rim[cell] = roomdraw.STAIRS if rim[cell] in (0x21, 0x22) else roomdraw.STAIRS_SIDE
        for cell, tile in rim.items():
            tiles[cell] = tile


def morePuzzles(r, tiles, free, rules):
    """Those that have a rule of their own, which comes last. And some that go anywhere"""
    import roomdraw
    free, take = r.sample(free, len(free)), lambda: free.pop()
    if len(free) < 14:
        return rules
    kind, more = r.choice("CMFEER----"), ""
    if kind == "C":
        cells = [take() for _ in range(r.randint(2, 4))]
        for cell in cells:
            tiles[cell] = r.choice(roomdraw.SYMBOLS)
        more = "C" + ".".join("%02d" % cell for cell in cells)
    elif kind == "M":
        for card in r.sample(roomdraw.CARDS, r.randint(1, 3)):
            tiles[take()] = tiles[take()] = card
        more = "M"
    elif kind == "F":
        corner = r.choice([n for n in free if n + 11 in free and n + 1 in free and n + 10 in free] or [None])
        if corner:
            free = [n for n in free if n not in (corner, corner + 1, corner + 10, corner + 11)]
            for part in roomdraw.PICTURE:
                tiles[take()] = part
            more = "F%02d" % corner
    elif kind == "R":
        cell = take()
        tiles[cell] = roomdraw.SONG
        more = "R%02d*%s%s" % (cell, "".join(r.choice("UDLRB") for _ in range(r.randint(3, 8))), r.choice(("", "?")))
    elif kind == "E":
        for _ in range(r.randint(2, 4)):
            tiles[take()] = roomdraw.PUSH_BLOCK
        tiles[take()] = roomdraw.THIEF
        more = "E"
    else:
        some = r.choice(((roomdraw.FIELD, roomdraw.FIELD_PIT), roomdraw.ARROWS, (roomdraw.TRAIL, roomdraw.TRAIL, roomdraw.KEG), roomdraw.COLORED))
        for _ in range(r.randint(2, 9)):
            tiles[take()] = r.choice(some)
        if some is roomdraw.COLORED:
            tiles[take()] = roomdraw.BALL
    done, slash, texts = rules.partition("/")
    return done + ("," + more + ">" + r.choice(("N", "D")) if more and done.count(",") < 7 else "") + slash + texts


def rails(r, tiles, free):
    """A cart, and where it can go"""
    import roomdraw
    names, way = {1: "E", -1: "W", 10: "S", -10: "N"}, [r.choice(free)]
    for _ in range(r.randint(3, 12)):
        there = [way[-1] + step for step in names if way[-1] + step in free and way[-1] + step not in way]
        if not there:
            break
        way.append(r.choice(there))
    if len(way) < 3:
        return
    for before, cell, after in zip(way, way[1:], way[2:]):
        ends = {names[before - cell], names[after - cell]}
        tiles[cell] = next(tile for some in (roomdraw.POINTS if r.random() < .2 else {}, roomdraw.TRACKS) for name, tile in some.items() if set(name) == ends)
    tiles[way[0]], tiles[way[-1]] = r.choice((roomdraw.CART, roomdraw.CART, roomdraw.STATION)), roomdraw.STATION  # (without a cart: for the cane)
    free[:] = [cell for cell in free if cell not in way]


def drawRules(r, tiles, inside, enemies):
    """Random rules for these tiles, which get what the rules are about: the rules and their texts"""
    import roomdraw
    free, rules, doors, chest, texts, once = r.sample(inside, len(inside)), [], False, False, [], set("PWIVY")
    block = lambda: [(x, y) for x, y in ((r.randint(1, 6), r.randint(1, 4)),)][0]
    looks = {"B": roomdraw.MARK, "T": roomdraw.UNLIT, "S": roomdraw.STATUE, "P": roomdraw.PAD, "W": roomdraw.STEP, "I": roomdraw.LAMP, "V": roomdraw.PITS[1], "X": roomdraw.SWITCH, "A": roomdraw.STONE, "J": roomdraw.GEM, "L": roomdraw.SUN}
    if roomdraw.CRYSTAL in tiles:
        once |= {"Q"}  # (not both)
    for n in range(r.choice((1, 1, 2, 3, 4))):
        when = r.choice(("KBUUOTGSZHPWIVXANJJLL" + "QQ" * ("Q" not in once)))
        if when in "PWIV":
            if when not in once:
                continue
            once.discard(when)
        if when in "WIV":  # squares side by side
            x, y = block()
            wide, high = r.choice(((2, 2), (3, 2), (3, 3), (4, 2), (2, 1)))
            cells = [(y + b) * 10 + x + a for b in range(high) for a in range(wide) if x + a <= 8 and y + b <= 6]
            if len(cells) < 2 or not set(cells) <= set(free):
                continue
            free = [cell for cell in free if cell not in cells]
            if when == "V":
                beside = [cell - 1 for cell in cells if cell - 1 in free]
                if not beside:
                    continue
                enemies.append("B1.%d" % beside[0])
                free.remove(beside[0])
                tiles[beside[0]] = roomdraw.FLOOR
        elif when == "N":
            cells = [n for n in r.sample(range(1, 9), 2) if tiles[n + 10] == tiles[n + 20] == roomdraw.FLOOR]
            if not cells or any(entry.startswith("69.") for entry in enemies):
                continue
            enemies += ["69.%d" % cell for cell in cells]
            free = [cell for cell in free if cell - 10 not in cells and cell - 20 not in cells]
        else:
            cells = [free.pop() for _ in range({"K": 0, "Z": 0, "S": 1, "A": 1, "O": r.randint(2, 4), "P": r.randint(2, 6), "H": r.randint(2, 3), "J": r.randint(2, 5)}.get(when, r.randint(1, 2 if when == "Q" else 3)))]
        for cell in cells if when != "N" else ():
            tiles[cell] = roomdraw.ICE_GEM if when == "J" and tiles[cell] == roomdraw.ICE else r.choice(roomdraw.TARGETS) if when == "Q" else looks.get(when, r.choice((roomdraw.POT, roomdraw.CRACKED_BLOCK)) if when == "G" else roomdraw.BUTTON)
        if when == "L":  # (each stone has a lamp, and some mirrors)
            for cell in cells:
                way, (dx, dy) = r.choice(list(roomdraw.LIGHTS.items()))
                there = cell - (dx + dy * 10) * r.randint(1, 5)
                if there in free:
                    free.remove(there)
                    tiles[there] = way
            for _ in range(r.randint(0, 3)):
                tiles[free.pop()] = r.choice((*roomdraw.MIRRORS, roomdraw.TURN_SLASH, roomdraw.TURN_BACK))
        for _ in cells[(when == "H") + (r.random() < .3):] if when in "BHQ" else ():  # (sometimes one is missing: the cane, the Ice Rod)
            tiles[free.pop()] = r.choice(list(roomdraw.DICE)) if when == "Q" else roomdraw.PUSH_BLOCK
        does = []
        if r.random() < .3:
            does.append("F%02X.%s" % (r.choice((0x0D, 0x0D, 0xAE, 0xA6, 0xA7, roomdraw.ICE)), ".".join("%02d" % free.pop() for _ in range(r.randint(1, 3)))))
        if r.random() < .2:
            does.append("E%02X.%02d" % (r.choice([enemy for enemy in roomdraw.ENEMIES if enemy not in (roomdraw.FILLER, roomdraw.HANDLE)]), free.pop()))
        if when == "A" or r.random() < .1:
            texts.append(r.choice(("Hit both, hero!", "Beware.", "It's a secret to everybody. Isn't it?")))
            does.append("M%d" % len(texts))
        if "Y" in once and r.random() < .15:
            x, y = block()
            way = [y * 10 + x + a for a in range(3)]
            if set(way) <= set(free):
                once.discard("Y")
                free = [cell for cell in free if cell not in way]
                for cell in way:
                    tiles[cell] = roomdraw.PITS[1]
                does.append("Y" + ".".join(map(str, way)))
        if roomdraw.CHEST in tiles and not chest and r.random() < .5:
            chest = does.append("C") is None
        if not doors and r.random() < .5 or not does:
            doors = does.append("D") is None
        after = "@%d" % r.randint(1, len(rules)) + ("~%d" % r.choice((5, 10, 30)) if when in "UXO" and r.random() < .3 else "") if rules and r.random() < .5 else ""
        rules.append("%s%s%s%s>%s" % (when, ".".join("%02d" % cell for cell in cells), "!" * (len(rules) > 0 and r.random() < .2), after, "+".join(does)))
    if r.random() < .25:
        rails(r, tiles, free)
    return ",".join(rules) + ("/" + "|".join(texts) if texts else "")


def wallsOf(tiles):
    """What the maker makes of walls (www/js/plandoroom.js tilesOf). tiles: {(x, y): tile}"""
    import roomdraw
    floor = lambda x, y: tiles.get((x, y), roomdraw.OUTSIDE) not in (roomdraw.OUTSIDE, roomdraw.LEVER)
    result = dict(tiles)
    for (x, y), tile in tiles.items():
        if tile == roomdraw.OUTSIDE:
            sides = "".join(side for side, dx, dy in (("n", 0, -1), ("s", 0, 1), ("w", -1, 0), ("e", 1, 0)) if floor(x + dx, y + dy))
            corners = [number for number, dx, dy in ((0x25, 1, 1), (0x26, -1, 1), (0x27, 1, -1), (0x28, -1, -1)) if floor(x + dx, y + dy)]
            result[x, y] = {"s": 0x21, "n": 0x22, "e": 0x23, "w": 0x24, "se": 0x29, "sw": 0x2A, "ne": 0x2B, "nw": 0x2C}.get(sides, roomdraw.OUTSIDE) if sides else corners[0] if corners else roomdraw.OUTSIDE
    return result


def drawBig(r):
    """A big room: screens that touch, some things in them, and rules that go over all of them. Tries until one works"""
    import roomdraw
    for _ in range(60):
        screens = [(0, 0)]
        for _ in range(r.choice((1, 1, 2, 3, 3, 5, 8))):
            screens.append(r.choice([(x + dx, y + dy) for x, y in screens for dx, dy in roomdraw.STEPS.values() if (x + dx, y + dy) not in screens]))
        left, top = (min(place[n] for place in screens) for n in (0, 1))
        screens = [(x - left, y - top) for x, y in screens]
        if max(max(place) for place in screens) > 6:
            continue
        number = lambda x, y: screens.index((x // 10, y // 8)) * 100 + x % 10 + y % 8 * 10
        there = lambda x, y: (x // 10, y // 8) in screens
        tiles, inside = {}, []
        for x, y in ((sx * 10 + x, sy * 8 + y) for sx, sy in screens for y in range(8) for x in range(10)):
            edge = not all(there(x + dx, y + dy) for dx, dy in roomdraw.STEPS.values())
            tiles[x, y] = roomdraw.OUTSIDE if edge else roomdraw.FLOOR
            inside += [] if edge else [(x, y)]
        free = r.sample(inside, len(inside))
        for tile in r.sample((roomdraw.POT, roomdraw.CRACKED_BLOCK, roomdraw.PITS[1], roomdraw.ICE, roomdraw.BLOCK, roomdraw.SPIKES, roomdraw.STATUE, roomdraw.HIDDEN_FLOOR, roomdraw.FLOOR_2), r.randint(0, 4)):
            for _ in range(r.randint(1, 3 * len(screens))):
                x, y = free.pop()
                tiles[x, y] = tile
                while tile in (roomdraw.ICE, roomdraw.PITS[1]) and r.random() < .7:  # (a line)
                    x += 1
                    if (x, y) not in free:
                        break
                    free.remove((x, y))
                    tiles[x, y] = tile
        chest = r.random() < .5
        if chest:
            tiles[free.pop()] = roomdraw.CHEST
        exits = [(n, side) for n, (x, y) in enumerate(screens) for side, (dx, dy) in roomdraw.STEPS.items() if (x + dx, y + dy) not in screens]
        exits = ["%s%s%d%s" % (n or "", side, 4 if side in "NS" else 3, "!" * (r.random() < .1)) for n, side in r.sample(exits, r.randint(1, min(5, len(exits))))]
        for text in exits:
            n, side, at = int(text.strip("!")[:-2] or 0), text.strip("!")[-2], int(text.strip("!")[-1])
            for cell in roomdraw.openings(side, at):
                x, y = screens[n][0] * 10 + cell % 10 - roomdraw.STEPS[side][0], screens[n][1] * 8 + cell // 10 - roomdraw.STEPS[side][1]
                tiles[x, y] = roomdraw.FLOOR
                free = [cell for cell in free if cell != (x, y)]
        enemies = ["%02X.%d" % (r.choice((0x19, 0x1B, 0x1E)), number(*free.pop())) for _ in range(r.choice((0, 0, 1, 3, 6)))]
        looks, rules, doors, brings = {"U": roomdraw.BUTTON, "O": roomdraw.BUTTON, "J": roomdraw.GEM, "X": roomdraw.SWITCH, "T": roomdraw.UNLIT, "G": roomdraw.POT, "B": roomdraw.MARK}, [], False, 0
        for n in range(r.choice((1, 2, 2, 3))):
            when = r.choice("UUOOJJXTGBK")
            cells = [free.pop() for _ in range({"K": 0, "O": r.randint(2, 6), "B": 1}.get(when, r.randint(1, 5)))]
            for cell in cells:
                tiles[cell] = looks[when]
            if when == "B":
                tiles[free.pop()] = roomdraw.PUSH_BLOCK
            does = ["F%02X.%s" % (r.choice((0x0D, 0x20, 0xA6)), ".".join("%02d" % number(*free.pop()) for _ in range(r.randint(1, 4))))] if r.random() < .4 else []
            if r.random() < .3:
                does.append("E1B." + ".".join("%02d" % number(*free.pop()) for _ in range(r.randint(1, 3))))
            if chest and not brings and r.random() < .5:
                brings = does.append("C") is None
            if not doors and r.random() < .6 or not does:
                doors = does.append("D") is None
            rules.append("%s%s%s>%s" % (when, ".".join("%02d" % number(*cell) for cell in cells), "@%d" % r.randint(1, n) if n and r.random() < .5 else "", "+".join(does)))
        if r.random() < .3:  # ice blocks, and warp tiles on one screen
            for _ in range(r.randint(0, 3)):
                tiles[free.pop()] = roomdraw.ICE_BLOCK
            screen = r.choice(screens)
            here = [cell for cell in free if (cell[0] // 10, cell[1] // 8) == screen][:2]
            for cell in here if len(here) == 2 else ():
                tiles[cell] = roomdraw.WARPS[0]
        looks = wallsOf(tiles)
        text = "".join("%02X" % looks[sx * 10 + x, sy * 8 + y] for sx, sy in screens for y in range(8) for x in range(10))
        code = "/".join((str(r.randint(1, 8)), "R", ",".join(exits), text, ",".join(enemies), "BIG %d" % r.randint(1, 999), ",".join(rules), "", ".".join("%d%d" % place for place in screens) + "C" * (r.random() < .5)))
        try:
            roomdraw.Drawing(code).check()
            return code
        except roomdraw.Problem:
            pass
    return drawRoom(r)


def withCopies(r, cells, number):
    """Some more rooms for a dungeon that a plan builds ({"D2-37": "136"}): copies (ownrooms.py) and drawn ones beside open doorways. And those: {"R1": its text}"""
    import crossed
    import ownrooms
    import roomdraw
    cells = {(int(name[3]), int(name[4])): room for name, room in cells.items()}
    drawn = {"R%d" % (number * 10 + n): drawBig(r) if r.random() < .4 else drawRoom(r) for n in range(1, r.choice((1, 3, 6)))}
    parts = {name: roomdraw.Drawing(code).parts() for name, code in drawn.items()}

    def exits(room):
        name, screen = re.fullmatch(r"(R[0-9]+)(?:\.([0-9]+))?(?:\+[0-9]+)?", room).groups()
        return parts[name][int(screen or 1) - 1].exits
    doors = lambda room: exits(room) if room.startswith("R") else {side: at for side, at, *_ in ownrooms.doorwaysOf(int(room.split("+")[0], 16))}
    for n in range(1, r.choice((0, 0, 3, 8)) + 1):
        free = []
        for cell, room in cells.items():
            for side, at in doors(room).items():
                there = crossed._next(cell, side)
                if there and there not in cells and there != crossed.LAST:
                    free += [(there, "%03X" % copy) for copy in ownrooms.COPIES if doors("%03X" % copy).get(crossed.OPPOSITE[side]) == at]
                    for room, screens in parts.items():
                        for part in screens:  # (a big room: all its screens need a place)
                            x, y = there[0] - part.drawing.screens[part.n][0], there[1] - part.drawing.screens[part.n][1]
                            spot = [(x + sx, y + sy) for sx, sy in part.drawing.screens]
                            if part.exits.get(crossed.OPPOSITE[side]) == at and all(0 <= a < 8 and 0 <= b < 8 and (a, b) not in cells and (a, b) != crossed.LAST for a, b in spot):
                                free += [(spot, room)] * 20
        if free:
            there, copy = r.choice(free)
            if isinstance(there, list):
                for k, cell in enumerate(there):
                    cells[cell] = "%s%s+%d" % (copy, ".%d" % (k + 1) if len(there) > 1 else "", number * 10 + n)
            else:
                cells[there] = "%s+%d" % (copy, number * 10 + n)
    return {"D%d-%d%d" % (number, *cell): room for cell, room in cells.items()}, drawn


def pickWorld(r, world):
    """Random choices, one after the other, as on the World tab: {what the maker accepted}, how many it refused"""
    import doorrando
    import plandoMaker
    chosen, refused, c = {}, 0, world["choices"]
    for _ in range(r.choice((0, 1, 3, 6, 10))):
        name = r.choice(("bosses", "minibosses", "entrances", "doors", "doors", "mix", "vanilla", "shut", "prices", "caves", "bingo", "hints", "hints", "pool", "rooms", "rooms", "rooms"))
        if name == "bosses" and c["bosses"]:
            what, value = r.choice(c["bosses"])["id"], r.choice(c["bossList"])["id"]
        elif name == "minibosses" and c["minibosses"]:
            what, value = r.choice(c["minibosses"])["id"], r.choice(c["minibossList"])["id"]
        elif name == "entrances" and c["entrances"]:
            what, value = r.choice(c["entrances"])["id"], r.choice(c["places"])["id"]
        elif name == "doors" and c["doorDungeons"]:
            ways = [d["id"] for floor in json.loads(plandoMaker.dungeonMap(r.choice(c["doorDungeons"])))["floors"] for d in floor["doors"]]
            what, value = r.choice(ways), r.choice(("OPEN", "KEY", "BOMB", "NIGHTMARE"))
        elif name == "rooms" and c["canBuild"] and c["crossed"] and not chosen.get("doors") and not chosen.get("shut") and not chosen.get("mix"):
            number, now, drawn = r.choice(c["crossed"]), {}, {}
            if number not in c["built"]:
                cells = json.loads(plandoMaker.dungeonRooms(number))["cells"]
                entrance = "%03X" % doorrando.DUNGEONS[number].ENTRANCE
                filled = json.loads(plandoMaker.fillDungeon(number, json.dumps({k: v for k, v in cells.items() if v == entrance}), r.choice((18, 32, 50))))
                now, drawn = withCopies(r, filled.get("cells", {}), number)
            if not now:
                refused += 1
                continue
            answer = json.loads(plandoMaker.changeWorld(json.dumps({**chosen, "rooms": {**chosen.get("rooms", {}), **now}, "drawings": {**chosen.get("drawings", {}), **drawn}})))
            if "error" in answer:
                refused += 1
                continue
            chosen["rooms"], chosen["drawings"] = {**chosen.get("rooms", {}), **now}, {**chosen.get("drawings", {}), **drawn}
            world.update(answer)
            c = world["choices"]
            continue
        elif name == "shut" and c["shutRooms"]:
            what, value = r.choice(sorted(c["shutRooms"])), r.choice(("YES", "NO"))
        elif name == "prices" and c["prices"]:
            price = r.choice(c["prices"])
            what, value = price["id"], r.randint(1, price["most"])
        elif name == "caves" and c["caves"]:
            what, value = r.choice(c["caves"])["id"], r.choice(("WALL", "OPEN"))
        elif name == "bingo" and c["goals"]:
            what, value = str(r.randint(1, 25)), r.choice(c["goals"])["id"]
        elif name == "hints" and c["hints"]:
            what, value = r.choice(c["hints"])["id"], "".join(r.choice("abc de fgh, ij'k: l#m;n! %{2A@=/\xe9\xdf<[~") for _ in range(r.choice((3, 40, 160))))
        elif name == "pool":
            what, value = r.choice([item["id"] for item in world["items"] if item["change"]]), r.choice((-2, -1, 1, 2))
        elif name == "mix" and c["crossed"] and not chosen.get("doors") and not chosen.get("shut"):
            what, value = "D%d" % r.choice(c["crossed"]) if c["mixAlone"] and r.random() < .7 else "ALL", r.randint(1, 5)
        elif name == "vanilla" and not chosen.get("rooms") and (c["crossedOn"] or c["doorsRandom"]) and not chosen.get("doors") and not chosen.get("mix") and not chosen.get("shut"):
            what, value = "D%d" % r.choice(c["doorDungeons"]), r.choice(("YES", "NO"))
        else:
            continue
        others = {k: v for k, v in chosen.get(name, {}).items() if name not in ("bosses", "entrances", "bingo") or v != value}
        answer = json.loads(plandoMaker.changeWorld(json.dumps({**chosen, name: {**others, what: value}})))
        if "error" in answer:
            refused += 1
            continue
        chosen[name] = {**others, what: value}
        world.update(answer)
        c = world["choices"]
    return chosen, refused


def worldInRom(chosen, there, made):
    """What of the plan's world is not in the ROM. there: the ROM's WorldSetup, made: the maker's"""
    import ownrooms
    import planworld
    bad = ["boss of %s" % n for n, boss in chosen.get("bosses", {}).items() if there.boss_mapping[int(n[1]) - 1] != planworld.BOSSES.index(boss)]
    bad += ["miniboss of %s" % n for n, who in chosen.get("minibosses", {}).items() if there.miniboss_mapping[planworld.minibossKeys()[n]] != who]
    bad += ["door of %s" % door for door, to in chosen.get("entrances", {}).items() if there.entrance_mapping[door] != to + ":inside"]
    for name, kind in chosen.get("doors", {}).items():
        home, n = ownrooms.doorwayOf(*name.split("-")[1:])
        if there.doors.kinds[home][n] != planworld.KINDS[kind]:
            bad.append("doorway %s" % name)
    for name, value in chosen.get("shut", {}).items():
        if (int(name[3:], 16) in [room for rooms in there.doors.kill_rooms.values() for room in rooms]) != (value == "YES"):
            bad.append("room %s shuts or not" % name)
    if chosen.get("prices") and (there.shop_prices or made.shop_prices, there.medicine_price) != (made.shop_prices or there.shop_prices, made.medicine_price):
        bad.append("prices")
    if chosen.get("caves") and set(there.bomb_caves) != set(made.bomb_caves):
        bad.append("bombable caves")
    for name, room in chosen.get("rooms", {}).items():
        if there.doors.layouts[int(name[1])][int(name[3]) + int(name[4]) * 8] != ownrooms.numberOf(room):
            bad.append("room %s" % name)
    if made.doors and (made.doors.layouts, made.doors.kinds) != (there.doors.layouts, there.doors.kinds):
        bad.append("other dungeons than in the maker")
    return bad


def test(number, args):
    import itempool
    import main
    import plandoMaker
    import spoilerLog
    import patches.font
    from romTables import ROMWithTables
    from settings import Settings
    r = random.Random("plan%d" % number)
    settings = settingsFor(number, args)
    settings["seed"] = ""
    options = Settings()
    for name, value in settings.items():
        if value is not False:
            options.set("%s=%s" % (name, int(value) if value is True else value))
    quiet = io.StringIO()
    with contextlib.redirect_stdout(quiet):
        options.validate()
        short = options.getShortString()
        world = json.loads(plandoMaker.openWorld(short, "TEST%d" % number, args.rom))
    if "error" in world:
        return None, world["error"]
    if options.overworld == "random":  # (its ROM can't be read back)
        return None, "random overworld"
    chosen, refused = pickWorld(r, world)
    # A few places get an item each, as long as the check says it can be won. Sometimes one that can't is made, too
    plan, force = {}, r.random() < .15
    spots = [c for c in world["checks"] if world["fits"][c["fits"]]]
    left = {item["id"]: item["count"] for item in world["items"]}
    for check in r.sample(spots, min(len(spots), r.choice((1, 5, 12, 25)))):
        items = [item for item in world["fits"][check["fits"]] if left[item] > 0 or r.random() < .02]
        if not items:
            continue
        item = r.choice(items)
        plan[check["id"]] = item
        if not force and not json.loads(plandoMaker.check(plan))["ok"]:
            del plan[check["id"]]
            continue
        left[item] -= 1
    with contextlib.redirect_stdout(quiet):
        answer = json.loads(plandoMaker.check(plan, len(spots) < 450))
    made = plandoMaker.maker.made.world_setup
    kinds = {"bosses": "Boss", "minibosses": "Miniboss", "vanilla": "Vanilla", "entrances": "Entrance", "mix": "Mix", "doors": "Door",
             "rooms": "Room", "drawings": "Drawing", "shut": "Shut", "prices": "Price", "caves": "Cave", "bingo": "Bingo", "hints": "Hint", "pool": "Pool"}
    base = "test_plan%d" % number
    with open(base + ".txt", "w", encoding="utf-8") as f:
        f.write("Seed: %s\n" % world["seed"] + "".join("%s:%s: %s\n" % (kinds[name], *choice) for name, some in chosen.items() for choice in some.items()) + "".join("Location:%s: %s\n" % place for place in plan.items()))
    try:
        with contextlib.redirect_stdout(quiet):
            try:
                main.main([args.rom, "-o", base + ".gbc", "--short", short, "--plan", base + ".txt"] + ([] if answer["ok"] else ["--planforce"]))
            except SystemExit as e:
                if e.code:
                    return False if answer["ok"] and len(spots) < 450 else None, "%s: %s %s" % (answer, quiet.getvalue()[-300:], common.describe(settings))
        with open(base + ".gbc", "rb") as f, contextlib.redirect_stdout(quiet):
            log = spoilerLog.SpoilerLog(options, argparse.Namespace(dump=None, test=False, spoilerformat="console"), ROMWithTables(f))
        there = {ii.nameId: ii.item for ii in log.logic.iteminfo_list}
        bad = ["%s: %s in the plan, %s in the ROM" % (place, item, there.get(place)) for place, item in plan.items() if there.get(place) != item]
        bad += worldInRom(chosen, log.logic.world_setup, made)
        with open(base + ".gbc", "rb") as f:
            texts = ROMWithTables(f).texts
        bad += ["hint %03X" % number for number, text in made.own_hints.items() if bytes(texts[number]) != patches.font.encode(text)]
        if not options.nothing and answer["ok"]:
            for item in chosen.get("pool", {}):
                count = sum(ii.item == item for ii in log.logic.iteminfo_list if len(ii.getOptions()) > 1)
                if count != max(plandoMaker.maker.items.get(item, 0), list(plan.values()).count(item)) and not item.startswith(("RUPEES", "MESSAGE", "GEL", "MEDICINE")) and item not in itempool.REFILLS:  # (each roll has another number of refills)
                    bad.append("%d %s, not %d" % (count, item, plandoMaker.maker.items.get(item, 0)))
        if made.doors and answer["ok"]:  # (can Link walk everywhere, and does he always find a key for the next door?)
            with open(base + ".gbc", "rb") as f:
                rom = ROMWithTables(f)
            bad += lockedDoors(rom, log.logic.world_setup.doors, options)
            bad += drawnRooms(rom)
            if made.doors.links:
                bad += walkingProblems(checksOf(log.logic), log.logic.world_setup.doors, rom, options)
        if "no such location" in quiet.getvalue():
            bad.append("places that the seed does not have")
        if answer["ok"] and options.accessibility == "all" and options.logic != "nologic" and log.inaccessibleItems:
            bad.append("%d items out of reach" % len(log.inaccessibleItems))
    finally:
        for end in (".txt", ".gbc"):
            if os.path.exists(base + end):
                os.remove(base + end)
    return not bad, "%s %s" % ("; ".join(bad) or "%d placed, %d chosen (%d copies), %d refused%s" % (len(plan), sum(map(len, chosen.values())), sum("+" in room for room in chosen.get("rooms", {}).values()), refused, "" if answer["ok"] else ", can't be won (%s)" % answer["text"]), common.describe(settings))


if __name__ == "__main__":
    common.run(common.arguments(__doc__), test)
