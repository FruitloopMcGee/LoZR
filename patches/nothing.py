"""Setting nothing (Accessibility: Beatable only) and nothingsound: only what it takes to win is left in the seed, and EXTRAS; every
other check is empty, the item NOTHING (locations/items.py).

emptyChecks, once the seed's items are placed: item after item goes while the logic still gets to the end without it. EXTRAS and
the rupees for the purchases the way there needs then lie where Link can get to. Gifts, what a shop sells and the bosses' heart
containers are never empty: refills.

In the game: a chest opens and that is all (ChestNothing in NOTHING_BANK, from RenderChestItem, patches/bank3e.asm/chest.asm); of a
pot, bush, rock, tree or enemy no item comes (the code this puts at POT_NOTHING, called by patches/pots.py: PotLookup and
PotSpawnAt); on the ground there is nothing to see. It counts as done once Link opens, breaks or walks over it, and the chosen
sound plays.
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
from logic.requirements import BUY, rupeeCost
from patches import banks
import patches.pots

NOTHING_BANK = banks.NOTHING
POT_NOTHING = 0x5F60     # in POT_BANK, after patches/pots.py's code at POT_GONE
EMPTY = (Chest, DroppedKey, HeartPiece, Seashell, GoldLeaf, SlimeKey, AnglerKey, BirdKey, FaceKey, HookshotDrop, Pot)
PICK_SOUND = 0x4D        # rst 8 (patches/bank3e.asm/main.asm)
EXTRAS = (SWORD, RED_TUNIC, BLUE_TUNIC, HEART_CONTAINER)
HEARTS = 3               # the heart containers of them left
JINGLE, WAVE = 0xF2, 0xF3  # hJingle, hWaveSfx
SOUNDS = {
    "wrong": (JINGLE, 0x1D), "cucco": (WAVE, 0x13), "monkey": (WAVE, 0x14), "seagull": (JINGLE, 0x21),
    "ocarina": (WAVE, 0x15), "poof": (JINGLE, 0x2F), "secret": (JINGLE, 0x02), "fall": (WAVE, 0x0C),
}


def canBeEmpty(spot):
    return isinstance(spot, Pot) or issubclass(type(spot), Chest) or type(spot) in EMPTY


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
        instead = [NOTHING] if canBeEmpty(spot) else [item for item in small if item in spot.getOptions()]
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
        spots = [spot for spot in logic.iteminfo_list if spot.location in locations and spot.item == NOTHING and item in spot.getOptions()]
        if spots:
            rnd.choice(spots).item = item
        return bool(spots)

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
    if not beatable():
        raise RuntimeError("Not enough room for the rupees")

    rnd.shuffle(extras)
    hearts = [item for item in extras if item == HEART_CONTAINER][:HEARTS]
    for item in [item for item in extras if item != HEART_CONTAINER] + hearts:
        put(item, reached())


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

    # bc: the item's entity. A chest's (entity $07; its item was given as the chest opened, 03:509C): gone. Another shows nothing.
    # l: 0. Keeps bc
    put(NOTHING_BANK, 0x4000, """
        jp   show
        jp   playSound          ; $4003: Link takes it (GiveItemFromChest)
        ; $4006: Link touches a thing on the ground (03:6319): the sound the game plays for it, none for this one
        ldh  a, [$FFEB]         ; hActiveEntityType
        cp   $2F                ; hearts and rupees
        jr   nc, item
        ld   a, $14             ; JINGLE_GOT_HEART
        ldh  [$FFF2], a
        ret
    item:
        ldh  a, [$FFF1]         ; hActiveEntitySpriteVariant
        cp   NOTHING_ITEM
        ret  z
        ld   a, $01             ; WAVE_SFX_SEASHELL
        ldh  [$FFF3], a
        ret
    show:
        ldh  a, [$FFEB]
        cp   $07                ; ENTITY_CHEST_WITH_ITEM
        ld   l, b
        ret  nz
        ld   hl, $C280          ; wEntitiesStatusTable
        add  hl, bc
        ld   [hl], b
        ld   l, b
        ret
    playSound:
    """ + sound + """
        ret
    """ + table)
    rom.patch(0x03, 0x2319, ASM("ldh a, [$FFEB]\nsub $2D\ncp $02\njr nc, $07\nld hl, $FFF2\nld [hl], $14\njr $05\nld hl, $FFF3\nld [hl], $01"),
              ASM("ld a, $%02X\nrst 8\nldh a, [$FFEB]\nsub $2D" % PICK_SOUND), fill_nop=True)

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
