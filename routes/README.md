# Which facts should we send?

An adaptation of [bAbI Task 19](https://huggingface.co/datasets/facebook/babi_qa) for separate private scouts and a navigator. This is not a leaderboard submission. bAbI tasks data copyright 2015–present Facebook, Inc., [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The archived prompts adapt the English 10k path-finding data by splitting, shuffling and combining facts. [Weston et al.](https://arxiv.org/abs/1502.05698) describe the original tasks. No private user data are needed.

## Score the saved outputs

Use Python 3.11+ from this directory. Standard library scoring needs the source archive. data.py checks its exact digest. Keep the archived runs intact and work in separate copies for fresh inference.

```sh
curl -fsSL https://s3.amazonaws.com/text-datasets/babi_tasks_1-20_v1-2.tar.gz -o babi.tar.gz
python3 verify.py
python3 audit.py
python3 cross.py
python3 evaluate.py
python3 dictionary.py
python3 cost.py
```

The cost script uses reported input and output tokens and published US West (Oregon) prices in USD per million. It excludes any calls without an archived response, retries, tax and the separate older lab/ experiment. This is an estimate, not billing data. This folder contains 2,580 logged calls. The staged deployment guard checks logged spend before each 24-call block. It does not control an AWS account budget.

## Three tests

1. **Fixed policy.** Two stateless Qwen3 Next calls each select one sentence for a third call. 96 randomly ordered eligible test maps. Both required facts arrived on 28 maps with unaided choices and 45 with a recommendation. Exact routes were 21 and 34 respectively. The 19 wins versus 6 losses are paired. A fixed rule reached 24 correct. Sending the top-ranked facts automatically reached 41. Directly giving five facts to the navigator reached 24. See [audit](audit.txt) and [counts](counts.txt). The ranker is supervised by support IDs on the training split. Of 192 local views, 149 match normalized training features. Deployment uses neither answer labels nor test support IDs. Eligibility requires one necessary fact per scout. No full map plus question duplicate was found. 27 responses reached the token limit. Identical prompts did not guarantee identical replies.
2. **Preparation.** [Protocol](PREP-PROTOCOL.md) fixed before collecting anonymous plans. Read [ratings](ratings.json), [team fits](team-fits.json) and [paired results](outcomes.txt). The next 96 eligible cases were split into twelve blocks of eight. Teams decide policy, the harness implements only compatible choices. The coordinator commits before evaluation. Two independent AI raters agreed on the same 12 commitments. They could infer treatment from wording. 11/12 suggested and 1/12 unsuggested teams adopted, with 8 actual fits. Exact routes were 35 vs 30. The exploratory no-affordance follow-up in minimal.jsonl collected plans only. In the provenance test, the next 72 maps got the same predictions under three authorship descriptions. 21/72 answers were right under the own-team label, 20 under other-team, 24 unlabeled. Six orderings, 12 maps each. Each role receives a fresh, fully logged request. No cross-team message history, model updates or answer feedback. Code enforces prompt reconstruction, arm order and disjoint test cases across these three blocks.
3. **Weight sharing.** [Hosted cross-play](cross.txt) tests 64 four-letter codes per sender, using both model IDs as readers of the same messages. The 95% interval resamples facts, not models. [Checkpoint swap](swap.json) instead varies initialization of two local predictors trained on identical batches. Send one flag per byte, plus literal bytes on sender mistakes. Exact reconstruction is assessed by testing whether a first disagreement can occur under the true prefix. Teacher-forced counts are not free-running byte accuracy. The identical predictor result is true by construction. A [dictionary](dictionary.json) also suffices when synchronized.

## Local training and cloud calls

The saved MLX weights are original small models. With mlx 0.33.0 and NumPy 2.5.5 on Apple Silicon, run check_weights.py to verify the 192 recommendations. train.py fits the three-layer 128-wide attention ranker with AdamW for five epochs. scale.py times a separate causal byte model and swap.py trains two versions. Training and test selection are in data.py. Rerunning training may change timings, scores and saved weights. Run in a separate copy. The timing files record training loops, not inference wall time.

Fresh inference uses boto3, AWS_PROFILE and AWS_REGION with Bedrock Converse. No credentials belong in this tree. Calls are metered. Use a separate copy without archival JSONL files for each new run. run.py base --run then run.py assisted --run use train.py outputs. cross.py --run is independent. prep.py --run and minimal.py --run collect plans. Rerate new anonymous plans before creating a corresponding ratings.json. Never reuse the saved assignments on a different set of plans. fit_teams.py --run refits approved plans in separate processes. exposure.py creates a common recommendation set for the label check. deploy.py --run uses the frozen team manifests. Without --run the scripts use their logs or stop. Changing prompts or inputs invalidates the paired replay.

## Can a scout know the answer?

Run `python3 ambiguity.py` with the same archive. [Map 331](https://ptsteadman.github.io/shared-daughter/#prep/331) has a hidden dependency. Its second scout sees a possible first step and a possible last step. A different hidden map can make either one necessary. Of 16 practice inputs identical after the model's relative room encoding, 7 needed the first and 9 the second. None matched the exact original wording. The actual recommendation was 2. The successful scout sent 1. See [counts and examples](ambiguity.txt). Conflicting labels establish ambiguity for the encoded input. They do not give an exact Bayes limit or a human error rate.
