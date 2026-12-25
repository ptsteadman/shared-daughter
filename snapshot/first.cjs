// Use only position 1 of each saved continuation. Compare a 32 x 384 first-token table
// with a table estimated from the other three independent trials per class.
const { page, probs } = require("./model.cjs");
for (let mode of ["plain", "mask"]) {
  const data = [0, 1, 2, 3]
    .flatMap((n) => require("./" + mode + n + ".json"))
    .sort((a, b) => a.k - b.k);
  const subjects = data.slice(0, 32).map((d) => d.subject);
  const logp = subjects.map((x) => {
    const p = probs("~" + x);
    p[1] = -Infinity;
    if (mode === "mask") for (let y of subjects) p[page.indexOf(y)] = -Infinity;
    let z = Math.log(p.reduce((s, v) => s + Math.exp(v), 0));
    return p.map((v) => v - z);
  });
  for (let len of [1, 4, 8, 17]) {
    let exact = 0,
      train = 0;
    for (const d of data) {
      const trials = d.answers.slice(0, len);
      function hit(s) {
        let top = Math.max(...s);
        return s[d.truth] === top ? 1 / s.filter((v) => v === top).length : 0;
      }
      exact += hit(logp.map((p) => trials.reduce((a, t) => a + p[page.indexOf(t[0])], 0)));
      train += hit(
        subjects.map((_, k) => {
          const rest = data
            .filter(
              (e) => e.truth === k && e.k !== d.k && Math.floor(e.k / 32) !== Math.floor(d.k / 32),
            )
            .flatMap((e) => e.answers);
          const freq = new Uint16Array(page.length);
          for (const s of rest) freq[page.indexOf(s[0])]++;
          return trials.reduce((a, t) => a + Math.log(0.25 + freq[page.indexOf(t[0])]), 0);
        }),
      );
    }
    console.log(
      mode,
      len,
      "first char only, exact vs empirical frequency table",
      exact / 128,
      train / 128,
    );
  }
}
