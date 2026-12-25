const { meta, bytes, page, probs } = require("./model.cjs"),
  crypto = require("node:crypto");
let desc = new Float32Array(bytes, 0, 128 * 384);
const row = (i) => desc.slice(i * 384, (i + 1) * 384),
  v = (i, c) => desc[i * 384 + page.indexOf(c)];
const range = (start, n) => Array.from({ length: n }, (_, i) => start + i);
console.log(
  meta.c,
  "floats",
  bytes.byteLength / 4,
  "sha256",
  crypto.createHash("sha256").update(new Uint8Array(bytes)).digest("hex"),
);
for (const [start, n] of [
  [0, 96],
  [96, 32],
]) {
  const distinct = range(start, n).map((i) => new Set(row(i)).size);
  console.log(
    "distinct values per row, range",
    start,
    Math.min(...distinct),
    Math.max(...distinct),
  );
  const norms = page.map((c) => Math.hypot(...range(start, n).map((i) => v(i, c))));
  console.log("column norm range", Math.min(...norms), Math.max(...norms));
}
for (const pair of ["生聲", "夜葉", "玉欲", "你妳", "買賣", "入出", "記忘"]) {
  const [a, b] = [...pair];
  console.log(
    pair,
    "L2 distances first 96, last 32",
    Math.hypot(...range(0, 96).map((i) => v(i, a) - v(i, b))),
    Math.hypot(...range(96, 32).map((i) => v(i, a) - v(i, b))),
  );
}
for (let p of ["~", "", "~我"]) {
  const ranked = page
    .filter((c) => /\p{Script=Han}/u.test(c))
    .map((c) => [c, Math.exp(probs(p + c)[page.indexOf("兒")])])
    .sort((a, b) => b[1] - a[1]);
  console.log(
    "prefix",
    JSON.stringify(p),
    ranked.length,
    ranked
      .slice(0, 10)
      .map((r) => r[0])
      .join(""),
    [..."月花枝玉"].map((c) => [c, 1 + ranked.findIndex((r) => r[0] == c)]),
  );
}
for (let i = 0; i < 96; i++) console.log(i, page.filter((x, j) => row(i)[j] > 0).join(""));
