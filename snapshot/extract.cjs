const fs = require("node:fs"),
  crypto = require("node:crypto");
const html = fs.readFileSync("index.html", "utf8");
if (
  crypto.createHash("sha256").update(html).digest("hex") !==
  "b64b573c6baa96f0747d6fc91ed2f5b1c61607dc2dd4b3ad92ce6932bc476982"
)
  throw Error("Review sampler source before using a different version.");
const meta = JSON.parse(html.match(/const meta = (.*);/)[1]);
const data = Buffer.from(html.match(/const packed = '([^']+)'/)[1], "base64");
fs.writeFileSync("meta.json", JSON.stringify(meta, null, 2));
fs.writeFileSync("step400.f32", data);
const code = html.split('id="worker">')[1].split("let model;")[0];
fs.writeFileSync("worker.cjs", code + "\nmodule.exports={createModel,generator,sample};\n");
console.log(meta.c, data.length, crypto.createHash("sha256").update(data).digest("hex"));
