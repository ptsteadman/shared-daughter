// Match each reader to the archived student prompts, and pair scores by case.
import fs from "node:fs";
import assert from "node:assert/strict";
const read = (file) => JSON.parse(fs.readFileSync(file, "utf8"));
const cases = read("student-cases.json");
const readers = ["student-decisions.json", "bedrock-decisions.json"].map(read);
const ids = "ABCD";
const pick = (x) => x.indexOf(Math.max(...x));
const summarize = ({ results, model }) => {
  const hist = [0, 0, 0, 0],
    paired = { both: 0, errorOnly: 0, rawOnly: 0, neither: 0 };
  let matched = 0,
    inputTokens = 0,
    outputTokens = 0;
  assert.equal(results.length, cases.length * 6);
  results.forEach(({ prompt, reply, t, i, condition, usage }, j) => {
    const local = readers[0].results[j];
    assert.deepEqual([prompt, t, i, condition], [local.prompt, local.t, local.i, local.condition]);
    const id = ids.indexOf(reply.trim());
    assert.match(reply.trim(), /^[A-D]$/);
    hist[id]++;
    const displayed = cases[t].reports[i][condition].map((x) => Number(x.toFixed(2)));
    matched += Number(displayed[id] === Math.max(...displayed));
    inputTokens += usage?.inputTokens || 0;
    outputTokens += usage?.outputTokens || 0;
  });
  for (const { t, target } of cases) {
    const [error, raw] = ["error", "raw"].map((condition) => {
      const votes = results.filter((r) => r.t === t && r.condition === condition);
      assert.equal(votes.length, 3);
      const counts = Array.from(ids, (c) => votes.filter((r) => r.reply.trim() === c).length);
      return pick(counts) === target;
    });
    paired[error ? (raw ? "both" : "errorOnly") : raw ? "rawOnly" : "neither"]++;
  }
  return {
    model,
    matched,
    hist,
    paired,
    tokens: inputTokens ? { inputTokens, outputTokens } : null,
  };
};
console.log(JSON.stringify(readers.map(summarize), null, 2));
