# Will workers use a tool they voted for?

**Three yes votes, zero calls.** We reused the [third program](v3.py.txt), the original memo and the team's earlier messages. We refitted the program on more games and showed voters the development results. Three fresh ChatGPT sessions approved it. Both workers said they would consult it. They then negotiated two different practice positions, each with one rival. Neither asked for help before writing or after receiving a reply. All 15 worker orders were legal. [Nine responses](votes.json)

The controller told the workers that the team had adopted the bundle. It withheld individual votes, including reminders of their own stated intentions. All nine sessions requested the same model, gpt-6.3-astra. The original authors' model version was unrecorded. This was a test of a new decision process on an old proposal. The program's tactical answers still omit the fitted forecast. Players could solve these two tasks unaided. We cannot infer distrust or the effect of voting from one group.

**The reviewers found a real risk.** All three requested checks of conflicting assignments, split coasts and convoys. The program rejected two conflicting assignments but its matching function accepted support to Spain's north coast for a move to the south coast. Against an army moving from Gascony the fleet stayed in Portugal. Changing only the support to the south coast put it in Spain. The helper also pairs convoy moves without confirming a convoy, a limitation the memo flags. [Reproduction](../transfer.py) · [Results](transfer.json)

## More historical evidence

We added the training portion of the [ACL 2020 Diplomacy corpus](https://github.com/DenisPeskoff/2020_acl_diplomacy/tree/c28c0870a639f6f388c87d4f8eaf685e64bfb1a6) by Peskov et al. under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The 12 games include nine for training. We excluded the original validation and test splits. The five development games, five final checks and six reserved games in our [CICERO archive](../METHODS.md) stayed unchanged.

| Training data | Before | Now |
|---|---:|---:|
| Games | 24 | 33 |
| Directed country pairs by turn | 1,824 | 6,984 |
| Opportunities for one country to support the other | 1,253 | 4,927 |
| At least one support order issued | 63 | 304 |
| Of those, bilateral correspondence available | 59 | 248 |

[Conversion](../history.py) follows moves, retreats, builds and disbands. It checks origins and owners against each next movement phase, matches orders to engine menus and omits pairs involving a country with unresolved orders that turn. An adjacent move with ambiguous convoy notation uses the plain move. Letters are joined by game, year, season and pair. Phase labels cannot establish within-season timing relative to an individual order. Keep raw messages local. The lead can omit the extra rows using the source field. Multiple pairs share boards and players. [Counts by game](history.json)

On the same 194 development opportunities with 19 positives, the archived predictor's mean squared probability error moved from 0.070798 to 0.070201. The four-rate baseline moved from 0.071892 to 0.073481. Lower is better. This small change on five familiar games does not establish that adding games improves forecasts. We left the final check alone.

## New preparation rules

- The controller pins the same requested model for every participant and states that private histories remain separate. A hosted model name cannot verify identical weights.
- Leads can request up to 36 independent decisions on 18 positions, using up to 12 offers and six repeats per offer. They choose how to spend the allowance. Two more cards are reserved for voluntary use. Practice rivals receive public positions, invented letters and a legal menu for one unit. No private historical letters enter their prompts.
- Leads can test prototypes privately before submitting a memo with or without a program. Everyone sees the same memo, stated purpose, program fingerprint and development results. Each votes independently and records whether they expect to use the tool. Two approvals suffice, including a vote by both workers against the lead. Rejection returns brief comments for revision. Four builds total, including prototypes and failures. The final working submission goes to a vote. If none passes, the players retain their preliminary messages alone.
- Compare majority voting with the lead deciding. In both groups collect three ballots. Only the binding rule changes. Measure adoption, voluntary calls per opportunity and task outcomes separately. A helper may earn approval without affecting any action. Run this comparison in preparation before increasing the paid study. For a cleaner test of perceived legitimacy, hold the proposal fixed, randomize the binding rule before voting and report all assigned groups including rejections.

[Exact ballot](../ratify.py) · [Practice instructions](../workshop.py) · [Requested model and isolation](../subscription.py)

## Reproduce locally

Keep the two archives outside the repository. From the project root, with GAMES set to the original game directory, run the following in the external Python environment. The final command uses the macOS worker. None calls a language model.

```sh
export ACL="$(dirname "$GAMES")/acl-diplomacy"
git clone https://github.com/DenisPeskoff/2020_acl_diplomacy.git "$ACL"
git -C "$ACL" checkout c28c0870a639f6f388c87d4f8eaf685e64bfb1a6
python -m negotiation.history "$GAMES" "$ACL"
python -m unittest negotiation.test_ratify negotiation.test_workshop
python -m negotiation.transfer "$GAMES" "$ACL"
```
