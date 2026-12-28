"""What a doorway can be (doorrando.py). Open: as in the game, which can be a puzzle's shutter"""
OPEN, KEY, BOMBABLE = "open", "key", "bomb"  # (not BOMB: that is the item in the logic)
KINDS = (OPEN, KEY, BOMBABLE)
NIGHTMARE = "nightmare"  # the nightmare door, if it is not the one before the boss: one in a dungeon (Doors.nightmare)
ALL_KINDS = KINDS + (NIGHTMARE,)
DOWN, UP = "down", "up"  # stairs: to the top of a side-view room's ladder, or to the bottom of one
