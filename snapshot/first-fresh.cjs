// Simple test. Run this in the experiment directory after model extraction.
const { page, probs } = require("./model.cjs");
const subjects = [..."月花玉枝春秋冬夏歌聲愛夢風雨雪雲山水星夜心手人家詩酒舟燈琴紙橋江"];
let state = 18993201;
const random = () => {
  state ^= state << 13;
  state ^= state >>> 17;
  state ^= state << 5;
  return (state >>> 0) / 2 ** 32;
};
function perm(a) {
  a = a.slice();
  for (let i = 1; i < a.length; i++) {
    let j = Math.floor(random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}
function simulator(labels, mask) {
  const table = labels.map((x) => {
    const p = Array.from(probs("~" + x), (v, i) =>
      i === 1 || (mask && labels.includes(page[i])) ? 0 : Math.exp(v),
    );
    const sum = p.reduce((a, b) => a + b, 0);
    return p.map((v) => v / sum);
  });
  const logs = table.map((row) => row.map(Math.log));
  return (n, nullModel) => {
    let right = 0;
    for (let j = 0; j < labels.length; j++)
      for (let k = 0; k < n; k++) {
        const p = table[nullModel ? 0 : j];
        const ids = Array.from({ length: 17 }, () => {
          let u = random(),
            i = 0;
          while ((u -= p[i]) > 0) i++;
          return i;
        });
        const scores = logs.map((row) => ids.reduce((s, i) => s + row[i], 0));
        right += Number(scores.indexOf(Math.max(...scores)) === j);
      }
    return { right, total: labels.length * n };
  };
}
for (const mask of [false, true]) {
  const f = simulator(subjects, mask);
  const signal = f(256, false),
    fixed = f(256, true);
  const sets = Array.from({ length: 16 }, () =>
    simulator(perm(page.filter((x) => /\p{Script=Han}/u.test(x))).slice(0, 32), mask)(32, false),
  );
  console.log({
    mask,
    signal,
    fixed,
    randomSets: sets.reduce((s, row) => s + row.right, 0) / 16384,
  });
}
