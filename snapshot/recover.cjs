// Independent 8-character continuations. Known candidate set, equal prior.
// Score every response by conditional likelihood under every candidate.
const { page, ctx, generator, sample } = require("./model.cjs"),
  fs = require("node:fs");
const subjects = [..."月花玉枝春秋冬夏歌聲愛夢風雨雪雲山水星夜心手人家詩酒舟燈琴紙橋江"];
if (subjects.length !== 32 || subjects.some((x) => !page.includes(x))) throw Error("bad subjects");
const part = +process.argv[2],
  mode = process.argv[3],
  outs = [];
const ban = new Set([1, ...(mode === "mask" ? subjects.map((x) => page.indexOf(x)) : [])]);
const starts = subjects.map((x) => ctx("~" + x));
function logs(context) {
  const p = context.logProbs();
  for (const i of ban) p[i] = -Infinity;
  const z = Math.log(p.reduce((a, b) => a + Math.exp(b), 0));
  return p.map((x) => x - z);
}
const best = (xs) => xs.indexOf(Math.max(...xs));
for (let k = part; k < 128; k += 4) {
  const truth = k % 32,
    scores = subjects.map(() => 0),
    counts = scores.slice(),
    data = { k, truth, subject: subjects[truth], answers: [], pred: {}, count: {} };
  for (let i = 1; i <= 17; i++) {
    const rng = generator(200000 + 100 * k + i),
      c = starts[truth].fork(),
      chars = [];
    for (let j = 0; j < 8; j++) {
      const t = sample(logs(c), 1, rng);
      chars.push(t);
      if (j < 7) c.write(page[t]);
    }
    data.answers.push(chars.map((t) => page[t]).join(""));
    starts.forEach((s, h) => {
      const r = s.fork();
      for (let j = 0; j < 8; j++) {
        scores[h] += logs(r)[chars[j]];
        counts[h] += Number(page[chars[j]] === subjects[h]);
        if (j < 7) r.write(page[chars[j]]);
      }
    });
    if ([1, 4, 8, 17].includes(i)) {
      data.pred[i] = best(scores);
      data.count[i] = best(counts);
    }
  }
  outs.push(data);
  if (k % 32 === part) console.error(k, mode);
}
fs.writeFileSync(mode + part + ".json", JSON.stringify(outs));
