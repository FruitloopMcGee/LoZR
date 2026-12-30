# Tests

They need Python 3 and your own Link's Awakening DX ROM (English v1.0), which is only read. Run them from anywhere:

| Test | What it does | When |
|---|---|---|
| `same_seeds.py` | Makes the same seeds with your files and with the last commit. They must match, byte by byte | After cleaning up code |
| `random_seeds.py` | Makes seeds with all kinds of settings, reads them back and compares. Nobody may get stuck | After any change to settings, logic or items |
| `copies.py` | Checks the list of rooms that can be copied | After a change to `ownrooms.COPIES` or a dungeon's rooms |
| `play_seeds.py` | Plays whole seeds with Crossed doors from start to end, walking on the ROM's own tiles | After any change to dungeons |

```
python3 tests/same_seeds.py zelda.gbc
python3 tests/random_seeds.py zelda.gbc
python3 tests/play_seeds.py zelda.gbc --chain -s insane=many
```

A seed is `OK`, `BAD` (with the reason) or `no seed` (the randomizer found none, which some settings can cause). `--first 12 --count 1` makes
number 12 again. `--seconds`, `--jobs` and `-s setting=value` work with the last two.

**What they can't see:** how it looks, enemies, timing, puzzles, and the game code itself. For that, play it.

The other files: `common.py` (making seeds, running in parallel), `tiles.py` (walks through the dungeons), `places.py` (what the walker can't see
in the ROM, written by hand).
