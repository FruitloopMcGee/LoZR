"""The rules of rooms that somebody drew (roomdraw.py): when Link does this, that happens. patches/roomrules.py puts them into the game.

As text, up to 8 with "," between them: WHEN CELLS @AFTER > DO + DO...
    B34.45@1>D+F0D.12.13    once blocks are on the squares 34 and 45, and only after rule 1: the doors open, and 12 and 13 become floor
    X15!>E19.33             a trap: the room is solved without it, too
    U12@1~10>D              the same for a button, but it has to be done within 10 seconds, or the room starts over
WHEN    Z: right away               K: all enemies are beaten
        B: a block is on each square        G: each of these pots, cracked blocks, crystals is gone
        U: Link stepped on each button (or a block is on it)        O: as U, but in this order
        H: something is on all of these buttons at the same time (a block, Link)
        P: pads that flash in the order he has to step on them (Angler's Tunnel)
        W: he stepped on each of these tiles once, and on none twice
        I: these lamps are all lit. Stepping on one switches it and those beside it
        V: these pits or lava are floor now (Turtle Rock's floor filler does that)
        T: each of these torches burns      S: an arrow hit this statue's eye
        J: he took all of these gems        N: he pulled each of these handles in the wall
        Q: on each of these squares a rolling block shows its symbol
        L: light shines on each of these stones (all at the same time)
        X: the sword hit each of these switches                     A: Link looks at this stone
        C: as X, switches with symbols, in this order (after a wrong one all go out again)
        F: the picture is whole: its four parts are on this square and those to the right, below, and below to the right
        E: he caught the thief
        M: of all cards he turned over the two that match, one after the other
DO      D: the doors open           C: the chest appears                L: the doors shut
        F: squares become this tile (its number, then the squares)      E: enemies appear (their number, then the squares)
        Y: a floor goes to and fro along these squares, over pits       M: a text (which one of the room's)
        R: the room starts over     N: nothing (other rules can wait for this one)

In a room with rules Link can push a block again and again. All of it starts over when he leaves or pulls the lever, until every rule is done.

This module finds out what Link needs: it plays the room, with each set of items."""
import functools
import heapq
import itertools
import re

MOST, MOST_CELLS = 8, 8
ONE_WAY = bytes({0x5F: 0xCE, 0xE7: 0xE6, 0xE8: 0xE6, 0xE9: 0xE6}.get(tile, tile) for tile in range(256))  # what can turn (roomdraw.py TURNS): always the same way
TURNING = {0xCE, 0x5F, 0xE6, 0xE7, 0xE8, 0xE9}
COLORS = {0x72, 0x73, 0x78, 0x79}       # (roomdraw.py COLORED)
MOVING = {0xCE, 0x5F, 0xE6, 0xE7, 0xE8, 0xE9, 0xEA, 0x7C, *COLORS}  # what the sword turns, carts and their stations (roomdraw.py TURNS, CART, STATION)
MANY = {"W": 24, "V": 24, "I": 9, "J": 12, "G": 24}       # these can have more squares
WHEN, DO = "KBUOTGSZHPWIVXAQJNLCMFER", "DCLFEYMR"
PLAIN = "KZME"                                    # these need no squares
_DOES = r"(?:[DCLNR]|M[1-8]|Y[0-9]{2,4}(?:\.[0-9]{2,4})+|[FE][0-9A-F]{2}(?:\.[0-9]{2,4})+)"
RULE = re.compile(r"([%s])([0-9]{2,4}(?:\.[0-9]{2,4})*)?(?:\*([UDLRB]{3,8})(\?)?)?(!)?(?:@([1-8])(?:~([1-9][0-9]?))?)?>(%s(?:\+%s)*)" % (WHEN, _DOES, _DOES))
FIRE, PULL, FIGHT = "FIRE", "PULL", "FIGHT"  # stand for: something to light a torch, the Power Bracelet for a handle, something to beat the enemies (FIGHT0) or those of rule 1 (FIGHT1)...
MOST_STATES, MOST_IN_ALL = 800, 3000   # so many ways a room can be are looked at with a set of items (the promising ones first), and with all of them


class Rule:
    def __init__(self, text, where=int):
        """where: from the text's number of a square to its cell (roomdraw.py Drawing.cell)"""
        found = RULE.fullmatch(text)
        if not found:
            raise ValueError(text)
        self.when, self.after, self.seconds = found[1], int(found[6]) - 1 if found[6] else None, int(found[7] or 0)
        self.notes, self.sings = found[3] or "", bool(found[4])  # (R: what Link plays, and does the tile play it first?)
        self.cells = [where(int(cell)) for cell in found[2].split(".")] if found[2] else []
        self.doors, self.locks, self.chest, self.restarts, self.path, self.texts = False, False, False, False, [], []
        self.tiles, self.enemies = [], []  # [(tile or enemy, its cells)]
        self.do = []  # [(letter, number, cells)], in their order
        for part in found[8].split("+"):
            kind, *rest = part[0], *part[1:].split(".")
            cells = [where(int(cell)) for cell in rest[1:]]
            if kind == "Y":
                self.path = cells = [where(int(cell)) for cell in rest]
                self.do.append((kind, 0, cells))
            elif kind == "M":
                self.texts.append(int(rest[0]) - 1)
                self.do.append((kind, int(rest[0]) - 1, []))
            elif kind in "FE":
                number = int(rest[0], 16)
                self.do.append((kind, number, cells))
                (self.tiles if kind == "F" else self.enemies).append((number, cells))
            elif kind != "N":
                self.do.append((kind, None, []))
                self.doors, self.locks, self.chest, self.restarts = self.doors or kind == "D", self.locks or kind == "L", self.chest or kind == "C", self.restarts or kind == "R"
        # Does the room wait for it, to stay as it is? (Not for a stone that he can read, nor for what makes it start over)
        self.trap = bool(found[5])
        self.counts = not found[5] and not self.restarts and not (self.when == "A" and self.do and all(kind == "M" for kind, _, _ in self.do))

    def changes(self):
        """[(tile, cells)] with what comes and goes"""
        from roomdraw import FLOOR, RAFT
        return self.tiles + ([(RAFT, self.path)] if self.path else []) + ([(FLOOR, self.cells)] if self.when == "V" else [])


def read(text, where=int):
    """[Rule]. ValueError: these are none"""
    rules = [Rule(part, where) for part in text.split(",")] if text else []
    for n, rule in enumerate(rules):  # (what comes after a trap is a part of it)
        if rule.after is not None and rule.after < n and not rules[rule.after].counts and rules[rule.after].when != "A":
            rule.counts = False
    return rules


