"""Setting nothing (Accessibility: Beatable only) and nothingsound: only what it takes to win is left in the seed, and EXTRAS; every
other check is empty, the item NOTHING (locations/items.py).

emptyChecks, once the seed's items are placed: item after item goes while the logic still gets to the end without it. EXTRAS and
the rupees for the purchases the way there needs then lie where Link can get to, and what they make needless goes too. A dungeon
keeps as many small keys as any order of its locked doors takes. Gifts, what a shop sells and the bosses' heart containers are
never empty: refills.

In the game: a chest opens and that is all (ChestNothing in NOTHING_BANK, from RenderChestItem, patches/bank3e.asm/chest.asm); of a
pot, bush, rock, tree or enemy no item comes (the code this puts at POT_NOTHING, called by patches/pots.py: PotLookup and
PotSpawnAt); what is buried, in a tree, under water or dropped once a room is done is gone as it appears. It counts as done then,
and the chosen sound plays. What would lie in plain sight is no check at all (NO_CHECK, dropNoChecks): the lists of the checks
leave it out, and it is gone as Link comes in.
"""
import binascii
import assembler
import explorer
import progress
from assembler import ASM
from locations.anglerKey import AnglerKey
from locations.birdKey import BirdKey
from locations.chest import Chest
from locations.constants import CHEST_ITEMS
from locations.droppedKey import DroppedKey
from locations.faceKey import FaceKey
from locations.goldLeaf import GoldLeaf, SlimeKey
from locations.heartPiece import HeartPiece
from locations.hookshot import HookshotDrop
from locations.items import *
from locations.pot import Pot, POT_BANK
from locations.seashell import Seashell
from logic.keyorder import KeyOrder
from logic.requirements import BUY, rupeeCost
from patches import banks
import patches.pots

NOTHING_BANK = banks.NOTHING
POT_NOTHING = 0x5F60     # in POT_BANK, after patches/pots.py's code at POT_GONE
GROUND = (DroppedKey, HeartPiece, Seashell, GoldLeaf, SlimeKey, AnglerKey, BirdKey, FaceKey, HookshotDrop)
EXTRAS = (SWORD, RED_TUNIC, BLUE_TUNIC, HEART_CONTAINER)
UNDER_WATER = (0x078, 0x1F2)
HEARTS = 3               # the heart containers of them left
JINGLE, WAVE = 0xF2, 0xF3  # hJingle, hWaveSfx
SOUNDS = {
    "wrong": (JINGLE, 0x1D), "cucco": (WAVE, 0x13), "monkey": (WAVE, 0x14), "seagull": (JINGLE, 0x21),
    "ocarina": (WAVE, 0x15), "poof": (JINGLE, 0x2F), "secret": (JINGLE, 0x02), "fall": (WAVE, 0x0C),
}


def canBeEmpty(spot):
    return isinstance(spot, (Pot, Chest)) or type(spot) in GROUND


def inSight(spot):
    """Link sees at once that nothing is there: the heart pieces (but those under water) and the bird key"""
    return type(spot) is BirdKey or (type(spot) is HeartPiece and spot.room not in UNDER_WATER)


def dropNoChecks(logic, rom=None):
    """Takes the NO_CHECK spots out of the logic. rom: to read what the spots hold from. Those spots"""
    gone = {spot for spot in logic.iteminfo_list if inSight(spot) and (spot.read(rom) if rom else spot.item) == NO_CHECK}
    logic.iteminfo_list[:] = [spot for spot in logic.iteminfo_list if spot not in gone]
    for location in logic.location_list:
        location.items = [spot for spot in location.items if spot not in gone]
    return gone


