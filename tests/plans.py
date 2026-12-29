"""Makes seeds from random plans (plandoMaker.py) with all kinds of settings, and reads the ROM: is every item where the plan has it?

    python3 tests/plans.py zelda.gbc
    python3 tests/plans.py zelda.gbc --seconds 300 -s crossdoors=contained
"""
import argparse
import contextlib
import io
import json
import os
import random

import common
from random_seeds import settingsFor


def test(number, args):
    import main
    import plandoMaker
    import spoilerLog
    from romTables import ROMWithTables
    from settings import Settings
    r = random.Random("plan%d" % number)
    settings = settingsFor(number, args)
    settings["seed"] = ""
    options = Settings()
    for name, value in settings.items():
        if value is not False:
            options.set("%s=%s" % (name, int(value) if value is True else value))
    quiet = io.StringIO()
    with contextlib.redirect_stdout(quiet):
        options.validate()
        short = options.getShortString()
        world = json.loads(plandoMaker.openWorld(short, "TEST%d" % number, args.rom))
    if "error" in world:
        return None, world["error"]
    if options.overworld == "random":  # (its ROM can't be read back)
        return None, "random overworld"
    # A few places get an item each, as long as the check says it can be won. Sometimes one that can't is made, too
    plan, force = {}, r.random() < .15
    spots = [c for c in world["checks"] if world["fits"][c["fits"]]]
    left = {item["id"]: item["count"] for item in world["items"]}
    for check in r.sample(spots, min(len(spots), r.choice((1, 5, 12, 25)))):
        items = [item for item in world["fits"][check["fits"]] if left[item] > 0 or r.random() < .02]
        if not items:
            continue
        item = r.choice(items)
        plan[check["id"]] = item
        if not force and not json.loads(plandoMaker.check(plan))["ok"]:
            del plan[check["id"]]
            continue
        left[item] -= 1
    with contextlib.redirect_stdout(quiet):
        answer = json.loads(plandoMaker.check(plan, len(spots) < 450))
    base = "test_plan%d" % number
    with open(base + ".txt", "w") as f:
        f.write("Seed: %s\n" % world["seed"] + "".join("Location:%s: %s\n" % place for place in plan.items()))
    try:
        with contextlib.redirect_stdout(quiet):
            try:
                main.main([args.rom, "-o", base + ".gbc", "--short", short, "--plan", base + ".txt"] + ([] if answer["ok"] else ["--planforce"]))
            except SystemExit as e:
                if e.code:
                    return False if answer["ok"] and len(spots) < 450 else None, "%s: %s %s" % (answer, quiet.getvalue()[-300:], common.describe(settings))
        with open(base + ".gbc", "rb") as f, contextlib.redirect_stdout(quiet):
            log = spoilerLog.SpoilerLog(options, argparse.Namespace(dump=None, test=False, spoilerformat="console"), ROMWithTables(f))
        there = {ii.nameId: ii.item for ii in log.logic.iteminfo_list}
        bad = ["%s: %s in the plan, %s in the ROM" % (place, item, there.get(place)) for place, item in plan.items() if there.get(place) != item]
        if "no such location" in quiet.getvalue():
            bad.append("places that the seed does not have")
        if answer["ok"] and options.accessibility == "all" and options.logic != "nologic" and log.inaccessibleItems:
            bad.append("%d items out of reach" % len(log.inaccessibleItems))
    finally:
        for end in (".txt", ".gbc"):
            if os.path.exists(base + end):
                os.remove(base + end)
    return not bad, "%s %s" % ("; ".join(bad) or "%d placed%s" % (len(plan), "" if answer["ok"] else ", can't be won"), common.describe(settings))


if __name__ == "__main__":
    common.run(common.arguments(__doc__), test)
