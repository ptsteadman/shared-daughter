// Small neural language model. Each line is <role> words ... <end> <event>.
// Only the four event logits are used when reading a completed phrase.
import fs from "node:fs";
export function student({ voices, roles, axis, random, message, draw, simulate }) {
  const tokenize = (x) => x.toLowerCase().split(/\s+/);
  const words = [
    ...new Set([
      ...axis.map((i) => "#" + i),
      ...roles.map((i) => "@" + i),
      "<end>",
      ...voices.flat(2).flatMap(tokenize),
    ]),
  ];
  const idx = new Map(words.map((x, i) => [x, i]));
  const width = 24,
    vocab = words.length,
    seed = random(1001),
    stream = random(811);
  const array = () =>
    Float32Array.from({ length: vocab * width }, () => (seed(65536) / 65536 - 0.5) * 0.25);
  const input = array(),
    output = array(),
    p = new Float64Array(vocab),
    h = new Float64Array(width),
    dh = h.slice();
  function predict(ids, n, truth = -1) {
    h.fill(0);
    const scale = 1 / Math.sqrt(n);
    // Combine prefix information with additional weight on its last word.
    for (let t = 0; t < n; t++) {
      const a = scale + Number(t === n - 1);
      for (let j = 0; j < width; j++) h[j] += a * input[ids[t] * width + j];
    }
    for (let j = 0; j < width; j++) h[j] = Math.tanh(h[j]);
    let max = -Infinity;
    for (let k = 0; k < vocab; k++) {
      let total = 0;
      for (let j = 0; j < width; j++) total += output[k * width + j] * h[j];
      p[k] = total;
      max = Math.max(max, total);
    }
    let z = 0;
    for (let k = 0; k < vocab; k++) z += p[k] = Math.exp(p[k] - max);
    for (let k = 0; k < vocab; k++) p[k] /= z;
    if (truth >= 0) {
      dh.fill(0);
      for (let k = 0; k < vocab; k++) {
        const delta = 0.06 * (Number(k === truth) - p[k]);
        for (let j = 0; j < width; j++) {
          dh[j] += delta * output[k * width + j];
          output[k * width + j] += delta * h[j];
        }
      }
      for (let t = 0; t < n; t++) {
        const a = scale + Number(t === n - 1);
        for (let j = 0; j < width; j++) input[ids[t] * width + j] += dh[j] * (1 - h[j] * h[j]) * a;
      }
    }
    return p;
  }
  const encode = (i, s) => ["@" + i, ...tokenize(s), "<end>"].map((x) => idx.get(x));
  const norm = (a) => a.map((v) => v / a.reduce((s, x) => s + x, 0));
  const history = [],
    scores = {};
  function checkpoint(n) {
    const lex = roles.map((i) =>
      Object.fromEntries(
        [...new Set(voices[i].flat())].map((s) => {
          const ids = encode(i, s),
            probs = predict(ids, ids.length);
          return [s, norm(Array.from(probs.slice(0, 4)))];
        }),
      ),
    );
    const prior = roles.map((i) =>
      axis.map((c) =>
        norm(
          axis.map((k) =>
            history.reduce((s, e) => s + (e.c === c ? lex[i][e.text[i]][k] : 0), 0.5),
          ),
        ),
      ),
    );
    const result = simulate({ lex, prior }, false, 4096, 8713, 22, n === 1536 ? "student" : false);
    scores[n] = {
      raw: result.correct.majority,
      residual: result.correct.residual,
      pooled: result.correct.pooled,
      n: result.n,
    };
  }
  for (let t = 1; t <= 1536; t++) {
    const c = stream(4),
      y = draw(stream, c),
      text = roles.map((i) => message(stream, i, y, false));
    history.push({ c, text });
    for (const i of roles) {
      const ids = [...encode(i, text[i]), y];
      for (let j = 1; j < ids.length; j++) predict(ids, j, ids[j]);
    }
    if ([48, 384, 1536].includes(t)) checkpoint(t);
  }
  const examples = roles.map((i) => {
    const ids = [idx.get("@" + i)];
    while (ids.length < 16) {
      const prob = predict(ids, ids.length);
      const k = prob.indexOf(Math.max(...prob));
      ids.push(k);
      if (k < 4) break;
    }
    return ids.map((k) => words[k]).join(" ");
  });
  const params = input.length + output.length;
  fs.writeFileSync(
    "student-weights.json",
    JSON.stringify({ words, width, input: Array.from(input), output: Array.from(output) }) + "\n",
  );
  fs.writeFileSync(
    "student-scores.json",
    JSON.stringify({ params, scores, examples }, null, 2) + "\n",
  );
}
