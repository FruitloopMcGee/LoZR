"use strict";
// The dungeon builder of the plando maker (js/plandoworld.js, World > Dungeon doors): a blank map, and all rooms by their exits.
// plandoMaker.py kit has the rooms. Some can be there again, as a copy: "136+1" (ownrooms.py). A dungeon is a draft here until "Use this dungeon" puts it in the plan.

const B = {kit: null, kitOf: "", dungeon: null, cells: {}, drafts: {}, history: [], at: null, joins: true, hold: null, picked: null, bad: [], wait: "",
    drawn: {}, exits: 0, sides: new Set(), stairs: false, byDungeon: false, open: new Set()};
const SIDES = {N: [0, -1], E: [1, 0], S: [0, 1], W: [-1, 0]}, ARROWS = {N: "&uarr;", E: "&rarr;", S: "&darr;", W: "&larr;"}, BACK = {N: "S", S: "N", E: "W", W: "E"};
const FIRST_SHOWN = 8;
let piece = {}, ofRoom = {}, sheetAt = {};

// ---- Copies
const like = (room) => room.split("+")[0];
const drawnAs = (room) => room.split(/[.+]/)[0], whole = (room) => room.replace(/\.\d+/, "");  // (R2.3+1: the third screen of a copy of the big room R2)
const partNumber = (room) => +(room.match(/\.(\d+)/) || [0, 1])[1] - 1;
// A drawn room as a piece: all its screens
function drawnShape(code, id) {
    const r = roomFrom(code), size = sizeOf(r), [base, copy] = id.split("+"), name = (n) => base + (r.screens.length > 1 ? "." + (n + 1) : "") + (copy ? "+" + copy : "");
    const doors = r.screens.map((_, n) => Object.fromEntries(Object.entries(r.exits).filter(([key]) => exitOf(key)[0] === n).map(([key, exit]) => [exitOf(key)[1], exit.at])));
    const only = r.screens.map((_, n) => Object.entries(r.exits).filter(([key, exit]) => exitOf(key)[0] === n && exit.only).map(([key]) => exitOf(key)[1]).join(""));
    return {id: id, drawn: code, rooms: r.screens.map((s, n) => [name(n), s.x - r.screens[0].x, s.y - r.screens[0].y, doors[n], only[n]]),
        doors: r.screens.flatMap((s, n) => Object.entries(doors[n]).map(([side, at]) => [side, at, s.x - r.screens[0].x, s.y - r.screens[0].y])), sides: [..."NESW"].filter((side) => doors.some((d) => side in d)).join(""),
        names: [title(r.name)], home: r.look, stairs: 0, spot: false, stays: null, part: null, free: r.cells.includes(CHEST) ? 1 : 0, locks: 0, copy: true,
        left: size.left - r.screens[0].x, top: size.top - r.screens[0].y, wide: size.wide, high: size.high};
}
// The piece of a room, a copy's too
function pieceOf(room) {
    if (!ofRoom[room] && room[0] === "R") {  // (somebody drew it: js/plandoroom.js)
        const id = whole(room), p = piece[id] = drawnShape(B.drawn[drawnAs(room)], id);
        ofRoom[id] = p;
        for (const [one] of p.rooms) ofRoom[one] = p;
    }
    else if (!ofRoom[room] && room.includes("+")) {
        const p = ofRoom[like(room)];
        ofRoom[room] = piece[room] = Object.assign({}, p, {id: room, of: p, rooms: [[room, ...p.rooms[0].slice(1)]], names: [], stairs: 0, spot: false, stays: null, part: null, free: 0, locks: 0});
    }
    return ofRoom[room];
}
const usedRooms = () => new Set([some("rooms"), B.cells, ...Object.values(B.drafts)].flatMap((rooms) => Object.values(rooms || {})));
// The next copy of it that no dungeon has yet
function copyOf(p) {
    const used = usedRooms(), base = like(p.id), big = p.rooms.length > 1 ? ".1" : "";
    let n = 1;
    while (used.has(`${base}${big}+${n}`)) n++;
    return pieceOf(`${base}+${n}`);
}
// A drawn room as a piece. Its name in the plan is R1, R2...
function drawnPiece(code) {
    let id = Object.keys(B.drawn).find((x) => B.drawn[x] === code), n = 1;
    if (!id) {
        while (`R${n}` in B.drawn) n++;
        id = `R${n}`;
        B.drawn[id] = code;
    }
    return usedRooms().has(pieceOf(id).rooms[0][0]) ? copyOf(pieceOf(id)) : pieceOf(id);
}

