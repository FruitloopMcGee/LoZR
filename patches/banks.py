"""Which extra ROM bank ($40-$FF) belongs to which feature.

Every feature keeps its code and data in its own bank, so two features never overwrite each other. The game's full banks
($00, $02, $3E) only get a few bytes that jump there. A new feature takes a free bank from this list."""

CAMERA = 0x40           # patches/freecamera.py: the camera's code
CAMERA_MAPS = 0x41      # to CAMERA_MAPS_END - 1: each room's tiles, attributes and objects
CAMERA_MAPS_END = 0x70
CAMERA_ZONES = 0x70     # zones (where the view stops)
CAMERA_ROOM_BG = 0x71   # each room's graphics and colours (the LoZR core)
CAMERA_ROOM_BG3 = 0x72  # each room's graphics and colours, of the 15th world on, and the overworld attribute table at $7800
WARP_LOG = 0x73         # patches/warplog.py: the door log for the tracker
ITEM_NAMES = 0x74       # patches/bank3e.asm/itemnames.asm: the item names of the item messages
GOAL_MIX = 0x75         # patches/bank3e.asm/goalmixcount.asm: the mix and match goal's count
BOSS_SOULS = 0x76       # patches/bank3e.asm/bosssoulcheck.asm: which boss may load
SOLVED_JINGLE = 0x77    # patches/bank3e.asm/solvedjingle.asm: a solved room's jingle (core.py quietSolvedRooms)
CAMERA_TABLES = 0x78    # patches/freecamera.py: tables the camera reads with FarByte (ExitMask $4000, GlideEdge $4100)
TILE_COLORS = 0x79      # patches/tilecolors.py: the colours of checks (pots, bushes, rocks, chests) with the LoZR core
CAMERA_EDGES = 0x7A     # patches/freecamera.py contextEdges: the overworld rooms' edges for an entity pass's borders
BOOTS = 0x7B            # patches/bootsbreak.py
TRAPS = 0x7C            # patches/traps.py
ENEMY_DROPS = 0x7D      # patches/enemydrops.py
POTS = 0x7E             # patches/pots.py (locations/pot.py)
PAUSE_SCREEN = 0x7F     # patches/bank3e.asm/pausescreen.asm: pause screen additions (patches/pausescreen.py)
CAMERA_SPRITES = 0x80   # patches/freecamera.py: the sprite sheets each overworld room and indoor slot needs
CAMERA_ROOM_BG2 = 0x81  # each room's graphics and colours, of the 8th world on (more dungeons)
CAMERA_WORLDS = 0x82    # the dungeons' room layouts
CAMERA_MARKS = 0x83     # patches/freecamera.py MARK_SRC: check marks in the rooms around, and code that moved out of $40
CAMERA_ACTORS = 0x84    # patches/freecamera.py ACTOR_SRC: which entity gets a slot when many are around
LOST_CHECKS = 0x85      # patches/lostchecks.py: how checks come out of enemies, and items that fall in come back
PICKUPS = 0x86          # patches/pickups.py: the numbers over Link's head as he picks something up
CAMERA_BLENDS = 0x87    # patches/freecamera.py blendSlots: the palette slots neighbouring rooms use for the same things
CAMERA_CUTS = 0x88      # patches/freecamera.py CUT_SRC: what is cut, burnt or blown up in a room next to Link's
CHECKS_LEFT = 0x89      # patches/checksleft.py: each room's checks, which the LoZR core counts for the status bar
TREES = 0x8A            # patches/trees.py: the trees that hold a check
STALFOS = 0x8B          # patches/stalfos.py: evasive stalfos look where they land
SPRITES = 0x8C          # patches/sprites.py: the entity loop without the free camera, room for every entity's sprites
MONKEY = 0x8D           # patches/monkey.py: the beach monkey comes once
CAMERA_ROOMS = 0x8E     # patches/freecamera.py: per indoor room, where its maps are, its status bits, its open sides
CAMERA_SHEETS = 0x8F    # patches/freecamera.py: per indoor room, the sprite sheets it loads
CAMERA_IMAGES = 0x90    # to CAMERA_IMAGES_END - 1: each room as the camera remembers it (roomImage), a bank per bank of CAMERA_MAPS
CAMERA_IMAGES_END = CAMERA_IMAGES + CAMERA_MAPS_END - CAMERA_MAPS
CAMERA_NEEDS = 0xBF     # patches/freecamera.py: per indoor room, the sprite sheets its entities use
ITEM_BAR = 0xC0         # patches/itembar.py: the items on the status bar, which the LoZR core draws
CHECK_COUNT = 0xC1      # patches/checkcount.py: the checks done of an area or a dungeon, for the map and the pause screen
SWORD_POTS = 0xC2       # patches/swordpots.py: what the sword breaks
NOTHING = 0xC3          # patches/nothing.py: a chest with nothing in it
RUN_STATS = 0xC4        # patches/runstats.py: the counters of a run
STATS_ROLL = 0xC5       # their roll in the ending
STATS_COUNT = 0xC6      # the checks it counts (patches/checkcount.py)
DOORS = 0xC7            # patches/doors.py: door rando
CROSSED = 0xC8          # patches/crossed.py: rooms of one dungeon in another
SLIDES = 0xC9           # patches/slide.py: slides between rooms with other tiles and colours (Crossed doors)
STAIRS_NEW = 0xCA       # patches/stairs.py: stairs the game does not have (Crossed doors)
BOSS_DOORS = 0xCB       # patches/bossdoors.py: the doors that ask for a boss soul or a nightmare key
BOSSES = 0xCC           # patches/bossfights.py: big bosses in ordinary rooms (Insane Mode)
SIDE_FIGHTS = 0xCE      # patches/sidefights.py: the fish and the eagle as extra bosses (Insane Mode)
WORLD_MAP = 0xCD        # patches/worldmap.py: the world map's picture of worlds that are not Koholint
ZOOM_MAP = 0xCF         # patches/zoommap.py: the zoom map's pages and buttons
ZOOM_ROOMS = 0xD0       # to ZOOM_ROOMS_END - 1: what each room on it looks like
ZOOM_ROOMS_END = 0xD8
ZOOM_CHECKS = 0xD8      # patches/zoommap.py: the rooms' checks
OWN_PAGES = 0xD9        # to OWN_PAGES_END - 1: rooms of our own (patches/ownrooms.py), as many of these as they take. (With rooms that somebody drew: patches/custombanks.py)
OWN_PAGES_END = 0xDF
ROOM_RULES = 0xDF       # patches/roomrules.py: the rules of rooms that players drew: its code and pictures (the rules: patches/custombanks.py)
CAMERA_SHEETS_2 = 0xE0  # to CAMERA_SHEETS_2_END - 1: patches/freecamera.py: as CAMERA_SHEETS, for the big rooms that somebody drew
CAMERA_SHEETS_2_END = 0xE8
OBJECT_TILES = 0xEF     # patches/roomrules.py: bank 8 again, with a longer list of what objects look like
DRAWN_TILES = 0xF0      # the same for rooms that players drew: they have more objects, and their own colors: DRAWN_COLORS
DRAWN_COLORS = 0xEA
ROOM_PICTURES = 0xEC    # patches/roompieces.py: the pictures of these pieces, for each dungeon
ROOM_STATUE = 0xEB      # patches/roompieces.py: the statue's pictures, and where each room has its warp tiles
ROOM_PIECES = 0xE8      # patches/roompieces.py: light, mirrors and carts of rooms that players drew
CAMERA_BLENDS_2 = 0xF3  # patches/freecamera.py: as those without the number, for the big rooms that somebody drew (the emulator core reads these)
CAMERA_ROOM_BG_4 = 0xF4
NEW_ITEMS = 0xE9        # patches/newitems.py: the Raft, the Cane of Somaria, the Ice Rod
MINIGAMES = 0xED        # patches/minigames.py
MINIGAME_SPRITES = 0xF5  # three banks
TRAP_NAMES = 0xEE       # patches/trapnames.py
PRIZE_NAMES = 0xF1      # (two banks)
PAINTINGS = 0xF8        # (two banks) the same as descriptions: what the painter's picture shows
# ($FA-$FF are free: a new feature takes the next one)

