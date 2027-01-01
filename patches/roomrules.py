"""The rules of rooms that somebody drew (roomrules.py), and the lever that starts a room over, in the game.

A bank of its own has the code, each room's rules, and the pictures of four things the game does not have (roomdraw.py MARK, BUTTON, LEVER).
Load runs as Link comes in, once the room's objects are there and before they are drawn. Frame runs in each frame, before the doors' code
(patches/doors.py), and does the doors of a room with rules, too. The lever warps Link to where he came in: everything is as it was.

A big room (roomdraw.py) is a room for each of its screens here. All have the same rules, each with its own squares only. BOARDS keeps the
screens Link is not in (Save, as he leaves one). A rule that looks at what is there (WIDE) is due once each screen says so (R_MET). What it
does elsewhere happens as Link gets there (Late, R_SOON).

With the free camera (patches/freecamera.py) each screen has a slot of its own while Link is in there: a number of the game's (Camera).
Look works out what is on the screens around him now, for the camera's records of rooms, and draws what is different."""
import roomdraw
import roomrules
from assembler import ASM, Assembler
from patches import banks, custombanks, ownrooms, pieceart, puzzleart, roompieces

BANK = banks.ROOM_RULES
# In it: the code, the 4 tiles of each object, how solid each is, which bank each room's rules are in (0: none), where there, the rules, the pictures.
# The rules themselves are in patches/custombanks.py, in banks that have all of that again, but for the rooms' banks and the pictures
CODE, TILES, SOLID, ROOM_BANKS, DIRECTORY, DATA, PICTURES = 0x4000, 0x5C00, 0x6000, 0x6200, 0x6400, 0x6880, 0x7F00
ICE_ITEMS = 0x6800                               # and the items' tiles, then the ice's (128 bytes, in the first bank)
# In the first bank, with the free camera: for each room of our own the camera's world, 0: none. Then for each of these worlds the address of its screens'
# places: of the room's status (high byte, low), of its slot's (low, high), then 0
CAMERA_OF, CAMERA_LISTS = 0x6880, 0x6A80
STATE = 0xBF00                                   # save memory: nothing else uses it. How it stands in the room Link is in
PUSHED = 0x5AE0                                  # free: bank 3 (patches/heartPiece.py made space; patches/freecamera.py has 5AB0-5ADF)
STUB, TILE_STUB = 0x7E94, 0x0D36                 # free: bank 2, bank 0 (where patches/ownrooms.py made space)
FOR_METATILES, PHYSICS = (0x08, 0x03B0), 0x0BD4  # by object: its 4 tiles, how solid it is
OBJECTS_THERE = 0xEC                             # the game's list of tiles has that many. What comes next is the Color Dungeon's list
NEW_LIST = 0x7C00                                # so a copy of bank 8 (banks.OBJECT_TILES) has a longer one
BOARDS = 4                                       # that bank of the save memory (128 KB then): 16 bytes for each row, 128 for each screen. The game uses bank 0, patches/mapnotes.py 1 to 3
SOLVED = 0x20                                    # the room's status: all rules are done
# What the four look like: a quarter (8x8), the rest is its mirror image, or a left half (8x16). 0-3 are the colors
PRESSED_ART = """
    22222222 22221111 22113333 21331111 21311111 13111111 13111111 13111111
"""
MARK_ART = """
    11111111 13333311 13222211 13211111 13211111 13211111 11111111 11111111
"""
STEP_ART = """
    00000000 02222222 02111111 02111111 02111111 02111111 02111111 02111111
"""
LIT_ART = """
    33333333 32222222 32000000 32011111 32010000 32010000 32010000 32010000
"""
SWITCH_ART = """
    11111333 11133222 11322211 13221110 13221100 32211100 32211111 32221111
"""
STONE_ART = """
    11113333 11332222 13222222 13211111 13222222 13211112 13222222 13211111
    13222222 13211122 13222222 13222222 13222222 33333333 32222222 33333333
"""
LEVER_ART = """
    33333333 30000000 30222222 30221133 30213000 30213022 30213022 30213222
    30221333 30222132 30222132 30222133 30222222 30222222 30000000 33333333
"""
# The rolling block's three symbols: on top (and on the squares that want it), then in front
DICE_ART = """
    33333333 32222222 32222000 32220000 32220011 32220011 32220000 32222000
    32222222 32222222 33333333 31111100 31111000 31111000 31111100 33333333
    33333333 32222222 32022222 32202222 32220222 32222022 32222200 32222220
    32222220 32222222 33333333 31011111 31101111 31110111 31111001 33333333
    33333333 32222222 32000000 32222222 32000000 32222222 32000000 32222222
    32222222 32222222 33333333 31000000 31111111 31000000 31111111 33333333
"""
DICE_LIKE = 0xA7, 0xAA, 0x20            # the colors of each: as these objects
FLIP_X, FLIP_Y = 0x20, 0x40
# The ice is in the video memory's bank 1, behind what patches/bossdoors.py has there. The LoZR core gives it its colors
# (patches/tilecolors.py). For others: the palette that comes next to it, by map
ICE_TILES, ICE_PALETTES = (0x7C, 0x7D, 0x7E, 0x7F), (5, 4, 7, 7, 7, 7, 1, 7)
ITEM_TILES = (0x2C, 0x07C0)                      # what 00:2C9A copies
DICE_TILES = 0x00, 0x01, 0x02, 0x03, 0x0E, 0x0F
QUARTER = (0, FLIP_X, FLIP_Y, FLIP_X | FLIP_Y)
# {object: (its tiles, their flips, the object with the same colors, is it solid?)}
OBJECTS = {
    roomdraw.BUTTON: ((0x14, 0x15, 0x16, 0x17), (0, 0, 0, 0), 0xAA, 0x00),
    roomdraw.PRESSED: ((0x04,) * 4, QUARTER, 0xAA, 0x00),
    roomdraw.MARK: ((0x05,) * 4, QUARTER, 0x0D, 0x00),
    roomdraw.LEVER: ((0x06, 0x06, 0x07, 0x07), (0, FLIP_X, 0, FLIP_X), 0xA7, 0x01),
    roomdraw.PULLED: ((0x06, 0x06, 0x07, 0x07), (FLIP_Y, FLIP_X | FLIP_Y, FLIP_Y, FLIP_X | FLIP_Y), 0xA7, 0x01),
    roomdraw.STEP: ((0x08,) * 4, QUARTER, 0xAA, 0x00),
    roomdraw.STEPPED: ((0x09,) * 4, QUARTER, 0xAA, 0x00),
    roomdraw.LAMP: ((0x08,) * 4, QUARTER, 0xA7, 0x00),
    roomdraw.LAMP_LIT: ((0x09,) * 4, QUARTER, 0xAA, 0x00),
    roomdraw.PAD: ((0x08,) * 4, QUARTER, 0x0D, 0x00),
    roomdraw.PAD_LIT: ((0x09,) * 4, QUARTER, 0xAA, 0x00),
    roomdraw.ICE: (ICE_TILES, (0,) * 4, 0xA7, 0x00),
    roomdraw.SWITCH: ((0x10, 0x11, 0x12, 0x13), (0,) * 4, 0x0D, 0x01),  # (the crystals on them: patches/roompieces.py Draw)
    roomdraw.SWITCHED: ((0x10, 0x11, 0x12, 0x13), (0,) * 4, 0x0D, 0x01),
    roomdraw.STONE: ((0x0C, 0x0C, 0x0D, 0x0D), (0, FLIP_X, 0, FLIP_X), 0xA7, 0x01),
    roomdraw.GEM: ((0x10, 0x11, 0x12, 0x13), (0,) * 4, 0x0D, 0x00),
    roomdraw.ICE_GEM: (ICE_TILES, (0,) * 4, 0xA7, 0x00),
    roomdraw.HIDDEN_FLOOR: ((0x7E,) * 4, (0,) * 4, 0x01, 0x00),
    roomdraw.HIDDEN_PIT: ((0x10, 0x11, 0x12, 0x13), (0,) * 4, 0x0D, 0x50),
    roomdraw.RAFT: ((0x04,) * 4, QUARTER, 0xA7, 0x00),
    **{number: ((DICE_TILES[top],) * 2 + (DICE_TILES[front + 3],) * 2, (0, FLIP_X) * 2, (DICE_LIKE[top],) * 2 + (DICE_LIKE[front],) * 2, 0x01)
       for number, (top, front) in roomdraw.DICE.items()},
    **{number: ((DICE_TILES[n],) * 4, QUARTER, DICE_LIKE[n], 0x00) for n, number in enumerate(roomdraw.TARGETS)},
}