def emptyChecks(logic, settings, rnd):
    if not settings.nothing:
        return
    from itempool import refills
    progress.report(60, "Emptying checks")

    def reached():
        e = explorer.Explorer()
        e.visit(logic.start)
        return e.getAccessableLocations()

    def beatable():
        return logic.windfish in reached()

    small = sorted(refills(settings))
    traps = set(TRAP_ITEMS) | {MINUS_DROP}  # (they stay)
    changes, extras = [], []  # [(spot, what it gets)], the EXTRAS taken away
    for spot in logic.iteminfo_list:
        if spot.forced_item is not None or len(spot.getOptions()) == 1 or spot.item in traps:
            continue
        instead = [NO_CHECK] if inSight(spot) else [NOTHING] if canBeEmpty(spot) else [item for item in small if item in spot.getOptions()]
        if instead:
            changes.append((spot, rnd.choice(instead)))
    rnd.shuffle(changes)

    def take(changes):
        """Makes those of the changes that leave the seed beatable"""
        old = [spot.item for spot, item in changes]
        for spot, item in changes:
            spot.item = item
        if beatable():
            extras.extend(item for item in old if item in EXTRAS)
            return
        for (spot, _), item in zip(changes, old):
            spot.item = item
        half = len(changes) // 2
        if half:
            take(changes[:half])
            take(changes[half:])

    def put(item, locations):
        """In the place of nothing in one of these. False: there is none"""
        spots = [spot for spot in logic.iteminfo_list if spot.location in locations and spot.item in (NOTHING, NO_CHECK) and item in spot.getOptions()]
        if spots:
            rnd.choice(spots).item = item
        return bool(spots)

    def keys(key):
        """The most small keys the dungeon takes"""
        dungeon = int(key[3:])
        return max(KEYRING_SIZE[dungeon], logic.world_setup.doors.locks(dungeon) if logic.world_setup.doors and dungeon in logic.world_setup.doors.kinds else 0)

    rupees = [(spot, spot.item) for spot, _ in changes if spot.item.startswith("RUPEES_") or spot.item == MAX_RUPEES]
    BUY.paid = True  # (rupees are no matter yet)
    try:
        if not beatable():
            raise RuntimeError("The seed can't be beaten")
        take(changes)
        purchases = []  # those the end can't be reached without
        for location in logic.location_list:
            for connection in [c for c in location.connections if rupeeCost(c[1])]:
                at = location.connections.index(connection)
                location.connections.pop(at)
                if not beatable():
                    purchases.append((location, connection))
                location.connections.insert(at, connection)
    finally:
        BUY.paid = False

    needed = sum(rupeeCost(req) for _, (_, req) in purchases)
    for location, connection in purchases:
        location.connections.remove(connection)
    before = reached()  # (where Link gets before them)
    for location, connection in purchases:
        location.connections.append(connection)
    tries = 0
    while needed > 0 or not beatable():
        amount = max((value for value in (20, 50, 100, 200, 500) if value <= needed), default=20 if 0 < needed else 200)
        needed -= amount
        tries += 1
        if tries > 60 or not put("RUPEES_%d" % amount, before):
            break
    rnd.shuffle(rupees)
    while rupees and not beatable():  # (Casual, with much to buy: the seed's own come back)
        now, rupees = rupees[:8], rupees[8:]
        for spot, item in now:
            if spot.item in (NOTHING, NO_CHECK) or spot.item in small:
                spot.item = item
    if not beatable():
        raise RuntimeError("Not enough room for the rupees")

    rnd.shuffle(extras)
    hearts = [item for item in extras if item == HEART_CONTAINER][:HEARTS]
    for item in [item for item in extras if item != HEART_CONTAINER] + hearts:
        put(item, reached())
    for _ in range(5):  # what is no longer needed with them (a sword does for the bow) goes too; those it led to lie elsewhere then
        left = [(spot, item) for spot, item in changes if spot.item not in (NOTHING, NO_CHECK) and spot.item not in EXTRAS
                and spot.item not in small and not spot.item.startswith("RUPEES_") and spot.item != MAX_RUPEES]
        kept = [spot.item for spot, _ in left]
        take(left)
        at = reached()
        shut = [(spot, item) for spot, item in changes if spot.item in EXTRAS and spot.location not in at]
        for spot, item in shut:
            extra, spot.item = spot.item, item
            put(extra, at)
        if not shut and kept == [spot.item for spot, _ in left]:
            break
    while True:  # (a spare key back for each dungeon where Link could use them on the wrong doors, and get stuck)
        stuck = {key: at for key, at in KeyOrder(logic).stuck().items() if sum(spot.item == key for spot in logic.iteminfo_list) < keys(key)}
        if not stuck:
            break
        for key, at in stuck.items():
            if not put(key, at):
                raise RuntimeError("Not enough room for the small keys")
    logic.no_checks = dropNoChecks(logic)


def setConstants(settings):
    assembler.const("NOTHING_ITEMS", 1 if settings.nothing else 0)
    assembler.const("NOTHING_ITEM", CHEST_ITEMS[NOTHING])
    assembler.const("NOTHING_BANK", NOTHING_BANK)


