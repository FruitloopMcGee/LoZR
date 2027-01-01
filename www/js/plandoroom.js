"use strict";
// The room builder of the plando maker (js/plandoworld.js, World > Your rooms, and the rooms of js/plandobuild.js): rooms that somebody draws.
// They are kept in the browser, for every plan. roomdraw.py says what a room can have, and what Link needs in it. In a plan they are text (codeOf).
// A big room has more than one of screens ({x, y}). A cell is a number: 100 for each screen before it, and its place there. The board shows one (R.at).

const R = {kit: null, asked: false, sheet: null, pictures: null, col: {}, enemy: {}, room: null, pick: null, tool: "0D", group: "floor", back: "rooms", check: null, askedOf: "", timer: null,
    history: [], stroke: null, thumbs: {}, copied: false, at: 0, grow: false};
const GEM = 0xD5, ICE_GEM = 0xD6, ICE = 0xF1, VEIL = 0x66, TRAPDOOR = 0xD8, HANDLE = "69";  // (roomdraw.py. VEIL: floor that looks like a pit, TRAPDOOR: the other way round)
const WIDE = 10, HIGH = 8, WALL = 0x03, PIT = 0x01, FLOOR = 0x0D, CHEST = 0xA0, LEVER = 0xC3, LEDGE = {0x21: [0, 1], 0x22: [0, -1], 0x23: [1, 0], 0x24: [-1, 0]};
// The big pieces. Those that turn when they are tapped again (after the last one: gone), rails by the sides they lead to, and what rails can end at
const TURNING = [[0xF6, 0xF7, 0xF8, 0xF9, 0xFA, 0xFB], [0xC5, 0x99, 0xC6, 0x90], [0x86, 0x87], [0xCE, 0x5F], [0xE6, 0xE7, 0xE8, 0xE9],
    [0x93, 0x96, 0x94, 0x95], [0x62, 0x63, 0x64, 0x65], [0x80, 0x81, 0x82, 0x83, 0x84, 0x85], [0x72, 0x73, 0x78, 0x79]];
const RAILS = {EW: 0x7D, NS: 0x7F, ES: 0x05, SW: 0x4E, NW: 0xCD, EN: 0xD3}, RAIL = RAILS.EW, SUN = 0x52, CART = 0xEA, STATION = 0x7C, BALL = 0xF3, ICE_BLOCK = 0x8A, WARPS = [0x75, 0x76, 0x77], TWIN = 0x50;
// Covered tiles (the second over a pit), arrows, switches with symbols, these symbols on the floor, cards with them that lie face down
const FIELD = 0x70, FIELD_PIT = 0x71, WAY_TILES = TURNING[5], SYMBOLS = TURNING[6], PLATES = TURNING[7], CARDS = [0x6A, 0x6B, 0x6C, 0x6D, 0x6E, 0x6F];
// Blocks that go up and down (red, blue: each up, down), the four parts of a picture, a trail of powder, a keg, the thief and its grid, a hole to the next screen
const COLORED = TURNING[8], PICTURE = [0xC7, 0xC8, 0xC9, 0xCA], TRAIL = 0x8D, KEG = 0x8B, THIEF = 0x59, HOLE = 0xDA, STAIRS = 0x97, STAIRS_SIDE = 0x7E, SONG = 0x7A;
const LEADS = {...Object.fromEntries(Object.entries(RAILS).map(([ends, tile]) => [tile, ends])), 0xE6: "ES", 0xE7: "SW", 0xE8: "NW", 0xE9: "EN"}, STOPS = [STATION, CART];
const TURNS = new Set([...TURNING[3], ...TURNING[4]]), CURVES = {0x05: 0xE6, 0x4E: 0xE7, 0xCD: 0xE8, 0xD3: 0xE9};  // what a crystal ball can turn. Fixed curves, and the same as one of these
const PIECES = new Set([BALL, ...TURNING.slice(1).flat(), ...Object.values(RAILS), SUN, CART, STATION, ICE_BLOCK, ...WARPS, TWIN, FIELD, FIELD_PIT, ...CARDS, ...PICTURE, TRAIL, KEG, THIEF, HOLE, SONG]);
const SOLID = new Set([WALL, 0x21, 0x22, 0x23, 0x24, CHEST, LEVER, SUN, CART, BALL, ICE_BLOCK, TWIN, KEG, THIEF, 0x72, 0x78, ...PICTURE, ...SYMBOLS, ...TURNING.slice(0, 4).flat()]);  // no enemy there
const TOOLS = {
    floor: [["0D", "Floor"], ["0F", "Other floor"], ["DF", "Crumbling floor"], ["01", "Pit"], ["0E", "Deep water"], ["1B", "Shallow water"], ["06", "Lava"], ["D4", "Spikes"], ["CF", "Belt down"], ["D0", "Belt up"], ["D1", "Belt right"], ["D2", "Belt left"], ["55", "Button"], ["02", "Target square"], ["F1", "Ice"], ["EB", "Step-once tile"], ["ED", "Lamp"], ["EF", "Flashing pad"], ["66", "Hidden floor"], ["D8", "Hidden pit"]],
    walls: [["03", "Wall"], ["21", "Ledge down"], ["22", "Ledge up"], ["23", "Ledge right"], ["24", "Ledge left"], ["UP", "Raised floor"], ["97", "Stairs"], ["C3", "Reset lever"], ["e69", "Pull handle"]],
    things: [["A0", "Chest"], ["20", "Pot"], ["A6", "Block"], ["A7", "Block to push"], ["A9", "Cracked block"], ["4F", "Crystal"], ["AC", "Torch"], ["AB", "Unlit torch"], ["C0", "Statue"], ["F2", "Sword switch"], ["F4", "Stone to read"], ["D5", "Gem"], ["F6", "Rolling block"], ["FC", "Symbol 1"], ["FD", "Symbol 2"], ["FE", "Symbol 3"]],
    big: [["C5", "Lamp"], ["86", "Mirror to push"], ["CE", "Turning mirror"], ["52", "Sun stone"], ["7D", "Rails"], ["E6", "Turning curve"], ["7C", "Station"], ["EA", "Cart"], ["F3", "Crystal ball"]],
    puzzles: [["8A", "Ice block"], ["75", "Warp tile"], ["50", "Mirror statue"], ["70", "Covered tile"], ["71", "Covered pit"], ["93", "Arrow"], ["62", "Symbol switch"], ["80", "Symbol"], ["6A", "Cards"],
        ["72", "Color block"], ["C7", "Picture"], ["8D", "Powder trail"], ["8B", "Powder keg"], ["59", "Key thief"], ["DA", "Hole"], ["7A", "Song tile"]]};
const GROUPS = [["floor", "Floor"], ["walls", "Walls"], ["things", "Things"], ["big", "Light, rails"], ["puzzles", "Puzzles"], ["enemies", "Enemies"]];
const TOOL_HINTS = {
    "7A": "Link brings up the ocarina there and plays the notes himself. For the rule: a song is played.",
    "UP": "Draw the squares that are higher up: the edges come by themselves. Link hops down from them. He gets up by stairs, so put some on an edge.", "97": "On an edge of raised floor, or anywhere. There, tap again to turn them. Blocks can't be pushed onto them.",
    "03": "Walls get their corners by themselves.", "21": "Link can jump down a ledge, but not back up.", "22": "Link can jump down a ledge, but not back up.", "23": "Link can jump down a ledge, but not back up.",
    "24": "Link can jump down a ledge, but not back up.", "A0": "One chest a room. Link opens it from below.", "20": "The Power Bracelet lifts pots.", "A9": "A bomb breaks it.", "4F": "Only the Pegasus Boots break it.",
    "AB": "Unlit torches make the room dark. Magic powder lights them.", "C0": "It can want an arrow in its eye (see below).", "A7": "Pushing one can open the doors or bring the chest (see below).", "0E": "Link needs the Flippers.",
    "DF": "It breaks away once Link stood on it.", "01": "Roc's Feather jumps over one square, with the Pegasus Boots over three.", "D4": "They hurt.", "C3": "Put it on a wall with floor below. Link pulls it, and the room starts over.", "55": "Your own rules say what it does (see below).", "02": "Only shows where something goes.", "F1": "Link slides on until something stops him.",
    "EB": "For the rule: step on every tile once, on none twice.", "ED": "For the rule: light every lamp. Stepping on one switches it and those beside it.", "EF": "For the rule: pads that flash in the order Link has to step on them.",
    "66": "Looks like a pit, but Link can walk there. Marked here only.", "D8": "Looks like floor, but Link falls. Marked here only.", "D5": "For the rule: all gems are taken. They can lie on ice, too.",
    "C5": "It shines straight on. Tap it again to turn it.", "86": "Link pushes it, and it sends light around the corner. Tap it again to turn it.", "CE": "A hit with the sword turns it. Tap it again to turn it here.", "52": "For the rule: light shines on all sun stones.",
    "7D": "Draw a line with your finger. Rails lie over a pit: only a cart gets across.", "E6": "A hit with the sword turns it. Tap it again to turn it here.", "7C": "Where a cart stops. It needs floor beside it.", "EA": "Link pushes against it, gets in and rides to the next station.",
    "8A": "Link pushes it, and it slides on until something stops it. The Magic Rod melts it.", "75": "Two of a color belong together: Link and blocks go in at one and come out at the other. Three pairs a screen.",
    "50": "It mirrors Link: he steps left, it steps right. It strikes when he does, and with the other button it shoots an arrow. One a room, and only in a room of one screen.",
    "72": "Each hit on a crystal ball (Light, rails) sends all of its screen up or down. Tap it again for the other color, and up or down.", "C7": "Four parts that Link pushes. For the rule: the picture is whole.",
    "8D": "Draw a line. Fire from magic powder or the Magic Rod runs along it, lights torches and sets off kegs.", "8B": "Fire sets it off. It breaks the cracked blocks beside it.",
    "59": "It keeps away from Link and is faster, but can't see him behind blocks. Shut it in with blocks: with 4 squares or less it gives up. For the rule: the thief is caught. Only in a room of one screen.", "DA": "For big rooms: Link and blocks fall to the next screen. Pick below where Link comes down.",
    "70": "Stepping on it shows how many pits are around it. Without any, those beside it open, too.", "71": "Looks like a covered tile, but Link falls. Marked here only.",
    "93": "Link can only leave it the way it points. Tap it again to turn it.", "62": "For the rule: switches in a secret order. Tap it again for another symbol.",
    "80": "Shows a symbol, for instance the order of a combination in another room. Tap it again for another one.", "6A": "Two with the same symbol each time. They turn over as Link steps on them. For the rule: all pairs are found.",
    "F3": "A hit with the sword turns the curves and mirrors that you choose below.",
    "e69": "In the upper wall, with two squares of floor below it. Link pulls it with the Power Bracelet.", "F2": "One hit with the sword.", "F4": "Link reads it from below. The rule has the text.", "F6": "It rolls as Link pushes it. Tap it again to turn it.", "FC": "A rolling block has to show this on top here.",
    "FD": "A rolling block has to show this on top here.", "FE": "A rolling block has to show this on top here."};
