"""What a plan (plan.py) chooses about the world: bosses, minibosses, entrances and the dungeons' doors.

WorldSetup.randomize rolls the world as without a plan, and applies each choice right after its roll. So all that the plan leaves
open stays the same whatever is chosen: a boss does not move the entrances, and the places keep what the plan has there.

A choice that does not fit raises ChoiceError. Lines in the plan file:
    Boss:D2:HOT_HEAD            Miniboss:D2:HINOX          Vanilla:D3:YES
    Entrance:shop:d1            (the shop's door leads to Tail Cave, and back unless the settings have one-way doors)
    Door:D2-123-124:KEY         (OPEN, KEY, BOMB, NIGHTMARE: a doorway by its two rooms, doorrando.DOORWAYS, and the dungeon they are in.
                                With Crossed doors they can be elsewhere in another world. The choice was for that dungeon, so then it is gone)
    Mix:ALL:2, Mix:D3:1         (Crossed doors: other maps than the ones the seed rolled first)"""
import random
import re

from entranceInfo import ENTRANCE_INFO
from locations.pot import DUNGEON_NAMES
from utils import ChoiceError

BOSSES = ("MOLDORM", "GENIE", "SLIME_EYE", "ANGLER_FISH", "SLIME_EEL", "FACADE", "EVIL_EAGLE", "HOT_HEAD", "HARDHIT_BEETLE")
ONLY_ONCE = (3, 6)  # (the game has room for one of each: patches/enemies.py)
MINIBOSSES = ("ROLLING_BONES", "HINOX", "DODONGO", "CUE_BALL", "GHOMA", "SMASHER", "GRIM_CREEPER", "BLAINO", "AVALAUNCH", "GIANT_BUZZ_BLOB", "MOBLIN_KING", "ARMOS_KNIGHT")
REPAIRS = 80        # how often two open entrances swap until every place can be reached
KINDS = {"OPEN": "open", "KEY": "key", "BOMB": "bomb", "NIGHTMARE": "nightmare"}


def bossName(number):
    return BOSSES[number].replace("_", " ").title()


def minibossKeys():
    """{name in a plan: key of WorldSetup.miniboss_mapping}"""
    return {**{"D%d" % (n + 1): n for n in range(8)}, "D0A": "c1", "D0B": "c2", "MOBLIN_CAVE": "moblin_cave", "ARMOS_TEMPLE": "armos_temple"}


def _shuffled(mapping, wanted):
    """{place: who} with the wanted ones, and the others still everywhere once: those that lost theirs get what is left"""
    left = list(mapping.values())
    for who in wanted.values():
        if who in left:
            left.remove(who)
    result, without = dict(wanted), []
    for place, who in mapping.items():
        if place not in wanted:
            if who in left:
                left.remove(who)
                result[place] = who
            else:
                without.append(place)
    result.update(zip(without, left))
    return result


