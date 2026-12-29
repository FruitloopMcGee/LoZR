"""Do two versions of LoZR make the same seeds? For changes that should not change the game, like cleaning up code.

Makes the same seeds with the files as they are now and with a version from git (default: the last commit), and compares the ROMs
and the spoiler logs, byte by byte.

    python3 tests/same_seeds.py zelda.gbc
    python3 tests/same_seeds.py zelda.gbc --base master --count 40
"""
import argparse
import hashlib
import os
import random
import subprocess
import sys
import tempfile

import common

LOZR = os.path.dirname(common.TESTS)


def settingsFor(number):
    """All kinds of settings: by turns no Crossed doors, Crossed doors, Dungeon chain, the other overworlds"""
    r = random.Random("same%d" % number)
    kind = number % 8
    settings = {
        "seed": "same%d" % number, "logic": r.choice(["casual", "", "hard", "hell"]), "goal": r.choice(["vanilla", "instruments", "bingo", "triforce"]),
        "freecamera": r.random() < .5, "boss": r.choice(["default", "shuffle", "random"]), "miniboss": r.choice(["default", "random"]),
        "bosssouls": r.random() < .5, "traps": r.choice(["", "many"]), "dungeon_keys": r.choice(["", "keysanity"]), "itembar": r.choice(["", "big", "six"]),
        "checksleft": r.random() < .5, "checksonmap": r.random() < .5, "mysteryitems": r.random() < .3, "layeredhearts": r.random() < .5,
        "gearcolors": r.random() < .5, "chestcolors": r.random() < .5, "wallets": r.choice(["", "on", "nowallet"]), "enemies": r.choice(["default", "both"]),
        "doorrando": r.random() < .5, "lostwoods": r.random() < .5, "mapnotes": r.random() < .5,
    }
    if kind in (0, 1, 2, 4, 5):
        settings.update(potsanity=r.choice(["", "many"]), bushsanity=r.choice(["", "common"]), treesanity=r.random() < .5,
                        enemysanity=r.choice(["", "many"]), entranceshuffle=r.choice(["none", "simple", "wild", "madness"]), bombcaves=r.random() < .5)
    if kind in (1, 3, 5):
        settings.update(crossdoors=r.choice(["contained", "stairs"]), insane=r.choice(["", "many"]), dungeonfloors=r.choice(["", "4"]))
    if kind == 3:
        settings["overworld"] = "dungeonchain"
    if kind == 6:
        settings["overworld"] = r.choice(["nodungeons", "alttp", "dungeondive"])
    if kind == 7:
        settings.update(nothing=True, accessibility="goal")
    return settings


def makeSeeds(folder, args):
    """Prints a line for each seed: its number, the ROM's and the spoiler log's MD5"""
    with tempfile.TemporaryDirectory() as out:
        for number in args.numbers:
            command = [sys.executable, "-B", "main.py", os.path.abspath(args.rom), "-o", os.path.join(out, "seed.gbc"), "--spoilerformat", "text", "--spoilerfilename", os.path.join(out, "log.txt")]
            for name, value in settingsFor(number).items():
                command += ["-s", "%s=%s" % (name, int(value) if isinstance(value, bool) else value)]
            for name in os.listdir(out):
                os.remove(os.path.join(out, name))
            # (GIT_DIR: the title screen shows the version from git, which differs)
            result = subprocess.run(command, cwd=folder, env={**os.environ, "GIT_DIR": os.devnull}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            sums = []
            for name in ("seed.gbc", "log.txt"):
                path = os.path.join(out, name)
                sums.append(hashlib.md5(open(path, "rb").read()).hexdigest() if os.path.exists(path) else "none")
            print(number, *sums, "" if os.path.exists(os.path.join(out, "seed.gbc")) else result.stdout.strip().split("\n")[-1][:150], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("rom", help="your Link's Awakening DX ROM (English v1.0)")
    parser.add_argument("--base", default="HEAD", help="the version to compare with: a commit, tag or branch (default: the last commit)")
    parser.add_argument("--first", type=int, default=0)
    parser.add_argument("--count", type=int, default=16, help="how many seeds")
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--folder", help=argparse.SUPPRESS)  # (one of the processes)
    parser.add_argument("--part", type=int, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not os.path.exists(args.rom):
        parser.error("there is no ROM at " + args.rom)
    if args.folder:
        args.numbers = range(args.first + args.part, args.first + args.count, args.jobs)
        return makeSeeds(args.folder, args)
    with tempfile.TemporaryDirectory() as base:
        archive = subprocess.run(["git", "-C", LOZR, "archive", args.base], stdout=subprocess.PIPE, check=True).stdout
        subprocess.run(["tar", "x", "-C", base], input=archive, check=True)
        jobs = max(1, args.jobs // 2)
        common_part = [sys.executable, "-B", __file__, args.rom, "--first", str(args.first), "--count", str(args.count), "--jobs", str(jobs)]
        running = {folder: [subprocess.Popen(common_part + ["--folder", folder, "--part", str(part)], stdout=subprocess.PIPE, text=True) for part in range(jobs)]
                   for folder in (base, LOZR)}
        lines = {folder: sorted((line for process in processes for line in process.communicate()[0].splitlines()), key=lambda line: int(line.split()[0]))
                 for folder, processes in running.items()}
    old, new = lines[base], lines[LOZR]
    different = [line.split()[0] for line, other in zip(old, new) if line != other]
    failed = [line for line in new if line.split()[1] == "none"]
    print("%d seeds, %d different%s, %d could not be made" % (len(new), len(different), ": " + " ".join(different) if different else "", len(failed)))
    for line in failed:
        print("  not made:", line)
    sys.exit(1 if different or len(old) != args.count or len(new) != args.count or len(failed) == len(new) else 0)


if __name__ == "__main__":
    main()
