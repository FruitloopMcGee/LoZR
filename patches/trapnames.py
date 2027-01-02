"""A trap (or a chest full of Zols) in a shop or on a minigame's table gives itself away: its name is the one of what it looks like, with a small mistake in it. Real items never have one.

Each word of the items' names has some versions here, a letter or so off. A seed picks VERSIONS of each item's name by chance, and which of these Link reads
depends on the item and the room."""
import random
import re
from patches import banks

VERSIONS = 4
WORDS = {word: wrong.split() for word, wrong in (line.split(": ") for line in """
Power: Pawer Pewer Powar Powor
Bracelet: Bracelot Brecelet Bracalet Bracelit
Shield: Sheild Shiold Shiald Shielb
Bow: Bew Baw Biw Buw
Hookshot: Hookshat Hockshot Hookshet Hookshut
Magic: Majic Megic Magec Mogic
Rod: Rad Red Rid Rud
Pegasus: Pegasas Pegesus Pagasus Pigasus
Boots: Boats Boets Bouts Beots
Ocarina: Ocarino Ocerina Okarina Ocarena
Roc's: Rac's Rock's Rec's Ruc's
Feather: Feether Feathar Father Feathor
Shovel: Shavel Shevel Shovol Shovul
Bomb: Bimb Bamb Bumb Bemb
Bag: Bog Beg Bug Big
Bombs: Bimbs Bambs Bumbs Bembs
Powder: Pawder Powdar Pouder Powdor
Sword: Swerd Swurd Sward Swird
Flippers: Flappers Floppers Fleppers Flippors
Boomerang: Bomerang Boomerong Boomereng Boamerang
Slime: Slima Sleme Slyme Slume
Medicine: Medecine Madicine Medicane Modicine
Tail: Trail Teil Tall Toil
key: kay koy kee kiy
Key: Kay Koy Kee Kiy
Angler: Angeler Anglar Engler Anglor
Angler's: Angeler's Anglar's Engler's Anglor's
Face: Fake Fece Foce Fuce
Bird: Berd Burd Bard Bord
Golden: Goldan Galden Goldin Geldan
leaf: loaf leef leof laef
Dungeon: Dungoon Dungean Dungion Dangeon
Map: Mop Mip Mup Mep
Compass: Compess Campass Conpass Compaes
Stone: Stane Stune Stine Stona
Beak: Beek Boak Beok Break
Nightmare: Nitemare Nightmore Nightmere Nightmire
Small: Smell Smoll Smull Smail
Rupees: Rupeas Repees Ropees Rupies
Secret: Secrat Sacret Secrit Socret
Seashell: Seeshell Seashall Seashill Soashell
Cave: Cove Cive Cuve Cava
Bottle: Battle Bottel Bettle Bittle
Grotto: Gratto Grotta Gretto Gritto
Cavern: Covern Cavirn Cavorn Cevern
Tunnel: Tunnal Tennel Tonnel Tunnol
Catfish's: Cotfish's Catfosh's Catfesh's Cutfish's
Maw: Mow Mew Miw Muw
Shrine: Shrone Shrane Shrene Shrina
Eagle's: Eegle's Eagel's Eogle's Eaglo's
Tower: Tawer Tewer Towor Towar
Turtle: Tartle Tortle Turtel Tirtle
Rock: Rack Reck Ruck Rick
Color: Colar Coler Celor Calor
Toadstool: Toedstool Todstool Toadstoal Toadsteol
Hammer: Hemmer Hummer Hommer Hammar
Ring: Rang Rong Reng Rung
Soul: Soal Seul Sool Saul
Moldorm: Maldorm Moldarm Moldurm Meldorm
Genie: Ganie Genia Gonie Ginie
Eye: Eya Ege Oye Eie
Fish: Fesh Fosh Fush Fich
Eel: Eal Eol Oel Eil
Facade: Focade Facede Facabe Facode
Evil: Evel Evul Eval Ovil
Eagle: Eegle Eagel Eogle Eaglo
Hot: Hat Hut Het Hit
Head: Heed Hoad Haad Heod
Triforce: Trifarce Treforce Triforse Traforce
Piece: Peice Pieca Pioce Piace
Wallet: Wallat Wellet Wollet Willet
Max: Mex Mox Mix Mux
Silver: Silvar Selver Solver Silvor
Arrows: Arrews Errows Arraws Orrows
Arrow: Arrew Errow Arraw Orrow
Heart: Hart Heert Hearth Hoart
Hearts: Harts Heerts Hearths Hoarts
Bowwow: Bowwaw Bewwow Bowwew Bawwow
Single: Singel Sengle Songle Singla
upgrade: upgrede upgrode apgrade upgrada
Red: Rad Rid Rod Rud
Blue: Bleu Blua Bloe Blae
Tunic: Tonic Tunec Tanic Tunac
Container: Contoiner Containor Cantainer Contuiner
Anti-Heart: Anti-Hart Anty-Heart Ante-Heart Anto-Heart
Ballad: Ballod Bollad Balled Bellad
Wind: Wend Wand Wond Wund
Manbo's: Manba's Menbo's Manbe's Monbo's
Mambo: Mamba Membo Mambe Mombo
Frog's: Frag's Freg's Frug's Frig's
Song: Sang Sung Seng Sing
Full: Fall Foll Fell Fill
Moon: Moan Maon Meon Moen
Cello: Cella Cillo Callo Cullo
Conch: Canch Cunch Cench Conck
Horn: Harn Hern Hirn Hurn
Sea: See Soa Sae Sia
Lily's: Lilly's Lely's Lolly's Laly's
Bell: Ball Bull Bill Boll
Surf: Serf Sarf Sorf Sirf
Harp: Herp Hurp Horp Hirp
Marimba: Maremba Merimba Marimbo Morimba
Coral: Corel Caral Corol Cural
Triangle: Triangel Triengle Triongle Treangle
Organ: Orgen Orgon Argan Orgin
Evening: Evaning Evenang Evoning Evenong
Calm: Colm Celm Culm Cilm
Thunder: Thundor Thander Thonder Thundar
Drum: Dram Drom Drem Drim
Flying: Flyeng Flaying Flyong Frying
Rooster: Roaster Roostar Reoster Roostor
Yoshi: Yashi Yoshe Yeshi Yosha
Doll: Dull Dall Dell Dill
Ribbon: Ribbin Rabbon Robbon Ribben
Dog: Dig Dug Dag Deg
Food: Feod Foad Foed Faod
Bananas: Banenas Bananos Benanas Bananes
Stick: Stack Steck Stock Stuck
Honeycomb: Honeycamb Honeycome Heneycomb Honaycomb
Pineapple: Pinapple Pineaple Pineopple Peneapple
Hibiscus: Hibiscas Hebiscus Hibescus Hibiscos
Letter: Latter Lettor Litter Lotter
Broom: Braom Breom Bloom Broam
Fishing: Fisheng Fashing Foshing Fishong
Hook: Haok Heok Hock Hoek
Necklace: Neckless Necklece Nacklace Necklase
Scale: Scele Scole Scala Stale
Magnifying: Magnefying Magnifing Magnofying Megnifying
Lens: Lans Lins Lons Lenz
Cane: Cene Cone Cune Cana
Somaria: Somarai Samaria Semaria Somoria
Ice: Ace Ise Uce Oce
Raft: Reft Roft Rift Ruft
Castle: Castel Costle Cestle Castla
gate: gete gote gata gite
tower: tawer tewer towor towar
opened!: openad! apened! oponed! opaned!
Nothing?: Nathing? Nothang? Nuthing? Nothong?
""".strip().splitlines())}
BANK = banks.TRAP_NAMES                         # the code, and how a trap is called in a shop: {item: VERSIONS names}
PRIZES, HALF = banks.PRIZE_NAMES, 0x60          # two banks: what is on a minigame's table, as a whole text, for the items up to HALF and for the others: {item: its name, VERSIONS names of a trap}
POINTERS = 0x4100
UNKNOWN = 0xFE                                  # the place of "???" (mystery items)

