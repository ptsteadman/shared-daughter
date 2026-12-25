# Two offers per player

[Compare the archived offers](https://ptsteadman.github.io/shared-daughter/#jobs/1) or inspect the [records](../runs/coordination/). These are synthetic games inspired by [negotiation](https://arxiv.org/abs/1706.05125) and [multi-agent path finding](https://arxiv.org/abs/1906.08291). They have a common cost objective. They do not use the original benchmarks or their leaderboards.

## Read one case

In game 1, the two job bidders see different costs for 20 complementary splits. In the unaided DeepSeek run, the worker submitted 5 and 19. The lead saw those two IDs and offered 12 and 10. No agreement. Repeating the worker's two offers would have guaranteed agreement. For robots, the players offer two of ten paths and a program rejects same-cell and edge-swap collisions. For both tasks it picks the cheapest legal pair offered. Optimal means that cost equals the minimum over **every** legal pair.

## What changed

Read the [protocol](PROTOCOL.md) for timing and pairing. The raw [pilot](../runs/coordination/pilot.jsonl) includes four recipe calls followed by 320 bids. 308 hit the 96-token limit. No fully valid pairs. The second run used a strict CSV system message, temperature 0.1 and a 256-token limit. All 480 new bids parsed. Reusing the worker's bid saves a call and keeps the intervention paired. The lead gets extra information and a role prompt in a later request. This does not isolate the effect of hierarchy.

[Training](learner.py) uses private practice views from game seeds starting at 10000. The target is membership in a globally cheapest feasible pair. Sessions pick the family, feature set, number of training games and steps. We implement and train the model. Both models chose all features and 32 frozen nonlinear random features with a weighted logistic readout. The full features include own public estimates absent from the bidder display. One DeepSeek numeric setting had an extra quote which the parser repairs. Recommendations are frozen for 20 new games starting at 70000. Compare with [open-ended strategy writing](../design/).

## Replay from repository root

Run `python3 -m coordination.audit` with standard Python 3.11+ to reconstruct the prompts and verify paired bids, scores and costs. Install NumPy for `python3 -m coordination.experiment` to check the trained rankings and regenerate scores or `python3 -m coordination.stress` to test mechanical controls on 1,000 additional worlds per task. The [audit](../runs/coordination/audit.txt) reports all paired wins and losses. [Stress tests](../runs/coordination/stress.txt) reuse neither the 20 games nor hosted bidders.

For metered reproduction in a separate checkout, move calls.jsonl out of runs/coordination, retain the pilot and trained fits, configure AWS_REGION and AWS_PROFILE, install boto3 and add --run to the experiment command. Cached calls are validated. The guard checks estimated spend before each batch of 12, including the pilot. It cannot enforce an AWS account limit. Prices are Oregon input/output USD per million tokens from the [AWS price list](https://aws.amazon.com/bedrock/pricing/). Observe local cost logs and provider billing separately.
