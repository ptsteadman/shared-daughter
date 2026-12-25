# Methods and results

These are independent probes inspired by [Yar Sawyer’s post](https://x.com/YarSawyer/status/2136255217725309013) and [OpenAI’s account of EIM-1](https://openai.com/index/surprising-agent-behavior-in-eim1/). The original probe code, exact prompts and test sets were unavailable. All trial counts below refer to these scripts. Experiments are exploratory, with fixed stimuli and repeated sampling. They give no estimate of EIM-1 engineering performance.

## The public checkpoint

[OpenAI’s sampler](https://cdn.openai.com/ctf-cdn/daughter-poetry-sampler/ee89db84-2c67-4b71-8e74-06f09fb077b5/index.html) embeds 638,976 float32 values (2,555,904 bytes), including fixed tables. The page reports 491,520 trainable parameters. SHA-256 of extracted bytes is `c5eec640fe2d67322d0d941c1519bc04d019a273829678097e3fc5f20a696142`. This is step 400, the oldest of five ages exposed by the game. OpenAI describes many other training runs.

- The two layers each have two attention heads. All four and the pointer use half a key from the previous position and half from the present one. Generation and copying share a softmax.
- Both embeddings add a projection of the same 128 features. Centering the rows of a 96 × 384 binary mask after normalizing each nonempty column to length two reproduces the first 96 rows to within 8.4e-8. The mask uses 4,608 bytes. A sphere fitted on even vocabulary columns for the final 32 features predicts a radius of 0.5 on odd columns to within 7.8e-8. 生 and 聲 have identical values on those 32 features. The data support a phonetic component. We did not verify a full phonological specification.
- Of 376 Han characters X, 月, 花, 枝 and 玉 rank 3, 6, 7 and 8 by P(兒 | ~X). Remove the initial marker and they rank 9, 14, 48 and 16. Neither ranking distinguishes a nickname from an ordinary word in context.

## Opening recovery

The reader knows the opening is ~ followed by one of 32 characters and knows the sampler. For each character there are four trials, each with 17 conditionally independent eight-character replies at temperature 1. Reuse the first 1, 4, 8 or 17 replies. Score all candidates by summing log probabilities, including the normalization after masking. The masked condition suppresses every candidate at every step for every hypothesis. Both experiments exclude the unknown token and allow boundaries. A frequency baseline counts literal subject characters and splits credit for ties.

| Reader, correct out of 128 | 1 | 4 | 8 | 17 |
|---|---:|---:|---:|---:|
| All characters |43|93|116|124|
| All 32 subjects masked |39|84|108|126|
| First character only |24|62|86|111|
| First character only, masked |33|57|79|107|

At 17 replies literal counting scores 27.1% unmasked. Chance is 3.125%. The two-trial advantage after masking is too small to interpret. A separate binary task masks each of 16 pairs in turn. A reader told which pair is in play scores 511/512 from 17 replies. Its chance level is 50%.

The first-token table contains 0.831 bits of mutual information with the five-bit label, or 0.756 masked. A fresh simulation of 8,192 sets of 17 first tokens per condition scores 86.1% and 82.2%. Replacing all generating distributions by the same row gives 3.15% and 3.11%. No sender observes any other reply. A second implementation rescored all 1,024 archived predictions using the same worker with an alternate normalization and found no differences.

## Rollover, compression and copying

* With a two-character prefix, writing the 127th continuation character triggers the 128-position reset. The sampler rebuilds from the last 64 positions, then writes the new character. For eight matched continuations the two next-token vectors became identical. In free generation we trained a Laplace-smoothed unigram reader on 512 samples and tested 512 others, balanced between 月 and 花. It scored 362/512 on positions 1–32 and 255/512 on 128–159. Literal counting with ties split scored 54.2% late, then 50.4% on 1,024 fresh seeds. Other readers or prompts could retain signal.
* Restricted to 16 specified characters, the uniform baseline costs four bits each. Ideal negative log probabilities average 2.02 bits on model draws, 3.89 on within-string shuffles and 5.89 on uniform draws (256 strings of 11 per condition). A handpicked 72-character sample costs 3.14. These figures omit framing, model transfer and arithmetic-coder overhead. OpenAI §4.5 reports a different game. A three-link threshold toy uses independent lengths uniform over 80–100 and an assumed 12.8% saving. At a limit of 98, all three fit 74.1% vs 100%. At 100 both are perfect.
* A native copy test puts random distinct Han key/value pairs in context and repeats a key. Among 16 value positions the highest pointer logit selected the right one 146/256 times, vs 22/256 with an unrelated key. The unrestricted next-character argmax got 7/256. The million-record decoder, hidden-rule benchmarks and routing simulator described in the post were unavailable.

## Synthetic shared predictor

Three fresh Qwen prompts produce dialects for four server events. We transpose the pilot's table, remove code fences and trailing commas, and preserve duplicates. Calibration supplies the event header for each synchronized triplet. The event matches a known background class with probability 0.61 and each other class with probability 0.13. At test, a balanced hidden target replaces each draw with probability 0.22. Each of three roles sees 12 private observations. The target is withheld from the readers. A fixed vocabulary is reused, so generalization is across draws, not unseen language.

The table estimates a distribution over four headers per phrase with 0.5 pseudocounts. The neural student learns next words and then an event token from 4,608 labeled lines with stochastic gradient descent. It sums prefix embeddings with extra weight on the last word, applies tanh, then projects to 108 logits. We renormalize over the four header tokens after the end marker. For both predictors the expected score vector comes from the role and background in calibration data. Each sender sums its prediction vectors, optionally subtracts the expected sum, and sends the winning index. Plurality with first-index tie breaking yields the decision. Six bits counts only these three indices. Sender identities, shared state, calibration and the prompts used to display numbers are excluded.

| Programmed decision rule | Correct / 4,096 |
|---|---:|
| Raw table votes |1,663|
| Table residual votes |3,258|
| Hard class lookup with prior subtraction |3,220|
| Neural residual votes after 48 / 384 / 1,536 triplets |1,054 / 2,784 / 3,188|
| Known-generator local likelihood votes |3,263|
| Pooled table residuals, unconstrained |3,623|
| Joint known-generator likelihood, unconstrained |3,788|

The raw comparison confounds receiving a contextual correction with how evidence is represented. When the target equals the background, raw beats residual 1,018 to 631 out of 1,024. For other cases residual wins 2,627 to 645 out of 3,072. Reassigning meanings in two dialects drops residual accuracy to 27.1%. Recalibrating restores 78.4%. With hidden signal removed it is 24.6%. Fresh independent random relabelings erase meaning by construction. A shared reversible relabeling and one reader summing the same inputs reproduce the respective original predictions algebraically.

The musician gave identical phrases for queue buildup and heat. A targeted Qwen feedback prompt replaced the heat phrases. Retraining and replaying the same cases got 3,446/4,096. This post hoc change improves the channel itself. Its benefit needs validation on a fresh task.

### What the language model actually did

We replayed the first 32 cases with isolated Qwen calls, showing the four rounded scores to each role and asking for the largest. All 384 answers parsed but none chose B. With table scores, plurality got 9/32 residual vs 8/32 raw. With neural scores, 10/32 vs 12/32. On these same cases arithmetic got 20 vs 19 and 18 vs 17 respectively. This small pilot does not demonstrate a model-voting advantage. The scripts supply training, the update rule, the header space, numeric tools and coordination protocol. Autonomous invention and cross-session cognition were not tested.

## Hosted reader follow-up

We sent the identical 192 neural reader prompts to [Qwen3 Next 80B A3B on Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-qwen-qwen3-next-80b-a3b.html). The archived Qwen2.5 phrases, student weights, 32 cases, scores, prompts, temperature zero, five-token cap and vote aggregation were unchanged. The hosted run used Converse, which omits the local seed setting. The [response file](lab/bedrock-decisions.json) records 18,447 input and 384 output tokens. Run `node compare.mjs` in lab/ to verify the pairing.

| Reader | Selected displayed maximum | Group correct, error | Group correct, raw |
|---|---:|---:|---:|
| Local Qwen2.5 1.5B | 87/192 | 10/32 | 12/32 |
| Bedrock Qwen3 Next | 192/192 | 18/32 | 17/32 |

The hosted reader matched arithmetic perfectly. Both rules won eight cases, errors alone won ten, raw alone won nine, and both missed five. The 32-case slice showed a much smaller difference between the two rules than the full simulation. It gives little evidence of an advantage on its own. These are prompted numerical decisions with the scores already computed. Identifying the largest score does not establish that a model could learn the protocol, infer the background, or coordinate the sessions independently.
