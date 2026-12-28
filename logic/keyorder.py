"""Can the player get stuck by using a dungeon's small keys on the wrong doors first? The logic's key counts (FOUND) allow for most
of that, but some rely on a spare key (Key Cavern's south and west rooms), and patches/nothing.py takes the spare ones away."""
import re

from locations.items import KEYRING_SIZE
from logic.requirements import BUY

_KEYS = re.compile(r"\{\d+x(KEY\d)\}")  # FOUND's repr
# One door that the logic has as more than one connection: the places next to it
_DOORS = {
    "D3 South Key Room": "D3 south", "D3 South Key Room Key": "D3 south", "D3 West Key Room": "D3 west", "D3 West Key Room Key": "D3 west",
    "D5 Before Miniboss": "D5 miniboss", "D6 Before Miniboss": "D6 first", "D6 Statue Stairs Revealed": "D6 first", "D8 Before Central Keyblock": "D8 center",
}


class KeyOrder:
    def __init__(self, logic):
        self.__logic = logic
        self.__key_of = {}  # requirement: the small keys in it

    def __keys(self, req):
        if req is None or isinstance(req, str):
            return ()
        if req not in self.__key_of:
            self.__key_of[req] = set(_KEYS.findall(repr(req)))
        return self.__key_of[req]

    def __walk(self, key, opened):
        """Everywhere Link gets with these locked doors of the key's dungeon open: (locations, keys found, locked doors he stands at)"""
        inventory = {key: 99}
        found, doors, seen, closed, todo = 0, set(), set(), [], [self.__logic.start]
        while todo:
            while todo:
                location = todo.pop()
                if location in seen:
                    continue
                seen.add(location)
                for spot in location.items:
                    if spot.item == key:
                        found += 1
                    elif spot.item is not None and spot.item.startswith("KEYRING"):
                        ring, count = "KEY" + spot.item[7:], KEYRING_SIZE[int(spot.item[7:])]
                        if ring == key:
                            found += count
                        else:
                            inventory[ring] = inventory.get(ring, 0) + count
                    elif spot.item is not None:
                        inventory[spot.item] = inventory.get(spot.item, 0) + 1
                closed += [(location, target, req) for target, req in location.connections]
            still = []
            for entry in closed:
                location, target, req = entry
                if target in seen:
                    continue
                if req is None or (req in inventory if isinstance(req, str) else req.test(inventory)):
                    if target in getattr(location, "behind_locks", ()):  # (no lock: a switch whose way here has some)
                        if not req.test({**inventory, key: len(opened)}):
                            still.append(entry)
                            continue
                    elif key in self.__keys(req) and not req.test({**inventory, key: 0}):  # (else there is a way past the door)
                        door = getattr(location, "same_lock", {}).get(target)  # (door rando: logic/doors.py)
                        if door is None:
                            door = next((_DOORS[place.name] for place in (location, target) if place.name in _DOORS), frozenset((location, target)))
                        if door not in opened:
                            doors.add(door)
                            still.append(entry)
                            continue
                    todo.append(target)
                else:
                    still.append(entry)
            closed = still
        return seen, found, doors

    def stuck(self):
        """{small key: where Link gets before he uses one}, for each dungeon where he can run out of them with the end out of reach.
        (The same in any run: which order of the doors is found first is not)"""
        result = {}
        paid, BUY.paid = BUY.paid, True  # (rupees come back)
        try:
            for key in ["KEY%d" % n for n in range(9)]:
                if not any(spot.item == key for spot in self.__logic.iteminfo_list):
                    continue
                done, todo = set(), [frozenset()]
                while todo and key not in result:
                    opened = todo.pop()
                    if opened in done:
                        continue
                    done.add(opened)
                    seen, found, doors = self.__walk(key, opened)
                    if self.__logic.windfish in seen:
                        continue
                    if found > len(opened):
                        todo += [opened | {door} for door in doors]
                    else:
                        result[key] = self.__walk(key, frozenset())[0]
        finally:
            BUY.paid = paid
        return result