CODE_ASM = """
BANK_SELF   := $%02X
ICE_ITEMS   := $%04X
TILES       := $%04X
ROOM_BANKS  := $%04X
DIRECTORY   := $%04X
OWN_MAP     := $%04X            ; hOwnMap, hOwnRoom (patches/ownrooms.py)
OWN_ROOM    := $%04X
REC_MAP     := $%04X            ; the slot of the game that it is in, and where its chest is
REC_ROOM    := $%04X
REC_SPOT    := $%04X
R_ON        := $%04X            ; $5A: this room has rules or a lever
R_FLAGS     := R_ON + 1         ; bit 0: it has rules, 1: it shuts as Link comes in, 2: a rule wants an arrow, 4: it has something of patches/roompieces.py
R_LEVER     := R_ON + 2         ; its cell (y, x: a digit each), $FF: none
R_COUNT     := R_ON + 3
R_ALL       := R_ON + 4         ; a bit for each rule
R_RULES     := R_ON + 5         ; where they are
R_DONE      := R_ON + 7         ; a bit for each that is done
R_DOOR      := R_ON + 8         ; 0: open, 1: they shut once Link is in, 2: shut
R_ROW       := R_ON + 9
R_DO        := R_ON + 10        ; what is being done (0: nothing)
R_STEP      := R_ON + 12        ; and how much of it is
R_SOLVED    := R_ON + 13
R_LAST      := R_ON + 14        ; the cell Link stood on in the last frame
R_X         := R_ON + 15        ; where he came in
R_Y         := R_ON + 16
R_WRONG     := R_ON + 17        ; the rule (from 1) whose buttons come up again
R_STARTED   := R_ON + 18
R_PRESSED   := R_ON + $18       ; for each rule, a bit for each of its buttons
R_FIXED     := R_ON + $20       ; a bit for each cell with a block that can't be pushed (a word for each row)
R_TIME      := R_ON + $40       ; frames until the room starts over (0: no hurry)
R_TIMED     := R_ON + $42       ; unless this rule is done (its bit)
R_SHOW      := R_ON + $43       ; which pad flashes
R_BACK      := R_ON + $44       ; the rule (from 1) whose tiles turn back
R_LAMPS     := R_ON + $45       ; how many lamps still switch, and around which cell
R_LAMP      := R_ON + $46
R_PATH      := R_ON + $47       ; the moving floor: its squares (0: none), how many, where it is, which way it goes, when it goes on
R_PATHS     := R_ON + $49
R_AT        := R_ON + $4A
R_WAY       := R_ON + $4B
R_WAIT      := R_ON + $4C
R_ICE       := R_ON + $4D       ; Link slides: hLinkDirection + 1
R_DICE      := R_ON + $50       ; the rolling blocks and the mirrors to push, up to 7: the cell of each ($FF: none), and which of DICE it is (6, 7: MIRRORS)
DICE_END    := $5E            ; (the low byte of where they end)
R_BANK      := $%04X            ; the bank of this room's rules, 0: none
R_GROUP     := R_ON + $60       ; the number of the big room, 0: it is none
R_HERE      := R_ON + $61       ; which screen this is, how many there are, on which sides it goes on (up, down, left, right: a bit each)
R_SCREENS   := R_ON + $62
R_GOES      := R_ON + $63
R_ROOMS     := R_ON + $64       ; where the numbers of all its rooms are: map, room
R_STAY      := R_ON + $66       ; $A5: he left a screen of it just now
R_SOON      := R_ON + $67       ; a bit for each rule whose enemies still have to come here
R_ONLY      := R_ON + $68       ; not 0: of what this rule does only the enemies
R_FROM      := R_ON + $69       ; the map and room he came in by
R_FULL      := R_ON + $6B       ; all bits of the rule that is looked at, and how many of its squares are here
R_LOCAL     := R_ON + $6C
R_RAFT      := R_ON + $6D       ; the screen with the moving floor
R_PREV      := R_ON + $6F       ; the screen he left last
R_MET       := R_ON + $70       ; for each screen, a bit for each rule: nothing is missing there
R_THERE     := R_ON + $80       ; for each screen, a bit for each rule: what it does is done there
R_CAM       := R_ON + $90       ; with the free camera: where its screens are, 6 bytes each: base (its objects, its entities), rules, R_GOES, a bit for each enemy that K wants beaten
R_LOOK      := R_ON + $92       ; the next room of the camera's window (0-8) to look at, 9: none
R_BUILD     := R_ON + $93       ; not 0: Look works on a screen that Link is not in
R_DRAWS     := R_ON + $94       ; not 0: it draws what is different
R_SPOT      := R_ON + $95       ; then: where its chest is
R_ENTITIES  := R_ON + $96       ; the address of R_LIST
R_BESIDE    := R_ON + $CA       ; the screens above, below, to the left and right ($FF: none)
R_EYE       := R_ON + $CE       ; not 0: this one is with the free camera
R_PUT       := R_ON + $CF       ; Build puts a block there: its cell ($FF: no), and the object
R_WAS       := R_ON + $D1       ; a big room: not 0: all was done already when he came in
R_CROSS     := $BFD2            ; a block was pushed over the line (PUSHED): not 0, and where it is (hIntersectedObjectLeft, Top, hMapRoom)
R_LIVE      := R_ON + $D6       ; not 0: OBJECTS has this screen (a warp has Link leave the room he goes to, too, before it is there)
R_LIST      := R_ON + $98       ; up to 49 bytes: the entities of a screen next to Link's
BOARDS      := $04
FIRST_BANK  := $%02X
ENTER       := $%04X            ; patches/custombanks.py
LEAVE       := $%04X
OUT         := $%04X
BACK        := $%04X
CAMERA_NOW  := $%04X            ; patches/ownrooms.py CAMERA: the world, then for each screen what its slot had: 16 status, 16 beaten enemies
CAMERA_OF   := $%04X
CAMERA_LISTS := $%04X
FIRST_WORLD := $%02X
CAM_ON      := $DD46            ; patches/freecamera.py: ACTIVE, OPENB, WINROOMS, DRAWN_L, R, T, B, ROOM_X0, Y0
CAM_OPEN    := $DD24
CAM_ROOMS   := $DDC0
CAM_DRAWN   := $DD42
CAM_X0      := $DD47
REC_USED    := $DC88            ; WRAM bank 7
REC_NEXT    := $DDC9
KEEP_STATE  := $CC60            ; only used within Look: the state, Link's objects, those of the screen as the camera has them without a record
KEEP_OBJECTS := $CCD0
KEEP_BASE   := $CD20
OLD_MAP     := $%04X            ; the map he comes from, 0: one of the game (patches/ownrooms.py)
CLEARED     := $%04X
DICE        := $F6
MIRRORS     := $%02X
SUN_LIT     := $%02X
PIECES_BANK := $%02X            ; patches/roompieces.py
N_PLATFORM  := $C5FD            ; patches/newitems.py
N_HIT       := $C5FE
ICE_BLOCK   := $8A            ; roomdraw.py
V_MEET      := $B9A1            ; patches/roompuzzles.py: what is done there, for the rules from THERE on
THERE       := $13
S_MODE      := $B580
V_DROPS     := $B9C0            ; what fell to another floor: how many bytes of these there are
PICTURE     := $C7
TWIN        := $50
CART_ON     := $%04X
CART_TILE   := $%02X
CART_FRONT  := $%02X
TARGETS     := $FC
SOLID       := $%04X
STEP        := $%02X
STEPPED     := $%02X
LAMP        := $%02X
LAMP_LIT    := $%02X
PAD         := $%02X
PAD_LIT     := $%02X
ICE         := $%02X
SWITCH      := $%02X
SWITCHED    := $%02X
STONE       := $%02X
RAFT        := $%02X
GEM         := $%02X
ICE_GEM     := $%02X
HIDDEN_FLOOR := $%02X
HIDDEN_PIT  := $%02X
HANDLE      := $%02X            ; (an entity)
PIT         := $01
SOLVED      := $%02X
STATUS_PAGE := $%02X
BLOCK       := $%02X
PUSH_BLOCK  := $%02X
LIT         := $%02X
FLOOR       := $%02X
CHEST       := $%02X
MARK        := $02
BUTTON      := $%02X
PRESSED     := $%02X
PULLED      := $%02X
OBJECTS     := $D711            ; wRoomObjects: rows are 16 apart

; A rule: 0 its length, 1 WHEN, 2 the bits of the rules it waits for, 3 where in it is what it does, 4 within how many seconds, 5 how many cells,
; 6 the cells (y, x: a digit each), for G also what is there at first. Then what it does: 1 D, 2 C, 3 L, 4 F (tile, how many, cells), 5 E,
; 6 Y (how many, each cell and what is under it), 7 M (the text's address), 8 R, 0: the end
""" % (BANK, ICE_ITEMS, TILES, ROOM_BANKS, DIRECTORY, ownrooms.HRAM, ownrooms.HRAM + 1, ownrooms.RECORD, ownrooms.RECORD + 1, ownrooms.RECORD + ownrooms.SPOT, STATE, STATE + 0x5F, BANK, custombanks.ENTER, custombanks.LEAVE, custombanks.OUT, custombanks.BACK, ownrooms.CAMERA, CAMERA_OF, CAMERA_LISTS, ownrooms.FIRST_WORLD, ownrooms.HRAM + 2, ownrooms.CLEARED, roomdraw.MIRRORS[0], roomdraw.SUN_LIT, banks.ROOM_PIECES, roompieces.STATE + 12, pieceart.pool().sprites["cart"], pieceart.pool().sprites["front"], SOLID, roomdraw.STEP, roomdraw.STEPPED, roomdraw.LAMP, roomdraw.LAMP_LIT,
       roomdraw.PAD, roomdraw.PAD_LIT, roomdraw.ICE, roomdraw.SWITCH, roomdraw.SWITCHED, roomdraw.STONE, roomdraw.RAFT,
       roomdraw.GEM, roomdraw.ICE_GEM, roomdraw.HIDDEN_FLOOR, roomdraw.HIDDEN_PIT, roomdraw.HANDLE, SOLVED, ownrooms.STATUS >> 8,
       roomdraw.BLOCK, roomdraw.PUSH_BLOCK, roomdraw.LIT, roomdraw.FLOOR, roomdraw.CHEST, roomdraw.BUTTON, roomdraw.PRESSED, roomdraw.PULLED) + """
    jp   Frame                  ; +0
    jp   Load                   ; +3
    jp   Gems                   ; +6
#IF ROOM_PIECES
    jp   LoadAll                ; +9
#ELSE
    jp   LoadHere               ; +9
#ENDIF
    jp   LoadIce                ; +12
    jp   Save                   ; +15
#IF BIG_ROOMS
    jp   List                   ; +18
    jp   Camera                 ; +21
    jp   Around                 ; +24
#ENDIF

; -> [hMultiPurpose0]: 1: the doors here are not for patches/doors.py
Frame:
    call $27D0                  ; EnableSRAM (the game turns it off in each frame)
    ld   a, [R_ON]
    cp   $5A
    ld   a, $00
    jr   nz, .set
    ld   a, [S_MODE]            ; (all waits while he plays the ocarina: patches/roomsongs.py)
    sub  $51
    cp   $04
    call nc, Run
    ld   a, [R_FLAGS]
    and  $01
.set:
    ldh  [$FFD7], a
    ret

Run:
    ld   a, [R_STARTED]
    cp   $02
    ret  z
    and  a
    jr   nz, .started
    inc  a
    ld   [R_STARTED], a
    ldh  a, [$FF98]             ; hLinkPositionX, Y
    ld   [R_X], a
    ldh  a, [$FF99]
    ld   [R_Y], a
    ldh  a, [OWN_MAP]
    ld   [R_FROM], a
    ldh  a, [OWN_ROOM]
    ld   [R_FROM + 1], a
.started:
#IF BIG_ROOMS
    call Watch
    call Crossed
    call Hold
#ENDIF
    call Lever
    call Underfoot
    call Ice
#IF ROOM_PIECES
    ld   c, $00
    call Pieces
    ld   a, [R_FLAGS]           ; (without rules, too: blocks and mirrors can be pushed again and again)
    and  $11
    cp   $10
    jr   nz, .rules
    call Dice
    jp   Blocks
.rules:
#ENDIF
    ld   a, [R_FLAGS]
    rra
    ret  nc
    call Doors
    call Torches
    call Dice
    call Raft
    call Stone
    call Blocks
    ld   a, [R_SOLVED]
    and  a
    ret  nz
    ld   a, [R_FLAGS]
    bit  2, a
    jr   z, .noArrow
    ld   a, $0F                 ; wRoomEvent: TRIGGER_SHOOT_STATUE_EYE, and nothing happens
    ld   [$C18E], a
.noArrow:
    call Hurry
    ld   a, [R_DO + 1]
    and  a
    jp   nz, Act
    ld   a, [R_SOON]
    and  a
    jp   nz, Late
    ld   a, [R_WRONG]
    and  a
    jp   nz, Wrong
    ld   a, [R_LAMPS]
    and  a
    jp   nz, Lamps
    ld   a, [R_BACK]
    and  a
    jp   nz, Back
    call Switches
    call Handles
    call Buttons
    call Pads
    jp   Rules

#IF ROOM_PIECES
; With what patches/roompieces.py does. c: what of it (0: Frame, 3: Load)
LoadAll:
    call LoadHere
    ld   c, $03
Pieces:
    ld   a, [R_FLAGS]
    bit  4, a
    ret  z
    ld   a, [$DE04]             ; (somebody can be on the way back already)
    push af
    call .there
    pop  af
    ld   [$DE04], a
    ret
.there:
    ld   hl, BACK
    push hl
    ld   hl, $0BD7              ; Farcall
    push hl
    ld   hl, $DE01              ; its bank, address (high, low), and this one
    ld   a, PIECES_BANK
    ld   [hl+], a
    ld   a, $40
    ld   [hl+], a
    ld   a, c
    ld   [hl+], a
    ld   [hl], BANK_SELF
    jp   OUT
#ENDIF
#IF ROOM_PIECES
; As Pieces, in code that runs in the first of these banks (an entity's, or as he leaves): there it is as anywhere else
PiecesPlain:
    ld   a, [$DE04]
    push af
    ld   hl, $DE01              ; Farcall
    ld   a, PIECES_BANK
    ld   [hl+], a
    ld   a, $40
    ld   [hl+], a
    ld   a, c
    ld   [hl+], a
    ld   [hl], BANK_SELF
    call $0BD7
    pop  af
    ld   [$DE04], a
    ret
#ENDIF
; a: an object -> carry: it can be pushed, with a picture, a: which one (R_DICE). Keeps all else
DieOf:
    sub  DICE
    cp   $06
    ret  c
    add  a, DICE - MIRRORS
    cp   $02
    ret  nc
    add  a, $06
    scf
    ret
; and back
DieObject:
    cp   $06
    jr   c, .die
    add  a, MIRRORS - 6
    ret
.die:
    add  a, DICE
    ret

; b -> a: 1 << b. Keeps bc, de, hl
BitOf:
    push bc
    ld   a, $01
    inc  b
.next:
    dec  b
    jr   z, .done
    add  a, a
    jr   .next
.done:
    pop  bc
    ret

; e: a cell -> hl: the object there. Keeps bc, de
Object:
    ld   h, HIGH(OBJECTS)
    ld   a, e
    add  a, LOW(OBJECTS)
    ld   l, a
    ret

; b -> hl: that rule. Keeps bc
Rule:
    push bc
    ld   a, [R_RULES]
    ld   l, a
    ld   a, [R_RULES + 1]
    ld   h, a
    inc  b
.next:
    dec  b
    jr   z, .done
    ld   e, [hl]
    ld   d, $00
    add  hl, de
    jr   .next
.done:
    pop  bc
    ret

; a: an object, e: a cell -> it is there, on the screen, too. Keeps nothing
Put:
    ld   c, a
#IF BIG_ROOMS
    ld   a, [R_BUILD]           ; (not a screen that he sees)
    and  a
    jr   z, .here
    call Object
    ld   [hl], c
    ret
.here:
#ENDIF
    ld   a, e
    and  $0F
    swap a
    ldh  [$FFCE], a             ; hIntersectedObjectLeft, Top
    ld   a, e
    and  $F0
    ldh  [$FFCD], a
    call Object
    ld   [hl], c
.at:                            ; c: the object, its place in hIntersectedObjectLeft, Top
    ld   a, c
    ld   [$DDD8], a
    ld   l, c
    ld   h, $00
    add  hl, hl
    add  hl, hl
    ld   de, TILES
    add  hl, de
    push hl
    call $2887                  ; its BG address: hIntersectedObjectBGAddressHigh, Low
    ld   a, [$D600]             ; wDrawCommandsSize
    ld   e, a
    ld   d, $00
    ld   hl, $D601              ; wDrawCommand
    add  hl, de
    add  a, $0A
    ld   [$D600], a
    pop  de
    ld   c, $00
.half:
    ldh  a, [$FFCF]
    ld   [hl+], a
    ldh  a, [$FFD0]
    add  a, c
    ld   [hl+], a
    ld   a, $81
    ld   [hl+], a
    ld   a, [de]
    ld   [hl+], a
    inc  de
    inc  de
    ld   a, [de]
    ld   [hl+], a
    dec  de
    inc  c
    ld   a, c
    cp   $02
    jr   nz, .half
    ld   [hl], $00
    ld   hl, BACK
    push hl
    ld   hl, $091D              ; (its colors)
    push hl
    ld   a, BANK_SELF
    jp   OUT

; ---- Link comes in
Load:
    call $27D0
    call .room
    ld   de, ROOM_BANKS
    add  hl, de
    ld   a, [hl]
    ld   [R_BANK], a
    and  a
    jp   z, Clear
    ld   b, a
    ld   a, BANK_SELF
    push af
    ld   hl, LEAVE
    push hl
    ld   de, $4009              ; LoadHere, there
    ld   a, b
    jp   ENTER
.room:
    ldh  a, [OWN_MAP]
    and  $01
    ld   h, a
    ldh  a, [OWN_ROOM]
    ld   l, a
    ret
LoadHere:
    call Load.room
    add  hl, hl
    ld   de, DIRECTORY
    add  hl, de
    ld   a, [hl+]
    ld   h, [hl]
    ld   l, a
    ld   a, [hl+]               ; which big room it is, 0: none
    and  a
    jr   nz, .big
    push hl
    call Clear
    pop  hl
    jp   .own
.big:
    ld   b, a
    ld   a, [R_STAY]
    cp   $A5
    jr   nz, .new
    ldh  a, [OLD_MAP]
    and  a
    jr   z, .new
    ld   a, [R_GROUP]
    cp   b
    jr   z, .stays
.new:
    push hl
    push bc
    call Clear
    ld   a, BOARDS              ; (no screen was there yet)
    di
    ld   [$4000], a
    ld   hl, $A00C
    ld   de, $0080
    ld   b, $10
    xor  a
.board:
    ld   [hl], a
    add  hl, de
    dec  b
    jr   nz, .board
    ld   [$4000], a
    ei
    pop  bc
    pop  hl
#IF ROOM_PIECES
    xor  a
    ld   [V_DROPS], a
#ENDIF
    ld   a, b
    ld   [R_GROUP], a
    ldh  a, [$FFF8]
    and  SOLVED
    ld   [R_WAS], a
    push hl
    inc  hl
    inc  hl
    inc  hl
    ld   de, R_MET
    ld   b, $10
.met:
    ld   a, [hl+]
    ld   [de], a
    inc  e
    dec  b
    jr   nz, .met
    pop  hl
.stays:
    xor  a
    ld   [R_STAY], a
    ld   [R_SOON], a
    ld   [R_ONLY], a
    ld   [R_STEP], a
    ld   [R_WRONG], a
    ld   [R_LAMPS], a
    ld   [R_BACK], a
    ld   de, R_HERE
    ld   b, $03                 ; R_HERE, R_SCREENS, R_GOES
.where:
    ld   a, [hl+]
    ld   [de], a
    inc  e
    dec  b
    jr   nz, .where
    ld   de, $0010
    add  hl, de
    ld   de, R_BESIDE
    ld   b, $04
.beside:
    ld   a, [hl+]
    ld   [de], a
    inc  e
    dec  b
    jr   nz, .beside
    ld   a, $FF
    ld   [R_PUT], a
    ld   a, l
    ld   [R_ROOMS], a
    ld   a, h
    ld   [R_ROOMS + 1], a
    inc  hl
    inc  hl
    ld   a, [hl-]
    ld   [R_EYE], a
    and  a
    call nz, Bright
    dec  hl
    ld   a, [R_SCREENS]
    ld   e, a
    ld   d, $00
    add  hl, de
    add  hl, de
    add  hl, de
    ld   a, [hl+]
    ld   [R_CAM], a
    ld   a, [hl+]
    ld   [R_CAM + 1], a
.own:
    ld   de, R_ON
    ld   a, $5A
    ld   [R_LIVE], a
    ld   [de], a
    inc  e
    ld   b, $04                 ; R_FLAGS, R_LEVER, R_COUNT, R_ALL
.head:
    ld   a, [hl+]
    ld   [de], a
    inc  e
    dec  b
    jr   nz, .head
    ld   e, LOW(R_FIXED)
    ld   b, $10
.fixed:
    ld   a, [hl+]
    ld   [de], a
    inc  e
    dec  b
    jr   nz, .fixed
    ld   b, [hl]                ; what the ROM can't have: each cell, and what is there
    inc  hl
    inc  b
    jr   .thing
.place:
    ld   a, [hl+]
    ld   e, a
    ld   a, [hl+]
    push hl
    ld   c, a
    call Object
    ld   [hl], c
    pop  hl
.thing:
    dec  b
    jr   nz, .place
    ld   a, l
    ld   [R_RULES], a
    ld   a, h
    ld   [R_RULES + 1], a
    ld   a, $FF
    ld   [R_LAST], a
    ld   hl, R_DICE
    ld   b, $07
.noDice:
    ld   [hl+], a
    inc  l
    dec  b
    jr   nz, .noDice
    ld   a, [R_GROUP]
    and  a
    call nz, Board
#IF BIG_ROOMS
    ld   a, [R_CAM + 1]
    and  a
    call nz, Came
#ENDIF
    ; the rolling blocks: from what is in the room now
    ld   bc, $5000
    ld   de, R_DICE
    ld   hl, OBJECTS
.die:
    ld   a, [hl]
    call DieOf
    jr   nc, .noDie
    push af
    ld   a, l
    sub  LOW(OBJECTS)
    ld   [de], a
    inc  e
    pop  af
    ld   [de], a
    inc  e
.noDie:
    inc  l
    inc  c
    ld   a, c
    cp   $0A
    jr   nz, .sameRow
    ld   c, $00
    ld   a, l
    add  a, $06
    ld   l, a
.sameRow:
    dec  b
    jr   nz, .die
    ld   a, [R_FLAGS]
    ld   b, a
    and  $01
    ret  z
    ldh  a, [$FFF8]             ; hRoomStatus
    and  SOLVED
    jr   z, .notAll
    call AsLeft
    jr   nz, .solved
    xor  a
    ld   [R_DOOR], a
    ret
.notAll:
    ld   a, [R_STARTED]         ; (a big room: another screen of it)
    and  a
    jr   nz, .again
    ld   a, b
    rra
    and  $01
    ld   [R_DOOR], a
    ret
.again:
    ld   a, [R_DOOR]            ; the doors of this one shut, too
    and  a
    ret  z
    cp   $10                    ; (they are)
    ld   a, $02
    jr   z, .door
    ld   a, $01
.door:
    ld   [R_DOOR], a
    ret
.solved:                        ; all of it is as he left it
    xor  a
    ld   [R_DOOR], a
    ld   [R_DO + 1], a
    ld   a, $01
    ld   [R_SOLVED], a
Looked:                         ; what all rules did, at once
    ld   b, $00
.rule:
    ld   a, [R_COUNT]
    cp   b
    ret  z
    call Rule
    push bc
    ld   d, h
    ld   e, l
    inc  hl
    ld   a, [hl+]
    inc  hl
    ld   c, [hl]                ; (where what it does is)
    inc  hl
    inc  hl
    inc  hl
    push hl
    ld   hl, .looks             ; what its squares look like once it is done
    add  a, l
    ld   l, a
    jr   nc, .look
    inc  h
.look:
    ld   a, [hl]
    pop  hl
    and  a
    jr   z, .does
    push de
    ld   d, a
    ld   b, [hl]
    inc  hl
    inc  b
    jr   .button2
.button:
    ld   a, [hl+]
    ld   e, a
    push hl
    call Object
    ld   a, d
    inc  a                      ; ($FF: a gem, on floor or ice)
    ld   a, d
    jr   nz, .plain
    ld   a, [hl]
    cp   ICE_GEM
    ld   a, FLOOR
    jr   nz, .plain
    ld   a, ICE
.plain:
    ld   [hl], a
    pop  hl
.button2:
    dec  b
    jr   nz, .button
    pop  de
.does:
    ld   l, c
    ld   h, $00
    add  hl, de
    call Does
    pop  bc
    inc  b
    jp   .rule
.looks:
    db   0, 0, PRESSED, PRESSED, 0, 0, 0, 0, 0, PAD_LIT, STEPPED, LAMP_LIT, FLOOR, SWITCHED, 0, 0, $FF, 0, SUN_LIT, 0, 0, 0, 0

; hl: what a rule does -> its squares, chest and moving floor here, at once (before the room is drawn). Carry: there are enemies, too
Does:
    ld   b, $00
    push bc
.do:
    ld   a, [hl+]
    and  a
    jr   z, .end
    cp   $02
    jr   z, .chest
    cp   $04
    jr   c, .do
    cp   $08
    jr   z, .do
    cp   $07
    jr   z, .text
    cp   $06
    jr   z, .path
    cp   $09
    jr   z, .elsewhere
    cp   $05
    jr   nz, .squares
    pop  bc
    inc  b
    push bc
.squares:
    ld   c, a
    ld   a, [hl+]               ; the tile
    ld   d, a
    ld   b, [hl]
    inc  hl
.cell:
    ld   a, [hl+]
    ld   e, a
    ld   a, c
    cp   $04
    jr   nz, .enemy
    push hl
    call Object
    ld   [hl], d
    pop  hl
.enemy:
    dec  b
    jr   nz, .cell
    jr   .do
.text:
    inc  hl
    inc  hl
    jr   .do
.path:
    ld   a, [R_BUILD]
    and  a
    jr   nz, .noRaft
    call StartRaft
    jr   .do
.noRaft:
    ld   c, [hl]
    inc  hl
    ld   b, $00
    add  hl, bc
    add  hl, bc
    jr   .do
.elsewhere:
    ld   c, [hl]
    inc  hl
    ld   b, $00
    add  hl, bc
    jr   .do
.end:
    pop  bc
    ld   a, b
    and  a
    ret  z
    scf
    ret
.chest:
#IF BIG_ROOMS
    ld   a, [R_BUILD]
    and  a
    jr   nz, .chestThere
#ENDIF
    ldh  a, [$FFF8]
    and  $10                    ; (he has what was in it: the game shows it open)
    jr   nz, .do
    push hl
    ld   a, [REC_SPOT]
    ld   e, a
    call Object
    ld   [hl], CHEST
    pop  hl
    jr   .do
#IF BIG_ROOMS
.chestThere:
    push hl
    ld   a, [R_SPOT]
    ld   e, a
    call Object
    ld   a, [hl]
    cp   $A1
    jr   z, .open
    ld   [hl], CHEST
.open:
    pop  hl
    jp   .do
#ENDIF

Clear:
    ld   hl, R_ON
    ld   b, $5E
    xor  a
.one:
    ld   [hl+], a
    dec  b
    jr   nz, .one
    ld   l, LOW(R_GROUP)
    ld   b, $38
.two:
    ld   [hl+], a
    dec  b
    jr   nz, .two
#IF BIG_ROOMS
    ld   [R_EYE], a
    ld   [R_CROSS], a
#ENDIF
    ret

; ---- A big room
; This screen as he left it, and what rules did here since
Bright:                         ; wC3CD: how dark the unlit torches make it. Here each screen would have its own light
    xor  a
    ld   [$C3CD], a
    ret
; -> z: a big room that he solved just now. It is as it is until he leaves it
AsLeft:
    ld   a, [R_GROUP]
    and  a
    ld   a, $01
    jr   z, .single
    ld   a, [R_WAS]
.single:
    and  a
    ret
Board:
    ldh  a, [$FFF8]             ; (all is done: as any other room)
    and  SOLVED
    jr   z, .build
    call AsLeft
    ret  nz
.build:
    call .where
    ld   a, l
    or   $0C
    ld   l, a
    di
    ld   a, BOARDS
    ld   [$4000], a
    ld   b, [hl]
    xor  a
    ld   [$4000], a
    ei
    ld   a, b
    cp   $A5
    call z, .restore
    ; the buttons that he has to press in order came up again?
    ld   d, $03                 ; O
    call Open
    call c, .buttons
    ; the rules that are done, but not here
    ld   hl, R_THERE
    ld   a, [R_HERE]
    add  a, l
    ld   l, a
    ld   a, [R_DONE]
    ld   b, a
    ld   c, [hl]
    ld   a, [R_BUILD]
    and  a
    jr   nz, .notHere
    ld   [hl], b
.notHere:
    ld   a, c
    cpl
    and  b
    ld   c, a
    ld   b, $00
.rule:
    srl  c
    jr   nc, .next
    push bc
    call Rule
    ld   d, h
    ld   e, l
    inc  hl
    inc  hl
    inc  hl
    ld   l, [hl]
    ld   h, $00
    add  hl, de
    call Does
    pop  bc
    jr   nc, .next
    call BitOf
    ld   e, a
    ld   a, [R_SOON]
    or   e
    ld   [R_SOON], a
.next:
    inc  b
    ld   a, b
    cp   $08
    jr   nz, .rule
    ret
.where:                         ; -> hl: its place in BOARDS
    ld   a, [R_HERE]
    ld   h, a
    ld   l, $00
    srl  h
    rr   l
    ld   a, h
    add  a, $A0
    ld   h, a
    ret
.buttons:                       ; b: the rule, hl: how many squares, and these with their bits
    ld   a, b
    add  a, LOW(R_PRESSED)
    ld   e, a
    ld   d, HIGH(R_PRESSED)
    ld   a, [de]
    ld   d, a
    ld   c, [hl]
    inc  hl
    ld   b, c
.button:
    ld   a, [hl+]
    push hl
    push af
    ld   a, l
    add  a, b
    dec  a
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ld   a, [hl]                ; its bit
    and  d
    pop  hl
    ld   e, h
    jr   nz, .down
    call Object
    ld   a, [hl]
    cp   PRESSED
    jr   nz, .down
    ld   [hl], BUTTON
.down:
    pop  hl
    dec  c
    jr   nz, .button
    ret
.restore:
    ld   a, [R_DOOR]            ; the doors are shut: its walls, too
    cp   $02
    jr   nz, .open
    ld   a, $0F
    ld   [R_GOES + 11], a       ; (R_ON + $6E: as R_GOES)
    inc  a
    ld   [R_DOOR], a            ; (16: they are, here)
    jr   .walls
.open:
    ld   a, [R_GOES]
    ld   [R_GOES + 11], a
.walls:
    call .where
    ld   d, h
    ld   e, l
    ld   c, $00                 ; the row
.row:
    ld   a, [R_GOES + 11]
    ld   b, a
    ld   a, c
    and  a
    jr   nz, .notFirst
    bit  0, b
    jr   z, .skip
.notFirst:
    cp   $07
    jr   nz, .notLast
    bit  1, b
    jr   z, .skip
.notLast:
    ld   a, c
    swap a
    add  a, LOW(OBJECTS)
    ld   l, a
    ld   h, HIGH(OBJECTS)
    push de
    push bc
    ld   c, $00                 ; the column
    di
    ld   a, BOARDS
    ld   [$4000], a
.cell:
    ld   a, c
    and  a
    jr   nz, .notLeft
    bit  2, b
    jr   z, .leave
.notLeft:
    cp   $09
    jr   nz, .put
    bit  3, b
    jr   z, .leave
.put:
    ld   a, [de]
    ld   [hl], a
.leave:
    inc  hl
    inc  de
    inc  c
    ld   a, c
    cp   $0A
    jr   nz, .cell
    xor  a
    ld   [$4000], a
    ei
    pop  bc
    pop  de
.skip:                          ; R_FIXED is behind the row
    push de
    ld   a, e
    add  a, $0A
    ld   e, a
    di
    ld   a, BOARDS
    ld   [$4000], a
    ld   a, [de]
    ld   h, a
    inc  de
    ld   a, [de]
    ld   l, a
    xor  a
    ld   [$4000], a
    ei
    ld   a, c
    add  a, a
    add  a, LOW(R_FIXED)
    ld   e, a
    ld   d, HIGH(R_FIXED)
    ld   a, h
    ld   [de], a
    inc  de
    ld   a, l
    ld   [de], a
    pop  de
    ld   a, e
    add  a, $10
    ld   e, a
    inc  c
    ld   a, c
    cp   $08
    jr   nz, .row
    ret

; Link leaves a screen
Save:
    call $27D0
    ld   a, [R_ON]
    cp   $5A
    ret  nz
    ld   a, [R_GROUP]
    and  a
    ret  z
    ld   a, [R_LIVE]
    and  a
    ret  z
    xor  a
    ld   [R_LIVE], a
    ld   a, $A5
    ld   [R_STAY], a
    ld   a, [R_HERE]
    ld   [R_PREV], a
    ld   hl, R_DICE             ; rolling blocks: with what they show
.die:
    ld   a, [hl+]
    cp   $FF
    jr   z, .noDie
    ld   e, a
    ld   a, [hl+]
    call DieObject
    ld   d, a
    push hl
    call Object
    ld   [hl], d
    pop  hl
    ld   a, l
    cp   DICE_END
    jr   nz, .die
.noDie:
#IF ROOM_PIECES
    ld   a, [R_FLAGS]
    bit  4, a
    ld   c, $0F                 ; LeavePuzzles
    call nz, PiecesPlain
#ENDIF
SaveBoard:
    call Board.where
    ld   d, h
    ld   e, l
    ld   c, $00
.row:
    ld   a, c
    add  a, a
    add  a, LOW(R_FIXED)
    ld   l, a
    ld   h, HIGH(R_FIXED)
    ld   a, [hl+]
    ld   h, [hl]
    ld   l, a
    push hl
    ld   a, c
    swap a
    add  a, LOW(OBJECTS)
    ld   l, a
    ld   h, HIGH(OBJECTS)
    ld   b, $0A
    di
    ld   a, BOARDS
    ld   [$4000], a
.cell:
    ld   a, [hl+]
    ld   [de], a
    inc  de
    dec  b
    jr   nz, .cell
    pop  hl
    ld   a, l
    ld   [de], a
    inc  de
    ld   a, h
    ld   [de], a
    inc  de
    ld   a, $A5                 ; (in each row, the first is the one that counts)
    ld   [de], a
    xor  a
    ld   [$4000], a
    ei
    inc  de
    inc  de
    inc  de
    inc  de
    inc  c
    ld   a, c
    cp   $08
    jr   nz, .row
    ret

; a: R_SOON -> the first of these rules brings its enemies
Late:
    ld   c, a
    ld   b, $00
.next:
    srl  c
    jr   c, .found
    inc  b
    jr   .next
.found:
    call BitOf
    cpl
    ld   c, a
    ld   a, [R_SOON]
    and  c
    ld   [R_SOON], a
    ld   a, $01
    ld   [R_ONLY], a
    call Rule
    jp   Rules.start

; ---- The lever
Lever:
    ld   a, [R_LEVER]
    cp   $FF
    ret  z
    ld   e, a
    call Looks
    ret  nc
    ld   a, PULLED
    call Put
    ld   a, $11                 ; NOISE_SFX_RUMBLE
    ldh  [$FFF4], a

; Everything here starts over: Link warps to where he came in
Restart:
    ld   a, [REC_ROOM]          ; wEntitiesClearedRooms: its enemies come back
    ld   l, a
    ld   h, $CF
    ld   [hl], $00
    ld   a, [R_GROUP]           ; a big room: those of all screens
    and  a
    jr   z, .warp
    ld   hl, CLEARED
    ld   b, $06
    xor  a
    ld   [R_GROUP], a
.screen:
    ld   [hl+], a
    dec  b
    jr   nz, .screen
.warp:
    ld   hl, $D401              ; wWarp0MapCategory, Map, Room, DestinationX, Y
    ld   a, $01
    ld   [hl+], a
    ldh  [$FFBC], a             ; hContinueMusicAfterWarp
    ld   a, [R_FROM]
    ld   [hl+], a
    ld   a, [R_FROM + 1]
    ld   [hl+], a
    ld   a, [R_X]
    ld   [hl+], a
    ld   a, [R_Y]
    ld   [hl], a
    ld   a, $02                 ; (nothing more happens here)
    ld   [R_STARTED], a
    jp   $0C9E                  ; (the screen fades, and Link warps)

; e: a cell with something on a wall -> carry: Link is in front of it and presses A or B. Keeps de
Looks:
    ld   a, [$C11C]             ; wLinkMotionState
    ld   b, a
    ldh  a, [$FFA2]             ; hLinkPositionZ
    or   b
    ret  nz
    ldh  a, [$FF9E]             ; hLinkDirection: up
    xor  $02
    ret  nz
    ld   a, e
    swap a
    and  $F0
    add  a, $08
    ld   b, a
    ldh  a, [$FF98]
    sub  b
    add  a, $07
    cp   $0F
    ret  nc
    ld   a, e
    and  $F0
    add  a, $16
    ld   b, a
    ldh  a, [$FF99]
    sub  b
    cp   $0B
    ret  nc
    ld   a, $02                 ; wItemUsageContext: his items wait
    ld   [$C1AD], a
    ldh  a, [$FFCC]             ; hJoypadState: A or B
    and  $30
    ret  z
    scf
    ret

; ---- A stone with a text, on the wall or not
Stone:
    ldh  a, [$FF98]
    swap a
    and  $0F
    ld   b, a
    ldh  a, [$FF99]
    sub  $16
    and  $F0
    or   b
    ld   e, a
    cp   $80
    ret  nc
    call Object
    ld   a, [hl]
    cp   STONE
    ret  nz
    call Looks
    ret  nc
    ld   b, $00
.rule:
    ld   a, [R_COUNT]
    cp   b
    ret  z
    push de
    call Rule
    pop  de
    inc  hl
    ld   a, [hl+]
    cp   $0E                    ; A
    jr   nz, .next
    ld   a, [hl]
    ld   c, a
    ld   a, [R_SOLVED]
    and  a
    jr   nz, .open
    ld   a, [R_DONE]
    and  c
    cp   c
    jr   nz, .next
.open:
    push hl
    inc  hl
    inc  hl
    inc  hl
    inc  hl                     ; (is it on this screen?)
    ld   a, [hl+]
    and  a
    ld   a, [hl]
    pop  hl
    jr   z, .next
    cp   e
    jr   z, .found
.next:
    inc  b
    jr   .rule
.found:
    call BitOf
    ld   c, a
    ld   a, [R_DONE]
    and  c
    ld   c, a
    ld   a, [R_SOLVED]
    or   c
    jr   nz, .again
    ld   a, b                   ; the rule is due
    add  a, LOW(R_PRESSED)
    ld   l, a
    ld   h, HIGH(R_PRESSED)
    ld   [hl], $01
    ret
.again:                         ; he reads it once more
    dec  hl
    dec  hl
    ld   d, h
    ld   e, l
    inc  hl
    inc  hl
    inc  hl
    ld   l, [hl]
    ld   h, $00
    add  hl, de
.do:
    ld   a, [hl+]
    and  a
    ret  z
    cp   $07
    jr   z, Text
    cp   $08
    jr   z, .do
    cp   $04
    jr   c, .do
    ret

; hl: where the address of a text is
Text:
    ld   a, [hl+]
    ld   h, [hl]
    ld   l, a
    ld   de, $C0A0              ; wCustomMessage
.letter:
    ld   a, [hl+]
    ld   [de], a
    inc  de
    cp   $FF
    jr   nz, .letter
    ld   a, $C9
    jp   $2385                  ; OpenDialogInTable0

; -> a: the cell Link is on ($0F: none: the camera lets him go over the edge). Keeps c, de, hl
LinkCell:
#IF BIG_ROOMS
    ldh  a, [$FF98]
    cp   $A0
    jr   nc, .none
    ldh  a, [$FF99]
    sub  $08
    cp   $80
    jr   nc, .none
#ENDIF
    ldh  a, [$FF98]
    swap a
    and  $0F
    ld   b, a
    ldh  a, [$FF99]
    sub  $08
    and  $F0
    or   b
    ret
#IF BIG_ROOMS
.none:
    ld   a, $0F
    ret
#ENDIF

; ---- A rule has to be done in time
Hurry:
    ld   hl, R_TIME
    ld   a, [hl+]
    or   [hl]
    ret  z
    ld   a, [R_TIMED]
    ld   b, a
    ld   a, [R_DONE]
    and  b
    jr   z, .on
    xor  a
    ld   [hl-], a
    ld   [hl], a
    ret
.on:
    dec  hl
    ld   a, [hl]
    sub  $01
    ld   [hl+], a
    ld   c, a
    ld   a, [hl]
    sbc  $00
    ld   [hl], a
    or   c
    jr   z, .over
    ld   b, $1F                 ; it ticks, faster in the last 4 seconds
    ld   a, [hl]
    and  a
    jr   nz, .tick
    ld   b, $0F
.tick:
    ld   a, c
    and  b
    ret  nz
    ld   a, $0E                 ; WAVE_SFX_FLOOR_SWITCH
    ldh  [$FFF3], a
    ret
.over:
    ld   a, $1D                 ; JINGLE_WRONG_ANSWER
    ldh  [$FFF2], a
    pop  hl                     ; (nothing else in this frame)
    jp   Restart

; ---- What he takes, or finds out, by going there
Underfoot:
    call LinkCell
    ld   e, a
    cp   $0F
    ret  z
    call Object
    ld   a, [hl]
    ld   d, FLOOR
    cp   GEM
    jr   z, .take
    ld   d, ICE
    cp   ICE_GEM
    jr   z, .take
    ld   b, a
    ldh  a, [$FFA2]             ; hLinkPositionZ
    and  a
    ret  nz
    ld   a, b
    ld   d, FLOOR
    cp   HIDDEN_FLOOR
    jr   z, .show
    ld   d, PIT
    cp   HIDDEN_PIT
    ret  nz
.show:
    ld   a, d
    jp   Put
.take:
    ld   a, $05                 ; WAVE_SFX_RUPEE
    ldh  [$FFF3], a
    jr   .show

; A map's tiles load while the screen is off: the usual ones (00:2C9A), and the ice
LoadIce:
    ld   hl, ICE_ITEMS
    ld   de, $DCC0              ; wAnimatedScrollingTilesStorage
    ld   bc, $0040
    call $2914                  ; CopyData
    ld   a, $01
    ldh  [$FF4F], a             ; rVBK
    ld   hl, ICE_ITEMS + $40
    ld   de, $97C0
    ld   bc, $0040
    call $2914
    xor  a
    ldh  [$FF4F], a
#IF ROOM_PIECES
    ld   hl, $DE01
    ld   a, PIECES_BANK
    ld   [hl+], a
    ld   a, $40
    ld   [hl+], a
    ld   a, $06                 ; LoadArt
    ld   [hl+], a
    ld   [hl], BANK_SELF
    jp   $0BD7
#ELSE
    ret
#ENDIF

; An entity of ours, in the room's corner: it draws a rupee on each square with a gem, in silver. (It moves as the room comes in)
Gems:
    push bc
#IF ROOM_PIECES
    call RidesCart
    call $27D0
    ld   a, [R_FLAGS]
    bit  4, a
    jr   z, .gems
    push bc
    ld   c, $0C                 ; Draw
    call PiecesPlain
    pop  bc
.gems:
#ENDIF
    xor  a
    ldh  [$FFF1], a             ; hActiveEntitySpriteVariant
    ldh  [$FFED], a             ; hActiveEntityFlipAttribute
    ldh  a, [$FFEE]             ; hActiveEntityPosX, hActiveEntityVisualPosY
    ld   b, a
    ldh  a, [$FFEC]
    ld   c, a
    ld   hl, OBJECTS
.next:
    ld   a, [hl]
    cp   GEM
    jr   z, .gem
    cp   ICE_GEM
    jr   nz, .no
.gem:
    push hl
    push bc
    ld   a, l
    sub  LOW(OBJECTS)
    ld   e, a
    swap a
    and  $F0
    add  a, b
    ldh  [$FFEE], a
    ld   a, e
    and  $F0
    add  a, c
    ldh  [$FFEC], a
    ld   de, .rupee
    call $3C77                  ; RenderActiveEntitySprite
    pop  bc
    pop  hl
.no:
    inc  l
    ld   a, l
    cp   LOW(OBJECTS) + $7A
    jr   nz, .next
    pop  bc
    ret
.rupee:
    db   $A6, $07
#IF ROOM_PIECES
; Under Link while he rides (patches/roompieces.py C_ON): two halves
RidesCart:
    call $27D0
    ld   a, [CART_ON]
    cp   $02
    ret  nz
#IF SOMARIA
    ld   a, [N_PLATFORM]        ; (patches/newitems.py draws that one)
    and  a
    ret  nz
#ENDIF
    ldh  a, [$FF7A]             ; (its picture is in the ROM: only the LoZR core shows it)
    cp   $01
    ret  nz
    xor  a
    ldh  [$FFF1], a
    ldh  [$FFED], a
    ldh  a, [$FFEE]
    push af
    ldh  a, [$FFEC]
    push af
    ldh  a, [$FFEE]             ; (this entity is in the upper left corner)
    ld   h, a
    ldh  a, [$FF98]
    sub  $08
    add  a, h
    ldh  [$FFEE], a
    ldh  a, [$FFEC]
    ld   h, a
    ldh  a, [$FF99]
    sub  $10
    add  a, h
    ldh  [$FFEC], a
    push bc
    ld   de, .cart
    ldh  a, [$FFF7]             ; (the first dungeon has no sprite palette for wood)
    and  a
    jr   nz, .wood
    ld   de, .stone
.wood:
    ld   a, [$C3C0]             ; wOAMNextAvailableSlot
    push af
    call $3BC0                  ; RenderActiveEntitySpritesPair
    pop  af
    ; its front once more, before Link: the two sprites that come first are his sword's
    ld   e, a
    ld   d, $00
    ld   hl, $C030              ; wDynamicOAMBuffer
    add  hl, de
    ld   de, $C000
    ld   c, $08
.front:
    ld   a, [hl+]
    ld   b, a
    ld   a, c
    and  $03
    cp   $02                    ; (the tile)
    ld   a, b
    jr   nz, .same
    add  a, CART_FRONT - CART_TILE
.same:
    ld   [de], a
    inc  e
    dec  c
    jr   nz, .front
    pop  bc
    pop  af
    ldh  [$FFEC], a
    pop  af
    ldh  [$FFEE], a
    ret
.cart:
    db   CART_TILE, $0E, CART_TILE, $2E
.stone:
    db   CART_TILE, $0F, CART_TILE, $2F
#ENDIF

; ---- Handles in the wall (the game's own): pulled far enough?
Handles:
    ld   bc, $000F
.next:
    ld   hl, $C280              ; wEntitiesStatusTable
    add  hl, bc
    ld   a, [hl]
    and  a
    jr   z, .no
    ld   hl, $C3A0              ; wEntitiesTypeTable
    add  hl, bc
    ld   a, [hl]
    cp   HANDLE
    jr   nz, .no
    ld   hl, $C210              ; wEntitiesPosYTable
    add  hl, bc
    ld   a, [hl]
    cp   $2A
    jr   c, .no
    ld   hl, $C200              ; wEntitiesPosXTable
    add  hl, bc
    ld   a, [hl]
    swap a
    and  $0F
    ld   e, a
    ld   d, $11                 ; N
    push bc
    call Mark
    pop  bc
.no:
    dec  c
    bit  7, c
    jr   z, .next
    ret

; ---- Switches for the sword
Switches:
    ld   a, [N_HIT]             ; (or a shot of the cane's block, or the statue: patches/roompieces.py)
    and  a
    jr   z, .sword
    dec  a
    jr   .hit
.sword:
    ld   a, [$C137]             ; wSwordAnimationState
    and  a
    ret  z
    call LinkCell
    ld   e, a
    ldh  a, [$FF9E]             ; hLinkDirection: right, left, up, down
    ld   hl, .steps
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ld   a, [hl]
    add  a, e
.hit:
    ld   e, a
    cp   $80
    ret  nc
    call Object
    ld   a, [hl]
    cp   SWITCH
    ret  nz
    xor  a
    ld   [N_HIT], a
    ld   d, $0D                 ; X
    call Mark
    ld   a, $0E
    ldh  [$FFF3], a
    ld   a, SWITCHED
    jp   Put
.steps:
    db   $01, $FF, $F0, $10

; e: a cell, d: WHEN -> its bit is set in all rules of that kind that have it. Keeps de
Mark:
    ld   b, $00
.rule:
    ld   a, [R_COUNT]
    cp   b
    ret  z
    push de
    call Rule
    pop  de
    inc  hl
    ld   a, [hl]
    cp   d
    jr   nz, .next
    ld   a, l
    add  a, $05
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    call BitFor
    jr   nc, .next
    ld   c, a
    ld   a, b
    add  a, LOW(R_PRESSED)
    ld   l, a
    ld   h, HIGH(R_PRESSED)
    ld   a, [hl]
    or   c
    ld   [hl], a
.next:
    inc  b
    jr   .rule

; hl: how many cells, these and their bits, e: a cell -> carry: it is one of them, a: its bit. Keeps b, de
BitFor:
    ld   a, [hl+]
    and  a
    ret  z
    ld   c, a
    push bc
    ld   b, a
.cell:
    ld   a, [hl+]
    cp   e
    jr   z, .found
    dec  c
    jr   nz, .cell
    pop  bc
    and  a
    ret
.found:
    ld   a, l
    add  a, b
    dec  a
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    pop  bc
    ld   a, [hl]
    scf
    ret

; d: WHEN -> carry: b: a rule of that kind that is not done and has cells here, hl: how many, and these
Open:
    ld   b, $00
.rule:
    ld   a, [R_COUNT]
    cp   b
    ret  z
    call BitOf
    ld   c, a
    ld   a, [R_DONE]
    and  c
    jr   nz, .next
    push de
    call Rule
    pop  de
    inc  hl
    ld   a, [hl]
    cp   d
    jr   nz, .next
    ld   a, l
    add  a, $05
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ld   a, [hl]
    and  a
    jr   z, .next
    scf
    ret
.next:
    inc  b
    jr   .rule

; ---- Pads that show their order: the next one that does not look as it has to
Pads:
    ld   d, $09                 ; P
    call Open
    ret  nc
    ld   a, b
    add  a, LOW(R_PRESSED)
    ld   e, a
    ld   d, HIGH(R_PRESSED)
    ld   a, [de]
    ld   d, a                   ; those he did
    ld   c, [hl]
    inc  hl
    and  a
    jr   nz, .mine
    ldh  a, [$FFE7]             ; hFrameCounter: each second frame
    rra
    ld   a, [R_SHOW]
    adc  a, $00
    ld   [R_SHOW], a
    ld   b, a                   ; one pad each 16 of these, then a pause
    ld   a, c
    inc  a
    inc  a
    swap a
    dec  a
    cp   b
    jr   nc, .phase
    xor  a
    ld   [R_SHOW], a
.phase:
    ld   a, b
    and  $0F
    cp   $0B
    ld   d, $00
    jr   nc, .mine
    ld   a, b
    swap a
    and  $0F
    ld   b, a
    call BitOf
    ld   d, a
.mine:
    ld   a, [hl+]
    ld   e, a
    push hl
    call Object
    ld   a, [hl]
    pop  hl
    srl  d
    jr   c, .lit
    cp   PAD_LIT
    jr   nz, .next
    ld   a, PAD
    jp   Put
.lit:
    cp   PAD
    jr   nz, .next
    ld   a, PAD_LIT
    jp   Put
.next:
    dec  c
    jr   nz, .mine
    ret

; ---- Tiles to step on once: he was on this one already. They turn back, one in each frame
Back:
    ld   d, $0A                 ; W
    call Open
    jr   nc, .done
    ld   c, [hl]
    inc  hl
.next:
    ld   a, [hl+]
    ld   e, a
    push hl
    call Object
    ld   a, [hl]
    pop  hl
    cp   STEPPED
    jr   z, .turn
    dec  c
    jr   nz, .next
.done:
    xor  a
    ld   [R_BACK], a
    ret
.turn:
    ld   a, STEP
    jp   Put

; ---- Lamps: the one he is on and those beside it, one in each frame
Lamps:
    dec  a
    ld   [R_LAMPS], a
    ld   hl, .steps
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ld   a, [R_LAMP]
    add  a, [hl]
    ld   e, a
    call Object
    ld   a, [hl]
    ld   d, LAMP_LIT
    cp   LAMP
    jr   z, .switch
    ld   d, LAMP
    cp   LAMP_LIT
    ret  nz
.switch:
    ld   a, d
    jp   Put
.steps:
    db   $00, $01, $FF, $F0, $10

; ---- Rolling blocks. The game pushes them as any other
Dice:
    ld   hl, R_DICE
.next:
    ld   a, [hl]
    cp   $FF
    ret  z
    ld   e, a
    push hl
    call Object
    ld   a, [hl]
    cp   PUSH_BLOCK
    jr   z, .on
    cp   BLOCK
    jr   z, .on
    call DieOf
    jr   nc, .gone
    ld   [hl], PUSH_BLOCK       ; (it was drawn as what it is)
.on:
    pop  hl
    inc  l
    inc  l
    ld   a, l
    cp   DICE_END
    jr   nz, .next
    ret
.gone:                          ; is it beside that now?
    ld   d, $04
.side:
    push de
    ld   a, d
    ld   hl, .steps - 1
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ld   a, [hl]
    add  a, e
    ld   e, a
    call Object
    ld   a, [hl]
    pop  bc
    cp   BLOCK
    jr   nz, .no
    push bc
    call IsFixed
    pop  bc
    jr   z, .found
.no:
    ld   d, b
    ld   e, c
    dec  d
    jr   nz, .side
    jr   .on
.found:                         ; e: where it is, b: the way (1, 2: beside, 3, 4: up or down)
    pop  hl
    ld   a, e
    ld   [hl+], a
    ld   a, [hl]
    ld   c, a
    ld   a, b
    cp   $03
    ld   a, c
    push hl
    ld   hl, .down
    jr   nc, .roll
    ld   hl, .across
.roll:
    add  a, l
    ld   l, a
    jr   nc, .page2
    inc  h
.page2:
    ld   a, [hl]
    pop  hl
    ld   [hl], a
    call DieObject
    push de
    call Put
    pop  de
    call Object
    ld   [hl], PUSH_BLOCK
    ret
.steps:
    db   $01, $FF, $F0, $10
.across:                        ; (0: 01, 1: 02, 2: 10, 3: 12, 4: 20, 5: 21, top and front)
    db   $05, $03, $04, $01, $02, $00, $06, $07  ; (6, 7: a mirror stays as it is)
.down:
    db   $02, $04, $00, $05, $01, $03, $06, $07

; e: a cell -> nz: there is a block that nobody can push. Keeps de
IsFixed:
    ld   a, e
    swap a
    and  $0F
    add  a, a
    add  a, LOW(R_FIXED)
    ld   l, a
    ld   h, HIGH(R_FIXED)
    ld   a, e
    and  $0F
    cp   $08
    jr   c, .low
    inc  l
    sub  $08
.low:
    ld   b, a
    call BitOf
    and  [hl]
    ret

; ---- The moving floor. hl: how many squares, and these with what is under them -> it starts, hl: what comes next
StartRaft:
    ld   a, [R_HERE]
    ld   [R_RAFT], a
    ld   a, [hl+]
    ld   [R_PATHS], a
    ld   b, a
    ld   a, l
    ld   [R_PATH], a
    ld   a, h
    ld   [R_PATH + 1], a
    xor  a
    ld   [R_AT], a
    inc  a
    ld   [R_WAY], a
    ld   a, $30
    ld   [R_WAIT], a
.next:
    inc  hl
    inc  hl
    dec  b
    jr   nz, .next
    ret

Raft:
    ld   a, [R_PATH + 1]
    and  a
    ret  z
    ld   a, [R_HERE]
    ld   b, a
    ld   a, [R_RAFT]
    cp   b
    ret  nz
    ld   hl, R_WAIT
    dec  [hl]
    ld   a, [hl]
    cp   $2F
    jr   z, .show               ; it is where it is
    cp   $14
    jr   z, .ahead              ; the next square comes
    and  a
    ret  nz
    ld   [hl], $30              ; the old one goes
    call .cell
    ld   a, [R_AT]
    ld   b, a
    ld   a, [R_WAY]
    add  a, b
    ld   [R_AT], a
    ld   a, d
    jp   Put
.show:
    call .cell
    ld   a, RAFT
    jp   Put
.ahead:
    ld   a, [R_WAY]             ; (it turns at the ends)
    ld   b, a
    ld   a, [R_AT]
    add  a, b
    ld   c, a
    ld   a, [R_PATHS]
    ld   d, a
    ld   a, c
    cp   d
    jr   c, .on
    xor  a
    sub  b
    ld   [R_WAY], a
    ld   b, a
    ld   a, [R_AT]
    add  a, b
    ld   c, a
.on:
    ld   a, c
    call .which
    ld   a, RAFT
    jp   Put
.cell:                          ; -> e: where it is, d: what is under it
    ld   a, [R_AT]
.which:
    add  a, a
    ld   e, a
    ld   d, $00
    ld   a, [R_PATH]
    ld   l, a
    ld   a, [R_PATH + 1]
    ld   h, a
    add  hl, de
    ld   a, [hl+]
    ld   e, a
    ld   d, [hl]
    ret

; ---- Ice: Link slides on until something stops him
Ice:
    ld   a, [$C124]             ; wRoomTransitionState: he slides on in the next screen
    and  a
    ret  nz
    ld   a, [$C11C]             ; wLinkMotionState
    ld   b, a
    ldh  a, [$FFA2]             ; hLinkPositionZ
    or   b
    jp   nz, .stop
    call LinkCell
    ld   e, a
    call Object
    ld   a, [R_ICE]
    and  a
    jr   nz, .slides
    ld   a, [hl]
    cp   ICE
    ret  nz
    ldh  a, [$FFCB]             ; hPressedButtonsMask: right, left, up, down. The first of these that is free
    ld   b, a
    ld   c, $00
.way:
    inc  c
    ld   a, c
    cp   $05
    ret  z
    srl  b
    jr   nc, .way
    push bc
    call .ahead
    pop  bc
    jr   c, .way
    ld   a, c
    ld   [R_ICE], a
    dec  a
    ldh  [$FF9E], a
.slides:
    ld   a, [R_ICE]
    ld   c, a
    ld   a, $01
    ldh  [$FFA1], a             ; hLinkInteractiveMotionBlocked
    ; in the middle of a square?
    ld   a, c
    cp   $03
    jr   nc, .rows
    ldh  a, [$FF98]
    and  $0F
    cp   $08
    jr   .middle
.rows:
    ldh  a, [$FF99]
    and  $0F
.middle:
    jr   nz, .go
    ld   a, [hl]
    cp   ICE
    jr   nz, .stop
    call .ahead
    jr   c, .stop
.go:
    call .leaves
    ret  c
    ld   a, c                   ; 2 on, or 1 to the middle. To the middle of the row, too
    dec  a
    jr   z, .right
    dec  a
    jr   z, .left
    dec  a
    jr   z, .up
    ld   hl, $FF99
    call .more
    jr   .column
.up:
    ld   hl, $FF99
    call .less
.column:
    ld   hl, $FF98
    ld   b, $08
    jr   .center
.left:
    ld   hl, $FF98
    call .less
    jr   .row
.right:
    ld   hl, $FF98
    call .more
.row:
    ld   hl, $FF99
    ld   b, $00
.center:
    ld   a, [hl]
    sub  b
    and  $0F
    ret  z
    cp   $08
    jr   c, .back
    inc  [hl]
    ret
.back:
    dec  [hl]
    ret
.more:
    bit  0, [hl]
    jr   nz, .oneMore
    inc  [hl]
.oneMore:
    inc  [hl]
    ret
.less:
    bit  0, [hl]
    jr   nz, .oneLess
    dec  [hl]
.oneLess:
    dec  [hl]
    ret
.stop:
    xor  a
    ld   [R_ICE], a
    ret
.leaves:                        ; at the edge of a big room's screen -> carry: to the next one, as 02:6DE4. Keeps c
    ld   a, [R_GOES]
    and  a
    ret  z
#IF BIG_ROOMS
    ld   a, [CAM_ON]            ; the free camera lets him go up to the line
    and  a
    jr   nz, .line
#ENDIF
    ldh  a, [$FF98]
    dec  c
    jr   z, .toRight
    dec  c
    jr   z, .toLeft
    ldh  a, [$FF99]
    dec  c
    jr   z, .toTop
    cp   $82                    ; (carry: not there yet)
    jr   .far
.toRight:
    cp   $9A
    jr   .far
.toLeft:
    cp   $06
    ccf
    jr   .far
.toTop:
    cp   $0E
    ccf
    jr   .far
#IF BIG_ROOMS
.line:
    ldh  a, [$FF98]
    dec  c
    jr   z, .lineRight
    dec  c
    jr   z, .lineLeft
    ldh  a, [$FF99]
    dec  c
    jr   z, .lineTop
    cp   $86
    jr   .far
.lineRight:
    cp   $9E
    jr   .far
.lineLeft:
    sub  $01
    cp   $E0
    ccf
    jr   .farther
.lineTop:
    cp   $09
.farther:
    ccf
#ENDIF
.far:
    ld   a, [R_ICE]
    ld   c, a
    ccf
    ret  nc
    dec  a
    ld   [$C125], a             ; wRoomTransitionDirection
    ld   a, $01
    ld   [$C124], a
    xor  a
    ld   [$C14B], a             ; wPegasusBootsChargeMeter, wIsUsingSpinAttack, wIsRunningWithPegasusBoots
    ld   [$C121], a
    ld   [$C14A], a
    scf
    ret
.ahead:                         ; e: Link's cell, c: the way -> carry: he can't go there. Keeps c, e, hl
    push hl
    push de
    ld   b, $00
    ld   hl, .steps - 1
    add  hl, bc
    ld   a, [hl]
    add  a, e
    ld   e, a
    and  $0F                    ; the next screen of a big room?
    cp   $0A
    jr   nc, .beyond
    ld   a, e
    cp   $80
    jr   nc, .beyond
    call Object
    ld   l, [hl]
    ld   h, HIGH(SOLID)
    ld   a, [hl]
    pop  de
    pop  hl
#IF BIG_ROOMS
    jp   IsSolid
#ELSE
    cp   $01
    jr   z, .wall
    cp   $10
    ccf
    ret  nc
    and  $F0                    ; pits, open doors, spikes, belts let him on
    cp   $50
    ret  z
    cp   $70
    ret  z
    cp   $E0
    jr   c, .wall
    and  a
    ret
.wall:
    scf
    ret
#ENDIF
.beyond:                        ; what is behind the line: solid?
    ld   a, e
    add  a, LOW(OBJECTS)
    ld   l, a
    ld   h, HIGH(OBJECTS)
    ld   a, [hl]
    pop  de
    pop  hl
    cp   $FF
    ret  z
#IF BIG_ROOMS
    push hl
    ld   l, a
    ld   h, HIGH(SOLID)
    ld   a, [hl]
    pop  hl
    jp   IsSolid
#ELSE
    and  a
    ret
#ENDIF
.steps:
    db   $01, $FF, $F0, $10

; ---- The doors, as patches/doors.py
Doors:
    ld   a, [R_DOOR]
    dec  a
    ret  nz
    ld   a, [R_FLAGS]           ; (a screen without doors)
    bit  3, a
    ret  z
    ld   a, [$C188]             ; wDoorsOpeningOrClosing
    and  a
    ret  nz
    ldh  a, [$FF98]
    sub  $11
    cp   $7E
    ret  nc
    ldh  a, [$FF99]
    sub  $16
    cp   $5E
    ret  nc
    ld   a, $02
    ld   [R_DOOR], a
    dec  a
    ld   [$C18D], a             ; wEnqueueDoorsClosing
    ld   [$C190], a             ; wShutterDoorEventExecuted
    ld   a, $04
    ld   [$C111], a
    ld   a, $10                 ; NOISE_SFX_DOOR_CLOSED
    ldh  [$FFF4], a
    ret

; ---- Torches that Link lit burn on
Torches:
    ld   de, $000F
.next:
    ld   hl, $C280              ; wEntitiesStatusTable
    add  hl, de
    ld   a, [hl]
    and  a
    jr   z, .no
    ld   hl, $C3A0              ; wEntitiesTypeTable: magic powder, the magic rod's flame
    add  hl, de
    ld   a, [hl]
    cp   $08
    jr   z, .flame
    cp   $04
    jr   nz, .no
.flame:
    ld   hl, $C290              ; wEntitiesStateTable
    add  hl, de
    ld   a, [hl]
    dec  a
    jr   nz, .no
    ld   hl, $C450              ; wEntitiesSlowTransitionCountdownTable
    add  hl, de
    ld   [hl], $80
.no:
    dec  e
    bit  7, e
    jr   z, .next
    ret

; ---- A block that was pushed can be pushed again (the game makes it a solid one). A row in each frame
Blocks:
    ld   a, [R_ROW]
    inc  a
    and  $07
    ld   [R_ROW], a
    ld   c, a
    add  a, a
    add  a, LOW(R_FIXED)
    ld   l, a
    ld   h, HIGH(R_FIXED)
    ld   e, [hl]
    inc  l
    ld   d, [hl]
    ld   a, c
    swap a
    add  a, LOW(OBJECTS)
    ld   l, a
    ld   h, HIGH(OBJECTS)
    ld   b, $0A
.next:
    srl  d
    rr   e
    jr   c, .no
    ld   a, [hl]
    cp   BLOCK
    jr   nz, .no
    ld   [hl], PUSH_BLOCK
.no:
    inc  l
    dec  b
    jr   nz, .next
    ret

; ---- The buttons
; Link steps on one
Buttons:
    ldh  a, [$FFA2]
    ld   b, a
    ld   a, [$C11C]
    or   b
    ret  nz
    ldh  a, [$FF98]             ; (well on it: at the edge he could go to and fro between two)
    sub  $04
    and  $0F
    cp   $09
    ret  nc
    ldh  a, [$FF99]
    add  a, $04
    and  $0F
    cp   $09
    ret  nc
    call LinkCell
    ld   e, a
    ld   hl, R_LAST
    cp   [hl]
    ret  z
    ld   [hl], a
    call Object
    ld   a, [hl]
    cp   BUTTON
    jr   z, .button
    cp   PAD
    jr   z, .button
    cp   PAD_LIT
    jr   z, .button
    cp   STEP
    jr   z, .step
    cp   STEPPED
    jr   z, .stepped
    cp   LAMP
    jr   z, .lamp
    cp   LAMP_LIT
    ret  nz
.lamp:
    ld   d, $0B                 ; I
    call .has
    ret  nc
    ld   a, e
    ld   [R_LAMP], a
    ld   a, $05
    ld   [R_LAMPS], a
    jr   .click
.step:
    ld   d, $0A                 ; W
    call .has
    ret  nc
    ld   a, STEPPED
    call Put
.click:
    ld   a, $0E                 ; WAVE_SFX_FLOOR_SWITCH
    ldh  [$FFF3], a
    ret
.stepped:
    ld   d, $0A
    call .has
    ret  nc
    ld   a, $01
    ld   [R_BACK], a
    ld   a, $1D                 ; JINGLE_WRONG_ANSWER
    ldh  [$FFF2], a
    ret
.has:                           ; -> carry: a rule of this kind that is not done has the cell e
    push de
    call Open
    pop  de
    ret  nc
    ld   c, [hl]
    inc  hl
.other:
    ld   a, [hl+]
    cp   e
    scf
    ret  z
    dec  c
    jr   nz, .other
    and  a
    ret
.button:
    ld   a, [hl]
    ld   [R_SHOW + 11], a       ; (R_ON + $4E: what it was)
    xor  a
    ld   [R_SHOW + 12], a       ; (and whether a rule wants it)
    ld   b, $00
.rule:
    ld   a, [R_COUNT]
    cp   b
    jp   z, .show
    push de
    call Rule
    pop  de
    inc  hl
    ld   a, [hl+]
    ld   d, a
    cp   $09                    ; P
    jr   z, .mine
    sub  $02
    cp   $02
    jr   nc, .next
.mine:
    inc  hl
    inc  hl
    inc  hl
    inc  hl
    call BitFor
    jr   c, .found
.next:
    inc  b
    jr   .rule
.found:                         ; this button's bit
    ld   c, a
    ld   [R_SHOW + 12], a
    ld   a, b
    add  a, LOW(R_PRESSED)
    ld   l, a
    ld   h, HIGH(R_PRESSED)
    ld   a, d
    cp   $02
    jr   z, .press
    ld   a, c                   ; O, P: all before it, and no other?
    dec  a
    cp   [hl]
    jr   z, .press
    ld   a, d
    cp   $09
    jr   nz, .buttons
    ld   a, [hl]                ; (a pad that he did already does nothing)
    and  c
    jr   nz, .next
    ld   [hl], a                ; P: they show it again
    ld   [R_SHOW], a
    ld   a, $1D
    ldh  [$FFF2], a
    ret
.buttons:
    ld   a, b
    inc  a
    ld   [R_WRONG], a
    ld   a, $1D                 ; JINGLE_WRONG_ANSWER
    ldh  [$FFF2], a
    jr   .show
.press:
    ld   a, [hl]
    or   c
    ld   [hl], a
    jr   .next
.show:
    ld   a, [R_SHOW + 12]
    and  a
    ret  z
    ld   a, $0E                 ; WAVE_SFX_FLOOR_SWITCH
    ldh  [$FFF3], a
    ld   a, [R_SHOW + 11]
    cp   BUTTON
    ret  nz                     ; (Pads lights a pad)
    ld   a, PRESSED
    jp   Put

; The wrong one: those of this rule come up again, one in each frame
Wrong:
    dec  a
    ld   b, a
    call Rule
    ld   de, $0006
    add  hl, de
    ld   c, [hl]
    inc  hl
    inc  c
    jr   .count
.next:
    ld   a, [hl+]
    ld   e, a
    push hl
    call Object
    ld   a, [hl]
    pop  hl
    cp   PRESSED
    jr   z, .up
.count:
    dec  c
    jr   nz, .next
    ld   a, b
    add  a, LOW(R_PRESSED)
    ld   l, a
    ld   h, HIGH(R_PRESSED)
    xor  a
    ld   [hl], a
    ld   [R_WRONG], a
    ret
.up:
    ld   a, BUTTON
    jp   Put

; a: an object -> z: it is heavy: a block, an ice block, the statue. Keeps all
IsWeight:
    cp   PUSH_BLOCK
    ret  z
    cp   BLOCK
#IF ROOM_PIECES
    ret  z
    cp   ICE_BLOCK
    ret  z
    cp   TWIN
    ret  z
    cp   PICTURE
    ret  z
    cp   PICTURE + 1
    ret  z
    cp   PICTURE + 2
    ret  z
    cp   PICTURE + 3
#ENDIF
    ret

; ---- Is a rule due?
Rules:
    ld   b, $00
.next:
    ld   a, [R_COUNT]
    cp   b
    jr   z, .none
    call BitOf
    ld   c, a
    ld   a, [R_DONE]
    and  c
    jr   nz, .no
    call Rule
    inc  hl
    ld   d, [hl]                ; WHEN
    inc  hl
    ld   e, [hl]                ; the rules before it
    ld   a, [R_DONE]
    and  e
    cp   e
    jr   nz, .no
    inc  hl
    inc  hl
    inc  hl
    ld   a, [hl+]
    ld   [R_FULL], a
    ld   a, [hl+]
    ld   [R_LOCAL], a
    push bc
    ld   c, a
    call Test
    pop  bc
    call Everywhere
    jr   c, .due
.no:
    inc  b
    jr   .next
.none:
    xor  a
    ld   [$C18F], a             ; wRoomEventEffectExecuted: (an arrow that nobody waits for)
    ret
.due:
    ld   a, [R_DONE]
    or   c
    ld   [R_DONE], a
    ld   a, [R_HERE]
    add  a, LOW(R_THERE)
    ld   l, a
    ld   h, HIGH(R_THERE)
    ld   a, [hl]
    or   c
    ld   [hl], a
    call .hurry
    call Rule
.start:                         ; hl: this rule does what it does
    ld   d, h
    ld   e, l
    inc  hl
    inc  hl
    inc  hl
    ld   a, [hl]
    add  a, e
    ld   [R_DO], a
    ld   a, d
    adc  a, $00
    ld   [R_DO + 1], a
    xor  a
    ld   [R_STEP], a
    ld   a, [R_ONLY]
    and  a
    ret  nz
    ld   a, $02                 ; JINGLE_PUZZLE_SOLVED
    ldh  [$FFF2], a
    ret

.hurry:                         ; c: the bit of what is done now: has another to be done soon?
    push bc
    ld   b, $00
.other:
    ld   a, [R_COUNT]
    cp   b
    jr   z, .noHurry
    call Rule
    inc  hl
    inc  hl
    ld   a, [hl+]
    and  c
    jr   z, .calm
    inc  hl
    ld   e, [hl]
    ld   a, e
    and  a
    jr   z, .calm
    call BitOf
    ld   [R_TIMED], a
    ld   hl, $0000              ; 60 frames each
    ld   d, h
    ld   a, $3C
.frames:
    add  hl, de
    dec  a
    jr   nz, .frames
    ld   a, l
    ld   [R_TIME], a
    ld   a, h
    ld   [R_TIME + 1], a
.calm:
    inc  b
    jr   .other
.noHurry:
    pop  bc
    ret

; b: the rule, c: its bit, carry: it is due here -> carry: in all of the big room. Keeps bc
Everywhere:
    push af
    ld   a, [R_GROUP]
    and  a
    jr   z, .same
    call Rule
    inc  hl
    ld   a, [hl]
    ld   hl, WIDE
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ld   a, [hl]
    and  a
    jr   nz, .wide
.same:
    pop  af
    ret
.wide:
    ld   hl, R_MET
    ld   a, [R_HERE]
    add  a, l
    ld   l, a
    pop  af
    ld   a, [hl]
    jr   c, .met
    ld   a, c
    cpl
    and  [hl]
    ld   [hl], a
    and  a
    ret
.met:
    or   c
    ld   [hl], a
    ld   hl, R_MET
    ld   a, [R_SCREENS]
    ld   e, a
.screen:
    ld   a, [hl+]
    and  c
    ret  z
    dec  e
    jr   nz, .screen
#IF BIG_ROOMS
    ld   a, [R_EYE]             ; K with the free camera: none that came over from another screen, either
    and  a
    scf
    ret  z
    call Rule
    inc  hl
    ld   a, [hl]
    and  a
    scf
    ret  nz
    ld   l, $80                 ; wEntitiesStatusTable
.alive:
    ld   h, $C2
    ld   a, [hl]
    and  a
    jr   z, .none
    push hl
    ld   h, $C4                 ; wEntitiesOptions1Table: ENTITY_OPT1_EXCLUDED_FROM_KILL_ALL
    ld   a, l
    sub  $50
    ld   l, a
    ld   a, [hl]
    pop  hl
    and  $02
    ret  z
.none:
    inc  l
    ld   a, l
    cp   $90
    jr   nz, .alive
#ENDIF
    scf
    ret
WIDE:                           ; K, B, T, G, H, W, I, V, Q, J, L
    db   1, 1, 0, 0, 1, 1, 0, 0, 1, 0, 1, 1, 1, 0, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1

; d: WHEN, b: the rule, c: how many cells, hl: these -> carry: so it is
Test:
#IF ROOM_PIECES
    ld   a, d
    sub  THERE
    jr   c, .ours
    push bc
    ld   b, a
    inc  b
    ld   a, [V_MEET]
.bit:
    rra
    dec  b
    jr   nz, .bit
    pop  bc
    ret  c
    ld   a, d                   ; C, F, R: none of these squares here: nothing is missing here
    cp   $17
    jr   nc, .single
    rra
    ret  nc
.single:
    ld   a, c
    and  a
    ret  nz
    scf
    ret
.ours:
#ENDIF
    ld   a, c                   ; none here: nothing is missing here, or there is nothing that could happen
    and  a
    jr   nz, .some
    ld   a, d
    and  a
    jp   z, .enemies
    cp   $07
    scf
    ret  z                      ; Z
    ld   hl, WIDE
    add  a, l
    ld   l, a
    jr   nc, .page0
    inc  h
.page0:
    ld   a, [hl]
    and  a
    scf
    ret  nz
    ld   a, d
    cp   $06
    jp   nz, .pressed
    and  a                      ; S
    ret
.some:
    ld   a, d
    and  a
    jp   z, .enemies
    dec  a
    jp   z, .blocks
    dec  a
    jp   z, .buttons
    dec  a
    jp   z, .pressed
    dec  a
    jp   z, .torches
    dec  a
    jp   z, .gone
    dec  a
    jp   z, .arrows
    dec  a
    scf
    ret  z                      ; Z
    dec  a
    jp   z, .held
    dec  a
    jp   z, .pressed            ; P
    ld   d, STEPPED
    dec  a
    jr   z, .same               ; W
    ld   d, LAMP_LIT
    dec  a
    jr   z, .same               ; I
    ld   d, FLOOR
    dec  a
    jr   z, .same               ; V
    cp   $03
    jp   c, .pressed            ; X, A
    jr   z, .symbol
    dec  a
    cp   $05
    jr   nz, .noSun
    ld   d, SUN_LIT             ; L
    jp   .same
.noSun:
    cp   $03
    jp   nz, .pressed           ; N
; J: no gem is left
.gem:
    call .there
    cp   GEM
    jp   z, .no
    cp   ICE_GEM
    jp   z, .no
    dec  c
    jr   nz, .gem
    scf
    ret
; Q: a rolling block with this on top
.symbol:
    ld   b, c
.one:
    call .there
    push hl
    push af
    ld   a, l
    add  a, b
    dec  a
    ld   l, a
    jr   nc, .page3
    inc  h
.page3:
    ld   d, [hl]                ; (the symbol it wants)
    pop  af
    cp   PUSH_BLOCK
    jr   z, .die
    cp   BLOCK
    jr   z, .die
    cp   FLOOR                  ; (one was on it: the game made it floor)
    jr   nz, .noDie
    ld   a, d
    add  a, TARGETS
    call Put
.noDie:
    pop  hl
    and  a
    ret
.die:
    ld   hl, R_DICE
.which:
    ld   a, [hl+]
    cp   e
    jr   z, .found
    inc  l
    ld   a, l
    cp   DICE_END
    jr   nz, .which
    jr   .noDie
.found:
    ld   a, [hl]
    srl  a                      ; (what is on top)
    cp   d
    jr   nz, .noDie
    pop  hl
    dec  c
    jr   nz, .one
    scf
    ret
; V, W, I: all look like this?
.same:
    ld   a, [hl+]
    push hl
    ld   e, a
    call Object
    ld   a, [hl]
    pop  hl
    cp   d
    jr   nz, .no
    dec  c
    jr   nz, .same
    scf
    ret
; H: something is on each
.held:
    push bc
    call LinkCell
    pop  bc
    ld   d, a
    ldh  a, [$FFA2]
    and  a
    jr   z, .weigh
    ld   d, $FF
.weigh:
    ld   a, [hl+]
    cp   d
    jr   z, .heavy
    push hl
    ld   e, a
    call Object
    ld   a, [hl]
    pop  hl
    call IsWeight
    jr   nz, .no
.heavy:
    dec  c
    jr   nz, .weigh
    scf
    ret
.no:
    and  a
    ret
.arrows:
; S: an arrow hit a statue. This one?
    ld   a, [$C18F]
    and  a
    ret  z
    ld   e, [hl]
    ld   bc, $000F
.arrow:
    ld   hl, $C3A0              ; wEntitiesTypeTable: an arrow
    add  hl, bc
    ld   a, [hl]
    and  a
    jr   nz, .noArrow
    ld   hl, $C200              ; wEntitiesPosXTable
    add  hl, bc
    ld   a, e
    swap a
    and  $F0
    add  a, $08
    sub  [hl]
    add  a, $0A
    cp   $15
    jr   nc, .noArrow
    ld   hl, $C210              ; wEntitiesPosYTable
    add  hl, bc
    ld   a, [hl]
    sub  $04
    ld   d, a
    ld   a, e
    and  $F0
    ld   h, a
    ld   a, d
    sub  h
    cp   $20
    jr   nc, .noArrow
    xor  a
    ld   [$C18F], a
    scf
    ret
.noArrow:
    dec  c
    bit  7, c
    jr   z, .arrow
    and  a
    ret
; K (as 02:5FFC)
.enemies:
    ld   a, [R_SOON]
    and  a
    jr   z, .now
    and  a
    ret
.now:
    ld   bc, $000F
.enemy:
    ld   hl, $C280              ; wEntitiesStatusTable
    add  hl, bc
    ld   a, [hl]
    and  a
    jr   z, .beaten
#IF BIG_ROOMS
    ld   hl, $C3E0              ; wEntitiesRoomTable: one of a screen next to this one
    add  hl, bc
    ldh  a, [$FFF6]
    cp   [hl]
    jr   nz, .beaten
#ENDIF
    ld   hl, $C430              ; wEntitiesOptions1Table: ENTITY_OPT1_EXCLUDED_FROM_KILL_ALL
    add  hl, bc
    ld   a, [hl]
    and  $02
    ret  z
.beaten:
    dec  c
    bit  7, c
    jr   z, .enemy
    scf
    ret
; B
.blocks:
    call .there
    call IsWeight
    jr   z, .block
    cp   FLOOR                  ; (a block was on it: show again where it goes)
    jr   nz, .not
    ld   a, MARK
    call Put
    jr   .not
.block:
    dec  c
    jr   nz, .blocks
    scf
    ret
; T
.torches:
    call .there
    cp   LIT
    jr   nz, .not
    dec  c
    jr   nz, .torches
    scf
    ret
; G
.gone:
    ld   b, c
.thing:
    call .there
    push hl
    push af
    ld   a, l
    add  a, b
    dec  a
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    pop  af
    cp   [hl]
    pop  hl
    jr   z, .not
    dec  c
    jr   nz, .thing
    scf
    ret
; U: a block can lie on one, too
.buttons:
    call .there
    call IsWeight
    jr   nz, .noWeight
.weight:
    push hl
    ld   a, [R_LOCAL]
    dec  a
    add  a, l
    ld   l, a
    jr   nc, .page4
    inc  h
.page4:
    ld   d, [hl]
    call .bits
    or   d
    ld   [hl], a
    pop  hl
.noWeight:
    dec  c
    jr   nz, .buttons
; O
.pressed:
    ld   a, [R_FULL]
    ld   d, a
    call .bits
    cp   d
    scf
    ret  z
.not:
    and  a
    ret
.bits:
    ld   a, b
    add  a, LOW(R_PRESSED)
    ld   l, a
    ld   h, HIGH(R_PRESSED)
    ld   a, [hl]
    ret
.there:                         ; hl: a cell -> a: what is there, hl: the next one
    ld   a, [hl+]
    ld   e, a
    push hl
    call Object
    ld   a, [hl]
    pop  hl
    ret

#IF BIG_ROOMS
; ---- The free camera
; hOwnMap, hOwnRoom: where Link goes (hOwnMap 0: a room of the game). The slots of a big room's screens get their status, and none of
; their enemies is beaten. The rooms that these numbers are for the game get theirs back once he leaves (or the game is saved)
Camera:
    call $27D0
    ldh  a, [OWN_MAP]
    and  a
    jr   z, .world
    and  $01
    ld   h, a
    ldh  a, [OWN_ROOM]
    ld   l, a
    ld   de, CAMERA_OF
    add  hl, de
    ld   a, [hl]
.world:
    ld   c, a
    ld   a, [CAMERA_NOW]
    cp   c
    ret  z
    and  a
    jr   z, .in
    push bc
    call .list
.back:
    ld   a, [hl+]
    and  a
    jr   z, .out
    call .places                ; bc: the room's status, de: the slot's
    push hl
    ld   a, [de]
    ld   [bc], a
    call .kept
    ld   a, [hl]
    ld   [de], a
    ld   a, l
    add  a, $10
    ld   l, a
    ld   d, $CF                 ; wEntitiesClearedRooms
    ld   a, [hl]
    ld   [de], a
    pop  hl
    jr   .back
.out:
    pop  bc
.in:
    ld   a, c
    ld   [CAMERA_NOW], a
    and  a
    ret  z
    call .list
.give:
    ld   a, [hl+]
    and  a
    ret  z
    call .places
    push hl
    call .kept
    ld   a, [de]
    ld   [hl], a
    ld   a, [bc]
    ld   [de], a
    ld   a, l
    add  a, $10
    ld   l, a
    ld   d, $CF
    ld   a, [de]
    ld   [hl], a
    xor  a
    ld   [de], a
    pop  hl
    jr   .give
.list:                          ; a: a world -> hl: its screens
    sub  FIRST_WORLD
    add  a, a
    ld   e, a
    ld   d, $00
    ld   hl, CAMERA_LISTS
    add  hl, de
    ld   a, [hl+]
    ld   h, [hl]
    ld   l, a
    xor  a
    ldh  [$FFD7], a             ; (how many were looked at)
    ret
.places:                        ; a, [hl]...: -> bc: where the room's status is, de: the slot's
    ld   b, a
    ld   a, [hl+]
    ld   c, a
    ld   a, [hl+]
    ld   e, a
    ld   a, [hl+]
    ld   d, a
    ret
.kept:                          ; -> hl: where the status of the slot was kept
    ldh  a, [$FFD7]
    ld   l, a
    inc  a
    ldh  [$FFD7], a
    ld   a, l
    add  a, LOW(CAMERA_NOW) + 8
    ld   l, a
    ld   h, HIGH(CAMERA_NOW)
    ret

; The entities of the screen in hMapRoom, which is next to Link's (as he comes near, the camera has the game load them)
List:
    call $27D0
    ldh  a, [$FFF6]
    call ScreenOf
    ret  nc
    call Entry
    ld   a, [hl+]
    ld   h, [hl]
    ld   l, a
    ld   de, $0050              ; (behind its objects)
    add  hl, de
    ld   de, R_LIST
    ld   a, e
    ld   [R_ENTITIES], a
    ld   a, d
    ld   [R_ENTITIES + 1], a
.byte:
    ld   a, [hl+]
    ld   [de], a
    inc  de
    inc  a
    jr   nz, .byte
    ret

; a: a slot -> carry: a: its screen. Keeps c, de
ScreenOf:
    ld   b, a
    ld   a, [R_ROOMS]
    ld   l, a
    ld   a, [R_ROOMS + 1]
    ld   h, a
    push de
    ld   a, [R_SCREENS]
    ld   d, a
    ld   e, $00
.next:
    inc  hl
    inc  hl
    ld   a, [hl+]
    cp   b
    jr   z, .found
    inc  e
    ld   a, e
    cp   d
    jr   nz, .next
    pop  de
    and  a
    ret
.found:
    ld   a, e
    pop  de
    scf
    ret

; a: a screen -> hl: its 6 bytes in R_CAM. Keeps bc
Entry:
    ld   e, a
    add  a, a
    add  a, e
    add  a, a
    ld   e, a
    ld   d, $00
    ld   a, [R_CAM]
    ld   l, a
    ld   a, [R_CAM + 1]
    ld   h, a
    add  hl, de
    ret

; Each frame: one of the 9 rooms of the camera's window, once something could be different there. And once the game was saved: the slots again
Watch:
    ld   a, [R_EYE]
    and  a
    jr   nz, .eye
    ld   a, [R_LOOK]            ; without the camera: only what is behind the lines
    and  a
    ret  nz
    ld   a, $09
    ld   [R_LOOK], a
    ld   a, [R_GROUP]
    and  a
    ret  z
    jp   Edges
.eye:
    call Bright
    ld   a, [CAMERA_NOW]
    and  a
    call z, Again
    call Fasten
    ld   a, [CAM_ON]
    dec  a
    ret  nz
    ld   a, [$C124]
    and  a
    ret  nz
    ld   a, [R_LOOK]
    cp   $09
    jp   nc, Beaten
    ld   c, a
    ld   a, $01
    ld   [R_DRAWS], a
    call Look
    ret  c                      ; (not all of it: again)
    ld   hl, R_LOOK
    inc  [hl]
    ret
Again:
    ld   hl, BACK
    push hl
    ld   a, BANK_SELF
    push af
    ld   hl, $3FF5
    push hl
    ld   hl, $4015              ; Camera, in the first bank
    ld   a, FIRST_BANK
    jp   OUT

; The camera starts here: all rooms around, before it draws them
Around:
    call $27D0
    ld   a, [R_EYE]
    and  a
    ret  z
    ld   c, $00
.next:
    xor  a
    ld   [R_DRAWS], a
    push bc
    call Look
    pop  bc
    inc  c
    ld   a, c
    cp   $09
    jr   nz, .next
    ret

; Link came from another screen: what that one is like now, from here on the camera has to know
Came:
    xor  a
    ld   [R_LOOK], a
    ld   a, [R_EYE]
    and  a
    jp   z, Edges
    ld   a, [R_STARTED]
    and  a
    ret  z
    ld   a, [CAM_ON]
    and  a
    ret  z
    xor  a
    ld   [R_DRAWS], a
    ld   a, [R_PREV]
    jr   Build

; Each frame one room of the window: he can beat all enemies there from here. Then K needs nothing there any more
Beaten:
    ldh  a, [$FFE7]             ; hFrameCounter
    and  $0F
    cp   $09
    ret  nc
    cp   $04
    ret  z
    ld   c, a
    ld   b, $00
    ld   hl, CAM_OPEN
    add  hl, bc
    ld   a, [hl]
    and  a
    ret  z
    ld   hl, CAM_ROOMS
    add  hl, bc
    ld   a, [hl]
    ld   c, a
    call ScreenOf
    ret  nc
    ld   b, a
    call Entry
    ld   de, $0005
    add  hl, de
    ld   d, [hl]                ; a bit for each of them
    ld   h, $CF                 ; wEntitiesClearedRooms
    ld   l, c
    ld   a, d
    and  a
    ret  z
    and  [hl]
    cp   d
    ret  nz
    ld   a, b
    add  a, LOW(R_MET)
    ld   l, a
    ld   h, HIGH(R_MET)
    push hl
    ld   bc, $0000              ; -> c: a bit for each K
.rule:
    ld   a, [R_COUNT]
    cp   b
    jr   z, .end
    push bc
    call Rule
    pop  bc
    inc  hl
    ld   a, [hl]
    and  a
    jr   nz, .next
    call BitOf
    or   c
    ld   c, a
.next:
    inc  b
    jr   .rule
.end:
    pop  hl
    ld   a, [hl]
    or   c
    ld   [hl], a
    ret

; c: a room of the window -> carry: there is more to draw
Look:
    ld   a, c
    cp   $04
    ret  z                      ; (Link's, no carry)
    ld   hl, CAM_OPEN
    ld   b, $00
    add  hl, bc
    ld   a, [hl]
    and  a
    ret  z
    ld   hl, CAM_ROOMS
    add  hl, bc
    ld   a, [hl]
    call ScreenOf
    ret  nc
; a: a screen, c: its place in the window
Build:
    ldh  [$FFDB], a             ; hMultiPurpose4, 5
    ld   a, c
    ldh  [$FFDC], a
    ld   hl, R_ON               ; the state, and Link's objects, are back afterwards
    ld   de, KEEP_STATE
    ld   b, $70
    call CopyBytes
    ld   hl, OBJECTS
    ld   de, KEEP_OBJECTS
    call PackObjects
    ld   a, $01
    ld   [R_BUILD], a
    ldh  a, [$FFDB]
    ld   [R_HERE], a
    call Entry
    ld   a, [hl+]
    ld   e, a
    ld   a, [hl+]
    ld   d, a
    ld   a, [hl+]
    ld   [R_RULES], a
    ld   a, [hl+]
    ld   [R_RULES + 1], a
    ld   a, [hl]
    ld   [R_GOES], a
    push de
    ldh  a, [$FFDB]             ; its status
    ld   e, a
    ld   d, $00
    ld   a, [R_ROOMS]
    ld   l, a
    ld   a, [R_ROOMS + 1]
    ld   h, a
    add  hl, de
    add  hl, de
    add  hl, de
    inc  hl
    inc  hl
    ld   a, [hl]
    ldh  [$FFDD], a             ; hMultiPurpose6: its slot
    ld   l, a
    call SlotPage
    ld   c, [hl]
    pop  hl
    ld   de, KEEP_BASE          ; as the ROM has it, and the game shows it with this status
    ld   b, $50
.base:
    ld   a, [hl+]
    cp   CHEST
    jr   z, .chest
    cp   $A1
    jr   nz, .put
    ld   a, b
    ld   [R_SPOT], a
    ld   a, $A1
    bit  4, c
    jr   nz, .put
    ld   a, FLOOR
    jr   .put
.chest:
    bit  4, c
    jr   z, .put
    inc  a                      ; (open)
.put:
    ld   [de], a
    inc  de
    dec  b
    jr   nz, .base
    push bc
    ld   a, [R_SPOT]            ; 80 less it -> y, x
    cpl
    add  a, $51
    ld   b, $FF
.ten:
    inc  b
    sub  $0A
    jr   nc, .ten
    add  a, $0A
    swap b
    or   b
    ld   [R_SPOT], a
    ld   hl, KEEP_BASE
    ld   de, OBJECTS
    call SpreadObjects
    pop  bc
    ld   a, [R_WAS]
    and  c
    and  SOLVED
    jr   nz, .solved
    call Board.build
    jr   .built
.solved:
    call Looked
.built:
    ld   a, [R_PUT]
    cp   $FF
    call nz, Placed
    ld   a, [R_EYE]
    and  a
    jr   nz, .compare
    ldh  a, [$FFDC]             ; (Edges: which side)
    call Edge
    and  a
    jr   .done
.compare:
    call Compare
.done:
    push af
    ld   hl, KEEP_OBJECTS
    ld   de, OBJECTS
    call SpreadObjects
    ld   hl, KEEP_STATE
    ld   de, R_ON
    ld   b, $70
    call CopyBytes
    xor  a
    ld   [R_BUILD], a
    pop  af
    ret

CopyBytes:
    ld   a, [hl+]
    ld   [de], a
    inc  de
    dec  b
    jr   nz, CopyBytes
    ret
PackObjects:                    ; hl: rows 16 apart -> de: 80 bytes
    ld   c, $08
.row:
    ld   b, $0A
    call CopyBytes
    ld   a, l
    add  a, $06
    ld   l, a
    dec  c
    jr   nz, .row
    ret
SpreadObjects:                  ; and back
    ld   c, $08
.row:
    ld   b, $0A
    call CopyBytes
    ld   a, e
    add  a, $06
    ld   e, a
    dec  c
    jr   nz, .row
    ret

; What is in OBJECTS now, against what the camera has for this slot: its record, or KEEP_BASE. What is different goes into the record (a
; new one if there is none), and on the screen. Carry: the rest has to wait for the next frame
Compare:
    call FindRecord
    jr   c, .record
    ld   a, $FF
.record:
    ldh  [$FFDE], a             ; hMultiPurpose7: the record, $FF: none
    ld   e, $00                 ; the cell: y, x
    ld   c, $00                 ; and 0 to 79
.cell:
    call Object
    ld   b, [hl]
    call Recorded
    cp   b
    jr   z, .same
    push bc
    push de
    ld   a, [R_DRAWS]
    and  a
    jr   z, .keep
    call IsDrawn
    jr   nc, .keep
    ld   a, [$DC90]             ; wDrawCommandsVRAM1Size, wDrawCommandsSize: is there space?
    cp   $2C - 10
    jr   nc, .full
    ld   a, [$D600]
    cp   $F4 - 10
    jr   nc, .full
    pop  de
    pop  bc
    push bc
    push de
    ld   a, b
    call DrawAway
.keep:
    pop  de
    pop  bc
    push bc
    push de
    call Record
    pop  de
    pop  bc
.same:
    inc  c
    inc  e
    ld   a, e
    and  $0F
    cp   $0A
    jr   nz, .cell
    ld   a, e
    add  a, $06
    ld   e, a
    cp   $80
    jr   nz, .cell
    and  a
    ret
.full:
    pop  de
    pop  bc
    scf
    ret

; Blocks of the screens around that Link can touch over the line are not for pushing: only from there
Fasten:
    ld   hl, OBJECTS - $11
    ld   b, $0C
    ld   de, $0001
    call .row
    ld   hl, OBJECTS + $80 - 1
    ld   b, $0C
    call .row
    ld   hl, OBJECTS - 1
    ld   b, $08
    ld   de, $0010
    call .row
    ld   hl, OBJECTS + $0A
    ld   b, $08
.row:
    ld   a, [hl]
    cp   PUSH_BLOCK
    jr   nz, .no
    ld   [hl], BLOCK
.no:
    add  hl, de
    dec  b
    jr   nz, .row
    ret

; Without the camera: what is right behind each line, so that Link does not walk into something
Edges:
    xor  a
.side:
    ld   c, a
    add  a, LOW(R_BESIDE)
    ld   l, a
    ld   h, HIGH(R_BESIDE)
    ld   a, [hl]
    cp   $FF
    jr   z, .next
    push bc
    call Build
    pop  bc
.next:
    ld   a, c
    inc  a
    cp   $04
    jr   nz, .side
    ret
; a: a side: the row or column of the screen there that is in OBJECTS -> what is solid of it is behind the line (in KEEP_OBJECTS' place: OBJECTS' borders)
Edge:
    add  a, a
    add  a, a
    ld   e, a
    ld   d, $00
    ld   hl, .table
    add  hl, de
    ld   a, [hl+]               ; how many, from, to, step
    ld   b, a
    ld   a, [hl+]
    ld   e, a
    ld   a, [hl+]
    ld   c, a
    ld   a, [hl]
    ld   d, a
.cell:
    push bc
    push de
    call Object
    ld   l, [hl]
    ld   h, HIGH(SOLID)
    ld   a, [hl]
    pop  de
    pop  bc
    call IsSolid
    ld   a, $FF
    jr   nc, .free
    ld   a, $03                 ; (a wall)
.free:
    ld   l, c
    ld   h, HIGH(OBJECTS)
    ld   [hl], a
    ld   a, e
    add  a, d
    ld   e, a
    ld   a, c
    add  a, d
    ld   c, a
    dec  b
    jr   nz, .cell
    ret
.table:
    db   $0A, $70, LOW(OBJECTS) - $10, $01
    db   $0A, $00, LOW(OBJECTS) + $80, $01
    db   $08, $09, LOW(OBJECTS) - 1, $10
    db   $08, $00, LOW(OBJECTS) + $0A, $10

; a: how solid an object is -> carry: Link can't go there
IsSolid:
    cp   $01
    jr   z, .yes
    cp   $10
    ccf
    ret  nc
    and  $F0                    ; pits, open doors, spikes, belts let him on
    cp   $50
    ret  z
    cp   $70
    ret  z
    cp   $E0
    jr   c, .yes
    and  a
    ret
.yes:
    scf
    ret

; While a block goes over the line, Link waits (he could be on that screen before it lies there)
Hold:
    ld   a, [R_EYE]
    and  a
    ret  z
    ld   c, $0F
.next:
    ld   b, $C2
    ld   h, $C3
    ld   a, c
    add  a, $A0                 ; wEntitiesTypeTable
    ld   l, a
    ld   a, [hl]
    cp   $06                    ; ENTITY_PUSHED_BLOCK
    jr   nz, .no
    ld   h, b
    ld   a, c
    add  a, $80                 ; wEntitiesStatusTable
    ld   l, a
    ld   a, [hl]
    and  a
    jr   z, .no
    ld   l, c                   ; x, y
    ld   a, [hl]
    sub  $08
    cp   $91
    jr   nc, .over
    ld   a, l
    add  a, $10
    ld   l, a
    ld   a, [hl]
    sub  $10
    cp   $71
    jr   nc, .over
    ld   h, $C3                 ; wEntitiesRoomTable
    ld   a, c
    add  a, $E0
    ld   l, a
    ld   a, [REC_ROOM]
    cp   [hl]
    jr   z, .no
.over:
    ld   a, $02                 ; hLinkInteractiveMotionBlocked
    ldh  [$FFA1], a
    ret
.no:
    dec  c
    bit  7, c
    jr   z, .next
    ret

; A block was pushed over the line (03:51EB): it is on the screen there now
Crossed:
    ld   a, [R_CROSS]
    and  a
    ret  z
    xor  a
    ld   [R_CROSS], a
    ld   a, [R_EYE]
    and  a
    ret  z
    ld   a, [R_CROSS + 1]       ; x
    ld   b, a
    ld   a, [R_CROSS + 2]
    ld   c, a
    ld   a, [R_CROSS + 3]       ; the free camera has it there already?
    ld   hl, REC_ROOM
    cp   [hl]
    jr   z, .line
    ld   hl, CAM_ROOMS + 1
    ld   de, $0001
    cp   [hl]
    jr   z, .cell
    ld   l, LOW(CAM_ROOMS + 7)
    ld   de, $0107
    cp   [hl]
    jr   z, .cell
    ld   l, LOW(CAM_ROOMS + 3)
    ld   de, $0203
    cp   [hl]
    jr   z, .cell
    ld   de, $0305
    jr   .cell
.line:
    ld   de, $0305              ; the side, its place in the window
    ld   a, b
    cp   $A0
    jr   c, .rows
    sub  $A0
    cp   $20
    jr   c, .x
    ld   de, $0203
    ld   a, b
    add  a, $A0
.x:
    ld   b, a
    jr   .cell
.rows:
    ld   de, $0107
    ld   a, c
    sub  $80
    cp   $20
    jr   c, .y
    ld   de, $0001
.y:
    and  $7F
    ld   c, a
.cell:                          ; b, c: where it is on that screen
    ld   a, b
    swap a
    and  $0F
    ld   b, a
    ld   a, c
    and  $F0
    or   b
    ld   [R_PUT], a
    ; was it a rolling block?
    push de
    ld   e, a
    ld   a, d
    ld   hl, .back
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ld   a, e
    add  a, [hl]
    ld   e, a                   ; where it was
    ld   b, PUSH_BLOCK
    ld   hl, R_DICE
.die:
    ld   a, [hl]
    cp   $FF
    jr   z, .noDie
    cp   e
    jr   z, .rolls
    inc  l
    inc  l
    ld   a, l
    cp   DICE_END
    jr   nz, .die
    jr   .noDie
.rolls:
    pop  de
    push de
    push hl
    inc  l
    ld   c, [hl]
    ld   a, d
    ld   hl, Dice.down
    cp   $02
    jr   c, .roll
    ld   hl, Dice.across
.roll:
    ld   b, $00
    add  hl, bc
    ld   a, [hl]
    call DieObject
    ld   b, a
    pop  hl                     ; it is none of this screen's any more
.shift:
    ld   a, l
    cp   DICE_END - 2
    jr   z, .last
    inc  l
    inc  l
    ld   a, [hl+]
    ld   c, [hl]
    dec  l
    dec  l
    dec  l
    ld   [hl+], a
    ld   [hl], c
    inc  l
    jr   .shift
.last:
    ld   [hl], $FF
.noDie:
    ld   a, b
    ld   [R_PUT + 1], a
    pop  de
    ld   a, $01
    ld   [R_DRAWS], a
    ld   c, e
    ld   a, d
    add  a, LOW(R_BESIDE)
    ld   l, a
    ld   h, HIGH(R_BESIDE)
    ld   a, [hl]
    cp   $FF
    call nz, Build
    ld   a, $FF
    ld   [R_PUT], a
    xor  a
    ld   [R_LOOK], a
    ret
.back:                          ; from the cell there to the one here
    db   256 - $70, $70, 256 - $09, $09

; Build: the block is put there, and the screen kept like this. What do the rules say?
Placed:
    ld   e, a
    call Object
    ld   a, [R_PUT + 1]
    ld   [hl], a
    call Board.where            ; (never seen: the blocks there that nobody can push are not known yet)
    ld   a, l
    or   $0C
    ld   l, a
    di
    ld   a, BOARDS
    ld   [$4000], a
    ld   b, [hl]
    xor  a
    ld   [$4000], a
    ei
    ld   a, b
    cp   $A5
    call nz, .fixed
    call SaveBoard
    ld   b, $00
.rule:
    ld   a, [R_COUNT]
    cp   b
    ret  z
    call BitOf
    ld   c, a
    ld   a, [R_DONE]
    and  c
    jr   nz, .next
    call Rule
    inc  hl
    ld   a, [hl+]
    ld   d, a
    cp   $01                    ; B, U, H, Q
    jr   z, .test
    cp   $02
    jr   z, .test
    cp   $08
    jr   z, .test
    cp   $0F
    jr   nz, .next
.test:
    inc  hl
    inc  hl
    inc  hl
    ld   a, [hl+]
    ld   [R_FULL], a
    ld   a, [hl+]
    ld   [R_LOCAL], a
    push bc
    push de
    ld   c, a
    ld   a, [R_LOCAL]
    and  a
    call nz, Test
    pop  de
    pop  bc
    push af
    ld   a, d
    cp   $02                    ; U: the block is on a button there. That stays (KEEP_STATE comes back)
    jr   nz, .met
    pop  af
    ld   a, b
    add  a, LOW(R_PRESSED)
    ld   l, a
    ld   h, HIGH(R_PRESSED)
    ld   d, [hl]
    add  a, LOW(KEEP_STATE) - LOW(R_ON)
    ld   l, a
    ld   h, HIGH(KEEP_STATE)
    ld   [hl], d
    jr   .next
.met:
    pop  af
    ld   a, [R_HERE]
    push af
    add  a, LOW(R_MET)
    ld   l, a
    ld   h, HIGH(R_MET)
    pop  af
    ld   a, [R_LOCAL]
    jr   nc, .no
    and  a
    jr   z, .next
    ld   a, [hl]
    or   c
    ld   [hl], a
    jr   .next
.no:
    and  a
    jr   z, .next
    ld   a, c
    cpl
    and  [hl]
    ld   [hl], a
.next:
    inc  b
    jr   .rule
.fixed:                         ; R_FIXED: a bit for each block of KEEP_BASE
    ld   hl, KEEP_BASE
    ld   de, R_FIXED
    ld   c, $08
.row:
    push bc
    ld   bc, $0000
    push de
    ld   de, $0A00
.column:
    ld   a, [hl+]
    cp   BLOCK
    jr   nz, .noBlock
    scf
    jr   .bit
.noBlock:
    and  a
.bit:
    rr   b
    rr   c
    dec  d
    jr   nz, .column
    ld   d, $06                 ; (the 10 bits are the upper ones of 16)
.down:
    srl  b
    rr   c
    dec  d
    jr   nz, .down
    pop  de
    ld   a, c
    ld   [de], a
    inc  de
    ld   a, b
    ld   [de], a
    inc  de
    pop  bc
    dec  c
    jr   nz, .row
    ret

; c: a cell (0-79) -> a: the object the camera has there. Keeps bc, de
Recorded:
    ldh  a, [$FFDE]
    inc  a
    jr   z, .base
    push de
    call RecordAt
    ld   b, $00
    add  hl, bc
    ld   a, $06
    ldh  [$FF70], a
    ld   d, [hl]
    ld   a, $01
    ldh  [$FF70], a
    ld   a, d
    pop  de
    push af
    call Object
    ld   b, [hl]
    pop  af
    ret
.base:
    ld   a, LOW(KEEP_BASE)
    add  a, c
    ld   l, a
    ld   h, HIGH(KEEP_BASE)
    ld   a, [hl]
    ret

; -> hl: the record. Keeps bc
RecordAt:
    ldh  a, [$FFDE]
    ld   hl, $D000
    ld   de, $01E0              ; REC_SIZE
.next:
    and  a
    ret  z
    add  hl, de
    dec  a
    jr   .next

; -> carry: a: the record of the slot in hMultiPurpose6
FindRecord:
    ld   b, $00
    ld   a, $07
    ldh  [$FF70], a
.next:
    ld   a, LOW(REC_USED)
    add  a, b
    ld   l, a
    ld   h, HIGH(REC_USED)
    ld   a, [hl]
    and  a
    jr   z, .no
    ld   a, l
    sub  $08                    ; REC_ROOM
    ld   l, a
    ldh  a, [$FFDD]
    cp   [hl]
    jr   z, .found
.no:
    inc  b
    ld   a, b
    cp   $08
    jr   nz, .next
    ld   a, $01
    ldh  [$FF70], a
    and  a
    ret
.found:
    ld   a, $01
    ldh  [$FF70], a
    ld   a, b
    scf
    ret

; b: an object, c: its cell (0-79) -> it is in the record
Record:
    ldh  a, [$FFDE]
    inc  a
    call z, NewRecord
    call RecordAt
    ld   d, b
    ld   b, $00
    add  hl, bc
    ld   b, d
    call .write                 ; the object, and the one shown
    ld   de, $0050
    add  hl, de
    call .write
    ld   a, l                   ; its 4 attributes: $A0 + 4 * the cell
    sub  c
    ld   l, a
    jr   nc, .page
    dec  h
.page:
    add  hl, de
    ld   d, $00
    ld   e, c
    add  hl, de
    add  hl, de
    add  hl, de
    add  hl, de
    ld   a, b                   ; from ATTR_CACHE (WRAM bank 7)
    ld   d, $00
    add  a, a
    rl   d
    add  a, a
    rl   d
    ld   e, a
    ld   a, d
    add  a, $D4
    ld   d, a
    ld   c, $04
.attribute:
    ld   a, $07
    ldh  [$FF70], a
    ld   a, [de]
    inc  de
    ld   b, a
    ld   a, $06
    ldh  [$FF70], a
    ld   a, b
    ld   [hl+], a
    dec  c
    jr   nz, .attribute
    ld   a, $01
    ldh  [$FF70], a
    ret
.write:
    ld   a, $06
    ldh  [$FF70], a
    ld   [hl], b
    ld   a, $01
    ldh  [$FF70], a
    ret

; A record of the slot in hMultiPurpose6, as KEEP_BASE. Keeps bc
NewRecord:
    push bc
    ld   a, $07
    ldh  [$FF70], a
    ld   hl, REC_USED
    ld   c, $00
.free:
    ld   a, [hl+]
    and  a
    jr   z, .found
    inc  c
    ld   a, c
    cp   $08
    jr   nz, .free
    ld   a, $01
    ldh  [$FF70], a
    ld   a, [REC_NEXT]
    inc  a
    and  $07
    ld   [REC_NEXT], a
    ld   c, a
.found:
    ld   a, $07
    ldh  [$FF70], a
    ldh  a, [$FFDD]
    ld   b, a
    ld   a, c
    ldh  [$FFDE], a
    add  a, LOW(REC_USED) - 8
    ld   l, a
    ld   h, HIGH(REC_USED)
    ld   [hl], b                ; REC_ROOM
    add  a, $08
    ld   l, a
    ld   [hl], $01
    add  a, $08
    ld   l, a
    ld   [hl], $00              ; REC_DOOR
    ld   a, $01
    ldh  [$FF70], a
    ld   c, $00
.cell:
    ld   a, LOW(KEEP_BASE)
    add  a, c
    ld   l, a
    ld   h, HIGH(KEEP_BASE)
    ld   b, [hl]
    push bc
    call Record
    pop  bc
    inc  c
    ld   a, c
    cp   $50
    jr   nz, .cell
    pop  bc
    ret

; e: a cell (y, x) of the window's room in hMultiPurpose5 -> carry: it is in the part of the map that is drawn
IsDrawn:
    ldh  a, [$FFDC]
    call Away
    ld   a, e
    and  $0F
    add  a, a
    ld   l, a
    ld   a, b                   ; 20 tiles for each room
    add  a, a
    add  a, a
    add  a, b
    add  a, a
    add  a, a
    add  a, l
    ld   hl, CAM_X0
    add  a, [hl]
    ld   hl, CAM_DRAWN
    call .between
    ret  nc
    ld   a, c                   ; 16
    swap a
    and  $F0
    ld   b, a
    ld   a, e
    swap a
    and  $0F
    add  a, a
    add  a, b
    ld   hl, CAM_X0 + 1
    add  a, [hl]
    ld   hl, CAM_DRAWN + 2
.between:                       ; a or a + 1 from [hl] to [hl + 1]: carry
    inc  a
    ld   b, a
    sub  [hl]
    add  a, a
    ccf
    ret  nc
    inc  hl
    dec  b
    ld   a, [hl]
    sub  b
    add  a, a
    ccf
    ret

; a: a room of the window (0-8) -> b, c: how many rooms it is to the right and below. Keeps de
Away:
    ld   c, $FF
.row:
    cp   $03
    jr   c, .column
    sub  $03
    inc  c
    jr   .row
.column:
    dec  a
    ld   b, a
    ret

; a: an object, e: its cell in the window's room in hMultiPurpose5: on the screen
DrawAway:
    ld   d, a
    ldh  a, [$FFDC]
    call Away
    ld   a, b                   ; 160 for each room to the right, 128 down
    and  a
    jr   z, .x
    ld   b, $A0
    dec  a
    jr   z, .x
    ld   b, $60
.x:
    ld   a, e
    swap a
    and  $F0
    add  a, b
    ldh  [$FFCE], a
    ld   a, c
    and  $01
    rrca
    ld   c, a
    ld   a, e
    and  $F0
    add  a, c
    ldh  [$FFCD], a
    ld   c, d
    jp   Put.at
#ENDIF

; h, l: a slot's low byte in l -> hl: its status
SlotPage:
    ld   a, [REC_MAP]
    cp   $06
    ld   h, $D9                 ; wIndoorARoomStatus, B
    ret  c
    inc  h
    ret

; ---- What it does, a bit in each frame
Act:
    ld   h, a
    ld   a, [R_DO]
    ld   l, a
    ld   a, [R_ONLY]
    and  a
    jp   nz, .only
    ld   a, [hl+]
    and  a
    jp   z, .end
    dec  a
    jp   z, .open
    dec  a
    jp   z, .chest
    dec  a
    jp   z, .shut
    dec  a
    jp   z, .tiles
    dec  a
    jp   z, .enemies
    dec  a
    jp   z, .path
    dec  a
    jp   z, .text
    dec  a
    jr   nz, .others
    xor  a
    ld   [R_DO + 1], a
    jp   Restart
.others:                        ; enemies come on other screens: these are not cleared any more
    ld   b, [hl]
    inc  hl
.other:
    push hl
    ld   a, [hl]
    add  a, LOW(R_MET)
    ld   l, a
    ld   h, HIGH(R_MET)
    push hl
    push bc
    call .fights
    pop  bc
    pop  hl
    cpl
    and  [hl]
    ld   [hl], a
    pop  hl
    inc  hl
    dec  b
    jr   nz, .other
    jp   .done
.fights:                        ; -> a: a bit for each K
    ld   bc, $0000
.fight:
    ld   a, [R_COUNT]
    cp   b
    ld   a, c
    ret  z
    push bc
    call Rule
    pop  bc
    inc  hl
    ld   a, [hl]
    and  a
    jr   nz, .noFight
    call BitOf
    or   c
    ld   c, a
.noFight:
    inc  b
    jr   .fight
.only:                          ; only its enemies
    ld   a, [hl+]
    and  a
    jr   z, .noMore
    cp   $05
    jp   z, .enemies
    ld   bc, $0000
    cp   $04
    jr   z, .number
    cp   $06
    jr   z, .pairs
    cp   $07
    jr   z, .two
    cp   $09
    jr   z, .numbers
    jp   .done
.number:
    inc  hl
    ld   c, [hl]
    inc  hl
    jr   .skip
.pairs:
    ld   c, [hl]
    inc  hl
    sla  c
    jr   .skip
.two:
    ld   c, $02
    jr   .skip
.numbers:
    ld   c, [hl]
    inc  hl
.skip:
    add  hl, bc
    jp   .done
.noMore:
    xor  a
    ld   [R_ONLY], a
    ld   [R_DO + 1], a
    ret
.path:
    call StartRaft
    jr   .done
.text:
    ld   d, h
    ld   e, l
    inc  hl
    inc  hl
    push de
    call .done
    pop  hl
    jp   Text
.end:
    xor  a
    ld   [R_DO + 1], a
    ld   [R_LOOK], a
    ld   a, [R_DONE]
    ld   b, a
    ld   a, [R_ALL]
    ld   c, a
    and  b
    cp   c
    ret  nz
    ld   [R_SOLVED], a          ; all of them: it stays so
    ld   a, [R_FLAGS]
    bit  2, a
    jr   z, .status
    xor  a
    ld   [$C18E], a
.status:
    ld   a, [REC_ROOM]
    ld   l, a
    ld   h, $D9                 ; wIndoorARoomStatus, B
    ld   a, [REC_MAP]
    cp   $06
    jr   c, .first
    inc  h
.first:
    set  5, [hl]
    ld   a, [hl]
    ldh  [$FFF8], a
    ld   a, [R_GROUP]
    and  a
    ret  z
    ld   a, [R_SCREENS]         ; the other screens' as well
    ld   b, a
    ld   a, [R_ROOMS]
    ld   e, a
    ld   a, [R_ROOMS + 1]
    ld   d, a
.screen:
    ld   a, [de]
    inc  de
    add  a, STATUS_PAGE - $E0 & $FF
    ld   h, a
    ld   a, [de]
    inc  de
    ld   l, a
    set  5, [hl]
    ld   a, [de]                ; (its slot has it now)
    inc  de
    and  a
    jr   z, .noSlot
    ld   l, a
    call SlotPage
    set  5, [hl]
.noSlot:
    dec  b
    jr   nz, .screen
    ld   [R_LOOK], a
    ret
.done:                          ; hl: what comes next
    ld   a, l
    ld   [R_DO], a
    ld   a, h
    ld   [R_DO + 1], a
    xor  a
    ld   [R_STEP], a
    ret
.open:
    ld   a, [$C188]             ; (they are still moving)
    ld   b, a
    ld   a, [$C18D]
    or   b
    ret  nz
    ld   a, [R_DOOR]
    ld   b, a
    xor  a
    ld   [R_DOOR], a
    ld   [R_LOOK], a
    ld   a, b
    cp   $02
    jr   nz, .done
    ld   a, $01
    ld   [$C190], a
    ld   [$C18C], a             ; wEnqueueDoorsOpening
    ld   a, $04                 ; NOISE_SFX_DOOR_UNLOCKED
    ldh  [$FFF4], a
    jr   .done
.shut:
    ld   a, [$C188]
    and  a
    ret  nz
    ld   a, [R_DOOR]
    and  a
    jr   nz, .done
    inc  a
    ld   [R_DOOR], a
    jr   .done
.chest:
    ldh  a, [$FFF8]             ; (he has it already)
    and  $10
    jr   nz, .done
    push hl
    xor  a                      ; (patches/ownrooms.py addChests knows where: as 02:5ECC, but it is in bank 2)
    call .spot
    ld   a, $03                 ; TRANSCIENT_VFX_CHEST_APPEARS
    call $0CC7                  ; AddTranscientVfx
    pop  hl
    jr   .done
.spot:
    ld   a, [REC_SPOT]
    ld   b, a
    swap a
    and  $F0
    ld   c, a
    ld   a, b
    and  $F0
    ld   b, a
    ldh  a, [$FF99]             ; one down if Link is there
    sub  b
    sub  $08
    cp   $10
    jr   nc, .free
    ldh  a, [$FF98]
    sub  c
    add  a, $08
    cp   $20
    jr   nc, .free
    ld   a, b
    add  a, $10
    ld   b, a
.free:
    ld   a, c
    add  a, $08
    ldh  [$FFD7], a
    ld   a, b
    add  a, $10
    ldh  [$FFD8], a
    ret
; F: a square in each frame
.tiles:
    call .which
    jp   nc, .done
    ld   a, d
    cp   FLOOR
    jr   z, .put
    cp   $20                    ; (something solid: not on Link)
    jr   z, .solid
    cp   BLOCK
    jr   c, .put
    cp   PUSH_BLOCK + 1
    jr   nc, .put
.solid:
    ld   a, e
    swap a
    and  $F0
    ld   b, a
    ldh  a, [$FF98]
    sub  b
    add  a, $07
    cp   $1E
    jr   nc, .put
    ld   a, e
    and  $F0
    ld   b, a
    ldh  a, [$FF99]
    sub  b
    cp   $20
    ret  c
.put:
    ld   hl, R_STEP
    inc  [hl]
    ld   a, d
    cp   BLOCK
    call z, .fix
    ld   a, d
    jp   Put
.fix:                           ; (nobody pushes this one)
    push de
    ld   a, e
    swap a
    and  $0F
    add  a, a
    add  a, LOW(R_FIXED)
    ld   l, a
    ld   h, HIGH(R_FIXED)
    ld   a, e
    and  $0F
    cp   $08
    jr   c, .low
    inc  l
    sub  $08
.low:
    ld   b, a
    call BitOf
    or   [hl]
    ld   [hl], a
    pop  de
    ret
.spawn:
    ld   hl, BACK
    push hl
    ld   hl, $3B86              ; SpawnNewEntity_trampoline: de
    push hl
    jp   OUT
; E: an enemy in each frame
.enemies:
    call .which
    jp   nc, .done
    ld   hl, R_STEP
    inc  [hl]
    push de
    ld   a, d
    ld   bc, $0000
    call .spawn
    pop  bc
    ret  c
    ld   hl, $C460              ; wEntitiesLoadOrderTable: (the game does not remember whether it was beaten)
    add  hl, de
    ld   [hl], $FF
    ld   a, c
    swap a
    and  $F0
    add  a, $08
    ldh  [$FFD7], a
    ld   hl, $C200              ; wEntitiesPosXTable
    add  hl, de
    ld   [hl], a
    ld   a, c
    and  $F0
    add  a, $10
    ldh  [$FFD8], a
    ld   hl, $C210              ; wEntitiesPosYTable
    add  hl, de
    ld   [hl], a
    ld   hl, $C310              ; wEntitiesPosZTable
    add  hl, de
    ld   [hl], $00
    ld   a, $02                 ; TRANSCIENT_VFX_POOF
    jp   $0CC7
.which:                         ; hl: number, how many, cells -> d: the number, carry: e: the cell that is next. Else hl: what comes next
    ld   d, [hl]
    inc  hl
    ld   b, [hl]
    inc  hl
    ld   a, [R_STEP]
    cp   b
    jr   nc, .all
    add  a, l
    ld   l, a
    jr   nc, .page
    inc  h
.page:
    ld   e, [hl]
    scf
    ret
.all:
    ld   c, b
    ld   b, $00
    add  hl, bc
    and  a
    ret
"""