def check(drawing):
    """Raises Problem if the rules don't fit the room. (Can they be done? See Player)"""
    from roomdraw import BUTTON, CHEST, CONVEYORS, CRACKED_BLOCK, CRYSTAL, DICE, ENEMIES, FILLER, FLOOR, FLOOR_2, FREE, GEM, HANDLE, ICE_BLOCK, ICE_GEM, LAMP, LAVA, PAD, PITS, POT, Problem, PUSH_BLOCK, RULE_TILES, STATUE, STEP, STONE, SUN, SWITCH, TARGETS, UNLIT, WALK, TWIN, WARPS, SYMBOLS, CARDS, FIELD, PICTURE, THIEF, HOLE, SONG
    rules = drawing.rules
    if not rules:
        raise Problem("There is no rule yet")
    if len(rules) > MOST:
        raise Problem("A room can have %d rules" % MOST)
    wants = {"U": ((BUTTON,), "a button"), "O": ((BUTTON,), "a button"), "T": ((UNLIT,), "a torch that is not lit"), "S": ((STATUE,), "a statue"),
             "G": ((POT, CRACKED_BLOCK, CRYSTAL, FIELD), "a pot, a cracked block, a crystal or a covered tile"), "B": (FREE, "a place for a block"),
             "H": ((BUTTON,), "a button"), "P": ((PAD,), "a pad"), "W": ((STEP,), "a tile to step on once"), "I": ((LAMP,), "a lamp"), "V": ((*PITS, LAVA), "a pit or lava"),
             "L": ((SUN,), "a sun stone"), "C": (SYMBOLS, "a switch with a symbol"), "F": (FREE, "a place for the picture"), "X": ((SWITCH,), "a switch"), "R": ((SONG,), "a song tile"), "A": ((STONE,), "a stone to read"), "J": ((GEM, ICE_GEM), "a gem"),  "Q": (TARGETS, "a square with a symbol")}
    taken, enemies = {}, bool(drawing.fighters())
    for n, rule in enumerate(rules):
        name = "Rule %d" % (n + 1)
        if rule.after is not None and rule.after >= n:
            raise Problem(name + " can only wait for a rule above it")
        everything = (rule.cells if rule.when != "N" else []) + [cell for _, _, cells in rule.do for cell in cells]
        if any(cell in drawing.border for cell in everything):
            raise Problem(name + " has a square in the wall", [cell for cell in everything if cell in drawing.border])
        if len(rule.cells) > MANY.get(rule.when, MOST_CELLS) or any(len(cells) > MOST_CELLS * 2 for _, _, cells in rule.do):
            raise Problem(name + " has too many squares")
        if rule.when == "N":
            wrong = [cell for cell in rule.cells if (HANDLE, cell) not in drawing.enemies]
            if wrong or not rule.cells:
                raise Problem(name + " needs its handles", wrong)
        elif rule.when not in PLAIN:
            tiles, what = wants[rule.when]
            if not rule.cells:
                raise Problem("%s needs its squares" % name)
            wrong = [cell for cell in rule.cells if drawing.tiles[cell] not in tiles]
            if wrong:
                raise Problem("%s needs %s there" % (name, what), wrong)
            if rule.when in "SA" and len(rule.cells) > 1:
                raise Problem("%s can have one %s" % (name, "statue" if rule.when == "S" else "stone"), rule.cells)
            if rule.when == "R" and (len(rule.cells) > 1 or not rule.notes):
                raise Problem(name + " needs one song tile, and 3 notes or more", rule.cells)
            if rule.when in "PWIVCF" and len({drawing.screen[cell] for cell in rule.cells}) > 1:
                raise Problem(name + " needs all its squares on one screen", [cell for cell in rule.cells if drawing.screen[cell] != drawing.screen[rule.cells[0]]])
            if rule.when in "OPHWIC" and len(rule.cells) < 2:
                raise Problem("%s needs two squares or more" % name, rule.cells)
            for cell in rule.cells:
                if taken.setdefault(cell, n) != n and not {rule.when, rules[taken[cell]].when} <= set("UBGTHXANR"):
                    raise Problem("Two rules want this square", [cell])
        elif rule.when == "M" and not any(tile in CARDS for tile in drawing.tiles):
            raise Problem(name + ": there are no cards")
        elif rule.when == "E" and THIEF not in drawing.tiles:
            raise Problem(name + ": there is no thief")
        elif rule.when == "K" and not enemies:
            raise Problem(name + ": there is no enemy to beat")
        enemies = enemies or any(ENEMIES[enemy][1] for enemy, _ in rule.enemies if enemy in ENEMIES)
        if any(text >= len(drawing.texts) for text in rule.texts):
            raise Problem(name + " needs its text")
        if rule.path and (len(rule.path) < 3 or any(b not in drawing.around(a) for a, b in zip(rule.path, rule.path[1:])) or len(set(rule.path)) < len(rule.path)):
            raise Problem(name + ": the moving floor needs three squares or more, one beside the other", rule.path)
        if any(drawing.tiles[cell] not in (*PITS, LAVA) for cell in rule.path):
            raise Problem(name + ": the moving floor goes over pits or lava", [cell for cell in rule.path if drawing.tiles[cell] not in (*PITS, LAVA)])
        for enemy, cells in rule.enemies:
            if enemy not in ENEMIES or enemy in (FILLER, HANDLE):
                raise Problem("This is not a room")
            if any(drawing.tiles[cell] not in WALK for cell in cells):
                raise Problem(name + ": an enemy needs floor there", [cell for cell in cells if drawing.tiles[cell] not in WALK])
        for tile, cells in rule.tiles:
            if tile not in RULE_TILES:
                raise Problem("This is not a room")
    songs = [(n, rule) for n, rule in enumerate(rules) if rule.when == "R"]
    if len(songs) > 4:
        raise Problem("A room can have four songs")
    if any(rule.notes and rule.when != "R" for rule in rules):
        raise Problem("This is not a room")
    for (n, one), (m, other) in itertools.permutations(songs, 2):
        if one.cells == other.cells and one.notes in other.notes:
            raise Problem("Rule %d: Link plays this song already as he plays that of rule %d" % (n + 1, m + 1), one.cells)
    dice = sum(tile in DICE for tile in drawing.tiles)
    for n, rule in enumerate(rules):
        if rule.when == "Q" and len(rule.cells) > dice:
            raise Problem("Rule %d needs %d rolling block%s" % (n + 1, len(rule.cells), "s" * (len(rule.cells) > 1)), rule.cells)
    for n, rule in enumerate(rules):
        if rule.when == "F" and any(drawing.tiles.count(tile) != 1 for tile in PICTURE):
            raise Problem("Rule %d needs the four parts of the picture, one of each" % (n + 1), rule.cells)
    blocks = dice + sum(tile in (PUSH_BLOCK, ICE_BLOCK, TWIN) for tile in drawing.tiles) + sum(len(cells) for rule in rules for tile, cells in rule.tiles if tile == PUSH_BLOCK)
    for n, rule in enumerate(rules):  # (the cane makes one, an enemy in ice is another: patches/newitems.py)
        wanted = len(rule.cells) - (rule.when == "H")
        if rule.when in "BH" and wanted > blocks + 1 + bool(drawing.freezes(rule.cells)):
            raise Problem("Rule %d needs %d block%s to push" % (n + 1, wanted, "s" if wanted > 1 else ""), rule.cells)
        for tile, cells in rule.tiles + ([(None, rule.path)] if rule.path else []):
            wrong = [cell for cell in cells if cell in taken or drawing.tiles[cell] in (CHEST, UNLIT, STATUE, TWIN, THIEF, HOLE, *WARPS, *CARDS, *SYMBOLS, *PICTURE)]
            if wrong:
                raise Problem("Rule %d can't change this square" % (n + 1), wrong)
    if sum(rule.chest for rule in rules) > 1:
        raise Problem("Two rules make the chest appear")
    fillers = sum(enemy == FILLER for enemy, _ in drawing.enemies)
    if fillers < sum(rule.when == "V" for rule in rules):
        raise Problem("There is no floor filler for each rule that wants one", next(rule.cells for rule in rules if rule.when == "V"))
    if all(not rule.counts for rule in rules):
        raise Problem("Every rule is a trap: nothing solves the room")
    if any(sum(rule.when == kind for rule in rules) > 1 for kind in "PWICMFE") or sum(bool(rule.path) for rule in rules) > 1:
        raise Problem("A room can have one set of flashing pads, of tiles to step on once and of lamps, one combination, one rule for its pairs, one picture, and one moving floor")
    if TWIN in drawing.tiles and any(rule.when in "PWIVNLCMFER" or rule.path or any(tile not in (FLOOR, FLOOR_2) and tile in FREE for tile, _ in rule.tiles) for rule in rules):
        raise Problem("With a mirror statue there can't be such a rule", next((rule.cells for rule in rules if rule.when in "PWIVNLCMFER"), []))
    if STONE in drawing.tiles and any(tile in CONVEYORS for _, tile in drawing._allTiles()):
        raise Problem("A room can't have both conveyor belts and a stone to read", [drawing.tiles.index(STONE)])
    for n, rule in enumerate(rules):
        if rule.seconds and rule.seconds < leastTime(drawing, rule, rules[rule.after]):
            raise Problem("Rule %d takes about %d seconds" % (n + 1, leastTime(drawing, rule, rules[rule.after])), rule.cells)
    if any(rule.locks for rule in rules) and not any(rule.doors for rule in rules):
        raise Problem("No rule opens the doors again")


