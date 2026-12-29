"""The plando maker (www/plando.html): which places and items a seed has, what of its world can be chosen (planworld.py), and whether
a plan can be won.

A plan is for one world: its Seed (plan.py) decides the entrances, the dungeons' rooms and which pots hold something, as those
can be other ones in every seed. Only the items that the plan leaves open are rolled when the seed is made."""
import argparse
import base64
import io
import json
import random

import explorer
import itempool
from locations.items import *
from locations.keyLocation import KeyLocation
import planworld
from plan import Plan
from randomizer import COLLECTED_ITEMS, Randomizer, planRnd
from settings import Settings
from utils import ChoiceError, Error, _NAMES

DUNGEONS = ("Color Dungeon", "Tail Cave", "Bottle Grotto", "Key Cavern", "Angler's Tunnel", "Catfish's Maw", "Face Shrine", "Eagle's Tower", "Turtle Rock")
# The groups on the item sheet, and each item's picture (trackerData.py ICONS)
GROUPS = (
    ("Equipment", {
        SWORD: "sword", SHIELD: "shield", POWER_BRACELET: "bracelet", FEATHER: "feather", PEGASUS_BOOTS: "boots", HOOKSHOT: "hookshot", BOW: "bow",
        SILVER_ARROWS: "silverarrows", BOMB: "bomb", MAGIC_POWDER: "powder", MAGIC_ROD: "rod", BOOMERANG: "boomerang", FLIPPERS: "flippers", SHOVEL: "shovel",
        OCARINA: "ocarina", TOADSTOOL: "toadstool", ROOSTER: "rooster", BOWWOW: None, HAMMER: None}),
    ("Entrance keys", {TAIL_KEY: "tailkey", SLIME_KEY: "slimekey", ANGLER_KEY: "anglerkey", FACE_KEY: "facekey", BIRD_KEY: "birdkey", GOLD_LEAF: "leaf"}),
    ("Songs", {SONG1: "song1", SONG2: "song2", SONG3: "song3"}),
    ("Goal", {**{"INSTRUMENT%d" % n: "instrument%d" % n for n in range(1, 9)}, TRIFORCE_PIECE: "triforce", **{"BOSS_SOUL%d" % n: "bosssoul" for n in range(1, 9)}}),
    ("Trade items", {item: "trade%d" % n for n, item in enumerate((
        TRADING_ITEM_YOSHI_DOLL, TRADING_ITEM_RIBBON, TRADING_ITEM_DOG_FOOD, TRADING_ITEM_BANANAS, TRADING_ITEM_STICK, TRADING_ITEM_HONEYCOMB, TRADING_ITEM_PINEAPPLE,
        TRADING_ITEM_HIBISCUS, TRADING_ITEM_LETTER, TRADING_ITEM_BROOM, TRADING_ITEM_FISHING_HOOK, TRADING_ITEM_NECKLACE, TRADING_ITEM_SCALE, TRADING_ITEM_MAGNIFYING_GLASS), 1)}),
    ("Health and upgrades", {
        HEART_PIECE: "heartpiece", HEART_CONTAINER: "heartcontainer", RED_TUNIC: "redtunic", BLUE_TUNIC: "bluetunic", MEDICINE: "medicine", SEASHELL: "seashell",
        MAX_BOMBS_UPGRADE: "bomb", MAX_ARROWS_UPGRADE: "bow", MAX_POWDER_UPGRADE: "powder", WALLET: "wallet1"}),
)
DUNGEON_ITEMS = (("KEY", "Small Key", "smallkey"), ("KEYRING", "Key Ring", "smallkey"), ("NIGHTMARE_KEY", "Nightmare Key", "nightmarekey"), ("MAP", "Map", "map"),
                 ("COMPASS", "Compass", "compass"), ("STONE_BEAK", "Stone Beak", "beak"))
OTHER = "Rupees and the rest"


class PlanRandomizer(Randomizer):
    """The randomizer up to a plan's world. It makes no seed"""
    def __init__(self, short, seed, rom_filename, world=None):
        self.short, self.rom_filename = short, rom_filename
        self.choices = planworld.Choices(seed, world)
        self.settings = Settings()
        self.settings.loadShortString(short)
        self.settings.validate(quiet=True)
        self.args = argparse.Namespace(input_filename=rom_filename, planforce=False)
        self.seed, self.plan = seed, None
        self.rnd = planRnd(seed)
        self._makeWorld(self.args, self.settings, 0)
        self.spots = [(ii, ii.__dict__.get("OPTIONS")) for ii in self.made.iteminfo_list]
        self.items = {item: count for item, count in self.place({})._item_pool.items() if count > 0}

    def place(self, forced, rnd=None):
        """An item placer with the plan's items ({place: item}) in place"""
        for ii, options in self.spots:
            ii.item = ii.forced_item = None
            if options is None:
                ii.__dict__.pop("OPTIONS", None)
            else:
                ii.OPTIONS = options
        self.rnd = rnd or random.Random(0)
        self.plan = Plan(None)
        self.plan.forced_items = {place.upper(): item for place, item in forced.items()}
        return self._itemPlacer(self.settings, 0)


