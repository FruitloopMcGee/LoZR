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
            self.postMessage({type: "check", short: event.data.short, result: JSON.parse(self.pycheck.check(event.data.short))});
        } catch (error) {
            console.log("Settings check failed: " + error);
        }
        return;
    }
    if (event.data.type == "plandoOpen" || event.data.type == "plandoCheck") {  // (plandoMaker.py, for js/plando.js)
        const opens = event.data.type == "plandoOpen", answer = {type: opens ? "plandoWorld" : "plandoCheck", thorough: event.data.thorough};
        try {
            await pyodideReadyPromise;
            if (opens) reportProgress(3, "Looking at the world");
            if (!self.pyplando) self.pyplando = self.pyodide.pyimport("plandoMaker");
            if (opens) {
                self.pyodide.FS.writeFile("/input.gbc", event.data.rom);
                answer.result = JSON.parse(self.pyplando.openWorld(event.data.settings, event.data.seed, "/input.gbc"));
            } else {
                answer.result = JSON.parse(self.pyplando.check(event.data.items, !!event.data.thorough));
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
        self.postMessage({type: "done", id: event.data.id, success: false, message: stdout + "\n" + error.message});
    }
};
