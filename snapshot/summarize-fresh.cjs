const rows = [0, 1, 2, 3].flatMap((i) => require("./fresh" + i + ".json"));
for (let sub of ["月", "花", "both"]) {
  const a = rows.filter((x) => x[1] === sub || sub === "both"),
    right = a.filter((x) => x[3] > 0).length,
    wrong = a.filter((x) => x[3] < 0).length;
  console.log({
    sub,
    right,
    wrong,
    ties: a.length - right - wrong,
    acc: 0.5 + (right - wrong) / (2 * a.length),
  });
}
