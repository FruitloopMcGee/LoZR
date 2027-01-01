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
import ownrooms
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
        OCARINA: "ocarina", TOADSTOOL: "toadstool", ROOSTER: "rooster", SOMARIA: "somaria", ICE_ROD: "icerod", SEA_RAFT: "raft", BOWWOW: None, HAMMER: None}),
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
        self.plan.item_pool = {item: int(count) for item, count in self.choices.pool.items()}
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
                for some in ("doors", "shut"):
                    world[some] = {name: kind for name, kind in world.get(some, {}).items() if name not in e.gone}
                continue
            name = next((name for name in ("shut", "doors", "rooms", "mix", "vanilla", "entrances", "caves", "bingo", "prices", "hints", "pool", "minibosses", "bosses") if world.get(name)), None)
            if name is None:
                break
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
        rooms = [ownrooms.nameOf(room) for room in getattr(e, "rooms", ())]
        ownrooms.use(*maker.choices.ownRooms())  # (as they were)
        return json.dumps({"error": str(e) if isinstance(e, ChoiceError) else "That does not work with these settings", "rooms": rooms})
    return json.dumps(_places(maker))


def _takenOut(maker):
    """{item: how many the plan took out of the pool}"""
    return {item: -count for item, count in maker.choices.pool.items() if count < 0}


def _lostArea(maker):
    """Where a place is that nobody gets to, with every item of the pool, and those that the plan took out: they can still be placed.
    None: there is no such place that matters"""
    if maker.settings.logic == "nologic":
        return None
    e = explorer.Explorer()
    for item, count in maker.items.items():
        e.addItem(item, count)
    for item, count in _takenOut(maker).items():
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
        options = sorted(set(ii.getOptions()) & (set(maker.items) | set(_takenOut(maker))))
        if isinstance(ii, KeyLocation) or len(ii.getOptions()) < 2 or not options:
            continue
        if options not in sets:
            sets.append(options)
        dungeon = getattr(getattr(ii, "_location", None), "dungeon", None)
        checks.append({"id": ii.nameId, "name": ii.metadata.name, "area": DUNGEONS[dungeon] if dungeon is not None else ii.metadata.area,
                       "dungeon": dungeon, "cell": cells.get(ii) if dungeon is None else None, "fits": sets.index(options)})
    return {"checks": checks, "fits": sets, "items": _items({**dict.fromkeys(_takenOut(maker), 0), **maker.items}), "choices": _choices(maker)}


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
        "crossed": list(setup.doors.crossed) if setup.doors else [],
        "changing": sorted(setup.doors.kinds) if setup.doors else [],
        "doorsRandom": bool(settings.doorrando), "crossedOn": bool(settings.crossdoors), "mixAlone": settings.crossdoors == "contained",
        "canBuild": settings.crossdoors == "contained" and not settings.dungeonfloors, "built": sorted({int(name[1]) for name in maker.choices.rooms}),
        "shutRooms": _shutRooms(setup.doors, there, bool(settings.doorrando)) if has_doors else {},
        **_moreChoices(settings, setup),
        "keys": settings.dungeon_keys != "removed", "bossDoor": settings.nightmare_keys != "removed",
    }


def _shutRooms(doors, dungeons, settings_random=False):
    """{room that can shut: [its dungeon, does it?]}. None instead of an answer: that is random"""
    import doorrando
    doors, result = doors or doorrando.Doors({}, {}), {}
    for home, rooms in doorrando.KILL_ROOMS.items():
        for room in rooms if home in dungeons else ():
            number = doors.now(home, room)
            if room not in doors.fights:
                result["D%d-%03X" % (number, room)] = [number, None if settings_random and home in doors.kinds else room in doorrando.ORIGINAL_KILL_ROOMS[home]]
    return result


