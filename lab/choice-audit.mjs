const bedrock = process.argv.includes("--bedrock");
const prefix = bedrock || process.argv.includes("--student") ? "student-" : "";
import fs from "node:fs";
import assert from "node:assert/strict";
const { results } = JSON.parse(fs.readFileSync((bedrock ? "bedrock-" : prefix) + "decisions.json"));
const cases = JSON.parse(fs.readFileSync(prefix + "cases.json"));
for (const method of ["error", "raw"]) {
  const histogram = { A: 0, B: 0, C: 0, D: 0 };
  let ties = 0,
    anyMaximum = 0,
    mismatch = 0;
  for (const { t, i, reply, prompt } of results.filter((r) => r.condition === method)) {
    const letter = reply.trim();
    const numbers = cases[t].reports[i][method],
      display = numbers.map((v) => Number(v.toFixed(2)));
    assert.deepEqual(
      prompt
        .trim()
        .split("\n")
        .slice(-4)
        .map((x) => Number(x.split(" ").at(-1))),
      display,
    );
    const max = Math.max(...display);
    ties += Number(display.filter((v) => v === max).length > 1);
    mismatch += Number(display.indexOf(max) !== numbers.indexOf(Math.max(...numbers)));
    if (!/^[ABCD]$/.test(letter)) continue;
    histogram[letter]++;
    anyMaximum += Number(display["ABCD".indexOf(letter)] === max);
  }
  console.log({ method, histogram, ties, anyMaximum, changedArgmaxAfterRounding: mismatch });
}
