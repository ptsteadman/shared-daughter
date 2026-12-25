for (let mode of ["plain", "mask"]) {
  const data = [0, 1, 2, 3]
    .flatMap((n) => require("./" + mode + n + ".json"))
    .sort((a, b) => a.k - b.k);
  const subjects = [...new Set(data.map((d) => d.subject))];
  if (
    data.length !== 128 ||
    subjects.length !== 32 ||
    data.some(
      (d, k) =>
        d.k !== k ||
        d.truth !== k % 32 ||
        d.answers.length !== 17 ||
        d.answers.some(
          (a) =>
            [...a].length !== 8 || (mode === "mask" && [...a].some((x) => subjects.includes(x))),
        ),
    )
  )
    throw Error("validation");
  console.log(mode, subjects.join(""));
  for (let n of [1, 4, 8, 17]) {
    let correct = data.filter((r) => r.pred[n] === r.truth).length,
      shuffled = data.filter((r) => r.pred[n] === (r.truth + 1) % 32).length;
    let counts = data.reduce((a, r) => {
      const t = r.answers.slice(0, n).join("");
      const f = subjects.map((x) => t.split(x).length - 1),
        best = Math.max(...f);
      return a + (f[r.truth] === best ? 1 / f.filter((v) => v === best).length : 0);
    }, 0);
    console.log(n, correct, correct / 128, "count", counts / 128, "shift-label", shuffled / 128);
  }
}
