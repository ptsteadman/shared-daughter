const { createModel, generator, sample } = require("./worker.cjs"),
  meta = require("./meta.json"),
  fs = require("node:fs");
const b = fs.readFileSync("step400.f32"),
  bytes = b.buffer.slice(b.byteOffset, b.byteOffset + b.length),
  page = [...meta.page],
  model = createModel(meta, bytes);
const ctx = (s) => {
  const c = model.context();
  c.write(s);
  return c;
};
const probs = (s) => ctx(s).logProbs();
module.exports = { meta, bytes, page, model, ctx, probs, generator, sample };
