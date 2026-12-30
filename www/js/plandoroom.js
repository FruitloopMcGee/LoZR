"use strict";
// The room builder of the plando maker (js/plandoworld.js, World > Your rooms, and the rooms of js/plandobuild.js): rooms that somebody draws.
// They are kept in the browser, for every plan. roomdraw.py says what a room can have, and what Link needs in it. In a plan they are text (codeOf).

const R = {kit: null, asked: false, sheet: null, pictures: null, col: {}, enemy: {}, room: null, pick: null, tool: "0D", group: "floor", back: "rooms", check: null, askedOf: "", timer: null,
    history: [], stroke: null, thumbs: {}, copied: false};
const GEM = 0xD5, ICE_GEM = 0xD6, ICE = 0xF1, VEIL = 0x66, TRAPDOOR = 0xD8, HANDLE = "69";  // (roomdraw.py. VEIL: floor that looks like a pit, TRAPDOOR: the other way round)
const WIDE = 10, HIGH = 8, WALL = 0x03, PIT = 0x01, FLOOR = 0x0D, CHEST = 0xA0, LEVER = 0xC3, LEDGE = {0x21: [0, 1], 0x22: [0, -1], 0x23: [1, 0], 0x24: [-1, 0]};
const SOLID = new Set([WALL, 0x21, 0x22, 0x23, 0x24, CHEST, LEVER]);  // no enemy there
const TOOLS = {
    floor: [["0D", "Floor"], ["0F", "Other floor"], ["DF", "Crumbling floor"], ["01", "Pit"], ["0E", "Deep water"], ["1B", "Shallow water"], ["06", "Lava"], ["D4", "Spikes"], ["CF", "Belt down"], ["D0", "Belt up"], ["D1", "Belt right"], ["D2", "Belt left"], ["55", "Button"], ["02", "Target square"], ["F1", "Ice"], ["EB", "Step-once tile"], ["ED", "Lamp"], ["EF", "Flashing pad"], ["66", "Hidden floor"], ["D8", "Hidden pit"]],
    walls: [["03", "Wall"], ["21", "Ledge down"], ["22", "Ledge up"], ["23", "Ledge right"], ["24", "Ledge left"], ["C3", "Reset lever"], ["e69", "Pull handle"]],
    things: [["A0", "Chest"], ["20", "Pot"], ["A6", "Block"], ["A7", "Block to push"], ["A9", "Cracked block"], ["4F", "Crystal"], ["AC", "Torch"], ["AB", "Unlit torch"], ["C0", "Statue"], ["F2", "Sword switch"], ["F4", "Stone to read"], ["D5", "Gem"], ["F6", "Rolling block"], ["FC", "Symbol 1"], ["FD", "Symbol 2"], ["FE", "Symbol 3"]]};
const GROUPS = [["floor", "Floor"], ["walls", "Walls"], ["things", "Things"], ["enemies", "Enemies"]];
const TOOL_HINTS = {"03": "Walls get their corners by themselves.", "21": "Link can jump down a ledge, but not back up.", "22": "Link can jump down a ledge, but not back up.", "23": "Link can jump down a ledge, but not back up.",
    "24": "Link can jump down a ledge, but not back up.", "A0": "One chest a room. Link opens it from below.", "20": "The Power Bracelet lifts pots.", "A9": "A bomb breaks it.", "4F": "Only the Pegasus Boots break it.",
    "AB": "Unlit torches make the room dark. Magic powder lights them.", "C0": "It can want an arrow in its eye (see below).", "A7": "Pushing one can open the doors or bring the chest (see below).", "0E": "Link needs the Flippers.",
    "DF": "It breaks away once Link stood on it.", "01": "Roc's Feather jumps over one square, with the Pegasus Boots over three.", "D4": "They hurt.", "C3": "Put it on a wall with floor below. Link pulls it, and the room starts over.", "55": "Your own rules say what it does (see below).", "02": "Only shows where something goes.", "F1": "Link slides on until something stops him.",
    "EB": "For the rule: step on every tile once, on none twice.", "ED": "For the rule: light every lamp. Stepping on one switches it and those beside it.", "EF": "For the rule: pads that flash in the order Link has to step on them.",
    "66": "Looks like a pit, but Link can walk there. Marked here only.", "D8": "Looks like floor, but Link falls. Marked here only.", "D5": "For the rule: all gems are taken. They can lie on ice, too.",
    "e69": "In the upper wall, with two squares of floor below it. Link pulls it with the Power Bracelet.", "F2": "One hit with the sword.", "F4": "Link reads it from below. The rule has the text.", "F6": "It rolls as Link pushes it. Tap it again to turn it.", "FC": "A rolling block has to show this on top here.",
    "FD": "A rolling block has to show this on top here.", "FE": "A rolling block has to show this on top here."};
