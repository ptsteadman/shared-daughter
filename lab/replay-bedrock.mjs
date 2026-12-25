// Exactly the 192 archived synthetic neural decision prompts, no raw input files
// or secrets sent. No new inference unless requested with --run.
import fs from "node:fs";
import { converse } from "./bedrock.mjs";
import assert from "node:assert/strict";
const model = process.env.MODEL || "qwen.qwen3-next-80b-a3b";
const { results: source } = JSON.parse(fs.readFileSync("student-decisions.json"));
assert.equal(source.length, 192);
const file = "bedrock-replay.jsonl";
const saved = fs.existsSync(file)
  ? fs
      .readFileSync(file, "utf8")
      .trim()
      .split("\n")
      .filter(Boolean)
      .map((s) => JSON.parse(s))
  : [];
const done = new Set();
for (let row of saved) {
  assert.equal(row.model, model);
  assert.equal(source[row.id].prompt, row.prompt);
  assert(!done.has(row.id));
  done.add(row.id);
}
const queue = source.map((_, i) => i).filter((i) => !done.has(i));
console.log({ model, remaining: queue.length, outputLimit: 5 });
if (!process.argv.includes("--run")) process.exit(0);
async function work() {
  while (queue.length) {
    const id = queue.shift(),
      { t, i, condition, prompt, max_tokens, temperature } = source[id];
    assert.equal(max_tokens, 5);
    assert.equal(temperature, 0);
    assert(prompt.length < 600);
    const turn = await converse(model, prompt, max_tokens, temperature);
    const row = { model, id, t, i, condition, ...turn };
    fs.appendFileSync(file, JSON.stringify(row) + "\n");
    saved.push(row);
    if (saved.length % 24 === 0) console.log(saved.length);
  }
}
await Promise.all([work(), work(), work()]);
const results = saved.sort((a, b) => a.id - b.id);
fs.writeFileSync("bedrock-decisions.json", JSON.stringify({ model, results }, null, 2) + "\n");
console.log(
  "tokens",
  results.reduce((t, r) => [t[0] + r.usage.inputTokens, t[1] + r.usage.outputTokens], [0, 0]),
);