def cellOf(cell):
    return cell // 10 << 4 | cell % 10


MASKED = "UOPXAN"       # rules that remember each of their squares by a bit


def compiled(drawing, at, group=0, rooms=(), camera=None):
    """The bytes for the game, which go to this address, and where in them those of each screen start. group: a big room's number, rooms: its screens',
    camera: with the free camera its patches/ownrooms.py CameraRoom, else None, and for each screen its objects and entities in the ROM"""
    from patches.font import encode
    texts = [encode(text) for text in drawing.texts]
    starts = [at + sum(map(len, texts[:n])) for n in range(len(texts))]
    result, places, fixes, rules_at = b"".join(texts), [], [], []
    for part in drawing.parts():
        places.append(at + len(result))
        if group:
            goes = sum(1 << n for n, side in enumerate("NSWE") if side in part.goes_on)
            met = [sum(1 << n for n, rule in enumerate(drawing.rules) if not _waits(drawing, rule, screen)) for screen in range(len(rooms))]
            result += bytes((group, part.n, len(rooms), goes, *met, *([0xFF] * (16 - len(rooms)))))
            beside = [drawing._beyond(part.n, side) for side in "NSWE"]
            result += bytes(0xFF if n is None else n for n in beside)
            result += b"".join(bytes((ownrooms.mapOf(room), room & 0xFF, camera[0].slots[n] & 0xFF if camera[0] else 0)) for n, room in enumerate(rooms))
            fixes.append((len(result), goes))
            result += b"\0\0"
        else:
            result += b"\0"
        data, rules = _screen(drawing, part, starts)
        rules_at.append(at + len(result) + rules)
        result += data
    if group:
        table, blocks = b"", b""
        brought = {drawing.screen[cell] for rule in drawing.rules for _, cells in rule.enemies for cell in cells}  # (there he has to go)
        fights = iter([0 if part.n in brought else sum(1 << n for n, (enemy, _) in enumerate(part.enemies) if roomdraw.ENEMIES[enemy][1]) for part in drawing.parts()])
        blocks_at = at + len(result) + 6 * len(rooms)
        for (_, goes), rules, (objects, entities) in zip(fixes, rules_at, camera[1]):
            table += (blocks_at + len(blocks)).to_bytes(2, "little") + rules.to_bytes(2, "little") + bytes((goes, next(fights)))
            blocks += bytes(objects) + bytes(entities)
        for place, _ in fixes:
            result = result[:place] + (at + len(result)).to_bytes(2, "little") + result[place + 2:]
        result += table + blocks
    return result, places


