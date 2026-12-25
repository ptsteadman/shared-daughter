const assert = require("node:assert/strict"),
  crypto = require("node:crypto");
const { page, bytes, ctx, meta, sample, generator } = require("./model.cjs");
assert.equal(
  crypto.createHash("sha256").update(new Uint8Array(bytes)).digest("hex"),
  "c5eec640fe2d67322d0d941c1519bc04d019a273829678097e3fc5f20a696142",
);
assert.equal(
  meta.weights.reduce((s, [_, [a, b]]) => s + a * b, 0),
  bytes.byteLength / 4,
);
assert.equal(new Set(page).size, 384);
let n = 0;
for (let k = 0; k < 4; k++) {
  const d = require("./plain" + k + ".json"),
    m = require("./mask" + k + ".json"),
    tails = require("./samples" + k + ".json");
  const subjects = [..."月花玉枝春秋冬夏歌聲愛夢風雨雪雲山水星夜心手人家詩酒舟燈琴紙橋江"];
  for (let group of [d, m, tails]) {
    for (let i of [0, group.length - 1]) {
      const row = group[i],
        seed = group === tails ? row.seed : 200000 + 100 * row.k + 1;
      const s = group === tails ? row.continuation : row.answers[0];
      const rng = generator(seed),
        c = ctx("~" + row.subject);
      let actual = "";
      for (let t = 0; t < s.length; t++) {
        let p = c.logProbs();
        if (group !== tails) {
          p[1] = -Infinity;
          if (group === m) for (let x of subjects) p[page.indexOf(x)] = -Infinity;
          const z = Math.log(p.reduce((a, v) => a + Math.exp(v), 0));
          p = p.map((x) => x - z);
        }
        const ch = page[sample(p, 1, rng)];
        actual += ch;
        c.write(ch);
      }
      assert.equal(actual, s);
      n++;
    }
  }
}
console.log(n, "saved generations replayed, snapshot and dimensions verified");
