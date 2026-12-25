const base = "./";
const { ctx, page, sample, generator } = require(base + "model.cjs");
const fs = require("node:fs"),
  part = +process.argv[2],
  trials = [];
for (let i = part; i < 1024; i += 4) {
  let subj = "月花"[(i + Math.floor(i / 2)) % 2],
    c = ctx("~" + subj),
    rng = generator(4542000 + i),
    text = "";
  for (let j = 0; j < 159; j++) {
    const ch = page[sample(c.logProbs(), 1, rng)];
    text += ch;
    c.write(ch);
  }
  const s = text.slice(127),
    delta = (s.split("月").length - s.split("花").length) * (subj === "月" ? 1 : -1);
  trials.push([i, subj, s, delta]);
}
fs.writeFileSync("fresh" + part + ".json", JSON.stringify(trials));
