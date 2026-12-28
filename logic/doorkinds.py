"""What a doorway can be (doorrando.py). Open: as in the game, which can be a puzzle's shutter"""
OPEN, KEY, BOMBABLE = "open", "key", "bomb"  # (not BOMB: that is the item in the logic)
KINDS = (OPEN, KEY, BOMBABLE)
DOWN, UP = "down", "up"  # stairs: to the top of a side-view room's ladder, or to the bottom of one
