from .requirements import *
from .location import Location
from locations.all import *
from .doorkinds import KEY, BOMBABLE, NIGHTMARE
from .doors import cutDungeon


class Dungeon1:
    def __init__(self, options, world_setup, r):
        crossed = getattr(world_setup, "doors", None) and 1 in world_setup.doors.links  # (logic/doors1.py cuts it, below)
        if getattr(world_setup, "doors", None) and 1 in world_setup.doors.kinds and not crossed:
            self.__doorRando(options, world_setup, r)
            return

        # locations
        entrance = Location("D1 Entrance", dungeon=1)
        entrance_drop1 = Location(dungeon=1).add(DroppedKey(0x116)) # small key
        entrance_chest1 = Location(dungeon=1).add(DungeonChest(0x115)) # compass
        entrance_chest2 = Location(dungeon=1).add(DungeonChest(0x113)) # small key
        entrance_chest3 = Location(dungeon=1).add(DungeonChest(0x114)) # map
        cracked_pit_room = Location("D1 Cracked Pit Room", dungeon=1)
        main_room = Location("D1 Main Area", dungeon=1)
        main_room_chest4 = Location(dungeon=1).add(DungeonChest(0x10E)) # small key
        main_room_chest5 = Location(dungeon=1).add(DungeonChest(0x10D)) # 20 rupees
        pre_keyblock = Location("D1 Before Key Block", dungeon=1)
        fenced_walkway = Location("D1 Fenced Area", dungeon=1)
        fenced_walkway_chest6 = Location(dungeon=1).add(DungeonChest(0x108)) # nightmare key
        bombable_room = Location("Bombable Wall Room", dungeon=1)
        bombable_room_chest7 = Location(dungeon=1).add(DungeonChest(0x10C)) # seashell
        north_room = Location("D1 North Room", dungeon=1)
        north_room_owl1 = Location(dungeon=1).add(OwlStatue(0x104)) # hint
        northwest_room = Location("D1 Spiked Beetle Room", dungeon=1)
        northwest_room_owl2 = Location(dungeon=1).add(OwlStatue(0x103)) # hint
        before_a_passage = Location("D1 Passage Spawn", dungeon=1)
        after_a_passage = Location("D1 Feather Room", dungeon=1)
        after_a_passage_chest8 = Location(dungeon=1).add(DungeonChest(0x11D)) # feather
        east_room = Location("D1 East Area", dungeon=1)
        east_room_chest7 = Location(dungeon=1).add(DungeonChest(0x10A)) # stone beak
        east_room_owl3 = Location(dungeon=1).add(OwlStatue(0x10A)) # hint
        miniboss_room = Location("D1 Miniboss", dungeon=1)
        fourblade_room = Location("D1 After Miniboss", dungeon=1)
        boss_room = Location("D1 Boss Room", dungeon=1)
        boss_basement = Location("D1 Boss Basement", dungeon=1)
        boss_room_drop2 = Location(dungeon=1).add(HeartContainer(0x106)) # heart container
        instrument = Location("D1 Instrument Room", dungeon=1).add(Instrument(0x102)) # full moon cello

        # connections
        # entrance
        entrance.connect(entrance_drop1, OR(r.enemy_requirements["HARDHAT_BEETLE"], r.push_hardhat), back=False)
        entrance.connect((entrance_chest1, entrance_chest2), back=False)
        entrance.connect(entrance_chest3, AND(r.enemy_requirements["STALFOS_EVASIVE"], r.enemy_requirements["KEESE"]), back=False)
        entrance.connect(main_room, back=False)
        entrance.connect(cracked_pit_room, back=r.enemy_requirements["KEESE"])
        # main area
        main_room.connect(main_room_chest4, back=False)
        main_room.connect(main_room_chest5, OR(r.enemy_requirements["MINI_MOLDORM"], SHIELD), back=False)
        main_room.connect(pre_keyblock, FEATHER)
        main_room.connect(north_room, FOUND(KEY1, 3))
        main_room.connect(east_room, FOUND(KEY1, 3))
        pre_keyblock.connect(fenced_walkway, FOUND(KEY1, 3))
        fenced_walkway.connect(fenced_walkway_chest6, back=False)
        main_room.connect(bombable_room, r.bomb_wall)
        bombable_room.connect(bombable_room_chest7, back=False)
        # northwest
        north_room.connect(northwest_room)
        northwest_room.connect(before_a_passage, r.enemy_requirements["SPIKED_BEETLE"], back=None)
        before_a_passage.connect(after_a_passage)
        after_a_passage.connect(after_a_passage_chest8, back=False)
        # boss
        east_room.connect(east_room_chest7, r.enemy_requirements["THREE_OF_A_KIND"], back=False)
        east_room.connect(miniboss_room, FEATHER, back=AND(FEATHER, r.miniboss_requirements[world_setup.miniboss_mapping[0]]))
        miniboss_room.connect(entrance, r.miniboss_requirements[world_setup.miniboss_mapping[0]], back=False) # miniboss portal
        miniboss_room.connect(fourblade_room, r.miniboss_requirements[world_setup.miniboss_mapping[0]], back=None)
        fourblade_room.connect(boss_room, bossDoor(options, world_setup, 1), back=r.boss_requirements[world_setup.boss_mapping[0]])
        boss_room.connect(boss_basement, back=False)
        boss_basement.connect(fourblade_room)
        boss_room.connect((boss_room_drop2, instrument), r.boss_requirements[world_setup.boss_mapping[0]], back=False)
        # owl statues
        if options.owlstatues == "both" or options.owlstatues == "dungeon":
            north_room.connect(north_room_owl1, STONE_BEAK1, back=False)
            northwest_room.connect(northwest_room_owl2, STONE_BEAK1, back=False)
            east_room.connect(east_room_owl3, STONE_BEAK1, back=False)
        # good boy
        if options.bowwow != "normal":
            cracked_pit_room.connect(main_room, AND(r.enemy_requirements["KEESE"], FEATHER), back=FEATHER) # crystals in main room are pits in good boy mode
        else:
            cracked_pit_room.connect(main_room, AND(r.enemy_requirements["KEESE"], SWORD), back=SWORD)
        # normal
        if options.logic != "casual":
            entrance.connect(entrance_chest3, AND(OR(r.enemy_requirements["STALFOS_EVASIVE"], r.shield_bump), r.enemy_requirements["KEESE"]), back=False)
            northwest_room.connect(before_a_passage, OR(r.enemy_requirements["SPIKED_BEETLE"], r.shield_bump), back=None)
        # hard
        if options.logic == 'hard' or options.logic == 'glitched' or options.logic == 'hell':
            entrance.connect(entrance_chest3, r.enemy_requirements["KEESE"], back=False) # make stalfos jump into when you press A or B button
            if options.bowwow != "normal":
                cracked_pit_room.connect(main_room, r.boots_bonk, back=False) # crystals in main room are pits in good boy mode
        # glitched
        if options.logic == 'glitched' or options.logic == 'hell':
            if options.bowwow != "normal":
                main_room.connect(cracked_pit_room, r.pit_buffer_itemless, back=False) # crystals in main room are pits in good boy mode
            main_room.connect(fenced_walkway, AND(r.wall_clip, r.super_jump_feather)) # wall clip, hop over the pit and superjump over the keyblock
            east_room.connect(miniboss_room, OR(r.damage_boost, r.pit_buffer_itemless), back=AND(r.pit_buffer_itemless, r.miniboss_requirements[world_setup.miniboss_mapping[0]])) # itemless pit buffer to/from miniboss door
        # hell
        if options.logic == 'hell':
            main_room.connect(pre_keyblock, r.boots_bonk) # boots bonk off wall to cross 1-tile pit by hardhat
            main_room.connect(pre_keyblock, r.damage_boost, back=False) # damage boost off the hardhat to cross the pit
            northwest_room.connect(before_a_passage, SWORD, back=None) # keep slashing the spiked beetles until 1 pixel at a time they move into the pit and fall
            
        self.entrance = entrance
        self.final_room = instrument
        if crossed:
            cutDungeon(self, 1, options, world_setup, r)

    def __doorRando(self, options, world_setup, r):
        """Door rando (doorrando.py): the same dungeon room by room, with the doors the seed picked"""
        doors = world_setup.doors
        rooms = []
        enemies = {0x103: ("SPIKED_BEETLE",), 0x109: ("HARDHAT_BEETLE",), 0x10A: ("THREE_OF_A_KIND",), 0x110: ("STALFOS_EVASIVE",), 0x112: ("KEESE",),
                   0x114: ("STALFOS_EVASIVE", "KEESE"), 0x115: ("HIDING_ZOL",)}

        def room(name, *items):
            rooms.append(Location(name, dungeon=1).add(*items))
            return rooms[-1]

        def beaten(number):
            if number == 0x116:
                return OR(r.enemy_requirements["HARDHAT_BEETLE"], r.push_hardhat) # (into the pits)
            return need(*(r.enemy_requirements[enemy] for enemy in enemies[number]))

        def need(*requirements):
            requirements = [requirement for requirement in requirements if requirement is not None]
            return AND(*requirements) if len(requirements) > 1 else requirements[0] if requirements else None

        miniboss, boss = r.miniboss_requirements[world_setup.miniboss_mapping[0]], r.boss_requirements[world_setup.boss_mapping[0]]

        entrance = room("D1 Entrance")
        hardhats = room("D1 Hardhat Room")
        gels = room("D1 Hiding Gel Room")
        button = room("D1 Button Room")
        stalfos = room("D1 Stalfos Room")
        cracked_pits = room("D1 Cracked Pit Room")
        main_room = room("D1 Main Area")
        north_room = room("D1 North Room")
        beetles = room("D1 Spiked Beetle Room")
        ledge_room = room("D1 Before Key Block")      # 0x109: from the door to the pit
        keyblock = room("D1 Across The Pit")
        fenced_walkway = room("D1 Fenced Area")
        bombable_room = room("Bombable Wall Room")
        east_room = room("D1 East Area")
        chest_room = room("D1 Three Of A Kind Room")
        miniboss_room = room("D1 Miniboss")
        fourblade_room = room("D1 After Miniboss")
        boss_room = room("D1 Boss Room")
        boss_basement = room("D1 Boss Basement")
        before_a_passage = room("D1 Passage Spawn")
        after_a_passage = room("D1 Feather Room")

        # the checks
        button.connect(room(None, DungeonChest(0x113)), back=False) # small key
        gels.connect(room(None, DungeonChest(0x115)), back=False) # compass
        hardhats.connect(room(None, DroppedKey(0x116)), beaten(0x116), back=False) # small key
        entrance_chest3 = room(None, DungeonChest(0x114)) # map
        stalfos.connect(entrance_chest3, beaten(0x114), back=False)
        main_room.connect(room(None, DungeonChest(0x10E)), back=False) # small key
        main_room.connect(room(None, DungeonChest(0x10D)), OR(r.enemy_requirements["MINI_MOLDORM"], SHIELD), back=False) # 20 rupees
        fenced_walkway.connect(room(None, DungeonChest(0x108)), back=False) # nightmare key
        bombable_room.connect(room(None, DungeonChest(0x10C)), back=False) # seashell
        after_a_passage.connect(room(None, DungeonChest(0x11D)), back=False) # feather
        chest_room.connect(room(None, DungeonChest(0x10A)), beaten(0x10A), back=False) # stone beak
        instrument = room("D1 Instrument Room", Instrument(0x102)) # full moon cello
        boss_room.connect((room(None, HeartContainer(0x106)), instrument), boss, back=False)

        # inside the rooms
        stalfos.connect(main_room, back=False) # the revolving door
        ledge_room.connect(keyblock, FEATHER)
        beetles.connect(before_a_passage, r.enemy_requirements["SPIKED_BEETLE"], back=None)
        before_a_passage.connect(after_a_passage)
        east_room.connect(miniboss_room, FEATHER, back=AND(FEATHER, miniboss))
        miniboss_room.connect(entrance, miniboss, back=False) # miniboss portal
        miniboss_room.connect(fourblade_room, miniboss, back=None)
        fourblade_room.connect(boss_room, bossDoor(options, world_setup, 1), back=boss)
        boss_room.connect(boss_basement, back=False)
        boss_basement.connect(fourblade_room)
        crystals = SWORD if options.bowwow == "normal" else FEATHER # in the main room at the way to the cracked pits (pits in good boy mode)

        # the doorways: {(room, room right of it or below it): (what they are in the logic, what the way takes besides its door, and back)}
        ways = {
            (0x103, 0x104): (beetles, north_room, None, None),
            (0x104, 0x107): (north_room, main_room, None, None),
            (0x109, 0x10F): (ledge_room, main_room, None, None),
            (0x10A, 0x110): (chest_room, east_room, None, None),
            (0x10C, 0x10D): (bombable_room, main_room, None, None),
            (0x10F, 0x110): (main_room, east_room, None, None),
            (0x10D, 0x112): (main_room, cracked_pits, crystals, crystals),
            (0x112, 0x113): (cracked_pits, button, None, None),
            (0x113, 0x114): (button, stalfos, None, None),
            (0x113, 0x117): (button, entrance, None, None),
            (0x116, 0x117): (hardhats, entrance, None, None),
            (0x115, 0x116): (gels, hardhats, None, None),
        }
        # a lock takes 1 more key than the other locks Link can use one on before it (with every item)
        locks = [(way[0], way[1]) for key, way in ways.items() if doors.kind(1, *key) == KEY] + [(keyblock, fenced_walkway)]
        links = [(a, b) for a in rooms for b, _ in a.connections]
        for a, b in [way[:2] for way in ways.values()] + [(keyblock, fenced_walkway)]:
            links += [(a, b), (b, a)]

        def keysFor(lock):
            seen, count, todo = {entrance}, set(), [entrance]
            while todo:
                at = todo.pop()
                for a, b in links:
                    if a is not at or lock in ((a, b), (b, a)):
                        continue
                    count.update(n for n, other in enumerate(locks) if other in ((a, b), (b, a)))
                    if b not in seen:
                        seen.add(b)
                        todo.append(b)
            return len(count) + 1

        self.room_places = {0x105: [north_room]}  # (logic/pots.py)
        for (a, b), (first, second, there, back) in ways.items():
            self.room_places.setdefault(a, []).append(first)
            self.room_places.setdefault(b, []).append(second)
            kind = doors.kind(1, a, b)
            door = FOUND(KEY1, keysFor((first, second))) if kind == KEY else r.bomb_wall if kind == BOMBABLE else "NIGHTMARE_KEY1" if kind == NIGHTMARE else None
            first.connect(second, need(door, there, beaten(a) if doors.shut(1, a, a, b) else None), back=False)
            second.connect(first, need(door, back, beaten(b) if doors.shut(1, b, a, b) else None), back=False)
        keyblock.connect(fenced_walkway, FOUND(KEY1, keysFor((keyblock, fenced_walkway))))

        # owl statues
        if options.owlstatues == "both" or options.owlstatues == "dungeon":
            north_room.connect(room(None, OwlStatue(0x104)), STONE_BEAK1, back=False) # hint
            beetles.connect(room(None, OwlStatue(0x103)), STONE_BEAK1, back=False) # hint
            chest_room.connect(room(None, OwlStatue(0x10A)), STONE_BEAK1, back=False) # hint
        # normal
        if options.logic != "casual":
            stalfos.connect(entrance_chest3, AND(OR(r.enemy_requirements["STALFOS_EVASIVE"], r.shield_bump), r.enemy_requirements["KEESE"]), back=False)
            beetles.connect(before_a_passage, OR(r.enemy_requirements["SPIKED_BEETLE"], r.shield_bump), back=None)
        # hard
        if options.logic == 'hard' or options.logic == 'glitched' or options.logic == 'hell':
            stalfos.connect(entrance_chest3, r.enemy_requirements["KEESE"], back=False) # make stalfos jump into when you press A or B button
        # glitched
        if options.logic == 'glitched' or options.logic == 'hell':
            ledge_room.connect(fenced_walkway, AND(r.wall_clip, r.super_jump_feather)) # wall clip, hop over the pit and superjump over the keyblock
            east_room.connect(miniboss_room, OR(r.damage_boost, r.pit_buffer_itemless), back=AND(r.pit_buffer_itemless, miniboss)) # itemless pit buffer
        # hell
        if options.logic == 'hell':
            ledge_room.connect(keyblock, r.boots_bonk) # boots bonk off wall to cross 1-tile pit by hardhat
            ledge_room.connect(keyblock, r.damage_boost, back=False) # damage boost off the hardhat to cross the pit
            beetles.connect(before_a_passage, SWORD, back=None) # keep slashing the spiked beetles until 1 pixel at a time they move into the pit and fall

        self.entrance = entrance
        self.final_room = instrument

class NoDungeon1:
    def __init__(self, options, world_setup, r):

        # locations
        entrance = Location("D1 Entrance", dungeon=1)
        boss_room = Location("D1 Boss Room", dungeon=1)
        boss_room_drop2 = Location(dungeon=1).add(HeartContainer(0x106)) # heart container
        instrument = Location("D1 Instrument Room", dungeon=1).add(Instrument(0x102)) # full moon cello
        # connections
        entrance.connect(boss_room, back=r.boss_requirements[world_setup.boss_mapping[0]])
        boss_room.connect((boss_room_drop2, instrument), r.boss_requirements[world_setup.boss_mapping[0]], back=False)
        
        self.entrance = entrance