class Choices:
    def __init__(self, seed="", data=None):
        """data: {"bosses": {"D2": "HOT_HEAD"}, "minibosses": {...}, "vanilla": {"D3": "YES"}, "entrances": {"shop": "d1"},
        "doors": {"D2-123-124": "KEY"}, "mix": {"ALL": 2, "D3": 1}}, all as in a plan file"""
        self.seed = seed or ""
        for name in ("bosses", "minibosses", "vanilla", "entrances", "doors", "mix"):
            setattr(self, name, dict((data or {}).get(name) or {}))

    LINES = {"BOSS": "bosses", "MINIBOSS": "minibosses", "VANILLA": "vanilla", "ENTRANCE": "entrances", "DOOR": "doors", "MIX": "mix"}

    def readLine(self, entry_type, params):
        """A line of a plan file, in capitals. False: it is none of these"""
        if entry_type not in self.LINES:
            return False
        if ":" in params:
            what, value = map(str.strip, params.split(":", 1))
            if entry_type == "ENTRANCE":
                what, value = what.lower(), value.lower()
            getattr(self, self.LINES[entry_type])[what] = int(value) if entry_type == "MIX" and value.isdigit() else value
        return True

    def __bool__(self):
        return any(getattr(self, name) for name in self.LINES.values())

    def _rnd(self, *what):
        return random.Random("plan %s %s" % (self.seed.strip().upper(), " ".join(map(str, what))))

    @staticmethod
    def _dungeon(name):
        if not re.fullmatch(r"D[0-8]", name):
            raise ChoiceError("The plan has no dungeon %s" % name)
        return int(name[1])

    # ---- Bosses

    def changeBosses(self, world_setup, settings):
        mapping, wanted = world_setup.boss_mapping, {}
        for name, boss in self.bosses.items():
            place = (self._dungeon(name) - 1) % 9
            if boss not in BOSSES:
                raise ChoiceError("The plan has no boss %s" % boss)
            wanted[place] = BOSSES.index(boss)
        if settings.heartcontainers and any(place == 8 or boss == 8 for place, boss in wanted.items() if boss != mapping[place]):
            raise ChoiceError("The Color Dungeon keeps its boss while heart containers are shuffled")
        for boss in ONLY_ONCE:
            if list(wanted.values()).count(boss) > 1:
                raise ChoiceError("There can only be one %s" % bossName(boss))
        if settings.boss == "shuffle":
            mapping[:] = [boss for _, boss in sorted(_shuffled(dict(enumerate(mapping)), wanted).items())]
            return
        for boss in ONLY_ONCE:
            taker = next((place for place, there in wanted.items() if there == boss), None)
            for place in range(9) if taker is not None else ():
                if mapping[place] == boss and place not in wanted:  # it gets the boss that was there
                    other = mapping[taker]
                    while other in ONLY_ONCE and other in wanted.values():
                        other = mapping[next(p for p, there in wanted.items() if there == other)]
                    wanted[place] = other
        for place, boss in wanted.items():
            mapping[place] = boss

    def changeMinibosses(self, world_setup, settings, original):
        """original: the game's"""
        mapping, keys = world_setup.miniboss_mapping, minibossKeys()
        if settings.miniboss == "default":  # (Insane Mode rolls them, but not in a vanilla dungeon)
            for name, vanilla in self.vanilla.items():
                if vanilla == "YES":
                    number = self._dungeon(name)
                    mapping.update({key: original[key] for key in ([number - 1] if number else ["c1", "c2"])})
        wanted = {}
        for name, miniboss in self.minibosses.items():
            if name not in keys or miniboss not in MINIBOSSES:
                raise ChoiceError("The plan has no miniboss %s:%s" % (name, miniboss))
            wanted[keys[name]] = miniboss
        mapping.update(_shuffled(mapping, wanted) if settings.miniboss == "shuffle" else wanted)

    # ---- Entrances

    def changeEntrances(self, world_setup, settings):
        if not self.entrances:
            return
        mapping = world_setup.entrance_mapping
        doors, places = entranceChoices(settings, mapping)
        for source, target in self.entrances.items():
            if source not in doors:
                raise ChoiceError("The door %s can't lead elsewhere with these settings" % source)
            if target not in places:
                raise ChoiceError("No door can lead to %s with these settings" % target)
        if world_setup.one_on_one and len(set(self.entrances.values())) < len(self.entrances):
            raise ChoiceError("Two doors lead to the same place")
        for source, target in self.entrances.items():
            inside = target + ":inside"
            before = mapping[source]
            if before == inside:
                continue
            if world_setup.keep_two_way:
                left = [end for end in (before, mapping[inside]) if end not in (source, inside)]
                mapping[source], mapping[inside] = inside, source
                if left:
                    mapping[left[0]], mapping[left[-1]] = left[-1], left[0]
            else:
                if world_setup.one_on_one:
                    mapping[next(key for key, there in mapping.items() if there == inside)] = before
                mapping[source] = inside
        self._repair(world_setup, settings)

    def _repair(self, world_setup, settings):
        """Swaps entrances that the plan leaves open until every place can be reached. Those that are not shuffled stay"""
        mapping, rnd = world_setup.entrance_mapping, self._rnd("entrances")
        everything = [key for key in mapping if not key.startswith("start_house")]
        fixed = set(self.entrances)
        if world_setup.keep_two_way:
            fixed |= {target + ":inside" for target in self.entrances.values()}
        pool = world_setup.getEntrancePool(settings) + world_setup.getEntrancePool(settings, connectorsOnly=True)
        pool = [key for key in dict.fromkeys(pool) if key not in fixed]
        for _ in range(REPAIRS):
            islands = world_setup.inaccessibleEntrances(settings, everything)
            if not islands:
                return
            island = [key for key in islands if key in pool]
            main = [key for key in pool if key not in islands]
            if settings.entranceshuffle == "split" and island:  # (connectors only swap with each other)
                connector = lambda key: ENTRANCE_INFO[key.split(":")[0]].type == "connector"
                island = [rnd.choice(island)]
                main = [key for key in main if connector(key) == connector(island[0])]
            if island and main:
                one, two = rnd.choice(island), rnd.choice(main)
                if world_setup.inside_to_outside and (one.endswith(":inside") == two.endswith(":inside")) != world_setup.keep_two_way:
                    continue
                if not world_setup.one_on_one:
                    mapping[two] = one
                elif world_setup.keep_two_way:
                    world_setup._swapEntrances(one, two)
                else:
                    world_setup._injectEntrance(one, two)
                if any(mapping[source] != target + ":inside" for source, target in self.entrances.items()):
                    raise ChoiceError("These entrances don't fit together")
                continue
            break
        from trackerData import entranceName
        islands = world_setup.inaccessibleEntrances(settings, everything)
        if islands:
            name = entranceName(islands[0].split(":")[0])
            raise ChoiceError("There would be no way to %s any more" % name)

    # ---- Dungeons

    def changeVanilla(self, vanilla):
        """The dungeons that Door rando and Crossed doors leave alone. vanilla: the settings' (doorrando.pickVanilla)"""
        result = set(vanilla)
        for name, value in self.vanilla.items():
            (result.add if value == "YES" else result.discard)(self._dungeon(name))
        return result

    def doorRnd(self, rnd):
        """What the dungeons' doors are rolled with"""
        return self._rnd("mix", self.mix["ALL"]) if self.mix.get("ALL") else rnd

    def changeDoors(self, world_setup, settings, dungeons, fits):
        """dungeons: those of this seed (all, but for Dungeon chain)"""
        import doorrando
        for name, times in self.mix.items():
            if name != "ALL" and times:
                number = self._dungeon(name)
                if not world_setup.doors or number not in world_setup.doors.links or settings.crossdoors != "contained":
                    raise ChoiceError("%s can't be mixed alone with these settings" % DUNGEON_NAMES[number])
                world_setup.doors = doorrando.mixAgain(self._rnd("mix", self.mix.get("ALL", 0), name, times), settings, world_setup.doors, number, fits)
        if not self.doors:
            return
        if settings.overworld not in ("normal", "dungeonchain"):
            raise ChoiceError("The doors of dungeons need the normal overworld or Dungeon chain")
        wanted, now, gone = {}, world_setup.doors or doorrando.Doors({}, {}), []
        for name, kind in self.doors.items():
            rooms = re.fullmatch(r"D([0-8])-([0-3][0-9A-F]{2})-([0-3][0-9A-F]{2})", name)
            where = doorrando.WHERE.get((int(rooms[2], 16), int(rooms[3], 16))) if rooms else None
            if where is None or kind not in KINDS:
                raise ChoiceError("The plan has no doorway %s:%s" % (name, kind))
            wanted[where] = KINDS[kind]
            if not now.isThere(*where) or now.now(where[0], int(rooms[2], 16)) != int(rooms[1]):
                gone.append(name)
        if gone:
            error = ChoiceError("Doors you chose are not in their dungeon any more. Open the plan in the plando maker again")
            error.gone = gone
            raise error
        world_setup.doors = doorrando.chooseDoors(lambda *what: self._rnd("doors", *what), settings, world_setup.doors, wanted, dungeons, fits)


def entranceChoices(settings, mapping):
    """(the doors outside that can lead elsewhere, the places they can lead to), as names of ENTRANCE_INFO"""
    if settings.overworld == "dungeondive":
        names = ["d%d" % n for n in range(9)]
        return names, names
    if settings.overworld not in ("normal", "nodungeons"):
        return [], []
    names = [name for name, info in ENTRANCE_INFO.items() if info.type != "start"]
    # (Link's house is the start: the door that leads to it stays, and so does the one of the house itself)
    return [name for name in names if mapping.get(name) != "start_house:inside"], \
        [name for name in names if mapping.get(name + ":inside") != "start_house"]