// ---- The worker's answers
function builderAsk(type, more) { worker.postMessage(Object.assign({type: type, id: changes}, more)); }
function openBuilder(n) {
    const own = Object.entries(some("rooms")).filter(([name]) => name[1] === String(n));
    Object.assign(B.drawn, some("drawings"));
    for (const id of Object.keys(ofRoom)) if (id[0] === "R" && ofRoom[id].drawn !== B.drawn[drawnAs(id)]) { delete ofRoom[id]; delete piece[id]; }
    askRoomKit();
    B.dungeon = n; B.history = []; B.hold = B.picked = B.at = null; B.bad = []; B.wait = "";
    B.cells = own.length ? Object.fromEntries(own.map(([name, room]) => [name.slice(3), room])) : B.drafts[n] || null;
    W.page = "build"; window.scrollTo(0, 0);
    if (B.kit && B.kitOf === D.choices.crossed.join()) return blankIfNew();
    B.kit = null; B.kitOf = D.choices.crossed.join();
    builderAsk("plandoKit", {});
}
function kitCame(d) {
    if (!d.result) { W.refused = "The rooms could not be listed: " + d.message; W.page = "doors"; return draw(); }
    B.kit = d.result; piece = {}; ofRoom = {}; sheetAt = {};
    B.kit.order.forEach((room, n) => { sheetAt[room] = n; });
    for (const p of B.kit.pieces) {
        piece[p.id] = p;
        p.doors = [];
        for (const [room, x, y, doors] of p.rooms) { ofRoom[room] = p; for (const side of "NESW") if (side in doors) p.doors.push([side, doors[side], x, y]); }
        p.sides = [..."NESW"].filter((s) => p.doors.some((d) => d[0] === s)).join("");
        const xs = p.rooms.map((r) => r[1]), ys = p.rooms.map((r) => r[2]);
        p.left = Math.min(...xs); p.top = Math.min(...ys); p.wide = Math.max(...xs) - p.left + 1; p.high = Math.max(...ys) - p.top + 1;
    }
    const bin = atob(B.kit.sheet), bytes = new Uint8Array(bin.length);
    for (let n = 0; n < bin.length; n++) bytes[n] = bin.charCodeAt(n);
    document.documentElement.style.setProperty("--kit", `url(${URL.createObjectURL(new Blob([bytes], {type: "image/png"}))})`);
    document.documentElement.style.setProperty("--kitsize", `${B.kit.cols * 100}% ${Math.ceil(B.kit.order.length / B.kit.cols) * 100}%`);
    delete B.kit.sheet;
    blankIfNew();
    draw();
}
function blankIfNew() {
    if (!B.cells) { B.cells = {}; const p = B.kit.pieces.find((x) => x.entrance && x.stays === B.dungeon); putAt(p, 3 - (p.wide > 4 ? 1 : 0), 7, B.cells); }
}
function roomsCame(d) {
    B.wait = "";
    const r = d.result || {error: "Something went wrong: " + d.message};
    if (d.dungeon !== B.dungeon) return draw();
    if (r.error) { W.refused = r.error; B.bad = r.rooms || []; return draw(); }
    draft(Object.fromEntries(Object.entries(r.cells).map(([name, room]) => [name.slice(3), room])));
    draw();
}