def addNothing(rom, settings, pots):
    import patches.freecamera
    patches.freecamera.expandRom(rom)
    if not settings.nothingsound:
        sound = ""
    elif settings.nothingsound == "random":
        sound = """
        ldh  a, [$FF04]         ; rDIV
        and  $07
        add  a, a
        ld   hl, sounds
        add  a, l
        ld   l, a
        push bc
        ld   a, [hl+]
        ld   c, a
        ld   a, [hl]
        ld   [c], a
        pop  bc
        """
    else:
        sound = "ld a, $%02X\nldh [$FF%02X], a" % SOUNDS[settings.nothingsound][::-1]
    table = "sounds:\n" + "".join("db $%02X, $%02X\n" % entry for entry in SOUNDS.values()) if settings.nothingsound == "random" else ""
    assert len(SOUNDS) == 8
    count = """
        ld   hl, $B010          ; the checks done (IncreaseCheckCounter, patches/bank3e.asm/chest.asm)
    more:
        ld   a, [hl]
        and  a
        inc  a
        daa
        ld   [hl+], a
        jr   c, more
    """

    def put(bank, address, code):
        code = binascii.unhexlify(ASM(code, address))
        assert (address & 0xFF) + len(code) <= 0x100  # (one page: the table of the sounds)
        assert not any(rom.banks[bank][address - 0x4000:address - 0x4000 + len(code)]), "nothing.py: in use"
        rom.banks[bank][address - 0x4000:address - 0x4000 + len(code)] = code

    # bc: the item's entity, not drawn, and gone: a chest's (entity $07; its item was given as the chest opened, 03:509C), or a thing
    # on the ground, as if Link had taken it (its room is done: 03:512A; unless it is NO_CHECK it counts, with the sound). l: 0.
    # Keeps bc
    put(NOTHING_BANK, 0x4000, ("""
        jp   show
        jp   playSound          ; $4003: Link opens it (GiveItemFromChest)
    show:
        ld   hl, $C280          ; wEntitiesStatusTable
        add  hl, bc
        ld   [hl], b
        ldh  a, [$FFEB]         ; hActiveEntityType
        cp   $07                ; ENTITY_CHEST_WITH_ITEM
        jr   z, shown
        ld   a, $F0             ; (nothing Link can touch in what is left of its turn)
        ldh  [$FFEC], a         ; hActiveEntityVisualPosY
        ldh  [$FFEF], a         ; hActiveEntityPosY
        ldh  a, [$FFF7]         ; hMapId
        cp   $03                ; (Angler's Tunnel: its key falls into the room below, which is done too: patches/droppedKey.py)
        jr   nz, room
        ldh  a, [$FFF6]
        cp   $7C
        jr   z, pit
        cp   $69
        jr   nz, room
    pit:
        ld   hl, $D969
        set  4, [hl]
        ld   hl, $D97C
        set  4, [hl]
    room:
        ldh  a, [$FFF6]         ; hMapRoom
        ld   e, a
        ld   hl, $D800          ; the room's status (03:5134): outside, indoors A, B, the Color Dungeon
        ld   a, [$DBA5]         ; wIsIndoor
        ld   d, a
        ldh  a, [$FFF7]         ; hMapId
        cp   $FF
        jr   nz, group
        ld   hl, $DDE0
        ld   d, b
        jr   status
    group:
        cp   $1A
        jr   nc, status
        cp   $06
        jr   c, status
        inc  d
    status:
        add  hl, de
        set  4, [hl]
        ld   a, [hl]
        ldh  [$FFF8], a         ; hRoomStatus
        ldh  a, [$FFF1]
        cp   NOTHING_ITEM
        jr   nz, shown
        SEASHELL
        ld   a, [$DBA5]
        and  a
        jr   nz, inside
        ld   hl, $CE72          ; (patches/trees.py PICKED: the seashell of a tree)
        ld   [hl], $04
        inc  hl
        ld   [hl], e
        inc  hl
        ld   [hl], $D8
    inside:
        call $27D0              ; EnableSRAM
    """ + count + """
        jr   playSound
    shown:
        ld   l, b
        ret
    playSound:
    """ + sound + """
        ld   l, b
        ret
    """).replace("SEASHELL", """ldh  a, [$FFEB]         ; (patches/seashellsensor.py: a seashell's spot is found)
        cp   $3D                ; ENTITY_SEASHELL
        jr   nz, noShell
        set  6, [hl]
    noShell:""" if settings.seashellsensor else "") + table)
    if pots:
        # bc: a check's index, hl, d: its byte and bit (PotBit). It holds something: back (keeps bc, d, hl). It holds nothing: it is
        # taken now, and back to where the routine that called this was called from: h 0 and l 1
        put(POT_BANK, POT_NOTHING, ("""
            jr   lookup             ; PotLookup: something comes out: NotGone
            nop
            call test               ; POT_NOTHING + 3, PotSpawnAt
            ret  nz
            jr   empty
        lookup:
            call test
            jp   nz, NOTGONE
        empty:
            ld   a, [hl]
            or   d
            ld   [hl], a
            ld   hl, $CE72          ; (patches/trees.py PICKED: if it was a tree's)
            ld   [hl], $04
            inc  hl
            ld   a, c
            ld   [hl+], a
            ld   [hl], b
        """ + count + sound + """
            ld   e, $01             ; (patches/pots.py find: a spot that does not come back)
            call FIND
            pop  hl
            ld   hl, $0001
            ret
        test:
            push hl
            ld   hl, $6000          ; the items
            add  hl, bc
            ld   a, [hl]
            pop  hl
            cp   NOTHING_ITEM
            ret
        """ + table).replace("NOTGONE", "$%04X" % patches.pots.POT_GONE).replace("FIND", "$%04X" % (patches.pots.POT_GONE + 9)))