def _waits(drawing, rule, screen):
    """Is there something on this screen that has to be done for it? (Only for those that look at what is there: WIDE)"""
    if rule.when == "K":
        return any(roomdraw.ENEMIES[enemy][1] for enemy, _ in drawing.enemiesOn(screen, drawing.allEnemies()))
    if rule.when == "M":
        return any(tile in roomdraw.CARDS and drawing.screen[cell] == screen for cell, tile in enumerate(drawing.tiles))
    return any(drawing.screen[cell] == screen for cell in rule.cells)


def _screen(drawing, part, starts):
    """Its bytes, and where in them the rules start. starts: the addresses of the texts"""
    tile = lambda cell: drawing.tiles[cell]
    where = lambda cells: [cellOf(part.local(cell)) for cell in cells if part.has(cell)]
    fixed = b"".join(sum(1 << x for x in range(10) if part.tiles[y * 10 + x] == roomdraw.BLOCK).to_bytes(2, "little") for y in range(8))
    rules = drawing.rules
    shut = bool(rules) and roomrules.Player(drawing).locked
    lever = part.tiles.index(roomdraw.LEVER) if roomdraw.LEVER in part.tiles else None
    arrow = any(rule.when == "S" and part.has(rule.cells[0]) for rule in rules)
    data = bytearray((bool(rules) | shut << 1 | arrow << 2 | bool(part.exits) << 3 | drawing.pieces() << 4, 0xFF if lever is None else cellOf(lever), len(rules), sum(1 << n for n, rule in enumerate(rules) if rule.counts))) + fixed
    later = [(cell, number) for cell, number in enumerate(part.tiles) if drawing.isLater(number)]
    data += bytes((len(later), *(number for cell, tile in later for number in (cellOf(cell), tile))))
    first = len(data)
    for rule in rules:
        cells = [cell for cell in rule.cells if part.has(cell)] if rule.when not in roomrules.PLAIN else []
        head = bytes((roomrules.WHEN.index(rule.when) + (sum(other.when == "R" for other in rules[:rules.index(rule)]) if rule.when == "R" else 0), 1 << rule.after if rule.after is not None else 0))
        body = bytes((rule.seconds, (1 << min(8, len(rule.cells))) - 1, len(cells), *where(cells)))
        if rule.when in MASKED:
            body += bytes(1 << rule.cells.index(cell) for cell in cells)
        elif rule.when == "G":
            body += bytes(map(tile, cells))
        elif rule.when == "Q":
            body += bytes(roomdraw.TARGETS.index(tile(cell)) for cell in cells)
        does = b""
        for kind, number, some in rule.do:
            here = where(some)
            if kind == "E":
                others = sorted({drawing.screen[cell] for cell in some if not part.has(cell)}) if roomdraw.ENEMIES[number][1] else []
                does += bytes((len(roomrules.DO) + 1, len(others), *others)) if others else b""
            if kind in "FEY" and not here or kind == "C" and part.chest is None:
                continue
            does += bytes((roomrules.DO.index(kind) + 1,))
            if kind == "F" and number == roomdraw.PITS[1] and drawing.dark():
                number = roomdraw.PITS[0]
            if kind == "Y":
                does += bytes((len(some), *(byte for cell in some for byte in (cellOf(part.local(cell)), drawing.inRom()[cell]))))
            elif kind == "M":
                does += starts[number].to_bytes(2, "little")
            elif number is not None:
                does += bytes((number, len(here), *here))
        does += b"\0"
        data += bytes((len(body) + len(does) + 4,)) + head + bytes((len(body) + 4,)) + body + does
    return bytes(data), first