// ---- The draft
function draft(cells) {
    B.history.push(JSON.stringify(B.cells));
    B.cells = B.drafts[B.dungeon] = cells;
    B.bad = []; B.hold = B.picked = null;
}
const key = (x, y) => `${x}${y}`, inside = (x, y) => x >= 0 && y >= 0 && x < 8 && y < 8 && !(x === 7 && y === 7);  // (the last square is none in the game)
const anchor = (p, cells) => { const at = Object.keys(cells).find((k) => cells[k] === p.id); return at ? [+at[0], +at[1]] : null; };
function without(p, cells) { return Object.fromEntries(Object.entries(cells).filter(([, room]) => pieceOf(room) !== p)); }
function putAt(p, x, y, cells) { for (const [room, dx, dy] of p.rooms) cells[key(x + dx, y + dy)] = room; }
function canBe(p, x, y, cells) {
    return p.rooms.every(([, dx, dy]) => inside(x + dx, y + dy) && !(key(x + dx, y + dy) in cells)) && (!p.entrance || p.rooms.every(([room, , dy]) => room !== p.id || y + dy === 7) && y + p.top + p.high === 8);
}
const roomIn = (room) => pieceOf(room).rooms.find((x) => x[0] === room);
function doorsOf(room) { return roomIn(room)[3]; }
// Do they join there? Two exits that both only lead in don't: that is a wall (crossed.py _joints)
const meet = (r, side, other) => !!other && doorsOf(other)[BACK[side]] === r[3][side] && !((r[4] || "").includes(side) && (roomIn(other)[4] || "").includes(BACK[side]));
// How many of its exits meet one of the others there
function joints(p, x, y, cells) {
    let n = 0;
    for (const r of p.rooms) for (const side of Object.keys(r[3])) if (meet(r, side, cells[key(x + r[1] + SIDES[side][0], y + r[2] + SIDES[side][1])])) n++;
    return n;
}
// Where the piece can go so that one of its rooms is on this square: [x, y, joints], the best
function placeOn(p, x, y, cells) {
    let best = null;
    for (const [, dx, dy] of p.rooms) if (canBe(p, x - dx, y - dy, cells)) {
        const n = joints(p, x - dx, y - dy, cells);
        if (!best || n > best[2]) best = [x - dx, y - dy, n];
    }
    return best;
}
function openExits(cells) {  // [the square they lead to]
    const found = new Set();
    for (const [at, room] of Object.entries(cells)) for (const side of Object.keys(doorsOf(room))) {
        const x = +at[0] + SIDES[side][0], y = +at[1] + SIDES[side][1];
        if (inside(x, y) && !(key(x, y) in cells)) found.add(key(x, y));
    }
    return found;
}
const elsewhere = () => new Set(Object.entries(some("rooms")).filter(([name]) => name[1] !== String(B.dungeon)).map(([, room]) => pieceOf(room)));
const herePieces = () => new Set(Object.values(B.cells).map(pieceOf));
const label = (p) => p.of ? "a copy of " + (p.of.names.length ? p.of.names.join(", ") : `a room of D${p.home}`) : p.names.length ? p.names.join(", ") : `a room of D${p.home}`;

// What is missing, as far as it shows here. The randomizer has the last word (doorrando.checkBuilds)
function problems() {
    const here = herePieces(), list = [], free = [...here].reduce((n, p) => n + p.free, 0), locks = B.kit.keys ? [...here].reduce((n, p) => n + p.locks, 0) : 0;
    const absent = B.kit.pieces.filter((p) => !here.has(p) && (p.stays === B.dungeon || p.part !== null && [...here].some((q) => q.part === p.part)));
    if (absent.length) list.push([absent.length === 1 ? "One more room has to be in here" : absent.length + " more rooms have to be in here", absent]);
    const stairs = [...here].reduce((n, p) => n + p.stairs, 0);
    if (stairs % 2) list.push([`One more room with stairs is needed. Stairs come in pairs, and there are ${stairs}`]);
    if (free < B.kit.own + locks) list.push([`More places for items are needed: ${free} of ${B.kit.own + locks}, for its map, compass and keys`]);
    const group = new Map([...here].map((p) => [p, p])), of = (p) => { while (group.get(p) !== p) p = group.get(p); return p; };
    for (const [at, room] of Object.entries(B.cells)) for (const [side, place] of Object.entries(doorsOf(room))) {
        const other = B.cells[key(+at[0] + SIDES[side][0], +at[1] + SIDES[side][1])];
        if (meet(roomIn(room), side, other)) group.set(of(pieceOf(room)), of(pieceOf(other)));
    }
    const lost = [...here].filter((p) => ![...here].some((q) => of(q) === of(p) && (q.spot || q.entrance)));
    if (lost.length) list.push([(lost.length === 1 ? "A room" : lost.length + " rooms") + " can't be reached: no exit leads there, and there is no place for stairs", null, lost]);
    return list;
}

