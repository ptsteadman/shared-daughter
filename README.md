# Shared Daughter

Can a small predictor trained on messages from separate sessions help them tell one another what changed? This repository contains independent experiments and their negative controls.

* [Routes and shared weights](routes/) tests private scout messages, voluntary preparation, model attribution and checkpoint swaps. [Read the protocol](routes/PREP-PROTOCOL.md) and [paired results](routes/outcomes.txt).
* [Snapshot](snapshot/) probes OpenAI’s public step-400 poetry model. Seventeen independent samples reveal a five-bit opening surprisingly well. Knowing just the first-character distributions suffices for most of the effect.
* [Lab](lab/) trains a new 5,184-parameter next-word model on a synthetic feed built from phrases invented by three Qwen sessions. In a four-way detection game, an arithmetic decoder operating on prediction errors beats a frequency vote. A contextual lookup table does just as well. The language model voting experiment is much weaker.

Read the [methods and results](RESULTS.md) for results, examples, assumptions and limitations. All data are public model outputs or synthetic. There are no EIM-1 weights, private agent logs or upstream sampler binaries here.

## Run locally

Node 22 or newer, no package installation. Run each script in its indicated directory. The quick replay uses the archived Qwen responses and makes no API calls.

```sh
cd lab
node experiment.mjs
node grade.mjs
node grade.mjs --student
node subgroup.mjs
node choice-audit.mjs
node choice-audit.mjs --student
cd ../snapshot
node summarize.cjs
node summarize-fresh.cjs
node threshold.cjs
```

For live snapshot inference, inspect [fetch.sh](snapshot/fetch.sh) and [extract.cjs](snapshot/extract.cjs) first. The latter verifies the exact HTML SHA-256 before extracting the inference code and weights. If upstream changes the file it will stop. The sampler worker runs locally in Node.

```sh
# from snapshot/
sh fetch.sh
node examples.cjs
node inspect.cjs
node descriptors.cjs
node sphere.cjs
node first.cjs
node first-fresh.cjs
node information.cjs
node compress.cjs
node pointer.cjs
node tail-check.cjs
```

To regenerate the larger sample sets, run the following from snapshot/. These commands overwrite experimental outputs, so use a fresh checkout. The second scoring pass uses an independent normalization calculation on the same inference worker.

```sh
for part in 0 1 2 3; do
  node tails.cjs "$part"
  node fresh-tail.cjs "$part"
  for mode in plain mask; do
    node recover.cjs "$part" "$mode"
    node score.cjs "$mode" "$part"
  done
done
node binary.cjs
node summarize.cjs
node summarize-fresh.cjs
node verify.cjs
```

## Rerun the author and reader sessions

The archived run used the [Qwen2.5 1.5B Instruct Q4_K_M GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) with llama.cpp b13713 on Apple Silicon. The model SHA-256 was `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`. The HTTP adapter defaults to http://127.0.0.1:18371/v1. Set BASE_URL to a trusted OpenAI-compatible HTTPS endpoint for third-party inference, MODEL to its open-weight model ID, and MODEL_KEY in the environment if needed. No credentials are recorded. Providers may bill for calls or differ in seed support, output format or quantization.

Run in a separate copy of lab/. Inspect the generated arrays before using them. The parser handles the archived pilot's transposed layout and the musician's trailing commas. A different model may need a different parser. The repair turn specifically targets the collision in the original run. Skip it for a different failure mode and omit repair.json from that run. Each decision pass makes 192 requests. Replays using archived responses are deterministic. Fresh generations can vary.

```sh
node invent.mjs          # three independent author sessions
node experiment.mjs      # update the shared predictors
node repair.mjs          # one follow-up with feedback on confusing phrases
node experiment.mjs
node decide.mjs          # use the lookup table
node decide.mjs --student
node grade.mjs
node grade.mjs --student
```

## Files to inspect

- [Raw author turns](lab/authors.json), [repair](lab/repair.json), [test examples](lab/cases.json), [reader responses](lab/decisions.json) and [neural reader responses](lab/student-decisions.json).
- [Student training](lab/student.mjs), [weights](lab/student-weights.json), [checkpoint scores](lab/student-scores.json), [table estimates](lab/predictor.json), [control counts](lab/controls.json) and [ablation results](lab/scores.json).
- [Saved opening predictions](snapshot/recover.txt), [first character control](snapshot/first-fresh.txt), [mutual information](snapshot/information.txt), [compression](snapshot/compress.txt), [rollover](snapshot/tail-check.txt), [fresh tails](snapshot/fresh.txt) and [copy probe](snapshot/pointer.txt).
- In lab/votes.json each row contains the hidden class, background class, three raw votes and three residual votes. Class IDs 0–3 follow authors.json. Only the evaluator uses hidden labels during testing. The simulated agents receive the background. Ties favor the first class unless tie-neutral credit is explicitly reported.

## Use AWS SSO and Amazon Bedrock

This adapter uses the AWS CLI v2 to sign [Converse](https://docs.aws.amazon.com/cli/latest/reference/bedrock-runtime/converse.html) requests. It does not need a static API key, a provisioned endpoint or changes to website infrastructure. Pick a profile with permission to invoke the selected on-demand model. Check [model access](https://docs.aws.amazon.com/bedrock/latest/userguide/model-access.html) and [pricing](https://aws.amazon.com/bedrock/pricing/) before calling one. The CLI handles credentials outside the repository. The adapter omits the sampling seed because Converse has no generic seed setting.

```sh
cd lab
export AWS_PROFILE=your-sso-profile
export AWS_REGION=us-west-2
export MODEL=qwen.qwen3-next-80b-a3b
aws sso login --profile "$AWS_PROFILE"
aws bedrock get-foundation-model-availability --model-id "$MODEL"
node replay-bedrock.mjs          # dry run, no inference
node replay-bedrock.mjs --run    # metered, up to 192 short calls
node grade.mjs --bedrock
node choice-audit.mjs --bedrock
```

The replay reads only the prompts and generation settings from the saved student decisions. It preserves the original trial order in the final output and resumes from a local ignored JSONL progress file. Use a separate working copy for each model. For fresh author or voting sessions set PROVIDER=bedrock before the inference scripts described above. Start with a model supporting direct Converse calls and non-reasoning short answers, such as [Qwen3 Next](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-qwen-qwen3-next-80b-a3b.html).

Run `node compare.mjs` in lab/ for an offline paired analysis of the archived local and Bedrock replies. [Hosted follow-up results](RESULTS.md#hosted-reader-follow-up).