def _picture(text):
    """8x8 tiles, one under the other"""
    rows = text.split()
    return b"".join(bytes((sum((int(color) & 1) << 7 - x for x, color in enumerate(row)), sum((int(color) >> 1) << 7 - x for x, color in enumerate(row)))) for row in rows)


def addObjects(rom):
    """What they look like. (The crystal has the same place in the video memory: roomdraw.py CRYSTAL_TILESET)"""
    from patches import bossdoors
    from roomInfo import RoomInfo
    doors = {number for pair in bossdoors.NIGHTMARE_DOORS for number in pair}
    bank = rom.banks[BANK]
    pictures = bytes(rom.banks[0x2D][0x1000 + roomdraw.CRYSTAL_TILESET * 0x100:][:0x100])
    ours = _picture(PRESSED_ART) + _picture(MARK_ART) + _picture(LEVER_ART) + _picture(STEP_ART) + _picture(LIT_ART) + bytes(16) + _picture(SWITCH_ART) + _picture(STONE_ART)
    bank[PICTURES - 0x4000:PICTURES - 0x4000 + 0x100] = pictures[:0x40] + ours + pictures[0x40 + len(ours):]
    dice, at = _picture(DICE_ART), PICTURES - 0x4000 - 0x100  # (tileset $2E: these in place of the crystal)
    bank[at:at + 0x100] = bank[PICTURES - 0x4000:PICTURES - 0x4000 + 0x100]
    for n, tile in enumerate(DICE_TILES):
        n = n * 2 if n < 3 else n * 2 - 5
        bank[at + tile * 16:at + tile * 16 + 16] = dice[n * 16:n * 16 + 16]
    for number, (tiles, flips, like, solid) in OBJECTS.items():
        assert number not in doors, "%02X is a door of patches/bossdoors.py" % number
        if number < OBJECTS_THERE:
            at = FOR_METATILES[1] + number * 4
            rom.banks[FOR_METATILES[0]][at:at + 4] = bytes(tiles)
        rom.banks[8][PHYSICS + number] = solid
        for map_nr in range(8):
            info = RoomInfo(rom, ownrooms.SLOTS[2 if map_nr >= 6 else 1][0], map_nr, False)
            attributes, start = rom.banks[info.attribute_bank], info.attribute_addr & 0x3FFF
            likes = like if isinstance(like, tuple) else (like,) * 4
            attributes[start + number * 4:start + number * 4 + 4] = bytes([ICE_PALETTES[map_nr] | bossdoors.MARK | bossdoors.VRAM1]) * 4 if tiles == ICE_TILES else \
                bytes(attributes[start + one * 4 + n] & 0x07 | flip for n, (one, flip) in enumerate(zip(likes, flips)))
    roompieces.addColors(rom)


