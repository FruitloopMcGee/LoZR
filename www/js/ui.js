"use strict";

var worker;
var spoilerContent;
var romArray;
var storedRomArray;

function ID(s) { return document.getElementById(s); }

function getShareLink(data) {
    var seedProvided = !ID("seed").value == "";
    if(!seedProvided)
        ID("seed").value = data.seed;
    var hash = '#' + generateSettingsString(function(s) { return !s.aesthetic; });
    for(var s of options) {
        if (!s.aesthetic) continue;
        if (typeof(s.default) != 'boolean') continue;
        if (!s.default) continue;
        hash += s.short_key;
    }
    if(!seedProvided)
        ID("seed").value = "";
    var l = document.location;
    return l.origin + l.pathname + l.search + encodeURI(hash); // (a seed can have spaces; decodeSettingsHash reads it back)
}

function getRomArray() {
    return romArray;
}

async function seedComplete(data) {
    ID("generatingdialog").checked = false;

    if (data.success)
    {
        ID("seeddonedialog").checked = true;

        var blob = new Blob([data.rom], {type: "application/octet-stream"});
        downloadRom(data.seedName ? "LADXR_" + seedFileName(data.seedName) + ".gbc" : data.romFilename, blob);

        if (ID("seedSpan"))
            ID("seedSpan").innerText = data.seedName || data.seed;
        if (ID("shareseed")) {
            ID("shareseed").value = getShareLink(data);
        }

        spoilerContent = data.spoiler;

        ["spoilerButton", "spoilerViewButton"].forEach(function (id) {
            if (ID(id))
                ID(id).style.display = spoilerContent ? '' : 'none';
        });

        if (ID("magpieLink")) {
            ID("magpieLink").href = `https://magpietracker.us/?shortString=${encodeURIComponent(document.location.hash)}`;
        }
    }
    else
    {
        ID("errordialog").checked = true;
        if (data.message)
            ID("failureMessage").innerText = data.message;
        else if (typeof data === "string")
            ID("failureMessage").innerText = data;
        else
            ID("failureMessage").innerText = JSON.stringify(data, null, 4);
    }
}

function seedStdout(message)
{
    console.log(message);
}

