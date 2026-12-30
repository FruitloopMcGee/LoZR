"""The rules of rooms that somebody drew (roomdraw.py): when Link does this, that happens. patches/roomrules.py puts them into the game.

As text, up to 8 with "," between them: WHEN CELLS @AFTER > DO + DO...
    B34.45@1>D+F0D.12.13    once blocks are on the squares 34 and 45, and only after rule 1: the doors open, and 12 and 13 become floor
WHEN    K: all enemies are beaten   B: a block is on each square        U: Link stepped on each button (or a block is on it)
        O: as U, but in this order  T: each of these torches burns      G: each of these pots, cracked blocks, crystals is gone
        S: an arrow hit this statue's eye
DO      D: the doors open           C: the chest appears                L: the doors shut
        F: squares become this tile (its number, then the squares)      E: enemies appear (their number, then the squares)
        N: nothing (other rules can wait for this one)

In a room with rules Link can push a block again and again. All of it starts over when he leaves or pulls the lever, until every rule is done.

This module finds out what Link needs: it plays the room, with each set of items."""
import functools
import heapq
import re

MOST, MOST_CELLS = 8, 8
WHEN, DO = "KBUOTGS", "DCLFE"
RULE = re.compile(r"([KBUOTGS])([0-9]{2}(?:\.[0-9]{2})*)?(?:@([1-8]))?>((?:[DCLN]|[FE][0-9A-F]{2}(?:\.[0-9]{2})+)(?:\+(?:[DCLN]|[FE][0-9A-F]{2}(?:\.[0-9]{2})+))*)")
FIRE, FIGHT = "FIRE", "FIGHT"           # stand for: something to light a torch, something to beat the enemies (FIGHT0) or those of rule 1 (FIGHT1)...
MOST_STATES, MOST_IN_ALL = 800, 3000   # so many ways a room can be are looked at with a set of items (the promising ones first), and with all of them


class Rule:
    def __init__(self, text):
        found = RULE.fullmatch(text)
        if not found:
            raise ValueError(text)
        self.when, self.after = found[1], int(found[3]) - 1 if found[3] else None
        self.cells = [int(cell) for cell in found[2].split(".")] if found[2] else []
        self.doors, self.locks, self.chest = False, False, False
        self.tiles, self.enemies = [], []  # [(tile or enemy, its cells)]
        self.do = []  # [(letter, number, cells)], in their order
        for part in found[4].replace("N", "").split("+") if found[4].strip("N+") else ():
            if not part:
                continue
            if part in ("D", "C", "L"):
                self.do.append((part, None, []))
                self.doors, self.locks, self.chest = self.doors or part == "D", self.locks or part == "L", self.chest or part == "C"
            else:
                number, *cells = part[1:].split(".")
                number, cells = int(number, 16), [int(cell) for cell in cells]
                self.do.append((part[0], number, cells))
                (self.tiles if part[0] == "F" else self.enemies).append((number, cells))


def read(text):
    """[Rule]. ValueError: these are none"""
    return [Rule(part) for part in text.split(",")] if text else []


