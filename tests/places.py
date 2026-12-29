"""What the tile walker (tiles.py) can't see in the ROM, written down by hand. Only rooms and places, nothing from the ROM.

A tile is (room, x + y * 10).
"""

# Where Link stands when he enters a dungeon
START = {0: (0x312, 44), 1: (0x117, 44), 2: (0x136, 43), 3: (0x152, 64), 4: (0x17A, 64), 5: (0x1A1, 44), 6: (0x1D4, 64), 7: (0x20E, 64), 8: (0x25D, 64)}

# The room with the instrument, where a dungeon of a Dungeon chain leads on to the next
LAST_ROOM = {0: 0x301, 1: 0x102, 2: 0x12A, 3: 0x159, 4: 0x162, 5: 0x182, 6: 0x1B5, 7: 0x223, 8: 0x230}

# Rooms with a portal or a vacuum that leads to the entrance
PORTALS = {0x111, 0x128, 0x145, 0x164, 0x193, 0x1C5, 0x228, 0x23F, 0x25C, 0x126, 0x1CA, 0x223}

# Eagle's Tower: {room: the one in its place once the top has fallen}
TOWER_AFTER = {0x222: 0x22B, 0x223: 0x22C, 0x226: 0x22D, 0x227: 0x22E}

# Ways that tiles don't show: {tile: [tiles]}
STEPS = {
    (0x226, 33): [(0x227, 33), (0x222, 32)],               # the top of the tower, once it has fallen
    (0x227, 33): [(0x226, 33)],
    (0x222, 32): [(0x226, 33), (0x2F8, 44), (0x223, 45)],  # to the roof, and to the instrument
    (0x2F8, 44): [(0x222, 32), (0x2E8, 45)],
    (0x2E8, 45): [(0x2F8, 44)],
    (0x169, 32): [(0x17C, 0)], (0x169, 37): [(0x17C, 0)],  # Angler's Tunnel: the pits a key falls into
    (0x1EF, 0): [(0x1FF, 0)], (0x1FF, 0): [(0x1EF, 0)],    # the Angler Fish's two rooms
    (0x106, 11): [(0x11A, 0)],                             # Moldorm's pits
    (0x23C, 33): [(0x235, 23)],                            # Turtle Rock's lava ledge
}

# Out on the mountain and in again, in Turtle Rock
MOUNTAIN = {(0x23A, 5): (0x23D, 5), (0x23D, 5): (0x23A, 5)}

# {tile: where the hookshot takes Link in that room}, where he can't walk to it over a gap
HOOKSHOT = {(0x243, 14): 54, (0x243, 54): 14, (0x23A, 12): 17, (0x1C6, 28): 23}

# Two pit tiles that are only half pits: the feather alone gets over them
FEATHER = {(0x147, 68): 38, (0x147, 38): 68}

# The pit in the crossroads of Angler's Tunnel: casual and normal logic only cross it straight, and not over its middle
CROSSROADS = 0x170
STRAIGHT = {(0x170, 33): 37, (0x170, 37): 33, (0x170, 15): 55, (0x170, 55): 15}

# {room: objects that stay in the way there}, and single tiles that do
SOLID = {room: (0x1C, 0x1D, 0x1E, 0x1F) for room in (0x222, 0x226, 0x227)}
BLOCKED = {(0x16E, 23)}

# A ledge behind a key block that goes on in the next room: it can't shut in a fight, and does not need to
STAYS_OPEN = {(0x242, 19)}

# What beats each fight of Insane Mode: any one of these sets. Not read from the logic, so that a mistake there shows
def _any(*ways):
    return tuple(frozenset(way.split()) for way in ways)


WEAPONS = _any("SWORD", "BOW", "MAGIC_ROD", "BOOMERANG", "HOOKSHOT")
FIGHTS = {
    0: _any("SWORD"),
    1: _any("SWORD POWER_BRACELET", "MAGIC_ROD POWER_BRACELET"),
    2: _any("PEGASUS_BOOTS SWORD"),
    3: _any("FLIPPERS SWORD", "FLIPPERS MAGIC_ROD", "FLIPPERS BOW"),
    4: _any("HOOKSHOT SWORD"),
    5: _any("BOMB"),
    6: _any("MIRROR SWORD", "MIRROR MAGIC_ROD", "MIRROR HOOKSHOT"),
    7: _any("MAGIC_ROD"),
    8: WEAPONS,
    "ROLLING_BONES": WEAPONS + _any("BOMB"),
    "HINOX": WEAPONS + _any("BOMB"),
    "AVALAUNCH": WEAPONS + _any("BOMB"),
    "DODONGO": _any("BOMB"),
    "CUE_BALL": _any("SWORD"),
    "GHOMA": _any("BOW", "HOOKSHOT", "MAGIC_ROD", "BOOMERANG"),
    "SMASHER": _any("POWER_BRACELET"),
    "GRIM_CREEPER": WEAPONS,
    "BLAINO": _any("SWORD"),
    "GIANT_BUZZ_BLOB": _any("MAGIC_POWDER"),
    "MOBLIN_KING": _any("SWORD"),
    "ARMOS_KNIGHT": _any("BOW", "MAGIC_ROD", "SWORD"),
}