const TRIGGERS = [["K", "beats all enemies"], ["P", "pushes a block"], ["T", "lights two torches"], ["S", "shoots a statue's eye"]];
// Rules (roomrules.py): what they wait for, what they do, and what a rule's square turns into
const WHENS = [["B", "Blocks are pushed here"], ["U", "Link steps on buttons"], ["O", "Buttons, in their order"], ["T", "Torches burn"], ["G", "Pots or blocks are gone"], ["S", "An arrow hits the eye"], ["K", "All enemies are beaten"],
    ["H", "Buttons are held down together"], ["P", "Flashing pads, in their order"], ["W", "Every tile stepped on once"], ["I", "All lamps are lit"], ["V", "Pits are filled with floor"], ["Q", "Rolling blocks show symbols"],
    ["X", "The sword hits switches"], ["N", "Link pulls handles"], ["J", "All gems are taken"], ["A", "Link reads a stone"], ["Z", "Right away"]];
const DOES = [["D", "The doors open"], ["L", "The doors shut"], ["C", "The chest appears"], ["F", "Squares change"], ["E", "Enemies appear"], ["Y", "A floor moves along squares"], ["M", "A text"], ["R", "The room starts over"]];
const BECOMES = [["0D", "floor"], ["0F", "other floor"], ["DF", "crumbling floor"], ["AE", "a pit"], ["A6", "a block"], ["A7", "a block to push"], ["20", "a pot"], ["F1", "ice"], ["0E", "deep water"], ["1B", "shallow water"], ["06", "lava"], ["D4", "spikes"], ["CF", "a belt down"], ["D0", "a belt up"], ["D1", "a belt right"], ["D2", "a belt left"]];
const PAINTS = {B: [0x02], U: [0x55], O: [0x55], T: [0xAB], G: [0x20, 0xA9, 0x4F], S: [0xC0], H: [0x55], P: [0xEF], W: [0xEB], I: [0xED], V: [0x01, 0x06], Q: [0xFC, 0xFD, 0xFE], X: [0xF2], A: [0xF4], J: [0xD5, 0xD6]};
const LISTED = "FEY", PLAIN = "KZ", ROLLS = [0xF6, 0xF7, 0xF8, 0xF9, 0xFA, 0xFB];  // (what a rule does with squares, what needs none)
const DOORS = {N: [["43", 0, 0], ["44", 1, 0]], S: [["8C", 0, 0], ["08", 1, 0]], W: [["09", 0, 0], ["0A", 0, 1]], E: [["0B", 0, 0], ["0C", 0, 1]]};
const SHUTTERS = {N: [["35", 0, 0], ["36", 1, 0]], S: [["37", 0, 0], ["38", 1, 0]], W: [["39", 0, 0], ["3A", 0, 1]], E: [["3B", 0, 0], ["3C", 0, 1]]};
const USUAL = {N: 4, S: 4, W: 3, E: 3};  // where most of the game's rooms have their exits
const hex = (n) => n.toString(16).toUpperCase().padStart(2, "0"), title = (name) => name.toLowerCase().replace(/(^|[ -])[a-z]/g, (c) => c.toUpperCase());

// ---- The rooms that are kept: [{id, raw: its squares, code, placed: the code that a plan got last}]
function library() { try { return JSON.parse(localStorage.getItem("lozrRooms")) || []; } catch (e) { return []; } }
function keep(list) { try { localStorage.setItem("lozrRooms", JSON.stringify(list)); } catch (e) { W.refused = "There is no space left to keep more rooms."; } }
function keepRoom() {
    const list = library(), r = R.room, n = list.findIndex((x) => x.id === r.id), entry = Object.assign({}, list[n], {id: r.id, raw: r.cells.map(hex).join(""), code: codeOf(r)});
    if (n < 0) list.unshift(entry); else list[n] = entry;
    keep(list);
}

const placedOf = (id) => (library().find((x) => x.id === id) || {}).placed;
function setPlaced(id, code) { const list = library(); list.find((x) => x.id === id).placed = code; keep(list); }

