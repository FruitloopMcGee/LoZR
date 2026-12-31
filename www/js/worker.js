"use strict";

importScripts("https://cdn.jsdelivr.net/pyodide/v0.23.0/full/pyodide.js");

var stdout = [];
function jsprint(...args)
{
    stdout.push(args.join(" "));
    self.postMessage({type: "stdout", message: args.join(" ")});
}

function reportProgress(percent, text)
{
    self.postMessage({type: "progress", percent: percent, text: text});
}

async function loadPyodideAndPackages() {
    reportProgress(0, "Starting Python");
    self.pyodide = await loadPyodide();
    reportProgress(1, "Loading Pillow");
    await self.pyodide.loadPackage("pillow")
    reportProgress(2, "Unpacking the randomizer");
    console.log("Loading ladxr.tar.gz");
    await self.pyodide.unpackArchive(await(await fetch("ladxr.tar.gz")).arrayBuffer(), "gztar");
    self.pyodide.runPython("import js;import builtins;builtins.print = js.jsprint;import progress;progress.set_callback(js.reportProgress)");
    self.pyladxr = self.pyodide.pyimport("main");
}
let pyodideReadyPromise = loadPyodideAndPackages();

self.onmessage = async (event) => {
    if (event.data.type == "check") {
        // The settings check under the Randomize button (settingsCheck.py): what will be changed, what won't generate
        try {
            await pyodideReadyPromise;
            if (!self.pycheck) self.pycheck = self.pyodide.pyimport("settingsCheck");
            self.postMessage({type: "check", short: event.data.short, result: JSON.parse(self.pycheck.check(event.data.short, event.data.rooms || ""))});
        } catch (error) {
            console.log("Settings check failed: " + error);
        }
        return;
    }
    if ((event.data.type || "").startsWith("plando")) {  // (plandoMaker.py, for js/plando.js)
        const type = event.data.type, opens = type == "plandoOpen", answer = {type: opens ? "plandoWorld" : type, thorough: event.data.thorough, dungeon: event.data.dungeon, id: event.data.id};
        try {
            await pyodideReadyPromise;
            if (opens) reportProgress(3, "Looking at the world");
            if (!self.pyplando) self.pyplando = self.pyodide.pyimport("plandoMaker");
            if (opens) {
                self.pyodide.FS.writeFile("/input.gbc", event.data.rom);
                answer.result = JSON.parse(self.pyplando.openWorld(event.data.settings, event.data.seed, "/input.gbc", event.data.world));
            } else if (type == "plandoChange") {
                answer.result = JSON.parse(self.pyplando.changeWorld(event.data.world));
            } else if (type == "plandoKit") {
                answer.result = JSON.parse(self.pyplando.kit());
            } else if (type == "plandoRoomKit") {
                answer.result = JSON.parse(self.pyplando.roomKit());
            } else if (type == "plandoRoomCheck") {
                answer.result = JSON.parse(self.pyplando.roomCheck(event.data.room));
            } else if (type == "plandoRooms") {
                answer.result = JSON.parse(self.pyplando.dungeonRooms(event.data.dungeon));
            } else if (type == "plandoFill") {
                answer.result = JSON.parse(self.pyplando.fillDungeon(event.data.dungeon, event.data.rooms, event.data.size, event.data.drawings || "{}"));
            } else if (type == "plandoDungeon") {
                answer.result = JSON.parse(self.pyplando.dungeonMap(event.data.dungeon));
            } else {
                answer.result = JSON.parse(self.pyplando.check(event.data.items, !!event.data.thorough, event.data.start || 0));
            }
        } catch (error) {
            answer.message = error.message || String(error);
        }
        self.postMessage(answer);
        return;
    }
    try {
        await pyodideReadyPromise;
    } catch (error) {
        self.postMessage({type: "done", id: event.data.id, success: false, message: "Starting the randomizer failed: " + error});
        return;
    }
    try {
        self.pyodide.FS.writeFile("/input.gbc", event.data["input.gbc"]);
        self.pyodide.FS.writeFile("/spoiler.txt", "");
        if ("plan.txt" in event.data) {
            self.pyodide.FS.writeFile("/plan.txt", event.data["plan.txt"]);
        }
        if ("rooms.txt" in event.data) {
            self.pyodide.FS.writeFile("/rooms.txt", event.data["rooms.txt"]);
        }
        if ("gfx.png" in event.data) {
            await pyodide.loadPackage("pillow");
            self.pyodide.FS.writeFile("gfx/custom.png", event.data["gfx.png"]);
        }
        stdout = [];
        reportProgress(3, "Starting");
        console.log("Started randomizer:", event.data.args)
        self.pyladxr.main(["/input.gbc", "--output", "/output.gbc", "--spoilerfilename", "/spoiler.txt"].concat(event.data["args"]));
        var seed = "???", seedName = "";
        for(var line of stdout) {
            if (line.startsWith("Seed:"))
                seed = line.substr(5).trim();
            else if (line.startsWith("Seed name:"))
                seedName = line.substr(10).trim();
        }
        seedName = seedName || seed;
        console.log(`Randomizer finished for seed: ${seed}`)
        var ext = ".gbc";
        self.postMessage({type: "done", id: event.data.id, success: true, seed: seed, seedName: seedName, romFilename: "LADXR_" + seed + ext, rom: pyodide.FS.readFile("/output.gbc"), spoiler: pyodide.FS.readFile("/spoiler.txt", {"encoding": "utf8"})});
    } catch (error) {
        // (it stopped by itself and said why: main.py)
        const why = [].concat(stdout).map(String).filter((line) => !line.startsWith("Short settings string"));
        const message = /SystemExit[^\n]*\s*$/.test(error.message) && why.length ? why[why.length - 1] : stdout + "\n" + error.message;
        self.postMessage({type: "done", id: event.data.id, success: false, message: message});
    }
};
