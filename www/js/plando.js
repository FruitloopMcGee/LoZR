"use strict";
// The plando maker (plando.html): pick what is where, the randomizer does the rest. plandoMaker.py, in the worker, says which
// places and items there are and whether the plan can be won. The main page makes the seed (js/plan.js has the plan for it).

const S = {tab: "places", open: new Set(), search: "", only: false, cell: null, dungeon: null, place: null, item: null, find: "", state: null, bad: []};
const $ = (s) => document.querySelector(s), esc = (s) => s.replace(/[&<>"]/g, (c) => "&#" + c.charCodeAt(0) + ";");
let D = null, plan = lozrPlan.load() || {seed: "", items: {}, world: {}}, items = {}, placeOf = {}, icons = {}, worker = null;
const MOST_ROWS = 150;
plan.world = plan.world || {};  // (plans of older versions)

// ---- The worker: one question at a time. The thorough check (seconds) comes once nothing changed for a while
let asked = null, askedOf = 0, timer = null;
function start() {
    const page = new URLSearchParams(location.search), settings = page.get("settings");
    if (settings !== null) { S.settings = settings; history.replaceState(null, "", location.pathname); }
    else S.settings = plan.settings || "";
    $("#back").href = "index.html#" + S.settings.replace(/%/g, "%25");
    if (plan.secret) return wait("Your plan is a secret one, so it can't be opened here. Remove it on the main page to make your own, or load another plan.", false);
    let rom = null;
    try { rom = localStorage.getItem("ladx_rom"); } catch (e) {}
    if (!rom) return wait("The plando maker needs your ROM. Select it on the main page first.", false);
    wait("Starting", true);
    const bin = atob(rom), bytes = new Uint8Array(bin.length);
    for (let n = 0; n < bin.length; n++) bytes[n] = bin.charCodeAt(n);
    worker = new Worker("js/worker.js");
    worker.onerror = () => wait("The plando maker could not start.", false);
    worker.onmessage = (event) => {
        const d = event.data;
        if (d.type === "progress" && !D) wait(d.text, true);
        else if (d.type === "plandoWorld") opened(d.result, d.message);
        else if (d.type === "plandoCheck") checked(d);
        else if (d.type === "plandoChange") worldChanged(d);
        else if (d.type === "plandoDungeon") dungeonMapped(d);
        else if (d.type === "plandoKit") kitCame(d);
        else if (d.type === "plandoRoomKit") roomKitCame(d);
        else if (d.type === "plandoRoomCheck") roomChecked(d);
        else if (d.type === "plandoRooms" || d.type === "plandoFill") roomsCame(d);
    };
    openWorld(bytes);
}
function openWorld(bytes) { worker.postMessage({type: "plandoOpen", settings: S.settings, seed: plan.seed, rom: bytes, world: JSON.stringify(plan.world)}); }
function wait(text, busy) { $("#body").innerHTML = `<div class="wait"><p>${esc(text)}</p>${busy ? "<progress></progress>" : ""}</div>`; }

function opened(world, message) {
    if (!world || world.error) return wait(world ? world.error : "Something went wrong: " + message, false);
    D = world;
    for (const [name, data] of Object.entries(D.icons)) icons[name] = picture(data);
    W.bosses = D.bossPictures.map(bossPicture);
    if (D.map) {
        const bin = atob(D.map), bytes = new Uint8Array(bin.length);
        for (let n = 0; n < bin.length; n++) bytes[n] = bin.charCodeAt(n);
        S.map = URL.createObjectURL(new Blob([bytes], {type: "image/png"}));
        document.documentElement.style.setProperty("--map", `url(${S.map})`);
    }
    delete D.map; delete D.icons; delete D.bossPictures;
    $('[data-tab="map"]').hidden = !S.map;
    keepItems();
    if (D.gone) S.lost.push(D.gone === 1 ? "1 door you chose came off: its room is not in that dungeon now." : D.gone + " doors you chose came off: their rooms are not in those dungeons now.");
    note(S.lost.join(" "));
    if (D.lost.length) W.refused = "Some of your choices don't work with these settings and were taken off your plan. " + D.why;
    plan = {seed: D.seed, settings: S.settings, items: plan.items, world: D.world};  // (made: the main page's worldSettings)
    changed();
}
// The world is another one: the plan keeps what still has its place and its item
const fitsThere = (place) => placeOf[place] && D.fits[placeOf[place].fits].includes(plan.items[place]);
function keepItems(fitted) {  // fitted: the places whose item could be there before
    items = {}; placeOf = {};
    for (const item of D.items) items[item.id] = item;
    for (const c of D.checks) placeOf[c.id] = c;
    const all = Object.keys(plan.items), kept = {}, areas = plan.areas || {}, inside = (area) => D.dungeons.includes(area);
    let moved = 0;
    for (const place of all) {
        const c = placeOf[place] || D.checks.find((x) => x.id.toUpperCase() === place.toUpperCase());
        if (c && areas[place] && areas[place] !== c.area && (inside(areas[place]) || inside(c.area))) { moved++; continue; }  // (its room is in another dungeon now)
        if (c && items[plan.items[place]] && inSeed(items[plan.items[place]]) && (!fitted || !fitted.includes(place) || fitsThere(place))) kept[c.id] = plan.items[place];
    }
    const lost = all.length - Object.keys(kept).length - moved;
    S.lost = [];
    if (moved) S.lost.push(moved === 1 ? "1 thing you placed came off: its room is in another dungeon now." : moved + " things you placed came off: their rooms are in other dungeons now.");
    const why = fitted ? "no longer fit" : "not in the game with these settings";
    if (lost) S.lost.push(lost === 1 ? `1 thing you placed ${fitted ? "no longer fits" : "is " + why}. It was taken off your plan.` : `${lost} things you placed ${fitted ? why : "are " + why}. They were taken off your plan.`);
    plan.items = kept;
    note(S.lost.join(" "));
}
function picture(data) {
    const bin = atob(data), canvas = document.createElement("canvas");
    canvas.width = canvas.height = 16;
    const image = canvas.getContext("2d").createImageData(16, 16);
    for (let n = 0; n < 1024; n++) image.data[n] = bin.charCodeAt(n);
    canvas.getContext("2d").putImageData(image, 0, 0);
    return canvas.toDataURL();
}
function note(text) { $("#note").textContent = text; $("#note").hidden = !text; }

// Undo: the plan's items and world before each change
S.history = []; S.lost = [];
function remember() {
    const now = JSON.stringify([plan.items, plan.world]);
    if (S.now && S.now !== now && !S.undoing) S.history.push(S.now);
    if (S.history.length > 200) S.history.shift();
    S.now = now; S.undoing = null;
}
function undo() {
    if (roomUndo() || builderUndo()) return;
    const last = S.history.pop();
    if (!last) return;
    const [old, world] = JSON.parse(last), back = () => { plan.items = old; plan.areas = {}; };
    S.undoing = last;
    S.place = S.item = W.pick = W.ask = null;
    if (JSON.stringify(world) !== JSON.stringify(plan.world)) return change(world, back);
    back(); note(""); changed();
}

function changed() {
    remember();
    plan.ok = null;
    plan.areas = {};
    for (const place of Object.keys(plan.items)) plan.areas[place] = placeOf[place].area;
    lozrPlan.save(plan);
    S.state = null; S.bad = [];
    draw();
    ask(false);
}
function ask(thorough, start) {
    clearTimeout(timer);
    if (asked || W.busy) return;  // (its answer asks again)
    asked = JSON.stringify(plan.items);
    askedOf = changes;
    worker.postMessage({type: "plandoCheck", items: asked, thorough: thorough, start: start || 0});
}
function checked(d) {
    const old = asked !== JSON.stringify(plan.items) || askedOf !== changes;
    asked = null;
    if (old) return ask(false);
    if (d.result && d.result.again) return ask(true, d.result.again);
    const r = d.result || {ok: null, text: "The check failed: " + d.message};
    S.state = r; S.bad = r.places || []; S.thorough = d.thorough;
    plan.ok = r.ok; plan.refuse = !!r.refuse;
    lozrPlan.save(plan);
    draw();
    if (r.ok && !d.thorough && lozrPlan.size(plan) && D.checks.length < 450) timer = setTimeout(() => ask(true), 1500);
}

// ---- What is shown
const pic = (item) => items[item] && items[item].icon ? `<img class="pix" src="${icons[items[item].icon]}" alt="">` : "";
const placed = (item) => Object.values(plan.items).filter((i) => i === item).length;
const same = (text) => text.toLowerCase().includes(S.search.trim().toLowerCase());
const fullName = (item) => items[item].dungeon !== null ? `${items[item].name}, ${D.dungeons[items[item].dungeon]}` : items[item].name;

function row(c, where) {
    const item = plan.items[c.id];
    const name = item && (items[item].dungeon === c.dungeon ? items[item].name : fullName(item));
    return `<button class="row${item ? " set" : ""}${S.bad.includes(c.id) ? " bad" : ""}" data-place="${esc(c.id)}"><span>${esc(c.name)}${where ? `<small>${esc(c.area)}</small>` : ""}</span>` +
        (item ? `<b>${esc(name)}</b>${pic(item)}` : "<em>Random</em>") + "</button>";
}
function rows(list, where) {
    return list.slice(0, MOST_ROWS).map((c) => row(c, where)).join("") + (list.length > MOST_ROWS ? `<p class="note">${list.length - MOST_ROWS} more. Search to find them.</p>` : "");
}
function places() {
    const areas = {};
    for (const c of D.checks) {
        if (S.only && !plan.items[c.id]) continue;
        if (S.search && !same(c.name + " " + c.area + " " + (plan.items[c.id] ? fullName(plan.items[c.id]) : ""))) continue;
        (areas[c.area] = areas[c.area] || []).push(c);
    }
    const number = (area) => { const n = D.dungeons.indexOf(area); return n < 0 ? -1 : n || 9; };
    const order = Object.keys(areas).sort((a, b) => number(a) - number(b) || a.localeCompare(b));
    const html = order.map((area) => {
        const list = areas[area], open = S.open.has(area) || S.only || (S.search && order.length < 12), n = list.filter((c) => plan.items[c.id]).length;
        return `<button class="area${open ? " open" : ""}" data-area="${esc(area)}"><i>&#9654;</i><span>${esc(area)}</span><small>${n && !S.only ? `<b>${n} placed</b> of ` : ""}${list.length}</small></button>` + (open ? rows(list) : "");
    }).join("");
    if (S.only) return (html || `<p class="wait">You have not placed anything yet.</p>`) + (html ? `<button class="all" id="clear">Take everything off</button>` : "");
    return html || `<p class="wait">No place or item with that name.</p>`;
}
function map() {
    const cells = {}, inside = {};
    for (const c of D.checks) {
        if (c.dungeon !== null) (inside[c.dungeon] = inside[c.dungeon] || []).push(c);
        else if (c.cell !== null && c.cell !== undefined) (cells[c.cell] = cells[c.cell] || []).push(c);
    }
    const has = (list) => (list || []).some((c) => plan.items[c.id]);
    const list = S.dungeon !== null ? inside[S.dungeon] || [] : S.cell !== null ? cells[S.cell] : null;
    const areas = [...new Set((list || []).map((c) => c.area))];
    return `<div><div class="map"><img src="${S.map}" alt="Map">` + Object.keys(cells).map((n) =>
        `<button data-cell="${n}" class="${has(cells[n]) ? "set " : ""}${+n === S.cell ? "on" : ""}" style="left:${n % 16 * 6.25}%;top:${(n >> 4) * 6.25}%;background-position:${n % 16 / 15 * 100}% ${(n >> 4) / 15 * 100}%" aria-label="${esc(cells[n][0].area)}"></button>`).join("") +
        `</div><div class="dungeons">` + [1, 2, 3, 4, 5, 6, 7, 8, 0].map((n) => `<button data-dungeon="${n}" class="${has(inside[n]) ? "set " : ""}${n === S.dungeon ? "on" : ""}">D${n}</button>`).join("") + "</div></div><div>" +
        (list ? areas.map((area) => `<p class="here">${esc(area)}</p>` + rows(list.filter((c) => c.area === area))).join("") || `<p class="here">Nothing here</p>` : `<p class="wait">Tap a bright square or a dungeon to see its places.</p>`) + "</div>";
}
function itemList() {
    const groups = {};
    for (const item of D.items) if (inSeed(item)) if (!S.search || same(fullName(item.id) + " " + item.group)) (groups[item.group] = groups[item.group] || []).push(item);
    const more = D.items.some((item) => !inSeed(item)) && !S.search ? `<button class="all" data-add="1">Add an item that is not in the seed</button>` : "";
    return more + Object.entries(groups).map(([group, list]) => `<p class="here">${esc(group)}</p>` + list.map((item) => {
        const at = D.checks.filter((c) => plan.items[c.id] === item.id), left = item.count - at.length;
        return `<button class="row${at.length ? " set" : ""}" style="padding-left:16px" data-item="${item.id}">${pic(item.id)}<span>${esc(item.name)}${item.count > 1 ? " &times;" + item.count : ""}${poolText(item.id)}` +
            at.slice(0, 6).map((c) => `<small>${esc(c.area)}: ${esc(c.name)}</small>`).join("") + `</span><em>${at.length ? (left > 0 ? left + " random" : "") : item.count ? "Random" : "Taken out"}</em></button>`;
    }).join("")).join("") || `<p class="wait">No item with that name.</p>`;
}
// The sheet: the items for a place, or the places for an item
function sheet() {
    const box = $("#sheet"), c = placeOf[S.place], item = items[S.item];
    box.hidden = !c && !item && !W.pick && !W.ask;
    if (box.hidden) { box.innerHTML = ""; return; }
    if (W.ask) { box.innerHTML = askSheet(); return; }
    const title = W.pick ? worldTitle() : c ? [c.name, c.area] : [item.name, item.dungeon !== null ? D.dungeons[item.dungeon] : "Pick a place for it"];
    if (!box.firstChild) {
        box.innerHTML = `<div role="dialog" aria-label="${W.pick ? "Choose" : c ? "Pick an item" : "Pick a place"}"><div class="head"><div><h2>${esc(title[0])}</h2><p>${esc(title[1])}</p></div><button data-close="1">Close</button></div>
            <div class="search"><input id="sheetfind" placeholder="${W.pick ? W.pick[0] === "bingo" ? "Find a goal" : "Find" : c ? "Find an item" : "Find a place"}" autocomplete="off"></div><div class="pick"></div></div>`;
    }
    if (W.pick && !["entrances", "bingo", "bosses", "minibosses", "add"].includes(W.pick[0])) box.querySelector(".search").hidden = true;
    box.querySelector(".pick").innerHTML = W.pick ? worldSheet() : c ? itemsFor(c) : placesFor(item);
}
function itemsFor(c) {
    const now = plan.items[c.id], find = S.find.trim().toLowerCase(), fits = new Set(D.fits[c.fits]), groups = {};
    for (const item of D.items) {
        if (!fits.has(item.id) && now !== item.id) continue;
        if (find && !(fullName(item.id) + " " + item.group).toLowerCase().includes(find)) continue;
        (groups[item.group] = groups[item.group] || []).push(item);
    }
    const own = c.dungeon !== null ? D.dungeons[c.dungeon] : "", order = Object.keys(groups).sort((a, b) => (b === own) - (a === own));
    return (find ? "" : `<button class="any${now ? "" : " on"}" data-give="">Random: the randomizer picks</button>`) + order.map((group) => `<h3>${group === own ? "For " : ""}${esc(group)}</h3><div class="grid">` + groups[group].map((item) => {
        const left = item.count - placed(item.id) + (now === item.id ? 1 : 0);
        return `<button data-give="${item.id}" class="${now === item.id ? "on" : left < 1 && item.count ? "none" : ""}">${pic(item.id)}${esc(item.name)}${item.count > 1 || left < 1 ? `<small>${!item.count ? "taken out" : left < 1 ? "placed" : left + " left"}</small>` : ""}</button>`;
    }).join("") + "</div>").join("") || (find ? "<p>No item with that name fits here.</p>" : "");
}
function placesFor(item) {
    const find = S.find.trim().toLowerCase(), at = D.checks.filter((c) => plan.items[c.id] === item.id);
    const list = D.checks.filter((c) => D.fits[c.fits].includes(item.id) && !at.includes(c) && (!find || (c.name + " " + c.area).toLowerCase().includes(find)));
    const line = (c, take) => `<button class="row${take ? " set" : ""}" data-${take ? "take" : "put"}="${esc(c.id)}"><span>${esc(c.name)}<small>${esc(c.area)}</small></span><em>${take ? "Take off" : plan.items[c.id] ? esc(items[plan.items[c.id]].name) : ""}</em></button>`;
    return (find ? "" : stepper(item, at.length)) + (at.length ? `<h3>Placed</h3>` + at.map((c) => line(c, true)).join("") : "") + `<h3>Places</h3>` + list.slice(0, MOST_ROWS).map((c) => line(c, false)).join("") +
        (list.length > MOST_ROWS ? `<p>${list.length - MOST_ROWS} more. Search to find them.</p>` : "") + (list.length ? "" : "<p>No place with that name takes it.</p>");
}
function draw() {
    if (!D) return;
    const n = lozrPlan.count(plan), more = lozrPlan.choices(plan), state = $("#state"), r = S.state, kit = S.tab === "world" && W.page === "kit", building = S.tab === "world" && W.page === "build", entrances = S.tab === "world" && (W.page === "entrances" || W.page === "hints");
    document.body.classList.toggle("wide", S.tab === "map");
    for (const b of document.querySelectorAll(".tabs button")) b.classList.toggle("on", b.dataset.tab === S.tab);
    $("#searchbar").hidden = S.tab === "map" || S.tab === "world" && !entrances && !kit;
    $("#find").placeholder = kit ? "Find a room or its dungeon" : entrances ? W.page === "hints" ? "Find a statue or book" : "Find a door" : "Find a place or item";
    $("#only").hidden = S.tab !== "places" && !entrances && !kit; $("#only").classList.toggle("on", entrances ? W.chosenOnly : S.only);
    $("#only").textContent = kit ? B.byDungeon ? "By dungeon" : "By exits" : entrances ? "Chosen" : "Placed";
    document.body.classList.toggle("busy", W.busy);
    $("#body").innerHTML = S.tab === "places" ? places() : S.tab === "map" ? map() : S.tab === "world" ? worldTab() : itemList();
    const count = `${n} placed${more ? `, ${more} chosen` : `, ${D.checks.length - n} random`}`;
    const say = W.busy ? ["", "Making the world", "One moment"] : W.refused ? ["warn", "That does not work", W.refused] : building || kit ? builderState() : S.tab === "world" && ["rooms", "draw"].includes(W.page) ? roomState() : !n && !more ? ["", "Nothing placed yet", "Everything is random"] : !r ? ["", "Checking", count] : r.ok ? ["good", r.text || (S.thorough ? "This can be won" : "Looks good so far"), count] : ["warn", "This can't be won yet", r.text];
    state.className = say[0]; state.innerHTML = `<b>${esc(say[1])}</b>${esc(say[2])}`;
    $("#make").disabled = !n && !more || !r || r.refuse || W.busy;
    $("#save").disabled = !n && !more;
    $("#undo").disabled = !(building ? B.history.length : S.tab === "world" && W.page === "draw" ? R.history.length : S.history.length) || W.busy;
    drawBoard();
    sheet();
    askMap();
}

// ---- Taps
document.addEventListener("click", (e) => {
    const b = e.target.closest("button"), d = b ? b.dataset : {};
    if (e.target.id === "sheet" || d.close) { S.place = S.item = W.pick = W.ask = null; S.find = ""; return sheet(); }
    if (!b || !D || W.busy) return;
    W.refused = "";
    if (worldTap(d)) { if (!W.busy) draw(); return; }
    if (d.tab) { S.tab = d.tab; W.page = null; S.search = $("#find").value = ""; window.scrollTo(0, 0); }
    else if (d.area) { if (S.open.has(d.area)) S.open.delete(d.area); else S.open.add(d.area); }
    else if (d.place) S.place = d.place;
    else if (d.item) S.item = d.item;
    else if (d.cell) { S.cell = +d.cell; S.dungeon = null; }
    else if (d.dungeon) { S.dungeon = +d.dungeon; S.cell = null; }
    else if ("give" in d) {
        if (d.give) plan.items[S.place] = d.give; else delete plan.items[S.place];
        S.place = null; S.find = ""; return changed();
    }
    else if (d.put) { plan.items[d.put] = S.item; S.item = null; S.find = ""; return changed(); }
    else if (d.take) { delete plan.items[d.take]; return changed(); }
    else if (b.id === "only") { if (W.page === "kit") B.byDungeon = !B.byDungeon; else if (S.tab === "world") W.chosenOnly = !W.chosenOnly; else S.only = !S.only; }
    else if (b.id === "clear") { plan.items = {}; S.only = false; return changed(); }
    else if (b.id === "save") W.pick = ["save"];
    else if (b.id === "undo") return undo();
    else if (b.id === "make") return make();
    else return;
    draw();
});
document.addEventListener("input", (e) => {
    if (e.target.id === "hinttext") $("#hintleft").textContent = D.choices.hintLength - e.target.value.length + " left";
    else if (e.target.id === "find") { S.search = e.target.value; draw(); }
    else if (e.target.id === "sheetfind") { S.find = e.target.value; sheet(); }
});
document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && (S.place || S.item || W.pick || W.ask)) { S.place = S.item = W.pick = W.ask = null; S.find = ""; sheet(); }
    if ((e.key === "Enter" || e.key === " ") && e.target.htmlFor === "planfile") { e.preventDefault(); $("#planfile").click(); }
});

// ---- Files, and the seed
function savePlan(secret) {
    const names = {};
    for (const c of D.checks) names[c.id] = `${c.area}: ${c.name}`;
    const a = document.createElement("a");
    const text = lozrPlan.text(plan, names);
    a.href = URL.createObjectURL(new Blob([secret ? lozrPlan.secret(text) : text], {type: "text/plain"}));
    a.download = (secret ? "LoZR_secret_plan_" : "LoZR_plan_") + plan.seed + ".txt";
    a.click();
}
$("#planfile").onchange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const loaded = lozrPlan.parse(await file.text());
    if (!lozrPlan.size(loaded)) return note("That file has no plan in it.");
    lozrPlan.save(loaded);
    if (loaded.secret) { location.href = "index.html#" + (loaded.settings || "").replace(/%/g, "%25"); return; }
    // (with its own settings; an older plan has none: with these)
    location.href = "plando.html?settings=" + encodeURIComponent(loaded.settings !== null ? loaded.settings : S.settings);
};
function make() {
    lozrPlan.save(plan);
    try { sessionStorage.setItem("lozrMakePlan", "1"); } catch (e) {}
    location.href = $("#back").href;
}
start();