# c: an item -> b: 0: it is none of the traps, or 1 to VERSIONS: which version, c: the item it looks like (as patches/bank3e.asm/chest.asm .trap and MinusLook)
CODE = """
    jp   Looks                  ; +0
    jp   Copy                   ; +3
Looks:
    ld   b, $00
    ld   a, c
    cp   %(minus)d
    jr   nc, .minus
    cp   $67                    ; TRAP_DAMAGE
    jr   z, .trap
    cp   $68                    ; the rupoors: $68, $77-$7E
    jr   z, .trap
    sub  $77
    cp   $08
    jr   c, .trap
    ld   a, c
    sub  $51                    ; a chest full of Zols looks like something, too
    cp   $06
    ret  nc
    ld   hl, .zols
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ld   c, [hl]
    jr   .version
.zols:
    db   $1B, $1C, $1D, $20, $10, $A5
.trap:
    call $27D0                  ; EnableSRAM
    ldh  a, [$FFF6]             ; hMapRoom
    ld   l, a
    swap a
    xor  l
    and  $0F
    or   LOW(TRAP_LOOKS)
    ld   l, a
    ld   h, HIGH(TRAP_LOOKS)
    ld   c, [hl]
.version:
    ldh  a, [$FFF6]
    xor  c
    and  %(versions)d - 1
    inc  a
    ld   b, a
    ret
.minus:
    sub  %(minus)d
    cp   30
    ret  nc
    ld   c, $0A                 ; bombs
    cp   9
    jr   c, .version
    ld   c, $82                 ; arrows
    cp   18
    jr   c, .version
    ld   c, $09                 ; powder
    cp   27
    jr   c, .version
    ld   c, HEARTS_ITEM
    jr   .version
; Version b of item c's name -> wCustomMessage, de: its end
Copy:
    ld   l, c
    ld   h, $00
    add  hl, hl
    add  hl, hl
    ld   a, b
    dec  a
    add  a, l
    ld   l, a
    add  hl, hl
    ld   de, $%(pointers)04X
    add  hl, de
    ld   a, [hl+]
    ld   h, [hl]
    ld   l, a
    ld   de, $C0A0              ; wCustomMessage
.copy:
    ld   a, [hl+]
    ld   [de], a
    cp   $FF
    ret  z
    inc  de
    jr   .copy
"""
# c: the item, b: 0 or which version: the text about it
PRIZE_CODE = """
Start:
    ld   l, c
    ld   h, $00
    ld   d, h
    ld   e, l
    add  hl, hl
    add  hl, hl
    add  hl, de
    ld   e, b
    add  hl, de
    add  hl, hl
    ld   de, $%04X
    add  hl, de
    ld   a, [hl+]
    ld   h, [hl]
    ld   l, a
    ld   de, $C0A0              ; wCustomMessage
.copy:
    ld   a, [hl+]
    ld   [de], a
    inc  de
    inc  a
    jr   nz, .copy
    ld   a, $C9
    jp   $2385                  ; OpenDialogInTable0
"""


