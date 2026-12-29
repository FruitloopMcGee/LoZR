"use strict";
// The World tab of the plando maker (js/plando.js): bosses, minibosses, entrances, and the dungeons' doors on their maps.
// Every choice goes to the worker first (plandoMaker.py changeWorld), which refuses what does not work.

const W = {page: null, open: new Set(["bosses"]), dungeon: null, door: null, maps: {}, busy: false, refused: "", ask: null, chosenOnly: false};
const KINDS = [["OPEN", "Open", null], ["KEY", "Small key", "smallkey"], ["BOMB", "Bomb wall", "bomb"], ["NIGHTMARE", "Boss door", "nightmarekey"]];
const world = () => plan.world, some = (name) => world()[name] || {}, howMany = (name) => Object.keys(some(name)).length;
const named = (list, id) => (list.find((x) => x.id === id) || {name: id}).name;
const bossPic = (id) => { const b = D.choices.bossList.find((x) => x.id === id); return b && b.picture !== null ? `<img class="boss" src="${W.bosses[b.picture]}" alt="">` : ""; };

function bossPicture(data) {
    const bin = atob(data.rgba), canvas = document.createElement("canvas");
    canvas.width = data.w; canvas.height = data.h;
    const image = canvas.getContext("2d").createImageData(data.w, data.h);
    for (let n = 0; n < bin.length; n++) image.data[n] = bin.charCodeAt(n);
    canvas.getContext("2d").putImageData(image, 0, 0);
    return canvas.toDataURL();
}

// ---- Asking for another world. next: the plan's world with the change
let changes = 0;
function change(next, then) {
    if (W.busy) return;
    for (const name of Object.keys(next)) if (!Object.keys(next[name]).length) delete next[name];
    W.busy = true; W.refused = ""; W.next = next; W.then = then; changes++;
    draw();
    worker.postMessage({type: "plandoChange", world: JSON.stringify(next), id: changes});
}
const withChoice = (name, what, value) => {
    const next = JSON.parse(JSON.stringify(world()));
    next[name] = next[name] || {};
    if (value) next[name][what] = value; else delete next[name][what];
    return next;
};
function worldChanged(d) {
    W.busy = false;
    const r = d.result || {error: "Something went wrong: " + d.message};
    if (r.error) { W.refused = r.error; return draw(); }
    plan.world = W.next;
    const fitted = Object.keys(plan.items).filter(fitsThere);
    Object.assign(D, r);
    if (W.then) W.then();
    W.maps = {};
    keepItems(fitted);
    changed();
}
function dungeonMapped(d) {
    if (d.id !== changes) return;  // (of the world before)
    if (!d.result) { W.refused = "The map could not be drawn: " + d.message; return draw(); }
    W.maps[d.dungeon] = d.result;
    draw();
}

// ---- What is shown
const section = (id, title, n, of) => `<button class="area${W.open.has(id) ? " open" : ""}" data-section="${id}"><i>&#9654;</i><span>${title}</span><small>${n ? `<b>${n} chosen</b>${of ? " of " + of : ""}` : of || ""}</small></button>`;
const line = (attribute, name, small, chosen, now, picture) => `<button class="row flat${chosen ? " set" : ""}" ${attribute}><span>${esc(name)}${small ? `<small>${esc(small)}</small>` : ""}</span>` +
    (chosen ? `<b>${esc(chosen)}</b>` : `<em>${esc(now || "Random")}</em>`) + (picture || "") + "</button>";

function worldTab() {
    if (W.page === "entrances") return entrancePage();
    if (W.page === "doors") return doorPage();
    const c = D.choices;
    let html = c.bosses.length ? section("bosses", "Bosses", howMany("bosses"), c.bosses.length) : "";
    if (W.open.has("bosses")) html += c.bosses.map((b) => {
        const chosen = some("bosses")[b.id];
        return line(`data-boss="${b.id}"`, b.name, "", chosen && named(c.bossList, chosen), b.now && named(c.bossList, b.now), bossPic(chosen || b.now));
    }).join("");
    if (c.minibosses.length) html += section("minibosses", "Minibosses", howMany("minibosses"), c.minibosses.length);
    if (W.open.has("minibosses")) html += c.minibosses.map((b) => {
        const chosen = some("minibosses")[b.id];
        return line(`data-miniboss="${b.id}"`, b.name, "", chosen && named(c.minibossList, chosen), b.now && named(c.minibossList, b.now));
    }).join("");
    if (c.entrances.length) html += section("entrances", "Entrances", howMany("entrances"), c.entrances.length);
    if (c.doorDungeons.length) html += section("doors", "Dungeon doors", howMany("doors") + howMany("mix") + howMany("vanilla"), "");
    return html || `<p class="wait">Nothing to choose with these settings.</p>`;
}
const backRow = (title) => `<button class="back" data-back="1">&lsaquo; World</button><p class="here">${title}</p>`;

