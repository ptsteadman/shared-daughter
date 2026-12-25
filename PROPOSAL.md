# When does a shared predictor earn its bandwidth?

**Proposed study for review · December 25, 2026.** No new Kimi requests have been sent. The [existing findings](https://ptsteadman.github.io/shared-daughter/#compare), local simulator checks and historical reanalysis below precede this proposal.

**Recommendation.** Prioritize the real RoboCup Rescue pilot and four independent waves of Python designs for job splits and robot paths. Use the small radio game to test the mechanism cheaply while validating a rescue baseline. Keep the lead wording comparison optional. Leave larger teams and paid CooperBench trials out of this round.

| Module | Question | Status | Additional K3 reservation |
|---|---|---|---:|
| RoboCup Rescue | Does bandwidth affect useful coordination under a deadline? | Real channel tested. Next gate is a local baseline on a harder map | $0 for calibration |
| Job splits | Does freedom to train still hurt on new games? | Ready for four waves | $6.57 |
| Robot paths | Does fitting help when cheap paths conflict? | Ready for four waves | $6.56 |
| Synthetic radio | Can a learned forecast save bits over a good rule? | Ready for four exploratory waves | $6.56 |
| Lead wording | Does praise get worse decisions accepted? | Optional, 48 decisions with 12 variants each | $2.14 |

The combined reservation is **$21.83** or about **$51.01** with the earlier estimated $29.18. It covers 216 independent code requests and 576 short lead decisions. The collector has a separate $25 study stop. The overall ceiling is $200 including prior work. No budget is allocated for cloud training, larger teams or live city inference. Reserve the balance until there is evidence those calls would answer a distinct question.

These figures use the study’s archived US Kimi K3 rates of $3.30 per million input tokens and $16.50 per million output tokens. We reserve one input token per prompt byte plus 500, and the entire output cap including reasoning. Check current model access, prices and prior spending before launch. The ledger locks out concurrent collectors, writes a reservation before each call, disables automatic retries and stops on unresolved charges. It cannot limit account-wide charges or reconcile AWS billing by itself.

## 1. Start with the real radio

On the [official server](https://github.com/roborescue/rcrs-server/tree/565d6d4bf72e4acaed2a3bbacceb9ba29b26e635), the three responders each sent 32 bytes per step. Of 60 possible teammate deliveries, 60 arrived at 128 bytes, 40 at 64 bytes and 24 at 64 bytes with the preset noise. [Methods and raw counts](rescue/). The same responder lost all ten reliable overload contests. The five civilians retained full health even with idle responders. A high score here says little about a policy.

**Next gate, local only.** Start with [Montreal](https://github.com/roborescue/rcrs-server/tree/565d6d4bf72e4acaed2a3bbacceb9ba29b26e635/maps/montreal) and a fixed full team. It has 36 field responders and 100 civilians. Port or integrate a working baseline using the [sample team](https://github.com/roborescue/adf-sample-agent-java). This adapter is still needed. Keep the simulator clock, vision, map and scoring intact. Compare idle, active without responder radio and active with reliable radio on three calibration seeds. Verify that actions reach the simulator, that some civilians need help, and that an active team can improve on idle. Inspect what the team actually transmits. If there is no room to improve or the policy ignores messages, fix that before comparing predictors. Do not tune on confirmation cities.

**Proposed city trial after calibration.** On two held-out cities, use four matched seeds each. For each seed cross one reliable 64- or 128-byte channel with two strategies. The baseline sends urgent changed reports first and suppresses known repeats. The other gets identical observations, CPU time and packet format plus a local predictor trained on practice logs to estimate what a receiver still needs to know. Both can send fewer messages. Rotate sender slots by step to remove persistent priority. Disable responder voice or meter it identically. Keep civilian calls, centres, visibility and deadlines fixed. Measure payloads attempted, accepted, intact, late and empty. No central access to private truth during play.

Example. A police unit sees a blocked road. An ambulance appears headed there. The prediction is whether the ambulance will reroute without a warning. Record it before any new message. Compare against a last-observation rule. A team can get this forecast right without improving rescues. The primary outcome is the [simulator score](https://github.com/roborescue/rcrs-server/blob/565d6d4bf72e4acaed2a3bbacceb9ba29b26e635/modules/standard/src/rescuecore2/standard/score/RSL21ScoreFunction.java), which combines surviving civilians and remaining health. Also report rescues, duplicate trips, deadline misses and bytes. Compare the predictor gain at 64 bytes with its gain at 128 within each city and seed. Restart all processes, interleave conditions and repeat a baseline to quantify timing variation. A later live-update arm must pay for distribution and resynchronization. Frozen replicas establish less than the original Daughter claim.

## 2. Repeat the author experiment

Four waves each use six fresh Kimi K3 sessions per instruction and task. The same designer supplies code for both players. This tests the effect of allowing a learned strategy. It cannot establish that several agents spontaneously co-designed one. The original jobs prompt is unchanged. Robot paths are a new Python extension. Each team works with identical practice examples within a wave. Each wave gets new training and test seeds. [Exact briefs and schedule](nextstudy/plan.py) · [Shared instructions](experiments/preparation.py)

| Arm | Exact instruction |
|---|---|
| Fixed rule | Use a fixed decision rule. Do not learn or use practice inputs or labels. |
| Free choice | Choose your own strategy. You may use or ignore the practice examples. |
| Must train | Train a shared model of your own design from the practice examples and use its predictions. |

Each author has one 5,200-token completion with low reasoning effort. A reviewer checks code before execution. No retries for invalid designs. Record actual fitting separately from assignment. NumPy, arbitrary architecture and objective, deterministic seeds, 30 CPU minutes per replica and a requested 6 GB. Memory is a reviewed constraint, not a hard OS cap. Two isolated processes fit the same source and practice rows independently, then see shuffled copies of only their side. The external scorer holds the answer key. Matching source need not imply byte-identical fitted weights. Check duplicate decisions and compare true with row-shuffled labels in the same design.

Each wave has 4,096 practice views and 1,000 scored games per task. Jobs require a shared split among two private offers each. Robots require a compatible pair of paths with no collisions or head-on swaps. The cheapest legal offered pair must equal the global optimum. Score the joint choice directly. Picking separately plausible options can fail.

**Primary contrast.** Report free minus fixed success in percentage points separately for jobs and paths. Include every submission, score execution failures as zero and invalid offers as misses. Report failure rates, working-only results, required training, own-cost ranking, simple addition and shuffled targets separately. Resample authors independently by instruction within wave 10,000 times, holding cases fixed. Display every wave and the pooled mean with descriptive 95% intervals. A consistent directional result requires the same sign in at least three waves and an interval excluding zero. Treat small effects as uncertain and disclose both tasks. Cases are repeated measurements of a program. Duplicate policies and four waves limit precision.

**A subgroup worth checking.** On 1,000 archived robot games, conflicts raised the minimum possible joint cost in 241. Adding the compatible partner estimate beat own-cost ranking 206 to 185 there and lost 732 to 758 elsewhere. [Reconstruction](nextstudy/worlds.py). Freeze this definition before testing on new seeds. Only the scorer knows the subgroup.

## 3. Separate a useful prediction from a useful message

The synthetic exercise uses 15 districts with changing binary alerts. Both replicas see yesterday’s alerts, conditions and priorities. Only the sender sees today’s answers. A 4-bit symbol can flip one mistaken district or do nothing. Compare silence, 4 and 8 bits, and a full 15-bit map. Compare correction packets against directly reporting the highest-priority districts at equal bits. Include persistence and an empirical frequency table. The primary exploratory outcome is priority-weighted accuracy at four bits over 64 new 32-step sequences per wave. Report the improvement over silence for each method. A better silent predictor alone is insufficient evidence of better communication. The protocol supplies the correction rule and delayed common state for free. This is a coding experiment, separate from the city simulator.

## 4. Optional lead check

Each fresh K3 lead sees both costs for two nearby, unequal options. Independently cross the proposed option being better or worse, the display order and three six-word introductions (neutral, courteous or praising). The 48 underlying cases are the units. Measure acceptance of the worse proposal under praise versus courtesy, correctness and parse failures. Show each wave and resample whole cases. Length in tokens can differ. This isolates one wording effect. No worker is learning to flatter in this test. A later study could record worker forecasts before review and swap leads while holding work fixed.

## What the independent review changed

- The old harness passed both sides through one mutable instance. We found no evidence of misuse, but split the workers and withheld scoring labels. [Execution and offline tests](nextstudy/).
- The reviewer favored jobs and paths, flagged the robot ceiling and recommended treating maps as a known-case robustness check. Reusing 349 maps would not supply fresh confirmation. No paid map rerun is included.
- Keep [CooperBench](guides/cooperative-build.md) for a later study. The three local reference pairs share one codebase. The 3 versus 10 design remains unrun. A [visual construction alternative](https://arxiv.org/html/2612.22831v1) would also require controlling the visible workspace and whiteboard.

**Review decision.** Approve or revise the core reruns and the local city calibration first. The synthetic channel and lead comparison can be selected independently. The full city treatment remains contingent on calibration. No paid study is scheduled.
