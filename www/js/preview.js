"use strict";

// A picture of what a setting looks like in the game, under the setting: the status bar, the sword and shield colors. Drawn
// from the player's own ROM and js/itembar.js (made from patches/itembar.py), again whenever a setting changes; a tap shows
// other items.
var PREVIEW_BAR = ["itembar", "checksleft"], PREVIEW_GEAR = ["gearcolors"];
var PREVIEW_ITEMS = [ // B, A, and the extra buttons X, Y, L1, R1, L2, R2
    [4, 1, 2, 5, 9, 7, 0, 0], [8, 1, 10, 6, 11, 3, 0, 0], [12, 13, 3, 4, 2, 5, 0, 0]];
var previewTap = 0;

function previewHtml(key) {
    if (typeof itembar === "undefined" || !PREVIEW_BAR.concat(PREVIEW_GEAR).includes(key)) return "";
    return `<div class="preview" onclick="previewTap++; updatePreviews()"><canvas id="preview-${key}"></canvas><span id="previewnote-${key}"></span></div>`;
}

function updatePreviews() {
    if (typeof itembar === "undefined") return;
    for (var key of PREVIEW_BAR.concat(PREVIEW_GEAR)) {
        var canvas = ID("preview-" + key);
        if (!canvas) continue;
        canvas.style.display = romArray ? "" : "none";
        ID("previewnote-" + key).innerText = romArray ? "" : "Select your ROM to see a preview.";
        if (romArray) (PREVIEW_GEAR.includes(key) ? previewGear : previewBar)(canvas);
    }
}

function previewSetting(key) { return ID(key) ? ID(key).value : ""; }

// Drawing: a picture is rows of colors ([r, g, b], null: nothing there)
function previewCanvas(canvas, width, height) {
    canvas.width = width;
    canvas.height = height;
    var context = canvas.getContext("2d");
    context.fillStyle = "rgb(255,235,173)";
    context.fillRect(0, 0, width, height);
    return function (rows, left, top) {
        rows.forEach(function (row, y) {
            row.forEach(function (color, x) {
                if (!color) return;
                context.fillStyle = "rgb(" + color.join() + ")";
                context.fillRect(left + x, top + y, 1, 1);
            });
        });
    };
}

function previewTile(address, count) { // tiles of bank $2C, one below the other: values 0-3
    var rows = [];
    for (var y = 0; y < 8 * count; y++) {
        var at = 0x2C * 0x4000 + address + y * 2, row = [];
        for (var bit = 7; bit >= 0; bit--) row.push((romArray[at] >> bit & 1) | (romArray[at + 1] >> bit & 1) << 1);
        rows.push(row);
    }
    return rows;
}

function previewGameTile(tile, colors) { // a tile of the status bar
    return previewTile(0x0800 + (tile - 0x80) * 16, 1).map(row => row.map(v => v ? colors[v - 1] : null));
}

function previewGame(item, level) { // an item as the game has it
    var from = itembar.original[item];
    return previewTile(from[0], 2).map((row, y) => row.map(v => v ? itembar.game[item == 3 && level == 2 ? 2 : from[y < 8 ? 1 : 2]][v - 1] : null));
}

function previewLevel(item, level) { // a full-size sword or shield in its level's colors
    var colors = (item == 1 ? itembar.swords : itembar.shields)[level - 1], black = itembar.game[1][2];
    return previewTile(itembar.original[item][0], 2).map((row, y) => row.map(function (v, x) {
        if (v == 3) return black;
        if (item == 4) return [null, colors[1], colors[2]][v];
        if (!v && !(y < 11 && (x == 3 || x == 4))) return null;
        return y < 11 ? colors[x <= 3 ? 0 : 1] : y < 13 ? colors[1] : colors[2];
    }));
}

function previewSmall(item, level) {
    var art = itembar.art[item == 1 ? "sword" : item == 4 ? "shield" : item], colors = Object.assign({}, itembar.artColors);
    if (!art) { // the game's own, on its side
        var rows = previewGame(item, level);
        return previewTrim(Array.from({length: 8}, (_, y) => Array.from({length: 16}, (_, x) => rows[15 - x][y])));
    }
    var own = {1: itembar.swords, 4: itembar.shields}[item];
    if (own) ["L", "G", "D"].forEach((c, n) => { colors[c] = own[level - 1][n]; });
    return previewTrim(art.map(row => Array.from(row, c => colors[c] || null)));
}

function previewTrim(rows) {
    var used = rows[0].map((_, x) => rows.some(row => row[x]));
    return rows.map(row => row.slice(used.indexOf(true), used.lastIndexOf(true) + 1));
}

function previewLetter(font, ink, paper) {
    var rows = Array.from(font, c => [4, 2, 1].map(b => parseInt(c) & b ? ink : paper || null));
    if (!paper) return rows;
    var edge = [paper, paper, paper, paper, paper];
    return [edge].concat(rows.map(row => [paper].concat(row, [paper])), [edge]);
}

