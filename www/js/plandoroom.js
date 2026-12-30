"use strict";
// The room builder of the plando maker (js/plandoworld.js, World > Your rooms, and the rooms of js/plandobuild.js): rooms that somebody draws.
// They are kept in the browser, for every plan. roomdraw.py says what a room can have, and what Link needs in it. In a plan they are text (codeOf).

const R = {kit: null, asked: false, sheet: null, pictures: null, col: {}, enemy: {}, room: null, tool: "0D", group: "floor", back: "rooms", check: null, askedOf: "", timer: null,
    history: [], stroke: null, thumbs: {}, copied: false};
const WIDE = 10, HIGH = 8, WALL = 0x03, PIT = 0x01, FLOOR = 0x0D, CHEST = 0xA0, LEDGE = {0x21: [0, 1], 0x22: [0, -1], 0x23: [1, 0], 0x24: [-1, 0]};
const SOLID = new Set([WALL, 0x21, 0x22, 0x23, 0x24, CHEST]);  // no enemy there
const TOOLS = {
    floor: [["0D", "Floor"], ["0F", "Other floor"], ["DF", "Crumbling floor"], ["01", "Pit"], ["0E", "Deep water"], ["1B", "Shallow water"], ["06", "Lava"], ["D4", "Spikes"], ["CF", "Belt down"], ["D0", "Belt up"], ["D1", "Belt right"], ["D2", "Belt left"]],
    walls: [["03", "Wall"], ["21", "Ledge down"], ["22", "Ledge up"], ["23", "Ledge right"], ["24", "Ledge left"]],
    things: [["A0", "Chest"], ["20", "Pot"], ["A6", "Block"], ["A7", "Block to push"], ["A9", "Cracked block"], ["4F", "Crystal"], ["AC", "Torch"], ["AB", "Unlit torch"], ["C0", "Statue"]]};
const GROUPS = [["floor", "Floor"], ["walls", "Walls"], ["things", "Things"], ["enemies", "Enemies"]];
const TOOL_HINTS = {"03": "Walls get their corners by themselves.", "21": "Link can jump down a ledge, but not back up.", "22": "Link can jump down a ledge, but not back up.", "23": "Link can jump down a ledge, but not back up.",
    "24": "Link can jump down a ledge, but not back up.", "A0": "One chest a room. Link opens it from below.", "20": "The Power Bracelet lifts pots.", "A9": "A bomb breaks it.", "4F": "Only the Pegasus Boots break it.",
    "AB": "Unlit torches make the room dark. Magic powder lights them.", "C0": "It can want an arrow in its eye (see below).", "A7": "Pushing one can open the doors or bring the chest (see below).", "0E": "Link needs the Flippers.",
    "DF": "It breaks away once Link stood on it.", "01": "Roc's Feather jumps over one square, with the Pegasus Boots over three.", "D4": "They hurt."};
