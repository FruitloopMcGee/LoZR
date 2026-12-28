"""Door rando in Catfish's Maw (doorrando.py)."""
from logic.requirements import *
from logic.doorkinds import OPEN, KEY

DOORWAYS = [
    (0x187, 0x188, "h", 3, 3, OPEN),
    (0x187, 0x18D, "v", 2, 2, OPEN),
    (0x189, 0x18A, "h", 5, 5, OPEN),
    (0x18A, 0x18B, "h", 5, 5, OPEN),
    (0x18D, 0x190, "v", 2, 2, OPEN),
    (0x190, 0x191, "h", 3, 3, OPEN),
    (0x191, 0x196, "v", 3, 3, OPEN),
    (0x194, 0x199, "v", 2, 2, OPEN),
    (0x197, 0x198, "h", 5, 5, OPEN),
    (0x199, 0x19C, "v", 4, 4, OPEN),
    (0x19B, 0x19C, "h", 3, 3, OPEN),
    (0x19D, 0x19F, "v", 4, 4, KEY),
    (0x19E, 0x19F, "h", 3, 3, OPEN),
]
KILL_ROOMS = (0x189, 0x18A, 0x18D, 0x190, 0x19B, 0x19C, 0x19E, 0x19F)  # (0x19C and 0x19F shut in the game too, but for their open side)
# (not 0x196: the floor inside its doorway cracks: Link would come back over that hole again and again while it is shut)
ORIGINAL_KILL_ROOMS = (0x18A, 0x19C, 0x19E, 0x19F)
FLOOR = {(0x191, 0x196): ((0x196, 4, 1, 0x0D),)}  # (it cracks: Link would fall while he pushes the door)
OTHER_LOCKS = 2  # the key blocks before the miniboss and the boss
MAX_LOCKS = 4


def cut(c, options, r):
    enemy = r.enemy_requirements
    c.kills = {
        0x189: AND(enemy["MOBLIN"], enemy["MOBLIN_SWORD"]), 0x18A: enemy["STAR"], 0x18D: enemy["TEKTITE"], 0x190: AND(enemy["STAR"], enemy["MOBLIN_SWORD"]),
        0x19B: enemy["IRON_MASK"], 0x19C: enemy["IRON_MASK"], 0x19E: enemy["IRON_MASK"],
        0x19F: AND(enemy["KEESE"], enemy["IRON_MASK"]),
    }
    hard = options.logic in ('hard', 'glitched', 'hell')
    # places that span rooms: the first name keeps 0x19D (with 0x19C and 0x19A), 0x196, 0x190, 0x188 (with 0x18E)
    entrance, crystals, statues, before_miniboss = "D5 Entrance", "D5 Crystal River Area", "D5 Fireball Statue Room", "D5 Before Miniboss"
    chest, west, north, zol = "D5 South of Crossroads", "D5 West of Crossroads", "D5 North of Crossroads", "D5 Zol Above Water Defeated"
    ledge = ["D5 Hookshot Tile"] if hard else []
    south_arm = c.split(chest, "D5 Crossroads South Arm", [north, west, "D5 Master Stalfos 2"] + ledge)  # 0x191, south of the block
    north_arm = c.split(south_arm, "D5 Crossroads North Arm", [north, "D5 Master Stalfos 2"] + ledge)  # 0x191, north of the block, with the button
    water = c.split(west, "D5 Water Passage Room", ["D5 Water Passage Entrance"])  # 0x18D
    above = c.split(west, "D5 Zol Above Water Room", [zol, north])  # 0x187, southwest of the pots
    sparks = c.split(north, "D5 Zol Room by the Pots", [above, "D5 Master Stalfos 3"] + ([zol] if hard else []))  # 0x187, northeast of the pots

    c.way(0x187, 0x188, sparks, north, None, None)
    c.way(0x187, 0x18D, above, water, None, None)
    c.way(0x189, 0x18A, "D5 Fireball Torches Room", "D5 Star Owl Room", None, None)
    c.way(0x18A, 0x18B, "D5 Star Owl Room", "D5 Spark Hallway", None, None)
    c.way(0x18D, 0x190, water, west, None, None)
    # The block in the middle of the crossroads goes one step, away from Link, and is back once he was in another room: from the south to the
    # north he has to go through the west doorway (or the Master Stalfos room, that the button in the north opens)
    c.drop(south_arm, west)
    for arm in (south_arm, north_arm):
        c.through(0x191, 0x190, arm, west, None)
        c.through(0x190, 0x191, west, arm, None)
    c.way(0x191, 0x196, south_arm, chest, None, None)
    # Two shutters nothing in their rooms opens: only a way in. (Places of their own: there is another way beside each)
    arrows = c.split(before_miniboss, "D5 Before Miniboss South Doorway", [])  # 0x194
    arrows.connect(c[before_miniboss])
    c.through(0x194, 0x199, arrows, statues, None)
    c.through(0x199, 0x194, statues, arrows, None, puzzle=False)
    pots = c.split("D5 Pot Column Room", "D5 Pot Column Room Doorway", [])  # 0x197
    pots.connect(c["D5 Pot Column Room"])
    _, over_pits = c.drop("D5 Pot Column Room", "D5 After Blade Trap")
    c["D5 After Blade Trap"].connect(c["D5 Pot Column Room"], over_pits, back=False)  # (the north way)
    c.through(0x197, 0x198, pots, "D5 After Blade Trap", None)
    c.through(0x198, 0x197, "D5 After Blade Trap", pots, None, puzzle=False)
    c.way(0x199, 0x19C, statues, crystals, None, None)
    c.way(0x19B, 0x19C, "D5 Messy Room", crystals, None, None)
    c.way(0x19D, 0x19F, crystals, entrance, None, None, keys=1)
    c.way(0x19E, 0x19F, "D5 Room West of Entrance", entrance, None, None)

    miniboss, stairs = c["D5 Miniboss Room"], c["D5 After Miniboss"]
    c.lock(before_miniboss, miniboss, None, None, keys=2)
    c.lock("D5 Before Boss Keyblock", "D5 After Boss Keyblock", None, None, keys=3)
    if options.logic == 'hell':
        # one of the ways past the push block needs the key block open
        _, back = c.drop(before_miniboss, stairs)
        c[before_miniboss].connect(stairs, OR(r.hookshot_clip_wall, AND(r.sideways_block_push, r.pot)), back=back)
        block = c.split(before_miniboss, "D5 Miniboss Keyblock Open", [])
        c.locks.append(((before_miniboss, miniboss), c[before_miniboss], block, None, 3))
        block.connect(stairs, r.super_bump, back=False)
