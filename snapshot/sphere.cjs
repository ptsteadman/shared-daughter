// Fit a 32-dimensional sphere on even vocabulary columns, test held-out odds.
const { bytes, page } = require("./model.cjs");
const d = new Float32Array(bytes, 4 * 96 * 384, 32 * 384);
const X = page.map((_, j) => Array.from({ length: 32 }, (_, i) => d[384 * i + j]));
const dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);
const samples = X.filter((_, j) => j % 2 === 0).map((x) => [...x, 1, dot(x, x)]);
const matrix = samples[0]
  .slice(0, -1)
  .map((_, i) => samples[0].map((_, j) => samples.reduce((s, x) => s + x[i] * x[j], 0)));
const n = matrix.length;
for (let i = 0; i < n; i++) {
  let p = i;
  for (let j = i + 1; j < n; j++) if (Math.abs(matrix[j][i]) > Math.abs(matrix[p][i])) p = j;
  [matrix[i], matrix[p]] = [matrix[p], matrix[i]];
  const a = matrix[i][i];
  if (Math.abs(a) < 1e-14) {
    console.log("singular", i);
    break;
  }
  for (let k = i; k <= n; k++) matrix[i][k] /= a;
  for (let j = 0; j < n; j++)
    if (j !== i) {
      const c = matrix[j][i];
      for (let k = i; k <= n; k++) matrix[j][k] -= matrix[i][k] * c;
    }
}
const center = matrix.slice(0, 32).map((row) => row[n] / 2),
  r = Math.sqrt(matrix[32][n] + dot(center, center));
const hold = X.filter((_, j) => j % 2 === 1).map((x) =>
  Math.hypot(...x.map((v, i) => v - center[i])),
);
console.log({
  r,
  min: Math.min(...hold),
  max: Math.max(...hold),
  maxError: Math.max(...hold.map((v) => Math.abs(v - r))),
});
