"""The plando maker (www/plando.html): which places and items a seed has, and whether a plan can be won.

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
from plan import Plan
from randomizer import COLLECTED_ITEMS, Randomizer, planRnd
from settings import Settings
from utils import Error, _NAMES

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
    def __init__(self, short, seed, rom_filename):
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


def openWorld(short, seed, rom_filename):
    """The places and items for these settings, as JSON. seed: the plan's, or empty: a new one. Its world must have room for its items"""
    global maker
    maker, problem, asked = None, None, seed
    for _ in range(30):
        seed = seed or "".join(random.SystemRandom().choice("BCDFGHJKLMNPQRSTVWXZ") for _ in range(8))
        try:
            maker = PlanRandomizer(short, seed, rom_filename)
            break
        except (Error, RuntimeError, ValueError, AssertionError) as e:
            problem, seed = str(e), None
    if maker is None:
        return json.dumps({"error": problem or "No seed can be made with these settings"})
    return json.dumps(_describe(maker, rom_filename, bool(asked) and maker.seed != asked))


def _describe(maker, rom_filename, other_world):
    import patches.bank3f
    import patches.mapbar
    import trackerData
    from romTables import ROMWithTables
    with open(rom_filename, "rb") as f:
        data = f.read()
    rom = ROMWithTables(io.BytesIO(data))
    has_map = maker.settings.overworld in ("normal", "nodungeons")
    cells = patches.mapbar.checkCells(rom, maker.made) if has_map else {}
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
    picture = trackerData.overworldMap(rom) if has_map else None
    patches.bank3f.addBank3F(rom)
    icons = trackerData.icons(rom)
    return {"seed": maker.seed, "other": other_world, "checks": checks, "fits": sets, "items": _items(maker.items),
            "icons": icons, "map": picture, "dungeons": DUNGEONS}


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


def check(forced, thorough=False):
    """Can the plan {place: item} be won? JSON: {"ok"}, or {"ok": False, "text", "places": the ones in the way}.
    Quick: with every item that is still open in hand, is anything out of reach? thorough: it places the open items for real"""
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
        for n in range(4):
            try:
                maker.place(forced, random.Random(n)).run(maker.rnd)
                break
            except (Error, RuntimeError):
                continue
        else:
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
        return {"ok": False, "text": "An item you need is gone: something you placed took its spot.", "places": []}
    for ii in list(blocking):
        rest = [other for other in blocking if other is not ii]
        if not _outOfReach(placer, [other.forced_item for other in rest])[1]:
            blocking = rest
    if len(blocking) > 3 or not blocking:
        return {"ok": False, "text": "Items you placed are behind things that need them.", "places": [ii.nameId for ii in blocking]}
    return {"ok": False, "text": "%s are each behind something that needs another." % " and ".join(_name(ii) for ii in blocking), "places": [ii.nameId for ii in blocking]}
