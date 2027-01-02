# How the code fits together

LoZR is built on [LADXR](https://github.com/daid/LADXR). This page shows where things are and how a seed is made. Each file starts with a note
on what it does.

## How a seed is made

```
settings.py  ->  worldSetup.py  ->  logic/  ->  itempool.py  ->  randomizer.py  ->  generator.py  ->  the ROM
what you        entrances, doors,   what takes    which items     puts the items     runs patches/
picked          bosses, pots...     which item    there are       where they fit     one by one
```

- `randomizer.py` runs all of it. If a roll does not work out, it rolls again.
- `generator.py` calls every patch. The order matters, and notes there say where.
- `main.py` is the command line. The web page, the Android app and the PC app all run the same Python code.
- `spoilerLog.py` and `trackerData.py` read everything back from the finished ROM.
- `plandoMaker.py` tells the plando maker (`www/plando.html`) which places and items there are, and whether a plan can be won. `plan.py` reads the plan file. `planworld.py` applies what a plan chooses about the world (bosses, entrances, dungeon doors, built dungeons, prices, hint texts...) while it is rolled.

## Folders

| Where | What |
|---|---|
| `logic/` | Places, what connects them, and what each way takes |
| `locations/` | Kinds of checks, and how an item is written into each |
| `patches/` | Changes to the game, one file per feature |
| `patches/bank3e.asm/` | Shared game code that many features use (items, messages, main loop) |
| `mapgen/`, `dungeongen/` | Random overworld, and made-up dungeons for Dungeon chain |
| `www/` | The web page, the plando maker and the tracker |
| `android/`, `desktop/` | The Android app and the PC app, both built around `www/` |
| `emulator-core/` | The LoZR core: a patch for SameBoy, and its tests |
| `oracles/` | Oracle of Seasons and Ages (on hold) |
| `tests/` | Tests, see `tests/README.md` |

## Features and their files

**Dungeons**

| Feature | Picks it | Logic | In the ROM |
|---|---|---|---|
| Door rando | `doorrando.py` | `logic/doors.py`, `logic/doors0.py` to `doors8.py` | `patches/doors.py` |
| Crossed doors, floors | `crossed.py` | `logic/crossed.py` | `patches/crossed.py` |
| Rooms of our own (more than the game has numbers for) | a plan (`planworld.py`), `ownrooms.py` | `ownrooms.py` | `patches/ownrooms.py` |
| Rooms that players draw | `www/js/plandoroom.js` (as text, in a plan) | `roomdraw.py`: what a room can have, and what Link needs in it | `patches/ownrooms.py` (`_draw`), `patches/doors.py` |
| Big rooms: up to 16 screens that stay together | the same: one drawing, `R1.1`, `R1.2`... are its screens | `roomdraw.py`, `roomrules.py`: all screens as one board | a room for each screen, `patches/roomrules.py` remembers those Link is not in |
| ... with the free camera (a check mark on the room, whatever the setting says) | the same, a `C` at the end of its text | `roomdraw.py`: blocks can go over the lines, no torch makes it dark | `patches/ownrooms.py` (`_cameras`: a number for each screen), `patches/freecamera.py`, `patches/roomrules.py` (`Watch`: what the screens around look like) |
| Their own rules ("when Link does this, that happens") and the lever that starts a room over | `www/js/plandoroom.js` | `roomrules.py`: plays the room to find out what Link needs | `patches/roomrules.py` |
| Light and mirrors, rails and carts, crystal balls in these rooms | `www/js/plandoroom.js` (`lightOn`, `paintRails`) | `roomdraw.py` (`LIGHTS` to `RAILS`), `roomrules.py` (`shone`, `rides`, `Player._turned`) | `patches/roompieces.py`, their pictures: `patches/pieceart.py` |
| Ice blocks that slide, warp tiles, the mirror statue | `www/js/plandoroom.js` (the group Puzzles) | `roomdraw.py` (`ICE_BLOCK`, `WARPS`, `TWIN`), `roomrules.py` (`_pushes`, `_slid`, `TwinPlayer`) | `patches/roompieces.py` (`Ice`, `Warps`, `Twin`, `Fights`), `patches/pieceart.py` (`EXTRA`). Drawn rooms have tables of their own for what objects look like: `patches/roomrules.py` (`drawnLists`) |
| The other puzzles: covered pits with numbers, arrows, symbol switches, cards, blocks that go up and down, the picture, powder, the thief that blocks have to box in, holes to another floor | the same | `roomdraw.py` (`FIELD` to `HOLE`), `roomrules.py` (`_pairAll`, `_roams`, `_burns`) | `patches/roompuzzles.py`, their pictures: `patches/puzzleart.py` |
| Minigames (being built): the hall behind the door of animal_house1, setting `minigames` | - | `patches/minigames.py` (the hall, which games), `patches/freecamera.py` (`hall`) | the games themselves: `patches/minigamecode.py` (the gallery moves the view itself: it is not in the free camera), `patches/lensgame.py` (the treasure chest game), `patches/chestgame.py` (King Zora's chests: one room of four screens that lie anywhere, `_looseRooms` in `patches/freecamera.py`), their pictures: `patches/minigameart.py` |
| Traps in shops and on the minigames' tables have a mistake in their name | - | `patches/trapnames.py` | the texts: `patches/bank3e.asm/message.asm` ShopNameFar, PrizeMessage |
| Songs on the ocarina: the tile, the fourth choice in its menu | the same (`songCard`) | `roomdraw.py` (`SONG`), `roomrules.py` (rule `R`) | `patches/roomsongs.py` |
| Raised floor with stairs | `www/js/plandoroom.js` (`rimOf`, `fixRaised`: the edges come by themselves; `r.up`) | `roomdraw.py` (`STAIRS`, `LEDGES`) | the game's own pieces; the stairs at a side: `patches/puzzleart.py` |
| New items: the Cane of Somaria, the Ice Rod, the raft | settings `somaria`, `icerod`, `raft` | `locations/items.py` (`NEW_ITEMS`), `logic/overworld.py` (`water`), `roomrules.py` (`more`, `_held`, `_hits`: rooms that need one), `ownrooms.py` (`lacking`: refuses these if it is off) | `patches/newitems.py`, their pictures: `patches/pieceart.py` |
| The player's rooms in any seed (setting `customrooms`) | `ownrooms.py` (`mix`), `worldSetup.py` (`_mixRooms`). The rooms: `main.py --rooms`, from `www/js/plan.js` | as above | as above |
| Lists of rooms; rooms from and for others (text, file, zip) | `www/js/plandolists.js`, `www/js/zip.js`; which lists a seed uses: `lozrPlan.chosen` in `www/js/plan.js`, `showRoomLists` in `www/js/ui.js` | - | - |
| Where all of that is: 2 MB more, only in a seed with such rooms | - | - | `patches/custombanks.py` |
| New stairs | `crossed.py` | `logic/crossed.py` | `patches/stairs.py` |
| Slides between different rooms | - | - | `patches/slide.py`, `slidecolors.py` |
| Insane Mode | `fights.py` | `logic/doors.py` (fights) | `patches/fights.py`, `bossfights.py`, `sidefights.py` (fish, eagle) |
| Boss souls, nightmare doors | `doorrando.py` | `logic/requirements.py` | `patches/bossdoors.py`, `bosssouls.py` |
| Dungeon chain | `worldSetup.py` | `logic/dungeonChain.py` | `patches/dungeon.py` |

**More checks**

| Feature | Files |
|---|---|
| Pots, bushes, rocks | `locations/pot.py`, `logic/pots.py`, `patches/pots.py`, `swordpots.py` |
| Trees | `locations/overworldTrees.py`, `patches/trees.py` |
| Enemies | `locations/enemy.py`, `logic/enemies.py`, `patches/enemydrops.py` |
| Checks never get lost | `patches/lostchecks.py` |
| Colors of checks | `patches/spotcolors.py`, `chestcolors.py`, `tilecolors.py` |
| Minimal Items | `patches/nothing.py` |

**Playing**

| Feature | Files |
|---|---|
| Free camera | `patches/freecamera.py` |
| Extra buttons | `patches/controls.py`, `controls.asm` |
| Items on the status bar, checks left | `patches/itembar.py`, `checksleft.py` |
| Map: areas, dungeon pages, warps, notes | `patches/mapbar.py`, `checkcount.py`, `mapnotes.py`, `mapnotes.asm` |
| The world map's picture for worlds that are not Koholint | `patches/worldmap.py` |
| Zoom map: the real rooms on the map (drawn by the LoZR core) | `patches/zoommap.py` |
| Layered hearts | `patches/hearts.py`, `hearts.asm`, `heartsstat.asm` |
| Wallets and rupees | `patches/wallets.py`, `wallets.asm`, `rupees.py` |
| Traps, mystery items | `patches/traps.py`, `mystery.py` |
| Enemizer, enemy strength | `patches/enemizer.py`, `enemystats.py`, `stalfos.py` |
| Lost Woods, egg, sign maze, bombable caves | `patches/lostwoods.py`, `eggpath.py`, `signmaze.py`, `bombcaves.py` |
| Stats in the ending | `patches/runstats.py` |

## Crossed doors, step by step

1. `crossed.py` deals out the rooms, gives each dungeon a map of its own and adds stairs. The result is a `Plan`.
2. `doorrando.py` picks the doors, and `fights.py` the fights. All of it goes into one `Doors` object: `world_setup.doors`.
3. `logic/crossed.py` checks that nobody gets stuck. `Leads` is the fast check while picking, `join` builds the real logic.
4. `patches/doors.py` writes `Doors` into the ROM, and `readDoors` reads it back.
5. In the game, `hMapRoom` still says which room it is, and `hDungeonNow` says which dungeon Link is in (`patches/crossed.py`).

Rooms of our own have the numbers `0x400` and up, and come from one more place beside the nine dungeons (`doorrando.OWN`), so the lists of
`logic/doors*.py` work for them too. `RoomEditor` reads and writes them like any other room. The ROM gets a bank for them, and more if they need it.
In the game Link is in a room that is never used, and `hOwnMap`, `hOwnRoom` say which one it really is.

## Rules for changes to the game

- **Every feature has a ROM bank of its own**, listed in `patches/banks.py`. The game's full banks only get a few bytes that jump there.
- **Addresses** like `02:6240` mean bank 02, address $6240. Names like `wIndoorRoom` are from the
  [LADX disassembly](https://github.com/zladx/LADX-Disassembly).
- `rom.patch(bank, address, old, new)` checks that the old bytes are there, so two patches can't silently overwrite each other.
  Its address counts from the start of the bank: `02:6240` is `rom.patch(0x02, 0x2240, ...)`.
- `#IF` and `#INCLUDE` in assembly are handled by `assembler.py`.
- **Some features need the LoZR core.** It finds their tables in the ROM by a signature. Without it the game must still work, just plainer.
- After changing a setting's text: `python3 main.py x --settingjson > www/js/options.js`
- Some files have Windows line ends (CRLF). Keep them.
- Never put a ROM, or anything taken from one, into this repository.