_owned = [CAMERA, *range(CAMERA_MAPS, CAMERA_MAPS_END), CAMERA_ZONES, CAMERA_ROOM_BG, CAMERA_ROOM_BG3, CAMERA_ROOMS, CAMERA_SHEETS, CAMERA_NEEDS, CAMERA_TABLES, TILE_COLORS, CAMERA_EDGES, WARP_LOG, ITEM_NAMES,
          GOAL_MIX, BOSS_SOULS, SOLVED_JINGLE,
          BOOTS, TRAPS, ENEMY_DROPS, POTS, PAUSE_SCREEN, CAMERA_SPRITES, CAMERA_ROOM_BG2, CAMERA_WORLDS,
          CAMERA_MARKS, CAMERA_ACTORS, LOST_CHECKS, PICKUPS, CAMERA_BLENDS, CAMERA_CUTS, CHECKS_LEFT, TREES, STALFOS, SPRITES, MONKEY, ITEM_BAR, CHECK_COUNT, SWORD_POTS, NOTHING, RUN_STATS, STATS_ROLL, STATS_COUNT, DOORS, CROSSED, SLIDES, STAIRS_NEW, BOSS_DOORS, BOSSES, SIDE_FIGHTS, WORLD_MAP, ZOOM_MAP, *range(ZOOM_ROOMS, ZOOM_ROOMS_END), ZOOM_CHECKS, *range(OWN_PAGES, OWN_PAGES_END), ROOM_RULES, *range(CAMERA_SHEETS_2, CAMERA_SHEETS_2_END), OBJECT_TILES, CAMERA_BLENDS_2, CAMERA_ROOM_BG_4, MINIGAMES, TRAP_NAMES, PRIZE_NAMES, PRIZE_NAMES + 1, PAINTINGS, PAINTINGS + 1, *range(MINIGAME_SPRITES, MINIGAME_SPRITES + 3),
          *range(CAMERA_IMAGES, CAMERA_IMAGES_END)]
assert len(_owned) == len(set(_owned)) and all(0x40 <= b <= 0xFF for b in _owned), "two features share a bank"
