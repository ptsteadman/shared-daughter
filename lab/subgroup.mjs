// Re-score saved votes, splitting on whether the target was already common.
import fs from "node:fs";
const data = JSON.parse(fs.readFileSync("votes.json", "utf8"));
for (const [method, j] of [
  ["raw", 2],
  ["residual", 3],
]) {
  const buckets = [
    { n: 0, wins: 0 },
    { n: 0, wins: 0 },
  ];
  let ties = 0,
    neutral = 0;
  for (const row of data) {
    const [y, c] = row,
      counts = [0, 0, 0, 0];
    row[j].forEach((id) => counts[id]++);
    const high = Math.max(...counts),
      tied = counts.filter((v) => v === high).length;
    const bucket = buckets[Number(y === c)];
    bucket.n++;
    bucket.wins += Number(counts.indexOf(high) === y);
    ties += Number(tied > 1);
    neutral += Number(counts[y] === high) / tied;
  }
  console.log({
    method,
    different: buckets[0],
    same: buckets[1],
    ties,
    tieNeutralAccuracy: neutral / data.length,
  });
}
