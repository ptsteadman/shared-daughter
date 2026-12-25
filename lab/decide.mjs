const prefix = process.argv.includes("--student") ? "student-" : "";
import fs from "node:fs";
import { chat, model } from "./inference.mjs";
const cases = JSON.parse(fs.readFileSync(prefix + "cases.json"));
const { events, styles } = JSON.parse(fs.readFileSync("authors.json"));
const results = [];
for (const { t, reports } of cases)
  for (let i = 0; i < 3; i++)
    for (const condition of ["error", "raw"]) {
      const values = reports[i][condition].map((v) => Number(v.toFixed(2)));
      const prompt =
        `You are a ${styles[i]} monitoring server events. Your shared predictor gives these ${condition === "error" ? "observed minus expected counts" : "observed counts"}. Send the letter of the largest number (not largest absolute magnitude). Reply with one letter only, A, B, C or D.\n` +
        events.map((event, j) => "ABCD"[j] + " " + event + " " + values[j]).join("\n");
      const turn = await chat(prompt, 12200 + 3 * t + i, 5, 0);
      results.push({ t, i, condition, ...turn });
      if (results.length % 12 === 0) console.log(results.length);
    }
fs.writeFileSync(prefix + "decisions.json", JSON.stringify({ model, results }, null, 2) + "\n");