def _moreChoices(settings, setup):
    """Prices, bombable caves, the bingo board and hint texts"""
    from checkMetadata import checkMetadataTable
    from locations.pot import OVERWORLD_AREAS
    from patches import bombcaves, shop
    from trackerData import entranceName
    import doorrando
    outside = settings.overworld in ("normal", "nodungeons")
    prices = []
    if outside:
        now = setup.shop_prices or {}
        for room in shop.SHOP_ROOMS if settings.shopsanity != "" else shop.SHOP_ROOMS[:1]:
            for n in (0, 1):
                normal = None if settings.shopprices else now.get(room, [200, 980] if settings.shopsanity == "" else [100, 200])[n]
                prices.append({"id": "%03X-%d" % (room, n + 1), "name": "%s, %s item" % (shop.SHOP_NAMES[room], ("first", "second")[n]), "now": normal, "most": 999})
        prices.append({"id": "TRACY", "name": "Crazy Tracy's medicine", "now": None if settings.shopprices else setup.medicine_price or shop.VANILLA_MEDICINE_PRICE, "most": 99})
    caves = [{"id": name, "name": entranceName(name), "area": OVERWORLD_AREAS.get(bombcaves.CAVES[name][0], "Koholint"),
              "now": None if settings.bombcaves else name in (bombcaves.GAME if setup.bomb_caves is None else setup.bomb_caves)} for name in bombcaves.CAVES] if outside else []
    board = settings.overworld == "normal" and bool(setup.bingo_goals)
    goals = sorted(({"id": name, "name": goal.description.format(**_NAMES)} for name, goal in planworld.bingoGoals(settings).items()), key=lambda goal: goal["name"]) if board else []
    hints, there = [], range(9) if setup.dungeon_chain is None else setup.dungeon_chain
    for number, where in planworld.HINTS.items():
        if isinstance(where, str):
            name, area = where, "Library"
            if not outside:
                continue
        else:
            first = checkMetadataTable["0x%03X-Owl" % where[0]]
            name = " and ".join(checkMetadataTable["0x%03X-Owl" % room].name for room in where) if len(where) < 3 else "All its owls"
            area = first.area
            if where[0] < 0x100 and not outside:
                continue
            if where[0] >= 0x100:
                home = DUNGEONS.index(first.area)
                if home not in there or settings.overworld == "nodungeons":
                    continue
                area = DUNGEONS[setup.doors.rooms.get(where[0], home) if setup.doors else home]
        hints.append({"id": "%03X" % number, "name": name, "area": area})
    return {"prices": prices, "caves": sorted(caves, key=lambda cave: cave["name"]), "goals": goals, "hints": hints, "hintLength": planworld.HINT_LENGTH}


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


def _wayName(number, a, b):
    """A doorway, as a plan has it"""
    return "D%d-%s-%s" % (number, ownrooms.nameOf(a), ownrooms.otherName(b))


def _doorwayPlaces(dungeons):
    """{doorway, or room: [its dungeon, where it is on the map, in words]}"""
    result = {}
    def words(x, y, width, height):
        down, across = ("top", "", "bottom")[min(2, int(y / height * 3))], ("left", "", "right")[min(2, int(x / width * 3))]
        return " ".join(word for word in (down, across) if word) or "middle"
    for number in dungeons:
        floors = _floors(number)
        for floor, (here, width, height, ways) in enumerate(floors, 1):
            end = ", floor %d" % floor if len(floors) > 1 else ""
            for (a, b), x, y in ways:
                result[_wayName(number, a, b)] = [number, "%s doorway" % words(x, y, width, height) + end]
            for room, (x, y) in here.items():
                result["D%d-%s" % (number, ownrooms.nameOf(room))] = [number, "%s room" % words(x + .5, y + .5, width, height) + end]
    return result


def _leads(maker):
    """(the picker's logic of the mixed dungeons, which they are)"""
    import logic.doors
    setup = maker.made.world_setup
    dungeons = setup.doors.crossed
    return logic.doors.keysFit(maker.settings, setup), dungeons


def kit():
    with ownrooms.using(()):
        return _kit()