def setConstants(on):
    import assembler
    assembler.const("TRAP_NAMES", 1 if on else 0)
    assembler.const("TRAP_NAMES_BANK", BANK)
    assembler.const("PRIZE_NAMES_BANK", PRIZES)
    assembler.const("PRIZE_NAMES_HALF", HALF)


def itemNames():
    """{chest item: its name}, as the shops have them (patches/bank3e.asm/itemnames.asm)"""
    import os
    with open(os.path.join(os.path.dirname(__file__), "bank3e.asm", "itemnames.asm")) as file:
        rows = re.findall(r'^ +dw +(?:M"([^"]*)"|(\w+))', file.read().split("ShopItemNamePointers:\n", 1)[1], re.M)
    from utils import _NAMES
    return {n: text.format(**_NAMES) for n, (text, label) in enumerate(rows) if text}


def versions(name):
    """All there are: each has a mistake in one word"""
    words = name.split(" ")
    return [" ".join([*words[:n], wrong, *words[n + 1:]]) for n, word in enumerate(words) for wrong in WORDS.get(word, ())]


def addNames(rom, seed):
    from assembler import Assembler
    from locations.constants import MINUS_FIRST
    from utils import formatText
    rnd = random.Random(b"trap names" + seed)
    names = {item: name for item, name in itemNames().items() if name != "Trap"}
    wrong = {item: rnd.sample(versions(name), VERSIONS) for item, name in names.items()}
    def store(number, code, rows):
        """rows: for each item the texts"""
        asm = Assembler()
        asm.process(code, base_address=0x4000, bank=number)
        asm.link()
        code = list(asm.getSections())[0].data
        assert 0x4000 + len(code) <= POINTERS and not any(rom.banks[number])
        bank, places, pointers = rom.banks[number], {}, bytearray()
        bank[:len(code)] = code
        at = POINTERS + sum(map(len, rows)) * 2
        for text in (text for row in rows for text in row):
            if text not in places:
                places[text] = at
                assert at + len(text) <= 0x8000, "too many names"
                bank[at - 0x4000:at - 0x4000 + len(text)] = text
                at += len(text)
            pointers += places[text].to_bytes(2, "little")
        bank[POINTERS - 0x4000:POINTERS - 0x4000 + len(pointers)] = pointers
    store(BANK, CODE % {"minus": MINUS_FIRST, "versions": VERSIONS, "pointers": POINTERS}, [[formatText(name) for name in wrong.get(item, ["???"] * VERSIONS)] for item in range(max(names) + 1)])
    prize = lambda name: formatText('PRIZE "%s"' % name)
    rows = [[prize(name) for name in (names.get(item, "???"), *wrong.get(item, ["???"] * VERSIONS))] for item in range(0x100)]
    store(PRIZES, PRIZE_CODE % POINTERS, rows[:HALF])
    store(PRIZES + 1, PRIZE_CODE % POINTERS, rows[HALF:])
