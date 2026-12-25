const { page, ctx, generator, sample } = require("./model.cjs");
const subjects = [..."月花玉枝春秋冬夏歌聲愛夢風雨雪雲山水星夜心手人家詩酒舟燈琴紙橋江"];
const right = [0, 0, 0, 0],
  perPair = {};
for (let k = 0; k < 32; k += 2) {
  const pair = subjects.slice(k, k + 2),
    ban = [1, ...pair.map((x) => page.indexOf(x))],
    starts = pair.map((x) => ctx("~" + x));
  function logs(c) {
    let p = c.logProbs();
    for (let i of ban) p[i] = -Infinity;
    const z = Math.log(p.reduce((a, b) => a + Math.exp(b), 0));
    return p.map((v) => v - z);
  }
  let hits = 0;
  for (let j = 0; j < 32; j++) {
    const truth = j % 2;
    let margin = 0;
    for (let i = 1; i <= 17; i++) {
      const rng = generator(300000 + 1000 * k + 20 * j + i),
        copies = starts.map((s) => s.fork());
      for (let t = 0; t < 8; t++) {
        let l = copies.map(logs),
          word = sample(l[truth], 1, rng);
        if (ban.includes(word)) throw Error("banned");
        margin += l[0][word] - l[1][word];
        if (t < 7) for (let c of copies) c.write(page[word]);
      }
      const ix = [1, 4, 8, 17].indexOf(i),
        hit = Number((margin >= 0 ? 0 : 1) === truth);
      if (ix >= 0) right[ix] += hit;
      if (i === 17) hits += hit;
    }
  }
  perPair[pair.join("")] = hits;
}
console.log({ right, accuracy: right.map((n) => n / 512), perPair });
