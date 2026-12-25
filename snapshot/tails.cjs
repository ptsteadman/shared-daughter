// Four disjoint seed streams. Fixed-length, T=1, keep poem boundaries as in demo.
const { ctx, page, generator, sample } = require("./model.cjs");
const fs = require("node:fs"),
  part = Number(process.argv[2]);
const subjects = ["月", "花"],
  out = [];
for (let n = part; n < 512; n += 4) {
  for (let j = 0; j < 2; j++) {
    const seed = 100000 + 2 * n + j,
      rng = generator(seed),
      subject = subjects[j],
      c = ctx("~" + subject);
    let continuation = "";
    for (let t = 0; t < 159; t++) {
      const ch = page[sample(c.logProbs(), 1, rng)];
      continuation += ch;
      if (t < 158) c.write(ch);
    }
    out.push({ n, subject, seed, continuation });
  }
  if (n % 128 === part) console.error(part, n);
}
fs.writeFileSync("samples" + part + ".json", JSON.stringify(out));
