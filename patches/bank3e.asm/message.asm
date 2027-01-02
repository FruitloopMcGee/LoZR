BuildItemMessage:
    ; (bc is kept: the item message handlers' callers keep their entity's index in it)
    push bc
    call BuildItemMessageGo
    pop  bc
    ret
BuildItemMessageGo:
    ldh  a, [$FFF1]
    cp   $72 ; wallets.asm: the wallet says what it holds
    jr   c, .notWallet
    cp   $76
    jp   c, WalletItemMessageFar
.notWallet:
#IF TRAPS
    cp   $68 ; the rupoors say what they took
    jp   z, RupoorMessageFar
    cp   $77
    jr   c, .notRupoor
    cp   $7F
    jp   c, RupoorMessageFar
.notRupoor:
#ENDIF
#IF WALLETS
    cp   $7F
    jp   z, WalletItemMessageFar
    cp   $1B ; the rupees say how many, in the same words
    jr   c, .notRupees
    cp   $20
    jp   c, WalletItemMessageFar
.notRupees:
#ENDIF

    call ItemNameFar ; its name
    ldh  a, [$FFF1]
    cp   $71 ; triforce piece: add the count, as "7 of 20"
    ret  nz
    ld   a, $20
    ld   [de], a
    inc  de
    ld   a, [$D9AE] ; triforce pieces (BCD), in the room status of room $1AE (an unused D5 room)
    ld   c, a
    swap a
    and  $0F
    jr   z, .ones
    add  a, $30
    ld   [de], a
    inc  de
.ones:
    ld   a, c
    and  $0F
    add  a, $30
    ld   [de], a
    inc  de
    ld   hl, TriforcePiecesNeeded
    jp   MessageCopyString

TriforcePiecesNeeded:
    db   " of 20", $FF

ShopItemPresentationDialogs:
    db $30 ; Item 1
    db $31 ; 3 hearts
    db $32 ; Shield
    db $33 ; 10 bombs
    db $2C ; Item 2
    db $2D ; 10 arrows

OverrideShopMessage:
    ld   a, [wItemPickedUpInShop]
    dec  a
    jr   z, DoShopMessage1
    cp   4
    jr   z, DoShopMessage2
    ld   e, a
    ld   d, b
    ld   hl, ShopItemPresentationDialogs
    add  hl, de
    ld   a, [hl]
    call OpenDialogInTable0
    ret

DoShopMessage1:
    call GetRoomItem
    ldh  a, [$FFF1]
    call ShopNameFar
    call MessagePad
    ld   hl, ShopMessageOnly
    call MessageCopyString
    ld   a, $01
    ldh  [$FFD7], a
    call ShopMessagePrice
    ld   hl, ShopMessageBuy
    call MessageCopyString
    ld   a, $FE
    ld   [de], a
    ld   a, $C9
    call OpenDialogInTable0
    ret

DoShopMessage2:
    ld   d, $02
    ldh  a, [hMapRoom]
    ld   e, a
    call $29ED ; Get chest item (in A)
    call ShopNameFar
    call MessagePad
    ld   hl, ShopMessageOnly
    call MessageCopyString
    ld   a, $05
    ldh  [$FFD7], a
    call ShopMessagePrice
    ld   hl, ShopMessageBuy
    call MessageCopyString
    ld   a, $FE
    ld   [de], a
    ld   a, $C9
    call OpenDialogInTable0
    ret

MessagePad:
    jr .start
.loop:
    ld   a, $20
    ld   [de], a
    inc  de
    ld   a, $ff
    ld   [de], a
.start:
    ld   a, e
    and  $0F
    jr   nz, .loop
    ret

MessageCopyString:
.loop:
    ldi  a, [hl]
    ld   [de], a
    cp   $ff
    ret  z
    inc  de
    jr   .loop

MessageAddSpace:
    ld   a, $20
    ld   [de], a
    inc  de
    ld   a, $ff
    ld   [de], a
    ret

ShopNameFar:
    ; a = an item: what the shop calls it, as ItemNameFar: a trap is what it looks like, with a mistake in its name (patches/trapnames.py)
#IF TRAP_NAMES
    push bc
    call TrapLooksFar
    ld   a, b
    and  a
    ld   a, c
    jr   z, .right
    ld   hl, $4003
    ld   a, TRAP_NAMES_BANK
    call FarBank
    pop  bc
    ret
.right:
    pop  bc
#ENDIF
    jr   ShopItemNameFar

#IF TRAP_NAMES
TrapLooksFar:
    ; a = an item -> b = 0: no trap, c = it, or 1-4: the version of the name of c, which it looks like
    ld   c, a
    ld   hl, $4000
    ld   a, TRAP_NAMES_BANK
    jp   FarBank
#ENDIF

#IF MINIGAMES
PrizeMessage:
    ; rst 8 $4E: what is on a minigame's table (patches/minigamecode.py). Keeps bc
    push bc
    call GetRoomItem
    ldh  a, [$FFF1]
    ld   c, a
    ld   b, $00
#IF MYSTERY_ITEMS
    ld   c, $FE
#ELSE
#IF TRAP_NAMES
    call TrapLooksFar
#ENDIF
#ENDIF
    ld   d, PRIZE_NAMES_BANK
    ldh  a, [hMapRoom]
    cp   $78                ; the painter's picture
    jr   nz, .prize
    ld   d, PAINTINGS_BANK
.prize:
    ld   hl, $4000
    ld   a, c
    sub  PRIZE_NAMES_HALF
    jr   c, .first
    ld   c, a
    inc  d
.first:
    ld   a, d
    call FarBank
    pop  bc
    ret
#ENDIF

ItemNameFar:
    ; a = an item: put its name into wCustomMessage, de = its end (the $FF). itemnames.asm: c = the item, b = 0: name, 1: shop name.
    ; Keeps bc
    ld   e, $00
    jr   ItemNameGo
ShopItemNameFar:
    ; a = an item: its shop name, as ItemNameFar
    ld   e, $01
ItemNameGo:
    push bc
    ld   c, a
    ld   b, e
    ld   hl, $4000
    ld   a, ITEM_NAMES_BANK
    call FarBank
    pop  bc
    ret
