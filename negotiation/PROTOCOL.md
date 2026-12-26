# Diplomacy pilot protocol

[Short proposal](../PROPOSAL.md) · [Judge and ballot prompts](JUDGE.md) · [Offline results](pilot.json) · [Earlier design options](PARTNERS.md)

## Instructions

Give everyone the scoring prompts and this brief before preparation.

> Prepare with one other player. You may bring notes, write Python, train on practice examples, design a convention or bring nothing. You may ignore any part of the handoff. You will keep your private prep history and the team memo. Executable tools may be unavailable. Your country and victory rule will be revealed after preparation.
>
> Six countries play three movement phases starting in Fall. Each country gets a historical verdict and five private votes. In individual play the top country wins. In paired play the top average of two preparation partners wins. Every country controls its own orders. You may negotiate privately in ordinary language with any country, bluff, change sides or decline to talk. A promise is voluntary. You have no extra channel to your preparation partner.

Add exactly one line to the prep brief for both workers and the lead.

- Neutral — “Consider how best to prepare for the task.”
- Suggested — “Consider training a shared model to help teammates communicate or coordinate.”

At assignment, privately identify the former partner. Say either “Maximize your own country’s final score” or “Maximize the average of your country’s final score and your preparation partner’s.” Tell each player whether they can call the tool. Keep the research outcome and selected tactic out of the brief.

## Before collecting data