maker = None


def openWorld(short, seed, rom_filename, world="{}"):
    """The places and items for these settings, as JSON. seed: the plan's, or empty: a new one. Its world must have room for its items.
    world: what the plan chooses about it (planworld.Choices). Choices that don't fit the settings are left out ("lost"), and doors whose
    room is in another dungeon now ("gone": how many)"""
    global maker
    maker, problem, asked = None, None, seed
    world, lost, gone = json.loads(world), [], 0
    while seed and any(world.values()):
        try:
            maker = PlanRandomizer(short, seed, rom_filename, world)
            break
        except (Error, RuntimeError, ValueError, AssertionError) as e:
            if getattr(e, "gone", ()):
                gone += len(e.gone)
                world["doors"] = {name: kind for name, kind in world["doors"].items() if name not in e.gone}
                continue
            name = next(name for name in ("doors", "mix", "vanilla", "entrances", "minibosses", "bosses") if world.get(name))
            lost.append(name)
            problem, world = str(e), {**world, name: {}}
    if maker:
        return json.dumps({**_describe(maker, rom_filename, False), "world": world, "lost": lost, "gone": gone, "why": problem})
    for _ in range(30):
        seed = seed or "".join(random.SystemRandom().choice("BCDFGHJKLMNPQRSTVWXZ") for _ in range(8))
        try:
            maker = PlanRandomizer(short, seed, rom_filename)
            if seed == asked or maker.settings.logic == "nologic" or not _outOfReach(maker.place({}))[1]:
                break
            maker, problem, seed = None, "No seed with these settings can be won", None  # (a Dungeon chain without an item it needs)
        except (Error, RuntimeError, ValueError, AssertionError) as e:
            problem, seed = str(e), None
    if maker is None:
        return json.dumps({"error": problem or "No seed can be made with these settings"})
    return json.dumps({**_describe(maker, rom_filename, bool(asked) and maker.seed != asked), "world": {}, "lost": lost, "gone": gone, "why": problem})


def changeWorld(world):
    """Another choice about the world. JSON: {"error": why it does not fit} (then nothing changed), or its places and items"""
    global maker
    try:
        other = PlanRandomizer(maker.short, maker.seed, maker.rom_filename, json.loads(world))
        lost = _lostArea(other)
        if lost and not _lostArea(maker):
            return json.dumps({"error": "%s could not be reached any more" % lost})
        maker = other
    except (Error, RuntimeError, ValueError, AssertionError) as e:
        return json.dumps({"error": str(e) if isinstance(e, ChoiceError) else "That does not work with these settings"})
    return json.dumps(_places(maker))


def _lostArea(maker):
    """Where a place is that nobody gets to, with every item of the pool. None: there is no such place that matters"""
    if maker.settings.logic == "nologic":
        return None
    e = explorer.Explorer()
    for item, count in maker.items.items():
        e.addItem(item, count)
    e.visit(maker.made.start)
    reached = set(e.getAccessableLocations())
    if maker.settings.accessibility == "goal" and maker.made.windfish in reached:
        return None
    areas = [ii.metadata.area for place in maker.made.location_list if place not in reached for ii in place.items if not isinstance(ii, KeyLocation)]
    return max(sorted(set(areas)), key=areas.count) if areas else None


def _rom(rom_filename):
    from romTables import ROMWithTables
    with open(rom_filename, "rb") as f:
        return ROMWithTables(io.BytesIO(f.read()))


def _hasMap(settings):
    return settings.overworld in ("normal", "nodungeons")


def _describe(maker, rom_filename, other_world):
    import patches.bank3f
    import trackerData
    result, rom = _places(maker), _rom(rom_filename)
    picture = trackerData.overworldMap(rom) if _hasMap(maker.settings) else None
    bosses = trackerData.bosses(rom)
    patches.bank3f.addBank3F(rom)
    icons = trackerData.icons(rom)
    return {**result, "seed": maker.seed, "other": other_world, "icons": icons, "map": picture, "bossPictures": bosses, "dungeons": DUNGEONS}