// ---- A room as text (roomdraw.py), and back. cells: what was painted. The text has the walls' corners and the pits' edges as well (tilesOf)
function tilesOf(cells) {
    const at = (x, y) => cells[x + y * WIDE], floor = (x, y) => x >= 0 && y >= 0 && x < WIDE && y < HIGH && at(x, y) !== WALL && at(x, y) !== LEVER && !LEDGE[at(x, y)];
    const pit = (x, y) => at(x, y) === PIT || at(x, y) === VEIL;
    return cells.map((tile, n) => {
        const x = n % WIDE, y = Math.floor(n / WIDE);
        if (tile === PIT) {
            const up = y > 0 && pit(x, y - 1), down = y < HIGH - 1 && pit(x, y + 1);
            return up && down ? 0x01 : down ? 0xAF : up ? 0xB0 : 0xAE;
        }
        if (tile !== WALL) return tile;
        const [n_, s, w, e] = [floor(x, y - 1), floor(x, y + 1), floor(x - 1, y), floor(x + 1, y)], key = (n_ ? "n" : "") + (s ? "s" : "") + (w ? "w" : "") + (e ? "e" : "");
        if (key) return {s: 0x21, n: 0x22, e: 0x23, w: 0x24, se: 0x29, sw: 0x2A, ne: 0x2B, nw: 0x2C}[key] || (x % 9 && y % 7 ? 0xA6 : WALL);  // (too thin for a wall: a block)
        return floor(x + 1, y + 1) ? 0x25 : floor(x - 1, y + 1) ? 0x26 : floor(x + 1, y - 1) ? 0x27 : floor(x - 1, y - 1) ? 0x28 : WALL;
    });
}
const squares = (cells) => cells.map((cell) => String(cell).padStart(2, "0")).join(".");
function rulesText(rules) {
    let texts = 0;
    return rules.map((rule) => rule.when + (PLAIN.includes(rule.when) ? "" : squares(rule.cells)) + (rule.trap ? "!" : "") + (rule.after ? "@" + rule.after + (rule.seconds ? "~" + rule.seconds : "") : "") + ">" +
        (rule.does.filter((d) => d.kind === "M" ? cleanText(d.text) : !d.cells || d.cells.length).map((d) => d.kind === "M" ? "M" + ++texts : d.kind === "Y" ? "Y" + squares(d.cells) : d.cells ? `${d.kind}${d.number}.${squares(d.cells)}` : d.kind).join("+") || "N")).join();
}
const cleanText = (text) => (text || "").replace(/[\u2018\u2019]/g, "'").replace(/[^A-Za-z0-9 .,!?'-]/g, "").replace(/ +/g, " ").trim().slice(0, 80);
const textsOf = (rules) => rules.flatMap((rule) => rule.does.filter((d) => d.kind === "M").map((d) => cleanText(d.text)).filter((text) => text));
function rulesFrom(text, texts) {
    return (text ? text.split(",") : []).map((part) => {
        const [, when, cells, trap, after, seconds, does] = part.match(/^([A-Z])([0-9.]*)(!?)(?:@(\d)(?:~(\d+))?)?>(.*)$/);
        return {when: when, cells: cells ? cells.split(".").map(Number) : [], trap: !!trap, after: after ? +after : 0, seconds: seconds ? +seconds : 0, does: does.split("+").filter((d) => d !== "N").map((d) => {
            if (d[0] === "M") return {kind: "M", text: texts[d[1] - 1] || ""};
            if (d[0] === "Y") return {kind: "Y", cells: d.slice(1).split(".").map(Number)};
            const [head, ...list] = d.split(".");
            return head.length > 1 ? {kind: head[0], number: head.slice(1), cells: list.map(Number)} : {kind: head};
        })};
    });
}
function codeOf(r) {
    const event = r.trigger === "R" ? "R" : r.trigger && (r.shuts || r.appears && r.cells.includes(CHEST)) ? r.trigger + (r.shuts ? "D" : "") + (r.appears && r.cells.includes(CHEST) ? "C" : "") : "-";
    return [r.look, event, [..."NESW"].filter((s) => r.exits[s]).map((s) => s + r.exits[s].at + (r.exits[s].only ? "!" : "")).join(), tilesOf(r.cells).map(hex).join(""),
        r.enemies.map(([id, cell]) => `${id}.${cell}`).join(), r.name.trim() || "ROOM"].join("/") + (event === "R" && r.rules.length ? "/" + rulesText(r.rules) + (textsOf(r.rules).length ? "/" + textsOf(r.rules).join("|") : "") : "");
}
function roomFrom(code, raw) {
    const p = code.trim().split("/").map((part, n) => n < 7 ? part.toUpperCase() : part);
    if (p.length < 6 || p.length > 8 || !/^[1-8]$/.test(p[0]) || !/^[0-9A-F]{160}$/.test(p[3])) return null;
    const read = (text) => text.match(/../g).map((x) => parseInt(x, 16)), tiles = read(p[3]);
    let cells = tiles.map((t) => t >= 0x25 && t <= 0x2C ? WALL : [0xAE, 0xAF, 0xB0].includes(t) ? PIT : t);
    const solid = (n) => cells[n] === WALL || LEDGE[cells[n]];
    cells = cells.map((t, n) => LEDGE[t] ? n < WIDE || n >= 70 || n % WIDE === 0 || n % WIDE === 9 || solid(n - LEDGE[t][0] - LEDGE[t][1] * WIDE) ? WALL : t : t);
    const exits = {};
    let rules;
    try { rules = rulesFrom(p[6] || "", (p[7] || "").split("|")); } catch (e) { return null; }
    for (const e of p[2] ? p[2].split(",") : []) exits[e[0]] = {at: +e[1], only: e.endsWith("!")};
    return {id: Date.now().toString(36) + Math.floor(Math.random() * 1e6).toString(36), look: +p[0], trigger: p[1] === "-" ? null : p[1][0], shuts: p[1].slice(1).includes("D"), appears: p[1].slice(1).includes("C"), exits: exits,
        cells: raw ? read(raw) : cells, enemies: p[4] ? p[4].split(",").map((e) => [e.slice(0, 2), +e.slice(3)]) : [], name: p[5], rules: rules};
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
function paintRoom(canvas, r) {
    const g = canvas.getContext("2d"), put = (tile, x, y) => g.drawImage(R.sheet, R.col[tile] * 16, (r.look - 1) * 16, 16, 16, x * 16, y * 16, 16, 16);
    g.imageSmoothingEnabled = false;
    const dark = r.cells.includes(VEIL);  // (then no pit shows where it begins)
    tilesOf(r.cells).map((tile) => dark && [0xAE, 0xAF, 0xB0].includes(tile) ? PIT : tile).forEach((tile, n) => { if (hex(tile) in R.col) put(hex(tile), n % WIDE, Math.floor(n / WIDE)); });
    for (const [side, exit] of Object.entries(r.exits)) for (const [tile, dx, dy] of (exit.only ? SHUTTERS : DOORS)[side]) put(tile, ("NS".includes(side) ? exit.at : side === "E" ? 9 : 0) + dx, ("EW".includes(side) ? exit.at : side === "S" ? 7 : 0) + dy);
    const box = R.kit.box;
    for (const [id, cell] of r.enemies) if (R.enemy[id]) g.drawImage(R.pictures, R.enemy[id].n * box, 0, box, box, cell % WIDE * 16 - 12, Math.floor(cell / WIDE) * 16 - 12, box, box);
}
function thumb(code) {
    if (!R.thumbs[code]) {
        const canvas = document.createElement("canvas"), r = roomFrom(code);
        canvas.width = 160; canvas.height = 128;
        paintRoom(canvas, r);
        R.thumbs[code] = canvas.toDataURL();
    }
    return R.thumbs[code];
}
function drawBoard() {  // (after each draw: js/plando.js)
    const canvas = $("#board");
    if (!canvas || !R.kit) return;
    paintRoom(canvas, R.room);
    const g = canvas.getContext("2d"), bad = R.check && R.check.cells || [], frame = (cell, color, text) => {
        const x = cell % WIDE * 16, y = Math.floor(cell / WIDE) * 16;
        g.strokeStyle = color; g.lineWidth = 2;
        g.strokeRect(x + 1, y + 1, 14, 14);
        if (text) { g.fillStyle = color; g.fillRect(x, y, 7, 9); g.fillStyle = "#000"; g.font = "bold 9px sans-serif"; g.fillText(text, x + 1, y + 8); }
    };
    R.room.cells.forEach((tile, n) => {  // (only here: what the game does not show)
        if (tile !== VEIL && tile !== TRAPDOOR) return;
        g.strokeStyle = tile === VEIL ? "#81c784" : "#ff7043"; g.lineWidth = 1; g.setLineDash([2, 2]);
        g.strokeRect(n % WIDE * 16 + 2.5, Math.floor(n / WIDE) * 16 + 2.5, 11, 11);
        g.setLineDash([]);
    });
    const picked = R.pick && partOf(R.pick);
    if (picked) { picked.cells.forEach((cell, n) => frame(cell, "#4fc3f7", picked.kind === "Y" || R.pick[1] === "when" && "OP".includes(R.room.rules[R.pick[0]].when) ? String(n + 1) : "")); return; }
    for (const cell of bad) frame(cell, "#ff7043");
}

// ---- The pages
const ownCard = (attribute, code) => `<button ${attribute} class="kitroom" style="aspect-ratio:10/8" aria-label="${esc(title(roomFrom(code).name))}"><i class="kitpic" style="inset:0;${thumbStyle(code)}"></i><small>${esc(title(roomFrom(code).name))}</small></button>`;
const thumbStyle = (code) => `background-image:url(${thumb(code)});background-size:100% 100%;`;
const waitKit = () => { askRoomKit(); return `<div class="wait"><p>Getting the pieces</p><progress></progress></div>`; };

function roomsPage() {
    let html = `<button class="back" data-back="1">&lsaquo; World</button><p class="here">Your rooms</p>`;
    if (!R.kit) return html + waitKit();
    const list = library();
    html += `<p class="note">Draw rooms of your own and put them in the dungeons you build (Dungeon doors, Build this dungeon yourself). They stay here for your next plans.</p><div class="mix"><button class="go" data-room8="new">Draw a room</button><button data-room8="paste">Add one from text</button></div>`;
    return html + `<div class="kit big3">${list.map((x) => ownCard(`data-own="${x.id}"`, x.code)).join("")}</div>` + (list.length ? "" : `<p class="wait">No rooms yet.</p>`);
}
function toolButton(id, name, kind) {
    if (id[0] === "e") { kind = "e"; id = id.slice(1); }
    const on = R.tool === kind + id, sprite = kind ? `<i class="foe" style="background-position:${-R.enemy[id].n * 80 - 12}px -18px"></i>` :
        `<i class="tl" style="background-position:${R.col[id === "03" ? "21" : id === "01" ? "AE" : id] / (R.kit.tiles.length - 1) * 100}% ${(R.room.look - 1) / 7 * 100}%"></i>`;
    return `<button data-tool="${kind}${id}" class="${on ? "on" : ""}${kind && !canJoin(id) ? " none" : ""}">${sprite}${esc(name)}</button>`;
}
// Is there space for this enemy's pictures beside those of the others?
function canJoin(id) {
    const slots = {};
    for (const other of new Set([...R.room.enemies.map((e) => e[0]), id])) for (const [slot, sheets] of Object.entries(R.enemy[other].sheets)) slots[slot] = slots[slot] ? slots[slot].filter((s) => sheets.includes(s)) : sheets;
    return Object.values(slots).every((s) => s.length);
}
function drawPage() {
    if (!R.kit) return `<div class="wait">${waitKit()}</div>`;
    const r = R.room, chest = r.cells.includes(CHEST), needs = r.shuts || chest && r.appears, chip = (attribute, on, text) => `<button ${attribute} class="${on ? "on" : ""}">${text}</button>`;
    let html = `<button class="back" data-room8="done">&lsaquo; ${R.back === "kit" ? "Rooms" : "Your rooms"}</button><div class="roomname"><input id="roomname" maxlength="24" placeholder="Name of the room" value="${esc(title(r.name))}" autocomplete="off"></div>
        <div class="boardbox"><canvas id="board" width="160" height="128" aria-label="The room"></canvas>${R.pick ? `<div class="picking"><span>${esc(pickText())}</span><button class="go" data-pickdone="1">Done</button></div>` : ""}</div>` + verdict();
    html += `<div class="chips"><span>Looks like</span>${[1, 2, 3, 4, 5, 6, 7, 8].map((n) => chip(`data-look="${n}"`, r.look === n, "D" + n)).join("")}</div>`;
    html += `<div class="switch tools">${GROUPS.map(([id, name]) => chip(`data-group="${id}"`, R.group === id, name)).join("")}</div>`;
    const usable = (id) => { const looks = R.kit.looks[R.kit.groups[id]]; return !looks || looks.includes(r.look); };
    html += `<div class="grid toolgrid">` + (R.group === "enemies" ? R.kit.enemies.filter((e) => e.id !== HANDLE).map((e) => toolButton(e.id, e.name, "e")).join("") : TOOLS[R.group].filter(([id]) => usable(id)).map(([id, name]) => toolButton(id, name, "")).join("")) + "</div>";
    html += `<p class="hint">${R.group === "enemies" ? "Tap a square to put one there, or to take it off. Dim ones can't be with those in the room. Anti-Fairies, Sparks, Spike Traps and Beamos don't have to be beaten. The Floor filler is for your own rules." :
        (TOOL_HINTS[R.tool] ? TOOL_HINTS[R.tool] + " " : "") + "Tap the outer wall for an exit: open, only a way in, none."}</p>`;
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
// ---- Rules
const partOf = ([n, part]) => { const rule = R.room && R.room.rules[n]; return rule && (part === "when" ? rule : rule.does[part]); };
function pickText() {
    const [n, part] = R.pick, rule = R.room.rules[n];
    return part !== "when" ? (rule.does[part].kind === "Y" ? "Tap the way it goes, square by square" : "Tap the squares") : {B: "Tap where blocks have to go", U: "Tap where the buttons are", O: "Tap the buttons in their order", T: "Tap where the torches are", G: "Tap pots, cracked blocks or crystals", S: "Tap where the statue is", H: "Tap where the buttons are", P: "Tap the pads in their order", W: "Tap all the tiles", I: "Tap all the lamps", V: "Tap the pits to fill", Q: "Tap the squares with symbols", X: "Tap where the switches are", N: "Tap the upper wall where the handles are", J: "Tap where the gems are", A: "Tap where the stone is"}[rule.when];
}
const RULE_HINTS = {N: "Link needs the Power Bracelet, and pulls down.", J: "Link takes them by walking or sliding over them.", P: "They flash in this order until Link starts. The wrong one: from the start.", W: "Stepping on one twice: all turn back.", I: "Stepping on a lamp switches it and those beside it.",
    V: "Put a Floor filler (Enemies) beside the pits. Link pushes it, then steers it with the arrows.", Q: "A rolling block has to show the square's symbol on top.", H: "With blocks on them, or Link on one.", A: "He can read it again and again.", Z: "As Link comes in."};
function ruleCard(rule, n) {
    const choose = (what, list, now) => `<select data-choose="${what}">${list.map(([id, text]) => `<option value="${id}"${String(id) === String(now) ? " selected" : ""}>${esc(text)}</option>`).join("")}</select>`;
    const pick = (part, cells) => { const on = R.pick && R.pick[0] === n && String(R.pick[1]) === String(part); return `<button data-pick8="${n},${part}" class="${on ? "on" : ""}${cells.length ? "" : " todo8"}">${cells.length ? cells.length + (cells.length === 1 ? " square" : " squares") : "Pick squares"}</button>`; };
    const usable = ([id]) => { const looks = R.kit.looks[R.kit.groups[id]]; return !looks || looks.includes(R.room.look); };
    let html = `<div class="rule8"><div class="rulehead"><b>Rule ${n + 1}</b><button data-rule8="drop" data-n="${n}" aria-label="Delete rule ${n + 1}">Delete</button></div>
        <label>When</label><div class="line8">${choose(n + ",when", WHENS, rule.when)}${PLAIN.includes(rule.when) ? "" : pick("when", rule.cells)}</div>${RULE_HINTS[rule.when] ? `<p class="hint8">${RULE_HINTS[rule.when]}</p>` : ""}`;
    if (n) html += `<div class="line8">${choose(n + ",after", [[0, "At any time"], ...Array.from({length: n}, (_, k) => [k + 1, `Only after rule ${k + 1}`])], rule.after)}${rule.after ? choose(n + ",seconds", [[0, "No hurry"], ...[3, 5, 8, 10, 15, 20, 30, 45, 60, 90].concat([3, 5, 8, 10, 15, 20, 30, 45, 60, 90, 0].includes(rule.seconds) ? [] : [rule.seconds]).map((s) => [s, `Within ${s} seconds`])], rule.seconds) : ""}</div>`;
    html += "<label>Then</label>" + rule.does.map((d, k) => `<div class="line8"><span>${DOES.find(([id]) => id === d.kind)[1]}</span>${d.kind === "F" ? choose(`${n},${k}`, BECOMES.filter(usable), d.number) : d.kind === "E" ? choose(`${n},${k}`, R.kit.enemies.filter((e) => e.id !== "B1" && e.id !== HANDLE).map((e) => [e.id, e.name]), d.number) : d.kind === "M" ? `<textarea data-text8="${n},${k}" rows="2" maxlength="80" placeholder="What it says">${esc(d.text)}</textarea>` : ""}${d.cells ? pick(k, d.cells) : ""}<button data-rule8="undo" data-n="${n}" data-k="${k}" aria-label="Remove this">&times;</button></div>`).join("");
    const left = DOES.filter(([id]) => "FEM".includes(id) || !rule.does.some((d) => d.kind === id));
    return html + `<div class="line8">${choose(n + ",add", [["", rule.does.length ? "And..." : "Choose what happens"], ...left], "")}</div>
        <label class="check8"><input type="checkbox" data-trap8="${n}"${rule.trap ? " checked" : ""}> A trap: the room is solved without it</label></div>`;
}
document.addEventListener("change", (e) => {
    if (e.target.dataset && e.target.dataset.trap8 && W.page === "draw" && R.room) {
        const before = snapshot();
        R.room.rules[+e.target.dataset.trap8].trap = e.target.checked;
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
    const part = partOf(R.pick), cell = x + y * WIDE, r = R.room, rule = r.rules[R.pick[0]], n = part.cells.indexOf(cell), when = R.pick[1] === "when";
    if (when && rule.when === "N") {
        const there = r.enemies.some((e) => e[0] === HANDLE && e[1] === cell);
        if (n >= 0) part.cells.splice(n, 1);
        else if (part.cells.length < R.kit.cells && (there || putHandle(x))) part.cells.push(cell);
        return;
    }
    if (n >= 0) {
        part.cells.splice(n, 1);
        if (when && !"GVQJ".includes(rule.when) && PAINTS[rule.when].includes(r.cells[cell]) && !r.rules.some((other) => other.cells.includes(cell))) r.cells[cell] = FLOOR;
        return;
    }
    if (when && "SA".includes(rule.when)) { for (const old of part.cells) if (r.cells[old] === PAINTS[rule.when][0]) r.cells[old] = FLOOR; part.cells = []; }
    if (part.kind === "Y" && ![0x01, 0x06].includes(r.cells[cell])) r.cells[cell] = PIT;
    const most = when ? R.kit.many[rule.when] || R.kit.cells : R.kit.cells * 2;
    if (part.cells.length >= most) { W.refused = `That's the most squares: ${most}`; return; }
    part.cells.push(cell);
    if (when && !PAINTS[rule.when].includes(r.cells[cell]) && !(rule.when === "B" && [0x0D, 0x0F, 0x55].includes(r.cells[cell]))) {
        r.cells[cell] = rule.when === "J" && r.cells[cell] === ICE ? ICE_GEM : PAINTS[rule.when][0];
        r.enemies = r.enemies.filter((e) => e[1] !== cell);
    }
    else if (when && rule.when === "B" && [0x0D, 0x0F].includes(r.cells[cell])) r.cells[cell] = PAINTS.B[0];
}
// What was simple becomes a first rule
function toRules() {
    const r = R.room, when = {K: "K", T: "T", S: "S"}[r.trigger] || "B", find = (tile) => r.cells.map((t, n) => t === tile ? n : -1).filter((n) => n >= 0);
    if (!r.rules.length) r.rules = [{when: when, cells: when === "T" ? find(0xAB).slice(0, 8) : when === "S" ? find(0xC0).slice(0, 1) : [], after: 0, seconds: 0, does: [...(r.shuts || !r.appears ? [{kind: "D"}] : []), ...(r.appears && r.cells.includes(CHEST) ? [{kind: "C"}] : [])]}];
    r.trigger = "R";
}

const SIDE_NAMES = {N: "the top", E: "the right", S: "the bottom", W: "the left", chest: "the chest"};
function verdict() {
    const c = R.check;
    if (!c) return `<p class="note">Checking the room</p>`;
    if (c.problem) return `<div class="note todo"><b>${esc(c.problem)}.</b></div>`;
    const list = (sets) => sets.map((some) => some.length ? some.join(" and ") : "").join(" or "), lines = [];
    for (const [from, to, sets] of c.ways) {
        const way = `${SIDE_NAMES[from]} to ${SIDE_NAMES[to]}`;
        if (sets === null) lines.push(`From ${way} there is no way`);
        else if (sets.every((some) => some.length)) lines.push(`From ${way}: ${list(sets)}`);
    }
    for (const [side, exit] of Object.entries(R.room.exits)) if (exit.only) lines.push(`There is no way back out at ${SIDE_NAMES[side]}${R.room.shuts || R.room.trigger === "R" || R.room.appears && R.room.trigger ? " until he did what the room asks for" : ""}`);
    if (R.room.trigger && R.room.trigger !== "R" && c.solving.length && c.solving.length < 5) lines.push(`${{T: "The torches", S: "The statue", K: "The enemies"}[R.room.trigger]}: ${c.solving.join(" or ")}`);
    return `<div class="note good"><b>This room works.</b>${c.ways.some(([, , sets]) => !sets || sets.every((some) => some.length)) ? "" : " Link needs nothing to get through."}${lines.length ? `<ul>${lines.map((line) => `<li>${esc(line)}</li>`).join("")}</ul>` : ""}</div>`;
}
function roomState() {
    if (W.page === "rooms") { const n = library().length; return ["", `${n} room${n === 1 ? "" : "s"}`, "Kept for all your plans"]; }
    const c = R.check;
    return !c ? ["", "Checking the room", "One moment"] : c.problem ? ["warn", "Not ready yet", c.problem] : ["good", "This room works", "It is kept as you draw"];
}

// ---- Changes
function openRoom(r, back) { R.room = r; R.pick = null; R.back = back; R.check = null; R.history = []; R.askedOf = ""; W.page = "draw"; window.scrollTo(0, 0); askRoom(); }
function roomChanged(before) {
    if (before) { R.history.push(before); if (R.history.length > 100) R.history.shift(); }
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
    const side = y === 0 ? "N" : y === HIGH - 1 ? "S" : x === 0 ? "W" : "E", flat = "NS".includes(side), n = flat ? x : y, r = R.room, exit = r.exits[side];
    if (flat ? x === 0 || x === 9 : false) return;
    if (flat && r.cells[x + y * WIDE] === LEVER) { r.cells[x + y * WIDE] = WALL; return; }
    if (exit && (n === exit.at || n === exit.at + 1)) { if (exit.only) delete r.exits[side]; else exit.only = true; return; }
    const most = flat ? 7 : 5, at = Math.abs(n - USUAL[side] - .5) < 2 ? USUAL[side] : Math.max(1, Math.min(most, n));
    r.exits[side] = {at: at, only: exit ? exit.only : false};
    if (side === "N") for (const cell of [at, at + 1]) {
        if (r.cells[cell] === LEVER) r.cells[cell] = WALL;
        r.enemies = r.enemies.filter((e) => e[0] !== HANDLE || e[1] !== cell);
    }
}
// A handle in the upper wall, or none there any more
function putHandle(x) {
    const r = R.room, n = r.enemies.findIndex((e) => e[0] === HANDLE && e[1] === x);
    if (n >= 0) { r.enemies.splice(n, 1); return false; }
    if (r.exits.N && (x === r.exits.N.at || x === r.exits.N.at + 1)) { W.refused = "An exit is there"; return false; }
    if (r.enemies.length >= R.kit.most) { W.refused = `A room can have ${R.kit.most} enemies and handles.`; return false; }
    if (r.cells[x] === LEVER) r.cells[x] = WALL;
    r.enemies.push([HANDLE, x]);
    return true;
}
function paint(x, y, first) {
    const r = R.room, cell = x + y * WIDE, s = R.stroke;
    if (R.tool === "e" + HANDLE) { if (first) W.refused = "A handle goes in the upper wall"; return; }
    if (R.tool[0] === "e") {
        if (!first) return;
        const id = R.tool.slice(1), n = r.enemies.findIndex((e) => e[1] === cell);
        if (n >= 0) { const same = r.enemies[n][0] === id; r.enemies.splice(n, 1); if (same) return; }
        if (SOLID.has(r.cells[cell])) r.cells[cell] = FLOOR;
        if (r.enemies.length < R.kit.most) r.enemies.push([id, cell]); else W.refused = `A room can have ${R.kit.most} enemies.`;
        return;
    }
    const tile = parseInt(R.tool, 16);
    if (first && tile === ROLLS[0] && ROLLS.includes(r.cells[cell])) {  // (it turns, and after all six it goes)
        const next = ROLLS.indexOf(r.cells[cell]) + 1;
        r.cells[cell] = s.tile = ROLLS[next] || FLOOR;
        return;
    }
    if (first && tile === GEM && r.cells[cell] === ICE_GEM) { r.cells[cell] = s.tile = ICE; return; }
    if (first) s.tile = tile !== FLOOR && r.cells[cell] === tile ? FLOOR : tile;  // (the same once more: off)
    if (s.tile === CHEST) { if (!first) return; r.cells = r.cells.map((t) => t === CHEST ? FLOOR : t); }
    if (tile === LEVER) {  // (one, on a wall)
        if (!first) return;
        const was = r.cells[cell] === LEVER, wall = was || r.cells[cell] === WALL;
        if (!wall || y === 0 && r.exits.N && (x === r.exits.N.at || x === r.exits.N.at + 1)) { W.refused = "The lever goes on a wall with floor below it"; return; }
        r.cells = r.cells.map((t) => t === LEVER ? WALL : t);
        if (!was) r.cells[cell] = LEVER;
        return;
    }
    r.cells[cell] = s.tile === GEM && r.cells[cell] === ICE ? ICE_GEM : s.tile;
    if (SOLID.has(s.tile)) r.enemies = r.enemies.filter((e) => e[1] !== cell);
}
document.addEventListener("pointerdown", (e) => {
    if (e.target.id !== "board" || W.busy || !R.kit) return;
    const at = squareAt(e);
    if (!at) return;
    e.preventDefault();
    if (document.activeElement) document.activeElement.blur();
    W.refused = "";
    const [x, y] = at, edge = x === 0 || y === 0 || x === WIDE - 1 || y === HIGH - 1;
    R.stroke = {before: snapshot(), edge: edge || !!R.pick, last: at};
    const upper = y === 0 && x > 0 && x < WIDE - 1, pulls = R.pick && R.pick[1] === "when" && R.room.rules[R.pick[0]].when === "N";
    if (R.pick) { if (pulls ? upper : !edge) pickSquare(x, y); }
    else if (upper && R.tool === "e" + HANDLE) putHandle(x);
    else if (edge && !(R.tool === "C3" && y === 0 && x > 0 && x < WIDE - 1)) tapEdge(x, y);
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
        if (x > 0 && y > 0 && x < WIDE - 1 && y < HIGH - 1) paint(x, y, false);
    }
    R.stroke.last = at;
    drawBoard();
});
for (const kind of ["pointerup", "pointercancel"]) document.addEventListener(kind, () => {
    if (!R.stroke) return;
    const before = R.stroke.before;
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
    if (d.room8 === "paste") { W.pick = ["paste"]; return true; }
    if (d.room8 === "add") {
        const room = roomFrom($("#roomtext").value);
        if (!room) { W.wrong = "That is not a room."; return true; }
        W.pick = null; R.room = room; keepRoom(); R.room = null;
        return true;
    }
    if (d.room8 === "copytext") { const box = $("#roomtext"); box.select(); if (navigator.clipboard) navigator.clipboard.writeText(box.value).catch(() => document.execCommand("copy")); else document.execCommand("copy"); R.copied = true; return true; }
    if (W.page !== "draw" || !r) return false;
    if (d.room8 === "done") { W.page = R.back; R.room = null; window.scrollTo(0, 0); return true; }
    if (d.pickdone) { R.pick = null; return true; }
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
    if (d.room8 === "share") { R.copied = false; W.pick = ["share"]; return true; }
    if (d.room8 === "delete") { W.pick = ["drop"]; return true; }
    if (d.room8 === "drop") { W.pick = null; keep(library().filter((x) => x.id !== r.id)); W.page = R.back; R.room = null; return true; }
    if (d.room8 === "twin") { const twin = roomFrom(codeOf(r), r.cells.map(hex).join("")); twin.name = (r.name + " 2").slice(0, 24); openRoom(twin, R.back); keepRoom(); return true; }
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
    roomChanged();
    draw();
    return true;
}
function roomSheet() {
    if (W.pick[0] === "drop") return `<p class="warning">It will be gone from your rooms. Plans that have it keep it.</p><div class="answers"><button data-close="1">Keep it</button><button class="go" data-room8="drop">Delete it</button></div>`;
    if (W.pick[0] === "paste") return `<textarea id="roomtext" rows="5" placeholder="The room's text"></textarea>${W.wrong ? `<p class="wrongtext">${esc(W.wrong)}</p>` : ""}<div class="answers"><button data-close="1">Cancel</button><button class="go" data-room8="add">Add it</button></div>`;
    return `<p class="warning">Send this text to someone. They add it under Your rooms.</p><textarea id="roomtext" rows="5" readonly>${esc(codeOf(R.room))}</textarea><div class="answers"><button data-close="1">Close</button><button class="go" data-room8="copytext">${R.copied ? "Copied" : "Copy it"}</button></div>`;
}
