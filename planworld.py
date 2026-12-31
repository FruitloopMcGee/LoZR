"""What a plan (plan.py) chooses about the world: bosses, minibosses, entrances, the dungeons' doors, prices, hint texts...

WorldSetup.randomize rolls the world as without a plan, and applies each choice right after its roll. So all that the plan leaves
open stays the same whatever is chosen: a boss does not move the entrances, and the places keep what the plan has there.

A choice that does not fit raises ChoiceError. Lines in the plan file:
    Boss:D2:HOT_HEAD            Miniboss:D2:HINOX          Vanilla:D3:YES
    Entrance:shop:d1            (the shop's door leads to Tail Cave, and back unless the settings have one-way doors)
    Door:D2-123-124:KEY         (OPEN, KEY, BOMB, NIGHTMARE: a doorway by its two rooms, doorrando.DOORWAYS, and the dungeon they are in.
                                With Crossed doors they can be elsewhere in another world. The choice was for that dungeon, so then it is gone)
    Mix:ALL:2, Mix:D3:1         (Crossed doors: other maps than the ones the seed rolled first)
    Drawing:R1:4/KD/N4,E3!/...  (a room that somebody drew, roomdraw.py)
    Room:D2-37:136              (a dungeon that is built by hand: the room at x 3, y 7 of its map. All its rooms, but for the stairs' passages.
                                136+1: a copy of that room, R1: a drawn one, R2.1: a screen of a big one, ownrooms.py)
    Shut:D2-120:YES             (a room that shuts until its enemies are beaten: doorrando.KILL_ROOMS)
    Price:2A1-1:300, Price:TRACY:20
    Cave:moblin_cave:WALL       (or OPEN: patches/bombcaves.py)
    Bingo:13:KILL_A_WIZROBE     (a square, 1 to 25: patches/bingo.py)
    Hint:1B6:The text           (what a statue or book says: HINTS)
    Pool:HOOKSHOT:1             (one more of an item, or less: plan.py)"""
import random
import re
import unicodedata

from entranceInfo import ENTRANCE_INFO
from locations.pot import DUNGEON_NAMES
from utils import ChoiceError