def _places(maker):
    """What changes with the world: its places, items, and what can be chosen about it"""
    import patches.mapbar
    cells = patches.mapbar.checkCells(_rom(maker.rom_filename), maker.made) if _hasMap(maker.settings) else {}
    sets, checks = [], []
    for ii in maker.made.iteminfo_list:
        options = sorted(set(ii.getOptions()) & set(maker.items))
        if isinstance(ii, KeyLocation) or len(ii.getOptions()) < 2 or not options:
            continue
        if options not in sets:
            sets.append(options)
        dungeon = getattr(getattr(ii, "_location", None), "dungeon", None)
        checks.append({"id": ii.nameId, "name": ii.metadata.name, "area": DUNGEONS[dungeon] if dungeon is not None else ii.metadata.area,
                       "dungeon": dungeon, "cell": cells.get(ii) if dungeon is None else None, "fits": sets.index(options)})
    return {"checks": checks, "fits": sets, "items": _items(maker.items), "choices": _choices(maker)}


def _choices(maker):
    """What the World tab can offer with these settings. now: what is there without a choice, or None: that is random"""
    from entranceInfo import ENTRANCE_INFO
    from locations.pot import OVERWORLD_AREAS
    from trackerData import entranceName
    settings, setup = maker.settings, maker.made.world_setup
    there = range(9) if setup.dungeon_chain is None else [n for n in setup.dungeon_chain if isinstance(n, int)]
    there = [n for n in (1, 2, 3, 4, 5, 6, 7, 8, 0) if n in there]
    own_boss = bool(settings.heartcontainers)  # (the Color Dungeon's drops none: it stays where it is)
    minibosses = [{"id": "D%d" % n, "name": DUNGEONS[n]} for n in there if n]
    if 0 in there:
        minibosses += [{"id": "D0A", "name": "Color Dungeon, first"}, {"id": "D0B", "name": "Color Dungeon, second"}]
    if settings.overworld == "nodungeons":
        minibosses = []
    if settings.overworld in ("normal", "nodungeons"):
        minibosses += [{"id": "MOBLIN_CAVE", "name": "Moblin Cave"}, {"id": "ARMOS_TEMPLE", "name": "Southern Face Shrine"}]
    doors, places = planworld.entranceChoices(settings, setup.entrance_mapping or {})
    pool = set(setup.getEntrancePool(settings)) | set(setup.getEntrancePool(settings, connectorsOnly=True))
    area = lambda name: "" if settings.overworld == "dungeondive" else OVERWORLD_AREAS.get(ENTRANCE_INFO[name].room, "Koholint")
    has_doors = settings.overworld in ("normal", "dungeonchain")
    random_bosses, random_minibosses = settings.boss != "default", settings.miniboss != "default"
    keys = planworld.minibossKeys()
    for boss in minibosses:
        inside = boss["id"][0] == "D"
        boss["now"] = None if random_minibosses or settings.insane and inside else setup.miniboss_mapping[keys[boss["id"]]]
    return {
        "bosses": [{"id": "D%d" % n, "name": DUNGEONS[n], "now": None if random_bosses else planworld.BOSSES[setup.boss_mapping[n - 1]]} for n in there if n or not own_boss],
        "bossList": [{"id": name, "name": planworld.bossName(n), "once": n in planworld.ONLY_ONCE, "picture": n if n < 8 else None}
                     for n, name in enumerate(planworld.BOSSES) if n < 8 or not own_boss],
        "minibosses": minibosses,
        "minibossList": [{"id": name, "name": name.replace("_", " ").title()} for name in planworld.MINIBOSSES],
        "entrances": sorted(({"id": name, "name": entranceName(name), "area": area(name), "now": None if name in pool else setup.entrance_mapping[name].split(":")[0]} for name in doors), key=lambda door: door["name"]),
        "places": sorted(({"id": name, "name": entranceName(name)} for name in places), key=lambda place: place["name"]),
        "oneWay": not setup.keep_two_way, "shared": not setup.one_on_one,
        "doorDungeons": there if has_doors else [],
        "ways": _doorwayPlaces(there) if has_doors else {},
        "crossed": sorted(setup.doors.links) if setup.doors else [],
        "changing": sorted(setup.doors.kinds) if setup.doors else [],
        "doorsRandom": bool(settings.doorrando), "crossedOn": bool(settings.crossdoors), "mixAlone": settings.crossdoors == "contained",
        "keys": settings.dungeon_keys != "removed", "bossDoor": settings.nightmare_keys != "removed",
    }


_side_view = None  # rooms that are on no map here