// ---- What is shown
const tile = (room) => { if (room[0] === "R") return R.kit ? thumbStyle(pieceOf(room).drawn, partNumber(room)) : "background:#444"; const n = sheetAt[like(room)], cols = B.kit.cols, rows = Math.ceil(B.kit.order.length / cols); return `background-position:${n % cols / (cols - 1) * 100}% ${rows > 1 ? Math.floor(n / cols) / (rows - 1) * 100 : 0}%`; };
function pieceCard(p, copy) {
    const w = 100 / p.wide, h = 100 / p.high;
    const marks = p.doors.map(([side, at, dx, dy]) => mark(side, at, dx - p.left, dy - p.top, p.wide, p.high, "")).join("");
    return `<button data-piece="${p.id}"${copy === true ? ` data-copy="1"` : ""} class="kitroom" style="aspect-ratio:${p.wide * 10}/${p.high * 8}" aria-label="${copy === true ? "A copy of " : ""}${esc(label(p))}">` +
        p.rooms.map(([room, dx, dy]) => `<i class="kitpic" style="left:${(dx - p.left) * w}%;top:${(dy - p.top) * h}%;width:${w}%;height:${h}%;${tile(room)}"></i>`).join("") + marks +
        `<small>${copy === true ? "copy " : p.drawn ? "yours " : p.stairs ? "stairs " : ""}D${p.home}</small></button>`;
}
// A doorway on a grid of wide by high rooms
function mark(side, at, x, y, wide, high, kind) {
    const px = side === "W" ? x : side === "E" ? x + 1 : x + (at + 1) / 10, py = side === "N" ? y : side === "S" ? y + 1 : y + (at + 1) / 8;
    return `<b class="exit ${"NS".includes(side) ? "flat" : ""} ${kind} at${side}" style="left:${px / wide * 100}%;top:${py / high * 100}%"></b>`;
}
function buildPage() {
    if (!B.kit) return backTo("doors", "Dungeon doors") + `<p class="here">Build ${esc(D.dungeons[B.dungeon])}</p><div class="wait"><p>Laying out the rooms</p><progress></progress></div>`;
    const open = openExits(B.cells), wrong = problems(), bad = new Set([...B.bad.map(pieceOf), ...wrong.flatMap((w) => w[2] || [])]), held = B.hold && piece[B.hold];
    const free = held ? without(held, B.cells) : B.cells;
    let html = backTo("doors", "Dungeon doors") + `<p class="here">Build ${esc(D.dungeons[B.dungeon])}</p><div class="slate">`;
    for (const [at, room] of Object.entries(B.cells)) {
        const p = pieceOf(room);
        html += `<button data-cell8="${at}" class="kitpic${bad.has(p) ? " badroom" : ""}${B.picked === p.id ? " on" : ""}${held === p ? " held" : ""}" style="left:${at[0] * 12.5}%;top:${at[1] * 12.5}%;${tile(room)}" aria-label="${esc(label(p))}"></button>`;
    }
    for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) {
        const k = key(x, y);
        if (k in B.cells && !(held && pieceOf(B.cells[k]) === held) || !inside(x, y)) continue;
        const fits = held && placeOn(held, x, y, free);
        if (held && !fits) continue;
        html += `<button data-cell8="${k}" class="free${held ? fits[2] ? " plus good" : " plus soft" : open.has(k) ? " plus" : ""}" style="left:${x * 12.5}%;top:${y * 12.5}%" aria-label="Square ${x + 1}, ${y + 1}">${held || open.has(k) ? "+" : ""}</button>`;
    }
    for (const [at, room] of Object.entries(B.cells)) for (const [side, place] of Object.entries(doorsOf(room))) {
        const other = B.cells[key(+at[0] + SIDES[side][0], +at[1] + SIDES[side][1])], joined = meet(roomIn(room), side, other);
        if (joined && "SE".includes(side)) html += mark(side, place, +at[0], +at[1], 8, 8, "joined");
        else if (!joined) html += mark(side, place, +at[0], +at[1], 8, 8, other || !inside(+at[0] + SIDES[side][0], +at[1] + SIDES[side][1]) ? "shut" : "");
    }
    html += "</div>";
    const p = B.picked && piece[B.picked];
    if (B.wait) html += `<div class="wait"><p>${esc(B.wait)}</p><progress></progress></div>`;
    else if (held) html += `<p class="note">Tap a square for ${esc(label(held))}. Bright ones join another room.</p><div class="mix"><button data-build="drop">Never mind</button></div>`;
    else if (p) html += `<p class="note"><b>${esc(label(p))}</b><br>${p.drawn ? "You drew it" : "From " + esc(D.dungeons[p.home])}${p.stairs ? ", with stairs" : ""}. ${p.of ? "There is nothing to find in it. " : ""}${p.doors.length} exit${p.doors.length === 1 ? "" : "s"}.</p><div class="mix"><button data-build="move">Move</button>${p.entrance ? "" : `<button data-build="off">Take off</button>`}${(p.of || p).copy ? `<button data-build="copy">Copy</button>` : ""}</div>`;
    else html += `<p class="note">Tap a + to see the rooms that join there, or any other square for all rooms. Yellow exits are open: what you leave open becomes a wall.</p>`;
    for (const [text, absent] of p || held || B.wait ? [] : wrong) html += `<div class="note todo"><b>${esc(text)}.</b>${absent ? `<div class="kit">${absent.map((q) => pieceCard(q)).join("")}</div>` : ""}</div>`;
    if (!B.wait && !held && !p) html += `<div class="mix"><button data-build="all">All rooms</button><button data-build="fill">Fill in the rest</button></div><div class="mix"><button data-build="clear">Clear</button><button data-build="now">Start from its map now</button></div>
        <div class="mix"><button class="go" data-build="use"${wrong.length ? " disabled" : ""}>Use this dungeon</button></div><p class="hint">The rooms you don't use go to the dungeons you don't build. Stairs are connected by the maker, which can add some, too.</p>`;
    return html;
}
const backTo = (page, title) => `<button class="back" data-backto="${page}">&lsaquo; ${title}</button>`;

