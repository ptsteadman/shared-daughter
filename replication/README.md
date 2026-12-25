# Kimi K3 replication and repeat

Read [the protocol](PROTOCOL.md) and browse the [programs](https://ptsteadman.github.io/shared-daughter/#training), [navigation](https://ptsteadman.github.io/shared-daughter/#navigation) and [bidder preparation](https://ptsteadman.github.io/shared-daughter/#games). All commands below are offline. Use the repository root, Python 3.11+, NumPy and the [pinned bAbI archive](../routes/README.md). The phrase-author replay also needs Node 22+. Keep untrusted program generation separate from execution.

```sh
export BABI_ARCHIVE=/path/to/tasks_1-20_v1-2.tar.gz PYTHONPATH=routes
python -m replication.main prep fixed recipe
python -m replication.designs
python -m replication.other games prep label votes cross
python -m replication.followup navigate native
python -m replication.repair
python -m replication.score
export K3_REPEAT=1
python -m replication.main prep fixed recipe
python -m replication.designs
python -m replication.other games prep label
python -m replication.followup navigate
python -m replication.teams plan deploy
python -m replication.source
python -m replication.compare
python -m replication.score
python -m replication.audit
```

The replay checks cached keys and prompts and regenerates summaries. The second pass reruns the code, navigation, map preparation, attribution and two-offer comparisons with fresh calls on the same cases. Sender cross-play, voting and diagnostic repair were supplemental first-pass studies. Each application of a strategy on the original 96 maps reuses the same 576 direct navigator completions, one per possible pair per map. An additional two waves of preparation for jobs and paths use disjoint new games. The underlying data are in [first](../runs/k3) and [repeat](../runs/repeat). Provider output is archived where returned. It can be incomplete.

## Units and controls

* A submission is one independent K3 session. Each task has six draws per instruction per run. Fit once per program and label condition, then apply privately on both sides. Means include execution errors as zero. Conditional means select on execution. Invalid choices miss the corresponding game. Shuffling scrambles entire target rows within menu sizes. The bootstrap samples program draws separately within each run, treating the same games as fixed. Shared model weights and duplicate strategies limit generalization.
* Maps use 11,978 training views. The last 349 of 613 eligible test maps form the design holdout. The counted outcome is delivery of both facts. Local encoded inputs can repeat across splits. The connection rule was developed after inspecting earlier cases. The other benchmark uses 4,096 training views and 1,000 unseen games. Every program uses the same seeded data, including the no-training control. One first-pass fixed bidder used labels despite instructions.
* One AI reviewer graded the two sets of anonymous map plans before deployment. The shuffle was the same both times, so blinding is imperfect on reuse. Fit the supplied ranker only for compatible plans. Each coordinator memo goes to two new stateless calls. For each paired map, conditions alternate order within each block of eight games.
* For bids, training is a menu choice. Even neutral coordinators see the menu. Identical recipes yield the same artifact. Team trials rotate four slots, balancing absolute order, but advice precedes withholding in three quarters of fitted comparisons. The later source test counterbalances relative order exactly. The 95% intervals resample matched team pairs, keeping their games together. The follow-up uses only pairs with at least one fit, retaining both fitted arms if present. It includes fresh calls even for identical recommendations. All uncertainty measures are exploratory.

## Rebuilding artifacts

The scorer needs only archived outputs. For local refitting, use a disposable checkout. The MLX trainer on Apple silicon is invoked with `python -m replication.fit` once per pass. The original fit for a team pair with identical requirements was reused. The NumPy runner uses only the reviewed Python modules in reviewed/, replicas/ and corrected/. To recompute those fits, move the respective cached outputs/ or repaired/ aside in that copy and use `python -m replication.evaluate` or `python -m replication.evaluate --repair` (first run only). Inspect code before execution. The worker strips credentials from its environment and caps CPU time at 1,800 seconds. It is not a security sandbox. The 6 GB allowance was an instruction, not an enforced address-space limit. One excessive allocation was stopped and is recorded as a failure. One diagnostics-only repair was offered to each failed first-pass program.

Live collectors require boto3, a configured AWS region, access to the specified Bedrock models, a clean output folder and an explicit --run. Never combine fresh calls with old fitted artifacts, plan ratings or reviewed source files. Regenerate blind ratings and review the new code first. The logged-spend check in calls.py is per output folder and estimates token costs before each batch. It is not an account spending limit. Concurrent processes, billing differences and failed requests can make it inaccurate. During the repeat we raised the local estimate cutoff from $14 to $15.50 to finish planned bids and then $21 to cover the matched comparison. No model calls occur when viewing the site.