BOSSES = ("MOLDORM", "GENIE", "SLIME_EYE", "ANGLER_FISH", "SLIME_EEL", "FACADE", "EVIL_EAGLE", "HOT_HEAD", "HARDHIT_BEETLE")
ONLY_ONCE = (3, 6)  # (the game has room for one of each: patches/enemies.py)
MINIBOSSES = ("ROLLING_BONES", "HINOX", "DODONGO", "CUE_BALL", "GHOMA", "SMASHER", "GRIM_CREEPER", "BLAINO", "AVALAUNCH", "GIANT_BUZZ_BLOB", "MOBLIN_KING", "ARMOS_KNIGHT")
REPAIRS = 80        # how often two open entrances swap until every place can be reached
# {text: (the rooms with a statue that says it, or a book's name)}. (From the game: 36:49FC, 36:4A24, and the signs' list)
HINTS = {
    0x1B6: (0x011,), 0x1B7: (0x035,), 0x1BA: (0x0A8,), 0x1B9: (0x0C6,), 0x1BB: (0x0DA,), 0x1BE: (0x0CF,), 0x1BD: (0x08F,), 0x1BC: (0x05D,), 0x22D: (0x01E,),
    0x280: (0x103, 0x10A), 0x288: (0x104,), 0x281: (0x129,), 0x28A: (0x133,), 0x289: (0x12F,), 0x282: (0x154,), 0x28B: (0x140,), 0x28C: (0x147,),
    0x283: (0x16F,), 0x284: (0x18A,), 0x28D: (0x19A,), 0x285: (0x1BB,), 0x28E: (0x1B6,), 0x28F: (0x1D7,), 0x286: (0x216,), 0x290: (0x21C,), 0x291: (0x204,),
    0x287: (0x253,), 0x292: (0x245,), 0x293: (0x241,), 0x263: (0x308, 0x30F, 0x30A),
    0x201: "Book 1", 0x203: "Book 2", 0x205: "Book 3", 0x207: "Book 4", 0x209: "Book 5", 0x20B: "Book 6", 0x267: "Color Dungeon book",
}
HINT_LENGTH = 160
NO_CHANGE = ("KEY", "NIGHTMARE_KEY", "TRIFORCE", "BOSS_SOUL", "INSTRUMENT")  # their number belongs to the dungeons and the goal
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
        for name in [*self.LINES.values(), "pool"]:
            setattr(self, name, dict((data or {}).get(name) or {}))

    LINES = {"BOSS": "bosses", "MINIBOSS": "minibosses", "VANILLA": "vanilla", "ENTRANCE": "entrances", "DOOR": "doors", "MIX": "mix",
             "ROOM": "rooms", "DRAWING": "drawings", "SHUT": "shut", "PRICE": "prices", "CAVE": "caves", "BINGO": "bingo", "HINT": "hints"}

    def readLine(self, entry_type, params):
        """A line of a plan file, in capitals. False: it is none of these"""
        if entry_type not in self.LINES:
            return False
        if ":" in params:
            what, value = map(str.strip, params.split(":", 1))
            if entry_type == "ENTRANCE":
                what, value = what.lower(), value.lower()
            if entry_type == "CAVE":
                what = what.lower()
            getattr(self, self.LINES[entry_type])[what] = int(value) if entry_type in ("MIX", "PRICE") and value.isdigit() else value
        return True

    def __bool__(self):
        return any(getattr(self, name) for name in [*self.LINES.values(), "pool"])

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

    # ---- Bingo, prices, bombable caves, hint texts

    def changeBingo(self, world_setup, settings):
        if not self.bingo:
            return
        goals = world_setup.bingo_goals
        if not goals or settings.overworld != "normal":
            raise ChoiceError("There is no bingo board to choose from with these settings")
        offered, chosen = bingoGoals(settings), {}
        for square, name in self.bingo.items():
            if not square.isdigit() or not 1 <= int(square) <= 25 or name not in offered:
                raise ChoiceError("The bingo board can't have %s with these settings" % name.replace("_", " ").lower())
            if name in list(chosen.values()):
                raise ChoiceError("The bingo board has a goal twice")
            chosen[int(square) - 1] = name
        goals = list(goals)
        for square, name in chosen.items():
            before = goals[square]
            goals[square] = offered[name]
            for n, goal in enumerate(goals):  # (the same goal, or one of its kind, makes way for the one that was there)
                if n != square and n not in chosen and (goalName(goal) == name or goal.group and goal.group == goals[square].group):
                    goals[n] = before
                    break
        world_setup.bingo_goals = goals

    def changePrices(self, world_setup, settings):
        if not self.prices:
            return
        from patches.shop import SHOP_ROOMS
        if settings.overworld not in ("normal", "nodungeons"):
            raise ChoiceError("Prices can only be chosen in the normal overworld")
        prices = world_setup.shop_prices or {room: [200, 980] if settings.shopsanity == "" else [100, 200] for room in SHOP_ROOMS}  # (logic/overworld.py)
        for name, price in self.prices.items():
            shop = re.fullmatch(r"([0-9A-F]{3})-([12])", name)
            if not isinstance(price, int) or not 0 <= price <= 999 or name == "TRACY" and not 1 <= price <= 99:
                raise ChoiceError("A price is 0 to 999 rupees, Crazy Tracy's 1 to 99")
            if name == "TRACY":
                world_setup.medicine_price = price
            elif shop and int(shop[1], 16) in prices:
                prices[int(shop[1], 16)][int(shop[2]) - 1] = price
                world_setup.shop_prices = prices
            else:
                raise ChoiceError("The plan has no shop %s" % name)

    def changeCaves(self, world_setup, settings):
        if not self.caves:
            return
        from patches import bombcaves
        if settings.overworld not in ("normal", "nodungeons"):
            raise ChoiceError("Bombable caves need the normal overworld")
        walls = set(bombcaves.GAME if world_setup.bomb_caves is None else world_setup.bomb_caves)
        wanted = {name for name, what in self.caves.items() if what == "WALL"}
        if not set(self.caves) <= set(bombcaves.CAVES):
            raise ChoiceError("The plan has a cave that can't be a wall")
        rooms = [bombcaves.CAVES[name][0] for name in wanted]
        if len(set(rooms)) < len(rooms):
            raise ChoiceError("Only one cave on a screen can be a bomb wall")
        world_setup.bomb_caves = wanted | {name for name in walls if name not in self.caves and bombcaves.CAVES[name][0] not in rooms}

    def hintTexts(self):
        """{text number: text}"""
        result = {}
        for name, text in self.hints.items():
            number = int(name, 16) if re.fullmatch(r"[0-9A-F]{3}", name) else None
            if number not in HINTS:
                raise ChoiceError("The plan has no hint %s" % name)
            text = cleanText(text)
            if text:
                result[number] = text
        return result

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

    def ownRooms(self):
        """The names of the rooms of our own that it has (ownrooms.py)"""
        import ownrooms
        names = [room for room in self.rooms.values() if ownrooms.isOwn(room)]
        ownrooms.checkNames(names, self.drawings)
        return names, self.drawings

    def builds(self, settings, dungeons, vanilla):
        """{dungeon: crossed.Build}"""
        import crossed
        import doorrando
        import ownrooms
        result = {}
        for name, room in self.rooms.items():
            place = re.fullmatch(r"D([0-8])-([0-7])([0-7])", name)
            if not place or not re.fullmatch(r"([0-3][0-9A-F]{2}|R[0-9]+(\.[0-9]+)?)(\+[0-9]+)?", room):
                raise ChoiceError("The plan has no room %s:%s" % (name, room))
            result.setdefault(int(place[1]), crossed.Build({})).cells[int(place[2]), int(place[3])] = ownrooms.numberOf(room)
        if result:
            if settings.crossdoors != "contained" or settings.dungeonfloors:
                raise ChoiceError("Building dungeons needs Crossed doors on Self-contained, and one floor")
            for name, room in self.rooms.items():
                drawn = self.drawings.get(re.split(r"[.+]", room)[0])
                lacks = ownrooms.lacking([drawn], settings) if drawn else None
                if lacks:
                    raise ChoiceError(lacks[0])
            if any(dungeon not in dungeons or dungeon in vanilla for dungeon in result):
                raise ChoiceError("A dungeon that you built is not mixed")
            doorrando.checkBuilds(result, sorted(dungeon for dungeon in dungeons if dungeon not in vanilla))
        return result

    def doorRnd(self, rnd):
        """What the dungeons' doors are rolled with"""
        return self._rnd("mix", self.mix["ALL"]) if self.mix.get("ALL") else rnd

    def changeDoors(self, world_setup, settings, dungeons, fits):
        """dungeons: those of this seed (all, but for Dungeon chain)"""
        import doorrando
        import ownrooms
        for name, times in self.mix.items():
            if name != "ALL" and times:
                number = self._dungeon(name)
                if not world_setup.doors or number not in world_setup.doors.links or settings.crossdoors != "contained":
                    raise ChoiceError("%s can't be mixed alone with these settings" % DUNGEON_NAMES[number])
                world_setup.doors = doorrando.mixAgain(self._rnd("mix", self.mix.get("ALL", 0), name, times), settings, world_setup.doors, number, fits)
        if not self.doors and not self.shut:
            return
        if settings.overworld not in ("normal", "dungeonchain"):
            raise ChoiceError("The doors of dungeons need the normal overworld or Dungeon chain")
        wanted, now, gone = {}, world_setup.doors or doorrando.Doors({}, {}), []
        for name, kind in self.doors.items():
            rooms = re.fullmatch(r"D([0-8])-((?:[0-3][0-9A-F]{2}|R[0-9]+(?:\.[0-9]+)?)(?:\+[0-9]+)?)-([0-3][0-9A-F]{2}|[NESW])", name)
            where = ownrooms.doorwayOf(rooms[2], rooms[3]) if rooms else None
            if where is None or kind not in KINDS:
                raise ChoiceError("The plan has no doorway %s:%s" % (name, kind))
            wanted[where] = KINDS[kind]
            if not now.isThere(*where) or now.now(where[0], ownrooms.numberOf(rooms[2])) != int(rooms[1]):
                gone.append(name)
        shut = {}
        for name, value in self.shut.items():
            room = re.fullmatch(r"D([0-8])-([0-3][0-9A-F]{2})", name)
            home = next((home for home, some in doorrando.KILL_ROOMS.items() if room and int(room[2], 16) in some), None)
            if home is None or value not in ("YES", "NO"):
                raise ChoiceError("The plan has no room %s:%s that can shut" % (name, value))
            shut[int(room[2], 16)] = value == "YES"
            if now.now(home, int(room[2], 16)) != int(room[1]):
                gone.append(name)
        if gone:
            error = ChoiceError("Doors you chose are not in their dungeon any more. Open the plan in the plando maker again")
            error.gone = gone
            raise error
        world_setup.doors = doorrando.chooseDoors(lambda *what: self._rnd("doors", *what), settings, world_setup.doors, wanted, shut, dungeons, fits)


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


