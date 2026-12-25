// Exact information in one opening-conditioned draw at temperature one.
const { page, probs } = require("./model.cjs");
const topics = [..."月花玉枝春秋冬夏歌聲愛夢風雨雪雲山水星夜心手人家詩酒舟燈琴紙橋江"];
function entropy(p) {
  return p.reduce((s, q) => (q > 0 ? s - q * Math.log2(q) : s), 0);
}
for (const masked of [false, true]) {
  const table = topics.map((t) => {
    const row = Array.from(probs("~" + t), (x, j) =>
      j === 1 || (masked && topics.includes(page[j])) ? 0 : Math.exp(x),
    );
    const z = row.reduce((s, x) => s + x, 0);
    return row.map((p) => p / z);
  });
  const mix = page.map((_, j) => table.reduce((s, row) => s + row[j], 0) / topics.length);
  const expectedAcc =
    page.reduce((s, _, j) => s + Math.max(...table.map((row) => row[j])), 0) / topics.length;
  const matchedBits = table.reduce((s, p) => s + entropy(p), 0) / topics.length;
  const bits = entropy(mix) - matchedBits;
  console.log({ masked, expectedAcc, marginalBits: entropy(mix), matchedBits, information: bits });
}
