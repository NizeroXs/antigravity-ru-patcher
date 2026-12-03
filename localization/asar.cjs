'use strict';

const {createHash} = require('node:crypto');

const hash = data => createHash('sha256').update(data).digest('hex');

function readAsar(data) {
    if (data.length < 16 || data.readUInt32LE(0) !== 4) throw new Error('Invalid ASAR header');
    const headerSize = data.readUInt32LE(4);
    const pickleSize = data.readUInt32LE(8);
    const jsonSize = data.readUInt32LE(12);
    const base = headerSize + 8;
    if (pickleSize + 4 !== headerSize || 16 + jsonSize > base || base > data.length) throw new Error('Invalid ASAR header sizes');
    const tree = JSON.parse(data.toString('utf8', 16, 16 + jsonSize));
    const packed = new Map();
    const collect = (folder, prefix) => {
        for (const [name, entry] of Object.entries(folder.files)) {
            const full = prefix + name;
            if (entry.files) collect(entry, `${full}/`);
            else if (!entry.unpacked && !entry.link) {
                const start = Number(entry.offset);
                if (!Number.isSafeInteger(start) || start < 0 || !Number.isSafeInteger(entry.size) || entry.size < 0 || base + start + entry.size > data.length) throw new Error(`ASAR entry out of bounds: ${full}`);
                packed.set(full, {entry, data: data.subarray(base + start, base + start + entry.size)});
            }
        }
    };
    collect(tree, '');
    return {tree, packed};
}

function integrity(data, blockSize) {
    const blocks = [];
    for (let i = 0; i < data.length; i += blockSize) blocks.push(hash(data.subarray(i, i + blockSize)));
    if (blocks.length === 0) blocks.push(hash(data));
    return {algorithm: 'SHA256', hash: hash(data), blockSize, blocks};
}

function repack(archive, changes) {
    const content = [];
    let offset = 0;
    for (const [name, file] of archive.packed) {
        const update = changes.get(name);
        const data = update === undefined ? file.data : Buffer.from(update, 'utf8');
        if (update !== undefined && file.entry.integrity) {
            const {algorithm, blockSize} = file.entry.integrity;
            if (algorithm !== 'SHA256' || !Number.isSafeInteger(blockSize) || blockSize <= 0) throw new Error(`Unknown integrity metadata: ${name}`);
            file.entry.integrity = integrity(data, blockSize);
        }
        file.entry.offset = String(offset);
        file.entry.size = data.length;
        offset += data.length;
        content.push(data);
    }
    const json = Buffer.from(JSON.stringify(archive.tree));
    const padding = (4 - json.length % 4) % 4;
    const header = Buffer.alloc(16);
    header.writeUInt32LE(4, 0);
    header.writeUInt32LE(json.length + padding + 8, 4);
    header.writeUInt32LE(json.length + padding + 4, 8);
    header.writeUInt32LE(json.length, 12);
    const output = Buffer.concat([header, json, Buffer.alloc(padding), ...content]);
    const checked = readAsar(output);
    for (const [name, file] of checked.packed) {
        const expected = changes.has(name) ? Buffer.from(changes.get(name)) : archive.packed.get(name).data;
        if (!file.data.equals(expected)) throw new Error(`ASAR verification failed: ${name}`);
    }
    return output;
}

module.exports = {readAsar, repack, hash};