const TRIGGERS = [["K", "beats all enemies"], ["P", "pushes a block"], ["T", "lights two torches"], ["S", "shoots a statue's eye"]];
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
    const at = (x, y) => cells[x + y * WIDE], floor = (x, y) => x >= 0 && y >= 0 && x < WIDE && y < HIGH && at(x, y) !== WALL && !LEDGE[at(x, y)];
    return cells.map((tile, n) => {
        const x = n % WIDE, y = Math.floor(n / WIDE);
        if (tile === PIT) {
            const up = y > 0 && at(x, y - 1) === PIT, down = y < HIGH - 1 && at(x, y + 1) === PIT;
            return up && down ? 0x01 : down ? 0xAF : up ? 0xB0 : 0xAE;
        }
        if (tile !== WALL) return tile;
        const [n_, s, w, e] = [floor(x, y - 1), floor(x, y + 1), floor(x - 1, y), floor(x + 1, y)], key = (n_ ? "n" : "") + (s ? "s" : "") + (w ? "w" : "") + (e ? "e" : "");
        if (key) return {s: 0x21, n: 0x22, e: 0x23, w: 0x24, se: 0x29, sw: 0x2A, ne: 0x2B, nw: 0x2C}[key] || (x % 9 && y % 7 ? 0xA6 : WALL);  // (too thin for a wall: a block)
        return floor(x + 1, y + 1) ? 0x25 : floor(x - 1, y + 1) ? 0x26 : floor(x + 1, y - 1) ? 0x27 : floor(x - 1, y - 1) ? 0x28 : WALL;
    });
}
function codeOf(r) {
    const event = r.trigger && (r.shuts || r.appears && r.cells.includes(CHEST)) ? r.trigger + (r.shuts ? "D" : "") + (r.appears && r.cells.includes(CHEST) ? "C" : "") : "-";
    return [r.look, event, [..."NESW"].filter((s) => r.exits[s]).map((s) => s + r.exits[s].at + (r.exits[s].only ? "!" : "")).join(), tilesOf(r.cells).map(hex).join(""),
        r.enemies.map(([id, cell]) => `${id}.${cell}`).join(), r.name.trim() || "ROOM"].join("/");
}
function roomFrom(code, raw) {
    const p = code.trim().toUpperCase().split("/");
    if (p.length !== 6 || !/^[1-8]$/.test(p[0]) || !/^[0-9A-F]{160}$/.test(p[3])) return null;
    const read = (text) => text.match(/../g).map((x) => parseInt(x, 16)), tiles = read(p[3]);
    let cells = tiles.map((t) => t >= 0x25 && t <= 0x2C ? WALL : [0xAE, 0xAF, 0xB0].includes(t) ? PIT : t);
    const solid = (n) => cells[n] === WALL || LEDGE[cells[n]];
    cells = cells.map((t, n) => LEDGE[t] ? n < WIDE || n >= 70 || n % WIDE === 0 || n % WIDE === 9 || solid(n - LEDGE[t][0] - LEDGE[t][1] * WIDE) ? WALL : t : t);
    const exits = {};
    for (const e of p[2] ? p[2].split(",") : []) exits[e[0]] = {at: +e[1], only: e.endsWith("!")};
    return {id: Date.now().toString(36) + Math.floor(Math.random() * 1e6).toString(36), look: +p[0], trigger: p[1] === "-" ? null : p[1][0], shuts: p[1].slice(1).includes("D"), appears: p[1].slice(1).includes("C"), exits: exits,
        cells: raw ? read(raw) : cells, enemies: p[4] ? p[4].split(",").map((e) => [e.slice(0, 2), +e.slice(3)]) : [], name: p[5]};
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
    tilesOf(r.cells).forEach((tile, n) => { if (hex(tile) in R.col) put(hex(tile), n % WIDE, Math.floor(n / WIDE)); });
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
    const g = canvas.getContext("2d"), bad = R.check && R.check.cells || [];
    g.strokeStyle = "#ff7043"; g.lineWidth = 2;
    for (const cell of bad) g.strokeRect(cell % WIDE * 16 + 1, Math.floor(cell / WIDE) * 16 + 1, 14, 14);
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
        <canvas id="board" width="160" height="128" aria-label="The room"></canvas>` + verdict();
    html += `<div class="chips"><span>Looks like</span>${[1, 2, 3, 4, 5, 6, 7, 8].map((n) => chip(`data-look="${n}"`, r.look === n, "D" + n)).join("")}</div>`;
    html += `<div class="switch tools">${GROUPS.map(([id, name]) => chip(`data-group="${id}"`, R.group === id, name)).join("")}</div>`;
    const usable = (id) => { const looks = R.kit.looks[R.kit.groups[id]]; return !looks || looks.includes(r.look); };
    html += `<div class="grid toolgrid">` + (R.group === "enemies" ? R.kit.enemies.map((e) => toolButton(e.id, e.name, "e")).join("") : TOOLS[R.group].filter(([id]) => usable(id)).map(([id, name]) => toolButton(id, name, "")).join("")) + "</div>";
    html += `<p class="hint">${R.group === "enemies" ? "Tap a square to put one there, or to take it off. Dim ones can't be with those in the room. Anti-Fairies, Sparks, Spike Traps and Beamos don't have to be beaten." :
        (TOOL_HINTS[R.tool] ? TOOL_HINTS[R.tool] + " " : "") + "Tap the outer wall for an exit: open, only a way in, none."}</p>`;
    html += `<p class="here">What happens here</p><div class="switch"><button data-shuts="0" class="${r.shuts ? "" : "on"}">Doors stay open</button><button data-shuts="1" class="${r.shuts ? "on" : ""}">Doors shut</button></div>`;
    if (chest) html += `<div class="switch"><button data-appears="0" class="${r.appears ? "" : "on"}">Chest is there</button><button data-appears="1" class="${r.appears ? "on" : ""}">Chest appears</button></div>`;
    if (needs) html += `<p class="hint">${r.shuts && chest && r.appears ? "The doors open and the chest appears" : r.shuts ? "The doors open" : "The chest appears"} once Link&hellip;</p><div class="kinds two">` +
        TRIGGERS.map(([id, text]) => `<button data-trigger="${id}" class="${r.trigger === id ? "on" : ""}">${text}</button>`).join("") + "</div>";
    html += `<div class="mix"><button data-room8="share">Share as text</button><button data-room8="twin">Copy</button><button data-room8="delete">Delete</button></div>`;
    if (inPlan()) html += `<div class="note todo">This room is in your plan as it was before.<div class="mix flushmix"><button data-room8="update">Use the new one there</button></div></div>`;
    return html;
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
    for (const [side, exit] of Object.entries(R.room.exits)) if (exit.only) lines.push(`There is no way back out at ${SIDE_NAMES[side]}${R.room.shuts || R.room.appears && R.room.trigger ? " until he did what the room asks for" : ""}`);
    if (R.room.trigger && c.solving.length && c.solving.length < 5) lines.push(`${{T: "The torches", S: "The statue", K: "The enemies"}[R.room.trigger]}: ${c.solving.join(" or ")}`);
    return `<div class="note good"><b>This room works.</b>${c.ways.some(([, , sets]) => !sets || sets.every((some) => some.length)) ? "" : " Link needs nothing to get through."}${lines.length ? `<ul>${lines.map((line) => `<li>${esc(line)}</li>`).join("")}</ul>` : ""}</div>`;
}
function roomState() {
    if (W.page === "rooms") { const n = library().length; return ["", `${n} room${n === 1 ? "" : "s"}`, "Kept for all your plans"]; }
    const c = R.check;
    return !c ? ["", "Checking the room", "One moment"] : c.problem ? ["warn", "Not ready yet", c.problem] : ["good", "This room works", "It is kept as you draw"];
}

// ---- Changes
function openRoom(r, back) { R.room = r; R.back = back; R.check = null; R.history = []; R.askedOf = ""; W.page = "draw"; window.scrollTo(0, 0); askRoom(); }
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
    if (!R.stroke && document.activeElement !== $("#roomname")) draw(); else drawBoard();
}
const inPlan = () => { const placed = placedOf(R.room.id); return !!placed && placed !== codeOf(R.room) && Object.values(some("drawings")).includes(placed); };

function squareAt(e) {
    const box = $("#board").getBoundingClientRect(), x = Math.floor((e.clientX - box.left) / box.width * WIDE), y = Math.floor((e.clientY - box.top) / box.height * HIGH);
    return x >= 0 && y >= 0 && x < WIDE && y < HIGH ? [x, y] : null;
}
function tapEdge(x, y) {
    const side = y === 0 ? "N" : y === HIGH - 1 ? "S" : x === 0 ? "W" : "E", flat = "NS".includes(side), n = flat ? x : y, r = R.room, exit = r.exits[side];
    if (flat ? x === 0 || x === 9 : false) return;
    if (exit && (n === exit.at || n === exit.at + 1)) { if (exit.only) delete r.exits[side]; else exit.only = true; return; }
    const most = flat ? 7 : 5, at = Math.abs(n - USUAL[side] - .5) < 2 ? USUAL[side] : Math.max(1, Math.min(most, n));
    r.exits[side] = {at: at, only: exit ? exit.only : false};
}
function paint(x, y, first) {
    const r = R.room, cell = x + y * WIDE, s = R.stroke;
    if (R.tool[0] === "e") {
        if (!first) return;
        const id = R.tool.slice(1), n = r.enemies.findIndex((e) => e[1] === cell);
        if (n >= 0) { const same = r.enemies[n][0] === id; r.enemies.splice(n, 1); if (same) return; }
        if (SOLID.has(r.cells[cell])) r.cells[cell] = FLOOR;
        if (r.enemies.length < R.kit.most) r.enemies.push([id, cell]); else W.refused = `A room can have ${R.kit.most} enemies.`;
        return;
    }
    const tile = parseInt(R.tool, 16);
    if (first) s.tile = tile !== FLOOR && r.cells[cell] === tile ? FLOOR : tile;  // (the same once more: off)
    if (s.tile === CHEST) { if (!first) return; r.cells = r.cells.map((t) => t === CHEST ? FLOOR : t); }
    r.cells[cell] = s.tile;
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
    R.stroke = {before: snapshot(), edge: edge, last: at};
    if (edge) tapEdge(x, y); else paint(x, y, true);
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
    roomChanged();
    draw();
    return true;
}
function roomSheet() {
    if (W.pick[0] === "drop") return `<p class="warning">It will be gone from your rooms. Plans that have it keep it.</p><div class="answers"><button data-close="1">Keep it</button><button class="go" data-room8="drop">Delete it</button></div>`;
    if (W.pick[0] === "paste") return `<textarea id="roomtext" rows="5" placeholder="The room's text"></textarea>${W.wrong ? `<p class="wrongtext">${esc(W.wrong)}</p>` : ""}<div class="answers"><button data-close="1">Cancel</button><button class="go" data-room8="add">Add it</button></div>`;
    return `<p class="warning">Send this text to someone. They add it under Your rooms.</p><textarea id="roomtext" rows="5" readonly>${esc(codeOf(R.room))}</textarea><div class="answers"><button data-close="1">Close</button><button class="go" data-room8="copytext">${R.copied ? "Copied" : "Copy it"}</button></div>`;
}
