import sys
import json
import logic.main
import explorer
import patches.witch
import patches.lostwoods
import patches.enemizer
import patches.eggpath
import patches.bombcaves
import patches.doors
import patches.shop
import patches.nothing
import seedname
from settings import Settings
import worldSetup


class RaceRomException(Exception):
    pass


class SpoilerItemInfo:
    def __init__(self, ii, rom):
        self.id = ii.nameId
        self.area = ii.metadata.area
        self.locationName = ii.metadata.name
        self.sphere = ii.sphere if hasattr(ii, "sphere") else None
        self.itemName = "BOWWOW" if getattr(ii, "give_bowwow", False) else str(ii.read(rom))

    def __repr__(self):
        itemName = self.itemName

        result = "%25s at %s - %s" % (itemName, self.area, self.locationName)

        if self.sphere is not None:
            result += " (Sphere %d)" % self.sphere

        return result


class SpoilerLog:
    def __init__(self, settings, args, rom, random_map=None, seed=None):
        if rom.banks[0][7] == 0x01:
            raise RaceRomException()

        if args.dump is not None or not settings:
            shortSettings = rom.readShortSettings()
            settings = Settings()
            settings.loadShortString(shortSettings)

        self.seed = seed or rom.readSeedName()
        self.testOnly = args.test
        self.accessibleItems = []
        self.inaccessibleItems = None
        self.outputFormat = args.spoilerformat
        self.settings = settings

        world_setup = worldSetup.WorldSetup()
        world_setup.loadFromRom(rom)
        world_setup.map = random_map  # (Random overworld: it can't be read from the ROM)

        self.logic = logic.main.Logic(self.settings, world_setup=world_setup)

        if self.settings.nothing:
            patches.nothing.dropNoChecks(self.logic, rom)
        self._loadItems(self.settings, rom)
        self.lostWoods = patches.lostwoods.spoilerLines(rom)
        self.enemySwaps = patches.enemizer.spoilerLines(rom)
        self.eggPath = patches.eggpath.spoilerLines(rom)
        self.bombCaves = patches.bombcaves.spoilerLines(rom) if self.settings.bombcaves or self.settings.overworld in ("normal", "nodungeons") and patches.bombcaves.read(rom) != set(patches.bombcaves.GAME) else []
        self.crossedDoors = patches.doors.spoilerLines(rom)
        self.shopPrices = patches.shop.spoilerLines(rom, self.settings.shopsanity != '')

    def _loadItems(self, settings, rom):
        remainingItems = set(self.logic.iteminfo_list)

        currentSphere = 0
        accessible = set()
        itemContents = {}
        for ii in self.logic.iteminfo_list:
            itemContents[ii] = ii.read(rom)

        # Feed the logic items one sphere at a time
        while remainingItems:
            e = explorer.Explorer()
            e.visit(self.logic.start)

            # (what an earlier sphere reached stays reached: this one can spend the rupees on something else)
            newLocations = e.getAccessableLocations() - accessible

            if not newLocations:
                # Some locations must be inaccessible, stop counting spheres
                break

            for location in newLocations:
                for ii in location.items:
                    ii.sphere = currentSphere
                    ii.item = itemContents[ii]
                    if ii in remainingItems:
                        remainingItems.remove(ii)
            
            accessible |= newLocations
            currentSphere += 1

        for ii in remainingItems:
            ii.item = itemContents[ii]

        # The spheres can stop early when another purchase took the rupees first. The randomizer looks with all items in place: so here, too
        e = explorer.Explorer()
        e.visit(self.logic.start)
        for location in e.getAccessableLocations() - accessible:
            for ii in location.items:
                ii.sphere = currentSphere
        accessible |= e.getAccessableLocations()

        for location in accessible:
            for ii in location.items:
                self.accessibleItems.append(SpoilerItemInfo(ii, rom))

        if any(loc not in accessible for loc in self.logic.check_locations):  # (events nothing reaches: not checks)
            self.inaccessibleItems = []
            for loc in self.logic.check_locations:
                if loc not in accessible:
                    for ii in loc.items:
                        self.inaccessibleItems.append(SpoilerItemInfo(ii, rom))

    def output(self, filename=None, zipFile=None):
        if self.outputFormat == "text":
            self.outputTextFile(filename, zipFile)
        elif self.outputFormat == "json":
            self.outputJson(filename, zipFile)
        elif self.outputFormat == "console":
            print(self)

    def outputTextFile(self, filename=None, zipFile=None):
        if not filename:
            filename = "LADXR_%s.txt" % seedname.fileName(self.seed)

        if zipFile:
            zipFile.writestr(filename, str(self))
        else:
            with open(filename, 'w') as logFile:
                logFile.write(str(self))
        
        print("Saved: %s" % filename)
    
    def outputJson(self, filename=None, zipFile=None):
        if not filename:
            filename = "LADXR_%s.json" % seedname.fileName(self.seed)

        jsonContent = json.dumps({
            "accessibleItems": [item.__dict__ for item in self.accessibleItems],
            "inaccessibleItems": [item.__dict__ for item in self.inaccessibleItems or []],
            "options": {s.key: s.value for s in self.settings},
            "entrances":
                {entrance: target for entrance, target in self.logic.world_setup.entrance_mapping.items() if f"{entrance}:inside" != target and entrance != f"{target}:inside"}
                if isinstance(self.logic, logic.main.Logic) else [
                    {entrance: target for entrance, target in world.world_setup.entrance_mapping.items() if f"{entrance}:inside" != target and entrance != f"{target}:inside"} for world in self.logic.worlds
                ],
            "lostWoods": self.lostWoods,
            "enemySwaps": self.enemySwaps,
            "eggPath": self.eggPath,
            "bombCaves": self.bombCaves,
            "crossedDoors": self.crossedDoors,
            "shopPrices": self.shopPrices,
            "seed": self.seed
        }, indent="  ")

        if zipFile:
            zipFile.writestr(filename, jsonContent)
        else:
            with open(filename, 'w') as logFile:
                logFile.write(jsonContent)

        print("Saved: %s" % filename)

    def __repr__(self):
        lines = []
        if not self.testOnly:
            if isinstance(self.logic, logic.main.Logic):
                for entrance, target in sorted(self.logic.world_setup.entrance_mapping.items()):
                    if f"{entrance}:inside" != target and entrance != f"{target}:inside":
                        lines.append("Entrance: %s -> %s" % (entrance, target))
            lines += self.lostWoods
            lines += self.enemySwaps
            lines += self.eggPath
            lines += self.bombCaves
            lines += self.crossedDoors
            lines += self.shopPrices
            lines += [str(x) for x in sorted(self.accessibleItems, key=lambda x: (x.sphere if x.sphere is not None else sys.maxsize, x.area, x.locationName, x.id, x.itemName))]

        if self.inaccessibleItems:
            if self.settings.logic == 'nologic':
                lines.append("No logic: these locations may not be reachable:")
            else:
                lines.append("Logic failure! Cannot access all locations.")
                lines.append("Failed to find:")
            lines += [str(x) for x in sorted(self.inaccessibleItems, key=lambda x: (x.sphere if x.sphere is not None else sys.maxsize, x.area, x.locationName, x.id, x.itemName))]
        else:
            lines.append("Success!  All locations can be accessed.")
        
        return '\n'.join(lines)