def goalName(goal):
    """A bingo goal's name in a plan"""
    return re.sub(r"[^A-Z0-9]+", "_", goal.description.upper()).strip("_")


def bingoGoals(settings):
    """{name: goal} that a board with these settings can have"""
    from patches import bingo
    unfit = bingo.unfitGoals(settings)
    goals = [goal for goal in bingo.BINGO_GOALS if goal not in unfit] + [bingo.ClearGoal(dungeon, settings) for dungeon in bingo.DUNGEONS]
    return {goalName(goal): goal for goal in goals}


def poolChoices(pool):
    """The items whose number can be changed, those that are not in the pool too"""
    from locations.items import SWORD, SHIELD, POWER_BRACELET, FEATHER, PEGASUS_BOOTS, HOOKSHOT, BOW, BOMB, MAGIC_POWDER, MAGIC_ROD, BOOMERANG, FLIPPERS, SHOVEL, OCARINA, \
        TOADSTOOL, HEART_PIECE, HEART_CONTAINER, RED_TUNIC, BLUE_TUNIC, MEDICINE, SEASHELL, MAX_BOMBS_UPGRADE, MAX_ARROWS_UPGRADE, MAX_POWDER_UPGRADE, \
        RUPEES_20, RUPEES_50, RUPEES_100, RUPEES_200, RUPEES_500, MESSAGE, GEL
    more = (SWORD, SHIELD, POWER_BRACELET, FEATHER, PEGASUS_BOOTS, HOOKSHOT, BOW, BOMB, MAGIC_POWDER, MAGIC_ROD, BOOMERANG, FLIPPERS, SHOVEL, OCARINA, TOADSTOOL, HEART_PIECE,
            HEART_CONTAINER, RED_TUNIC, BLUE_TUNIC, MEDICINE, SEASHELL, MAX_BOMBS_UPGRADE, MAX_ARROWS_UPGRADE, MAX_POWDER_UPGRADE, RUPEES_20, RUPEES_50, RUPEES_100, RUPEES_200, RUPEES_500, MESSAGE, GEL)
    left_out = {SWORD, HEART_PIECE, HEART_CONTAINER, SEASHELL}  # (not in the pool: the settings are without them)
    more = [item for item in more if item not in left_out]
    return [item for item in dict.fromkeys([*pool, *more]) if not item.startswith(NO_CHANGE)]


def cleanText(text):
    """A hint text with only what the game can write (patches/font.py), and no word longer than a line"""
    from patches import font
    text = text.translate({0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"', 0x2013: "-", 0x2014: "-", 0x2026: "..."})
    text = re.sub(re.escape(font.NAME), font.NAME, text, flags=re.IGNORECASE)
    result = []
    for c in unicodedata.normalize("NFC", text):
        if not font.canWrite(c):
            c = "".join(d for d in unicodedata.normalize("NFKD", c) if font.canWrite(d)) or " "
        result.append(c)
    return " ".join(word[n:n + 16] for word in "".join(result).split() for n in range(0, len(word), 16))[:HINT_LENGTH].strip()