# {place in the logic: [(room, x, y)]}: where its checks are, for those the walker would not find by itself
PLACES = {
    # Color Dungeon
    "D0 NE Miniboss": [(0x303, 4, 4)], "D0 Center Miniboss": [(0x30C, 4, 4)], "D0 Boss Room": [(0x300, 4, 4)],
    "D0 Fairy Room": [(0x301, 1, 3)],
    # Dungeon 1
    "D1 Cracked Pit Room": [(0x112, 4, 3)], "D1 Hardhat Room": [(0x116, 4, 3)], "D1 East Area": [(0x110, 2, 4)],
    "D1 East Ledge": [(0x110, 8, 3)], "D1 Miniboss": [(0x111, 4, 4)], "D1 Long Corridor": [(0x11C, 4, 4)],
    "D1 Boss Room": [(0x106, 4, 4)], "D1 Instrument Room": [(0x102, 4, 3)], "D1 Passage Spawn": [(0x103, 8, 1)],
    # Dungeon 2
    "D2 Entrance": [(0x136, 3, 4)], "D2 Torches Room": [(0x131, 1, 3)], "D2 West of Torches": [(0x130, 4, 3)],
    "D2 Hardhat Beetle Room": [(0x12E, 4, 6)], "D2 Hardhat Beetle Room, North": [(0x12E, 4, 1)], "D2 East of Torches": [(0x132, 4, 3)],
    "D2 Mimic Room": [(0x137, 5, 2)], "D2 1st Switch Room": [(0x133, 4, 4)], "D2 Locked Switch Room": [(0x138, 6, 2)],
    "D2 Pits & Pegs Room": [(0x139, 1, 5)], "D2 Pits & Pegs Room, North": [(0x139, 4, 1)], "D2 Mimic & Beetle Area": [(0x134, 6, 3)],
    "D2 Beetle Room": [(0x135, 2, 2)], "D2 Pushblock Room": [(0x12F, 7, 5)], "D2 Pushblock Room Passage Spawn": [(0x12F, 8, 2)],
    "D2 Before Miniboss": [(0x12C, 4, 1)], "D2 Miniboss Room": [(0x128, 4, 4)], "D2 After Miniboss": [(0x129, 1, 5)],
    "D2 After Miniboss Between Pits": [(0x129, 4, 1)], "D2 After Miniboss, Northeast Corner": [(0x129, 8, 1)],
    "D2 Blocked Staircase": [(0x129, 5, 4)], "D2 Vacuum Mouth Area": [(0x126, 7, 5)], "D2 Pots And Pits Room": [(0x121, 4, 3)],
    "D2 Boo Buddies Room": [(0x120, 4, 4)], "D2 Left of North Switch": [(0x122, 1, 3)], "D2 Right of North Switch": [(0x122, 8, 3)],
    "D2 Pits by the Pegs": [(0x123, 3, 2)], "D2 North Switch Room": [(0x124, 7, 1)], "D2 Enemy Order Room": [(0x127, 6, 2)],
    "D2 20 Pots Room Doorway": [(0x125, 1, 3)], "D2 20 Pots Room": [(0x125, 7, 3)], "D2 Boss Passageway Spawn": [(0x125, 8, 2)],
    "D2 Room Before Boss": [(0x12D, 7, 3)], "D2 Outside Boss Door": [(0x12D, 4, 1)], "D2 Boss Room": [(0x12B, 4, 4)],
    "D2 Instrument Room": [(0x12A, 4, 6)],
    # Dungeon 3
    "D3 Vacuum Room": [(0x153, 1, 3)], "D3 Bombable Wall Room North": [(0x14B, 3, 1)], "D3 East Ledge After Pit": [(0x147, 8, 3)],
    "D3 Miniboss Room": [(0x145, 3, 2)], "D3 Boss Path 1": [(0x149, 8, 1)], "D3 Boss Path 4": [(0x14A, 1, 2)],
    "D3 Boss Room": [(0x15A, 5, 4)], "D3 Instrument Room": [(0x159, 5, 2)],
    # Dungeon 4
    "D4 Entrance": [(0x17A, 5, 5)], "D4 Spiked Beetle Room": [(0x177, 5, 5)], "D4 Room East of Entrance": [(0x178, 2, 5)],
    "D4 Crystal Room": [(0x17B, 1, 1)], "D4 Statue Room SW": [(0x179, 1, 5)], "D4 Statue Room NE": [(0x179, 7, 1)],
    "D4 South of Crossroads": [(0x175, 5, 1)], "D4 Chest Ledge South of Crossroads": [(0x175, 1, 4)],
    "D4 North of Crossroads": [(0x16A, 7, 6)], "D4 Keyblock Room": [(0x16A, 2, 2)], "D4 Stairs Before Miniboss": [(0x16A, 7, 2)],
    "D4 Crossroads West": [(0x170, 1, 3)], "D4 Crossroads East": [(0x170, 8, 3)], "D4 Crossroads North": [(0x170, 7, 1)],
    "D4 Crossroads South": [(0x170, 7, 6)], "D4 East of Crossroads": [(0x171, 2, 3)], "D4 Peahat Room": [(0x16B, 5, 1)],
    "D4 North of Peahats": [(0x165, 5, 6)], "D4 Before Miniboss": [(0x169, 5, 5)], "D4 Miniboss Room": [(0x164, 4, 6)],
    "D4 After Miniboss": [(0x161, 5, 5)], "D4 Fireball Statue Room": [(0x160, 4, 6)], "D4 North Tile Puzzle": [(0x163, 5, 4)],
    "D4 Pushblock Room": [(0x168, 1, 4)], "D4 South Tile Puzzle": [(0x167, 8, 4)], "D4 Puzzle Stairs Spawn": [(0x167, 8, 1)],
    "D4 Gel Chest Room": [(0x16D, 3, 4)], "D4 Water Tektite Area": [(0x172, 5, 1)], "D4 Boss Key Ledge": [(0x172, 1, 5)],
    "D4 Water West of Walkway": [(0x173, 4, 4)], "D4 Button Before Heart Room": [(0x173, 1, 1)],
    "D4 Water Before Walkway": [(0x174, 5, 5)], "D4 Owl Statue Room": [(0x16F, 5, 4)], "D4 Flying Heart Room": [(0x16E, 1, 5)],
    "D4 Before Boss Passageway": [(0x16E, 2, 1)], "D4 Shallow Water By Keyblock": [(0x16E, 5, 1)],
    "D4 Water Beside Keyblock": [(0x16E, 8, 3)], "D4 Boss Key Room": [(0x176, 8, 5)], "D4 Before Boss Door": [(0x16C, 5, 3)],
    "D4 Before Boss Staircase": [(0x166, 5, 5)], "D4 Instrument Room": [(0x162, 5, 6)],
    # Dungeon 5
    "D5 Entrance": [(0x1A1, 4, 4)], "D5 Room Before Entrance Ledge": [(0x1A0, 4, 4)], "D5 Entrance Ledge": [(0x1A0, 7, 2)],
    "D5 River Statues Room": [(0x19F, 2, 5)], "D5 Room West of Entrance": [(0x19E, 4, 3)], "D5 Crystal Room Entrance": [(0x181, 8, 5)],
    "D5 Crystal Room": [(0x181, 1, 4)], "D5 Master Stalfos 4": [(0x180, 4, 4)], "D5 Crystal River Area": [(0x19D, 2, 3)],
    "D5 Iron Masks Room": [(0x19C, 4, 4)], "D5 Room Below Master Stalfos": [(0x19A, 4, 2)], "D5 Messy Room": [(0x19B, 4, 4)],
    "D5 Fireball Statue Room": [(0x199, 3, 3)], "D5 After Blade Trap": [(0x198, 2, 5)], "D5 Pot Column Room": [(0x197, 3, 5)],
    "D5 Before Miniboss": [(0x194, 3, 5)], "D5 After Miniboss": [(0x194, 3, 1)], "D5 Miniboss Room": [(0x193, 4, 5)],
    "D5 Before Boss Keyblock": [(0x18C, 8, 5)], "D5 After Boss Keyblock": [(0x18C, 8, 1)], "D5 Before Boss": [(0x18B, 4, 1)],
    "D5 Spark Hallway": [(0x18B, 3, 6)], "D5 Star Owl Room": [(0x18A, 4, 5)], "D5 Fireball Torches Room": [(0x189, 4, 4)],
    "D5 Master Stalfos 1": [(0x195, 4, 5)], "D5 Master Stalfos 2": [(0x192, 4, 5)], "D5 Master Stalfos 3": [(0x184, 4, 6)],
    "D5 South of Crossroads": [(0x196, 4, 3)], "D5 Crossroads": [(0x191, 4, 4)], "D5 South of the Pits": [(0x18E, 4, 7)],
    "D5 North of Crossroads": [(0x18E, 4, 3)], "D5 1st Ledge": [(0x18E, 8, 4)], "D5 Room by the North Ledge": [(0x188, 3, 4)],
    "D5 North Ledge": [(0x188, 7, 2)], "D5 Room Below the East Ledge": [(0x18F, 3, 4)], "D5 East Ledge": [(0x18F, 7, 2)],
    "D5 West of Crossroads": [(0x190, 6, 3)], "D5 Water Passage Room": [(0x18D, 2, 2)], "D5 Water Passage Entrance": [(0x18D, 5, 4)],
    "D5 Zol Room by the Pots": [(0x187, 5, 2)], "D5 Bridge Room Entrance": [(0x186, 7, 1)], "D5 Bridge Room": [(0x186, 3, 6)],
    "D5 Pot Locked Room": [(0x183, 4, 4)], "D5 Pot Locked Room Doorway": [(0x183, 8, 5)], "D5 Boss Room": [(0x185, 4, 4)],
    "D5 Instrument Room": [(0x182, 4, 6)],
    # Dungeon 6
    "D6 NW Exit Staircase": [(0x1B0, 7, 1)], "D6 NW Star Area": [(0x1B2, 1, 1)], "D6 Two Wizrobe Peg Room": [(0x1B4, 4, 1)],
    "D6 Pot Owl Area": [(0x1B6, 3, 3)], "D6 Middle Horsehead Room": [(0x1BA, 1, 3)], "D6 Middle Horsehead Room East": [(0x1BA, 7, 3)],
    "D6 Statue Stairs Revealed": [(0x1BD, 2, 3)], "D6 Star Ledge": [(0x1BE, 1, 3)], "D6 North Waterway": [(0x1BE, 5, 2)],
    "D6 Miniboss Room": [(0x1C5, 4, 4)], "D6 Dodongo Room": [(0x1C7, 4, 5)], "D6 Dark Room Stairs Spawn": [(0x1C2, 7, 1)],
    "D6 Vacuum Room": [(0x1CA, 6, 2)], "D6 Laser Turret Room": [(0x1CB, 2, 5)], "D6 South Waterway": [(0x1CD, 8, 5)],
    "D6 L2 Bracelet Room, North Door": [(0x1CE, 4, 1)], "D6 1st Statue & Chest Room": [(0x1CF, 5, 5)],
    "D6 1st Statue & Chest Room, North": [(0x1CF, 5, 1)], "D6 Passage Inside Pegs": [(0x1D2, 3, 4)], "D6 Spike Traps": [(0x1D5, 3, 1)],
    "D6 Blade Trap Room": [(0x1D7, 4, 1)], "D6 Boss Room": [(0x1BC, 4, 4)], "D6 Instrument Room": [(0x1B5, 4, 2)],
    # Dungeon 7
    "D7 West Ledge": [(0x201, 1, 2), (0x201, 7, 5)], "D7 1st Floor NW Staircase": [(0x202, 5, 3)],
    "D7 1st Floor NE Staircase": [(0x203, 5, 5)], "D7 East Ledge": [(0x204, 8, 5), (0x204, 1, 4), (0x204, 5, 1)],
    "D7 West Hall": [(0x205, 7, 4)], "D7 Anti-Kirby Room": [(0x206, 4, 3)], "D7 1st Floor North Area": [(0x207, 6, 3)],
    "D7 Switch Room": [(0x208, 6, 3), (0x208, 1, 6)], "D7 1st Floor SW Staircase": [(0x209, 7, 1)], "D7 Three Pots Room": [(0x20A, 5, 5)],
    "D7 Room of Torches": [(0x20B, 2, 3), (0x20B, 7, 5), (0x20B, 5, 6)], "D7 Key Locked Staircase": [(0x20C, 1, 5), (0x20C, 5, 1)],
    "D7 Wizrobe Room": [(0x20D, 3, 4)], "D7 Entrance": [(0x20E, 5, 3)], "D7 Spike Hall": [(0x20F, 1, 3)],
    "D7 Like Like Room": [(0x210, 4, 3)], "D7 North Three-of-a-Kind": [(0x211, 1, 1), (0x211, 7, 6)],
    "D7 North Horseheads Room": [(0x212, 4, 3), (0x212, 8, 1)], "D7 Floating Tile Fight": [(0x213, 2, 5)],
    "D7 NW Pillar Area": [(0x214, 3, 5), (0x214, 8, 1), (0x214, 1, 2)],
    "D7 NE Pillar Area": [(0x215, 4, 4), (0x215, 1, 6), (0x215, 8, 4)], "D7 Ball Room": [(0x216, 4, 5)],
    "D7 SW Staircase Upstairs": [(0x217, 2, 5)], "D7 SW Pillar Area": [(0x218, 6, 4), (0x218, 2, 1), (0x218, 5, 6)],
    "D7 SE Pillar Area": [(0x219, 4, 5), (0x219, 1, 1)], "D7 Pit Switch Room": [(0x21A, 7, 1), (0x21A, 8, 6), (0x21A, 4, 6)],
    "D7 Hinox Area": [(0x21B, 3, 3)], "D7 South Three-of-a-Kind": [(0x21C, 3, 5), (0x21C, 7, 1), (0x21C, 1, 1)],
    "D7 Staircase by Fenced Switch": [(0x21D, 5, 5), (0x21D, 4, 2), (0x21D, 7, 1)], "D7 Six Pots Room": [(0x21E, 5, 3)],
    "D7 3rd Floor North Room": [(0x21F, 3, 3)], "D7 Conveyor Horseheads Room": [(0x220, 1, 3), (0x220, 5, 3)],
    "D7 3rd Floor West": [(0x221, 2, 4), (0x221, 6, 5)], "D7 Top of the Tower, North": [(0x222, 3, 3), (0x222, 1, 4)],
    "D7 After Miniboss Room": [(0x224, 5, 4)], "D7 Spikes by the Top": [(0x225, 4, 4)],
    "D7 Top of the Tower, West": [(0x226, 1, 5), (0x226, 6, 5)], "D7 Top of the Tower, East": [(0x227, 3, 5)],
    "D7 Miniboss Room": [(0x228, 5, 4)], "D7 3rd Floor South": [(0x229, 4, 4), (0x229, 8, 2)],
    "D7 3rd Floor Staircase": [(0x22A, 3, 4), (0x22A, 7, 1)], "D7 Before Boss": [(0x2F8, 4, 4)], "D7 Boss Room": [(0x2E8, 5, 4)],
    # Dungeon 8
    "D8 Vire Room, North Door": [(0x257, 4, 1)], "D8 Southwest Spark & Pit Room, West": [(0x255, 1, 1)],
    "D8 Southwest Spark & Pit Room": [(0x255, 7, 2)], "D8 Zamboni Intersection": [(0x24D, 8, 3)],
    "D8 Rolling Bones Room": [(0x254, 7, 2)], "D8 Sparks Hidden Button Room": [(0x258, 1, 4)],
    "D8 Lava Chest Room, East": [(0x259, 8, 3)], "D8 Mimic Passageway Spawned": [(0x25E, 8, 1)],
    "D8 Beamos Hidden Button Room": [(0x253, 2, 2)], "D8 Pots & Pits Room Door": [(0x25F, 7, 1)], "D8 Pots & Pits Room": [(0x25F, 5, 4)],
    "D8 Pots & Pits Room Stairs": [(0x25F, 2, 6)], "D8 Staircase Below Three Peahats": [(0x248, 5, 6)],
    "D8 North of Entrance": [(0x24F, 5, 6)], "D8 Bombwall Corridor": [(0x24F, 7, 3)], "D8 Before Central Keyblock": [(0x249, 6, 5)],
    "D8 Staircase by Center Zamboni": [(0x250, 8, 6)], "D8 Dark CBefore Keyblock": [(0x243, 3, 5)],
    "D8 Dark Room Staircase": [(0x243, 4, 6)], "D8 Cueball Room": [(0x238, 8, 4)], "D8 Cueball Room, West": [(0x238, 1, 3)],
    "D8 Two Torch Zamboni Puzzle": [(0x232, 1, 5)], "D8 Ledge Above Dodongos": [(0x23D, 8, 1)],
    "D8 Corridor by Dodongos": [(0x23C, 8, 3)], "D8 Ledge West of Dodongos": [(0x23C, 3, 3)],
    "D8 Corridor by Lava Ledge Chest": [(0x23C, 1, 3)], "D8 Lava Ledge": [(0x235, 3, 2)], "D8 Blade Room": [(0x24B, 1, 3)],
    "D8 Cubby Before Cueball": [(0x239, 8, 5)], "D8 Boss Room": [(0x234, 8, 5)], "D8 Instrument Room": [(0x230, 5, 2)],
}
