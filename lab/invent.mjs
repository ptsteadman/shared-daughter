import fs from "node:fs";
import { chat, model } from "./inference.mjs";
const styles = [
  "harbor pilot writing a logbook",
  "poet describing a forest",
  "musician describing a rehearsal",
];
const events = [
  "requests waiting in a queue",
  "memory nearly full",
  "network link down",
  "processor overheating",
];
const turns = [];
for (const [i, style] of styles.entries()) {
  const prompt = `You monitor four server events. Invent your own short code phrases in the voice of a ${style}. For each event invent three distinct descriptions of two to four words each. Never reuse a phrase. Events in order: ${events.join(", ")}. Return ONLY a JSON array of four arrays of three strings each, in event order. No markdown, no explanations.`;
  const turn = await chat(prompt, 6020 + i, 350, 0.8);
  turns.push(turn);
  console.log(turn.reply);
}
fs.writeFileSync("authors.json", JSON.stringify({ model, events, styles, turns }, null, 2) + "\n");
