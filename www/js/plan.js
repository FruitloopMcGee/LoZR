"use strict";
// The plan of the plando maker, kept in the browser's storage between plando.html and the main page:
// {seed: its world (plandoMaker.py), settings: what it was made with, items: {place: item}, world: {bosses: {D2: "HOT_HEAD"}, ...} (planworld.py),
// areas: {place: the area it was in then}, ok: it can be won}
var lozrPlan = {
    WORLD: {Boss: "bosses", Miniboss: "minibosses", Vanilla: "vanilla", Entrance: "entrances", Mix: "mix", Door: "doors"},
    load: function () {
        try { return JSON.parse(localStorage.getItem("lozrPlan")) || null; } catch (e) { return null; }
    },
    save: function (plan) {
        try { if (plan) localStorage.setItem("lozrPlan", JSON.stringify(plan)); else localStorage.removeItem("lozrPlan"); } catch (e) {}
    },
    count: function (plan) { return plan ? Object.keys(plan.items || {}).length : 0; },
    // How much of the world it chooses
    choices: function (plan) {
        return Object.values(plan && plan.world || {}).reduce(function (sum, some) { return sum + Object.keys(some).length; }, 0);
    },
    size: function (plan) { return lozrPlan.count(plan) + lozrPlan.choices(plan); },
    // The plan as a file (plan.py). names: {place: its name}, for whoever reads it
    text: function (plan, names) {
        var lines = [";Plando made with LoZR", "Seed: " + plan.seed, "Settings: " + (plan.settings || "")];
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
    parse: function (text) {
        var plan = {seed: "", settings: null, items: {}, world: {}, areas: {}}, said = "";
        text.split(/\r?\n/).forEach(function (line) {
            var settings = line.match(/^Settings:\s*(.*)$/i);
            if (settings) { plan.settings = settings[1].trim(); return; }  // (a settings string can have ; and # in it)
            if (/^;/.test(line)) said = line;  // (";Area: place", as text writes it)
            line = line.replace(/[;#].*$/, "").trim();
            var seed = line.match(/^Seed:\s*(\S+)$/i), place = line.match(/^Location:\s*([^:]+?)\s*:\s*(\w+)$/i);
            var choice = line.match(/^(Boss|Miniboss|Vanilla|Entrance|Mix|Door):\s*([\w-]+?)\s*:\s*(\w+)$/i);
            if (choice) {
                var kind = choice[1][0].toUpperCase() + choice[1].slice(1).toLowerCase(), name = lozrPlan.WORLD[kind];
                plan.world[name] = plan.world[name] || {};
                plan.world[name][kind == "Entrance" ? choice[2].toLowerCase() : choice[2].toUpperCase()] =
                    kind == "Entrance" ? choice[3].toLowerCase() : kind == "Mix" ? +choice[3] : choice[3].toUpperCase();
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