def check(drawing):
    """Raises Problem if the rules don't fit the room. (Can they be done? See Player)"""
    from roomdraw import BLOCK, BUTTON, CHEST, CRACKED_BLOCK, CRYSTAL, ENEMIES, FREE, POT, Problem, PUSH_BLOCK, RULE_TILES, STATUE, UNLIT, WALK
    rules = drawing.rules
    if not rules:
        raise Problem("There is no rule yet")
    if len(rules) > MOST:
        raise Problem("A room can have %d rules" % MOST)
    wants = {"U": ((BUTTON,), "a button"), "O": ((BUTTON,), "a button"), "T": ((UNLIT,), "a torch that is not lit"), "S": ((STATUE,), "a statue"),
             "G": ((POT, CRACKED_BLOCK, CRYSTAL), "a pot, a cracked block or a crystal"), "B": (FREE, "a place for a block")}
    taken, enemies = {}, bool(drawing.fighters())
    for n, rule in enumerate(rules):
        name = "Rule %d" % (n + 1)
        if rule.after is not None and rule.after >= n:
            raise Problem(name + " can only wait for a rule above it")
        everything = rule.cells + [cell for _, _, cells in rule.do for cell in cells]
        if any(cell >= 70 or cell < 10 or cell % 10 in (0, 9) for cell in everything):
            raise Problem(name + " has a square in the wall", [cell for cell in everything if cell >= 70 or cell < 10 or cell % 10 in (0, 9)])
        if len(rule.cells) > MOST_CELLS or any(len(cells) > MOST_CELLS * 2 for _, _, cells in rule.do):
            raise Problem(name + " has too many squares")
        if rule.when != "K":
            tiles, what = wants[rule.when]
            if not rule.cells:
                raise Problem("%s needs its squares" % name)
            wrong = [cell for cell in rule.cells if drawing.tiles[cell] not in tiles]
            if wrong:
                raise Problem("%s needs %s there" % (name, what), wrong)
            if rule.when == "S" and len(rule.cells) > 1:
                raise Problem("%s can have one statue" % name, rule.cells)
            if rule.when == "O" and len(rule.cells) < 2:
                raise Problem("%s needs two buttons or more" % name, rule.cells)
            for cell in rule.cells:
                if taken.setdefault(cell, n) != n and "O" in (rule.when, rules[taken[cell]].when):
                    raise Problem("Two rules want this button", [cell])
        elif not enemies:
            raise Problem(name + ": there is no enemy to beat")
        enemies = enemies or any(ENEMIES[enemy][1] for enemy, _ in rule.enemies if enemy in ENEMIES)
        for enemy, cells in rule.enemies:
            if enemy not in ENEMIES:
                raise Problem("This is not a room")
            if any(drawing.tiles[cell] not in WALK for cell in cells):
                raise Problem(name + ": an enemy needs floor there", [cell for cell in cells if drawing.tiles[cell] not in WALK])
        for tile, cells in rule.tiles:
            if tile not in RULE_TILES:
                raise Problem("This is not a room")
    blocks = drawing.tiles.count(PUSH_BLOCK) + sum(len(cells) for rule in rules for tile, cells in rule.tiles if tile == PUSH_BLOCK)
    for n, rule in enumerate(rules):
        if rule.when == "B" and len(rule.cells) > blocks:
            raise Problem("Rule %d needs %d blocks to push" % (n + 1, len(rule.cells)), rule.cells)
        for tile, cells in rule.tiles:
            wrong = [cell for cell in cells if cell in taken or drawing.tiles[cell] in (CHEST, UNLIT, STATUE)]
            if wrong:
                raise Problem("Rule %d can't change this square" % (n + 1), wrong)
    if sum(rule.chest for rule in rules) > 1:
        raise Problem("Two rules make the chest appear")
    if any(rule.locks for rule in rules) and not any(rule.doors for rule in rules):
        raise Problem("No rule opens the doors again")


