import fs from "node:fs";
import { chat, model } from "./inference.mjs";
const a = JSON.parse(fs.readFileSync("authors.json"));
const { baseline } = JSON.parse(fs.readFileSync("predictor.json"));
const conflicts = Object.entries(baseline.lex[2])
  .filter(([_, p]) => Math.max(...p) < 0.8)
  .map(([s]) => s);
const prompt = `You created a musician's code for monitoring computers. The shared predictor confused queue buildup and processor overheating. You used these ambiguous phrases for both: ${JSON.stringify(conflicts)}. Keep these for the queue only. Invent three NEW phrases for processor overheating that sound like a musician reporting a dangerous increase in heat. Output ONLY a JSON array of three strings, no markdown.`;
const fix = await chat(prompt, 7432, 130, 0.6);
console.log(fix.reply);
fs.writeFileSync("repair.json", JSON.stringify({ model, fix }, null, 2) + "\n");
