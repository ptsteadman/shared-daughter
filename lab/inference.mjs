import { converse } from "./bedrock.mjs";
const aws = process.env.PROVIDER === "bedrock";
export const model =
  process.env.MODEL || (aws ? "qwen.qwen3-next-80b-a3b" : "Qwen/Qwen2.5-1.5B-Instruct");
const base = process.env.BASE_URL || "http://127.0.0.1:18371/v1";
if (!base.startsWith("https://") && !/^http:\/\/(localhost|127\.0\.0\.1):\d+\//.test(base))
  throw Error("Use HTTPS or loopback.");
export async function chat(prompt, seed, max_tokens, temperature) {
  if (aws) return converse(model, prompt, max_tokens, temperature);
  const payload = {
    model,
    messages: [{ role: "user", content: prompt }],
    seed,
    max_tokens,
    temperature,
  };
  const headers = { "Content-Type": "application/json" };
  if (process.env.MODEL_KEY) headers.Authorization = "Bearer " + process.env.MODEL_KEY;
  const response = await fetch(base + "/chat/completions", {
    method: "POST",
    redirect: "error",
    headers,
    body: JSON.stringify(payload),
    signal: AbortSignal.timeout(120000),
  });
  if (!response.ok) throw Error("Inference failed: HTTP " + response.status);
  return {
    prompt,
    seed,
    max_tokens,
    temperature,
    reply: (await response.json()).choices[0].message.content,
  };
}
