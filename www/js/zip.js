"use strict";
// Zip files, just what js/plandolists.js needs: folders with small text files
const lozrZip = {
    crc: (bytes) => {
        let crc = -1;
        for (const byte of bytes) { crc ^= byte; for (let k = 0; k < 8; k++) crc = crc >>> 1 ^ (crc & 1 ? 0xEDB88320 : 0); }
        return ~crc >>> 0;
    },
    // files: [[name with its folder, text]] -> a Blob (not packed: they are small)
    make: (files) => {
        const parts = [], list = [], number = (n, size) => Array.from({length: size}, (_, k) => n >>> 8 * k & 255), date = new Date();
        const time = [...number(date.getHours() << 11 | date.getMinutes() << 5 | date.getSeconds() >> 1, 2), ...number(Math.max(0, date.getFullYear() - 1980) << 9 | date.getMonth() + 1 << 5 | date.getDate(), 2)];
        let at = 0;
        for (const [name, text] of files) {
            const title = new TextEncoder().encode(name), data = new TextEncoder().encode(text);
            const about = [20, 0, 0, 8, 0, 0, ...time, ...number(lozrZip.crc(data), 4), ...number(data.length, 4), ...number(data.length, 4), ...number(title.length, 2), 0, 0];  // (8: the name is UTF-8)
            parts.push(Uint8Array.from([0x50, 0x4B, 3, 4, ...about]), title, data);
            list.push(Uint8Array.from([0x50, 0x4B, 1, 2, 20, 0, ...about, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, ...number(at, 4)]), title);
            at += 30 + title.length + data.length;
        }
        const size = list.reduce((sum, part) => sum + part.length, 0);
        return new Blob([...parts, ...list, Uint8Array.from([0x50, 0x4B, 5, 6, 0, 0, 0, 0, ...number(files.length, 2), ...number(files.length, 2), ...number(size, 4), ...number(at, 4), 0, 0])], {type: "application/zip"});
    },
    is: (bytes) => bytes[0] === 0x50 && bytes[1] === 0x4B,
    // -> [[name, text]] of its .txt files, at most so many. unpack(bytes): what deflate made
    read: async (bytes, most, unpack) => {
        const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength), files = [];
        let end = bytes.length - 22;
        while (end >= 0 && view.getUint32(end, true) !== 0x06054B50) end--;
        if (end < 0) throw new Error("no zip");
        let at = view.getUint32(end + 16, true);
        for (let n = view.getUint16(end + 10, true); n > 0 && files.length < most && view.getUint32(at, true) === 0x02014B50; n--) {
            const way = view.getUint16(at + 10, true), size = view.getUint32(at + 20, true), long = view.getUint16(at + 28, true), start = view.getUint32(at + 42, true);
            const name = new TextDecoder().decode(bytes.subarray(at + 46, at + 46 + long));
            at += 46 + long + view.getUint16(at + 30, true) + view.getUint16(at + 32, true);
            if (!/\.txt$/i.test(name) || /(^|\/)(__MACOSX|\._)/.test(name) || size > 100000 || way !== 0 && way !== 8) continue;
            const from = start + 30 + view.getUint16(start + 26, true) + view.getUint16(start + 28, true), data = bytes.subarray(from, from + size);
            files.push([name, new TextDecoder().decode(way ? await unpack(data) : data)]);
        }
        return files;
    },
};
