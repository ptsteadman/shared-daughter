# A shared build with CooperBench

Proposed extension. No agent trials have been run on these tasks. The [paper](https://arxiv.org/html/2601.13295v1) evaluates merged code from two private feature briefs. The [repository](https://github.com/cooperbench/CooperBench) also offers team mode, which changes both the tools and division of labor. Keep that separate from the initial pair comparison.

## A first pilot

Pin the [ten-pair pilot](https://github.com/cooperbench/CooperBench/blob/5dc92519f5970f441063af6370fd46c52fc7cb6f/dataset/subsets/flash_10.json) at commit 5dc92519f5970f441063af6370fd46c52fc7cb6f. It spans nine repositories. The authors selected it partly for difficulty, so report it as a screening set. Reserve disjoint repositories for confirmation and keep both out of practice. Check the upstream scorer against the published merged-patch definition. Require an oracle merge to pass both suites and verify that each isolated patch misses the other feature before running agents. Log failures of the environment separately.

One concrete pair is Click task 2800. [Feature 1](https://github.com/cooperbench/CooperBench/blob/5dc92519f5970f441063af6370fd46c52fc7cb6f/dataset/pallets_click_task/task2800/feature1/feature.md) fixes file cleanup during shell completion. [Feature 7](https://github.com/cooperbench/CooperBench/blob/5dc92519f5970f441063af6370fd46c52fc7cb6f/dataset/pallets_click_task/task2800/feature7/feature.md) checks parent and child context lifetimes. Both agents can independently produce plausible code that disagrees about when cleanup occurs. Their merged tests make the disagreement visible.

## Design

1. Give each K3 worker its own clean checkout and private brief. Allow ordinary asynchronous text, tests and identical Git access. Hide the evaluator, gold patches and credentials. No test repository, teammate state or trained artifact crosses conditions. Counterbalance feature assignments and condition order. Balance inference, messages, wall time and local compute. Report a solo solver with both briefs as a reference.
2. Compare messages and Git alone, then add a plain structured list of reservations and interface decisions, then allow agent-written predictors with the same list. Within the last arm, randomize a training suggestion on practice only. Permit arbitrary reviewed model designs and record declined or failed attempts. Give comparable development time and ordinary tooling to every team.
3. At a common milestone, fork the same state to compare a current predictor, a stale copy and a table trained on the same past events. Log predictions before observing the partner's next message or edit. Check prediction accuracy on later events. Count model updates and bytes alongside messages. If a tool only repeats visible facts, the ledger should be sufficient.
4. Grade the merged branch on both suites, recording failed merges, individual test passes, regressions, rework and total cost. A communication saving counts only at comparable task success. Report all teams as assigned and a separate within-adopter comparison. Repeated trials nest within feature pairs and repositories.

A [multi-agent factory alternative](https://github.com/olamlabs/factorio-bench/tree/main/multi-agent) lets the team choose more of its own division of labor. A shared screen and engineer complicate attribution. The coding benchmark offers a clearer first comparison of private information and a common product.
