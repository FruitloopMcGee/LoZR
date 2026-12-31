"use strict";
// Lists of rooms, and rooms from and for other people. Kept in the browser's storage: lozrRoomLists [{id, name, rooms: [the rooms' ids]}].
// The setting Custom rooms can use some of them (js/plan.js rooms).
// Shared rooms are a text: "LoZR rooms: Name (how many)", then Z and their texts packed (or T: not packed), so chat apps leave it alone.
// Or files: a room is a text file with its name, more of them a zip file, with a folder for each list.
const MOST_SHARED = 300, MOST_TEXT = 2000000;
const L = {list: "", marked: null, text: "", copied: false, sent: "", name: "", codes: [], got: null};
const lists = () => lozrPlan.lists(), listNow = () => lists().find((x) => x.id === L.list) || null;
const plainName = (name) => name.replace(/[()<>&"'\\|/\r\n]/g, "").replace(/\s+/g, " ").trim().slice(0, 30);
const roomsOf = (list) => { const all = library(); return list ? list.rooms.map((id) => all.find((x) => x.id === id)).filter(Boolean) : all; };
const newId = () => Date.now().toString(36) + Math.floor(Math.random() * 1e6).toString(36);
const manyRooms = (n) => `${n} room${n === 1 ? "" : "s"}`;
function keepLists(all) { try { localStorage.setItem("lozrRoomLists", JSON.stringify(all)); } catch (e) { W.refused = "There is no space left to keep more lists."; } }
function changeList(id, how) { const all = lists(), one = all.find((x) => x.id === id); if (one) { how(one); keepLists(all); } }
function outOfLists(id) { keepLists(lists().map((x) => Object.assign(x, {rooms: x.rooms.filter((y) => y !== id)}))); }

// ---- Text and back
const toText = (bytes) => { let s = ""; for (let n = 0; n < bytes.length; n += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(n, n + 0x8000)); return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""); };
const toBytes = (text) => Uint8Array.from(atob(text.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
async function through(bytes, stream) {
    const reader = new Blob([bytes]).stream().pipeThrough(stream).getReader(), parts = [];
    let size = 0;
    for (;;) {
        const {done, value} = await reader.read();
        if (done) break;
        size += value.length;
        if (size > MOST_TEXT) { reader.cancel(); throw new Error("too long"); }
        parts.push(value);
    }
    return new Uint8Array(await new Blob(parts).arrayBuffer());
}
async function packRooms(name, codes) {
    const bytes = new TextEncoder().encode(codes.join("\n"));
    const body = typeof CompressionStream === "undefined" ? "T" + toText(bytes) : "Z" + toText(await through(bytes, new CompressionStream("deflate")));
    return `LoZR rooms: ${plainName(name)} (${codes.length})\n${body}`;
}
// {name, codes} of such a text, of a room's own text, or of a plan with drawn rooms. null: it has no rooms
async function unpackRooms(text) {
    let name = "", lines = text.slice(0, MOST_TEXT).split(/\r?\n/);
    const packed = text.match(/LoZR rooms:\s*([^()\r\n]*)\((\d+)\)\s*([ZT])([\w\s-]+)/);
    if (packed) {
        name = plainName(packed[1]);
        try {
            const bytes = toBytes(packed[4].replace(/\s/g, ""));
            lines = new TextDecoder().decode(packed[3] === "T" ? bytes : await through(bytes, new DecompressionStream("deflate"))).split("\n");
        } catch (e) { return null; }
    }
    const codes = [];
    for (const line of lines) {
        const room = soundRoom(line.replace(/^\s*Drawing:\s*R\d+:\s*/i, "").trim());
        if (room && !codes.includes(codeOf(room))) codes.push(codeOf(room));
        if (codes.length === MOST_SHARED) break;
    }
    return codes.length ? {lists: name || codes.length > 1 ? [{name: name, codes: codes}] : [], codes: codes} : null;
}
// The same from a file: such a text, or a zip with rooms in it
async function unpackFile(file) {
    const bytes = new Uint8Array(await file.slice(0, MOST_TEXT).arrayBuffer());
    if (!lozrZip.is(bytes)) return unpackRooms(new TextDecoder().decode(bytes));
    const folders = {}, codes = [];
    let files;
    try { files = await lozrZip.read(bytes, MOST_SHARED, (data) => through(data, new DecompressionStream("deflate-raw"))); } catch (e) { return null; }
    for (const [name, text] of files) {
        const found = await unpackRooms(text), folder = plainName(name.split("/").slice(-2, -1)[0] || "");
        for (const code of found ? found.codes : []) {
            if (!codes.includes(code) && codes.length < MOST_SHARED) codes.push(code);
            if (folder && codes.includes(code)) (folders[folder] = folders[folder] || new Set()).add(code);
        }
    }
    return codes.length ? {lists: Object.entries(folders).map(([name, some]) => ({name: name, codes: [...some]})), codes: codes} : null;
}
// [[name, text]] for a zip. lists: [{name ("": no folder), codes}]
function filesOf(lists) {
    const files = [], taken = new Set();
    for (const {name, codes} of lists) for (const code of codes) {
        const base = (name ? plainName(name) + "/" : "") + (title(roomFrom(code).name).replace(/[^\w .!-]/g, "").trim() || "Room");
        let full = base, n = 1;
        while (taken.has(full.toLowerCase())) full = `${base} (${++n})`;
        taken.add(full.toLowerCase());
        files.push([full + ".txt", code + "\r\n"]);
    }
    return files;
}
function saveAs(blob, name) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "LoZR_" + (plainName(name).replace(/[^\w]+/g, "_").replace(/^_+|_+$/g, "") || "rooms") + (blob.type === "application/zip" ? ".zip" : ".txt");
    a.click();
}
// A room from a text, if it only has what the room builder knows
function soundRoom(code) {
    let r = null;
    try {
        r = code.length < 20000 ? roomFrom(code) : null;
        if (!r || r.enemies.some(([id, cell]) => !R.enemy[id] || !(cell % 100 < 80 && on(cell) < r.screens.length))) return null;
        if (Object.entries(r.exits).some(([key, exit]) => !/^\d{0,2}[NSEW]$/.test(key) || exitOf(key)[0] >= r.screens.length || !(exit.at >= 0))) return null;
        r.name = r.name.replace(/[^\w .!?-]/g, "").slice(0, 24);
        codeOf(r); thumbStyle(codeOf(r));
    } catch (e) { return null; }
    return r;
}

// ---- The page: World, Your rooms
function roomsPage() {
    let html = `<button class="back" data-back="1">&lsaquo; World</button><p class="here">Your rooms</p>`;
    if (!R.kit) return html + waitKit();
    const all = library(), now = listNow(), marks = L.marked, some = marks && now ? all : roomsOf(now);
    const chip = (id, name, n) => `<button data-list8="${id}" class="${(now ? now.id : "") === id ? "on" : ""}">${esc(name)} <small>${n}</small></button>`;
    if (marks) {
        html += `<p class="note">${now ? `Tap the rooms that go in ${esc(now.name)}.` : "Tap the rooms to share."}</p><div class="mix"><button data-room8="${now ? "marked" : "unmark"}"${now ? ` class="go"` : ""}>${now ? `Done: ${manyRooms(marks.size)}` : "Cancel"}</button>${now ? "" : `<button class="go" data-room8="sendmarked"${marks.size ? "" : " disabled"}>Share ${manyRooms(marks.size)}</button>`}</div>`;
    } else {
        html += `<p class="note">Put them in the dungeons you build, or let the setting Custom rooms mix them into your seeds.</p><div class="mix"><button class="go" data-room8="new">Draw a room</button><button data-room8="paste">Add someone's rooms</button></div>`;
        if (all.length) html += `<div class="chips lists">${chip("", "All", all.length)}${lists().map((x) => chip(x.id, x.name, roomsOf(x).length)).join("")}<button data-room8="newlist">New list</button></div>`;
        if (now) html += `<div class="mix"><button data-room8="fill">Choose rooms</button><button data-room8="sendlist"${some.length ? "" : " disabled"}>Share</button><button data-room8="namelist">Rename</button><button data-room8="droplist">Delete list</button></div>`;
        else if (all.length) html += `<div class="mix"><button data-room8="mark">Share some rooms</button><button data-room8="saveall">Save all as a zip</button></div>`;
    }
    return html + `<div class="kit big3">${some.map((x) => ownCard(marks ? `data-mark8="${x.id}"` : `data-own="${x.id}"`, x.code).replace('class="kitroom', `class="kitroom${marks ? marks.has(x.id) ? " marked" : " unmarked" : ""}`)).join("")}</div>` +
        (some.length ? "" : `<p class="wait">${now ? "This list is empty. Tap Choose rooms." : "No rooms yet."}</p>`);
}

// ---- The sheets
const LIST_SHEETS = {paste: ["Add someone's rooms", "From their text, room file or zip"], got: ["Add these rooms?", "Tap one to leave it out"], share: ["Share", ""], listname: ["Name of the list", ""], droplist: ["Delete this list?", ""]};
function listSheet() {
    const name = W.pick[0], wrong = W.wrong ? `<p class="wrongtext">${esc(W.wrong)}</p>` : "", cancel = `<button data-close="1">Cancel</button>`;
    if (name === "paste") return `<textarea id="roomtext" rows="5" placeholder="Paste the text here"></textarea>${wrong}<label class="any filepick" for="roomfile" role="button" tabindex="0">Open a file</label><div class="answers">${cancel}<button class="go" data-room8="look">Next</button></div>`;
    if (name === "got") {
        const g = L.got, fresh = g.rooms.filter((x) => !x.have), n = fresh.filter((x) => x.on).length, had = g.rooms.length - fresh.length;
        return (g.lists.length > 1 ? `<p class="hint">They come with ${g.lists.length} lists: ${esc(g.lists.map((x) => x.name).join(", "))}.</p>` : g.lists.length ? `<label class="number">List <input id="listname" maxlength="30" value="${esc(g.name)}" placeholder="Name"></label><p class="hint">They get a list of their own. Without a name they are only added.</p>` : "") + (had ? `<p class="hint">You already have ${had === g.rooms.length ? "all of them" : manyRooms(had)}.</p>` : "") +
            `<div class="kit big3 gotten">${g.rooms.map((x, k) => ownCard(`data-got8="${k}"`, x.code).replace('class="kitroom', `class="kitroom ${x.on ? "marked" : "unmarked"}`)).join("")}</div><div class="answers">${cancel}<button class="go" data-room8="addgot">${n ? `Add ${manyRooms(n)}` : "Make the list"}</button></div>`;
    }
    if (name === "share") {
        if (!L.text) return `<p class="wait">Packing...</p>`;
        const send = window.LADXRAndroid && window.LADXRAndroid.shareText;
        return `<p class="warning">${L.sent}. Send this text or the file to someone. They tap Add someone's rooms.</p><textarea id="roomtext" rows="4" readonly>${esc(L.text)}</textarea><div class="answers"><button data-room8="savetext">${L.codes.length > 1 ? "Save as a zip" : "Save as a file"}</button><button class="${send ? "" : "go"}" data-room8="copytext">${L.copied ? "Copied" : "Copy"}</button>${send ? `<button class="go" data-room8="sendtext">Send</button>` : ""}</div>`;
    }
    if (name === "listname") return `<input id="listname" class="wide" maxlength="30" value="${esc(W.pick[1] ? listNow().name : "")}" placeholder="My puzzles" autocomplete="off">${wrong}<div class="answers">${cancel}<button class="go" data-room8="named">${W.pick[1] ? "Rename" : "Make it"}</button></div>`;
    return `<p class="warning">Its rooms stay in Your rooms.</p><div class="answers"><button data-close="1">Keep it</button><button class="go" data-room8="listgone">Delete it</button></div>`;
}
function openSheet(...what) { $("#sheet").innerHTML = ""; W.wrong = ""; W.pick = what; }
function shareRooms(name, codes) {
    L.text = ""; L.copied = false; L.name = name; L.codes = codes; L.sent = esc(name && codes.length > 1 ? `${name}: ${manyRooms(codes.length)}` : codes.length > 1 ? manyRooms(codes.length) : title(roomFrom(codes[0]).name || "One room"));
    openSheet("share");
    packRooms(name || (codes.length === 1 ? title(roomFrom(codes[0]).name) : ""), codes).then((text) => { L.text = text; if (W.pick && W.pick[0] === "share") sheet(); });
}
async function lookInto(found) {
    const have = library().map((x) => codeOf(roomFrom(x.code, x.raw)));
    found = await found;
    if (!W.pick || W.pick[0] !== "paste") return;
    if (!found) { W.wrong = "There are no rooms in that."; return sheet(); }
    L.got = {lists: found.lists, name: found.lists.length === 1 ? found.lists[0].name : "", rooms: found.codes.map((code) => ({code: code, have: have.includes(code), on: true}))};
    openSheet("got");
    sheet();
}
function addGot() {
    const all = library(), ids = {}, typed = $("#listname"), wanted = typed ? [{name: plainName(typed.value), codes: L.got.rooms.map((x) => x.code)}] : L.got.lists;
    for (const x of L.got.rooms) if (x.on) {
        let entry = all.find((y) => codeOf(roomFrom(y.code, y.raw)) === x.code);
        if (!entry) { const room = roomFrom(x.code); entry = {id: newId(), raw: rawOf(room), code: x.code}; all.push(entry); }
        ids[x.code] = entry.id;
    }
    keep(all);
    const made = wanted.map((x) => ({id: newId(), name: x.name, rooms: x.codes.map((code) => ids[code]).filter(Boolean)})).filter((x) => x.name && x.rooms.length);
    keepLists([...lists(), ...made]);
    L.list = made.length === 1 ? made[0].id : "";
    W.pick = L.got = null;
}

// ---- Taps. true: it was for this
function listTap(d) {
    if (d.list8 !== undefined) { L.list = d.list8; L.marked = null; return true; }
    if (d.mark8) { if (L.marked.has(d.mark8)) L.marked.delete(d.mark8); else L.marked.add(d.mark8); return true; }
    if (d.got8) { const x = L.got.rooms[+d.got8], typed = $("#listname"); x.on = !x.on; if (typed) L.got.name = plainName(typed.value); return true; }
    const codesOf = (some) => some.map((x) => x.code), now = listNow();
    switch (d.room8) {
    case "paste": openSheet("paste"); return true;
    case "look": lookInto(unpackRooms($("#roomtext").value)); return true;
    case "addgot": addGot(); return true;
    case "newlist": openSheet("listname"); return true;
    case "namelist": openSheet("listname", 1); return true;
    case "named": {
        const name = plainName($("#listname").value), rename = W.pick[1];
        if (!name) { W.wrong = "It needs a name."; return true; }
        if (rename) changeList(L.list, (x) => { x.name = name; });
        else { const list = {id: newId(), name: name, rooms: []}; keepLists([...lists(), list]); L.list = list.id; L.marked = new Set(); }
        W.pick = null;
        return true;
    }
    case "droplist": openSheet("droplist"); return true;
    case "listgone": keepLists(lists().filter((x) => x.id !== L.list)); L.list = ""; W.pick = null; return true;
    case "fill": L.marked = new Set(roomsOf(now).map((x) => x.id)); return true;
    case "mark": L.marked = new Set(); return true;
    case "unmark": L.marked = null; return true;
    case "marked": { const some = library().filter((x) => L.marked.has(x.id)).map((x) => x.id); changeList(L.list, (x) => { x.rooms = some; }); L.marked = null; return true; }
    case "sendmarked": shareRooms("", codesOf(library().filter((x) => L.marked.has(x.id)))); L.marked = null; return true;
    case "sendlist": shareRooms(now.name, codesOf(roomsOf(now))); return true;
    case "share": shareRooms("", [codeOf(R.room)]); return true;
    case "sendtext": window.LADXRAndroid.shareText(L.text); return true;
    case "savetext": {
        const files = filesOf([{name: L.name, codes: L.codes}]);
        if (files.length > 1) saveAs(lozrZip.make(files), L.name); else saveAs(new Blob([files[0][1]], {type: "text/plain"}), title(roomFrom(L.codes[0]).name));
        return true;
    }
    case "saveall": {
        const listed = new Set(lists().flatMap((x) => x.rooms));
        saveAs(lozrZip.make(filesOf([{name: "", codes: codesOf(library().filter((x) => !listed.has(x.id)))}, ...lists().map((x) => ({name: x.name, codes: codesOf(roomsOf(x))}))])), "all rooms");
        return true;
    }
    case "copytext": {
        const box = $("#roomtext"), old = () => { box.select(); document.execCommand("copy"); };
        if (navigator.clipboard) navigator.clipboard.writeText(box.value).catch(old); else old();
        L.copied = true;
        return true;
    }
    }
    return false;
}
document.getElementById("roomfile").onchange = async (e) => {
    const file = e.target.files[0];
    if (file) await lookInto(unpackFile(file));
    e.target.value = "";
};
