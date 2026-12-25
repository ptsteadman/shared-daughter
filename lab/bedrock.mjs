// Amazon Bedrock Converse via AWS CLI v2. Auth and SigV4 stay in the CLI.
// Only experiment text and inference settings enter the model request.
import { execFile } from "node:child_process";
import { promisify } from "node:util";
const run = promisify(execFile);
export async function converse(model, prompt, max_tokens, temperature) {
  if (!process.env.AWS_PROFILE || !process.env.AWS_REGION)
    throw Error("Set AWS_PROFILE and AWS_REGION explicitly");
  const messages = [{ role: "user", content: [{ text: prompt }] }];
  const args = [
    "bedrock-runtime",
    "converse",
    "--model-id",
    model,
    "--messages",
    JSON.stringify(messages),
    "--inference-config",
    JSON.stringify({ maxTokens: max_tokens, temperature }),
    "--output",
    "json",
    "--no-cli-pager",
  ];
  const { stdout } = await run("aws", args, {
    timeout: 90000,
    env: { ...process.env, AWS_MAX_ATTEMPTS: "1" },
  });
  const { output, usage, stopReason } = JSON.parse(stdout);
  const reply = output.message.content.map((x) => x.text || "").join("");
  if (!reply.trim()) throw Error("Bedrock returned no visible answer: " + stopReason);
  return {
    prompt,
    max_tokens,
    temperature,
    reply,
    usage: { inputTokens: usage.inputTokens, outputTokens: usage.outputTokens },
    stopReason,
  };
}
