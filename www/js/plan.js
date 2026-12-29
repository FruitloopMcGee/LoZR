"use strict";
// The plan of the plando maker, kept in the browser's storage between plando.html and the main page:
// {seed: its world (plandoMaker.py), settings: what it was made with, items: {place: item}, ok: it can be won}
var lozrPlan = {
    load: function () {
        try { return JSON.parse(localStorage.getItem("lozrPlan")) || null; } catch (e) { return null; }
    },
    save: function (plan) {
        try { if (plan) localStorage.setItem("lozrPlan", JSON.stringify(plan)); else localStorage.removeItem("lozrPlan"); } catch (e) {}
    },
    count: function (plan) { return plan ? Object.keys(plan.items || {}).length : 0; },
    // The plan as a file (plan.py). names: {place: its name}, for whoever reads it
    text: function (plan, names) {
        var lines = [";Plando made with LoZR", "Seed: " + plan.seed, "Settings: " + (plan.settings || "")];
        Object.keys(plan.items).forEach(function (place) {
            if (names && names[place]) lines.push(";" + names[place].replace(/[\r\n]/g, " "));
            lines.push("Location:" + place + ": " + plan.items[place]);
        });
        return lines.join("\n") + "\n";
    },
    parse: function (text) {
        var plan = {seed: "", settings: null, items: {}};
        text.split(/\r?\n/).forEach(function (line) {
            var settings = line.match(/^Settings:\s*(.*)$/i);
            if (settings) { plan.settings = settings[1].trim(); return; }  // (a settings string can have ; and # in it)
            line = line.replace(/[;#].*$/, "").trim();
            var seed = line.match(/^Seed:\s*(\S+)$/i), place = line.match(/^Location:\s*([^:]+?)\s*:\s*(\w+)$/i);
            if (seed) plan.seed = seed[1];
            else if (place) plan.items[place[1]] = place[2].toUpperCase();
        });
        return plan;
    },
};