def _kit():
    """The dungeon builder's rooms, as JSON: pieces (rooms that stay together) with their doorways ({side: its place there}), how many
    stairs, places for any item and key blocks they have, can they be copied (ownrooms.py), and a picture with all rooms, 80x64 each, cols in a row, in this order"""
    import crossed
    import mapexport
    import PIL.Image
    from checkMetadata import checkMetadataTable
    fits, dungeons = _leads(maker)
    leads, p = fits.leads(dungeons), crossed.pieces(dungeons, True)
    ends, names = [end[1] for end in p.ends], {}
    for check, metadata in checkMetadataTable.items():
        if check.startswith("0x") and "-" not in check:
            names.setdefault(int(check[2:5], 16), []).append(metadata.name)
    pieces, order = [], []
    for block, rooms in enumerate(p.blocks):
        if block in p.dealt:
            continue
        part, order = p.part[block], order + list(rooms)
        pieces.append({
            "id": "%03X" % next(iter(rooms)), "home": p.home[next(iter(rooms))], "rooms": [["%03X" % room, *place, p.doors[room]] for room, place in rooms.items()],
            "stairs": sum(ends.count(room) for room in rooms), "spot": p.by_stairs[block], "stays": p.fixed.get(part), "entrance": any(room in p.entrances for room in rooms),
            "part": part if sum(other not in p.dealt for other in p.parts[part]) > 1 else None, "free": sum(leads.free_in.get(room, 0) for room in rooms),
            "copy": len(rooms) == 1 and next(iter(rooms)) in ownrooms.COPIES, "locks": sum(room in p.lock_rooms for room in rooms), "names": [name for room in rooms for name in names.get(room, ())]})
    export, cols = mapexport.MapExport(_rom(maker.rom_filename), entities=False), 20
    sheet = PIL.Image.new("RGB", (cols * 80, -(-len(order) // cols) * 64))
    for n, room in enumerate(order):
        sheet.paste(export.buildRoom(room).resize((80, 64), PIL.Image.BOX), (n % cols * 80, n // cols * 64))
    data = io.BytesIO()
    sheet.save(data, "PNG")
    return json.dumps({"pieces": pieces, "order": ["%03X" % room for room in order], "cols": cols, "sheet": base64.b64encode(data.getvalue()).decode(),
                       "own": leads.others, "keys": "dungeon_keys" in leads.stay})


TILE_ORDER = (*range(0x21, 0x2D), 0x03, *range(0x35, 0x3D), 0x43, 0x44, 0x8C, 0x08, 0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x0F, 0xDF, 0x01, 0xAE, 0xAF, 0xB0, 0x0E, 0x1B, 0x06, 0xD4, 0xCF, 0xD0,
              0xD1, 0xD2, 0x20, 0xA6, 0xA7, 0xA9, 0x4F, 0xC0, 0xAB, 0xAC, 0xA0, 0x02, 0x55, 0xC3, 0xEB, 0xED, 0xEF, 0xF1, 0xF2, 0xF4, *range(0xF6, 0xFF), 0xD5, 0xD6, 0x66, 0xD8, 0x99, 0x90, 0xC5, 0xC6, 0x86, 0x87, 0xCE, 0x5F, 0x52, 0x58, 0x7D, 0x7F, 0x05, 0x4E, 0xCD, 0xD3, *range(0xE6, 0xEA), 0x7C, 0xEA, 0xF3, 0x8A, 0x75, 0x76, 0x77, 0x50, 0x70, 0x71, *range(0x93, 0x97), *range(0x62, 0x66), *range(0x80, 0x86), *range(0x6A, 0x70), 0x72, 0x73, 0x78, 0x79, *range(0xC7, 0xCB), 0x8D, 0x8B, 0x59, 0xDA, 0x97, 0x7E, 0x7A)  # what the room builder shows: roomdraw.TILES, and exits
ENEMY_BOX = 40  # its pictures: the enemy's cell starts at 12, 12


def roomKit():
    """What rooms can be drawn with, as JSON: a picture with a row for each look (1-8) and these tiles in it, 16x16 each, and one with the enemies"""
    import PIL.Image
    import roomdraw
    import patches.roompieces
    import patches.roomrules
    import roomrules
    import trackerData
    from roomInfo import RoomInfo
    rom = _drawingRom()
    objects, all_colors, _ = patches.roomrules.drawnLists(rom)
    palettes, png = trackerData._palettes(rom), lambda image: base64.b64encode(_png(image)).decode()
    sheet = PIL.Image.new("RGB", (len(TILE_ORDER) * 16, 8 * 16))
    for look in range(1, 9):
        import doorrando
        info = RoomInfo(rom, next(iter(doorrando.layoutOf(look))), look - 1, False)
        export = mapexportOf(rom)
        attributes = all_colors[look - 1]
        for n, tile in enumerate(TILE_ORDER):
            info.main_tileset_id = roomdraw.DICE_TILESET if tile in roomdraw.DICE or tile in roomdraw.TARGETS else \
                roomdraw.OWN_TILESET if tile in (roomdraw.CRYSTAL, roomdraw.MARK, roomdraw.BUTTON, roomdraw.LEVER, *roomdraw.LATER) else 0
            tiles = info.getTileset(roomdraw.ANIMATED.get(roomdraw.GROUPS.get(tile), 0x04))
            for part in range(4):
                number = objects[tile * 4 + part]
                export.drawSubtile(sheet, n * 16 + part % 2 * 8, (look - 1) * 16 + part // 2 * 8, patches.roompieces.tileAt(number, look - 1) if patches.roompieces.isPiece(tile) else tiles[number], attributes[tile * 4 + part], info.palette_addr)
            _drawOurs(rom, sheet, n * 16, (look - 1) * 16, tile)
    enemies, pictures = [], PIL.Image.new("RGBA", (len(roomdraw.ENEMIES) * ENEMY_BOX, ENEMY_BOX))
    for n, (enemy, (name, requirement, sprites)) in enumerate(roomdraw.ENEMIES.items()):
        slots = {slot: max(values) for slot, values in roomdraw.spritesOf(enemy).items()}
        for x, y, tile, attribute in sprites:
            data = trackerData._sheet(rom, slots.get(tile - 0x40 >> 4, 0xFF))[tile % 16 * 16:][:32]
            for row in range(16):
                low, high = data[(15 - row if attribute & 0x40 else row) * 2:][:2]
                for column in range(8):
                    bit = column if attribute & 0x20 else 7 - column
                    color = low >> bit & 1 | (high >> bit & 1) << 1
                    if color and 0 <= x + 12 + column < ENEMY_BOX and 0 <= y + 12 + row < ENEMY_BOX:
                        pictures.putpixel((n * ENEMY_BOX + x + 12 + column, y + 12 + row), (*palettes[attribute & 7][color], 255))
        enemies.append({"id": "%02X" % enemy, "name": name, "beat": requirement is not None, "sheets": {slot: sorted(values) for slot, values in roomdraw.spritesOf(enemy).items()}})
    return json.dumps({"tiles": ["%02X" % tile for tile in TILE_ORDER], "sheet": png(sheet), "enemies": enemies, "pictures": png(pictures), "box": ENEMY_BOX,
                       "groups": {"%02X" % tile: group for tile, group in roomdraw.GROUPS.items()}, "looks": roomdraw.LOOKS, "most": roomdraw.MOST_ENEMIES, "rules": roomrules.MOST, "cells": roomrules.MOST_CELLS, "screens": roomdraw.MOST_SCREENS, "clear": sorted(roomdraw.SEEN_THROUGH), "camera": True, "many": roomrules.MANY})


def _drawnPicture(part):
    """part: a screen of a drawn room (roomdraw.Screen)"""
    import doorrando
    import roomdraw
    import patches.roompieces
    import patches.roomrules
    import PIL.Image
    from patches import doors
    from roomEditor import INDOOR_MACROS
    from roomInfo import RoomInfo
    drawing, tiles = part.drawing, list(part.tiles)
    for side, at in part.exits.items():
        x, y = {"N": (at, 0), "S": (at, 7), "W": (0, at), "E": (9, at)}[side]
        for dx, dy, tile in INDOOR_MACROS[doors.OBJECTS["shutter" if side in part.only_in else doors.OPEN] + "NSWE".index(side)]:
            tiles[x + dx + (y + dy) * 10] = tile
    rom = _drawingRom()
    export = mapexportOf(rom)
    info = RoomInfo(rom, next(iter(doorrando.layoutOf(drawing.look))), drawing.look - 1, False)
    info.main_tileset_id = drawing.tileset()
    objects, all_colors, _ = patches.roomrules.drawnLists(rom)
    parts, attributes = info.getTileset(drawing.animation()), all_colors[drawing.look - 1]
    image = PIL.Image.new("RGB", (160, 128))
    for n, tile in enumerate(tiles):
        for part in range(4):
            number = objects[tile * 4 + part]
            export.drawSubtile(image, n % 10 * 16 + part % 2 * 8, n // 10 * 16 + part // 2 * 8, patches.roompieces.tileAt(number, drawing.look - 1) if patches.roompieces.isPiece(tile) else parts[number], attributes[tile * 4 + part], info.palette_addr)
        _drawOurs(rom, image, n % 10 * 16, n // 10 * 16, tile)
    return image


GEM_COLORS = (255, 255, 139), (156, 123, 164), (57, 24, 82), (0, 0, 0)


def _drawOurs(rom, image, x, y, tile):
    """What isn't in the game's tiles, or has colors of its own: ice, warp tiles, and the gem and the statue on top"""
    import roomdraw
    from patches import pieceart
    for row, line in enumerate(pieceart.ownPicture(rom, tile)):
        for column, color in enumerate(line):
            if color:
                image.putpixel((x + column, y + row), tuple(c * 8 | c >> 2 for c in color))
    for picture, left, colors, tiles in ((roomdraw.ICE_PICTURE, 0, [tuple(c * 8 | c >> 2 for c in color) for color in roomdraw.ICE_COLORS], (roomdraw.ICE, roomdraw.ICE_GEM)),
                                         (roomdraw.GEM_PICTURE, 4, GEM_COLORS, (roomdraw.GEM, roomdraw.ICE_GEM))):
        for row, line in enumerate(picture if tile in tiles else ()):
            for column, color in enumerate(line):
                if color != ".":
                    image.putpixel((x + left + column, y + row), colors[int(color)])


def _drawingRom():
    """The ROM with what only drawn rooms have (patches/roomrules.py)"""
    import patches.freecamera
    import patches.roompieces
    import patches.roomrules
    rom = _rom(maker.rom_filename)
    patches.freecamera.expandRom(rom)
    patches.roomrules.addObjects(rom)
    patches.roompieces.addArt(rom)
    return rom


def mapexportOf(rom):
    import mapexport
    return mapexport.MapExport(rom, entities=False)


def _png(image):
    data = io.BytesIO()
    image.save(data, "PNG")
    return data.getvalue()


def roomCheck(text):
    """Does this drawn room work? JSON: {"problem", "cells"}, or what Link needs: {"ways": [[from a side, to: a side or "chest", [the items of each way]]]}"""
    import logic.requirements
    import roomdraw
    try:
        drawing = roomdraw.Drawing(text)
        drawing.check()
    except roomdraw.Problem as e:
        return json.dumps({"problem": str(e), "cells": e.cells})
    ways = []
    for start in drawing.exits:
        for end in (*drawing.exits, "chest"):
            if end == start or end in drawing.only_in or end == "chest" and drawing.chest is None:
                continue
            sets = drawing.takes(start, end)
            ways.append([start, end, None if sets is None else [[_needName(item) for item in sorted(some, key=lambda item: roomdraw.ITEMS.index(item) if item in roomdraw.ITEMS else 9)] for some in sets]])
    solving = roomdraw.solving(drawing, logic.requirements.RequirementsSettings(maker.settings)) if drawing.trigger and not drawing.rules else None
    lacks = [" and ".join("the " + _NAMES[item] for item in sorted(some)) for some in drawing.lacks(frozenset(NEW_ITEMS))]
    return json.dumps({"ways": ways, "lacks": " or ".join(lacks), "solving": [_NAMES.get(item, item) for item in _anyOf(solving)]})


def _needName(item):
    import roomrules
    if item == roomrules.FIRE:
        return "%s or %s" % (_NAMES.get("MAGIC_POWDER", "powder"), _NAMES.get("MAGIC_ROD", "the Magic Rod"))
    if item == roomrules.PULL:
        return _NAMES.get("POWER_BRACELET", "the Power Bracelet")
    if item == "SWORD":
        return "a sword"
    if item.startswith(roomrules.FIGHT):
        return "a way to beat the enemies" + (" of rule %s" % item[len(roomrules.FIGHT):] if item != roomrules.FIGHT + "0" else "")
    return _NAMES.get(item, item)


def _anyOf(requirement):
    """The items that are each enough for it, [] if it is not that simple, or nothing is needed"""
    from logic.requirements import OR
    if isinstance(requirement, str):
        return [requirement]
    return list(requirement._OR__items) if isinstance(requirement, OR) and not list(requirement._children()) else []


def _cells(cells, number):
    import crossed
    p = crossed.pieces(maker.made.world_setup.doors.crossed, True)
    return {"D%d-%d%d" % (number, x, y): ownrooms.nameOf(room) for (x, y), room in cells.items() if p.block[room] not in p.dealt}


def dungeonRooms(number):
    """Where a mixed dungeon has its rooms now, as Room lines in a plan: {"D2-37": "136"}"""
    layout = maker.made.world_setup.doors.layouts[number][:64]
    return json.dumps({"cells": _cells({(n % 8, n // 8): room for n, room in enumerate(layout) if room}, number)})


def fillDungeon(number, rooms, size, drawings="{}"):
    """Goes on from these rooms, to about size rooms: {"cells"} as dungeonRooms, or {"error"}"""
    choices = planworld.Choices(maker.seed, {"rooms": {**{name: room for name, room in maker.choices.rooms.items() if name[1] != str(number)}, **json.loads(rooms)}, "drawings": {**maker.choices.drawings, **json.loads(drawings)}})
    try:
        with ownrooms.using(*choices.ownRooms()):
            return json.dumps(_fill(number, choices.rooms, size))
    except ChoiceError as e:
        return json.dumps({"error": str(e), "rooms": []})


def _fill(number, rooms, size):
    import crossed
    import doorrando
    fits, dungeons = _leads(maker)
    try:
        builds = {}
        for name, room in rooms.items():
            builds.setdefault(int(name[1]), crossed.Build({}, name[1] != str(number), size if name[1] == str(number) else None)).cells[int(name[3]), int(name[4])] = ownrooms.numberOf(room)
        doorrando.checkBuilds(builds, dungeons)
        doors = doorrando.pick(random.Random(), maker.settings, list(dungeons), fits, builds)
    except (Error, RuntimeError, ValueError, AssertionError) as e:
        return {"error": str(e) if isinstance(e, ChoiceError) else "The maker found no way to go on from these rooms", "rooms": [ownrooms.nameOf(room) for room in getattr(e, "rooms", ())]}
    return {"cells": _cells(next(plan for plan in doors.plans if plan.number == number).cells, number)}


def _picture(rooms, room):
    """A room 80x64, drawn ones as well. rooms: a MapExport"""
    import PIL.Image
    drawing = ownrooms.drawingAt(room)
    picture = _drawnPicture(drawing.parts()[ownrooms.screenOf(ownrooms.nameOf(room))]) if drawing else rooms.buildRoom(ownrooms.looksLike(room))
    return picture.resize((80, 64), PIL.Image.BOX)


def dungeonMap(number):
    """Its floors as JSON, with a picture and the doorways that can be chosen, in % of it"""
    import doorrando
    import mapexport
    import PIL.Image
    doors = maker.made.world_setup.doors or doorrando.Doors({}, {})
    rooms = mapexport.MapExport(_rom(maker.rom_filename), entities=False)
    floors = []
    shut = _shutRooms(maker.made.world_setup.doors, [number, *doors.links])
    for here, width, height, ways in _floors(number):
        image = PIL.Image.new("RGB", (width * 80, height * 64))
        for room, (x, y) in here.items():
            image.paste(_picture(rooms, room), (x * 80, y * 64))
        data = io.BytesIO()
        image.save(data, "PNG")
        floors.append({"picture": base64.b64encode(data.getvalue()).decode(), "doors": [
            {"id": _wayName(number, *way), "x": round(x / width * 100, 2), "y": round(y / height * 100, 2),
             "bomb": doors.canBomb(*way)} for way, x, y in ways],
            "rooms": [{"id": name, "x": round((here[room][0] + .5) / width * 100, 2), "y": round((here[room][1] + .5) / height * 100, 2)}
                      for name, room in ((name, int(name[3:], 16)) for name in shut) if room in here and name.startswith("D%d" % number)]})
    return json.dumps({"dungeon": number, "floors": floors, "locks": doors.locks(number) if number in doors.kinds else doorrando.Doors.original().locks(number),
                       "blocks": doorrando.OTHER_LOCKS[number] if number not in doors.links else doors.lockRooms(number)[1]})


def _items(pool):
    """[{id, name, group, icon, count, dungeon, change}] in the order of the item sheet. change: its number can be chosen. Those that are not
    in the pool, but can be, have count 0"""
    result, seen, change = [], set(), planworld.poolChoices(pool)
    pool = {**dict.fromkeys(change, 0), **pool}
    def add(item, name, group, icon, dungeon=None):
        if item in pool and item not in seen:
            seen.add(item)
            result.append({"id": item, "name": name, "group": group, "icon": icon, "count": pool[item], "dungeon": dungeon, "change": item in change})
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
    """_check, and "refuse": no seed should be made like this. The plan took items out of the pool, so it has to place those that are needed"""
    result = json.loads(_check(json.loads(forced) if isinstance(forced, str) else forced, thorough, start))
    if not result["ok"] and _takenOut(maker):
        result["refuse"] = True
    return json.dumps(result)


def _check(forced, thorough, start):
    """Can the plan {place: item} be won? JSON: {"ok"}, or {"ok": False, "text", "places": the ones in the way}.
    Quick: with every item that is still open in hand, is anything out of reach? thorough: it places the open items for real.
    start: only some rolls, from this one on. "again": which one comes next, as it did not work yet"""
    try:
        placer = maker.place(forced)
    except (Error, RuntimeError) as e:
        return json.dumps({"ok": False, "text": str(e), "places": []})
    if maker.settings.logic == "nologic":
        return json.dumps({"ok": True, "text": "No logic: nothing is checked"})
    out, missing = _outOfReach(placer)
    if missing:
        absent = [item for item in _takenOut(maker) if item not in forced.values() and not placer._item_pool.get(item, 0)]
        if absent and not _outOfReach(placer, absent)[1]:
            needed = [item for item in absent if _outOfReach(placer, [other for other in absent if other != item])[1]] or absent
            names = " and ".join(_NAMES.get(item, item) for item in needed)
            return json.dumps({"ok": False, "text": "The seed needs the %s you took out. Place %s somewhere you can reach." % (names, "it" if len(needed) == 1 else "them"), "places": []})
        return json.dumps(_blame(forced, placer, out, absent))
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


def _blame(forced, placer, out, absent=()):
    """absent: items that are missing as well, which is said once these are right"""
    single = [ii for ii in out if not _outOfReach(placer, [ii.forced_item, *absent])[1]]
    if single:  # with this one in hand all is well
        ii = single[0]
        return {"ok": False, "text": "%s is behind something that needs it." % _name(ii), "places": [ii.nameId]}
    # Some block each other: leave out the ones that make no difference
    blocking = [ii for ii in out if ii.forced_item not in COLLECTED_ITEMS]
    if _outOfReach(placer, [*(ii.forced_item for ii in out), *absent])[1]:
        return {"ok": False, "text": "An item you need is gone: something you placed took its spot." if forced else "This world needs an item that is not in it. Change what you chose.", "places": []}
    for ii in list(blocking):
        rest = [other for other in blocking if other is not ii]
        if not _outOfReach(placer, [*(other.forced_item for other in rest), *absent])[1]:
            blocking = rest
    if len(blocking) > 3 or not blocking:
        return {"ok": False, "text": "Items you placed are behind things that need them.", "places": [ii.nameId for ii in blocking]}
    return {"ok": False, "text": "%s are each behind something that needs another." % " and ".join(_name(ii) for ii in blocking), "places": [ii.nameId for ii in blocking]}
