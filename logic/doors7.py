"""Door rando in Eagle's Tower (doorrando.py). The doorways the wrecking ball goes through on the 2nd floor stay as they are, and so
do those with switch blocks in them, and those of the four rooms of the 3rd floor that are others once the tower has collapsed.
0x211 and 0x214: no room for a bomb wall, a block stands behind it. 0x20F and 0x210: Link can hop
up from the ledge below the opening and would be in the wall. 0x20B and 0x20F: nothing without that one, there is a way around."""
from logic.location import Location
from logic.requirements import *
from logic.doorkinds import OPEN, KEY

DOORWAYS = [
    (0x203, 0x204, "h", 4, 4, OPEN),
    (0x207, 0x208, "h", 2, 2, OPEN),  # (the switch blocks below it stay)
    (0x20C, 0x210, "v", 5, 5, KEY),
    (0x20D, 0x20E, "h", 2, 2, OPEN),
    (0x212, 0x215, "v", 1, 1, OPEN),
    (0x217, 0x21B, "v", 6, 6, OPEN),
    (0x219, 0x21D, "v", 3, 3, OPEN),
    (0x21B, 0x21C, "h", 4, 4, OPEN),
    (0x21C, 0x21D, "h", 5, 5, OPEN),
    (0x21F, 0x220, "h", 2, 2, OPEN),
    (0x229, 0x22A, "h", 4, 4, OPEN),
]
KILL_ROOMS = (0x203, 0x21C, 0x220)
ORIGINAL_KILL_ROOMS = ()
OTHER_OPENINGS = ((0x207, 0x208), (0x20C, 0x210))
OTHER_LOCKS = 2  # the key blocks in 0x21E and 0x221
MAX_LOCKS = 4


