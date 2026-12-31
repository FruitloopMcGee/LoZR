"""What all tests use: making a seed, and running a test in several processes."""
import argparse
import collections
import contextlib
import io
import os
import subprocess
import sys
import time

TESTS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(TESTS))  # LoZR itself
sys.dont_write_bytecode = True


def arguments(description, **more):
    parser = argparse.ArgumentParser(description=description, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("rom", help="your Link's Awakening DX ROM (English v1.0)")
    parser.add_argument("--seconds", type=float, default=60, help="how long to go on (default: 60)")
    parser.add_argument("--first", type=int, default=0, help="the number of the first seed. The same number is the same seed")
    parser.add_argument("--count", type=int, default=0, help="stop after this many seeds")
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 1, help="how many processes")
    parser.add_argument("--part", type=int, help=argparse.SUPPRESS)  # (which of the processes this one is)
    parser.add_argument("-s", "--setting", action="append", default=[], metavar="NAME=VALUE", help="a setting that every seed has")
    for name, options in more.items():
        parser.add_argument("--" + name, **options)
    args = parser.parse_args()
    if not os.path.exists(args.rom):
        parser.error("there is no ROM at " + args.rom)
    return args


def run(args, test):
    """Calls test(seed number, args) in args.jobs processes. It returns (True, False or None: no seed, a line of text).
    Exits with 1 if a seed was bad, or if there was no good one."""
    if args.part is None:
        jobs = min(args.jobs, args.count) if args.count else args.jobs
        command = [sys.executable, *sys.argv, "--jobs", str(jobs), "--part"]
        processes = [subprocess.Popen(command + [str(part)]) for part in range(jobs)]
        sys.exit(max(process.wait() for process in processes))
    end = time.time() + args.seconds
    number, results = args.first + args.part, collections.Counter()
    while time.time() < end and not (args.count and number >= args.first + args.count):
        ok, text = test(number, args)
        result = "no seed" if ok is None else "OK" if ok else "BAD"
        results[result] += 1
        print(number, result, text, flush=True)
        number += args.jobs
    print("process %d:" % args.part, dict(results), flush=True)
    sys.exit(1 if results["BAD"] or not results["OK"] else 0)


class NoSeed(Exception):
    """The randomizer found no seed with these settings"""


_made = []


def makeSeed(rom, settings, filename):
    """Makes a seed as main.py does. Returns its logic, with the items where they are.
    settings: {name: value}. Raises NoSeed if the randomizer gives up."""
    import main
    import randomizer
    import utils
    if not hasattr(randomizer.Randomizer, "tests_init"):
        randomizer.Randomizer.tests_init = original = randomizer.Randomizer.__init__

        def init(self, *args, **kwargs):
            _made.append(self)
            original(self, *args, **kwargs)
        randomizer.Randomizer.__init__ = init
    _made.clear()
    if os.path.exists(filename):
        os.remove(filename)
    arguments = [rom, "-o", filename]
    for name, value in settings.items():
        arguments += ["-s", "%s=%s" % (name, int(value) if isinstance(value, bool) else value)]
    if settings.get("customrooms"):
        arguments += ["--rooms", filename + ".rooms"]
        with open(filename + ".rooms", "w", encoding="utf-8") as f:
            f.write("\n".join(drawnRooms(str(settings["seed"]), settings)))
    output = io.StringIO()
    try:
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            main.main(arguments)
    except (utils.Error, SystemExit) as e:
        raise NoSeed("%r %s" % (e, output.getvalue()[-300:].replace("\n", " / "))) from e
    finally:
        if os.path.exists(filename + ".rooms"):
            os.remove(filename + ".rooms")
    if not os.path.exists(filename):
        raise NoSeed(output.getvalue()[-300:].replace("\n", " / "))
    return _made[-1]._Randomizer__logic


def withSettings(settings, args):
    settings.update(setting.split("=", 1) for setting in args.setting)
    return settings


def describe(settings):
    """The settings that are not off or empty, in short"""
    return " ".join("%s=%s" % (name, int(value) if isinstance(value, bool) else value) for name, value in settings.items() if value)


def drawnRooms(seed, settings):
    """Some rooms as somebody could draw them, for the setting customrooms. Not those that need an item that is off: the randomizer refuses these"""
    import types
    import ownrooms
    import random
    import plans
    r = random.Random("rooms " + seed)
    rooms, keys = [plans.drawBig(r) if r.random() < .3 else plans.drawRoom(r) for _ in range(r.choice((1, 4, 8)))], ("somaria", "icerod", "raft")
    return [room for room in rooms if not ownrooms.lacking([room], types.SimpleNamespace(**{key: bool(int(settings.get(key) or 0)) for key in keys}))]