const TRIGGERS = [["K", "beats all enemies"], ["P", "pushes a block"], ["T", "lights two torches"], ["S", "shoots a statue's eye"]];
// Rules (roomrules.py): what they wait for, what they do, and what a rule's square turns into
const WHENS = [["B", "Blocks are pushed here"], ["U", "Link steps on buttons"], ["O", "Buttons, in their order"], ["T", "Torches burn"], ["G", "Pots, blocks or covers are gone"], ["S", "An arrow hits the eye"], ["K", "All enemies are beaten"],
    ["H", "Buttons are held down together"], ["P", "Flashing pads, in their order"], ["W", "Every tile stepped on once"], ["I", "All lamps are lit"], ["V", "Pits are filled with floor"], ["Q", "Rolling blocks show symbols"],
    ["X", "The sword hits switches"], ["N", "Link pulls handles"], ["J", "All gems are taken"], ["L", "Light shines on sun stones"], ["A", "Link reads a stone"], ["C", "Switches are hit in a secret order"], ["M", "All pairs are found"], ["F", "The picture is whole"], ["E", "The thief is caught"], ["R", "A song is played"], ["Z", "Right away"]];
const DOES = [["D", "The doors open"], ["L", "The doors shut"], ["C", "The chest appears"], ["F", "Squares change"], ["E", "Enemies appear"], ["Y", "A floor moves along squares"], ["M", "A text"], ["R", "The room starts over"]];
const BECOMES = [["0D", "floor"], ["0F", "other floor"], ["DF", "crumbling floor"], ["AE", "a pit"], ["A6", "a block"], ["A7", "a block to push"], ["20", "a pot"], ["F1", "ice"], ["0E", "deep water"], ["1B", "shallow water"], ["06", "lava"], ["D4", "spikes"], ["CF", "a belt down"], ["D0", "a belt up"], ["D1", "a belt right"], ["D2", "a belt left"], ["7D", "rails across"], ["7F", "rails up and down"], ["05", "rails right and down"], ["4E", "rails left and down"], ["CD", "rails left and up"], ["D3", "rails right and up"]];
const PAINTS = {B: [0x02], U: [0x55], O: [0x55], T: [0xAB], G: [0x20, 0xA9, 0x4F, FIELD], S: [0xC0], H: [0x55], P: [0xEF], W: [0xEB], I: [0xED], V: [0x01, 0x06], Q: [0xFC, 0xFD, 0xFE], X: [0xF2], A: [0xF4], J: [0xD5, 0xD6], L: [SUN], C: SYMBOLS, F: [0x02], R: [SONG]};
const LISTED = "FEY", PLAIN = "KZME";  // (what a rule does with squares, what needs none)
const DOORS = {N: [["43", 0, 0], ["44", 1, 0]], S: [["8C", 0, 0], ["08", 1, 0]], W: [["09", 0, 0], ["0A", 0, 1]], E: [["0B", 0, 0], ["0C", 0, 1]]};
const SHUTTERS = {N: [["35", 0, 0], ["36", 1, 0]], S: [["37", 0, 0], ["38", 1, 0]], W: [["39", 0, 0], ["3A", 0, 1]], E: [["3B", 0, 0], ["3C", 0, 1]]};
const USUAL = {N: 4, S: 4, W: 3, E: 3};  // where most of the game's rooms have their exits
const hex = (n) => n.toString(16).toUpperCase().padStart(2, "0"), title = (name) => name.toLowerCase().replace(/(^|[ -])[a-z]/g, (c) => c.toUpperCase());

// ---- The rooms that are kept: [{id, raw: its squares, code, placed: the code that a plan got last}]
function library() { try { return JSON.parse(localStorage.getItem("lozrRooms")) || []; } catch (e) { return []; } }
function keep(list) { try { localStorage.setItem("lozrRooms", JSON.stringify(list)); } catch (e) { W.refused = "There is no space left to keep more rooms."; } }
function keepRoom() {
    const list = library(), r = R.room, n = list.findIndex((x) => x.id === r.id), entry = Object.assign({}, list[n], {id: r.id, raw: rawOf(r), code: codeOf(r)});
    if (n < 0) list.unshift(entry); else list[n] = entry;
    keep(list);
}

const placedOf = (id) => (library().find((x) => x.id === id) || {}).placed;
function setPlaced(id, code) { const list = library(); list.find((x) => x.id === id).placed = code; keep(list); }

// ---- Screens
const on = (cell) => Math.floor(cell / 100), xOf = (cell) => cell % 100 % WIDE, yOf = (cell) => Math.floor(cell % 100 / WIDE);
const screenAt = (r, x, y) => r.screens.findIndex((s) => s.x === x && s.y === y);
const beyond = (r, n, side) => screenAt(r, r.screens[n].x + SIDES[side][0], r.screens[n].y + SIDES[side][1]);  // (-1: none)
const cellsOn = (n) => Array.from({length: WIDE * HIGH}, (_, k) => n * 100 + k);
const allCells = (r) => r.screens.flatMap((_, n) => cellsOn(n));
const rawOf = (r) => allCells(r).map((cell) => hex(r.cells[cell])).join("") + ((r.up || []).length ? "^" + r.up.join(".") : "");
// The sides of this cell where the room ends
const edgesOf = (r, cell) => { const x = xOf(cell), y = yOf(cell); return [["N", y === 0], ["S", y === HIGH - 1], ["W", x === 0], ["E", x === WIDE - 1]].filter(([side, there]) => there && beyond(r, on(cell), side) < 0).map(([side]) => side); };
const isEdge = (r, cell) => edgesOf(r, cell).length > 0;
const exitKey = (n, side) => (n || "") + side, exitOf = (key) => [parseInt(key, 10) || 0, key.slice(-1)];
// (x, y) of the whole room -> what is there, undefined: nothing
function looker(r) {
    const where = new Map(r.screens.map((s, n) => [s.x + "," + s.y, n]));
    return (x, y) => { const n = where.get(Math.floor(x / WIDE) + "," + Math.floor(y / HIGH)); return n === undefined ? undefined : r.cells[n * 100 + (x % WIDE + WIDE) % WIDE + (y % HIGH + HIGH) % HIGH * WIDE]; };
}

// ---- Raised floor. r.up: the squares that are higher up. -> Map {a square around them: what is there}: an edge that Link hops off, a corner, or the stairs on it
const CORNERS = [[1, 1, 0x2C], [-1, 1, 0x2B], [1, -1, 0x2A], [-1, -1, 0x29]], INNER = {nw: 0x25, ne: 0x26, sw: 0x27, se: 0x28};
function rimOf(r) {
    const rim = new Map();
    if (!r.up || !r.up.length) return rim;
    const where = new Map(r.screens.map((s, n) => [s.x + "," + s.y, n])), up = new Set(r.up), cellAt = (x, y) => {
        const n = where.get(Math.floor(x / WIDE) + "," + Math.floor(y / HIGH));
        return n === undefined ? -1 : n * 100 + (x % WIDE + WIDE) % WIDE + (y % HIGH + HIGH) % HIGH * WIDE;
    };
    for (let again = true; again;) {
        again = false;
        rim.clear();
        for (const cell of [...up]) {
            const x = r.screens[on(cell)].x * WIDE + xOf(cell), y = r.screens[on(cell)].y * HIGH + yOf(cell);
            for (let dy = -1; dy < 2; dy++) for (let dx = -1; dx < 2; dx++) {
                const there = cellAt(x + dx, y + dy), isUp = (ax, ay) => up.has(cellAt(x + dx + ax, y + dy + ay));
                if (there < 0 || up.has(there) || rim.has(there) || isEdge(r, there) || [WALL, LEVER].includes(r.cells[there])) continue;
                const key = (isUp(0, -1) ? "n" : "") + (isUp(0, 1) ? "s" : "") + (isUp(-1, 0) ? "w" : "") + (isUp(1, 0) ? "e" : ""), beside = CORNERS.filter(([ax, ay]) => isUp(ax, ay));
                const far = {n: isUp(-1, 1) || isUp(1, 1), s: isUp(-1, -1) || isUp(1, -1), w: isUp(1, -1) || isUp(1, 1), e: isUp(-1, -1) || isUp(-1, 1)}[key];
                const look = key ? key.length === 1 && !far ? {s: 0x22, n: 0x21, e: 0x24, w: 0x23}[key] : INNER[key] : beside.length === 1 ? beside[0][2] : 0;
                if (!look) { up.add(there); again = true; }  // (too narrow for an edge: it is up, too)
                else rim.set(there, LEDGE[look] && [STAIRS, STAIRS_SIDE].includes(r.cells[there]) ? "ns".includes(key) ? STAIRS : STAIRS_SIDE : look);
            }
        }
    }
    rim.up = [...up];
    return rim;
}
// As something changed: what is narrow goes up, and nothing but stairs is on an edge
function fixRaised(r) {
    r.up = (r.up || []).filter((cell) => on(cell) < r.screens.length && !isEdge(r, cell) && ![WALL, LEVER].includes(r.cells[cell]));
    const rim = rimOf(r);
    if (rim.up) r.up = rim.up.sort((a, b) => a - b);
    for (const [cell, look] of rim) { r.cells[cell] = [STAIRS, STAIRS_SIDE].includes(look) ? look : FLOOR; r.enemies = r.enemies.filter((e) => e[1] !== cell); }
}
// A room that came as text: which squares are up? Only if the same text comes out again
function findRaised(r, tiles) {
    const rims = (t) => t >= 0x21 && t <= 0x2C || t === WALL || t === LEVER || t === STAIRS || t === STAIRS_SIDE, up = new Set();
    const near = (cell) => [[0, -1], [0, 1], [-1, 0], [1, 0]].map(([dx, dy]) => xOf(cell) + dx < 0 || xOf(cell) + dx >= WIDE || yOf(cell) + dy < 0 || yOf(cell) + dy >= HIGH ? -1 : cell + dx + dy * WIDE);
    for (const cell of allCells(r)) if (LEDGE[tiles[cell]] && !isEdge(r, cell)) { const [dx, dy] = LEDGE[tiles[cell]], from = cell - dx - dy * WIDE; if (!rims(tiles[from])) up.add(from); }
    for (const cell of up) for (const there of near(cell)) if (there >= 0 && !rims(tiles[there])) up.add(there);
    if (!up.size || up.size > 200) return;
    const now = Object.assign({}, r, {up: [...up], cells: r.cells.slice()});
    for (const cell of allCells(r)) if (tiles[cell] >= 0x25 && tiles[cell] <= 0x2C && !isEdge(r, cell)) now.cells[cell] = FLOOR;  // (its corners)
    const rim = rimOf(now);
    for (const cell of rim.keys()) if (![STAIRS, STAIRS_SIDE].includes(now.cells[cell])) now.cells[cell] = FLOOR;
    for (const cell of allCells(r)) if (tiles[cell] >= 0x25 && tiles[cell] <= 0x2C && !rim.has(cell)) now.cells[cell] = WALL;
    const again = tilesOf(now);
    if (rim.up.length === up.size && allCells(r).every((cell) => again[cell] === tiles[cell])) { r.up = now.up; r.cells = now.cells; }
}

