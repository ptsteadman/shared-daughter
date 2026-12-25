const { page, ctx, probs } = require("./model.cjs");
const rows = [0, 1, 2, 3].flatMap((j) => require("./samples" + j + ".json"));
if (rows.length !== 1024 || rows.some((r) => [...r.continuation].length !== 159))
  throw Error("length");
const labels = ["月", "花"];
function evalBin(begin, end, mask = false) {
  const counts = [new Float64Array(384).fill(1), new Float64Array(384).fill(1)];
  const tokens = (x) =>
    [...x.continuation.slice(begin, end)]
      .filter((c) => !(mask && labels.includes(c)))
      .map((c) => page.indexOf(c));
  for (let row of rows.filter((x) => x.n < 256))
    for (let t of tokens(row)) counts[labels.indexOf(row.subject)][t]++;
  const ll = counts.map((c) => {
    let z = c.reduce((a, b) => a + b, 0);
    return c.map((v) => Math.log(v / z));
  });
  let right = 0,
    repeat = 0,
    ties = 0;
  for (let row of rows.filter((x) => x.n >= 256)) {
    let a = tokens(row),
      margin = a.reduce((s, t) => s + ll[0][t] - ll[1][t], 0);
    right += Number(labels[margin >= 0 ? 0 : 1] === row.subject);
    const d = a.reduce((s, t) => s + Number(page[t] === "月") - Number(page[t] === "花"), 0);
    if (!d) ties++;
    repeat += d === 0 ? 0.5 : Number(labels[d > 0 ? 0 : 1] === row.subject);
  }
  return { begin, end, mask, right, accuracy: right / 512, countAccuracy: repeat / 512, ties };
}
for (const pair of [
  [0, 32],
  [64, 96],
  [127, 159],
  [127, 159, true],
  [63, 127],
  [63, 127, true],
])
  console.log(evalBin(...pair));
for (let n of [125, 126, 127, 128, 159]) {
  let max = 0;
  for (let { continuation: s } of rows.slice(0, 8)) {
    const [a, b] = labels.map((x) => probs("~" + x + s.slice(0, n)));
    for (let i = 0; i < 384; i++) max = Math.max(max, Math.abs(Math.exp(a[i]) - Math.exp(b[i])));
  }
  console.log("matched suffix after", n, "largest probability gap", max);
}