function entrancePage() {
    const c = D.choices, find = S.search.trim().toLowerCase(), chosen = some("entrances");
    const list = c.entrances.filter((e) => (!W.chosenOnly || chosen[e.id]) && (!find || (e.name + " " + e.area + " " + (chosen[e.id] ? named(c.places, chosen[e.id]) : "")).toLowerCase().includes(find)));
    return backRow("Entrances") + (c.oneWay ? `<p class="note">With these settings the way out can lead somewhere else. You choose the way in.</p>` : "") + list.map((e) => {
        const to = chosen[e.id];
        return line(`data-entrance="${e.id}"`, e.name, e.area, to && "leads to " + named(c.places, to), e.now && (e.now === e.id ? "Normal" : "leads to " + named(c.places, e.now)));
    }).join("") + (list.length ? "" : `<p class="wait">${W.chosenOnly && !find ? "You have not chosen any yet." : "No door with that name."}</p>`);
}

function doorPage() {
    const c = D.choices, n = W.dungeon, map = W.maps[n], vanilla = !c.changing.includes(n), mixed = c.crossed.includes(n), chosen = some("doors");
    let html = backRow("Dungeon doors") + `<div class="dungeons">` + c.doorDungeons.map((d) => `<button data-doors="${d}" class="${d === n ? "on" : ""}">D${d}</button>`).join("") + `</div>` + `<p class="here">${esc(D.dungeons[n])}</p>`;
    if (c.crossedOn || c.doorsRandom) html += `<div class="switch"><button data-vanilla="NO" class="${vanilla ? "" : "on"}">${c.crossedOn ? "Mixed" : "Random doors"}</button><button data-vanilla="YES" class="${vanilla ? "on" : ""}">Vanilla</button></div>`;
    if (!map) return html + `<div class="wait"><p>Drawing the map</p><progress></progress></div>`;
    map.floors.forEach((floor, number) => {
        if (map.floors.length > 1) html += `<p class="floor">Floor ${number + 1}</p>`;
        html += `<div class="dmap"><img class="rooms" src="data:image/png;base64,${floor.picture}" alt="">` + floor.doors.map((d) => {
            const kind = KINDS.find((k) => k[0] === chosen[d.id]);
            return `<button data-door="${d.id}" class="${kind ? "set" : ""}${d.id === W.door ? " on" : ""}" style="left:${d.x}%;top:${d.y}%" aria-label="Doorway ${d.id}">${kind ? kind[2] ? `<img src="${icons[kind[2]]}" alt="">` : "" : c.doorsRandom && !vanilla ? "?" : "&middot;"}</button>`;
        }).join("") + "</div>";
    });
    const door = map.floors.flatMap((f) => f.doors).find((d) => d.id === W.door);
    if (door) {
        const now = chosen[door.id];
        html += `<p class="here">This doorway</p><div class="kinds"><button data-kind="" class="${now ? "" : "on"}">${c.doorsRandom && !vanilla ? "<i>?</i>Random" : "<i>&middot;</i>Normal"}</button>` +
            KINDS.filter((k) => (k[0] !== "KEY" || c.keys) && (k[0] !== "BOMB" || door.bomb) && (k[0] !== "NIGHTMARE" || c.bossDoor && n)).map((k) =>
                `<button data-kind="${k[0]}" class="${now === k[0] ? "on" : ""}">${k[2] ? `<img src="${icons[k[2]]}" alt="">` : ""}${k[1]}</button>`).join("") + "</div>";
    } else html += `<p class="note">Tap a circle on the map to choose what that doorway is.</p>`;
    if (c.keys) html += `<p class="note">${esc(D.dungeons[n])} takes ${map.locks} small key${map.locks === 1 ? "" : "s"} like this${map.blocks ? ` (${map.blocks} for key blocks)` : ""}. The randomizer hides them, or you place them under Places.</p>`;
    if (mixed) html += `<div class="mix">${c.mixAlone ? `<button data-mix="D${n}">Mix this dungeon again</button>` : ""}<button data-mix="ALL">Mix all again</button></div><p class="hint">Mixing resets all edits and placements made in the dungeons it mixes.</p>`;
    return html;
}