def cut(c, options, r):
    enemy = r.enemy_requirements
    c.kills = {
        0x203: enemy["PEAHAT"], 0x21C: enemy["THREE_OF_A_KIND"], 0x220: AND(POWER_BRACELET, enemy["ZOL"]),
    }
    glitched, hell = options.logic in ('glitched', 'hell'), options.logic == 'hell'
    entrance, north, hinox = "D7 Entrance", "D7 1st Floor North Area", "D7 Hinox Area"  # these keep 0x20B, 0x20C, 0x20E-0x210, 0x201, 0x202, 0x205-0x207 and 0x209, 0x21B
    before_a, before_c, before_d = "D7 Key Locked Staircase", "D7 1st Floor NW Staircase", "D7 1st Floor SW Staircase"
    west_ledge, east_ledge, ledge = "D7 West Ledge", "D7 East Ledge", "D7 Key Locked Ledge"
    ne_pillar, se_pillar, sw_pillar = "D7 NE Pillar Area", "D7 SE Pillar Area", "D7 SW Pillar Area"
    toak_clear, bombwall_pit = "D7 South Three-of-a-Kind Clear", "D7 Near Bombable Wall Owl"
    floor3, post_floor3, conveyor, post_conveyor = "D7 3rd Floor (Before Cutscene)", "D7 3rd Floor (After Cutscene)", "D7 Conveyor Horseheads Area (Before Cutscene)", "D7 After Boss Door"

    # floor 1, around the entrance
    c.drop(entrance, before_a)
    wizrobe = c.split(entrance, "D7 Wizrobe Room", [west_ledge, hinox])  # 0x20D and the south of 0x209: from the ledge and through 0x21B's pits
    c.way(0x20D, 0x20E, wizrobe, entrance, None, None)
    c.way(0x20C, 0x210, before_a, entrance, None, None, keys=1)
    if hell:  # in 0x20C, over its blocks
        c[entrance].connect(c[before_a], OR(r.boots_superbump, r.boots_superpoke), back=AND(OR(r.super_jump_boots, r.zoomerang), r.zoomerang_shovel))

    # floor 1, north: the switch is east of the doorway of 0x207 and 0x208. Once it is hit, the lowered blocks beside it are a way too
    to_c, from_c = c.drop(north, before_c)
    owl = ["0x204-Owl"] if "0x204-Owl" in c.places else []
    switch = c.split(north, "D7 Switch Room", ["D7 1st Floor Switch", "D7 1st Floor Switch (From Pegs)", entrance, east_ledge, before_d] + owl)  # 0x204, 0x208
    switch.connect(c[before_c], to_c, back=False)
    c[before_c].connect(c[north], from_c, back=False)
    for pillar in (ne_pillar, se_pillar):
        c[pillar].connect(switch, back=False)  # their pits: down on the blocks
    stairs = c.split(north, "D7 NE Staircase Room", ["D7 Upstairs Locked Staircase"])  # 0x203
    c.way(0x203, 0x204, stairs, switch, None, None)
    c.way(0x207, 0x208, north, switch, None, None)

    # floor 2, north
    horses = c.split(ne_pillar, "D7 North Horseheads Room", ["D7 Upstairs Locked Staircase", "0x212"])  # 0x212
    c.way(0x212, 0x215, horses, ne_pillar, None, None)

    # floor 2, south
    sw_stairs = c.split(hinox, "D7 SW Staircase Upstairs", [before_d, "D7 Floating Tile Fight", "D7 Bombable Wall Corridor"])  # 0x217
    fight = c.split(hinox, "D7 South Three-of-a-Kind", [toak_clear] + ([bombwall_pit, sw_pillar] if glitched else []))  # the south of 0x21C
    fence = c.split(hinox, "D7 Around Fenced Switch", ["D7 Fenced Switch (From Below)", "D7 Fenced Switch (From Pegs)", "D7 On Pegs Around Chest", ledge,
                                                       "D7 Staircase by Fenced Switch"] + ([se_pillar] if glitched else []))  # 0x21D, 0x21E
    c.way(0x217, 0x21B, sw_stairs, hinox, None, None)
    c.way(0x21B, 0x21C, hinox, fight, None, None)
    c.way(0x21C, 0x21D, fight, fence, None, None)
    # the chest of the three-of-a-kind does not stay for long: the way to it is through 0x21B and 0x217
    clear, _ = c.drop(fight, toak_clear)
    cleared, on_the_way = Location(dungeon=7), Location(dungeon=7)
    fight.connect(cleared, clear, back=False)
    c.through(0x21C, 0x21B, cleared, on_the_way, None)
    c.through(0x21B, 0x217, on_the_way, toak_clear, None)
    c.lock(fence, ledge, None, False, keys=3)  # 0x21E
    c[ledge].connect(fence, back=False)
    if hell:
        fence.connect(c[ledge], AND(r.boots_superhop, r.shield_bump), back=False)
    inside = c.split(se_pillar, "D7 Inside the Fence", ["D7 Fenced Switch"])  # the middle of 0x21D
    c.way(0x219, 0x21D, se_pillar, inside, None, None)
    if glitched:
        fence.connect(inside, c.drop(fence, se_pillar)[0], back=False)  # over the fence

    # floor 3
    west = c.split(floor3, "D7 3rd Floor West", ["D7 Boss Backdoor Room (Before Cutscene)"] + ([conveyor] if hell else []))  # 0x221, 0x225, 0x229
    c.way(0x229, 0x22A, west, floor3, None, None)
    c[post_floor3].connect(west, back=False)  # (through 0x22E and 0x22D)
    c.lock(west, "D7 Boss Backdoor Room (Before Cutscene)", None, None, keys=3)  # 0x221
    # 0x220. Only its chest: the places before and after the cutscene must not lead into each other
    chest_room = c.split(post_conveyor, "D7 Conveyor Horseheads Room", ["0x220"])
    c.way(0x21F, 0x220, post_conveyor, chest_room, None, False)
    if conveyor in c.places:
        c.drop(conveyor, "0x220")
        c.through(0x21F, 0x220, conveyor, chest_room, None)

    if not c.original and options.dungeon_keys == '':  # the one check before the entrance's own lock, if that is locked
        kinds = {doorway[:2]: c.doors.kind(7, *doorway[:2]) for doorway in DOORWAYS}
        if kinds[0x20C, 0x210] != KEY or kinds[0x20D, 0x20E] == KEY:
            c["0x210"].items[0].forced_item = None
