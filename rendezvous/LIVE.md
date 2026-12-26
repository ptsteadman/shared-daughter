# Dispatch with optional tools

[Proposal](../PROPOSAL.md) · [Runner and exact prompts](live.py) · [Preparation exchange](prepare.py) · [Recorded requests and answers](live-pilot/ledger.jsonl) · [Actions](live-pilot/results.json)

## What happened

One pair of teams played two synthetic boards with and without radio. This cost an estimated $0.298 across 41 Kimi K3 requests. One preparation reply reached its token limit. All 24 scored actions parsed.

| Team | Private tool requests / actions | Radio points | Silent points |
|---|---:|---:|---:|
| Neutral | 0 / 12 | 39, 91 | 0, 0 |
| Training suggested | 3 / 12 | 23, 91 | 0, 0 |
| Best possible with both private views | — | 99, 91 | 99, 91 |

The [neutral lead](live-pilot/neutral-final.py) proposed subtracting travel, work and six times the road rating from 130. The [other lead](live-pilot/suggested-final.py) fitted two quadratic ridge regressions on 98,304 site observations each. Each estimates one crew’s readiness from travel, work, road rating, their squares and pairwise products. The ridge penalty is 0.001. Each [fit](live-pilot/suggested-final.json) stores an intercept, nine slopes and a redundant zero for a centered constant column. Both leads wrote their own radio conventions.

The suggested lead wrote “Use the tool exactly.” The workers requested it once to send and twice to choose in silence. Their actions matched those three replies. Neither requested it for a final radio choice.

| Bytes received | Rule applied offline | Both workers actually chose |
|---|---:|---:|
| 17, 19 | Site 16 | Site 17 |
| 8, 19 | Site 7 | Site 8 |

The tool encodes site numbers starting at one, then subtracts one when decoding. The workers’ choices match the smaller byte directly. They may have missed the offset. This replay holds their packets fixed and cannot tell us what they would have done if shown advice. On the same packets, both following the decoder would have earned 0 and 43 points. The actual 91 on board two was the maximum. Neither team matched in silence. Two boards cannot rank strategies.

## What is optional

The lead can return NONE, up to 1,600 characters of material, or add Python. Workers retain their own proposal, the lead’s short memo and their own reply. The lead can run a build on practice data, see a sample output for each role on one extra practice board, then revise or discard the tool. Each draft and revision has 5,000 output tokens and each build has 30 CPU minutes. A worker can adapt the plan, but cannot edit shared files or update a teammate’s tool during play.

Each action uses a separate K3 request with the worker’s private context. A worker can answer directly or send TOOL and a question. A fresh local process gets the frozen state, public board, worker’s own readiness, question and any revealed packets. It gets no test labels or peer history. A private reply of up to 800 characters buys one more decision turn. Log that extra inference. Each turn allows 320 tokens. The worker’s integer alone counts. No teammate sees private requests, results or earlier choices before the simultaneous reveal.

One byte each means 256 possible values including zero for silence. No other new information crosses between workers. Silent trials omit the send phase. No role keeps test history across trials. An invalid send delivers zero and invalidates the round. Any invalid action earns zero.

## What stays hidden

The archived feasibility pair got a rough hint about readiness (“130 minus travel, work and delays”). New blocks omit it. Agents get the scoring rule, field definitions and practice access. They can infer relationships from examples. Bedrock receives text only, with no browser, repository access or simulator API.

The controller generates separate random seeds for practice, feedback, city effects and test boards. Both teams share the same draws. Seeds stay in the ignored block folder while the study runs. Preserve them for offline reproduction. Do not copy them into team handoffs or publish them during collection.

Before any paid stage a [check](../nextstudy/source_check.py) tries to open seven protected files and the block’s seed file from a disposable worker. Every read must fail with a permission error. The [sandbox](../nextstudy/isolation.py) allows the Python runtime, NumPy, required system files and the worker’s scratch directory. It denies other file reads, network access and child processes. The simulator runs outside that directory. Review generated code before staging it.

## Offline verification

Use Python 3.11+ with NumPy. Review the archived sources before replaying them on macOS with the system sandbox. The replay regenerates the prompts, fits and choices from recorded answers. It checks the scores, costs and the two offline comparisons above.

```sh
python -m unittest rendezvous.test_live rendezvous.test_game nextstudy.test_study
python -m rendezvous.live draft
python -m nextstudy.source_check
python -m rendezvous.live_check
```

## Collection after approval

Use Bedrock in Oregon with boto3. Check prices and update the prior total before starting each block. Blocks 1–8 each have a $0.75 estimated cap including preparation and any follow-up turns. Stop and report incomplete blocks if the cap binds. Never replace a poor result. Block 0 is excluded.

```sh
b=1
python -m rendezvous.live draft --block "$b" --boards 2 --prior-usd "$VERIFIED_PRIOR_USD" --run
# Review both drafts.
python -m rendezvous.live revise --block "$b" --boards 2 --prior-usd "$VERIFIED_PRIOR_USD" --run
# Review both final handoffs.
python -m rendezvous.live play --block "$b" --boards 2 --prior-usd "$VERIFIED_PRIOR_USD" --run
# Only after all eight blocks finish
python -m rendezvous.live_analysis
```

In runs/pending/live/BLOCK, inspect each fenced source in ledger.jsonl before copying it exactly to neutral-draft.py or suggested-draft.py, then neutral-final.py or suggested-final.py. Reject unsafe code with a matching .reject file instead of .py. No file is needed for plain notes. Review for external access, persistence, hidden channels and resource abuse. Use a disposable environment and reconcile any unresolved spend reservation before resuming.

Record separately the lead’s plan, delivered artifact, successful fit, private calls, advice matches and points. Report the paired estimates for all eight cities. With so few independent teams the estimates are exploratory. The preparation suggestion can change the whole plan. Comparing callers with noncallers would confound voluntary use with the difficulty of the decision.