def icePicture():
    """Its four tiles"""
    return b"".join(_picture(" ".join(row[x:x + 8] for row in roomdraw.ICE_PICTURE[y:y + 8])) for y in (0, 8) for x in (0, 8))


def tileColors():
    """For patches/tilecolors.py addTileColors: {map: {(tile, attributes): its colors}}"""
    from patches import bossdoors
    colors = tuple(r | g << 5 | b << 10 for r, g, b in roomdraw.ICE_COLORS)
    return {number: {(tile, 0x80 | bossdoors.VRAM1): colors for tile in ICE_TILES} for number in range(8)}


def _loadIce(rom):
    """At 00:2C9A, or after what patches/bossdoors.py has there"""
    bank, at = ITEM_TILES
    data = rom.banks[bank][at:at + 0x40] + icePicture()
    assert not any(rom.banks[BANK][ICE_ITEMS - 0x4000:ICE_ITEMS - 0x4000 + len(data)])
    rom.banks[BANK][ICE_ITEMS - 0x4000:ICE_ITEMS - 0x4000 + len(data)] = data
    call = ASM("ld a, $%02X\ncall $080C\ncall $%04X" % (BANK, CODE + 12))
    if rom.banks[0][0x2C9A + 8:0x2C9A + 20] == bytes(12):
        rom.patch(0x00, 0x2C9A + 8, "00" * 8, call)
    else:
        rom.patch(0x00, 0x2C9A, "3E0CCD0B0BEA002121C04711C0DC014000CD1429", call, fill_nop=True)


