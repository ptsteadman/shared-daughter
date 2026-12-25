import { student } from "./student.mjs";
import fs from "node:fs";
import assert from "node:assert/strict";
const authors = JSON.parse(fs.readFileSync("authors.json"));
const voices = authors.turns.map(({ reply }, i) => {
  let a = JSON.parse(
    reply.slice(reply.indexOf("["), reply.lastIndexOf("]") + 1).replace(/,\s*\]/g, "]"),
  );
  // The archived pilot response gave four rows of four events, in columns.
  if (i === 0 && a.length === 4 && a.every((x) => x.length === 4))
    a = a[0].map((_, j) => a.map((r) => r[j]));
  assert(
    a.length === 4 &&
      a.every((r) => Array.isArray(r) && r.length && r.every((s) => typeof s === "string")),
  );
  return a;
});
const axis = [0, 1, 2, 3],
  roles = [0, 1, 2],
  labels = voices[0].map((row) => row[0]);
function random(seed) {
  let x = seed;
  return (n) => {
    x ^= x << 13;
    x ^= x >>> 17;
    x ^= x << 5;
    return Math.floor((n * (x >>> 0)) / 4294967296);
  };
}
const zeros = () => axis.map(() => 0);
const best = (a) => a.indexOf(Math.max(...a));
const add = (a, b) => a.map((v, i) => v + b[i]);
const minus = (a, b) => a.map((v, i) => v - b[i]);
const sum = (xs) => xs.reduce(add, zeros());
const unit = (k) => axis.map((i) => Number(i === k));
const normalize = (a) => a.map((v) => v / a.reduce((x, y) => x + y, 0));
const vote = (ids) => best(sum(ids.map(unit)));
const message = (r, i, k, drift) => {
  const choices = voices[i][drift && i > 0 ? (k + 1) % 4 : k];
  return choices[r(choices.length)];
};
const draw = (r, context) => (r(100) < 48 ? context : r(4));
// Learn phrase -> next pilot header, plus expected phrase scores per context.
// Headers are provided by a synchronized feed at calibration, never at test time.
function train(n, drift, seed) {
  const r = random(seed),
    counts = roles.map(() => new Map()),
    history = [];
  for (let t = 0; t < n; t++) {
    const c = r(4),
      event = draw(r, c),
      text = roles.map((i) => message(r, i, event, drift));
    history.push({ c, text, header: labels[event] });
    for (let i of roles) {
      const a = counts[i].get(text[i]) || axis.map(() => 0.5);
      a[labels.indexOf(labels[event])]++;
      counts[i].set(text[i], a);
    }
  }
  const lex = counts.map((m) => Object.fromEntries([...m].map(([x, a]) => [x, normalize(a)])));
  const prior = roles.map((i) =>
    axis.map((c) =>
      normalize(
        sum(
          history
            .filter((row) => row.c === c)
            .map((row) => lex[i][row.text[i]])
            .concat([axis.map(() => 0.5)]),
        ),
      ),
    ),
  );
  return { labels, lex, prior, n, examples: history.slice(0, 3) };
}
const resolve = (model, i, x) =>
  Object.hasOwn(model.lex[i], x) ? model.lex[i][x] : axis.map(() => 0.25);
function read(model, i, text, c) {
  const obs = text.map((x) => resolve(model, i, x));
  const predicted = sum(obs.map(() => model.prior[i][c]));
  const raw = sum(obs),
    error = minus(raw, predicted);
  return {
    raw,
    error,
    direct: best(raw),
    residual: best(error),
    hard: best(minus(sum(obs.map((v) => unit(best(v)))), predicted)),
  };
}
const baseline = train(1536, false, 811),
  refreshed = train(1536, true, 833),
  early = train(48, false, 811);