// ---- A room as text (roomdraw.py), and back. r.cells: what was painted. The text has the walls' corners and the pits' edges as well (tilesOf)
function tilesOf(r) {
    const rim = rimOf(r), up = new Set(rim.up), seen = Object.assign({}, r, {cells: rim.size ? r.cells.map((tile, cell) => LEDGE[rim.get(cell)] || rim.get(cell) >= 0x25 && rim.get(cell) < 0x2D ? 0x21 : tile) : r.cells});
    const at = looker(seen), floor = (x, y) => at(x, y) !== undefined && at(x, y) !== WALL && at(x, y) !== LEVER && !LEDGE[at(x, y)];
    const pit = (x, y) => at(x, y) === PIT || at(x, y) === VEIL, found = [];
    for (const cell of allCells(r)) found[cell] = ((tile) => {
        const x = r.screens[on(cell)].x * WIDE + xOf(cell), y = r.screens[on(cell)].y * HIGH + yOf(cell);
        if (tile === PIT) {
            const up = pit(x, y - 1), down = pit(x, y + 1);
            return up && down ? 0x01 : down ? 0xAF : up ? 0xB0 : 0xAE;
        }
        if (rim.has(cell)) return rim.get(cell);
        if (up.has(cell) && tile === FLOOR) return 0x0F;  // (the game's raised floors have the other one, too)
        if (tile !== WALL) return tile;
        const [n_, s, w, e] = [floor(x, y - 1), floor(x, y + 1), floor(x - 1, y), floor(x + 1, y)], key = (n_ ? "n" : "") + (s ? "s" : "") + (w ? "w" : "") + (e ? "e" : "");
        if (key) return {s: 0x21, n: 0x22, e: 0x23, w: 0x24, se: 0x29, sw: 0x2A, ne: 0x2B, nw: 0x2C}[key] || (isEdge(r, cell) ? WALL : 0xA6);  // (too thin for a wall: a block)
        return floor(x + 1, y + 1) ? 0x25 : floor(x - 1, y + 1) ? 0x26 : floor(x + 1, y - 1) ? 0x27 : floor(x - 1, y - 1) ? 0x28 : WALL;
    })(r.cells[cell]);
    return found;
}
const squares = (cells) => cells.map((cell) => String(cell).padStart(2, "0")).join(".");
function rulesText(rules) {
    let texts = 0;
    return rules.map((rule) => rule.when + (PLAIN.includes(rule.when) ? "" : squares(rule.cells)) + (rule.when === "R" && rule.notes ? "*" + rule.notes + (rule.sings ? "?" : "") : "") + (rule.trap ? "!" : "") + (rule.after ? "@" + rule.after + (rule.seconds ? "~" + rule.seconds : "") : "") + ">" +
        (rule.does.filter((d) => d.kind === "M" ? cleanText(d.text) : !d.cells || d.cells.length).map((d) => d.kind === "M" ? "M" + ++texts : d.kind === "Y" ? "Y" + squares(d.cells) : d.cells ? `${d.kind}${d.number}.${squares(d.cells)}` : d.kind).join("+") || "N")).join();
}
// Each crystal ball, with what it turns
const ballsOf = (r) => allCells(r).filter((cell) => r.cells[cell] === BALL).map((ball) => ({ball: ball, cells: ((r.balls.find((b) => b.ball === ball) || {}).cells || []).filter((cell) => TURNS.has(r.cells[cell]) && on(cell) === on(ball))}));
// Each hole, with where on the next screen Link comes down (none: right below)
const holesOf = (r) => allCells(r).filter((cell) => r.cells[cell] === HOLE && r.screens[on(cell) + 1]).map((hole) => ({ball: hole, cells: ((r.balls.find((b) => b.ball === hole) || {}).cells || []).filter((cell) => on(cell) === on(hole) + 1 && !isEdge(r, cell) && r.cells[cell] !== WALL).slice(0, 1)}));
const isHole = (b) => R.room.cells[b.ball] === HOLE;
const cleanText = (text) => (text || "").replace(/[\u2018\u2019]/g, "'").replace(/[^A-Za-z0-9 .,!?'-]/g, "").replace(/ +/g, " ").trim().slice(0, 80);
const textsOf = (rules) => rules.flatMap((rule) => rule.does.filter((d) => d.kind === "M").map((d) => cleanText(d.text)).filter((text) => text));
function rulesFrom(text, texts) {
    return (text ? text.split(",") : []).map((part) => {
        const [, when, cells, notes, sings, trap, after, seconds, does] = part.match(/^([A-Z])([0-9.]*)(?:\*([UDLRB]+)(\??))?(!?)(?:@(\d)(?:~(\d+))?)?>(.*)$/);
        return {when: when, notes: notes || "", sings: !!sings, cells: cells ? cells.split(".").map(Number) : [], trap: !!trap, after: after ? +after : 0, seconds: seconds ? +seconds : 0, does: does.split("+").filter((d) => d !== "N").map((d) => {
            if (d[0] === "M") return {kind: "M", text: texts[d[1] - 1] || ""};
            if (d[0] === "Y") return {kind: "Y", cells: d.slice(1).split(".").map(Number)};
            const [head, ...list] = d.split(".");
            return head.length > 1 ? {kind: head[0], number: head.slice(1), cells: list.map(Number)} : {kind: head};
        })};
    });
}
function codeOf(r) {
    const event = r.trigger === "R" ? "R" : r.trigger && (r.shuts || r.appears && r.cells.includes(CHEST)) ? r.trigger + (r.shuts ? "D" : "") + (r.appears && r.cells.includes(CHEST) ? "C" : "") : "-";
    const tiles = tilesOf(r), exits = r.screens.flatMap((_, n) => [..."NESW"].map((s) => exitKey(n, s))).filter((key) => r.exits[key]), own = event === "R" && r.rules.length;
    const left = Math.min(...r.screens.map((s) => s.x)), top = Math.min(...r.screens.map((s) => s.y));
    return [r.look, event, exits.map((key) => key + r.exits[key].at + (r.exits[key].only ? "!" : "")).join(), allCells(r).map((cell) => hex(tiles[cell])).join(""),
        r.enemies.map(([id, cell]) => `${id}.${cell}`).join(), r.name.trim() || "ROOM", own ? rulesText(r.rules) : "", own ? textsOf(r.rules).join("|") : "",
        r.screens.length > 1 ? r.screens.map((s) => `${s.x - left}${s.y - top}`).join(".") + (r.camera ? "C" : "") : "",
        [...ballsOf(r), ...holesOf(r)].filter((b) => b.cells.length).map((b) => `${squares([b.ball])}:${squares(b.cells)}`).join()].join("/").replace(/\/{1,4}$/, "");
}
function roomFrom(code, raw) {
    const p = code.trim().split("/").map((part, n) => n !== 7 ? part.toUpperCase() : part);
    if (p.length < 6 || p.length > 10 || p[9] && !/^\d+:[\d.]+(,\d+:[\d.]+)*$/.test(p[9]) || !/^[1-8]$/.test(p[0]) || p[8] && !/^[0-7]{2}(\.[0-7]{2})+C?$/.test(p[8])) return null;
    const screens = p[8] ? p[8].replace("C", "").split(".").map((s) => ({x: +s[0], y: +s[1]})) : [{x: 0, y: 0}];
    if (!new RegExp(`^[0-9A-F]{${screens.length * 160}}$`).test(p[3])) return null;
    const read = (text) => { const list = []; text.match(/../g).forEach((x, n) => { list[Math.floor(n / 80) * 100 + n % 80] = parseInt(x, 16); }); return list; }, tiles = read(p[3]);
    const cells = tiles.map((t) => t >= 0x25 && t <= 0x2C ? WALL : [0xAE, 0xAF, 0xB0].includes(t) ? PIT : t), whole = {screens: screens, cells: cells}, look = looker({screens: screens, cells: cells.slice()});
    for (const cell of allCells(whole)) {  // (a ledge, or a wall's edge?)
        const way = LEDGE[cells[cell]], s = screens[on(cell)], behind = way && look(s.x * WIDE + xOf(cell) - way[0], s.y * HIGH + yOf(cell) - way[1]);
        if (way && (isEdge(whole, cell) || behind === WALL || LEDGE[behind])) cells[cell] = WALL;
    }
    const exits = {};
    let rules;
    try { rules = rulesFrom(p[6] || "", (p[7] || "").split("|")); } catch (e) { return null; }
    for (const e of p[2] ? p[2].split(",") : []) exits[e.replace(/\d!?$/, "")] = {at: +e.replace("!", "").slice(-1), only: e.endsWith("!")};
    const room = {id: Date.now().toString(36) + Math.floor(Math.random() * 1e6).toString(36), look: +p[0], trigger: p[1] === "-" ? null : p[1][0], shuts: p[1].slice(1).includes("D"), appears: p[1].slice(1).includes("C"), exits: exits,
        screens: screens, camera: !!p[8] && p[8].endsWith("C"), cells: raw ? read(raw.split("^")[0]) : cells, enemies: p[4] ? p[4].split(",").map((e) => [e.slice(0, 2), +e.slice(3)]) : [], name: p[5], rules: rules,
        balls: p[9] ? p[9].split(",").map((entry) => { const [ball, list] = entry.split(":"); return {ball: +ball, cells: list.split(".").map(Number)}; }) : []};
    if (raw && raw.includes("^")) room.up = raw.split("^")[1].split(".").map(Number); else if (!raw) findRaised(room, tiles);
    return room;
}
const blankRoom = () => roomFrom(`3/-/N4,S4/${Array.from({length: 80}, (_, n) => n < 10 || n >= 70 || n % 10 === 0 || n % 10 === 9 ? "03" : "0D").join("")}//`);

// ---- Pictures
function askRoomKit() { if (!R.asked) { R.asked = true; builderAsk("plandoRoomKit", {}); } }
async function roomKitCame(d) {
    if (!d.result) { W.refused = "The room builder could not start: " + d.message; return draw(); }
    const load = (data) => new Promise((done) => { const image = new Image(); image.onload = () => done(image); image.src = "data:image/png;base64," + data; });
    [R.sheet, R.pictures] = await Promise.all([load(d.result.sheet), load(d.result.pictures)]);
    R.kit = d.result;
    R.kit.tiles.forEach((tile, n) => { R.col[tile] = n; });
    R.kit.enemies.forEach((e, n) => { R.enemy[e.id] = Object.assign(e, {n: n}); });
    const root = document.documentElement.style;
    root.setProperty("--tiles", `url(${R.sheet.src})`); root.setProperty("--tilesize", `${R.kit.tiles.length * 100}% 800%`);
    root.setProperty("--foes", `url(${R.pictures.src})`); root.setProperty("--foesize", `${R.kit.enemies.length * 80}px 80px`);
    draw();
}
// Where light goes on this screen: {cell: 1: across, 2: up and down}, and the sun stones it gets to (as patches/roompieces.py)
function lightOn(r, n) {
    const found = {}, lit = new Set(), steps = [[1, 0], [0, 1], [-1, 0], [0, -1]];
    for (const cell of cellsOn(n)) {
        let way = TURNING[1].indexOf(r.cells[cell]), x = xOf(cell), y = yOf(cell);
        while (way >= 0) {
            x += steps[way][0]; y += steps[way][1];
            const there = n * 100 + x + y * WIDE, tile = r.cells[there];
            if (x < 0 || y < 0 || x >= WIDE || y >= HIGH || isEdge(r, there)) break;
            if (tile === 0x86 || tile === 0xCE) way = 3 - way;
            else if (tile === 0x87 || tile === 0x5F) way = [1, 0, 3, 2][way];
            else if (tile === SUN) { lit.add(there); break; }
            else if (R.kit.clear.includes(tile)) found[there] |= way % 2 ? 2 : 1;
            else break;
        }
    }
    return [found, lit];
}
// One screen, from this place on
function paintScreen(g, r, n, left, top) {
    const put = (tile, x, y) => g.drawImage(R.sheet, R.col[tile] * 16, (r.look - 1) * 16, 16, 16, left + x * 16, top + y * 16, 16, 16), tiles = tilesOf(r);
    g.imageSmoothingEnabled = false;
    const [light, lit] = lightOn(r, n);
    const dark = r.cells.some((tile) => tile === VEIL || PIECES.has(tile));  // (then no pit shows where it begins)
    for (const cell of cellsOn(n)) {
        const tile = hex(lit.has(cell) ? 0x58 : dark && [0xAE, 0xAF, 0xB0].includes(tiles[cell]) ? PIT : tiles[cell]), x = left + xOf(cell) * 16, y = top + yOf(cell) * 16;
        if (tile in R.col) put(tile, xOf(cell), yOf(cell));
        for (const [bit, color, wide] of [[1, "#ffe08a", 4], [2, "#ffe08a", 4], [1, "#fffbd0", 2], [2, "#fffbd0", 2]]) if (light[cell] & bit) {
            g.fillStyle = color;
            g.fillRect(bit === 1 ? x : x + 8 - wide / 2, bit === 1 ? y + 8 - wide / 2 : y, bit === 1 ? 16 : wide, bit === 1 ? wide : 16);
        }
    }
    for (const [key, exit] of Object.entries(r.exits)) {
        const [there, side] = exitOf(key);
        if (there === n) for (const [tile, dx, dy] of (exit.only ? SHUTTERS : DOORS)[side]) put(tile, ("NS".includes(side) ? exit.at : side === "E" ? 9 : 0) + dx, ("EW".includes(side) ? exit.at : side === "S" ? 7 : 0) + dy);
    }
    const box = R.kit.box;
    for (const [id, cell] of r.enemies) if (R.enemy[id] && on(cell) === n) g.drawImage(R.pictures, R.enemy[id].n * box, 0, box, box, left + xOf(cell) * 16 - 12, top + yOf(cell) * 16 - 12, box, box);
}
const sizeOf = (r) => { const xs = r.screens.map((s) => s.x), ys = r.screens.map((s) => s.y), left = Math.min(...xs), top = Math.min(...ys); return {left: left, top: top, wide: Math.max(...xs) - left + 1, high: Math.max(...ys) - top + 1}; };
function paintRoom(canvas, r) {
    const g = canvas.getContext("2d"), size = sizeOf(r);
    canvas.width = size.wide * 160; canvas.height = size.high * 128;
    g.imageSmoothingEnabled = false;
    r.screens.forEach((s, n) => paintScreen(g, r, n, (s.x - size.left) * 160, (s.y - size.top) * 128));
}
function thumb(code) {
    if (!R.thumbs[code]) {
        const canvas = document.createElement("canvas"), r = roomFrom(code);
        paintRoom(canvas, r);
        R.thumbs[code] = canvas.toDataURL();
    }
    return R.thumbs[code];
}
function drawBoard() {  // (after each draw: js/plando.js)
    const canvas = $("#board");
    if (!canvas || !R.kit) return;
    const g = canvas.getContext("2d"), bad = R.check && R.check.cells || [], frame = (cell, color, text) => {
        if (on(cell) !== R.at) return;
        const x = xOf(cell) * 16, y = yOf(cell) * 16;
        g.strokeStyle = color; g.lineWidth = 2;
        g.strokeRect(x + 1, y + 1, 14, 14);
        if (text) { g.fillStyle = color; g.fillRect(x, y, 7, 9); g.fillStyle = "#000"; g.font = "bold 9px sans-serif"; g.fillText(text, x + 1, y + 8); }
    };
    g.imageSmoothingEnabled = false;
    paintScreen(g, R.room, R.at, 0, 0);
    const small = $("#whole");
    if (small) paintRoom(small, R.room);
    R.room.cells.forEach((tile, cell) => {  // (only here: what the game does not show)
        if (on(cell) === R.at && CARDS.includes(tile)) {  // (what is on the other side)
            g.globalAlpha = .6;
            g.drawImage(R.sheet, R.col["8" + CARDS.indexOf(tile)] * 16, (R.room.look - 1) * 16, 16, 16, xOf(cell) * 16, yOf(cell) * 16, 16, 16);
            g.globalAlpha = 1;
        }
        if (on(cell) !== R.at || ![VEIL, TRAPDOOR, FIELD_PIT].includes(tile)) return;
        g.strokeStyle = tile === VEIL ? "#81c784" : "#ff7043"; g.lineWidth = 1; g.setLineDash([2, 2]);
        g.strokeRect(xOf(cell) * 16 + 2.5, yOf(cell) * 16 + 2.5, 11, 11);
        g.setLineDash([]);
    });
    for (const some of [R.room.balls.filter((b) => !isHole(b)), R.room.balls.filter(isHole)]) if (some.length > 1) some.forEach((b, n) => {  // (which is which)
        if (on(b.ball) !== R.at) return;
        g.font = "bold 8px sans-serif"; g.lineWidth = 2; g.strokeStyle = "#000"; g.fillStyle = "#fff";
        g.strokeText(n + 1, xOf(b.ball) * 16 + 6, yOf(b.ball) * 16 + 11); g.fillText(n + 1, xOf(b.ball) * 16 + 6, yOf(b.ball) * 16 + 11);
    });
    const picked = R.pick && partOf(R.pick);
    if (R.pick && R.pick[0] === "ball" && picked) frame(R.pick[1], "#ffb74d");
    if (picked) { picked.cells.forEach((cell, n) => frame(cell, "#4fc3f7", picked.kind === "Y" || R.pick[1] === "when" && "OPC".includes(R.room.rules[R.pick[0]].when) ? String(n + 1) : "")); return; }
    for (const cell of bad) frame(cell, "#ff7043");
}

// ---- The pages
const ownCard = (attribute, code) => { const r = roomFrom(code), size = sizeOf(r); return `<button ${attribute} class="kitroom" style="aspect-ratio:${size.wide * 10}/${size.high * 8}" aria-label="${esc(title(r.name))}"><i class="kitpic" style="inset:0;${thumbStyle(code)}"></i><small>${esc(title(r.name))}</small></button>`; };
// (part: one screen of it)
function thumbStyle(code, part) {
    if (part === undefined) return `background-image:url(${thumb(code)});background-size:100% 100%;`;
    const r = roomFrom(code), size = sizeOf(r), s = r.screens[part], at = (n, of) => of > 1 ? n / (of - 1) * 100 : 0;
    return `background-image:url(${thumb(code)});background-size:${size.wide * 100}% ${size.high * 100}%;background-position:${at(s.x - size.left, size.wide)}% ${at(s.y - size.top, size.high)}%;`;
}
const waitKit = () => { askRoomKit(); return `<div class="wait"><p>Getting the pieces</p><progress></progress></div>`; };

function toolButton(id, name, kind) {
    if (id[0] === "e") { kind = "e"; id = id.slice(1); }
    const on = R.tool === kind + id, sprite = kind ? `<i class="foe" style="background-position:${-R.enemy[id].n * 80 - 12}px -18px"></i>` :
        `<i class="tl" style="background-position:${R.col[id === "03" ? "21" : id === "01" ? "AE" : id === "UP" ? "0F" : id] / (R.kit.tiles.length - 1) * 100}% ${(R.room.look - 1) / 7 * 100}%"></i>`;
    return `<button data-tool="${kind}${id}" class="${on ? "on" : ""}${kind && !canJoin(id) ? " none" : ""}">${sprite}${esc(name)}</button>`;
}
// Is there space for this enemy's pictures beside those of the others?
function canJoin(id) {
    const slots = {};
    const there = [...R.room.enemies, ...R.room.rules.flatMap((rule) => rule.does.filter((d) => d.kind === "E").flatMap((d) => d.cells.map((cell) => [d.number, cell])))];
    for (const other of new Set([...there.filter((e) => R.room.camera || on(e[1]) === R.at).map((e) => e[0]), id])) for (const [slot, sheets] of Object.entries(R.enemy[other].sheets)) slots[slot] = slots[slot] ? slots[slot].filter((s) => sheets.includes(s)) : sheets;
    return Object.values(slots).every((s) => s.length);
}
function drawPage() {
    if (!R.kit) return `<div class="wait">${waitKit()}</div>`;
    const r = R.room, chest = r.cells.includes(CHEST), needs = r.shuts || chest && r.appears, chip = (attribute, on, text) => `<button ${attribute} class="${on ? "on" : ""}">${text}</button>`;
    let html = `<button class="back" data-room8="done">&lsaquo; ${R.back === "kit" ? "Rooms" : "Your rooms"}</button><div class="roomname"><input id="roomname" maxlength="24" placeholder="Name of the room" value="${esc(title(r.name))}" autocomplete="off"></div>
        <div class="boardbox">${r.screens.length > 1 && !R.grow ? wholeMap() : ""}<canvas id="board" width="160" height="128" aria-label="The room"></canvas>${R.pick ? `<div class="picking"><span>${esc(pickText())}</span><button class="go" data-pickdone="1">Done</button></div>` : ""}</div>` + verdict() + sizeCard();
    html += `<div class="chips"><span>Looks like</span>${[1, 2, 3, 4, 5, 6, 7, 8].map((n) => chip(`data-look="${n}"`, r.look === n, "D" + n)).join("")}</div>`;
    html += `<div class="switch tools">${GROUPS.map(([id, name]) => chip(`data-group="${id}"`, R.group === id, name)).join("")}</div>`;
    const usable = (id) => { const looks = R.kit.looks[R.kit.groups[id]]; return !looks || looks.includes(r.look); };
    html += `<div class="grid toolgrid">` + (R.group === "enemies" ? R.kit.enemies.filter((e) => e.id !== HANDLE).map((e) => toolButton(e.id, e.name, "e")).join("") : TOOLS[R.group].filter(([id]) => usable(id)).map(([id, name]) => toolButton(id, name, "")).join("")) + "</div>";
    html += `<p class="hint">${R.group === "enemies" ? "Tap a square to put one there, or to take it off. Dim ones can't be with those in the room. Anti-Fairies, Sparks, Spike Traps and Beamos don't have to be beaten. The Floor filler is for your own rules." :
        (TOOL_HINTS[R.tool] ? TOOL_HINTS[R.tool] + " " : "") + "Tap the outer wall for an exit: open, only a way in, none."}</p>`;
    const balls = r.balls.filter((b) => !isHole(b)), holes = r.balls.filter(isHole);
    if (holes.length) html += `<div class="rule8">${holes.map(holeCard).join("")}<p class="hint8">Tap it to pick another square. Blocks always fall straight down.</p></div>`;
    if (balls.length) html += `<div class="rule8">${balls.map(ballCard).join("")}<p class="hint8">Each hit turns them all once. Let two balls share a curve, and it gets tricky.</p></div>`;
    html += `<p class="here">What happens here</p><div class="switch"><button data-own8="0" class="${r.trigger === "R" ? "" : "on"}">Simple</button><button data-own8="1" class="${r.trigger === "R" ? "on" : ""}">My own rules</button></div>`;
    if (r.trigger === "R") html += r.rules.map(ruleCard).join("") + (r.rules.length < R.kit.rules ? `<div class="mix"><button data-rule8="new">Add a rule</button></div>` : "") +
        `<p class="hint">Blocks can be pushed as often as you like here. If Link leaves before all rules are done, the room starts over. Add a Reset lever (Walls) so he can do that inside, too.</p>`;
    else html += `<div class="switch"><button data-shuts="0" class="${r.shuts ? "" : "on"}">Doors stay open</button><button data-shuts="1" class="${r.shuts ? "on" : ""}">Doors shut</button></div>`;
    if (chest && r.trigger !== "R") html += `<div class="switch"><button data-appears="0" class="${r.appears ? "" : "on"}">Chest is there</button><button data-appears="1" class="${r.appears ? "on" : ""}">Chest appears</button></div>`;
    if (needs && r.trigger !== "R") html += `<p class="hint">${r.shuts && chest && r.appears ? "The doors open and the chest appears" : r.shuts ? "The doors open" : "The chest appears"} once Link&hellip;</p><div class="kinds two">` +
        TRIGGERS.map(([id, text]) => `<button data-trigger="${id}" class="${r.trigger === id ? "on" : ""}">${text}</button>`).join("") + "</div>";
    html += `<div class="mix"><button data-room8="share">Share as text</button><button data-room8="twin">Copy</button><button data-room8="delete">Delete</button></div>`;
    if (inPlan()) html += `<div class="note todo">This room is in your plan as it was before.<div class="mix flushmix"><button data-room8="update">Use the new one there</button></div></div>`;
    return html;
}
// The whole room, small: tap a screen to go there. While it grows, a + where another one can be
function wholeMap() {
    const r = R.room, size = sizeOf(r), rim = R.grow ? 1 : 0, wide = size.wide + 2 * rim, high = size.high + 2 * rim, bad = new Set((R.check && R.check.cells || []).map(on));
    const place = (x, y) => `left:${(x - size.left + rim) / wide * 100}%;top:${(y - size.top + rim) / high * 100}%;width:${100 / wide}%;height:${100 / high}%`;
    let html = `<div class="whole${rim ? " grows" : ""}" style="aspect-ratio:${wide * 10}/${high * 8};--share:${Math.min(1, wide * 10 / (high * 8) * (rim ? .7 : .24))}"><canvas id="whole" style="left:${rim / wide * 100}%;top:${rim / high * 100}%;width:${size.wide / wide * 100}%;height:${size.high / high * 100}%"></canvas>`;
    r.screens.forEach((s, n) => { html += `<button data-screen8="${n}" class="${n === R.at ? "on" : ""}${bad.has(n) ? " bad" : ""}" style="${place(s.x, s.y)}" aria-label="Screen ${n + 1}"></button>`; });
    if (rim) for (const [x, y] of freePlaces(r)) html += `<button data-more9="${x},${y}" class="plus" style="${place(x, y)}" aria-label="Another screen here">+</button>`;
    return html + "</div>";
}
// Where another screen can be: beside one, and the whole still fits on a dungeon's map
function freePlaces(r) {
    const found = new Map(), size = sizeOf(r);
    if (r.screens.length < R.kit.screens) for (const s of r.screens) for (const [dx, dy] of Object.values(SIDES)) {
        const x = s.x + dx, y = s.y + dy;
        if (screenAt(r, x, y) < 0 && Math.max(x, size.left + size.wide - 1) - Math.min(x, size.left) < 8 && Math.max(y, size.top + size.high - 1) - Math.min(y, size.top) < 8) found.set(x + "," + y, [x, y]);
    }
    return [...found.values()];
}
function sizeCard() {
    const r = R.room, big = r.screens.length > 1;
    if (!R.grow) return big ? `<div class="mix"><button data-grow8="1">Change its size</button></div>` + cameraCheck() : `<div class="mix"><button data-grow8="1">Make it a big room</button></div>`;
    return `<div class="rule8"><div class="rulehead"><b>${big ? r.screens.length + " screens, locked together" : "Lock more screens to it"}</b><button data-grow8="0">Done</button></div>${wholeMap()}
        <p class="hint8">Tap a + to add a screen. They always stay together, and the rules go for all of them.</p>${big ? `<div class="line8"><button data-less9="1"${canLose(r, R.at) ? "" : " disabled"}>Take screen ${R.at + 1} away</button></div>` : ""}</div>` + (big ? cameraCheck() : "");
}
const cameraCheck = () => !R.kit.camera ? "" : `<div class="rule8"><label class="check8"><input type="checkbox" data-camera8="1"${R.room.camera ? " checked" : ""}> Free camera: the view follows Link through all of it</label></div>`;
// Do the others still touch without it?
function canLose(r, gone) {
    const left = r.screens.map((_, n) => n).filter((n) => n !== gone), seen = new Set(left.slice(0, 1)), todo = [...seen];
    while (todo.length) { const n = todo.pop(); for (const side of "NESW") { const m = beyond(r, n, side); if (m >= 0 && m !== gone && !seen.has(m)) { seen.add(m); todo.push(m); } } }
    return left.length > 0 && seen.size === left.length;
}
function addScreen(x, y) {
    const r = R.room, n = r.screens.length;
    r.screens.push({x: x, y: y});
    for (const cell of cellsOn(n)) r.cells[cell] = isEdge(r, cell) ? WALL : FLOOR;
    for (const side of "NESW") {  // (the walls between them go)
        const m = beyond(r, n, side);
        if (m < 0) continue;
        delete r.exits[exitKey(m, BACK[side])];
        for (const cell of cellsOn(m)) if ({N: yOf(cell) === 0, S: yOf(cell) === HIGH - 1, W: xOf(cell) === 0, E: xOf(cell) === WIDE - 1}[BACK[side]] && !isEdge(r, cell)) {
            if ([WALL, LEVER].includes(r.cells[cell])) r.cells[cell] = FLOOR;
            r.enemies = r.enemies.filter((e) => e[0] !== HANDLE || e[1] !== cell);
        }
    }
    dropLost();
    R.at = n;
}
function loseScreen(gone) {
    const r = R.room, now = (cell) => on(cell) > gone ? cell - 100 : cell, stays = (cell) => on(cell) !== gone;
    r.cells.splice(gone * 100, 100);
    r.screens.splice(gone, 1);
    r.exits = Object.fromEntries(Object.entries(r.exits).filter(([key]) => exitOf(key)[0] !== gone).map(([key, exit]) => { const [n, side] = exitOf(key); return [exitKey(n > gone ? n - 1 : n, side), exit]; }));
    r.enemies = r.enemies.filter((e) => stays(e[1])).map(([id, cell]) => [id, now(cell)]);
    for (const rule of r.rules) for (const part of [rule, ...rule.does.filter((d) => d.cells)]) part.cells = part.cells.filter(stays).map(now);
    r.balls = r.balls.filter((b) => stays(b.ball)).map((b) => ({ball: now(b.ball), cells: b.cells.map(now)}));
    r.up = (r.up || []).filter(stays).map(now);
    for (const cell of allCells(r)) if (isEdge(r, cell) && r.cells[cell] !== LEVER) { r.cells[cell] = WALL; r.enemies = r.enemies.filter((e) => e[1] !== cell || e[0] === HANDLE); }
    if (r.screens.length < 2) r.camera = false;
    dropLost();
    R.at = Math.min(R.at, r.screens.length - 1);
}
// Squares of rules that are in a wall now
function dropLost() { const r = R.room; for (const rule of r.rules) for (const part of [rule, ...rule.does.filter((d) => d.cells)]) part.cells = part.cells.filter((cell) => !isEdge(r, cell) || rule === part && rule.when === "N" && r.enemies.some((e) => e[0] === HANDLE && e[1] === cell)); }

// ---- Rules
const partOf = ([n, part]) => { if (n === "ball") return R.room.balls.find((b) => b.ball === part); const rule = R.room && R.room.rules[n]; return rule && (part === "when" ? rule : rule.does[part]); };
function pickText() {
    if (R.pick[0] === "ball") return isHole({ball: R.pick[1]}) ? "Tap where Link comes down" : "Tap the curves and mirrors that it turns";
    const [n, part] = R.pick, rule = R.room.rules[n];
    return part !== "when" ? (rule.does[part].kind === "Y" ? "Tap the way it goes, square by square" : "Tap the squares") : {B: "Tap where blocks have to go", U: "Tap where the buttons are", O: "Tap the buttons in their order", T: "Tap where the torches are", L: "Tap where the sun stones are", G: "Tap pots, cracked blocks, crystals or covered tiles", S: "Tap where the statue is", H: "Tap where the buttons are", P: "Tap the pads in their order", W: "Tap all the tiles", I: "Tap all the lamps", V: "Tap the pits to fill", Q: "Tap the squares with symbols", X: "Tap where the switches are", N: "Tap the upper wall where the handles are", J: "Tap where the gems are", A: "Tap where the stone is", C: "Tap the switches in their order", F: "Tap where the picture goes: its upper left square", R: "Tap where the song tile is"}[rule.when];
}
// Where each hole leads
function holeCard(b, n, all) {
    const chosen = R.pick && R.pick[0] === "ball" && R.pick[1] === b.ball;
    return `<div class="line8"><span>Hole${all.length > 1 ? " " + (n + 1) : ""} (screen ${on(b.ball) + 1}): Link lands</span><button data-ball8="${b.ball}" class="${chosen ? "on" : ""}">${b.cells.length ? "On your square" : "Right below"}</button></div>`;
}
// What each crystal ball turns
function ballCard(b, n) {
    const chosen = R.pick && R.pick[0] === "ball" && R.pick[1] === b.ball, many = R.room.screens.length > 1 ? ` (screen ${on(b.ball) + 1})` : "";
    return `<div class="line8"><span>Crystal ball${R.room.balls.length > 1 ? " " + (n + 1) : ""}${many} turns</span><button data-ball8="${b.ball}" class="${chosen ? "on" : ""}${b.cells.length ? "" : " todo8"}">${b.cells.length ? `${b.cells.length} square${b.cells.length === 1 ? "" : "s"}` : "Choose"}</button></div>`;
}
const RULE_HINTS = {L: "On all of them at the same time.", N: "Link needs the Power Bracelet, and pulls down.", J: "Link takes them by walking or sliding over them.", P: "They flash in this order until Link starts. The wrong one: from the start.", W: "Stepping on one twice: all turn back.", I: "Stepping on a lamp switches it and those beside it.",
    V: "Put a Floor filler (Enemies) beside the pits. Link pushes it, then steers it with the arrows.", Q: "A rolling block has to show the square's symbol on top.", C: "Tap them in their order. Write or draw it in another room. After a wrong one all go out.", M: "Two that don't match turn back.", F: "Tap the square for its upper left part.", E: "Blocks leave it 4 squares or less.", R: "With the directions, and with whichever of A and B the ocarina is not on. 3 to 8 notes.", H: "With blocks on them, or Link on one.", A: "He can read it again and again.", Z: "As Link comes in."};
// The five notes, from the highest: as the game has them on the ocarina (patches/roomsongs.py)
const NOTES = [["U", "\u2191", 1311], ["L", "\u2190", 1248], ["R", "\u2192", 1111], ["D", "\u2193", 971], ["B", "A/B", 830]];
function songCard(rule, n) {
    const notes = [...(rule.notes || "")].map((id) => { const k = NOTES.findIndex((note) => note[0] === id); return `<i class="${id === "B" ? "b" : ""}" style="top:${k * 4}px">${NOTES[k][1]}</i>`; }).join("");
    return `<div class="song8">${notes || "<small>No notes yet</small>"}</div><div class="line8 keys8">${NOTES.map(([id, sign]) => `<button data-note8="${n},${id}" class="${id === "B" ? "b" : ""}" aria-label="${{U: "up", D: "down", L: "left", R: "right", B: "A or B"}[id]}">${sign}</button>`).join("")}</div>
        <div class="line8"><button data-note8="${n},back"${rule.notes ? "" : " disabled"}>Take one off</button><button data-note8="${n},play"${rule.notes ? "" : " disabled"}>Hear it</button></div>
        <label class="check8"><input type="checkbox" data-sings8="${n}"${rule.sings ? " checked" : ""}> The tile plays it first, as Link steps on it</label>`;
}
// About how the game's ocarina sounds
function hear(notes) {
    const Sound = window.AudioContext || window.webkitAudioContext;
    if (!Sound) return;
    R.sound = R.sound || new Sound();
    if (R.sound.resume) R.sound.resume();
    [...notes].forEach((id, k) => {
        const tone = R.sound.createOscillator(), level = R.sound.createGain(), from = R.sound.currentTime + .03 + k * .33;
        tone.type = "triangle";
        tone.frequency.value = NOTES.find((note) => note[0] === id)[2];
        level.gain.setValueAtTime(0, from); level.gain.linearRampToValueAtTime(.22, from + .02); level.gain.setValueAtTime(.22, from + .22); level.gain.linearRampToValueAtTime(0, from + .32);
        tone.connect(level); level.connect(R.sound.destination);
        tone.start(from); tone.stop(from + .34);
    });
}
function ruleCard(rule, n) {
    const choose = (what, list, now) => `<select data-choose="${what}">${list.map(([id, text]) => `<option value="${id}"${String(id) === String(now) ? " selected" : ""}>${esc(text)}</option>`).join("")}</select>`;
    const pick = (part, cells) => { const on = R.pick && R.pick[0] === n && String(R.pick[1]) === String(part); return `<button data-pick8="${n},${part}" class="${on ? "on" : ""}${cells.length ? "" : " todo8"}">${cells.length ? cells.length + (cells.length === 1 ? " square" : " squares") + where(cells) : "Pick squares"}</button>`; };
    const where = (cells) => { const list = [...new Set(cells.map(on))].sort((a, b) => a - b).map((k) => k + 1); return R.room.screens.length < 2 ? "" : ` (screen ${list.join(", ")})`; };
    const usable = ([id]) => { const looks = R.kit.looks[R.kit.groups[id]]; return !looks || looks.includes(R.room.look); };
    let html = `<div class="rule8"><div class="rulehead"><b>Rule ${n + 1}</b><button data-rule8="drop" data-n="${n}" aria-label="Delete rule ${n + 1}">Delete</button></div>
        <label>When</label><div class="line8">${choose(n + ",when", WHENS, rule.when)}${PLAIN.includes(rule.when) ? "" : pick("when", rule.cells)}</div>${RULE_HINTS[rule.when] ? `<p class="hint8">${RULE_HINTS[rule.when]}</p>` : ""}${rule.when === "R" ? songCard(rule, n) : ""}`;
    if (n) html += `<div class="line8">${choose(n + ",after", [[0, "At any time"], ...Array.from({length: n}, (_, k) => [k + 1, `Only after rule ${k + 1}`])], rule.after)}${rule.after ? choose(n + ",seconds", [[0, "No hurry"], ...[3, 5, 8, 10, 15, 20, 30, 45, 60, 90].concat([3, 5, 8, 10, 15, 20, 30, 45, 60, 90, 0].includes(rule.seconds) ? [] : [rule.seconds]).map((s) => [s, `Within ${s} seconds`])], rule.seconds) : ""}</div>`;
    html += "<label>Then</label>" + rule.does.map((d, k) => `<div class="line8"><span>${DOES.find(([id]) => id === d.kind)[1]}</span>${d.kind === "F" ? choose(`${n},${k}`, BECOMES.filter(usable), d.number) : d.kind === "E" ? choose(`${n},${k}`, R.kit.enemies.filter((e) => e.id !== "B1" && e.id !== HANDLE).map((e) => [e.id, e.name]), d.number) : d.kind === "M" ? `<textarea data-text8="${n},${k}" rows="2" maxlength="80" placeholder="What it says">${esc(d.text)}</textarea>` : ""}${d.cells ? pick(k, d.cells) : ""}<button data-rule8="undo" data-n="${n}" data-k="${k}" aria-label="Remove this">&times;</button></div>`).join("");
    const left = DOES.filter(([id]) => "FEM".includes(id) || !rule.does.some((d) => d.kind === id));
    return html + `<div class="line8">${choose(n + ",add", [["", rule.does.length ? "And..." : "Choose what happens"], ...left], "")}</div>
        <label class="check8"><input type="checkbox" data-trap8="${n}"${rule.trap ? " checked" : ""}> A trap: the room is solved without it</label></div>`;
}
document.addEventListener("change", (e) => {
    if (e.target.dataset && (e.target.dataset.trap8 || e.target.dataset.sings8 || e.target.dataset.camera8) && W.page === "draw" && R.room) {
        const before = snapshot();
        if (e.target.dataset.camera8) R.room.camera = e.target.checked;
        else if (e.target.dataset.sings8) R.room.rules[+e.target.dataset.sings8].sings = e.target.checked;
        else R.room.rules[+e.target.dataset.trap8].trap = e.target.checked;
        roomChanged(before);
        return draw();
    }
    if (!e.target.dataset || !e.target.dataset.choose || W.page !== "draw" || !R.room) return;
    const [n, what] = e.target.dataset.choose.split(","), rule = R.room.rules[+n], value = e.target.value, before = snapshot();
    e.target.blur();
    if (what === "when") { rule.when = value; rule.cells = []; R.pick = PLAIN.includes(value) ? null : [+n, "when"]; if (value === "A" && !rule.does.length) rule.does.push({kind: "M", text: ""}); }
    else if (what === "after") { rule.after = +value; if (!rule.after) rule.seconds = 0; }
    else if (what === "seconds") rule.seconds = +value;
    else if (what === "add") {
        if (!value) return;
        rule.does.push(value === "M" ? {kind: "M", text: ""} : value === "Y" ? {kind: "Y", cells: []} : LISTED.includes(value) ? {kind: value, number: value === "F" ? "0D" : "19", cells: []} : {kind: value});
        if (LISTED.includes(value)) R.pick = [+n, rule.does.length - 1];
    }
    else rule.does[+what].number = value;
    roomChanged(before);
    draw();
});
// A square of the rule that is being worked on. What the rule needs there comes by itself
function pickSquare(x, y) {
    if (R.pick[0] === "ball") {
        const cell = R.at * 100 + x + y * WIDE, cells = partOf(R.pick).cells, n = cells.indexOf(cell);
        if (isHole({ball: R.pick[1]})) {  // (the same again: right below)
            if (on(cell) !== on(R.pick[1]) + 1) W.refused = `That has to be on screen ${on(R.pick[1]) + 2}`;
            else if (isEdge(R.room, cell) || R.room.cells[cell] === WALL) W.refused = "Not on a wall";
            else cells.splice(0, 1, ...(n >= 0 || cell === R.pick[1] + 100 ? [] : [cell]));
            return;
        }
        if (n >= 0) { cells.splice(n, 1); return; }
        if (CURVES[R.room.cells[cell]]) R.room.cells[cell] = CURVES[R.room.cells[cell]];
        if (!TURNS.has(R.room.cells[cell])) W.refused = "It turns curves of rails and turning mirrors";
        else if (cells.length < 16) cells.push(cell);
        return;
    }
    const part = partOf(R.pick), cell = R.at * 100 + x + y * WIDE, r = R.room, rule = r.rules[R.pick[0]], n = part.cells.indexOf(cell), when = R.pick[1] === "when";
    if (when && rule.when === "N") {
        const there = r.enemies.some((e) => e[0] === HANDLE && e[1] === cell);
        if (n >= 0) part.cells.splice(n, 1);
        else if (part.cells.length < R.kit.cells && (there || putHandle(x))) part.cells.push(cell);
        return;
    }
    if (n >= 0) {
        part.cells.splice(n, 1);
        if (when && !"GVQJCF".includes(rule.when) && PAINTS[rule.when].includes(r.cells[cell]) && !r.rules.some((other) => other.cells.includes(cell))) r.cells[cell] = FLOOR;
        return;
    }
    if (when && "SAFR".includes(rule.when)) { for (const old of part.cells) if (r.cells[old] === PAINTS[rule.when][0] && !r.rules.some((other) => other !== rule && other.cells.includes(old))) r.cells[old] = FLOOR; part.cells = []; }
    if (part.kind === "Y" && ![0x01, 0x06].includes(r.cells[cell])) r.cells[cell] = PIT;
    const most = when ? R.kit.many[rule.when] || R.kit.cells : R.kit.cells * 2;
    if (part.cells.length >= most) { W.refused = `That's the most squares: ${most}`; return; }
    part.cells.push(cell);
    if (when && !PAINTS[rule.when].includes(r.cells[cell]) && !(rule.when === "B" && [0x0D, 0x0F, 0x55].includes(r.cells[cell]))) {
        r.cells[cell] = rule.when === "C" ? SYMBOLS[(part.cells.length - 1) % 4] : rule.when === "J" && r.cells[cell] === ICE ? ICE_GEM : PAINTS[rule.when][0];
        r.enemies = r.enemies.filter((e) => e[1] !== cell);
    }
    if (when && rule.when === "F") for (const other of [cell + 1, cell + WIDE, cell + WIDE + 1]) if ([0x0D, 0x0F].includes(r.cells[other])) r.cells[other] = PAINTS.F[0];
    if (when && rule.when === "B" && [0x0D, 0x0F].includes(r.cells[cell])) r.cells[cell] = PAINTS.B[0];
}
// What was simple becomes a first rule
function toRules() {
    const r = R.room, when = {K: "K", T: "T", S: "S"}[r.trigger] || "B", find = (tile) => r.cells.map((t, n) => t === tile ? n : -1).filter((n) => n >= 0);
    if (!r.rules.length) r.rules = [{when: when, cells: when === "T" ? find(0xAB).slice(0, 8) : when === "S" ? find(0xC0).slice(0, 1) : [], after: 0, seconds: 0, does: [...(r.shuts || !r.appears ? [{kind: "D"}] : []), ...(r.appears && r.cells.includes(CHEST) ? [{kind: "C"}] : [])]}];
    r.trigger = "R";
}

const SIDE_NAMES = {N: "the top", E: "the right", S: "the bottom", W: "the left"};
const sideName = (key) => key === "chest" ? "the chest" : SIDE_NAMES[exitOf(key)[1]] + (R.room.screens.length > 1 ? ` of screen ${exitOf(key)[0] + 1}` : "");
function verdict() {
    const c = R.check;
    if (!c) return `<p class="note">Checking the room</p>`;
    const at = [...new Set((c.cells || []).map(on))].sort((a, b) => a - b);
    if (c.problem) return `<div class="note todo"><b>${esc(c.problem)}.</b>${R.room.screens.length > 1 && at.length ? ` (Screen ${at.map((n) => n + 1).join(", ")})` : ""}</div>`;
    const list = (sets) => sets.map((some) => some.length ? some.join(" and ") : "").join(" or "), lines = [];
    for (const [from, to, sets] of c.ways) {
        const way = `${sideName(from)} to ${sideName(to)}`;
        if (sets === null) lines.push(`From ${way} there is no way`);
        else if (sets.every((some) => some.length)) lines.push(`From ${way}: ${list(sets)}`);
    }
    if (c.lacks) lines.push(`It needs ${c.lacks}: a seed with this room needs that item turned on in the settings`);
    for (const [side, exit] of Object.entries(R.room.exits)) if (exit.only) lines.push(`There is no way back out at ${sideName(side)}${R.room.shuts || R.room.trigger === "R" || R.room.appears && R.room.trigger ? " until he did what the room asks for" : ""}`);
    if (R.room.trigger && R.room.trigger !== "R" && c.solving.length && c.solving.length < 5) lines.push(`${{T: "The torches", S: "The statue", K: "The enemies"}[R.room.trigger]}: ${c.solving.join(" or ")}`);
    return `<div class="note good"><b>This room works.</b>${c.ways.some(([, , sets]) => !sets || sets.every((some) => some.length)) ? "" : " Link needs nothing to get through."}${lines.length ? `<ul>${lines.map((line) => `<li>${esc(line)}</li>`).join("")}</ul>` : ""}</div>`;
}
function roomState() {
    if (W.page === "rooms") { const n = library().length; return ["", `${n} room${n === 1 ? "" : "s"}`, "Kept for all your plans"]; }
    const c = R.check;
    return !c ? ["", "Checking the room", "One moment"] : c.problem ? ["warn", "Not ready yet", c.problem] : ["good", "This room works", "It is kept as you draw"];
}

// ---- Changes
function openRoom(r, back) { R.room = r; R.pick = null; R.back = back; R.check = null; R.history = []; R.askedOf = ""; R.at = 0; R.grow = false; W.page = "draw"; window.scrollTo(0, 0); askRoom(); }
function roomChanged(before) {
    if (before) { R.history.push(before); if (R.history.length > 100) R.history.shift(); }
    if (R.room) fixRaised(R.room);
    if (R.room) R.room.balls = [...ballsOf(R.room), ...holesOf(R.room)];
    keepRoom();
    askRoom();
}
const snapshot = () => JSON.stringify(R.room);
function askRoom() {
    clearTimeout(R.timer);
    R.timer = setTimeout(() => { if (!R.room) return; R.askedOf = codeOf(R.room); worker.postMessage({type: "plandoRoomCheck", room: R.askedOf, id: changes}); }, 200);
}
function roomChecked(d) {
    if (W.page !== "draw" || !R.room || R.askedOf !== codeOf(R.room)) return;
    R.check = d.result || {problem: "The check failed: " + d.message, cells: []};
    if (!R.stroke && document.activeElement !== $("#roomname") && !["SELECT", "TEXTAREA"].includes((document.activeElement || {}).tagName)) draw(); else drawBoard();
}
const inPlan = () => { const placed = placedOf(R.room.id); return !!placed && placed !== codeOf(R.room) && Object.values(some("drawings")).includes(placed); };

function squareAt(e) {
    const box = $("#board").getBoundingClientRect(), x = Math.floor((e.clientX - box.left) / box.width * WIDE), y = Math.floor((e.clientY - box.top) / box.height * HIGH);
    return x >= 0 && y >= 0 && x < WIDE && y < HIGH ? [x, y] : null;
}
function tapEdge(x, y) {
    const r = R.room, here = R.at * 100 + x + y * WIDE, sides = edgesOf(r, here), side = sides[0], key = exitKey(R.at, side), flat = "NS".includes(side), n = flat ? x : y, exit = r.exits[key];
    if (sides.length > 1 || flat && (x === 0 || x === 9)) return;
    if (flat && r.cells[here] === LEVER) { r.cells[here] = WALL; return; }
    if (exit && (n === exit.at || n === exit.at + 1)) { if (exit.only) delete r.exits[key]; else exit.only = true; return; }
    const most = flat ? 7 : 5, at = Math.abs(n - USUAL[side] - .5) < 2 ? USUAL[side] : Math.max(1, Math.min(most, n));
    r.exits[key] = {at: at, only: exit ? exit.only : false};
    if (side === "N") for (const cell of [R.at * 100 + at, R.at * 100 + at + 1]) {
        if (r.cells[cell] === LEVER) r.cells[cell] = WALL;
        r.enemies = r.enemies.filter((e) => e[0] !== HANDLE || e[1] !== cell);
    }
}
// A handle in the upper wall, or none there any more
function putHandle(x) {
    const r = R.room, cell = R.at * 100 + x, n = r.enemies.findIndex((e) => e[0] === HANDLE && e[1] === cell);
    if (n >= 0) { r.enemies.splice(n, 1); return false; }
    if (atExit(x)) { W.refused = "An exit is there"; return false; }
    if (hereCount() >= R.kit.most) { W.refused = `A ${r.screens.length > 1 ? "screen" : "room"} can have ${R.kit.most} enemies and handles.`; return false; }
    if (r.cells[cell] === LEVER) r.cells[cell] = WALL;
    r.enemies.push([HANDLE, cell]);
    return true;
}
const atExit = (x) => { const exit = R.room.exits[exitKey(R.at, "N")]; return !!exit && (x === exit.at || x === exit.at + 1); };
const hereCount = () => R.room.enemies.filter((e) => on(e[1]) === R.at).length;
function paint(x, y, first) {
    const r = R.room, cell = R.at * 100 + x + y * WIDE, s = R.stroke;
    if (R.tool === "e" + HANDLE) { if (first) W.refused = "A handle goes in the upper wall"; return; }
    if (R.tool[0] === "e") {
        if (!first) return;
        const id = R.tool.slice(1), n = r.enemies.findIndex((e) => e[1] === cell);
        if (n >= 0) { const same = r.enemies[n][0] === id; r.enemies.splice(n, 1); if (same) return; }
        if (SOLID.has(r.cells[cell])) r.cells[cell] = FLOOR;
        if (hereCount() < R.kit.most) r.enemies.push([id, cell]); else W.refused = `A ${r.screens.length > 1 ? "screen" : "room"} can have ${R.kit.most} enemies.`;
        return;
    }
    if (R.tool === "UP") {
        r.up = r.up || [];
        if (first) s.lifts = !r.up.includes(cell);
        const stairs = [...rimOf(r)].filter(([, look]) => [STAIRS, STAIRS_SIDE].includes(look)).map(([c]) => c);
        if (s.lifts !== r.up.includes(cell)) r.up = s.lifts ? [...r.up, cell] : r.up.filter((c) => c !== cell);
        const rim = rimOf(r);
        for (const c of stairs) if (![STAIRS, STAIRS_SIDE].includes(rim.get(c))) r.cells[c] = FLOOR;  // (they led up there)
        if (s.lifts && [WALL, LEVER, STAIRS, STAIRS_SIDE].includes(r.cells[cell])) r.cells[cell] = FLOOR;
        return;
    }
    const tile = parseInt(R.tool, 16), edge = (r.up || []).length ? rimOf(r).get(cell) : 0;
    if (tile === STAIRS) {
        if (!first) return;
        if ([STAIRS, STAIRS_SIDE].includes(edge)) r.cells[cell] = FLOOR;
        else if (LEDGE[edge]) r.cells[cell] = STAIRS;
        else if (edge) W.refused = "Not on a corner";
        else r.cells[cell] = {[STAIRS]: STAIRS_SIDE, [STAIRS_SIDE]: FLOOR}[r.cells[cell]] || STAIRS;
        return;
    }
    if (edge) { if (first) W.refused = "That is an edge of the raised floor"; return; }
    const turns = first && TURNING.find((some) => some[0] === tile);
    if (turns && turns.includes(r.cells[cell])) { r.cells[cell] = s.tile = turns[turns.indexOf(r.cells[cell]) + 1] || FLOOR; return; }
    if (tile === RAIL) { paintRails(cell, first); return; }
    if (first && tile === GEM && r.cells[cell] === ICE_GEM) { r.cells[cell] = s.tile = ICE; return; }
    if (first) s.tile = tile !== FLOOR && r.cells[cell] === tile ? FLOOR : tile;  // (the same once more: off)
    if (s.tile === CHEST || s.tile === TWIN || s.tile === THIEF) { if (!first) return; r.cells = r.cells.map((t) => t === s.tile ? FLOOR : t); }
    if (tile === PICTURE[0]) {  // (the next part that is not there yet)
        if (!first) return;
        const part = PICTURE.includes(r.cells[cell]) ? FLOOR : PICTURE.find((t) => !r.cells.includes(t));
        if (part) r.cells[cell] = part; else W.refused = "A room can have one picture, of four parts";
        return;
    }
    if (tile === WARPS[0] || tile === CARDS[0]) { if (first) paintPair(cell, tile === CARDS[0] ? CARDS : WARPS); return; }
    if (tile === LEVER) {  // (one, on a wall)
        if (!first) return;
        const was = r.cells[cell] === LEVER, wall = was || r.cells[cell] === WALL;
        if (!wall || isUpper(x, y) && atExit(x)) { W.refused = "The lever goes on a wall with floor below it"; return; }
        r.cells = r.cells.map((t) => t === LEVER ? WALL : t);
        if (!was) r.cells[cell] = LEVER;
        return;
    }
    r.cells[cell] = s.tile === GEM && r.cells[cell] === ICE ? ICE_GEM : s.tile;
    if (SOLID.has(s.tile)) r.enemies = r.enemies.filter((e) => e[1] !== cell);
}
// Warp tiles and cards, always two of a kind: one more of the kind that has only one, or of the next. One that is there: gone
function paintPair(cell, kinds) {
    const r = R.room, here = (kind) => r.cells.filter((t, n) => t === kind && on(n) === R.at).length;
    const kind = kinds.includes(r.cells[cell]) ? FLOOR : kinds.find((c) => here(c) === 1) || kinds.find((c) => !here(c));
    if (kind) r.cells[cell] = kind; else W.refused = kinds === CARDS ? "A screen can have six pairs of cards" : "A screen can have three pairs of warp tiles";
}
// Rails along the finger's way. Each leads to the one before and the next. The first and the last: to what is beside them already
function paintRails(cell, first) {
    const r = R.room, s = R.stroke, step = {N: -WIDE, S: WIDE, W: -1, E: 1}, side = (a, b) => Object.keys(step).find((k) => a + step[k] === b && (yOf(a) === yOf(b) || xOf(a) === xOf(b)));
    if (first) { s.way = []; s.again = LEADS[r.cells[cell]] && Object.values(RAILS).includes(r.cells[cell]); }
    const last = s.way[s.way.length - 1];
    if (last === cell) return;
    if (last !== undefined && !side(last, cell)) {  // (around the corner)
        const corner = on(cell) * 100 + yOf(last) * WIDE + xOf(cell);
        if (!side(last, corner) || !side(corner, cell) || isEdge(r, corner)) return;
        s.way.push(corner);
    }
    s.way.push(cell);
    if (s.again && s.way.length === 1) return;  // (only a tap: endRails)
    const met = (a, not) => Object.keys(step).filter((k) => { const b = a + step[k], there = r.cells[b]; return k !== not && b >= 0 && side(a, b) && !s.way.includes(b) && (STOPS.includes(there) || (LEADS[there] || "").includes(BACK[k])); });
    s.way.forEach((here, n) => {
        if (STOPS.includes(r.cells[here]) || TURNING[4].includes(r.cells[here])) return;
        const before = n > 0 && side(here, s.way[n - 1]), after = n < s.way.length - 1 && side(here, s.way[n + 1]), beside = met(here, before || after);
        const one = before || after || beside[0] || "E", two = before && after ? after : beside.find((k) => k !== one) || BACK[one];
        r.cells[here] = RAILS[[one, two].sort().join("")] || RAILS[[two, one].sort().join("")] || RAIL;
        r.enemies = r.enemies.filter((e) => e[1] !== here);
    });
}
// A tap on rails: the next shape, after the last one they are gone
function endRails() {
    const s = R.stroke;
    if (!s.again || !s.way || s.way.length !== 1) return;
    const all = Object.values(RAILS);
    R.room.cells[s.way[0]] = all[all.indexOf(R.room.cells[s.way[0]]) + 1] || FLOOR;
}
const isUpper = (x, y) => y === 0 && x > 0 && x < WIDE - 1 && beyond(R.room, R.at, "N") < 0;
document.addEventListener("pointerdown", (e) => {
    if (e.target.id !== "board" || W.busy || !R.kit) return;
    const at = squareAt(e);
    if (!at) return;
    e.preventDefault();
    if (document.activeElement) document.activeElement.blur();
    W.refused = "";
    const [x, y] = at, edge = isEdge(R.room, R.at * 100 + x + y * WIDE);
    R.stroke = {before: snapshot(), edge: edge || !!R.pick, last: at};
    const upper = isUpper(x, y), pulls = R.pick && R.pick[1] === "when" && R.room.rules[R.pick[0]].when === "N";
    if (R.pick) { if (pulls ? upper : !edge) pickSquare(x, y); }
    else if (upper && R.tool === "e" + HANDLE) putHandle(x);
    else if (edge && !(R.tool === "C3" && upper)) tapEdge(x, y);
    else paint(x, y, true);
    try { e.target.setPointerCapture(e.pointerId); } catch (error) {}
    drawBoard();
});
document.addEventListener("pointermove", (e) => {
    if (!R.stroke || R.stroke.edge || e.target.id !== "board") return;
    const at = squareAt(e), [x0, y0] = R.stroke.last;
    if (!at || at[0] === x0 && at[1] === y0) return;
    const steps = Math.max(Math.abs(at[0] - x0), Math.abs(at[1] - y0));  // (a quick finger skips squares)
    for (let n = 1; n <= steps; n++) {
        const x = Math.round(x0 + (at[0] - x0) * n / steps), y = Math.round(y0 + (at[1] - y0) * n / steps);
        if (!isEdge(R.room, R.at * 100 + x + y * WIDE)) paint(x, y, false);
    }
    R.stroke.last = at;
    drawBoard();
});
for (const kind of ["pointerup", "pointercancel"]) document.addEventListener(kind, () => {
    if (!R.stroke) return;
    const before = R.stroke.before;
    endRails();
    R.stroke = null;
    if (before !== snapshot()) roomChanged(before);
    draw();
});
document.addEventListener("input", (e) => {
    if (e.target.dataset && e.target.dataset.text8 && R.room) {
        const [n, k] = e.target.dataset.text8.split(",").map(Number);
        R.room.rules[n].does[k].text = e.target.value;
        keepRoom(); askRoom();
        return;
    }
    if (e.target.id !== "roomname") return;
    R.room.name = e.target.value.toUpperCase().replace(/[^A-Z0-9 .,!?'-]/g, "").slice(0, 24);
    keepRoom(); askRoom();
});

// ---- Taps. true: it was for the room builder
function roomTap(d) {
    const r = R.room, before = r && snapshot();
    if (d.section === "rooms") { W.page = "rooms"; window.scrollTo(0, 0); return true; }
    if (d.own && W.page === "rooms") { const x = library().find((y) => y.id === d.own), room = roomFrom(x.code, x.raw); room.id = x.id; openRoom(room, "rooms"); return true; }
    if (d.room8 === "new") { openRoom(blankRoom(), W.page === "kit" ? "kit" : "rooms"); return true; }
    if (listTap(d)) return true;
    if (W.page !== "draw" || !r) return false;
    if (d.room8 === "done") { W.page = R.back; R.room = null; window.scrollTo(0, 0); return true; }
    if (d.pickdone) { R.pick = null; return true; }
    if (d.screen8) { R.at = +d.screen8; return true; }
    if (d.grow8) { R.grow = d.grow8 === "1"; R.pick = null; return true; }
    if (d.more9) { const [x, y] = d.more9.split(",").map(Number); addScreen(x, y); roomChanged(before); return true; }
    if (d.less9) { if (canLose(r, R.at)) loseScreen(R.at); R.pick = null; roomChanged(before); return true; }
    if (d.note8) {
        const [n, id] = d.note8.split(","), rule = r.rules[+n];
        if (id === "play") { hear(rule.notes); return true; }
        if (id === "back") rule.notes = rule.notes.slice(0, -1);
        else if ((rule.notes || "").length < 8) { rule.notes = (rule.notes || "") + id; hear(id); } else W.refused = "That's the most notes: 8";
        roomChanged(before);
        return true;
    }
    if (d.ball8) { R.at = on(+d.ball8) + isHole({ball: +d.ball8}); R.pick = R.pick && R.pick[1] === +d.ball8 && R.pick[0] === "ball" ? null : ["ball", +d.ball8]; return true; }
    if (d.pick8) { const [n, part] = d.pick8.split(","), now = [+n, part === "when" ? part : +part]; R.pick = R.pick && R.pick.join() === now.join() ? null : now; return true; }
    if (d.rule8) {
        R.pick = null;
        if (d.rule8 === "new") r.rules.push({when: "B", cells: [], after: 0, seconds: 0, does: []});
        else if (d.rule8 === "undo") r.rules[+d.n].does.splice(+d.k, 1);
        else {
            r.rules.splice(+d.n, 1);
            for (const rule of r.rules) if (rule.after === +d.n + 1) rule.after = 0; else if (rule.after > +d.n + 1) rule.after--;
        }
        roomChanged(before);
        return true;
    }
    if (d.own8) { R.pick = null; if (d.own8 === "1") toRules(); else if (r.trigger === "R") r.trigger = r.shuts || r.appears ? "K" : null; if (before !== snapshot()) roomChanged(before); return true; }
    if (d.room8 === "delete") { W.pick = ["drop"]; return true; }
    if (d.room8 === "drop") { W.pick = null; keep(library().filter((x) => x.id !== r.id)); outOfLists(r.id); W.page = R.back; R.room = null; return true; }
    if (d.room8 === "twin") { const twin = roomFrom(codeOf(r), rawOf(r)); twin.name = (r.name + " 2").slice(0, 24); openRoom(twin, R.back); keepRoom(); return true; }
    if (d.room8 === "update") {
        const next = JSON.parse(JSON.stringify(world())), now = codeOf(r), old = placedOf(r.id);
        for (const id of Object.keys(next.drawings)) if (next.drawings[id] === old) { next.drawings[id] = now; delete ofRoom[id]; }
        change(next, () => setPlaced(r.id, now));
        return true;
    }
    if (d.tool || d.group) R.pick = null;
    if (d.tool) R.tool = d.tool;
    else if (d.group) { R.group = d.group; R.tool = d.group === "enemies" ? "e19" : TOOLS[d.group][0][0]; }
    else if (d.look) r.look = +d.look;
    else if (d.shuts) { r.shuts = d.shuts === "1"; r.trigger = r.trigger || "K"; }
    else if (d.appears) { r.appears = d.appears === "1"; r.trigger = r.trigger || "K"; }
    else if (d.trigger) r.trigger = d.trigger;
    else return false;
    if (before !== snapshot()) roomChanged(before);
    return true;
}
function roomUndo() {
    if (W.page !== "draw" || !R.history.length) return false;
    R.room = JSON.parse(R.history.pop());
    R.pick = null;
    R.at = Math.min(R.at, R.room.screens.length - 1);
    roomChanged();
    draw();
    return true;
}
function roomSheet() {
    if (W.pick[0] === "drop") return `<p class="warning">It will be gone from your rooms. Plans that have it keep it.</p><div class="answers"><button data-close="1">Keep it</button><button class="go" data-room8="drop">Delete it</button></div>`;
    return listSheet();
}