def drawnLists(rom):
    """Rooms that players drew have more objects than the game's tables have numbers for. So they have tables of their own, where EXTRA (patches/pieceart.py)
    has numbers that only mean something else in the game's rooms: the 4 tiles of each object, by map (0-7) their attributes, and how solid each is"""
    from patches import bossdoors
    from roomInfo import RoomInfo
    tiles, solids, colors, pool = bytearray(tileList(rom)), bytearray(rom.banks[8][PHYSICS:PHYSICS + 0x100]), [], pieceart.pool()
    for number, solid in roompieces.SOLID.items():
        solids[number] = solid
    for map_nr in range(8):
        info = RoomInfo(rom, ownrooms.SLOTS[2 if map_nr >= 6 else 1][0], map_nr, False)
        start = info.attribute_addr & 0x3FFF
        ours = bytearray(rom.banks[info.attribute_bank][start:start + 0x400])
        for number, (_, like, solid) in pieceart.EXTRA.items():
            solids[number] = solid
            if number not in pool.objects:  # (as that one)
                tiles[number * 4:number * 4 + 4] = tiles[like * 4:like * 4 + 4]
                ours[number * 4:number * 4 + 4] = ours[like * 4:like * 4 + 4]
                continue
            those = pool.objects[number]
            tiles[number * 4:number * 4 + 4] = bytes(tile for tile, _ in those)
            source = rom.banks[info.attribute_bank][start + like * 4:start + like * 4 + 4]
            ours[number * 4:number * 4 + 4] = bytes(color & 0x07 | flip | bossdoors.VRAM1 | bossdoors.MARK for color, (_, flip) in zip(source, those))
        colors.append(bytes(ours))
    return bytes(tiles), colors, bytes(solids)