// ---- The sheet: who or where for a choice
function worldSheet() {
    const c = D.choices, find = S.find.trim().toLowerCase(), [name, id] = W.pick;
    const now = some(name)[id], fits = (x) => !find || x.name.toLowerCase().includes(find);
    if (name === "entrances") {
        const list = c.places.filter(fits), taken = Object.fromEntries(Object.entries(some(name)).map(([door, to]) => [to, door]));
        const door = c.entrances.find((e) => e.id === id);
        return (find ? "" : `<button class="any${now ? "" : " on"}" data-choose="">${door && door.now ? "Normal: not chosen" : "Random: the randomizer picks"}</button>`) + `<h3>Leads to</h3>` + list.map((p) =>
            `<button class="row${now === p.id ? " set" : ""}" data-choose="${p.id}"><span>${esc(p.name)}</span><em>${!c.shared && taken[p.id] && taken[p.id] !== id ? "from " + esc(named(c.entrances, taken[p.id])) : ""}</em></button>`).join("") + (list.length ? "" : "<p>No place with that name.</p>");
    }
    const list = (name === "bosses" ? c.bossList : c.minibossList).filter(fits), place = c[name].find((x) => x.id === id);
    return (find ? "" : `<button class="any${now ? "" : " on"}" data-choose="">${place.now ? "Normal: not chosen" : "Random: the randomizer picks"}</button>`) + `<h3>${name === "bosses" ? "Bosses" : "Minibosses"}</h3><div class="grid">` + list.map((b) =>
        `<button class="${now === b.id ? "on" : ""}" data-choose="${b.id}">${name === "bosses" ? bossPic(b.id) : ""}${esc(b.name)}${b.once ? "<small>only once</small>" : ""}</button>`).join("") + "</div>";
}
function worldTitle() {
    const [name, id] = W.pick, c = D.choices;
    if (name === "entrances") { const e = c.entrances.find((x) => x.id === id); return [e.name, e.area]; }
    const place = c[name].find((x) => x.id === id);
    return [(name === "bosses" ? "Boss of " : "Miniboss of ") + place.name, name === "bosses" ? "Drops what the boss there drops" : ""];
}
function choose(value) {
    const [name, id] = W.pick, next = withChoice(name, id, value), c = D.choices;
    const once = name === "entrances" ? !c.shared : name === "bosses" && (c.bossList.find((b) => b.id === value) || {}).once;
    if (value && once) for (const other of Object.keys(next[name])) if (other !== id && next[name][other] === value) delete next[name][other];
    W.pick = null; S.find = "";
    if (value === (some(name)[id] || "")) return draw();
    change(next);
}