function previewLevels() { return previewSetting("swords4") == "true" ? 4 : 2; }

function previewBar(canvas) {
    var put = previewCanvas(canvas, 160, 16), ink = [16, 16, 16], black = [0, 0, 0];
    var layout = previewSetting("itembar"), dash = previewSetting("dashbutton");
    var buttons = previewSetting("itembuttons") == "true" || dash != "";
    var left = previewSetting("checksleft") == "true", colored = previewSetting("gearcolors") == "true";
    var items = PREVIEW_ITEMS[previewTap % PREVIEW_ITEMS.length].slice();
    var level = {1: [Math.min(3, previewLevels()), 1, previewLevels()][previewTap % 3], 3: 2, 4: previewTap % 3 == 1 ? 1 : 2};
    var amounts = {2: "30", 5: "60", 12: "40"};
    var number = item => amounts[item] || (item == 9 ? "1" : level[item] ? String(level[item]) : "");
    if (layout) {
        for (var slot of itembar.slots[layout + "|" + (buttons ? 1 : 0) + "|" + dash]) {
            var name = slot[0], x = slot[2], y = slot[3], big = layout == "big", item = slot[1] >= 8 ? 8 : items[slot[1]];
            put(previewLetter(itembar.font[name], [248, 248, 248], itembar.badges[name]), big ? x + 9 : x, y);
            var picture = !big ? previewSmall(item, level[item]) : previewTrim(item == 1 || item == 4 ? previewLevel(item, level[item]) : previewGame(item, level[item]));
            put(picture, big ? x : x + 6, y);
            var digits = number(item), at = big ? x + (digits.length == 2 ? 9 : 10) : x + 7 + picture[0].length;
            if (at + digits.length * 4 - 1 > x + slot[4]) continue;
            Array.from(digits).forEach((d, n) => put(previewLetter(itembar.digits[d], ink), at + n * 4, big ? y + 9 : y + 2));
        }
    } else {
        [0, 1].forEach(function (n) { // the game's two boxes: B and A, or Y and X
            var x = n ? (left ? 35 : 40) : 0, item = items[buttons ? 3 - n : n], gray = itembar.game[1];
            var corner = previewGameTile(n ? 0xBB : 0xBD, gray);
            if (buttons) {
                corner = corner.map(row => row.map((c, k) => k < 5 ? null : c));
                put(previewLetter(itembar.font[n ? "X" : "Y"], black), x + 1, 1);
            }
            put(corner, x, 0);
            put(previewGameTile(0xBC, gray), x, 8);
            put(previewGameTile(0xBE, gray), x + 32, 0);
            put(previewGameTile(0xBF, gray), x + 32, 8);
            put(colored && (item == 1 || item == 4) ? previewLevel(item, level[item]) : previewGame(item, level[item]), x + 8, 0);
            var digits = number(item);
            if (level[item]) put(previewGameTile(0xBA, gray), x + 16, 8);
            Array.from(digits).forEach((d, k) => put(previewGameTile(0xB0 + parseInt(d), gray), x + (digits.length == 2 ? 16 : 24) + k * 8, 8));
        });
    }
    // checks left, rupees, hearts
    var rupee = previewGameTile(0xCF, itembar.game[2]);
    if (left) {
        var chest = [black, null, [222, 173, 33], [140, 82, 0]];
        put(itembar.chest.map(row => Array.from(row, c => chest[c])), 71, 0);
        if (previewTap % 2) put(itembar.check.map(row => [7, 6, 5, 4, 3, 2, 1, 0].map(b => row >> b & 1 ? [16, 140, 41] : null)), 82, 0);
        else previewNarrow(put, "3", 81, 0);
        put(rupee.map(row => row.slice(1)), 71, 7);
    } else put(rupee, 80, 0);
    previewNarrow(put, "250", 86, 8);
    for (var n = 0; n < 14; n++) put(previewGameTile(0xA9, [[248, 48, 112], [144, 0, 24], black]), 104 + n % 7 * 8, n < 7 ? 0 : 8);
}

function previewNarrow(put, text, left, top) { // the status bar's narrow digits
    Array.from(text).forEach(function (d, n) {
        var rows = [];
        for (var y = 0; y < 8; y++) rows.push([7, 6, 5, 4, 3].map(b => parseInt(itembar.narrow.substr((d * 8 + y) * 2, 2), 16) >> b & 1 ? [0, 0, 0] : null));
        put(rows, left + n * 6, top);
    });
}

function previewGear(canvas) {
    var colored = previewSetting("gearcolors") == "true", swords = previewLevels(), n = 0;
    var put = previewCanvas(canvas, 6 + (swords + 2) * 20, 20);
    [[1, swords], [4, 2]].forEach(function (kind) {
        for (var level = 1; level <= kind[1]; level++, n++) {
            put(colored ? previewLevel(kind[0], level) : previewGame(kind[0], level), 5 + n * 20, 2);
            put(previewLetter(itembar.digits[level], [16, 16, 16]), 15 + n * 20, 11);
        }
    });
}
