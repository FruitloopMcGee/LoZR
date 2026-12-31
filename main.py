import binascii
from romTables import ROMWithTables
import json
import randomizer
import logic.main
import spoilerLog
import progress
import seedname
import argparse
from utils import ChoiceError, Error
from settings import Settings
from typing import Optional, List



def main(mainargs: Optional[List[str]] = None) -> None:
    import sys

    parser = argparse.ArgumentParser(description='Randomize!')
    parser.add_argument('input_filename', metavar='input rom', type=str,
        help="Rom file to use as input.")
    parser.add_argument('-o', '--output', dest="output_filename", metavar='output rom', type=str, required=False,
        help="Output filename to use. If not specified [seed].gbc is used.")
    parser.add_argument('--dump', dest="dump", type=str, nargs="*",
        help="Dump the logic of the given rom (spoilers!)")
    parser.add_argument('--spoilerformat', dest="spoilerformat", choices=["none", "console", "text", "json"], default="none",
       help="Sets the output format for the generated seed's spoiler log")
    parser.add_argument('--spoilerfilename', dest="spoiler_filename", type=str, required=False,
        help="Output filename to use for the spoiler log.  If not specified, LADXR_[seed].txt/json is used.")
    parser.add_argument('--test', dest="test", action="store_true",
        help="Test the logic of the given rom, without showing anything.")
    parser.add_argument('--romdebugmode', dest="romdebugmode", action="store_true",
        help="Patch the rom so that debug mode is enabled, this creates a default save with most items and unlocks some debug features.")
    parser.add_argument('--exportmap', dest="exportmap", type=str, required=False, nargs="?", const=True,
        help="Export the map (few graphical mistakes)")
    parser.add_argument('--emptyplan', dest="emptyplan", type=str, required=False,
        help="Write an unfilled plan file")
    parser.add_argument('--gfxtemplate', dest="gfxtemplate", type=str, required=False,
        help="Create a new gfx template")
    parser.add_argument('--timeout', type=float, required=False,
        help="Timeout generating the seed after the specified number of seconds")
    parser.add_argument('--logdirectory', dest="log_directory", type=str, required=False,
        help="Directory to write the JSON log file. Generated independently from the spoiler log and omitted by default.")

    parser.add_argument('-s', '--setting', dest="settings", action="append", required=False,
        help="Set a configuration setting for rom generation")
    parser.add_argument('--short', dest="shortsettings", type=str, required=False,
        help="Set a configuration setting for rom generation")
    parser.add_argument('--settingjson', dest="settingjson", action="store_true",
        help="Dump a json blob which describes all settings")

    parser.add_argument('--plan', dest="plan", metavar='plandomizer', type=str, required=False,
        help="Read an item placement plan")
    parser.add_argument('--rooms', dest="rooms", metavar='file', type=str, required=False,
        help="The rooms for the setting customrooms, as text from the plando maker: one in each line")
    parser.add_argument('--planforce', dest="planforce", action="store_true",
        help="Make the plan's seed even if it can't be won: the other items go anywhere")
    parser.add_argument('--doubletrouble', dest="doubletrouble", action="store_true",
        help="Warning, bugged in various ways")
    parser.add_argument('--pymod', dest="pymod", action='append',
        help="Load python code mods.")

    settings = Settings()
    args = parser.parse_args(mainargs)
    if args.settingjson:
        print("var options =")
        print(json.dumps(settings.toJson(), indent=1))
        return
    if args.shortsettings is not None:
        settings.loadShortString(args.shortsettings)
    if args.settings:
        for s in args.settings:
            settings.set(s)

    settings.validate()
    print(f"Short settings string: {settings.getShortString()}")

    if args.timeout is not None:
        import threading
        import time
        import os
        def timeoutFunction() -> None:
            time.sleep(args.timeout)
            print("TIMEOUT")
            sys.stdout.flush()
            os._exit(1)
        threading.Thread(target=timeoutFunction, daemon=True).start()

    if args.exportmap:
        import mapexport
        print(f"Loading: {args.input_filename}")
        rom = ROMWithTables(open(args.input_filename, 'rb'))
        kwargs = {}
        if isinstance(args.exportmap, str):
            for kv in args.exportmap.split(":"):
                k, _, v = kv.partition("=")
                kwargs[k] = eval(v, {}, {})
        mapexport.MapExport(rom, **kwargs).export()
        sys.exit(0)

    if args.emptyplan:
        import locations.items
        f = open(args.emptyplan, "wt")
        f.write(";Plandomizer data\n;Items: %s\n" % ", ".join(v for n, v in vars(locations.items).items() if not n.startswith("__") and isinstance(v, str)))
        f.write(";Modify the item pool:\n")
        f.write(";Pool:SWORD:+5\n")
        f.write(";Pool:RUPEES_50:-5\n")
        import random
        import worldSetup
        ws = worldSetup.WorldSetup()
        ws.goal = settings.goal
        # Which pots, enemies... hold checks is up to the seed: list all that can
        for name in ("potsanity", "bushsanity", "rocksanity", "cavesanity", "enemysanity"):
            if getattr(settings, name):
                setattr(settings, name, "insanity")
        ws.pots = worldSetup.pickPots(settings, random.Random(0))
        ws.enemies = worldSetup.pickEnemies(settings, random.Random(0), ws.miniboss_mapping, len(ws.pots))
        if ws.pots or ws.enemies or settings.crossdoors and settings.insane:
            f.write(";Pots, bushes, rocks, enemies and extra bosses: a seed only has some of these. Items for the others are ignored\n")
        iteminfo_list = logic.main.Logic(settings, world_setup=ws).iteminfo_list
        for ii in sorted(iteminfo_list, key=lambda n: (n.location.dungeon if n.location.dungeon else -1, repr(n.metadata))):
            if len(ii.OPTIONS) > 1:
                f.write(";%r\n" % (ii.metadata))
                f.write("Location:%s: \n" % (ii.nameId))
        if settings.crossdoors and settings.insane:
            import fights
            from locations.bossFight import BossFight
            for room, names in sorted(fights.FITS.items()):
                bosses = [name for name in names if name in fights.BOSSES]
                if bosses:
                    f.write(";Extra boss in room %03X (%s)\n" % (room, ", ".join(fights.title(name) for name in bosses)))
                    f.write("Location:%s: \n" % (BossFight(room, bosses[0], 0, None).nameId))
        f.close()
        sys.exit(0)

    if args.gfxtemplate:
        import patches.aesthetics
        rom = ROMWithTables(open(args.input_filename, 'rb'))
        patches.aesthetics.createGfxImage(rom, args.gfxtemplate)
        print(f"Created {args.gfxtemplate}")
        sys.exit(0)

    if args.dump is not None or args.test:
        print("Loading: %s" % (args.input_filename))
        rom = ROMWithTables(open(args.input_filename, 'rb'))

        if args.spoilerformat == "none":
            args.spoilerformat = "console"

        try:
            log = spoilerLog.SpoilerLog(settings, args, rom)
            log.output(args.spoiler_filename)
            sys.exit(0)
        except spoilerLog.RaceRomException:
            print("Cannot read spoiler log for race rom")
            sys.exit(1)

    import ownrooms
    ownrooms.saved = []
    if args.rooms:
        with open(args.rooms, "rt", encoding="utf-8") as f:
            ownrooms.saved = ownrooms.readSaved(f.read())
    userSeed = seedname.seedBytes(settings.seed)
    retry_count = 0
    while True:
        try:
            progress.report(5, "Setting up the world" + (" (attempt %d)" % (retry_count + 1) if retry_count else ""))
            r = randomizer.Randomizer(args, settings, seed=userSeed, attempt=retry_count)
            seed = binascii.hexlify(r.seed).decode("ascii").upper()
            break
        except Error as e:
            retry_count += 1  # (a typed seed: each try's rolls come from it, so it always gives the same game)
            if args.plan and (retry_count > 60 or isinstance(e, ChoiceError)):
                print("This plan can't be made with these settings: %s" % e)
                sys.exit(1)
            if isinstance(e, ChoiceError):
                print("%s." % e)
                sys.exit(1)
            if retry_count > 100:
                print("Randomization keeps failing, abort!")
                sys.exit(1)
            print("Failed (%s), trying again: %d" % (e, retry_count))

    progress.report(100, "Done")
    print("Seed: %s" % (seed))
    encoding = sys.stdout.encoding or "utf-8"
    print("Seed name: %s" % (r.name.encode(encoding, "replace").decode(encoding)))  # (a console may lack its letters)


if __name__ == "__main__":
    main()