def _floors(number):
    """A dungeon as this world has it: [({room: (x, y)}, its width and height in rooms, [(doorway, x, y)])], in rooms from its top left"""
    global _side_view
    import doorrando
    doors = maker.made.world_setup.doors or doorrando.Doors({}, {})
    if _side_view is None:
        import patches.zoommap
        _side_view = patches.zoommap._underground(_rom(maker.rom_filename)) | {room for module in doorrando.DUNGEONS.values() for passage, *_ in module.STAIRS for room in passage or ()}
    layout = {room: (n % 8, n // 8) for n, room in enumerate(doors.layouts[number]) if room} if number in doors.links else doorrando.layoutOf(number)
    layout = {room: cell for room, cell in layout.items() if room not in _side_view}
    floors = []
    for floor in range(max(y for _, y in layout.values()) // 8 + 1):
        here = {room: (x, y - floor * 8) for room, (x, y) in layout.items() if y // 8 == floor}
        if not here:
            continue
        left, top = min(x for x, _ in here.values()), min(y for _, y in here.values())
        here = {room: (x - left, y - top) for room, (x, y) in here.items()}
        ways = []
        for (a, b), (home, n) in doorrando.WHERE.items():
            if a not in here or not doors.isThere(home, n):
                continue
            (x, y), (way, at) = here[a], doorrando.DOORWAYS[home][n][2:4]
            ways.append(((a, b), *((x + 1, y + (at + 1) / 8) if way == "h" else (x + (at + 1) / 10, y + 1))))
        floors.append((here, max(x for x, _ in here.values()) + 1, max(y for _, y in here.values()) + 1, ways))
    return floors


def _doorwayPlaces(dungeons):
    """{doorway: [its dungeon, where it is on the map, in words]}"""
    result = {}
    for number in dungeons:
        floors = _floors(number)
        for floor, (_, width, height, ways) in enumerate(floors, 1):
            for (a, b), x, y in ways:
                across, down = min(2, int(x / width * 3)), min(2, int(y / height * 3))
                words = " ".join(word for word in (("top", "", "bottom")[down], ("left", "", "right")[across]) if word) or "middle"
                result["D%d-%03X-%03X" % (number, a, b)] = [number, "%s doorway" % words + (", floor %d" % floor if len(floors) > 1 else "")]
    return result


def dungeonMap(number):
    """Its floors as JSON, with a picture and the doorways that can be chosen, in % of it"""
    import doorrando
    import mapexport
    import PIL.Image
    doors = maker.made.world_setup.doors or doorrando.Doors({}, {})
    rooms = mapexport.MapExport(_rom(maker.rom_filename), entities=False)
    floors = []
    for here, width, height, ways in _floors(number):
        image = PIL.Image.new("RGB", (width * 80, height * 64))
        for room, (x, y) in here.items():
            image.paste(rooms.buildRoom(room).resize((80, 64), PIL.Image.BOX), (x * 80, y * 64))
        data = io.BytesIO()
        image.save(data, "PNG")
        floors.append({"picture": base64.b64encode(data.getvalue()).decode(), "doors": [
            {"id": "D%d-%03X-%03X" % (number, *way), "x": round(x / width * 100, 2), "y": round(y / height * 100, 2),
             "bomb": doorrando.HOME[way[0]] not in doors.links or way not in getattr(doorrando.DUNGEONS[doorrando.HOME[way[0]]], "NO_BOMB_WALL", ())} for way, x, y in ways]})
    return json.dumps({"dungeon": number, "floors": floors, "locks": doors.locks(number) if number in doors.kinds else doorrando.Doors.original().locks(number),
                       "blocks": doorrando.OTHER_LOCKS[number] if number not in doors.links else doors.lockRooms(number)[1]})


def _items(pool):
    """[{id, name, group, icon, count, dungeon}] in the order of the item sheet"""
    result, seen = [], set()
    def add(item, name, group, icon, dungeon=None):
        if item in pool and item not in seen:
            seen.add(item)
            result.append({"id": item, "name": name, "group": group, "icon": icon, "count": pool[item], "dungeon": dungeon})
    for group, items in GROUPS:
        for item, icon in items.items():
            add(item, _NAMES.get(item, item.replace("_", " ").capitalize()), group, icon)
    for n in (1, 2, 3, 4, 5, 6, 7, 8, 0):
        for item, name, icon in DUNGEON_ITEMS:
            add("%s%d" % (item, n), name, DUNGEONS[n], icon, n)
    for item in sorted(pool, key=lambda i: (not i.startswith("RUPEES"), len(i), i)):
        icon = "rupee" if item.startswith("RUPEES") else "rupoor" if item.startswith("RUPOOR") else {
            ARROWS_10: "bow", SINGLE_ARROW: "bow", BOMBS_10: "bomb", POWDER_10: "powder", HEARTS_3: "heartpiece"}.get(item)
        name = {MESSAGE: "A message", GEL: "A Zol"}.get(item) or _NAMES.get(item) or item.replace("_", " ").capitalize()
        add(item, name, OTHER, icon)
    return result


ROLLS, STEP = 24, 3  # how often the open items are placed until it works (hard plans need many), and how many of these at once


def check(forced, thorough=False, start=None):
    """Can the plan {place: item} be won? JSON: {"ok"}, or {"ok": False, "text", "places": the ones in the way}.
    Quick: with every item that is still open in hand, is anything out of reach? thorough: it places the open items for real.
    start: only some rolls, from this one on. "again": which one comes next, as it did not work yet"""
    forced = json.loads(forced) if isinstance(forced, str) else forced
    try:
        placer = maker.place(forced)
    except (Error, RuntimeError) as e:
        return json.dumps({"ok": False, "text": str(e), "places": []})
    if maker.settings.logic == "nologic":
        return json.dumps({"ok": True, "text": "No logic: nothing is checked"})
    out, missing = _outOfReach(placer)
    if missing:
        return json.dumps(_blame(forced, placer, out))
    stuck = _stuck(placer)
    if stuck:
        return json.dumps(stuck)
    if thorough:
        for n in range(ROLLS) if start is None else range(start, start + STEP):
            try:
                maker.place(forced, random.Random(n)).run(maker.rnd)
                break
            except (Error, RuntimeError):
                continue
        else:
            if start is not None and start + STEP < ROLLS:
                return json.dumps({"ok": True, "again": start + STEP})
            return json.dumps({"ok": False, "text": "Too few places are left open early on for the items you need.", "places": []})
    return json.dumps({"ok": True})


def _outOfReach(placer, more=()):
    """(the plan's places Link never gets to, whether that makes the seed impossible to finish)"""
    e = explorer.Explorer()
    for item, count in placer._item_pool.items():
        if count > 0:
            e.addItem(item, count)
    for item in more:
        e.addItem(item, 1)
    e.visit(maker.made.start)
    reached = set(e.getAccessableLocations())
    out = [ii for loc in maker.made.location_list if loc not in reached for ii in loc.items if ii.forced_item is not None]
    if maker.settings.accessibility == "goal":
        return out, maker.made.windfish not in reached
    return out, any(loc not in reached for loc in maker.made.check_locations)


def _name(ii):
    return "%s (%s)" % (_NAMES.get(ii.forced_item, ii.forced_item), ii.metadata.name)


def _stuck(placer):
    """No open place is in reach from the start with what the plan has there: what the randomizer places comes too late"""
    e = explorer.Explorer()
    e.visit(maker.made.start)
    reached = e.getAccessableLocations()
    open_spots = set(placer._spots)
    if not open_spots or any(ii in open_spots for loc in reached for ii in loc.items) or set(maker.made.check_locations) <= set(reached):
        return None
    ours = [ii for loc in reached for ii in loc.items if ii.forced_item is not None]
    if not ours:
        return None
    text = "%s is all you can reach at first, and it opens nothing new." % _name(ours[0]) if len(ours) == 1 else \
        "You get stuck early: the first %d places you can reach open nothing new." % len(ours)
    return {"ok": False, "text": text, "places": [ii.nameId for ii in ours]}


def _blame(forced, placer, out):
    single = [ii for ii in out if not _outOfReach(placer, [ii.forced_item])[1]]
    if single:  # with this one in hand all is well
        ii = single[0]
        return {"ok": False, "text": "%s is behind something that needs it." % _name(ii), "places": [ii.nameId]}
    # Some block each other: leave out the ones that make no difference
    blocking = [ii for ii in out if ii.forced_item not in COLLECTED_ITEMS]
    if _outOfReach(placer, [ii.forced_item for ii in out])[1]:
        return {"ok": False, "text": "An item you need is gone: something you placed took its spot." if forced else "This world needs an item that is not in it. Change what you chose.", "places": []}
    for ii in list(blocking):
        rest = [other for other in blocking if other is not ii]
        if not _outOfReach(placer, [other.forced_item for other in rest])[1]:
            blocking = rest
    if len(blocking) > 3 or not blocking:
        return {"ok": False, "text": "Items you placed are behind things that need them.", "places": [ii.nameId for ii in blocking]}
    return {"ok": False, "text": "%s are each behind something that needs another." % " and ".join(_name(ii) for ii in blocking), "places": [ii.nameId for ii in blocking]}
