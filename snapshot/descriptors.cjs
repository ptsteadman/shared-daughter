// Recover the first 96 rows using only an entrywise sign mask and a short formula.
const { meta, bytes, page } = require("./model.cjs");
const assert = require("node:assert/strict");
assert.deepEqual(meta.weights[0], ["descriptors", [128, 384]]);
const rows = 96,
  cols = page.length;
const d = new Float32Array(bytes, 0, rows * cols);
const mask = new Uint8Array(d.length / 8);
d.forEach((v, i) => {
  if (v > 0) mask[i >>> 3] |= 1 << (i & 7);
});
const bit = (i) => (mask[i >>> 3] >>> (i & 7)) & 1;
const s = new Float64Array(d.length);
let maxCentered = 0,
  maxOffsets = 0,
  empty = [];
for (let j = 0; j < cols; j++) {
  let n = 0;
  for (let i = j; i < d.length; i += cols) n += bit(i);
  if (!n) {
    empty.push(page[j]);
    continue;
  }
  for (let i = j; i < d.length; i += cols) s[i] = (2 * bit(i)) / Math.sqrt(n);
}
for (let i = 0; i < d.length; i += cols) {
  const mean = s.slice(i, i + cols).reduce((v, x) => v + x, 0) / cols;
  const offset = Math.min(...d.slice(i, i + cols));
  for (let k = i; k < i + cols; k++) {
    maxCentered = Math.max(maxCentered, Math.abs(s[k] - mean - d[k]));
    maxOffsets = Math.max(maxOffsets, Math.abs(s[k] + offset - d[k]));
  }
}
console.log({ bytes: mask.length, empty, maxCentered, maxOffsets });