// A seed's name in a file name: plain letters (seedname.py fileName)
function seedFileName(name)
{
    return name.normalize("NFD").replace(/\p{M}/gu, "").replace(/[^ -~]|[<>:"\/\\|?*]/gu, "_").replace(/^[. ]+|[. ]+$/g, "") || "_";
}

function downloadRom(filename, blob)
{
    var element = document.createElement('a');
    element.href = window.URL.createObjectURL(blob);
    element.download = filename;
    element.click();
}

function downloadSpoilers()
{
    var seed = ID("seedSpan").innerText;
    var fileExtension = ID("spoilerformat").value === "text" ? ".txt" : ".json";

    var element = document.createElement('a');
    element.href = 'data:text/plain;charset=utf-8,' + encodeURIComponent(spoilerContent);
    element.download = "LADXR_" + seedFileName(seed) + fileExtension;
    element.click();
}

// Spoiler viewer: areas, then their locations; each item stays hidden until tapped.
function parseSpoilers(content)
{
    var areas = {}, other = [];
    function add(area, location, item, sphere) {
        if (!areas[area]) areas[area] = [];
        areas[area].push({location: location, item: item, sphere: sphere});
    }
    var json = null;
    try { json = JSON.parse(content); } catch (e) {}
    if (json && typeof json === "object") {
        (json.accessibleItems || []).concat(json.inaccessibleItems || []).forEach(function (i) {
            add(i.area || "Other", i.locationName, i.itemName, i.sphere);
        });
        Object.keys(json.entrances || {}).forEach(function (k) { other.push(k + ": " + json.entrances[k]); });
        ["lostWoods", "enemySwaps", "eggPath", "crossedDoors", "shopPrices"].forEach(function (k) {
            (json[k] || []).forEach(function (line) { other.push(typeof line === "string" ? line : JSON.stringify(line)); });
        });
    } else {
        content.split("\n").forEach(function (line) {
            var m = line.match(/^\s*(\S+) at (.+?) - (.+) \(Sphere (\d+)\)\s*$/);
            if (m) add(m[2], m[3], m[1], m[4]);
            else if (line.trim()) other.push(line.trim());
        });
    }
    return {areas: areas, other: other};
}

function itemName(name)
{
    // POWER_BRACELET -> Power bracelet
    if (!/^[A-Z0-9_]+$/.test(name)) return name;
    var text = name.replace(/_/g, " ").toLowerCase();
    return text.charAt(0).toUpperCase() + text.slice(1);
}

function viewSpoilers()
{
    var data = parseSpoilers(spoilerContent || "");
    var overlay = document.createElement("div");
    overlay.style.cssText = "position:fixed;inset:0;z-index:100000;background:var(--back-color);color:var(--fore-color);overflow:auto;padding:12px;box-sizing:border-box;font-size:16px";
    var title = document.createElement("div");
    title.style.cssText = "display:flex;align-items:center;justify-content:space-between;margin-bottom:8px";
    var heading = document.createElement("h3");
    heading.style.margin = "0";
    var close = document.createElement("button");
    close.textContent = "Close";
    close.onclick = function () { overlay.remove(); };
    title.appendChild(heading);
    title.appendChild(close);
    var list = document.createElement("div");
    overlay.appendChild(title);
    overlay.appendChild(list);
    document.body.appendChild(overlay);

    function row(text, onclick) {
        var b = document.createElement("button");
        b.style.cssText = "display:block;width:100%;text-align:left;margin:4px 0;padding:10px;white-space:normal";
        b.textContent = text;
        b.onclick = onclick;
        list.appendChild(b);
        return b;
    }
    function showAreas() {
        heading.textContent = "Spoiler";
        list.innerHTML = "";
        Object.keys(data.areas).sort().forEach(function (area) {
            row(area + " (" + data.areas[area].length + ")", function () { showArea(area); });
        });
        if (data.other.length)
            row("Other (" + data.other.length + ")", showOther);
    }
    function reveal(b, label, value) {
        var shown = false;
        b.textContent = label + ": tap to show";
        b.onclick = function () {
            shown = !shown;
            b.textContent = label + ": " + (shown ? itemName(value) : "tap to show");
        };
    }
    function back() { row("< Areas", showAreas).style.fontWeight = "bold"; }
    function showArea(area) {
        heading.textContent = area;
        list.innerHTML = "";
        back();
        data.areas[area].slice().sort(function (a, b) { return a.location < b.location ? -1 : 1; }).forEach(function (l) {
            reveal(row("", null), l.location, l.item);
        });
        overlay.scrollTop = 0;
    }
    function showOther() {
        heading.textContent = "Other";
        list.innerHTML = "";
        back();
        data.other.forEach(function (line) {
            var i = line.indexOf(":");
            if (i > 0 && i < line.length - 1) reveal(row("", null), line.slice(0, i), line.slice(i + 1).trim());
            else row(line, null);
        });
        overlay.scrollTop = 0;
    }
    showAreas();
}

// Progress reported by the randomizer (see progress.py and worker.js)
var progressState = null;

function startProgress()
{
    progressState = {start: Date.now(), last: Date.now(), percent: 0, text: "", real: false};
    if (ID("generatingprogress")) ID("generatingprogress").value = 0;
    if (ID("generatingstatus")) ID("generatingstatus").innerText = "";
    updateProgressStatus();
}

function seedProgress(data)
{
    if (!progressState) return;
    progressState.real = true;
    progressState.last = Date.now();
    progressState.percent = data.percent;
    progressState.text = data.text;
    if (ID("generatingprogress")) ID("generatingprogress").value = data.percent * 10;
    if (ID("generatingtext")) ID("generatingtext").innerText = data.text + " (" + data.percent + "%)";
    updateProgressStatus();
}

function updateProgressStatus()
{
    if (!progressState || !ID("generatingdialog").checked) return;
    var now = Date.now();
    var elapsed = Math.round((now - progressState.start) / 1000);
    var idle = Math.round((now - progressState.last) / 1000);
    var status = elapsed + " s";
    if (idle >= 30)
        status += " - no progress for " + idle + " s. It may be stuck: if this keeps going, close and restart the app.";
    else if (idle >= 10)
        status += " - still working on this step...";
    if (ID("generatingstatus")) ID("generatingstatus").innerText = status;
    setTimeout(updateProgressStatus, 500);
}

function randomGenerationString()
{
    if (progressState && progressState.real)
        return;
    if (Math.random() < 0.8)
    {
        var items = ["Power bracelet", "Shield", "Bow", "Hookshot", "Magic Rod", "Pegasus Boots", "Ocarina", "Feather", "Shovel", "Magic Powder", "Bomb", "Sword", "Flippers", "Medicine", "Tail Key", "Angler Key", "Face Key", "Bird Key", "Slime Key", "Gold Leaf", "Rupees", "Seashell", "Message", "Gel", "Boomerang", "Heart Piece", "Bowwow", "Arrows", "Single Arrow", "Max Powder Upgrade", "Max Bombs Upgrade", "Max Arrows Upgrade", "Red Tunic", "Blue Tunic", "Heart Container", "Toadstool", "Small Key", "Nightmare Key", "Map", "Compass", "Stone Beak", "Instrument"];
        var item = items[Math.floor(Math.random() * items.length)];
        var prefixes = ["Placing", "Considering", "Shuffling", "Moving", "Randomizing", "Hiding"];
        var prefix = prefixes[Math.floor(Math.random() * prefixes.length)];
        ID("generatingtext").innerText = prefix + " " + item;
    } else {
        ID("generatingtext").innerText = "Shuffling D" + Math.floor(Math.random() * 8);
    }
    if (ID("generatingdialog").checked)
        setTimeout(randomGenerationString, 1000);
}

function updateSettingsVisibility() {
    for(var s of options) {
        if (!s.visible_if) continue;
        var e = ID(s.key);
        if (!e) continue;
        var p = e.parentNode.parentNode;
        // [setting, value...], or a list of these: any of them
        var rules = (Array.isArray(s.visible_if[0]) ? s.visible_if : [s.visible_if]).filter(function (rule) { return ID(rule[0]); });
        if (!rules.length) continue;
        var shown = rules.some(function (rule) {
            var r = ID(rule[0]);
            return rule.slice(1).includes(r.value) && !r.parentNode.parentNode.classList.contains("hidden");
        });
        p.classList.toggle("hidden", !shown);
    }
}

// The setting Custom rooms, when it does something (it needs Crossed doors)
function customRoomsOn() {
    var e = ID("customrooms");
    return typeof lozrPlan != "undefined" && !!e && !!e.value && !e.parentNode.parentNode.classList.contains("hidden");
}

// Under the setting: which rooms it uses, all or those of some lists (js/plandolists.js)
function showRoomLists() {
    var box = ID("roomsnote"), chosen = lozrPlan.chosen().map(function (list) { return list.id; }), rooms = lozrPlan.rooms().length, all = lozrPlan.stored("lozrRooms").length;
    box.style.color = rooms ? "inherit" : "";
    box.textContent = !all ? "You have no rooms yet. Draw some in the plando maker: World, Your rooms." : !rooms ? "There are no rooms in that." : (chosen.length ? "Uses " : "Uses all ") + rooms + (rooms == 1 ? " room" : " rooms") + (chosen.length ? " of yours." : ".");
    if (!all || !lozrPlan.lists().length) return;
    var row = document.createElement("div");
    row.className = "roomlists";
    [{id: "", name: "All rooms"}].concat(lozrPlan.lists()).forEach(function (list) {
        var button = document.createElement("button"), on = list.id ? chosen.includes(list.id) : !chosen.length;
        button.textContent = list.name;
        button.className = "small" + (on ? " on" : "");
        button.setAttribute("aria-pressed", on);
        button.onclick = function () {
            lozrPlan.choose(!list.id ? [] : on ? chosen.filter(function (id) { return id != list.id; }) : chosen.concat(list.id));
            showRoomLists();
            if (ID("settingscheck")) scheduleSettingsCheck();  // (a room can need an item that is off)
        };
        row.append(button);
    });
    box.append(row);
}

// Settings that need the LoZR core (the custom SameBoy) for their full effect (settings.py needs_core): a note under them
function updateCoreNotes() {
    if (ID("roomsnote") && typeof lozrPlan != "undefined") {
        ID("roomsnote").classList.toggle("hidden", !customRoomsOn());
        showRoomLists();
    }
    if (typeof updatePreviews === "function") updatePreviews();
    for (var s of options) {
        if (!s.needs_core || !ID(s.key) || !ID("corenote-" + s.key)) continue;
        var value = ID(s.key).value;
        var needs = Array.isArray(s.needs_core) ? s.needs_core.includes(value) : value != String(s.default);
        ID("corenote-" + s.key).classList.toggle("hidden", !needs);
    }
}

function updateGfxModImage() {
    if (!ID('gfxmod')) return;
    var gfxmod = ID('gfxmod').value
    if (gfxmod && gfxmod != 'custom') {
        var url = 'LADXR/gfx/' + gfxmod + '.png';
        ID('gfxmodimg').src = url;
        for(var s of options) {
            if (s['key'] == 'gfxmod') {
                ID('gfxmodimg').parentElement.ariaLabel = s['description'];
                for(var o of s["options"]) {
                    if (o["key"] == gfxmod && o["meta"]) {
                        ID('gfxmodimg').parentElement.ariaLabel += "\n\n" + o["label"] + " by " + o["meta"];
                    }
                }
            }
        }
    } else {
        ID('gfxmodimg').src = '';
    }
}

function updateSettingsString(filter_function) {
    var sss = generateSettingsString(filter_function);
    document.location.hash = sss.replace(/%/g, "%25"); // (decodeSettingsHash reads it back)
    if (ID("settingscheck")) scheduleSettingsCheck();
    if (ID("planrow") && ID("planrow").firstChild) showPlan();
    return sss;
}

function generateSettingsString(filter_function) {
    var sss = "";
    for(var s of options) {
        if (filter_function && typeof filter_function === 'function' && !filter_function(s)) continue;
        var e = ID(s.key);
        if (!e || s.short_key === undefined) continue;
        if (typeof(s.default) == 'boolean') {
            if (e.value == "true") sss += s.short_key;
        } else if (s.options) {
            if (s.default != e.value) {
                for(var o of s.options) { if (o.key == e.value) { sss += s.short_key + o.short; } }
            }
        } else if (s.default != e.value) {
            sss += s.short_key + e.value.replace(/~/g, "") + "~"; // (~ ends a text)
        }
        if(s.key == 'seed' || (s.default == e.value || (s.default && e.value=='true') || (!s.default && e.value=='false'))) {
            e.style['font-weight'] = 'normal'
        } else {
            e.style['font-weight'] = 'bold'
        }
    }
    return sss;
}

// The settings string in the page address (#...). A setting's short key can be "%" (1 golden leaf), which
// decodeURI rejects unless it starts an escape: a lone "%" is kept as it is.
function decodeSettingsHash(hash) {
    return decodeURI(hash.replace(/%(?![0-9A-Fa-f]{2})/g, "%25"));
}

function loadSettingsString() {
    var sss = decodeSettingsHash(document.location.hash);
    if (!sss.startsWith("#")) return;
    loadShortSettingsString(sss.substr(1));
}

function loadShortSettingsString(sss)
{
    console.log("Loading " + sss);
    for(var s of options) {
        var e = ID(s.key);
        if (!e) continue;
        if (typeof(s.default) == 'boolean') e.value = false;
    }

    // Per setting its key (a letter or digit, or "_"/"-" and one), then its value (settings.py loadShortString)
    var idx = 0;
    while(idx < sss.length) {
        var keyLength = (sss[idx] == "_" || sss[idx] == "-") ? 2 : 1;
        var key = sss.substr(idx, keyLength);
        idx += keyLength;
        for(var s of options) {
            var e = ID(s.key);
            if (s.short_key != key) continue;
            if (typeof(s.default) == 'boolean') {
                if (e) e.value = true;
            } else if (s.options) {
                var found = false;
                for(var o of s.options) {
                    if (o.key != s.default && sss.substr(idx).startsWith(o.short)) {
                        if (e) e.value = o.key;
                        idx += o.short.length;
                        found = true;
                        break;
                    }
                }
                if (!found && s.key == 'superweapons' && e) e.value = 'on';  // older codes: a bare "q"
            } else {
                var end = sss.indexOf("~", idx);
                if (end < 0) end = sss.length;
                if (e) e.value = sss.substr(idx, end - idx);
                idx = end + 1;
            }
        }
    }
    if (typeof syncTickBoxes == 'function') syncTickBoxes();
}

// Settings that are a list of boxes to tick, with a letter for each. superweaponitems: see patches/weapons.py
var TICK_BOXES = {superweaponitems: [
    ["f", "Roc's Feather: jumps higher"],
    ["b", "Pegasus Boots: charge instantly"],
    ["p", "Power Bracelet: instant pickup, faster throws"],
    ["m", "Bombs: no limit on bombs at once"],
    ["w", "Bow: more arrows, no delay, faster arrows"],
    ["r", "Magic Rod: more fireballs, faster"],
    ["h", "Hookshot: twice as fast"],
    ["g", "Boomerang: throw as many as you want"],
    ["s", "Shovel: every dig finds something"],
    ["d", "Shield: stronger push, less knockback"],
    ["o", "Ocarina: songs play faster"],
], minigameslist: [  // see patches/minigames.py
    ["g", "Shooting gallery"],
    ["l", "Five rounds, two chests"],
    ["c", "Pick your chests"],
    ["p", "Three pots"],
    ["o", "Ocarina copycat"],
    ["m", "Maze race"],
    ["u", "Cucco roundup"],
    ["d", "Digging"],
    ["b", "Bowling"],
    ["s", "Slots"],
    ["r", "Roulette"],
], vanilladungeonlist: [
    ["1", "D1: Tail Cave"],
    ["2", "D2: Bottle Grotto"],
    ["3", "D3: Key Cavern"],
    ["4", "D4: Angler's Tunnel"],
    ["5", "D5: Catfish's Maw"],
    ["6", "D6: Face Shrine"],
    ["7", "D7: Eagle's Tower"],
    ["8", "D8: Turtle Rock"],
    ["0", "D0: Color Dungeon"],
]};

function syncTickBoxes() {
    Object.keys(TICK_BOXES).forEach(function (key) {
        var input = ID(key);
        if (!input) return;
        var boxes = document.querySelectorAll(".tick-" + key);
        for (var box of boxes) {
            box.checked = input.value.indexOf(box.dataset.letter) >= 0;
            box.onchange = function() {
                var letters = "";
                for (var b of boxes) if (b.checked) letters += b.dataset.letter;
                input.value = letters;
                updateSettingsString();
            };
        }
    });
}

// Sections can be closed: tap a heading. collapsible: they all start closed.
function toggleSection(n) {
    var body = ID("catbody-" + n);
    var open = body.style.display == "none";
    body.style.display = open ? "" : "none";
    ID("catarrow-" + n).innerHTML = open ? "&#9662;" : "&#9656;";
}

function buildUI(filter_function, collapsible) {
    var last_cat = "";
    var html = "";
    var section = 0;
    for(var s of options) {
        if (filter_function && !filter_function(s)) continue;
        if (last_cat != s.category) {
            if (last_cat != "") html += `</div>`;
            if (collapsible) {
                section++;
                html += `<div class="row"><div class="col-sm-12"><h1 onclick="toggleSection(${section})" style="cursor:pointer;user-select:none"><span id="catarrow-${section}">&#9656;</span> ${s.category}</h1></div></div>`;
                html += `<div class="row" id="catbody-${section}" style="display:none">`;
            } else {
                html += `<div class="row"><div class="col-sm-12"><h1>${s.category}</h1></div>`
            }
            last_cat = s.category;
        }
        html += `<div class="col-sm-12 col-md-6 col-lg-4 inputcontainerparent${s.needs_core || s.key == "customrooms" ? " hascorenote" : ""}">`;
        var preview = typeof previewHtml === "function" ? previewHtml(s.key) : "";
        html += `<div class="inputcontainer tooltip ${preview ? "" : "bottom"}" aria-label="${s.description.trim().replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;")}">`;
        html += `<label for='${s.key}'>${s.label}:</label>`;
        var opts = s.options
        if (typeof(s.default) == 'boolean') {
            opts = [{key: true, label: "Yes"}, {key: false, label: "No"}]
        }
        if (opts) {
            if (s.key == 'gfxmod') {
                html += '<input type="file" name="customgfxfile" id="customgfxfile" style="display: none">';
                html += '<img id="gfxmodimg">';
            }
            html += `<select id='${s.key}' name='${s.key}'>`;
            for(var o of opts) {
                html += `<option value='${o.key}' ${s.default==o.key?"selected":""}>${o.label}</option>`;
            }
            if (s.key == 'gfxmod') {
                html += `<option value='custom'>Custom...</option>`;
            }
            html += `</select>`;
        } else if (TICK_BOXES[s.key]) {
            html += `<input type='hidden' id='${s.key}' name='${s.key}'>`;
            html += `<div style='display:flex;flex-direction:column;align-items:flex-start;flex:1 1 100%'>`;
            for (var w of TICK_BOXES[s.key]) {
                html += `<label style='display:flex;align-items:center;gap:6px;font-weight:normal;margin:2px 0;white-space:normal;text-align:left'><input type='checkbox' class='tick-${s.key}' data-letter='${w[0]}' style='margin:0'>${w[1]}</label>`;
            }
            html += `</div>`;
        } else {
            html += `<input id='${s.key}' name='${s.key}' placeholder='${s.placeholder?s.placeholder:""}'${s.key == "seed" ? " maxlength='36' autocomplete='off' spellcheck='false'" : ""}>`;
        }
        html += `</div>`;
        if (s.needs_core)
            html += `<div class="corenote hidden" id="corenote-${s.key}">Needs the LoZR core for the full effect.</div>`;
        if (s.key == "customrooms")
            html += `<div class="corenote hidden" id="roomsnote"></div>`;
        html += preview;
        html += `</div>`;
    }
    html += `</div>`;
    ID("settings").innerHTML += html;
    loadSettingsString();
    syncTickBoxes();
    for(var s of options) {
        if (ID(s.key)) {
            ID(s.key).oninput = function() { updateSettingsString(); updateSettingsVisibility(); updateCoreNotes(); }
            if (s.key == 'gfxmod') ID(s.key).oninput = function(e) {
                if (ID('gfxmod').value == 'custom') ID('customgfxfile').click();
                updateGfxModImage();
                updateSettingsString();
            };
        }
    }
    updateGfxModImage();
    updateSettingsString();
    updateSettingsVisibility();
    updateCoreNotes();
    checkStoredRom();
    if (!storedRomArray) updateForm();

    ID("rom").onchange = updateForm

    ID("submitbutton").onclick = startRomGeneration;
}

function checkStoredRom()
{
    try
    {
        var storedRom = localStorage.getItem("ladx_rom");
        if (storedRom)
        {
            var bin = atob(storedRom);
            var array = new Uint8Array(bin.length);
            for (var k = 0; k < bin.length; k++)
            {
                array[k] = bin.charCodeAt(k);
            }
            if (getRomChecksum(array) == 89122269)
            {
                romArray = array;
                storedRomArray = array;
                setValidRom(true, "ROM loaded &#10003; (tap to change)");
            }
            else
            {
                localStorage.removeItem("ladx_rom");
            }
        }
    }
    catch(e)
    {
        console.log("Error while loading stored ROM:")
        console.log(e);
    }
}

function updateForm()
{
    romArray = storedRomArray;

    var rom = ID("rom");

    if (rom.files.length < 1)
    {
        setValidRom(false);
    }
    else if (rom.files[0].size != 1024 * 1024)
    {
        var ext = rom.files[0].name.substr(rom.files[0].name.lastIndexOf(".")).toUpperCase();
        if (ext == ".ZIP")
            setValidRom(false, "Rom needs to be unzipped.");
        else
            setValidRom(false, "Invalid ROM size, needs to be 1048576 bytes.");
    }
    else
    {
        rom.files[0].arrayBuffer().then(function(buffer) {
            var a = new Uint8Array(buffer);
            var checksum = getRomChecksum(a);
            console.log("Checksum: " + rom.files[0].name + ": " + checksum);
            if (checksum != 89122269)
            {
                if (checksum == 89139089)
                    setValidRom(false, "Supplied English 1.1 instead of 1.0");
                else if (checksum == 89653611)
                    setValidRom(false, "Supplied English 1.2 instead of 1.0");
                else if (checksum == 89199617 || checksum == 89757956)
                    setValidRom(false, "Supplied French instead of English version");
                else if (checksum == 89992511 || checksum == 90082342)
                    setValidRom(false, "Supplied German instead of English version");
                else if (checksum == 87464316 || checksum == 87479931 || checksum == 87503721)
                    setValidRom(false, "Supplied Japanese instead of English version");
                else
                    setValidRom(false, "Invalid ROM");
            }
            else
            {
                romArray = a;
                setValidRom(true);
                try
                {
                    var s = "";
                    for(var b of a) { s += String.fromCharCode(b); }
                    localStorage.setItem("ladx_rom", btoa(s));
                }
                catch(e)
                {
                    console.log("Error while storing ROM:")
                    console.log(e);
                }
            }
        });
    }
}

function setValidRom(valid, msg)
{
    ID("submitbutton").disabled = !valid && !storedRomArray;
    if (valid)
        ID("romlabel").classList.remove("selectromwarning");
    else
        ID("romlabel").classList.add("selectromwarning");
    if (msg)
        ID("romlabel").innerHTML = msg;
    else if (valid)
        ID("romlabel").innerHTML = "ROM loaded &#10003; (tap to change)";
    else
        ID("romlabel").innerHTML = "Select input ROM";
    if (typeof updatePreviews === "function") updatePreviews();
}

function getRomChecksum(array)
{
    var checksum = 0;
    for(var b of array) { checksum += b; }
    return checksum;
}

async function startRomGeneration()
{
    var planned = activePlan();
    if (planned && planned.refuse) {
        alert("Your plan is not ready: it needs an item that you took out. Open it in the plando maker and place the item.");
        return;
    }
    if (customRoomsOn() && !planned && !lozrPlan.rooms().length) {
        alert(lozrPlan.stored("lozrRooms").length ? "Custom rooms is on, but the lists you chose have no rooms." : "Custom rooms is on, but you have no rooms yet. Draw some in the plando maker: World, Your rooms.");
        return;
    }
    ID("generatingdialog").checked = true;
    startProgress();
    randomGenerationString();
    var args = ["--short", updateSettingsString()];
    var data = {"input.gbc": romArray, "args": args, "id": 0};
    var e = ID("spoilerformat");
    if (e && e.value != 'none' && !(planned && planned.secret)) {
        args.push("--spoilerformat");
        args.push(e.value);
    }

    e = ID("plan");
    if (e && e.value != "") {
        args.push("--plan");
        args.push('/plan.txt');
        data['plan.txt'] = new Uint8Array(await e.files[0].arrayBuffer());
    }
    var plan = activePlan();
    if (plan) {  // (made on plando.html)
        args.push("--plan", "/plan.txt");
        if (plan.ok === false) args.push("--planforce");
        data['plan.txt'] = new TextEncoder().encode(lozrPlan.text(plan));
    }
    var mixed = customRoomsOn() && !plan;
    if (mixed) {
        args.push("--rooms", "/rooms.txt");
        data["rooms.txt"] = new TextEncoder().encode(lozrPlan.rooms().join("\n"));
    }
    if (ID("sharerow")) ID("sharerow").style.display = plan || mixed ? "none" : "flex";  // (a link has the settings and the seed, not the plan or the rooms)
    e = ID("gfxmod")
    if (e.value == "custom" && ID('customgfxfile').value) {
        args.push("-s");
        args.push("gfxmod=custom.png");
        data['gfx.png'] =  new Uint8Array(await ID("customgfxfile").files[0].arrayBuffer());
    }

    await postToWorker(data);
}

// The plando maker's plan (js/plan.js): the row under the Randomize button, as long as there is one
function activePlan()
{
    var plan = typeof lozrPlan == "undefined" || !ID("planrow") ? null : lozrPlan.load();
    return plan && plan.seed && lozrPlan.size(plan) ? plan : null;
}

// The settings that decide which places and items a seed has
function worldSettings()
{
    return generateSettingsString(function (s) { return s.key != "seed" && !s.aesthetic; });
}

function showPlan()
{
    var row = ID("planrow");
    if (!row) return;
    ID("plandolink").onclick = function () {
        this.href = "plando.html?settings=" + encodeURIComponent(generateSettingsString());
    };
    row.innerHTML = "";
    var plan = activePlan();
    if (!plan) return;
    if (!plan.made) {  // (just back from the plando maker: these are its settings)
        plan.made = worldSettings();
        lozrPlan.save(plan);
    }
    var n = lozrPlan.count(plan), text = document.createElement("span"), edit = document.createElement("a"), off = document.createElement("a");
    var more = lozrPlan.choices(plan);
    text.textContent = "Your plan: " + n + " placed" + (more ? ", " + more + " chosen" : "") + ". " + (plan.made != worldSettings() ? "Your settings changed since, so open it again before you randomize. " :
        plan.refuse ? "It is not ready: it needs an item that you took out. " : plan.ok === false ? "It can't be won, but you can still make it. " : "");
    if (plan.secret) text.textContent = "A secret plan is loaded. " + (plan.made != worldSettings() ? "It needs the settings it came with: load it again. " : "Randomize to make its seed. ");
    edit.textContent = "Open";
    edit.href = "plando.html";
    edit.onclick = ID("plandolink").onclick;
    off.textContent = "Remove";
    off.href = "#";
    off.style.marginLeft = "14px";
    off.onclick = function (event) { event.preventDefault(); lozrPlan.save(null); showPlan(); };
    row.className = "col-sm-12 planrow";
    if (plan.secret) row.append(text, off); else row.append(text, edit, off);
}

// "Load plan" on the main page: a secret one is used here, any other opens in the plando maker
async function loadPlan(input)
{
    if (!input.files[0]) return;
    var plan = lozrPlan.parse(await input.files[0].text());
    input.value = "";
    if (!plan.seed || !lozrPlan.size(plan)) return alert("That file has no plan in it.");
    lozrPlan.save(plan);
    if (!plan.secret) { location.href = "plando.html?settings=" + encodeURIComponent(plan.settings !== null ? plan.settings : generateSettingsString()); return; }
    if (plan.settings !== null) location.hash = "#" + plan.settings.replace(/%/g, "%25");
    location.reload();
}

// "Make the seed" on plando.html comes here
function makePlannedSeed()
{
    var asked = null;
    try { asked = sessionStorage.getItem("lozrMakePlan"); sessionStorage.removeItem("lozrMakePlan"); } catch (e) {}
    if (asked && activePlan() && !ID("submitbutton").disabled) startRomGeneration();
}

// The settings check (settingsCheck.py, in the worker): red text under the Randomize button when no seed can be made
// with the settings, and the settings that will be changed. Run a moment after the last change.
var checkTimer = null;
function scheduleSettingsCheck()
{
    clearTimeout(checkTimer);
    checkTimer = setTimeout(function () { postToWorker({type: "check", short: generateSettingsString(), rooms: customRoomsOn() ? lozrPlan.rooms().join("\n") : ""}); }, 500);
}

function showSettingsCheck(data)
{
    var box = ID("settingscheck");
    if (!box || data.short != generateSettingsString()) return;  // (settings changed since: a newer check comes)
    box.innerHTML = "";
    data.result.errors.forEach(function (text) {
        var line = document.createElement("div");
        line.className = "checkerror";
        line.textContent = text;
        box.appendChild(line);
    });
    if (data.result.changes.length) {
        var line = document.createElement("div");
        line.className = "checkchange";
        line.textContent = "Changed when generating: " + data.result.changes.join("; ") + ".";
        box.appendChild(line);
    }
}

async function postToWorker(data)
{
    if (!worker) {
        worker = new Worker("js/worker.js");
        worker.onmessage = function(event) {
            if (event.data.type == "check")
                showSettingsCheck(event.data);
            else if (event.data.type == "done")
                seedComplete(event.data);
            else if (event.data.type == "stdout")
                seedStdout(event.data.message);
            else if (event.data.type == "progress")
                seedProgress(event.data);
            else
                console.log(event.data);
        }
        worker.onerror = console.log;
    }
    worker.postMessage(data);
}

