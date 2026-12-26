# Do crews coordinate better when encouraged to train a shared model?

**Archived plan.** The [current proposal](PROPOSAL.md) replaces this allocation. Eight matched pairs of Kimi K3 teams. Up to $6 total in new inference.

[Independent prep pairs in Diplomacy](negotiation/PARTNERS.md) · [Shared-country control](negotiation/) · [Public judge prompt](negotiation/JUDGE.md) · [Literature and two offline comparisons](negotiation/REVIEW.md). The negotiation pilot has a separate design and no approved budget.

## What the crews decide

Fire and ambulance pick one of 24 sites. Both see the travel and work estimates. Each privately knows its own readiness. Different sites earn zero. A match earns the lower readiness, so 90 and 65 earn 65.

Each worker proposes a plan, hears the lead’s memo and replies once. The lead gets 4,096 practice boards and one revision. A team can bring notes, tables, a Python tool, any combination or nothing. Only the preparation sentence differs.

- **Neutral** — “Consider how best to prepare for the task.”
- **Suggested** — “Consider training a shared model to help teammates communicate or coordinate.”

Both teams get examples and scoring rules. Neither receives the simulator source, the readiness formula or the test seeds. The runner checks file isolation before contacting Kimi.

Each worker independently chooses a byte, sees both bytes, then picks a site. Workers can ignore the plan, invent their own code or privately consult their tool before either decision. Kimi always has the last word.

## Comparison

Per city, give both teams the same two fresh boards. Repeat in silence with fresh contexts. Alternate order. Compare suggested minus neutral points with radio, averaged over cities. Then subtract the same difference in silence to check whether the gain depends on communication.

Show every pair, including failures. Track what teams built and when workers asked for help. Self-selected use cannot establish what a tool caused. A later randomized test could withhold access after preparation.

## Feasibility

On two test boards, the suggested team asked for help on 3 of 12 decisions. The neutral team never did. One pair checks the setup. Eight more would screen for consistency.

[Live decisions and replay](rendezvous/LIVE.md) · [Earlier program benchmark](rendezvous/) · [Literature](guides/shared-predictors.md) · [Charts](https://ptsteadman.github.io/shared-daughter/#radio)