function kitPage() {
    const find = S.search.trim().toLowerCase(), here = herePieces(), there = elsewhere(), [x, y] = B.at ? [+B.at[0], +B.at[1]] : [], groups = new Map();
    let count = 0, copies = 0;
    for (const p of B.kit.pieces) {
        const again = here.has(p) || there.has(p);
        if (again && !p.copy || p.entrance || p.stays !== null && p.stays !== B.dungeon) continue;
        if (B.at) { const best = placeOn(p, x, y, B.cells); if (!best || B.joins && !best[2]) continue; }
        if (B.exits && (B.exits < 4 ? p.doors.length !== B.exits : p.doors.length < 4) || B.stairs && !p.stairs || [...B.sides].some((s) => !p.sides.includes(s))) continue;
        if (find && !(p.names.join(" ") + " " + D.dungeons[p.home] + " D" + p.home).toLowerCase().includes(find)) continue;
        const n = p.doors.length, name = B.byDungeon ? D.dungeons[p.home] : p.rooms.length > 1 ? "Rooms that stay together" : !n ? "No exits: only by stairs" : `${n} exit${n === 1 ? "" : "s"}: ` + p.doors.map((d) => ARROWS[d[0]]).join(" ");
        const order = B.byDungeon ? p.home || 9 : p.rooms.length > 1 ? 90 : n * 10 + "NESW".indexOf(p.sides[0]);
        if (!groups.has(name)) groups.set(name, {order: order, list: []});
        groups.get(name).list.push([p, again]); count++; copies += again;
    }
    const chip = (attribute, on, text) => `<button ${attribute} class="${on ? "on" : ""}">${text}</button>`;
    let html = backTo("build", "Build " + esc(D.dungeons[B.dungeon])) + `<p class="here">${B.at ? B.joins ? "Rooms that join here" : "Rooms that fit here" : "All rooms"}</p>` +
        `<div class="chips"><span>Exits</span>${[0, 1, 2, 3, 4].map((n) => chip(`data-exits="${n}"`, B.exits === n, n === 4 ? "4+" : n || "Any")).join("")}</div>` +
        `<div class="chips"><span>Must have</span>${[..."NESW"].map((s) => chip(`data-side="${s}"`, B.sides.has(s), ARROWS[s])).join("")}${chip(`data-stairs="1"`, B.stairs, "Stairs")}</div>` +
        (B.at && openExits(B.cells).has(B.at) ? `<div class="chips"><span>Show</span>${chip(`data-joins="1"`, B.joins, "That join")}${chip(`data-joins="0"`, !B.joins, "All that fit")}</div>` : "");
    html += yours();
    if (copies) html += `<p class="hint kithint">Marked <b>copy</b>: you used this room already, and can have it again. A copy has the same walls and enemies, but nothing to find. Copies of your own rooms keep their chest.</p>`;
    for (const [name, g] of [...groups].sort((a, b) => a[1].order - b[1].order || a[0].localeCompare(b[0]))) {
        g.list.sort((a, b) => a[1] - b[1]);
        const all = B.open.has(name) || g.list.length <= FIRST_SHOWN, together = name === "Rooms that stay together";
        html += `<div class="kithead"><span>${name}</span><small>${g.list.length}</small></div><div class="kit${together ? " big" : ""}">${(all ? g.list : g.list.slice(0, FIRST_SHOWN)).map(([p, again]) => pieceCard(p, again)).join("")}</div>` + (all ? "" : `<button class="more" data-more8="${esc(name)}">Show all ${g.list.length}</button>`);
    }
    return html + (count ? "" : `<p class="wait">No room like that is left.</p>`);
}
// The rooms that somebody drew, if they fit there
function yours() {
    if (B.stairs) return "";
    const find = S.search.trim().toLowerCase(), [x, y] = B.at ? [+B.at[0], +B.at[1]] : [], fits = (p) => {
        const n = p.doors.length;
        if (B.exits && (B.exits < 4 ? n !== B.exits : n < 4) || [...B.sides].some((s) => !p.sides.includes(s)) || find && !p.names[0].toLowerCase().includes(find)) return false;
        const best = B.at && placeOn(p, x, y, B.cells);
        return !B.at || !!best && (!B.joins || best[2] > 0);
    };
    const list = R.kit ? library().filter((r) => fits(drawnShape(r.code, "R0"))) : [];
    return `<div class="kithead"><span>Your rooms</span><small>${list.length || ""}</small></div><div class="kit">${list.map((r) => ownCard(`data-own="${r.id}"`, r.code)).join("")}<button class="kitroom newroom" data-room8="new">Draw a room</button></div>`;
}
function builderState() {
    const n = Object.keys(B.cells || {}).length, exits = B.kit && B.cells ? openExits(B.cells).size : 0;
    return ["", `${n} room${n === 1 ? "" : "s"}, ${exits} open exit${exits === 1 ? "" : "s"}`, "Not in your plan until you use it"];
}

