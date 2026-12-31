"use strict";
// The plan of the plando maker, kept in the browser's storage between plando.html and the main page:
// {seed: its world (plandoMaker.py), settings: what it was made with, items: {place: item}, world: {bosses: {D2: "HOT_HEAD"}, ...} (planworld.py),
// areas: {place: the area it was in then}, ok: it can be won}
var lozrPlan = {
    WORLD: {Boss: "bosses", Miniboss: "minibosses", Vanilla: "vanilla", Entrance: "entrances", Mix: "mix", Door: "doors",
        Drawing: "drawings", Room: "rooms", Shut: "shut", Price: "prices", Cave: "caves", Bingo: "bingo", Hint: "hints", Pool: "pool"},
    SECRET: "LoZR secret plan",
    load: function () {
        try { return JSON.parse(localStorage.getItem("lozrPlan")) || null; } catch (e) { return null; }
    },
    save: function (plan) {
        try { if (plan) localStorage.setItem("lozrPlan", JSON.stringify(plan)); else localStorage.removeItem("lozrPlan"); } catch (e) {}
    },
    count: function (plan) { return plan ? Object.keys(plan.items || {}).length : 0; },
    // How much of the world it chooses
    choices: function (plan) {
        var world = plan && plan.world || {};
        return Object.keys(world).reduce(function (sum, name) {  // (a dungeon that is built counts once)
            var keys = Object.keys(world[name]);
            if (name == "drawings") return sum;  // (rooms has them)
            return sum + (name == "rooms" ? new Set(keys.map(function (key) { return key.slice(0, 2); })).size : keys.length);
        }, 0);
    },
    stored: function (key) {
        try { var list = JSON.parse(localStorage.getItem(key)); return Array.isArray(list) ? list : []; } catch (e) { return []; }
    },
    // His lists of rooms (js/plandolists.js), and which of them the setting customrooms uses (their ids; none: all rooms)
    lists: function () { return lozrPlan.stored("lozrRoomLists"); },
    chosen: function () {
        var some = lozrPlan.stored("lozrRoomMix");
        return lozrPlan.lists().filter(function (list) { return some.includes(list.id); });
    },
    choose: function (ids) { try { localStorage.setItem("lozrRoomMix", JSON.stringify(ids)); } catch (e) {} },
    // The rooms that he drew or got (js/plandoroom.js), for that setting
    rooms: function () {
        var some = lozrPlan.chosen(), ids = new Set([].concat.apply([], some.map(function (list) { return list.rooms; })));
        return lozrPlan.stored("lozrRooms").filter(function (room) { return room.code && (!some.length || ids.has(room.id)); }).map(function (room) { return room.code; });
    },
    size: function (plan) { return lozrPlan.count(plan) + lozrPlan.choices(plan); },
    // The plan as a file (plan.py). names: {place: its name}, for whoever reads it
    text: function (plan, names) {
        var lines = [";Plando made with LoZR", "Seed: " + plan.seed, "Settings: " + (plan.settings || "")];
        if (plan.ok === false) lines.push("Forced: 1");
        Object.keys(lozrPlan.WORLD).forEach(function (kind) {
            var some = (plan.world || {})[lozrPlan.WORLD[kind]] || {};
            Object.keys(some).forEach(function (what) { lines.push(kind + ":" + what + ": " + some[what]); });
        });
        Object.keys(plan.items).forEach(function (place) {
            if (names && names[place]) lines.push(";" + names[place].replace(/[\r\n]/g, " "));
            lines.push("Location:" + place + ": " + plan.items[place]);
        });
        return lines.join("\n") + "\n";
    },
    // Scrambled, for someone who should not read it (plan.py readSecret). Not safe: only out of sight
    secret: function (text) {
        var key = 0x5A, bytes = new TextEncoder().encode(text), out = "";
        for (var n = 0; n < bytes.length; n++) {
            var byte = bytes[n] ^ key;
            out += String.fromCharCode(byte);
            key = key * 5 + byte + 0x3B & 0xFF;
        }
        return lozrPlan.SECRET + "\n" + btoa(out).replace(/(.{76})/g, "$1\n") + "\n";
    },
    open: function (text) {
        var data = atob(text.split(/\r?\n/).slice(1).join("")), key = 0x5A, bytes = new Uint8Array(data.length);
        for (var n = 0; n < data.length; n++) {
            var byte = data.charCodeAt(n);
            bytes[n] = byte ^ key;
            key = key * 5 + byte + 0x3B & 0xFF;
        }
        return new TextDecoder().decode(bytes);
    },
    parse: function (text) {
        if (text.startsWith(lozrPlan.SECRET)) {
            var hidden = lozrPlan.parse(lozrPlan.open(text));
            hidden.secret = true;
            return hidden;
        }
        var plan = {seed: "", settings: null, items: {}, world: {}, areas: {}}, said = "";
        text.split(/\r?\n/).forEach(function (line) {
            var settings = line.match(/^Settings:\s*(.*)$/i);
            if (settings) { plan.settings = settings[1].trim(); return; }  // (a settings string can have ; and # in it)
            var hint = line.match(/^Hint:\s*(\w+)\s*:\s*(.*)$/i);
            if (hint) { (plan.world.hints = plan.world.hints || {})[hint[1].toUpperCase()] = hint[2].trim(); return; }
            if (/^Forced: 1/i.test(line)) { plan.ok = false; return; }
            if (/^;/.test(line)) said = line;  // (";Area: place", as text writes it)
            line = line.replace(/[;#].*$/, "").trim();
            var seed = line.match(/^Seed:\s*(\S+)$/i), place = line.match(/^Location:\s*([^:]+?)\s*:\s*(\w+)$/i);
            var choice = line.match(/^(Boss|Miniboss|Vanilla|Entrance|Mix|Door|Room|Shut|Price|Cave|Bingo|Pool):\s*([\w-]+?)\s*:\s*([\w+-]+)$/i);
            if (choice) {
                var kind = choice[1][0].toUpperCase() + choice[1].slice(1).toLowerCase(), name = lozrPlan.WORLD[kind];
                plan.world[name] = plan.world[name] || {};
                plan.world[name][kind == "Entrance" || kind == "Cave" ? choice[2].toLowerCase() : choice[2].toUpperCase()] =
                    kind == "Entrance" ? choice[3].toLowerCase() : /Mix|Price|Pool/.test(kind) ? +choice[3] : choice[3].toUpperCase();
            } else if (seed) plan.seed = seed[1];
            else if (place) {
                plan.items[place[1]] = place[2].toUpperCase();
                if (/^;[^:]+: /.test(said)) plan.areas[place[1]] = said.slice(1, said.indexOf(": "));
                said = "";
            }
        });
        return plan;
    },
};