// ---- Taps. true: it was for this tab
function worldTap(d) {
    if (d.answer === "list") W.ask.open = !W.ask.open;
    else if (d.answer) { const go = W.ask.go; W.ask = null; if (d.answer === "yes") go(); }
    else if (d.section) {
        if (d.section === "entrances" || d.section === "doors") {
            W.page = d.section; W.door = null; S.search = $("#find").value = ""; W.chosenOnly = false; window.scrollTo(0, 0);
            if (d.section === "doors" && !D.choices.doorDungeons.includes(W.dungeon)) W.dungeon = D.choices.doorDungeons[0];
        } else if (W.open.has(d.section)) W.open.delete(d.section); else W.open.add(d.section);
    }
    else if (d.back) { W.page = null; window.scrollTo(0, 0); }
    else if (d.boss) W.pick = ["bosses", d.boss];
    else if (d.miniboss) W.pick = ["minibosses", d.miniboss];
    else if (d.entrance) W.pick = ["entrances", d.entrance];
    else if ("choose" in d) choose(d.choose);
    else if (d.doors) { W.dungeon = +d.doors; W.door = null; }
    else if (d.door) W.door = d.door;
    else if ("kind" in d) {
        const next = withChoice("doors", W.door, d.kind), here = W.maps[W.dungeon].floors.flatMap((f) => f.doors.map((x) => x.id));
        if (d.kind === "NIGHTMARE") for (const id of here) if (id !== W.door && next.doors[id] === "NIGHTMARE") delete next.doors[id];  // (one each)
        if (d.kind !== (some("doors")[W.door] || "")) change(next);
    }
    else if (d.vanilla) {
        if ((d.vanilla === "YES") === !D.choices.changing.includes(W.dungeon)) return true;
        const next = withChoice("vanilla", "D" + W.dungeon, d.vanilla), name = D.dungeons[W.dungeon];
        if (D.choices.crossedOn) next.mix = next.mix && next.mix.ALL ? {ALL: next.mix.ALL} : {};
        const mixes = D.choices.crossedOn, title = d.vanilla === "YES" ? `Make ${name} vanilla?` : mixes ? `Mix ${name} too?` : `Random doors in ${name}?`;
        careful(next, mixes ? mixed(W.dungeon) : [W.dungeon], mixes, title, mixes ? "This mixes all dungeons again. It will reset all edits and placements made in the mixed dungeons." :
            "This will reset all doors you chose here.", d.vanilla === "YES" ? "Make it vanilla" : "Change it");
    }
    else if (d.mix) {
        const next = withChoice("mix", d.mix, (some("mix")[d.mix] || 0) + 1);
        if (d.mix === "ALL") next.mix = {ALL: next.mix.ALL};
        const all = d.mix === "ALL";
        careful(next, all ? mixed() : [W.dungeon], true, all ? "Mix all dungeons again?" : `Mix ${D.dungeons[W.dungeon]} again?`,
            all ? "Mixing all dungeons will reset all edits and placements made in them." : "Mixing this dungeon will reset all edits and placements made here.", "Mix again");
    }
    else return false;
    return true;
}
// A change that gives dungeons other rooms or doors: all edits there come off the plan. Asks first, if there are any.
// dungeons: which. items: what is placed there, too (else only the doors)
function careful(next, dungeons, withItems, title, text, yes) {
    const lost = {}, add = (n, line) => (lost[n] = lost[n] || []).push(line), chosen = some("doors"), taken = [];
    for (const id of Object.keys(chosen)) {
        const [n, where] = D.choices.ways[id] || [W.dungeon, "doorway"];
        if (!dungeons.includes(n)) continue;
        delete next.doors[id];
        add(n, `${chosen[id] === "OPEN" ? "Open door" : KINDS.find((k) => k[0] === chosen[id])[1]} at the ${where}`);
    }
    for (const c of withItems ? D.checks : []) if (dungeons.includes(c.dungeon) && plan.items[c.id]) {
        taken.push(c.id);
        add(c.dungeon, `${items[plan.items[c.id]].dungeon === c.dungeon ? items[plan.items[c.id]].name : fullName(plan.items[c.id])} at ${c.name}`);
    }
    for (const name of Object.keys(some("mix"))) if (name !== "ALL" && !(next.mix || {})[name]) add(+name[1], "Your own mix of its rooms");
    const go = () => change(next, () => { W.door = null; for (const id of taken) delete plan.items[id]; });
    if (!Object.keys(lost).length) return go();
    W.ask = {title: title, text: text, lost: lost, yes: yes, go: go, open: false};
}
const mixed = (...more) => [...D.choices.crossed, ...more];
function askSheet() {
    const a = W.ask, order = Object.keys(a.lost).map(Number).sort((x, y) => (x || 9) - (y || 9)), n = order.reduce((sum, d) => sum + a.lost[d].length, 0);
    return `<div role="alertdialog" aria-label="${esc(a.title)}"><div class="head"><div><h2>${esc(a.title)}</h2></div></div><div class="pick"><p class="warning">${esc(a.text)}</p>
        <button class="area${a.open ? " open" : ""}" data-answer="list"><i>&#9654;</i><span>What will be reset</span><small>${n}</small></button>` +
        (a.open ? order.map((d) => (order.length > 1 ? `<h3>${esc(D.dungeons[d])}</h3>` : "") + `<ul>${a.lost[d].map((line) => `<li>${esc(line)}</li>`).join("")}</ul>`).join("") : "") +
        `</div><div class="answers"><button data-answer="no">Keep my edits</button><button data-answer="yes" class="go">${esc(a.yes)}</button></div></div>`;
}
// The map that is shown, if it is not there yet
let mapAsked = "";
function askMap() {
    const key = changes + " " + W.dungeon;
    if (S.tab !== "world" || W.page !== "doors" || W.maps[W.dungeon] || W.busy || mapAsked === key) return;
    mapAsked = key;
    worker.postMessage({type: "plandoDungeon", dungeon: W.dungeon, id: changes});
}
