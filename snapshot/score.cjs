const base = "./";
const { ctx, page } = require(base + "model.cjs"),
  fs = require("node:fs");
const subjects = [..."月花玉枝春秋冬夏歌聲愛夢風雨雪雲山水星夜心手人家詩酒舟燈琴紙橋江"];
const mode = process.argv[2],
  part = +process.argv[3],
  rows = require(base + mode + part + ".json");
const initial = subjects.map((ch) => ctx("~" + ch)),
  excluded = [1, ...(mode === "mask" ? subjects.map((x) => page.indexOf(x)) : [])];
const tests = [1, 4, 8, 17],
  right = tests.map(() => 0),
  err = [];
function seqScore(start, s) {
  const c = start.fork();
  let lp = 0;
  for (let i = 0; i < s.length; i++) {
    const scores = c.logProbs();
    const scale = 1 - excluded.reduce((v, j) => v + Math.exp(scores[j]), 0);
    lp += scores[page.indexOf(s[i])] - Math.log(scale);
    if (i + 1 < s.length) c.write(s[i]);
  }
  return lp;
}
for (let row of rows) {
  const scores = new Float64Array(32);
  for (let i = 0; i < 17; i++) {
    for (let j = 0; j < 32; j++) scores[j] += seqScore(initial[j], row.answers[i]);
    let ix = tests.indexOf(i + 1);
    if (ix < 0) continue;
    let pred = scores.indexOf(Math.max(...scores));
    if (pred !== row.pred[i + 1]) err.push([row.k, i + 1, pred, row.pred[i + 1]]);
    right[ix] += Number(subjects[pred] === row.subject);
  }
}
fs.writeFileSync("rescore-" + mode + part + ".json", JSON.stringify({ right, err }));