fs.writeFileSync("predictor.json", JSON.stringify({ baseline, refreshed, early }, null, 2) + "\n");
function simulate(model, drift, n = 4096, seed = 8713, shift = 22, save = false) {
  const rand = random(seed),
    scramble = random(seed + 9),
    totals = {},
    cases = [],
    test = [];
  for (let t = 0; t < n; t++) {
    const target = t % 4,
      c = rand(4),
      messages = roles.map((i) =>
        Array.from({ length: 12 }, () =>
          message(rand, i, rand(100) < shift ? target : draw(rand, c), drift),
        ),
      );
    const reports = messages.map((words, i) => read(model, i, words, c));
    const ids = reports.map((x) => x.residual),
      direct = reports.map((x) => x.direct);
    const permutation = 1 + scramble(3);
    const predictions = {
      majority: vote(direct),
      residual: vote(ids),
      hardLookup: vote(reports.map((x) => x.hard)),
      commonRelabel: (voteWithOriginalTie(ids, permutation) + 4 - permutation) % 4,
      independentMaps: vote(ids.map((x) => (x + scramble(4)) % 4)),
      oneStream: ids[0],
      pooled: best(sum(reports.map((x) => x.error))),
      singleReader: best(sum(messages.map((m, i) => read(model, i, m, c).error))),
      sameVoice36: read(
        model,
        0,
        Array.from({ length: 36 }, () =>
          message(scramble, 0, scramble(100) < shift ? target : draw(scramble, c), drift),
        ),
        c,
      ).residual,
    };
    assert.equal(predictions.pooled, predictions.singleReader);
    assert.equal(predictions.commonRelabel, predictions.residual);
    for (let [k, p] of Object.entries(predictions))
      totals[k] = (totals[k] || 0) + Number(p === target);
    if (save && t < 32) cases.push({ t, c, target, messages, reports, predictions });
    test.push([target, c, direct, ids]);
  }
  if (save) {
    fs.writeFileSync(
      (save === "student" ? "student-" : "") + "cases.json",
      JSON.stringify(cases, null, 2) + "\n",
    );
    fs.writeFileSync(
      (save === "student" ? "student-" : "") + "votes.json",
      JSON.stringify(test) + "\n",
    );
  }
  return {
    n,
    shift,
    correct: totals,
    accuracy: Object.fromEntries(Object.entries(totals).map(([k, v]) => [k, v / n])),
  };
}
function voteWithOriginalTie(ids, p) {
  const counts = sum(ids.map((x) => unit((x + p) % 4)));
  return (best(axis.map((x) => counts[(x + p) % 4])) + p) % 4;
}
const results = {
  aligned: simulate(baseline, false, 4096, 8713, 22, true),
  noSignal: simulate(baseline, false, 4096, 8713, 0),
  early: simulate(early, false),
  stale: simulate(baseline, true),
  updated: simulate(refreshed, true),
};
fs.writeFileSync("scores.json", JSON.stringify(results, null, 2) + "\n");
console.table(Object.fromEntries(Object.entries(results).map(([name, s]) => [name, s.accuracy])));

// An oracle knows the generator and dialects. Reconstruct the same test cases
// and score each potential cause via its likelihood, including ambiguous phrases.
function contrast(model) {
  const r = random(8713),
    rows = [];
  const weights = voices.map(
    (a) =>
      new Map(
        [...new Set(a.flat())].map((s) => [
          s,
          a.map((group) => group.filter((x) => s === x).length / group.length),
        ]),
      ),
  );
  for (let t = 0; t < 4096; t++) {
    const y = t % 4,
      c = r(4),
      messages = roles.map((i) =>
        Array.from({ length: 12 }, () => message(r, i, r(100) < 22 ? y : draw(r, c), false)),
      );
    const ll = messages.map((words, i) =>
      sum(
        words.map((x) => {
          const w = weights[i].get(x);
          const background = w.reduce((s, p, k) => s + p * (k === c ? 0.61 : 0.13), 0);
          return w.map((p) => Math.log(0.78 * background + 0.22 * p));
        }),
      ),
    );
    const reports = messages.map((m, i) => read(model, i, m, c));
    rows.push({
      same: y === c,
      truth: y,
      raw: vote(reports.map((v) => v.direct)),
      error: vote(reports.map((v) => v.residual)),
      likelihood: vote(ll.map(best)),
      joint: best(sum(ll)),
    });
  }
  return Object.fromEntries(
    ["all", "same", "different"].map((group) => {
      const sample = rows.filter((row) => group === "all" || row.same === (group === "same"));
      return [
        group,
        {
          n: sample.length,
          ...Object.fromEntries(
            ["raw", "error", "likelihood", "joint"].map((k) => [
              k,
              sample.filter((row) => row[k] === row.truth).length,
            ]),
          ),
        },
      ];
    }),
  );
}
student({ voices, roles, axis, random, message, draw, simulate });
const before = contrast(baseline);
assert.equal(before.all.error, results.aligned.correct.residual);
assert.equal(before.all.raw, results.aligned.correct.majority);
const checks = { before };
if (fs.existsSync("repair.json")) {
  const {
    fix: { reply },
  } = JSON.parse(fs.readFileSync("repair.json"));
  const replacements = JSON.parse(reply.slice(reply.indexOf("["), reply.lastIndexOf("]") + 1));
  assert(replacements.length === 3 && replacements.every((x) => typeof x === "string"));
  voices[2][3] = replacements;
  const next = train(1536, false, 811);
  checks.after = contrast(next);
  fs.writeFileSync("repaired-predictor.json", JSON.stringify(next, null, 2) + "\n");
}
console.log(checks);
fs.writeFileSync("controls.json", JSON.stringify(checks, null, 2) + "\n");