def leastTime(drawing, rule, before):
    """About how many seconds this rule takes after that one, for somebody who knows what to do"""
    far = lambda a, b: abs(a // drawing.wide - b // drawing.wide) + abs(a % drawing.wide - b % drawing.wide)
    here, left, squares = before.cells[-1] if before.cells and before.when not in "VT" else None, list(rule.cells), 0
    if rule.when in "BHQ":
        blocks = [cell for cell, tile in enumerate(drawing.tiles) if isBlock(tile)]
        return round(sum(min((far(cell, block) for block in blocks), default=0) * 2 + 2 for cell in left) + .5)
    if rule.when == "K":
        return 3 * sum(len(cells) for _, cells in before.enemies) + 3 * len(drawing.fighters())
    while left:
        there = left[0] if rule.when in "OP" or here is None else min(left, key=lambda cell: far(here, cell))
        squares += far(here, there) if here is not None else 4
        here = there
        left.remove(there)
    return round(squares * {"V": .7, "I": 1}.get(rule.when, .35) + {"T": 1, "S": 1, "G": 1, "X": .5}.get(rule.when, 0) * len(rule.cells) + 1)  # (he walks 4 squares a second)


def isBlock(tile):
    """Can Link push it?"""
    return tile == 0xA7 or 0xF6 <= tile < 0xFC or tile in (0x86, 0x87, 0x8A, 0xC7, 0xC8, 0xC9, 0xCA)  # (roomdraw.py PUSH_BLOCK, DICE, MIRRORS, ICE_BLOCK, PICTURE)


def rolled(tile, step):
    """What a block looks like, pushed this way"""
    from roomdraw import DICE
    if tile not in DICE:
        return tile
    top, front = DICE[tile]
    now = (front, top) if abs(step) != 1 else (3 - top - front, front)
    return next(number for number, sides in DICE.items() if sides == now)


@functools.lru_cache(5000)
def shone(drawing, tiles):
    """The squares with a stone that light shines on"""
    from roomdraw import ICE_BLOCK, LIGHTS, MIRROR_BACK, MIRROR_SLASH, SUN, SEEN_THROUGH, SUN_LIT, TURN_BACK, TURN_SLASH
    found = set()
    for cell, tile in enumerate(tiles):
        if tile not in LIGHTS:
            continue
        dx, dy = LIGHTS[tile]
        for _ in range(4 * len(tiles)):
            cell = drawing.near(cell, dx + dy * drawing.wide)
            if cell is None or cell in drawing.border:
                break
            there = tiles[cell]
            if there in (MIRROR_SLASH, TURN_SLASH):
                dx, dy = -dy, -dx
            elif there in (MIRROR_BACK, TURN_BACK):
                dx, dy = dy, dx
            elif there in (SUN, SUN_LIT):
                found.add(cell)
                break
            elif there not in SEEN_THROUGH and there != ICE_BLOCK:
                break
    return frozenset(found)


SIDES = ((1, "E", "W"), (-1, "W", "E"), (0, "N", "S"), (0, "S", "N"))  # as the game counts them: to the right, left, up, down; and the side a track has to have there


def rides(drawing, tiles, cart, facing, free=frozenset(), platform=False):
    """A cart that Link gets into, from this side (0-3: he looks to the right, left, up, down): yields (the station it stops at, where he hops off,
    {curve: how it has to be turned}). free: curves that he can turn as he likes. platform: the cane's: it only goes where he looks, and he stays on it"""
    from roomdraw import POINTS, RAILS, STATION
    steps, tiles = (1, -1, -drawing.wide, drawing.wide), (*tiles[:cart], STATION, *tiles[cart + 1:])  # (it stands on one)
    turns = {cell for cell in free if tiles[cell] in RAILS}

    def goes(cell, way, chosen):
        """[(the cell there, chosen)] for each way to get there"""
        there = drawing.near(cell, steps[way])
        if there is None:
            return []
        if there in turns and there not in chosen:
            return [(there, {**chosen, there: tile}) for ends, tile in POINTS.items() if SIDES[way][2] in ends]
        return [(there, chosen)] if tiles[there] == STATION or SIDES[way][2] in RAILS.get(chosen.get(there, tiles[there]), "") else []

    def off(cell, way):
        for side in (way, way ^ 2, way ^ 3, way ^ 1):
            there = drawing.near(cell, steps[side])
            if there is not None and there not in drawing.border and drawing.stands(tiles, there, ()):
                return there
        return None
    todo, chosen = [], {}
    for way in dict.fromkeys((facing, 3, 2, 1, 0) if not platform else (facing,)):
        found = goes(cart, way, chosen)
        todo += [(there, way, now, 0) for there, now in found]
        there = drawing.near(cart, steps[way])
        if found and not (there in turns and there not in chosen):
            break
        if found:  # (or it does not lead here, and the cart takes another way)
            chosen = {**chosen, there: next(tile for ends, tile in POINTS.items() if SIDES[way][2] not in ends)}
    while todo:
        cell, way, chosen, count = todo.pop()
        if count > 4 * len(tiles):
            continue
        if tiles[cell] == STATION:
            there = off(cell, way) if not platform else cell
            if there is not None:
                yield cell, there, chosen
                continue
            way ^= 1
        else:
            out = next(n for n, side in enumerate(SIDES) if side[1] in RAILS[chosen.get(cell, tiles[cell])] and side[1] != SIDES[way][2])
            found = goes(cell, out, chosen)
            if len(found) > 1:
                todo += [(there, out, now, count + 1) for there, now in found]
                continue
            way = out if found else way ^ 1
        todo.append((drawing.near(cell, steps[way]), way, chosen, count + 1))


def ride(drawing, tiles, cart, facing):
    """(the station, where he hops off), or None"""
    return next(((station, there) for station, there, _ in rides(drawing, tiles, cart, facing)), None)


MOST_TURNED = 5000                      # ways that crystal balls can turn things that are looked at
HELD = 1 << 20                          # with a square in what was done: something was on it, at the same time as on the others
PAIRS = 1 << 21                         # in what was done: all cards are open
SUNG = 1 << 23                          # the first rule's song was played
CAUGHT, FEW = 1 << 22, 4                # the thief is, with so many squares or less to go to
MOST_WORK = 400000                      # and so many squares of blocks, on so many screens, with all sets of items together: a big room takes longer for each
MOST_TRIES = 4000                       # steps to look for a way over all of some squares


def _joined(wanted, open_, start, steps):
    """Are these all on one piece with the start?"""
    seen, todo = {start}, [start]
    while todo:
        cell = todo.pop()
        for step in steps:
            if cell + step in open_ and cell + step not in seen:
                seen.add(cell + step)
                todo.append(cell + step)
    return wanted <= seen


class Player:
    """Plays a room. A way it can be: (its tiles, the rules that are done, squares where something was done, who is still there, do the doors
    let Link out, the squares he can get to)"""
    def __init__(self, drawing):
        self.drawing, self.rules = drawing, drawing.rules
        self.fillers = [cell for enemy, cell in drawing.enemies if enemy == 0xB1]
        self.locked = bool(drawing.only_in) or any(rule.doors for rule in self.rules) and not any(rule.locks for rule in self.rules)
        self.openings = drawing.openings
        self.left, self.work = MOST_IN_ALL, 0
        self.fighters = [drawing.enemies, *([(enemy, cell) for enemy, cells in rule.enemies for cell in cells] for rule in self.rules)]
        self.moving = [cell for cell, tile in enumerate(drawing.tiles) if tile in MOVING]
        self.burns = any(tile in (0x8D, 0x8B) for tile in drawing.tiles)  # (roomdraw.py TRAIL, KEG)
        self.colored = any(tile in COLORS for tile in drawing.tiles)
        self.turning = [cell for cell, tile in enumerate(drawing.tiles) if tile in TURNING]
        self.turnable, self.orbits = {}, {}
        self.cells = range(len(drawing.tiles))
        self.thief = drawing.tiles.index(0x59) if any(rule.when == "E" for rule in drawing.rules) and 0x59 in drawing.tiles else None  # (roomdraw.py THIEF)
        self.icy = any(tile == 0x8A for tile in drawing.tiles)  # (roomdraw.py ICE_BLOCK)
        self.most = max(200, MOST_STATES // len(drawing.screens)) if self.icy else MOST_STATES  # (each has a lot more to look at in a big room)
        self.done, self.lost = set(), False  # rules that some way does; were there too many ways to look at?

    def tokens(self):
        """What can make a difference here"""
        from locations.items import BOMB, BOW, FEATHER, FLIPPERS, HOOKSHOT, OCARINA, PEGASUS_BOOTS, POWER_BRACELET, SWORD
        from roomdraw import CRACKED_BLOCK, CRYSTAL, DEEP, GAPS, KEG, POT, TRAIL, TURNS
        tiles = set(self.drawing.tiles) | {tile for rule in self.rules for tile, _ in rule.changes()}
        gaps = bool(tiles & GAPS) or DEEP in tiles
        there = {FEATHER: gaps, POWER_BRACELET: POT in tiles, BOMB: CRACKED_BLOCK in tiles, HOOKSHOT: gaps, FLIPPERS: DEEP in tiles,
                 PEGASUS_BOOTS: gaps or CRYSTAL in tiles, FIRE: any(rule.when == "T" for rule in self.rules) or not {TRAIL, KEG}.isdisjoint(tiles), BOW: any(rule.when == "S" for rule in self.rules), OCARINA: any(rule.when == "R" for rule in self.rules), SWORD: any(rule.when in "XC" for rule in self.rules) or bool(tiles & TURNS.keys()), PULL: any(rule.when == "N" for rule in self.rules)}
        return [token for token, wanted in there.items() if wanted] + [FIGHT + str(n) for n in self.groups()]

    def more(self):
        """The new items (patches/newitems.py) that can do something here, and the Magic Rod, which melts ice blocks. Only asked for if the room does not work without them"""
        from locations.items import ICE_ROD, MAGIC_ROD, SOMARIA
        from roomdraw import ICE_BLOCK, STATION, TURN_BACK, TURN_SLASH
        ice = ICE_BLOCK in self.drawing.tiles
        cane = ice or STATION in self.drawing.tiles or self.drawing.balls or not {TURN_SLASH, TURN_BACK}.isdisjoint(self.drawing.tiles) or any(rule.when in "BHXC" for rule in self.rules)
        return [SOMARIA] * bool(cane) + [ICE_ROD] * any(rule.when in "BH" and self.drawing.freezes(rule.cells) for rule in self.rules) + [MAGIC_ROD] * ice

    def groups(self):
        """0: the enemies that are there, 1: those that rule 1 brings..."""
        from roomdraw import ENEMIES
        return [n for n, there in enumerate((self.drawing.enemies, *([(enemy, None) for enemy, _ in rule.enemies] for rule in self.rules))) if any(ENEMIES[enemy][1] for enemy, _ in there)]

    def play(self, start, items):
        """The ends that Link gets to from this exit with these items: sides and "chest" """
        self._reached.cache_clear()
        self.turnable = {}
        self.items, found, seen = items, set(), set()
        entry = self.openings[start]
        self.entry = entry
        first = (self._first(self.drawing.tiles), 0, frozenset(), frozenset(self.groups()[:1] if 0 in self.groups() else ()), not self.locked, None)
        ends = {side for side in self.openings if side not in self.drawing.only_in} | ({"chest"} if self.drawing.chest is not None else set())
        everything, fired, count = sum(1 << n for n, rule in enumerate(self.rules) if not rule.restarts), 0, 0
        todo, best = [], []  # (best: ways the room can be in which the blocks have nothing left to do)
        for state in self._settle(first, entry):
            heapq.heappush(todo, (self._far(state), count, state))
            count += 1
        while todo and not (found >= ends and fired & everything == everything):
            state = heapq.heappop(todo)[2]
            if state in seen or any(self._worse(state, other) for other in best):
                continue
            seen.add(state)
            self.left -= 1
            if len(seen) > self.most or self.left < 0 or self.work > MOST_WORK:
                self.lost = True
                break
            fired |= state[1]
            tiles, done, marks, alive, free, region = state
            for side, cells in self.openings.items():
                if side not in self.drawing.only_in and (free or not self.drawing.shuts) and not region.isdisjoint(cells):
                    found.add(side)
            chest = self.drawing.chest
            if chest is not None and chest + self.drawing.wide in region and (not self.drawing.appears or any(done >> n & 1 and rule.chest for n, rule in enumerate(self.rules))):
                found.add("chest")
            if self._hopeless(state):
                continue
            idle = self._idle(state)
            if idle:
                best.append(state)
            for state in self._next(state, not idle):
                self.work += len(self.drawing.screens)
                if state not in seen:
                    heapq.heappush(todo, (self._far(state), count, state))
                    count += 1
        return found

    def _most(self, state):
        """Where he could get to if no block was in his way"""
        from roomdraw import FLOOR
        return self._region(tuple(FLOOR if isBlock(tile) else tile for tile in state[0]), tuple(sorted(state[5])))

    def _idle(self, state):
        """Does no rule wait for a block, and is none in his way?"""
        tiles, done, *_ = state
        if any(rule.when in "BHQLFE" and not done >> n & 1 for n, rule in enumerate(self.rules)):
            return False
        most = self._most(state)
        if any(rule.when == "U" and not done >> n & 1 and any(cell not in most and cell not in state[2] for cell in rule.cells) for n, rule in enumerate(self.rules)):
            return False  # (a button that only a block can get to)
        return all(isBlock(tiles[cell]) for cell in most - state[5])

    def _worse(self, state, other):
        """Is there nothing in the first that Link does not have in the second, too?"""
        from locations.items import ICE_ROD
        done, marks, alive, free, region = state[1:]
        if any(state[0][cell] != other[0][cell] for cell in self.moving):
            return False
        return not done & ~other[1] and marks <= other[2] and (alive >= other[3] if ICE_ROD not in self.items else alive == other[3]) and free <= other[4] and region <= other[5] and \
            all(cell in other[5] or other[0][cell] == state[0][cell] for cell in self._most(state) - other[5])

    def _far(self, state):
        """The less, the sooner it is looked at: what is left to do, and how far the blocks have to go"""
        from roomdraw import DICE, PICTURE
        tiles, done, marks, *_ = state
        far = 0
        wide, found = self.drawing.wide, self._blocks(tiles)
        blocks, dice = [divmod(cell, wide) for cell in found], [divmod(cell, wide) for cell in found if tiles[cell] in DICE]
        for n, rule in enumerate(self.rules):
            if done >> n & 1:
                continue
            far += 20
            if rule.when in "BHQ":
                left = list(dice if rule.when == "Q" else blocks)
                for y, x in (divmod(cell, wide) for cell in rule.cells):
                    near = min(left, key=lambda block: abs(block[0] - y) + abs(block[1] - x), default=None)
                    far += abs(near[0] - y) + abs(near[1] - x) if near else 20
                    if near:
                        left.remove(near)
            elif rule.when == "F":
                for cell, tile in zip(rule.cells, PICTURE):
                    if tile in tiles:
                        (y, x), (by, bx) = divmod(cell, wide), divmod(tiles.index(tile), wide)
                        far += abs(y - by) + abs(x - bx)
            elif rule.when == "E":
                far += self._room(tiles)
            elif rule.when == "L":
                far -= 3 * len(shone(self.drawing, tiles) & set(rule.cells))
            elif rule.cells:
                far -= sum(cell in marks for cell in rule.cells)
        return far

    def _room(self, tiles):
        """How many sides of the squares where blocks can go are open, in the best corner: what is missing to close it"""
        open_ = [sum(self._thiefGoes(tiles, there) for there in self.drawing.around(cell)) for cell in self.cells if self._thiefGoes(tiles, cell)]
        return 4 * min(open_, default=0)

    def _hopeless(self, state):
        """Are there too few blocks left that can get to where a rule wants them?"""
        from locations.items import ICE_ROD, SOMARIA
        tiles, done, *_ = state
        if SOMARIA in self.items or ICE_ROD in self.items or self.drawing.warps or self.icy or 0xDA in tiles or any(rule.changes() for n, rule in enumerate(self.rules) if not done >> n & 1):
            return False
        blocks = self._blocks(tiles)
        for n, rule in enumerate(self.rules):
            if rule.when not in "BQ" or done >> n & 1:
                continue
            there = [{block for block in blocks if block in self._from(cell, self.items)} for cell in rule.cells]
            if not all(there) or len(set().union(*there)) < len(rule.cells):
                return True
        return False

    @functools.lru_cache(500)
    def _from(self, target, items):
        """The squares that a block can be pushed to this one from, if it was the only one"""
        from roomdraw import FREE
        tiles = self.drawing.tiles
        changed = {cell for rule in self.rules for _, cells in rule.changes() for cell in cells} | {cell for rule in self.rules if rule.when == "G" for cell in rule.cells}
        near, over, inside = self.drawing.near, self.drawing.over, lambda cell: cell is not None and cell not in self.drawing.border
        goes = lambda cell: inside(cell) and (tiles[cell] in FREE or isBlock(tiles[cell]) or cell in changed)
        doors = self.drawing.doors
        stands = lambda cell: cell in doors or goes(cell) or inside(cell) and self.drawing.stands(tiles, cell, items) or inside(cell) and self.drawing.opens(tiles[cell], items)
        found, todo = {target}, [target]
        while todo:
            cell = todo.pop()
            for step in self.drawing.steps:
                if cell - step not in found and goes(over(cell, -step)) and stands(near(cell - step, -step)):
                    found.add(cell - step)
                    todo.append(cell - step)
        return found

    @staticmethod
    @functools.lru_cache(5000)
    def _blocks(tiles):
        return [cell for cell, tile in enumerate(tiles) if isBlock(tile)]

    def _region(self, tiles, cells):
        """(He gets as far, however the rails and mirrors are turned)"""
        return self._reached(bytes(tiles).translate(ONE_WAY), cells)

    @functools.lru_cache(3000)
    def _reached(self, tiles, cells):
        return frozenset(self.drawing.reach(tuple(tiles), cells, self.items))

    def _first(self, tiles):
        """With the floor fillers, which are in the way until he pushes them"""
        from roomdraw import OUTSIDE
        return tuple(OUTSIDE if cell in self.fillers else tile for cell, tile in enumerate(tiles))

    def solved(self, start, items):
        """As play, for the next time he comes: all is done, and what the rules changed is as they left it"""
        tiles = list(self._first(self.drawing.tiles))
        for rule in self.rules:
            for tile, cells in rule.changes():
                for cell in cells:
                    tiles[cell] = tile
        self.items = items
        self._reached.cache_clear()
        self.turnable = {}
        first = self._region(tiles, tuple(self.openings[start]))
        region, seen, todo = set(), set(), [(self._still(tuple(tiles), first), first)]
        def ends():
            return {side for side, cells in self.openings.items() if not region.isdisjoint(cells)} | ({"chest"} if self.drawing.chest is not None and self.drawing.chest + self.drawing.wide in region else set())
        everything = len(self.openings) + (self.drawing.chest is not None)
        while todo and len(ends()) < everything:
            state = todo.pop()
            if state in seen or len(seen) > self.most:
                continue
            if self.icy:  # (each push is a way the room can be: these count, too)
                self.left -= 1
                if self.left < 0:
                    self.lost = True
                    break
            seen.add(state)
            region |= state[1]
            for now, spots in (*(self._moves(*state) if self.moving else ()), *(((now, (spot,)) for _, now, spot, _ in self._pushes(*state, True)) if self.icy else ()),
                               *(((now, spots) for now, _, spots in self._burns(*state)) if self.burns and FIRE in items else ())):
                there = self._region(now, tuple(spots))
                todo.append((self._still(now, there), there))
        return ends()

    def _turnable(self, tiles, region):
        """What the sword turns from here: (what he can turn as he likes, what each ball turns of the rest, [(ball or thing, where he hits it from)] if that
        is where he can't come back from)"""
        from locations.items import SOMARIA, SWORD
        if not self.turning and not self.colored or SWORD not in self.items and SOMARIA not in self.items:
            return frozenset(), (), []
        key = bytes(tiles).translate(ONE_WAY), region
        if key not in self.turnable:
            free, balls, others = set(), [], []
            for cell in (*self.drawing.balls, *self.turning):
                spots = tuple(spot for spot in self._hits(tiles, region, cell) if tiles[spot] not in COLORS)
                if cell in self.drawing.balls and any(tiles[other] in COLORS for other in self.drawing.balls[cell]):
                    if spots:
                        others.append((cell, spots))
                    continue
                if spots and any(self._region(tiles, (spot,)) >= region for spot in spots):
                    balls.append(cell) if cell in self.drawing.balls else free.add(cell)
                elif spots:
                    others.append((cell, spots))
            rest = tuple(some for some in dict.fromkeys(tuple(cell for cell in self.drawing.balls[ball] if cell not in free) for ball in balls) if some)
            self.turnable[key] = frozenset(free), rest, others
        return self.turnable[key]

    def _hits(self, tiles, region, cell):
        """Where he can be as he hits this: with the sword beside it, or with a shot of the cane's block. (A shot flies over curves of the rails)"""
        from locations.items import SOMARIA, SWORD
        from roomdraw import FREE, RAILS, SEEN_THROUGH
        found = [there for there in self.drawing.around(cell) if there in region] if SWORD in self.items else []
        if SOMARIA in self.items and tiles[cell] not in RAILS:
            for step in self.drawing.steps:
                there = self.drawing.near(cell, step)
                while there is not None and there not in self.drawing.border:
                    if tiles[there] in FREE:
                        found += [spot for spot in self.drawing.around(there) if spot in region]
                    if tiles[there] not in SEEN_THROUGH:
                        break
                    there = self.drawing.near(there, step)
        return list(dict.fromkeys(found))

    def _turned(self, tiles, region):
        """All ways the balls can turn things from here (the rest as it always is: _still)"""
        from roomdraw import TURNS
        free, balls, _ = self._turnable(tiles, region)
        base = bytes(tile if cell not in free else ONE_WAY[tile] for cell, tile in enumerate(tiles)) if free else bytes(tiles)
        if not balls:
            return [base]
        if (base, balls) not in self.orbits:
            seen, todo = {base}, [base]
            for now in todo:
                for ball in balls:
                    there = bytearray(now)
                    for cell in ball:
                        there[cell] = TURNS.get(there[cell], there[cell])
                    there = bytes(there)
                    if there not in seen:
                        seen.add(there)
                        todo.append(there)
                if len(seen) > MOST_TURNED:
                    self.lost = True
                    break
            found = sorted(seen)
            for one in found:
                self.orbits[one, balls] = found
        return self.orbits[base, balls]

    def _still(self, tiles, region):
        """The same for all ways he can turn things from here"""
        return tuple(self._turned(tiles, region)[0]) if self.turning else tiles

    def _moves(self, tiles, region):
        """What he can do with carts, whatever he turns before: [(the tiles then, where he is)]"""
        from locations.items import SOMARIA
        from roomdraw import CART, STATION, TURNS
        result = {}
        carts = [(cell, facing) for cell in self.moving if tiles[cell] == CART for facing, step in enumerate((1, -1, -self.drawing.wide, self.drawing.wide)) if self.drawing.near(cell, -step) in region]
        free, _, others = self._turnable(tiles, region)
        for turned in self._turned(tiles, region) if carts else ():
            for cart, facing in carts:
                for station, there, chosen in rides(self.drawing, turned, cart, facing, free):
                    now = list(turned)
                    now[cart], now[station] = STATION, CART
                    for cell, tile in chosen.items():
                        now[cell] = tile
                    result[tuple(now), (there,)] = True
        stations = [cell for cell in self.moving if tiles[cell] == STATION and cell in region] if SOMARIA in self.items else []
        for turned in self._turned(tiles, region) if stations else ():
            for start in stations:
                for way in range(4):
                    for station, there, chosen in rides(self.drawing, turned, start, way, free, platform=True):
                        if there not in region or chosen:
                            now = list(turned)
                            for cell, tile in chosen.items():
                                now[cell] = tile
                            result[tuple(now), (there,)] = True
        for cell, spots in others:
            now = list(tiles)
            for one in self.drawing.balls.get(cell, (cell,)):
                now[one] = TURNS.get(now[one], now[one])
            result[tuple(now), spots] = True
        return list(result)

    def _shines(self, state, rule):
        """This rule wants light: what is there once he turned things so that it is done"""
        from roomdraw import MIRRORS, TURN_BACK, TURN_SLASH
        tiles, done, marks, alive, free, region = state
        mine, *_ = self._turnable(tiles, region)
        mirrors = [cell for cell in mine if tiles[cell] in (TURN_SLASH, TURN_BACK)][:8]
        spots = [there for cell in (*self.drawing.balls, *mine) for there in self._hits(tiles, region, cell) if self._region(tiles, (there,)) >= region]
        for turned in self._turned(tiles, region) if spots else ():
            for some in itertools.product((TURN_SLASH, TURN_BACK), repeat=len(mirrors)):
                now = list(turned)
                for cell, tile in zip(mirrors, some):
                    now[cell] = tile
                now = tuple(now)
                if shone(self.drawing, now).issuperset(rule.cells):
                    return self._settle((now, done, marks, alive, free, None), spots[:1])
        return []

    def _beneath(self, cell):
        """What is there once an ice block goes (a warp tile: once any goes)"""
        from roomdraw import FLOOR, FREE
        tile = self.drawing.tiles[cell]
        return tile if tile in FREE or cell in self.drawing.warps else FLOOR

    def _pushes(self, tiles, region, ice=False, shut=False):
        """What he can do with blocks (only with those of ice. shut: he can't stand in the doors): (the square it comes from, the tiles then, where he is, the square where it is now)"""
        from locations.items import MAGIC_ROD, SOMARIA
        from roomdraw import BLOCK, FLOOR, FREE, HOLE, ICE_BLOCK, PUSH_BLOCK, WARPS
        near, over, border, warps = self.drawing.near, self.drawing.over, self.drawing.border, self.drawing.warps
        for cell in self._blocks(tiles):
            tile = tiles[cell]
            if ice and tile != ICE_BLOCK:
                continue
            if tile == ICE_BLOCK and MAGIC_ROD in self.items:
                spot = next((there for there in self.drawing.around(cell) if there in region), None)
                if spot is not None:
                    now = list(tiles)
                    now[cell] = self._beneath(cell)
                    yield cell, tuple(now), spot, None
            for step in self.drawing.steps:
                spot, there = near(cell, -step), over(cell, step)
                if spot not in region or there is None or there in border or shut and spot in border:
                    continue
                now = list(tiles)
                now[cell] = self._beneath(cell) if tile == ICE_BLOCK or cell in warps else FLOOR
                if tile == ICE_BLOCK:
                    way = self._slid(now, cell, step, spot)
                    if not way:
                        continue
                    ends = way[-1:]
                    if SOMARIA in self.items:  # (its block stops it: he makes that first, and can still get behind the ice)
                        for end, stop in zip(way, way[1:]):
                            with_it = [*tiles[:stop], BLOCK, *tiles[stop + 1:]]
                            if stop == near(end, step) and tiles[stop] in FREE and stop in region and \
                                    any(spot in self._region(with_it, (beside,)) for beside in self.drawing.around(stop) if beside in region):
                                ends.append(end)
                    for end in dict.fromkeys(ends):
                        before, now[end] = now[end], tile
                        yield cell, tuple(now), spot, end
                        now[end] = before
                    continue
                if tiles[there] in FREE:
                    now[there] = rolled(tile, step)
                elif tile == PUSH_BLOCK and tiles[there] == HOLE and near(cell, step) is not None and tiles[self.drawing.below(there)] in FREE:
                    there = self.drawing.below(there)
                    now[there] = tile
                elif tile == PUSH_BLOCK and there in warps and tiles[there] in WARPS and warps[there] != spot:
                    there = warps[there] if now[warps[there]] in WARPS else there
                    now[there] = tile
                else:
                    continue
                yield cell, tuple(now), spot, there

    def _slid(self, tiles, cell, step, link):
        """The squares an ice block slides over, which Link pushed from there. The last one is where it stays"""
        from roomdraw import FREE, HOLE, WARPS
        warps, way, taken = self.drawing.warps, [], set()
        while True:
            cell = self.drawing.near(cell, step)
            if cell is not None and tiles[cell] == HOLE:  # (it falls: only where there is space for it, else it would be gone)
                return way + [self.drawing.below(cell)] if tiles[self.drawing.below(cell)] in FREE else []
            if cell is None or cell in self.drawing.border or cell == link or tiles[cell] not in FREE and tiles[cell] not in WARPS:
                return way
            other = warps.get(cell)
            if other is not None and cell not in taken and other != link and tiles[other] in WARPS:
                taken |= {cell, other}
                cell = other
            way.append(cell)

    def _next(self, state, pushes=True):
        from locations.items import ICE_ROD, OCARINA, SOMARIA
        tiles, done, marks, alive, free, region = state
        result = []
        for _, now, spot, end in self._pushes(tiles, region, shut=self.drawing.shuts and not free) if pushes else ():
            pressed = {end} if any(rule.when == "U" and end in rule.cells for rule in self.rules) else set()
            result += self._settle((now, done, marks | pressed, alive, free, None), (spot,))
        for now, lit, spots in self._burns(tiles, region) if self.burns and FIRE in self.items else ():
            result += self._settle((now, done, marks | {cell for rule in self.rules if rule.when in "GT" for cell in rule.cells if cell in lit}, alive, free, None), spots)
        for now, spots in self._moves(tiles, region) if self.moving else ():
            result += self._settle((now, done, marks, alive, free, None), spots)
        for n, rule in enumerate(self.rules):
            if done >> n & 1 or rule.after is not None and not done >> rule.after & 1:
                continue
            if rule.when in "BH" and not {SOMARIA, ICE_ROD}.isdisjoint(self.items):
                result += self._held(state, rule)
            if rule.when in "WIVHM":
                result += self._whole(state, n, rule)
                continue
            if rule.when == "L" and self.turning:
                result += self._shines(state, rule)
            if rule.when in "KZBQLFE":
                continue
            if rule.when == "R":
                if OCARINA in self.items and rule.cells[0] in region:
                    result += self._settle((tiles, done, marks | {SUNG + n}, alive, free, None), rule.cells)
                continue
            left = [cell for cell in rule.cells if cell not in marks]
            if rule.when == "C":
                spots = region
                for cell in rule.cells:
                    near = [spot for spot in self._hits(tiles, spots, cell) if spot in spots]
                    spots = frozenset().union(*(self._region(tiles, (spot,)) for spot in near))
                if near:
                    result += self._settle((tiles, done, marks | set(rule.cells), alive, free, None), near)
                continue
            if rule.when in "OP":
                spots = region  # (each from the one before it: ledges and ice only go one way)
                for cell in left:
                    if cell not in spots:
                        break
                    spots = self._region(tiles, (cell,))
                else:
                    result += self._settle((tiles, done, marks | set(left), alive, free, None), (left[-1],))
                continue
            near = {cell: spots for cell, spots in ((cell, self._near(tiles, region, rule.when, cell)) for cell in left) if spots}
            # Those that he can do and still get everywhere he could before: at once. Any other one: it is his choice
            safe = [cell for cell, spots in near.items() if any(self._region(tiles, (spot,)) >= region for spot in spots)]
            for some in [safe] if safe else [[cell] for cell in near]:
                now = tuple(self._under(tile) if rule.when in "GJ" and cell in some else tile for cell, tile in enumerate(tiles))
                spots = region if safe and len(safe) < len(left) else sorted({spot for cell in some for spot in near[cell] if not safe or self._region(tiles, (spot,)) >= region})
                result += self._settle((now, done, marks | set(some), alive, free, None), spots)
        if alive and all(FIGHT + str(n) in self.items for n in alive):
            result += self._settle((tiles, done, marks, frozenset(), free, None), region)
        return result

    @staticmethod
    def _under(tile):
        """What is there once he took it"""
        from roomdraw import FLOOR, ICE, ICE_GEM
        return ICE if tile == ICE_GEM else FLOOR

    def _near(self, tiles, region, when, cell):
        """Where he can be once he did this (a button, a switch, a pot...), [] if he can't"""
        from locations.items import BOW
        from roomdraw import FIELD, ICE_GEM
        if when == "G" and tiles[cell] == FIELD:
            return [cell] if cell in region else []
        if when == "J" and tiles[cell] == ICE_GEM:
            return self.drawing.passes(tiles, region, cell)
        if when in "UJ":
            return [cell] if cell in region else []
        if when == "N" and PULL not in self.items:
            return []
        if when in "ANS":
            return [cell + self.drawing.wide] if self.drawing.near(cell, self.drawing.wide) in region and (when != "S" or BOW in self.items) else []
        if when == "X":
            return self._hits(tiles, region, cell)
        if when == "T" and FIRE not in self.items or when == "G" and not self.drawing.opens(tiles[cell], self.items):
            return []
        return [there for there in self.drawing.around(cell) if there in region]

    def _held(self, state, rule):
        """The cane's block and an enemy in ice (pushed once at least, it does not stay ice for long) are where blocks are missing. For H he can be on one"""
        from locations.items import ICE_ROD, SOMARIA
        from roomdraw import BLOCK, FREE
        tiles, done, marks, alive, free, region = state
        near, border, result = self.drawing.near, self.drawing.border, []
        open_ = [cell for cell in rule.cells if not isBlock(tiles[cell])]
        ice = ICE_ROD in self.items and any(self.drawing.freezes(rule.cells, enemies) for n, enemies in enumerate(self.fighters) if n in alive)
        things = ["cane"] * (SOMARIA in self.items) + ["ice"] * ice

        def behind(cell, thing):
            """Where he stands then"""
            if tiles[cell] not in FREE or cell not in region:
                return []
            spots = [(step, near(cell, -step)) for step in self.drawing.steps]
            return [spot for step, spot in spots if spot in region and (free or not self.drawing.shuts or spot not in border) and (thing == "cane" or tiles[spot] in FREE and near(spot, -step) in region and spot not in border)]
        for himself in [None, *open_] if rule.when == "H" else [None]:
            left = [cell for cell in open_ if cell != himself]
            if not left or len(left) > len(things):
                continue
            for some in itertools.permutations(things, len(left)):
                spots = region
                now = list(tiles)
                for cell, thing in zip(left, some):  # (one after the other)
                    here = [spot for spot in behind(cell, thing) if spot in spots]
                    now[cell] = BLOCK
                    spots = frozenset().union(*(self._region(tuple(now), (spot,)) for spot in here if not isBlock(now[spot])))
                if spots and (himself is None or himself in spots):
                    result += self._settle((tiles, done, marks | set(rule.cells) | {HELD + cell for cell in rule.cells}, alive, free, None), (himself,) if himself is not None else sorted(spots)[:1])
                    break
        return result

    def _whole(self, state, n, rule):
        """Those that he does in one go: what comes after it"""
        from roomdraw import FLOOR
        tiles, done, marks, alive, free, region = state
        if rule.when == "H":
            open_ = [cell for cell in rule.cells if not isBlock(tiles[cell])]
            now = marks | set(rule.cells) | {HELD + cell for cell in rule.cells}
            return self._settle((tiles, done, now, alive, free, None), open_) if len(open_) == 1 and open_[0] in region else []
        if rule.when == "M":
            last = self._pairAll(tiles, region)
            return self._settle((tiles, done, marks | {PAIRS}, alive, free, None), last) if last else []
        if rule.when == "V":
            result = []
            for filler in self.fillers:
                if -filler in marks:
                    continue
                found = self._fill(tiles, filler, frozenset(there for there in self.drawing.around(filler) if there in region), frozenset(rule.cells))
                if found:
                    spot, filled = found
                    now = tuple(FLOOR if cell in filled or cell == filler else tile for cell, tile in enumerate(tiles))
                    result += self._settle((now, done, marks | {-filler, *rule.cells}, alive, free, None), (spot,))
            return result
        last = (self._stepAll if rule.when == "W" else self._lightAll)(tiles, region, tuple(rule.cells))
        return self._settle((tiles, done, marks | set(rule.cells), alive, free, None), (last,)) if last is not None else []

    @functools.lru_cache(500)
    def _fill(self, tiles, filler, spots, wanted):
        """Where Link pushes the floor filler from, and which pits it fills, if it can get to all that are wanted"""
        from roomdraw import LAVA, PITS
        gaps, steps = {cell for cell, tile in enumerate(tiles) if (tile in PITS or tile == LAVA) and self.drawing.screen[cell] == self.drawing.screen[filler]}, self.drawing.steps
        self.tries = MOST_TRIES

        def go(cell, path, left):
            self.tries -= 1
            left = left - {cell}
            if not left:
                return path
            if self.tries < 0 or not _joined(left, gaps - set(path), cell, steps):
                return None
            ways = [cell + step for step in steps if cell + step in gaps and cell + step not in path]
            for there in sorted(ways, key=lambda there: sum(there + step in gaps and there + step not in path for step in steps)):
                found = go(there, path + (there,), left)
                if found:
                    return found
            return None
        for spot in sorted(spots):
            first = filler * 2 - spot
            found = go(first, (first,), wanted) if first in gaps else None
            if found:
                return spot, frozenset(found)
        return None

    def _roams(self, tiles, marks):
        """The thief goes where it likes, Link can wait for that: it can be on all squares that are connected with one where it was. Do blocks leave it
        FEW or less anywhere? (patches/roompuzzles.py Boxed) -> marks, with where it can be now: a bit each"""
        was = next((mark for mark in marks if isinstance(mark, tuple)), None)
        spots = [cell for cell in self.cells if was[1] >> cell & 1] if was else [self.thief]
        seen, boxed = set(), False
        for spot in spots:
            if spot in seen or not self._thiefGoes(tiles, spot):
                continue
            part = [spot]
            for cell in part:
                part += [there for there in self.drawing.around(cell) if there not in part and self._thiefGoes(tiles, there)]
            seen.update(part)
            boxed = boxed or len(part) <= FEW
        now = ("thief", sum(1 << cell for cell in seen)) if seen else was or ("thief", 1 << self.thief)
        return marks - {was} | {now} | ({CAUGHT} if boxed else set())

    def _thiefGoes(self, tiles, cell):
        from roomdraw import THIEF_GOES
        return tiles[cell] in THIEF_GOES and cell not in self.drawing.border

    def _burns(self, tiles, region):
        """What he can light: [(the tiles then, what burned and what it set off, where he is)]"""
        from roomdraw import CRACKED_BLOCK, FLOOR, KEG, LIT, TRAIL, UNLIT
        result, seen = [], set()
        for start, tile in enumerate(tiles):
            if tile not in (TRAIL, KEG) or start in seen:
                continue
            trail = [start]
            for cell in trail:
                trail += [there for there in self.drawing.around(cell) if tiles[there] in (TRAIL, KEG) and there not in trail]
            seen.update(trail)
            spots = [there for there in region if any(other in trail for other in self.drawing.around(there))]
            if not spots:
                continue
            now, lit = list(tiles), set()
            for cell in trail:
                now[cell] = FLOOR
                for there in self.drawing.around(cell):
                    if tiles[there] == UNLIT or tiles[there] == CRACKED_BLOCK and tiles[cell] == KEG:
                        now[there] = LIT if tiles[there] == UNLIT else FLOOR
                        lit.add(there)
            result.append((tuple(now), lit, spots))
        return result

    @functools.lru_cache(500)
    def _pairAll(self, tiles, region):
        """Where he can be once all cards are open, if he can go from one to the other of each two without stepping on a third that is closed"""
        from roomdraw import CARDS, OUTSIDE
        pairs = {}
        for cell, tile in enumerate(tiles):
            if tile in CARDS:
                pairs.setdefault((self.drawing.screen[cell], tile), []).append(cell)
        left, spots = dict(pairs), region
        if any(len(pair) != 2 for pair in pairs.values()):
            return None
        while left:
            for key, pair in left.items():
                closed = {cell for other, cells in left.items() if other != key for cell in cells}
                now = tuple(OUTSIDE if cell in closed else tile for cell, tile in enumerate(tiles))
                last = [b for a, b in (pair, pair[::-1]) if a in spots and b in self._region(now, (a,))]
                if last:
                    spots = self._region(tiles, (last[0],))
                    del left[key]
                    break
            else:
                return None
        return (last[0],)

    @functools.lru_cache(500)
    def _stepAll(self, tiles, region, cells):
        """The last tile, if he can step on each once. Between them he can go over other floor"""
        from roomdraw import OUTSIDE
        bare = tuple(OUTSIDE if cell in cells else tile for cell, tile in enumerate(tiles))
        around = {cell: [cell + step for step in self.drawing.steps if cell + step not in cells and self.drawing.stands(bare, cell + step, self.items)] for cell in cells}
        ways = {}
        for cell in cells:
            floor = set().union(*(self._region(bare, (beside,)) for beside in around[cell])) if around[cell] else set()
            ways[cell] = {other for other in cells if other != cell and (other in self.drawing.around(cell) or any(beside in floor for beside in around[other]))}
        self.tries = MOST_TRIES

        def go(cell, left):
            self.tries -= 1
            if not left:
                return cell
            if self.tries < 0:
                return None
            for there in sorted(ways[cell] & left, key=lambda there: len(ways[there] & left)):
                found = go(there, left - {there})
                if found is not None:
                    return found
            return None
        for cell in cells:
            if any(beside in region for beside in around[cell]):
                found = go(cell, frozenset(cells) - {cell})
                if found is not None:
                    return found
        return None

    @functools.lru_cache(500)
    def _lightAll(self, tiles, region, cells):
        """The last lamp, if he can get all of them lit. (Walking over one switches it, too)"""
        from roomdraw import OUTSIDE
        bare = tuple(OUTSIDE if cell in cells else tile for cell, tile in enumerate(tiles))
        press = {cell: sum(1 << n for n, other in enumerate(cells) if other == cell or other in self.drawing.around(cell)) for cell in cells}
        around = {cell: [cell + step for step in self.drawing.steps if cell + step not in cells and self.drawing.stands(bare, cell + step, self.items)] for cell in cells}
        floors = {cell: set().union(*(self._region(bare, (beside,)) for beside in around[cell])) if around[cell] else set() for cell in cells}
        ways = {cell: [other for other in cells if other in self.drawing.around(cell) or any(beside in floors[cell] for beside in around[other])] for cell in cells}
        todo = [(press[cell], cell) for cell in cells if any(beside in region for beside in around[cell])]
        seen = set(todo)
        for lit, cell in todo:
            if lit == (1 << len(cells)) - 1:
                return cell
            for there in ways[cell]:
                now = lit ^ press[there], there
                if now not in seen:
                    seen.add(now)
                    todo.append(now)
        return None

    def _settle(self, state, spots):
        """What is there once all rules that are due did their thing. spots: Link can be on any of these"""
        from roomdraw import DICE, PICTURE, TARGETS
        tiles, done, marks, alive, free, _ = state
        if self.thief is not None and CAUGHT not in marks:
            marks = self._roams(tiles, marks)
        for n, rule in enumerate(self.rules):
            if done >> n & 1 or rule.after is not None and not done >> rule.after & 1:
                continue
            if rule.when == "K" and alive or rule.when not in "KBHZQLF" and not marks.issuperset((SUNG + n,) if rule.when == "R" else rule.cells or ((PAIRS,) if rule.when == "M" else (CAUGHT,) if rule.when == "E" else ())) or \
                    rule.when == "F" and any(tiles[cell] != tile for cell, tile in zip(rule.cells, PICTURE)) or \
                    rule.when == "L" and not shone(self.drawing, tiles).issuperset(rule.cells) or \
                    rule.when == "Q" and any(DICE.get(tiles[cell], (None,))[0] != TARGETS.index(self.drawing.tiles[cell]) for cell in rule.cells) or \
                    rule.when in "BH" and not all(isBlock(tiles[cell]) for cell in rule.cells) and not all(HELD + cell in marks for cell in rule.cells):
                continue
            self.done.add(n)
            done |= 1 << n
            if rule.enemies and n + 1 in self.groups():
                alive |= {n + 1}
            free = (free or rule.doors) and not (rule.locks and not rule.doors)
            if rule.restarts:
                return []  # (as he came in)
            if not rule.changes():
                return self._settle((tiles, done, marks, alive, free, None), spots)
            now = list(tiles)
            for tile, cells in rule.changes():
                for cell in cells:
                    now[cell] = tile
            now, result = tuple(now), []
            stands = [cell for cell in spots if self.drawing.stands(now, cell, self.items)]
            falls = [cell for cell in spots if cell not in stands and self.drawing.falls(now[cell])]
            # (who falls is back where he came onto this screen. In a big room that is only known on the first one)
            back = [self.entry] if any(self.drawing.screen[cell] == self.drawing.screen[self.entry[0]] for cell in falls) else []
            for some in [(cell,) for cell in stands] + back:
                result += self._settle((now, done, marks, alive, free, None), some)
            return result
        # (where he can get to from each: those within another's reach add nothing)
        regions = []
        for spot in spots if len(spots) > 2 or set(spots) != set(self.entry) else [None]:
            if not any(spot in region for region in regions):
                region = self._region(tiles, self.entry if spot is None else (spot,))
                regions = [other for other in regions if not other <= region] + [region]
        return [(self._still(tiles, region), done, marks, alive, free, region) for region in regions]


class TwinPlayer(Player):
    """A room with the statue that goes the other way than Link (roomdraw.py TWIN). Where it is counts as much as where he is: so each step is played. Only what
    he can't do without is in here: he goes over floor, and off ledges"""
    def tokens(self):
        from locations.items import FEATHER, FLIPPERS, HOOKSHOT, PEGASUS_BOOTS
        from roomdraw import CRYSTAL
        return [token for token in super().tokens() if token not in (FEATHER, FLIPPERS, HOOKSHOT) and (token != PEGASUS_BOOTS or CRYSTAL in self.drawing.tiles)]

    def more(self):
        return []

    def play(self, start, items):
        everything = sum(1 << n for n, rule in enumerate(self.rules) if not rule.restarts)
        return self._walk(start, items, (tuple(self.drawing.tiles), 0, frozenset(), frozenset(self.groups()[:1] if 0 in self.groups() else ()), not self.locked), everything)

    def solved(self, start, items):
        tiles = list(self.drawing.tiles)
        for rule in self.rules:
            for tile, cells in rule.changes():
                for cell in cells:
                    tiles[cell] = tile
        return self._walk(start, items, (tuple(tiles), (1 << len(self.rules)) - 1, frozenset(), frozenset(), True), 0)

    def _walk(self, start, items, first, everything):
        from roomdraw import FLOOR, TWIN
        drawing, self.items = self.drawing, items
        twin = first[0].index(TWIN)
        first = (tuple(FLOOR if cell == twin else tile for cell, tile in enumerate(first[0])), *first[1:])
        ends = {side for side in self.openings if side not in drawing.only_in} | ({"chest"} if drawing.chest is not None else set())
        exits = {}
        for side, cells in self.openings.items():
            for cell in cells if side not in drawing.only_in else ():
                exits.setdefault(cell, []).append(side)
        found, fired, todo = set(), first[1], []
        for cell in self.openings[start]:
            todo += self._there(cell, twin, first, True)
        seen = set(todo)
        for link, twin, state in todo:
            tiles, done, marks, alive, free = state
            fired |= done
            if free or not drawing.shuts:
                found.update(exits.get(link, ()))
            if drawing.chest is not None and link == drawing.chest + drawing.wide and (not drawing.appears or any(done >> n & 1 and rule.chest for n, rule in enumerate(self.rules))):
                found.add("chest")
            if found >= ends and fired & everything == everything:
                break
            if len(seen) > MOST_STEPS:
                self.lost = True
                break
            for there in self._steps(link, twin, state):
                if there not in seen:
                    seen.add(there)
                    todo.append(there)
        return found

    def _mirrored(self, tiles, here, there, twin):
        """Where the statue is once he went from here to there. None: they meet halfway"""
        from roomdraw import FREE, WARPS
        border = self.drawing.border
        if here in border or there in border:
            return twin
        to = self.drawing.near(twin, here - there)
        if to is None or to in border or tiles[to] not in FREE and tiles[to] not in WARPS:
            return twin
        return to if to != there else None

    def _steps(self, link, twin, state):
        from locations.items import BOW, SWORD
        from roomdraw import FLOOR, LEDGES, WARPS
        drawing, items = self.drawing, self.items
        tiles, done, marks, alive, free = state
        result = []
        for step in drawing.steps:
            there = drawing.near(link, step)
            if there is None or there == twin:
                continue
            tile = tiles[there]
            if there in drawing.doors and drawing.shuts and not free:
                continue
            if there in drawing.doors or drawing.stands(tiles, there, ()):
                to = self._mirrored(tiles, link, there, twin)
                if to is None:
                    continue
                leads = there in drawing.warps and drawing.leads(tiles, there) and to not in (there, drawing.warps[there])
                result += self._there(drawing.warps[there] if leads else there, to, state, True)
            elif drawing.opens(tile, items):
                now = tuple(FLOOR if cell == there else other for cell, other in enumerate(tiles))
                result += self._there(link, twin, (now, done, marks | {there}, alive, free))
            elif tile in LEDGES and LEDGES[tile][0] + LEDGES[tile][1] * drawing.wide == step:
                over = drawing.near(there, step)
                to = self._mirrored(tiles, link, there, twin)
                if to is None or over is None or to == over or not drawing.stands(tiles, over, ()) or tiles[over] in WARPS:
                    continue
                to = self._mirrored(tiles, there, over, to)
                result += self._there(over, to, state, True) if to is not None else []
        if alive and all(FIGHT + str(n) in items for n in alive):
            result += self._there(link, twin, (tiles, done, marks, frozenset(), free))
        shot = self._shot(tiles, twin) if any(rule.when in "XS" for _, rule in self._waiting(done)) else ()
        for n, rule in self._waiting(done):
            for cell in rule.cells:
                if cell not in marks and (rule.when == "X" and cell in shot or rule.when == "S" and shot and cell == shot[-1] or rule.when in "AS" and link == cell + drawing.wide and (rule.when == "A" or BOW in items) or
                                          rule.when in "XT" and link in drawing.around(cell) and (SWORD if rule.when == "X" else FIRE) in items):
                    result += self._there(link, twin, (tiles, done, marks | {cell}, alive, free))
        return result

    def _shot(self, tiles, twin):
        """What the statue hits with an arrow to the right, left, down, up. (That takes nothing: it shoots with the button that does not have Link's sword)"""
        from roomdraw import SEEN_THROUGH
        found = []
        for step in self.drawing.steps:
            there = self.drawing.near(twin, step)
            while there is not None and tiles[there] in SEEN_THROUGH:
                there = self.drawing.near(there, step)
            found.append(there)
        return found

    def _waiting(self, done):
        return [(n, rule) for n, rule in enumerate(self.rules) if not done >> n & 1 and (rule.after is None or done >> rule.after & 1)]

    def _there(self, link, twin, state, came=False):
        """[what is there once all rules that are due did their thing]. came: he just stepped there"""
        from roomdraw import FLOOR
        tiles, done, marks, alive, free = state
        for n, rule in self._waiting(done):
            on = {link} if came else set()
            if rule.when == "U":
                marks = marks | (on | {twin}) & set(rule.cells)
            elif rule.when == "J" and link in rule.cells and came:
                marks, tiles = marks | on, tuple(FLOOR if cell == link else tile for cell, tile in enumerate(tiles))
            elif rule.when == "O" and came and link in rule.cells and link not in marks:
                marks = marks | on if link == next(cell for cell in rule.cells if cell not in marks) else marks - set(rule.cells)
            if rule.when == "K" and alive or rule.when == "B" and rule.cells != [twin] or rule.when == "H" and set(rule.cells) != {link, twin} or \
                    rule.when not in "KBHZ" and not marks.issuperset(rule.cells):
                continue
            self.done.add(n)
            done |= 1 << n
            if rule.restarts:
                return []
            if rule.enemies and n + 1 in self.groups():
                alive |= {n + 1}
            free = (free or rule.doors) and not (rule.locks and not rule.doors)
            now = list(tiles)
            for tile, cells in rule.changes():
                for cell in cells:
                    now[cell] = tile
            if rule.changes() and (not self.drawing.stands(now, link, ()) or any(link in cells for _, cells in rule.changes())):
                return []
            return self._there(link, twin, (tuple(now), done, marks, alive, free))
        return [(link, twin, (tiles, done, marks, alive, free))]


MOST_STEPS = 60000                      # places that Link and the statue can be in, which are looked at


def player(drawing):
    from roomdraw import TWIN
    return (TwinPlayer if TWIN in drawing.tiles else Player)(drawing)