class Player:
    """Plays a room. A way it can be: (its tiles, the rules that are done, squares where something was done, who is still there, do the doors
    let Link out, the squares he can get to)"""
    def __init__(self, drawing):
        from roomdraw import openings
        self.drawing, self.rules = drawing, drawing.rules
        self.locked = bool(drawing.only_in) or any(rule.doors for rule in self.rules) and not any(rule.locks for rule in self.rules)
        self.openings = {side: openings(side, at) for side, at in drawing.exits.items()}
        self.left = MOST_IN_ALL
        self.done, self.lost = set(), False  # rules that some way does; were there too many ways to look at?

    def tokens(self):
        """What can make a difference here"""
        from locations.items import BOMB, BOW, FEATHER, FLIPPERS, HOOKSHOT, PEGASUS_BOOTS, POWER_BRACELET
        from roomdraw import CRACKED_BLOCK, CRYSTAL, DEEP, GAPS, POT
        tiles = set(self.drawing.tiles) | {tile for rule in self.rules for tile, _ in rule.tiles}
        gaps = bool(tiles & GAPS) or DEEP in tiles
        there = {FEATHER: gaps, POWER_BRACELET: POT in tiles, BOMB: CRACKED_BLOCK in tiles, HOOKSHOT: gaps, FLIPPERS: DEEP in tiles,
                 PEGASUS_BOOTS: gaps or CRYSTAL in tiles, FIRE: any(rule.when == "T" for rule in self.rules), BOW: any(rule.when == "S" for rule in self.rules)}
        return [token for token, wanted in there.items() if wanted] + [FIGHT + str(n) for n in self.groups()]

    def groups(self):
        """0: the enemies that are there, 1: those that rule 1 brings..."""
        from roomdraw import ENEMIES
        return [n for n, there in enumerate((self.drawing.enemies, *([(enemy, None) for enemy, _ in rule.enemies] for rule in self.rules))) if any(ENEMIES[enemy][1] for enemy, _ in there)]

    def play(self, start, items):
        """The ends that Link gets to from this exit with these items: sides and "chest" """
        self._region.cache_clear()
        self.items, found, seen = items, set(), set()
        entry = self.openings[start]
        self.entry = entry
        first = (tuple(self.drawing.tiles), 0, frozenset(), frozenset(self.groups()[:1] if 0 in self.groups() else ()), not self.locked, None)
        ends = {side for side in self.openings if side not in self.drawing.only_in} | ({"chest"} if self.drawing.chest is not None else set())
        everything, fired, count = (1 << len(self.rules)) - 1, 0, 0
        todo, best = [], []  # (best: ways the room can be in which the blocks have nothing left to do)
        for state in self._settle(first, entry):
            heapq.heappush(todo, (self._far(state), count, state))
            count += 1
        while todo and not (found >= ends and fired == everything):
            state = heapq.heappop(todo)[2]
            if state in seen or any(self._worse(state, other) for other in best):
                continue
            seen.add(state)
            self.left -= 1
            if len(seen) > MOST_STATES or self.left < 0:
                self.lost = True
                break
            fired |= state[1]
            tiles, done, marks, alive, free, region = state
            for side, cells in self.openings.items():
                if side not in self.drawing.only_in and (free or not self.drawing.shuts) and not region.isdisjoint(cells):
                    found.add(side)
            chest = self.drawing.chest
            if chest is not None and chest + 10 in region and (not self.drawing.appears or any(done >> n & 1 and rule.chest for n, rule in enumerate(self.rules))):
                found.add("chest")
            if self._hopeless(state):
                continue
            idle = self._idle(state)
            if idle:
                best.append(state)
            for state in self._next(state, not idle):
                if state not in seen:
                    heapq.heappush(todo, (self._far(state), count, state))
                    count += 1
        return found

    def _most(self, state):
        """Where he could get to if no block was in his way"""
        from roomdraw import FLOOR, PUSH_BLOCK
        return self._region(tuple(FLOOR if tile == PUSH_BLOCK else tile for tile in state[0]), tuple(sorted(state[5])))

    def _idle(self, state):
        """Does no rule wait for a block, and is none in his way?"""
        from roomdraw import PUSH_BLOCK
        tiles, done, *_ = state
        if any(rule.when == "B" and not done >> n & 1 for n, rule in enumerate(self.rules)):
            return False
        return all(tiles[cell] == PUSH_BLOCK for cell in self._most(state) - state[5])

    def _worse(self, state, other):
        """Is there nothing in the first that Link does not have in the second, too?"""
        done, marks, alive, free, region = state[1:]
        return not done & ~other[1] and marks <= other[2] and alive >= other[3] and free <= other[4] and region <= other[5] and \
            all(cell in other[5] or other[0][cell] == state[0][cell] for cell in self._most(state) - other[5])

    def _far(self, state):
        """The less, the sooner it is looked at: what is left to do, and how far the blocks have to go"""
        from roomdraw import PUSH_BLOCK
        tiles, done, marks, *_ = state
        far = 0
        blocks = [divmod(cell, 10) for cell, tile in enumerate(tiles) if tile == PUSH_BLOCK]
        for n, rule in enumerate(self.rules):
            if done >> n & 1:
                continue
            far += 20
            if rule.when == "B":
                left = list(blocks)
                for y, x in (divmod(cell, 10) for cell in rule.cells):
                    near = min(left, key=lambda block: abs(block[0] - y) + abs(block[1] - x), default=None)
                    far += abs(near[0] - y) + abs(near[1] - x) if near else 20
                    if near:
                        left.remove(near)
            elif rule.cells:
                far -= sum(cell in marks for cell in rule.cells)
        return far

    def _hopeless(self, state):
        """Are there too few blocks left that can get to where a rule wants them?"""
        from roomdraw import PUSH_BLOCK
        tiles, done, *_ = state
        if any(rule.tiles for n, rule in enumerate(self.rules) if not done >> n & 1):
            return False
        blocks = [cell for cell, tile in enumerate(tiles) if tile == PUSH_BLOCK]
        for n, rule in enumerate(self.rules):
            if rule.when != "B" or done >> n & 1:
                continue
            there = [{block for block in blocks if block in self._from(cell, self.items)} for cell in rule.cells]
            if not all(there) or len(set().union(*there)) < len(rule.cells):
                return True
        return False

    @functools.lru_cache(500)
    def _from(self, target, items):
        """The squares that a block can be pushed to this one from, if it was the only one"""
        from roomdraw import FREE, PUSH_BLOCK
        tiles = self.drawing.tiles
        changed = {cell for rule in self.rules for _, cells in rule.tiles for cell in cells} | {cell for rule in self.rules if rule.when == "G" for cell in rule.cells}
        inside = lambda cell: 10 <= cell < 70 and cell % 10 not in (0, 9)
        goes = lambda cell: inside(cell) and (tiles[cell] in (*FREE, PUSH_BLOCK) or cell in changed)
        doors = {cell for cells in self.openings.values() for cell in cells}
        stands = lambda cell: cell in doors or goes(cell) or inside(cell) and self.drawing.stands(tiles, cell, items) or inside(cell) and self.drawing.opens(tiles[cell], items)
        found, todo = {target}, [target]
        while todo:
            cell = todo.pop()
            for step in (1, -1, 10, -10):
                if cell - step not in found and goes(cell - step) and stands(cell - step * 2):
                    found.add(cell - step)
                    todo.append(cell - step)
        return found

    @functools.lru_cache(None)
    def _region(self, tiles, cells):
        return frozenset(self.drawing.reach(tiles, cells, self.items))

    def solved(self, start, items):
        """As play, for the next time he comes: all is done, and what the rules changed is as they left it"""
        tiles = list(self.drawing.tiles)
        for rule in self.rules:
            for tile, cells in rule.tiles:
                for cell in cells:
                    tiles[cell] = tile
        region = self.drawing.reach(tiles, self.openings[start], items)
        return {side for side, cells in self.openings.items() if not region.isdisjoint(cells)} | ({"chest"} if self.drawing.chest is not None and self.drawing.chest + 10 in region else set())

    def _next(self, state, pushes=True):
        from roomdraw import FLOOR, FREE, PUSH_BLOCK
        from locations.items import BOW
        tiles, done, marks, alive, free, region = state
        result = []
        for cell, tile in enumerate(tiles):
            if tile != PUSH_BLOCK or not pushes:
                continue
            for step in (1, -1, 10, -10):
                if cell - step in region and tiles[cell + step] in FREE and 10 <= cell + step < 70 and (cell + step) % 10 not in (0, 9):
                    now = list(tiles)
                    now[cell], now[cell + step] = FLOOR, PUSH_BLOCK
                    pressed = {cell + step} if any(rule.when == "U" and cell + step in rule.cells for rule in self.rules) else set()
                    result += self._settle((tuple(now), done, marks | pressed, alive, free, None), (cell - step,))
        beside = lambda cell: [cell + step for step in (1, -1, 10, -10) if cell + step in region]
        for n, rule in enumerate(self.rules):
            if done >> n & 1 or rule.after is not None and not done >> rule.after & 1:
                continue
            left = [cell for cell in rule.cells if cell not in marks]
            if rule.when in "UO":
                near = {cell: [cell] for cell in left if cell in region}
            elif rule.when == "T" and FIRE in self.items:
                near = {cell: beside(cell) for cell in left if beside(cell)}
            elif rule.when == "G":
                near = {cell: beside(cell) for cell in left if beside(cell) and self.drawing.opens(tiles[cell], self.items)}
            elif rule.when == "S" and BOW in self.items:
                near = {cell: [cell + 10] for cell in left if cell + 10 in region}
            else:
                continue
            if rule.when == "O" and len(near) < len(left) or not near:
                continue
            now = tuple(FLOOR if rule.when == "G" and cell in near else tile for cell, tile in enumerate(tiles))
            after = (now, done, marks | set(near), alive, free, None)
            if len(near) < len(left):
                result += self._settle(after, region)
            else:
                last = [left[-1]] if rule.when == "O" else near
                result += self._settle(after, sorted({spot for cell in last for spot in near[cell]}))
        if alive and all(FIGHT + str(n) in self.items for n in alive):
            result += self._settle((tiles, done, marks, frozenset(), free, None), region)
        return result

    def _settle(self, state, spots):
        """What is there once all rules that are due did their thing. spots: Link can be on any of these"""
        from roomdraw import PUSH_BLOCK
        tiles, done, marks, alive, free, _ = state
        for n, rule in enumerate(self.rules):
            if done >> n & 1 or rule.after is not None and not done >> rule.after & 1:
                continue
            if rule.when == "K" and alive or rule.when == "B" and any(tiles[cell] != PUSH_BLOCK for cell in rule.cells) or rule.when not in "KB" and not marks.issuperset(rule.cells):
                continue
            self.done.add(n)
            done |= 1 << n
            if rule.enemies and n + 1 in self.groups():
                alive |= {n + 1}
            free = (free or rule.doors) and not (rule.locks and not rule.doors)
            if not rule.tiles:
                return self._settle((tiles, done, marks, alive, free, None), spots)
            now = list(tiles)
            for tile, cells in rule.tiles:
                for cell in cells:
                    now[cell] = tile
            now, result = tuple(now), []
            stands = [cell for cell in spots if self.drawing.stands(now, cell, self.items)]
            falls = [cell for cell in spots if cell not in stands and self.drawing.falls(now[cell])]
            for some in [(cell,) for cell in stands] + ([self.entry] if falls else []):
                result += self._settle((now, done, marks, alive, free, None), some)
            return result
        # (where he can get to from each: those within another's reach add nothing)
        regions = []
        for spot in spots if len(spots) > 2 or set(spots) != set(self.entry) else [None]:
            if not any(spot in region for region in regions):
                region = self._region(tiles, self.entry if spot is None else (spot,))
                regions = [other for other in regions if not other <= region] + [region]
        return [(tiles, done, marks, alive, free, region) for region in regions]