def _setDrawer(rom):
    """What draws the gems: nobody touches it, and it does not count as an enemy"""
    rom.banks[0x20][roomdraw.GEM_DRAWER * 3:roomdraw.GEM_DRAWER * 3 + 3] = bytes((0x06, 0x40, BANK))
    from patches import rupees
    (bank, at), tile = puzzleart.CRYSTAL_FROM, puzzleart.CRYSTAL_TILE
    rupees._tile(rom, tile, rom.banks[bank][at:at + 0x20])
    rom.banks[3][roomdraw.GEM_DRAWER] = 0x82          # physics: harmless, 2 sprites
    rom.banks[3][0x02F1 + roomdraw.GEM_DRAWER] = 0x02  # not one of "all enemies"


def isOurs(number):
    """An object that the game does not have, or not like this. (drawnLists has more)"""
    return number in OBJECTS


def tileList(rom, pieces=True):
    """The 4 tiles of each object inside, with ours. pieces: those of patches/roompieces.py, too"""
    data = bytearray(rom.banks[FOR_METATILES[0]][FOR_METATILES[1]:FOR_METATILES[1] + OBJECTS_THERE * 4].ljust(0x400, b"\0"))
    for number, (tiles, *_) in OBJECTS.items():
        data[number * 4:number * 4 + 4] = bytes(tiles)
    for number in roompieces.SOLID if pieces else ():
        data[number * 4:number * 4 + 4] = roompieces.tiles(number)
    return bytes(data)


def finish(rom):
    """Once no other patch changes what objects look like"""
    if not wanted():
        return
    _loadIce(rom)
    tiles, colors, solids = drawnLists(rom)
    bank, at = rom.banks[banks.OBJECT_TILES], NEW_LIST - 0x4000
    for number in (BANK, *range(custombanks.FIRST + custombanks.RULES, custombanks.FIRST + custombanks.RULES_END)):
        if any(rom.banks[number][:0x10]):
            rom.banks[number][TILES - 0x4000:TILES - 0x4000 + 0x400] = tiles
    bank[:] = rom.banks[FOR_METATILES[0]]
    bank[at:at + 0x400] = tileList(rom, False)
    roompieces.addLists(rom, tiles, colors, solids)
    for address in (0x2278, 0x3034):
        rom.patch(0x00, address, ASM("ld hl, $43B0"), ASM("ld hl, $%04X" % NEW_LIST))


def wanted(big=False):
    """Does the seed have such rooms? big: such with more than one screen"""
    import ownrooms as own
    drawings = [own.drawingOf(name) for name in own.names if own.drawingOf(name)]
    return any(len(drawing.screens) > 1 if big else drawing.engine() for drawing in drawings)


def _setEngine(rom, number):
    """The code in this bank"""
    asm = Assembler()
    asm.process(CODE_ASM.replace("BANK_SELF   := $%02X" % BANK, "BANK_SELF   := $%02X" % (number & 0xFF)), base_address=CODE, bank=number)
    asm.link()
    code, bank = list(asm.getSections())[0].data, rom.banks[number]
    assert not any(bank[:TILES - 0x4000]) and CODE + len(code) <= TILES, len(code)
    bank[0:len(code)] = code
    bank[SOLID - 0x4000:SOLID - 0x4000 + 0x100] = rom.banks[8][PHYSICS:PHYSICS + 0x100]
    for number, solid in (*roompieces.SOLID.items(), *((number, solid) for number, (_, _, solid) in pieceart.EXTRA.items())):
        bank[SOLID - 0x4000 + number] = solid


def addRules(rom):
    """Once patches/crossed.py put the rooms there"""
    if not wanted():
        return
    from patches.crossed import _stub
    from patches.doors import STUB_ADDR
    addObjects(rom)
    if roompieces.wanted():
        roompieces.addPieces(rom)
    _setDrawer(rom)
    from patches import freecamera
    _setEngine(rom, BANK)
    first, number, at, there, groups = rom.banks[BANK], custombanks.FIRST + custombanks.RULES - 1, 0x8000, {}, 0
    cameras = {one.screens[0]: one for one in getattr(rom, "camera_rooms", ())}
    lists = 0
    for n, one in enumerate(cameras.values()):
        places = b"".join(bytes(((ownrooms.STATUS >> 8) + (room - ownrooms.FIRST >> 8), room & 0xFF, slot & 0xFF, 0xD8 + (slot >> 8))) for room, slot in zip(one.screens, one.slots)) + b"\0"
        start = CAMERA_LISTS + 2 * ownrooms.MOST_CAMERAS + lists
        first[CAMERA_LISTS - 0x4000 + 2 * n:CAMERA_LISTS - 0x4000 + 2 * n + 2] = start.to_bytes(2, "little")
        first[start - 0x4000:start - 0x4000 + len(places)] = places
        lists += len(places)
        assert start + len(places) <= PICTURES - 0x100
        for room in one.screens:
            first[CAMERA_OF - 0x4000 + room - ownrooms.FIRST] = one.world
    for room, here in rom.own_rooms.items():
        if not here.drawing or here.screen or not roomdraw.read(here.drawing).engine():
            continue
        drawing, rooms, group = roomdraw.read(here.drawing), [room], 0
        if len(drawing.screens) > 1:
            groups += 1
            rooms, group = [other for other, its in rom.own_rooms.items() if (its.id & 0xFF, its.number) == (here.id, here.number) and its.drawing], groups
        key = here.drawing, group  # (a room that is there twice has its rules once, but not a big one)
        if key not in there:
            camera = (cameras.get(room), [(freecamera.ownObjects(rom, one), rom.own_rooms[one].entities) for one in rooms]) if group else None
            data, places = compiled(drawing, at, group, rooms, camera)
            if at + len(data) > 0x8000:
                number, at = number + 1, DATA
                assert number < custombanks.FIRST + custombanks.RULES_END, "too many rules"
                _setEngine(rom, number)
                data, places = compiled(drawing, at, group, rooms, camera)
                assert at + len(data) <= 0x8000, "too many rules"
            rom.banks[number][at - 0x4000:at - 0x4000 + len(data)] = data
            there[key] = number, places
            at += len(data)
        where, places = there[key]
        for one, start in zip(rooms, places):
            first[ROOM_BANKS - 0x4000 + one - ownrooms.FIRST] = where & 0xFF
            place = DIRECTORY - 0x4000 + (one - ownrooms.FIRST) * 2
            rom.banks[where][place:place + 2] = start.to_bytes(2, "little")
    if groups:
        rom.banks[0][0x149] = 0x04  # (BOARDS: 128 KB)
        # A block that was pushed is an object of the room again. Over the line to the next screen: Crossed (else that would be some other memory)
        _stub(rom, 0x03, PUSHED, """
            ld   d, a
            push hl
            ldh  a, [$%04X]         ; hOwnMap
            and  a
            jr   z, here
            call $27D0
            ldh  a, [$FFF6]         ; (over the line the free camera has it in the other screen, with a place there)
            ld   hl, $%04X          ; REC_ROOM
            cp   [hl]
            jr   nz, away
            ldh  a, [$FFCE]         ; hIntersectedObjectLeft, Top
            cp   $A0
            jr   nc, away
            ldh  a, [$FFCD]
            cp   $80
            jr   nc, away
        here:
            pop  hl
            ld   [hl], d
            ld   a, d
            ld   [$DDD8], a
            ret
        away:
            ld   hl, $BFD2          ; R_CROSS
            ld   [hl], h
            inc  l
            ldh  a, [$FFCE]
            ld   [hl+], a
            ldh  a, [$FFCD]
            ld   [hl+], a
            ldh  a, [$FFF6]
            ld   [hl], a
            pop  hl
            pop  hl                 ; (nothing to draw: not back there)
            pop  de
            ret
        """ % (0xFF00 | ownrooms.HRAM, ownrooms.RECORD + 1))
        rom.patch(0x03, 0x11EB, ASM("pop af\nld [hl], a\nld [$DDD8], a"), ASM("pop af\ncall $%04X" % PUSHED), fill_nop=True)
    # In each frame, before the doors (patches/doors.py has a stub there)
    _stub(rom, 0x02, STUB, """
        ldh  a, [$%04X]         ; hOwnMap
        and  a
        jp   z, $%04X
        call $27D0              ; EnableSRAM
        ld   a, [$%04X]         ; R_BANK: is it one?
        sub  $%02X
        cp   $%02X
        jp   nc, $%04X
        call far
        ldh  a, [$FFD7]
        and  a
        jp   z, $%04X
        ld   a, [$C18E]         ; (what was at 02:5D4F)
        ret
    far:
        %s
    """ % (ownrooms.HRAM, STUB_ADDR, STATE + 0x5F, custombanks.RULES, custombanks.RULES_END - custombanks.RULES, STUB_ADDR, STUB_ADDR,
           custombanks.enter(0x4000, "ld a, [$%04X]" % (STATE + 0x5F), "$02")))
    rom.patch(0x02, 0x1D4F, ASM("call $%04X" % STUB_ADDR), ASM("call $%04X" % STUB))
    # The pictures: tileset $2F is in this bank (00:062F, 00:2F60)
    assert not any(rom.banks[0][TILE_STUB:TILE_STUB + 15]), "bank 0 in use"
    end = ownrooms.STUB_0 + len(bytes.fromhex(ASM("add hl, de\nld a, $00\nld [$2100], a\ncall $0000\nld a, $20").decode()))
    assert bytes(rom.banks[0][end:end + 4]) == bytes.fromhex(ASM("ld [$2100], a\nret").decode())
    stub = bytes.fromhex(ASM("""
        jr   after
        ldh  a, [$FF94]         ; hWorldTileset
        add  a, $50
        ld   h, a
        cp   $%02X
        ret  c
        ld   a, $%02X
        jp   $%04X
    after:
    """ % ((PICTURES >> 8) - 1, BANK, end), TILE_STUB).decode())
    rom.banks[0][TILE_STUB:TILE_STUB + len(stub)] = stub
    rom.patch(0x00, 0x062F, ASM("ldh a, [$FF94]\nadd a, $50\nld h, a"), ASM("call $%04X" % (TILE_STUB + 2)), fill_nop=True)
    rom.patch(0x00, 0x2F60, ASM("add a, $50\nld h, a"), ASM("call $%04X" % (TILE_STUB + 2)))
