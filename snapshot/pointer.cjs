// Instrument the reviewed worker only to expose raw pointer scores.
const { bytes, meta, page, generator } = require("./model.cjs"),
  fs = require("node:fs");
const code = fs
  .readFileSync("worker.cjs", "utf8")
  .replace("const both = softmax", "capture(repeat); const both = softmax");
let scores;
const create = new Function("capture", code.split("module.exports")[0] + ";return createModel;")(
  (x) => (scores = x),
);
const m = create(meta, bytes),
  rng = generator(911);
const han = page.filter((c) => /\p{Script=Han}/u.test(c));
let results = {};
function rank1(xs) {
  return xs.indexOf(Math.max(...xs));
}
for (let n of [4, 16, 32]) {
  let pointer = 0,
    full = 0,
    top = 0,
    negative = 0;
  for (let trial = 0; trial < 256; trial++) {
    const pool = han.slice(),
      pull = () => pool.splice(Math.floor(rng() * pool.length), 1)[0];
    const keys = Array.from({ length: n }, pull),
      vals = keys.map(pull),
      j = trial % n;
    const text = "~" + keys.map((x, i) => x + vals[i]).join("");
    let c = m.context();
    c.write(text);
    let copy = c.fork();
    copy.write(keys[j]);
    const logp = copy.logProbs();
    pointer += Number(rank1(vals.map((_, i) => scores[2 + 2 * i])) === j);
    full += Number(rank1(vals.map((x) => logp[page.indexOf(x)])) === j);
    top += Number(page[rank1(logp)] === vals[j]);
    c.write(pull());
    negative += Number(rank1(vals.map((_, i) => scores[2 + 2 * i])) === j);
  }
  results[n] = { pointer, full, top, negative, total: 256 };
}
console.log(results);
