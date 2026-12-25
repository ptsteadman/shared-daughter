const { page, ctx, generator, sample, probs } = require("./model.cjs");
const abc = [..."我你愛月花兒來去春風還記得嗎夜夢"],
  ids = abc.map((ch) => page.indexOf(ch));
const rng = generator(331331),
  N = 256;
const author = [
  "我還記得你",
  "你還記得我嗎",
  "春風來",
  "月兒還來嗎",
  "夜風來去",
  "夢春風",
  "我愛你",
  "我愛月兒",
  "花兒愛春風",
  "春風還記得花兒嗎",
  "你來我去",
  "你還愛我嗎",
  "夜來風",
  "你愛月兒嗎",
  "我夢花兒",
  "月夜夢春風",
];
function run(s, gen = false) {
  const c = ctx("~");
  let bits = 0,
    raw = 0,
    out = "";
  for (let j = 0; j < (gen ? 11 : s.length); j++) {
    const p = c.logProbs(),
      z = ids.reduce((a, i) => a + Math.exp(p[i]), 0);
    const token = gen
      ? ids[sample(Float32Array.from([-Infinity, -Infinity, ...ids.map((i) => p[i])]), 1, rng) - 2]
      : page.indexOf(s[j]);
    if (!ids.includes(token)) throw Error("token " + s);
    bits += (Math.log(z) - p[token]) / Math.LN2;
    raw -= p[token] / Math.LN2;
    out += page[token];
    c.write(page[token]);
  }
  return { out, bits, raw };
}
function report(label, rows) {
  const total = rows.reduce((a, r) => a + r.out.length, 0),
    avg = (k) => rows.reduce((a, r) => a + r[k], 0) / total;
  console.log({
    label,
    total,
    conditional: avg("bits"),
    full_vocab: avg("raw"),
    vs4bits: 1 - avg("bits") / 4,
  });
  if (total === N * 11) {
    const f = (t) => rows.filter((r) => r.bits <= t).length / N;
    console.log(
      "budget,pFits,pThreeIfIndependent",
      [32, 40, 43, 44, 48, 56, 64, 80].map((t) => [t, f(t), f(t) ** 3]),
    );
  }
}
const matched = Array.from({ length: N }, () => run("", true));
const shuffle = (s) => {
  let a = [...s];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a.join("");
};
const shuffled = matched.map((x) => run(shuffle(x.out)));
const uniform = Array.from({ length: N }, () =>
  run(Array.from({ length: 11 }, () => abc[Math.floor(rng() * 16)]).join("")),
);
report("self", matched);
report("shuffled", shuffled);
report("uniform", uniform);
report(
  "handwritten",
  author.map((s) => run(s)),
);
console.log(
  "ASCII collapse",
  Buffer.from(probs("~ADD R1,R2")).equals(Buffer.from(probs("~SUB R3,R4"))),
);
