const bedrock = process.argv.includes("--bedrock");
const prefix = bedrock || process.argv.includes("--student") ? "student-" : "";
import fs from "node:fs";
import assert from "node:assert/strict";
const { results } = JSON.parse(fs.readFileSync((bedrock ? "bedrock-" : prefix) + "decisions.json"));
const cases = JSON.parse(fs.readFileSync(prefix + "cases.json"));
assert.equal(results.length, cases.length * 6);
for (const condition of ["error", "raw"]) {
  let valid = 0,
    correct = 0,
    agreed = 0,
    oracle = 0;
  for (const { t, target, reports, predictions } of cases) {
    const votes = [0, 0, 0, 0];
    const turns = results.filter((x) => x.condition === condition && x.t === t);
    assert.equal(new Set(turns.map((x) => x.i)).size, 3);
    for (let { i, reply } of turns) {
      const m = reply.trim().match(/^([ABCD])\b/i);
      if (!m) continue;
      const v = "ABCD".indexOf(m[1].toUpperCase());
      valid++;
      votes[v]++;
      agreed += Number(v === reports[i][condition === "error" ? "residual" : "direct"]);
    }
    correct += Number(Math.max(...votes) > 0 && votes.indexOf(Math.max(...votes)) === target);
    oracle += Number(predictions[condition === "error" ? "residual" : "majority"] === target);
  }
  console.log({
    condition,
    valid,
    agreed,
    turns: cases.length * 3,
    correct,
    oracle,
    trials: cases.length,
  });
}
