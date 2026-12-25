const { page, sample, ctx, generator } = require("./model.cjs");
for (const x of ["~今夜的月", "~花兒", "~你還記得嗎？", "~玉兒", "~月", "~花"]) {
  const c = ctx(x),
    r = generator(408);
  let s = "";
  for (let i = 0; i < 36; i++) {
    const y = page[sample(c.logProbs(), 0.85, r)];
    s += y;
    c.write(y);
  }
  console.log(x, JSON.stringify(s));
}