// ---- Taps. true: it was for the builder
function builderTap(d) {
    if (d.backto) { W.page = d.backto; B.at = null; if (d.backto !== "build") B.hold = B.picked = null; S.search = $("#find").value = ""; window.scrollTo(0, 0); }
    else if (d.startbuild) openBuilder(W.dungeon);
    else if (d.takebuild) {
        const next = JSON.parse(JSON.stringify(world()));
        for (const name of Object.keys(next.rooms)) if (name[1] === String(W.dungeon)) delete next.rooms[name];
        if (next.mix) next.mix = next.mix.ALL ? {ALL: next.mix.ALL} : {};
        careful(next, mixed(W.dungeon), true, `Take your ${D.dungeons[W.dungeon]} off?`, "All dungeons you did not build are mixed again. It will reset all edits and placements made in them and here.", "Take it off");
    }
    else if (d.cell8) tapSquare(d.cell8);
    else if (d.own) { const code = library().find((r) => r.id === d.own).code; setPlaced(d.own, code); takePiece(drawnPiece(code)); }
    else if (d.piece) takePiece(d.copy ? copyOf(piece[d.piece]) : pieceOf(d.piece));
    else if (d.exits) B.exits = +d.exits;
    else if (d.side) { if (B.sides.has(d.side)) B.sides.delete(d.side); else B.sides.add(d.side); }
    else if (d.stairs) B.stairs = !B.stairs;
    else if (d.joins) B.joins = d.joins === "1";
    else if (d.more8) B.open.add(d.more8);
    else if (d.build === "drop") B.hold = null;
    else if (d.build === "move") { B.hold = B.picked; B.picked = null; }
    else if (d.build === "copy") { const p = piece[B.picked]; B.hold = copyOf(p.of || p).id; B.picked = null; }
    else if (d.build === "off") draft(without(piece[B.picked], B.cells));
    else if (d.build === "all") toKit(null);
    else if (d.build === "clear") { const old = JSON.stringify(B.cells); B.cells = null; blankIfNew(); const blank = B.cells; B.cells = JSON.parse(old); draft(blank); }
    else if (d.build === "now") { B.wait = "Reading its map"; builderAsk("plandoRooms", {dungeon: B.dungeon}); }
    else if (d.build === "fill") W.pick = ["fill"];
    else if (d.fill) { W.pick = null; B.wait = "Filling in the rest"; B.bad = []; builderAsk("plandoFill", {dungeon: B.dungeon, rooms: JSON.stringify(asRooms()), drawings: JSON.stringify(B.drawn), size: +d.fill}); }
    else if (d.build === "use") useBuild();
    else return false;
    return true;
}
const asRooms = () => Object.fromEntries(Object.entries(B.cells).map(([at, room]) => [`D${B.dungeon}-${at}`, room]));
function toKit(at) { B.at = at; B.joins = !!at && openExits(B.cells).has(at); B.open.clear(); W.page = "kit"; S.search = $("#find").value = ""; window.scrollTo(0, 0); }
function tapSquare(at) {
    const [x, y] = [+at[0], +at[1]], room = B.cells[at];
    if (B.hold) {
        const p = piece[B.hold], cells = without(p, B.cells), best = placeOn(p, x, y, cells);
        if (best) { putAt(p, best[0], best[1], cells); draft(cells); }
    }
    else if (room) B.picked = B.picked === pieceOf(room).id ? null : pieceOf(room).id;
    else if (B.picked) B.picked = null;
    else toKit(at);
}
function takePiece(p) {
    W.page = "build"; S.search = $("#find").value = "";
    if (!B.at) { B.hold = p.id; B.picked = null; window.scrollTo(0, 0); return; }
    const best = placeOn(p, +B.at[0], +B.at[1], B.cells), cells = Object.assign({}, B.cells);
    putAt(p, best[0], best[1], cells);
    B.at = null;
    draft(cells);
    window.scrollTo(0, 0);
}
function useBuild() {
    const next = JSON.parse(JSON.stringify(world())), n = B.dungeon;
    next.rooms = Object.assign(Object.fromEntries(Object.entries(next.rooms || {}).filter(([name]) => name[1] !== String(n))), asRooms());
    next.drawings = Object.assign({}, B.drawn);  // (js/plandoworld.js change leaves out those that are in no dungeon)
    if (next.mix) next.mix = next.mix.ALL ? {ALL: next.mix.ALL} : {};
    careful(next, mixed(n), true, `Use this ${D.dungeons[n]}?`, "All dungeons you did not build are mixed again. It will reset all edits and placements made in them and here.", "Use it", () => { W.page = "doors"; });
}
function builderUndo() {
    if (W.page !== "build" || !B.history.length) return false;
    B.cells = B.drafts[B.dungeon] = JSON.parse(B.history.pop());
    B.hold = B.picked = null; B.bad = [];
    draw();
    return true;
}