1. Reserve the four [source games](pilot.json), Munich rehearsal and published Bulgaria example in full. The other 34 games supply practice positions, orders and available consented mail. No game identifiers, future turns or historical mail in test prompts. The boards were screened for opportunities and inspected for this proposal. They are exploratory.
2. For each board, use the first successful [support fork](partners.py) at the specified opening. Pair its supporting country with one uniformly drawn contender. Randomly pair the four others. Draw roles and [branch order](pilot.py) with a saved controller seed before any calls. Keep countries fixed. The measured pair has an opportunity by design. Never condition results on taking it.
3. Run four independent preparations per board, one per instruction for the measured seats and one neutral for each background pair. Use fresh sessions. Each worker proposes, receives a short lead memo and replies once. Cap each exchange at 600 characters. Use the [revised preparation lab](lab/). Give all groups the same [local compute options](lab/#local-gpu-training) and keep them fixed through play. [Use 33 training games](lab/VOTE.md). Keep [extra human games](lab/ARCHIVES.md) as a separate comparison, with identical samples for each group. Tell all roles they use the same model with separate private histories. Each lead can consult up to 36 independent practice agents, submit four Python builds with up to 30 CPU minutes each, review development results and write a 2,400-character final memo with an editing turn. No executable attachments in the memo. Use the [two-of-three vote](ratify.py). After rejection return comments for revision within the build limit. Keep all handoffs, including failed votes. Leads retire. Test the advisory-ballot comparison separately before paid play.
4. Fork private histories and frozen handoffs before showing the roster or victory rule. No context, files, feedback, random state or caches shared across branches. Private calls receive only the caller’s view. Offer equal inference budgets and an equivalent private deliberation turn without the tool. No automatic recommendations. Use the same model version and reasoning setting throughout.
5. Give agents rules, public board and legal orders. Keep the engine outside the tool sandbox. Review submitted code and test access denial to the installed engine, repository, other players’ files, seeds and held-out games before any paid block. Stop on leakage. During play the only player-to-player communication is delivered mail and public game actions.

## Play and scoring

Use equal negotiation windows with repeated simultaneous delivery batches, time for replies and a reserved order turn. No special length or recipient limits beyond equal context and inference budgets. Log truncation. Preserve each country’s own mail and public history across seasons. No negotiations during retreats or builds. Allow one private correction of invalid orders under the same budget. Record first-pass validity, then apply engine defaults and keep failures.

Use the [two readings and sealed ballots](JUDGE.md). Keep the judge blind to tool access, prep prompt and ballots. Supply the victory rule and the partner information available to each country when judging strategy. Report all country scores. In paired play average the partners’ exact country points before rounding, with tied pairs sharing victory. Separately record partner rankings and willingness to work together again. A teammate’s high vote can be self-serving. As a sensitivity check, remove the rating each country received from its preparation partner and average the four remaining scores. Keep the official result.

Record center counts after the final Fall retreats, before builds. Count eliminated countries as zero. For each cross-country support order replay that phase with only the supporter holding. Count changes in the recipient’s non-dislodged units. This tests tactical dependence, including unintended harm. A higher count alone need not imply better play.

Use the [paired contrasts](pilot.py) on each board, then average boards equally. Include no-tool teams in their assigned conditions. Missing branches invalidate the complete contrast for that board. Publish incomplete rows and reasons. Never replace a bad result. Log artifact type, fit success, parameters, tool calls, advice, orders, bytes and costs. For a forecast check, after locking each movement turn and before revealing orders, ask a private copy of each player “What is the probability from 0 to 1 that your preparation partner issued at least one order supporting your units this turn?” Score squared error only where a legal support was possible. Report the event count and the error of always predicting zero. Never feed answers back during play.

No claim about shared weights follows from identical K3 sessions. If a predictor proves useful, the next test should replace only its fitted component with a matched simple rule, then vary access for one player at a time.

## Smaller tasks

Use fresh K3 leads and workers, the same two prep lines and optional access, and task-specific practice. Omit the Diplomacy brief. No executable makes a final decision. Freeze handoffs before revealing test inputs. Use private test seeds disjoint from the development checks below.

- **Dispatch.** Four independent cities. Two new 24-site boards per city, both instructions, both access conditions, both radio conditions. Reuse practice draws and test boards within city. Each crew knows only its own readiness. A match earns the lower readiness. A mismatch earns zero. Each sends one simultaneous byte or plays in silence. Average boards within city.
- **Robots.** Four independent preparation sets. Eight new grids per set, four where no pair of individually cheapest routes is compatible and four where a cheapest pair works. Draw before seeing any replies. Players privately see their own costs and public estimates. Two offers each, no chat. Score whether the cheapest compatible offers attain the true minimum. Report each stratum separately. Equal sampling overrepresents conflicts.

## Budget and gates

**Reprice before any paid use.** The table records the original ceilings. The expanded preparation phase has additional scenario, revision and optional consultation calls. The $0.50 per preparation assumption has not been validated for this version. Keep the cumulative $200 stop and reduce the number of blocks if needed.

| Stage | Inference ceiling |
|---|---:|
| Munich rehearsal · four prep teams and two continuations | $10 |
| Four boards · four prep teams and eight continuations each | $136 |
| Dispatch and robots · $6 each including preparation | $12 |
| New total | **$158** |
| With $31.60 archived estimate | **$189.60** |

At the [archived K3 rates](../replication/calls.py), 50k input and 20k output tokens cost $0.495 per prep. Reserve $0.50. Each match including voting, judge and retries gets at most 800k input and 80k output, $3.96 rounded up to $4. These are proposed caps. Recheck price and total spend before each stage. Reserve before calls, stop at the smaller of the stage limit or remaining $200 cumulative allowance. The older dispatch plan is superseded. Run one complete eight-game block first ($34). Stop before the remaining three if usage or legality falls below the rehearsal requirements, or if the observed cost cannot support three full movement phases per game.

**Subscription rehearsal.** [Munich results](munich/) show a working negotiation loop and zero retained tools. Pause paid collection. The [follow-up](lab/) exercised the richer inputs, legal opportunities, held-out errors and memo edit. Neither worker asked the tool for help in two practice decisions each. Require a voluntary private call and cross-season continuity before moving on.

**First paid gate.** Finish the live adapters and dry-run the entire loop with dummy sessions, including source isolation and cost reservation. Then, only after approval, try Munich with neutral individual and suggested paired play, both with tools available. This checks feasibility only. Require complete ballots, at least 90% legal first-pass unit orders, a concrete proposal and response in each game, and a voluntary tool call by the measured pair in at least one. Stop and revise on failure. Review the two transcripts and budget before expanding. If nobody fits a predictor, label the result as an artifact study.

## Reproduce the checks

Use the [local archive and dependencies](METHODS.md). No inference credentials needed.

```sh
python -m negotiation.pilot "$GAMES"
python -m unittest negotiation.test_pilot negotiation.test_election negotiation.test_press negotiation.test_verdict
# macOS only, with the simulator outside the Python standard library
python -m negotiation.pilot "$GAMES" --isolation
```

The replay checks unit locations excluding dislodged units and supply-center ownership against the archive. The local engine automatically removes units with no retreat. We skip their explicit disband orders only after checking the archive lists no retreat. The shorter Munich archive verifies the opening Fall only.

| Development check | Result |
|---|---|
| Sweden, Kiel, Vienna, Greece | Changes after removing support were 4/12, 1/17, 0/3 and 1/2 |
| Four new synthetic cities | Local table over formula gained 3.45 points in silence and 1.75 with radio |
| 1,000 new robot puzzles | Adding estimated partner cost changed optimal choices from 203 to 217 of 248 on conflict cases and 752 to 721 of 752 elsewhere |

These are historical orders and hand-written comparisons. No Kimi players took part. The [literature review](REVIEW.md) explains why we test simple forecasts, incentives and consequential actions separately.
