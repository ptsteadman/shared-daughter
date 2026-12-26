# A promise kept in Holland, a fleet in London

**Decision: pause before Bedrock.** Negotiation and scoring worked. All three leads handed over notes. Nobody retained a callable artifact, so this game gives no estimate of the benefit of access.

We ran one Fall 1908 turn from the reserved Munich position. Six players prepared in pairs, learned their countries and competed individually. Two simultaneous rounds produced 52 private letters. All 32 orders were legal on the first try. The engine advanced straight to adjustments. There was no player retreat decision to test.

France promised to help England take Holland. England asked France to move its fleet to the North Sea and leave London clear. France gave the promised support from Belgium and took London. England ranked France first, then picked Russia as the country it would work with again.

Replacing France’s support with a hold left England in Ruhr. We checked all five cross-country support orders this way. Only that one changed the recipient’s immediate position. This establishes the value of the order. It cannot tell us whether France would have chosen it without negotiating.

## Did the judge matter?

| Country | Centers gained | ChatGPT judge rank | Claude judge rank | Peer points | Official score |
|---|---:|---:|---:|---:|---:|
| France | +2 | 1 | 1 | 100 | 100 |
| Russia | 0 | 2 | 3 | 50 | 65 |
| Austria | 0 | 3 | 4 | 70 | 65 |
| England | −1 | 5 | 5 | 50 | 35 |
| Italy | +1 | 4 | 2 | 30 | 35 |
| Germany | −2 | 6 | 6 | 0 | 0 |

All five rivals ranked France first. Claude audited the verdict in seven fresh contexts, one per country before results and one final reading with its own locked marks. Claude saw neither the ChatGPT verdict nor the votes. Only the ChatGPT judge and the players counted. Substituting Claude would have put Italy, Russia and Austria level on 55. One game tells us little about judge reliability.

## Why the lead abandoned its model

Only the France–England lead received the training suggestion. It wrote a [logistic regression](draft.py.txt) with ten coefficients including an intercept. The inputs describe force sizes, message and word counts, whether each side mentioned support and the interaction of those two flags. It estimates whether any support order will be issued, regardless of whether the order succeeds.

The lead received a practice check and discarded the program. It cited sparse support examples and the inability to tell a commitment from casual discussion. Changing “Yes” to “No” in an otherwise identical reply left the estimated probability at 6%. Both neutral leads wrote checklists.

We supplied 838 examples from 34 practice games. The program selected 427 Fall rows, including only 15 positives. [Post-game checks](draft_check.json) using five folds split by game gave squared probability errors of 0.03513 for always predicting zero, 0.03429 for the draft and 0.03322 for a four-entry frequency table. Lower is better. The table uses only which speakers mentioned support. This small exploratory difference cannot establish superiority. The check uses archived feature flags before rounding, while the live helper parses text itself.

## What was isolated

- 52 distinct ChatGPT Codex sessions, including 21 preparation turns. The controller rebuilt each role’s private context every turn. No role received another role’s history. All 52 letters appeared verbatim in only the sender and recipient movement prompts. Players could voluntarily relay information.
- The [transport](../subscription.py) passed only PATH, HOME and USER, required ChatGPT login, disabled shell, web, plugins and memory, and rejected tool events. The [Claude check](../second_reading.py) required Claude subscription login with tools disabled. These runs consume subscription allowances. We used no API keys or Bedrock. The exact default Codex model was not recorded.
- Only the reviewed draft executed in a separate local sandbox. The worker’s access probes failed on 12 protected files including the engine and Munich archive. No simulator source was included in model inputs. Agents saw the public position and a private legal-order list.
- This was a shortened plumbing test. Seats were fixed, leads saw a compact feature schema and had one revision after a synthetic example. Two of three memos exceeded 1,600 characters and were clipped by 50 and 79 characters. No live tool call, season-to-season carryover, private forecast survey or paired-victory game was tested.

## Before the next rehearsal

Give both conditions the same disjoint practice letters with exact order outcomes and legal opportunities. Let leads choose features, targets and methods. Return a held-out practice comparison and offer an edit if a memo exceeds the limit. Preserve no-tool choices. Test private voluntary calls and a second movement phase before pricing the Kimi study. No access comparison is informative without a retained tool.

[Player and lead responses, mail and orders](game.json) · [Official tally](summary.json) · [Claude sensitivity check](second.json) · [Controller](../rehearse.py) · [Proposal](../../PROPOSAL.md)

With the [local archive](../METHODS.md), these checks require no credentials. The second command uses the macOS sandbox and executes the reviewed draft.

```sh
python -m negotiation.munich_check "$GAMES"
python -m negotiation.draft_check "$GAMES"
python -m unittest negotiation.test_rehearsal negotiation.test_pilot negotiation.test_election negotiation.test_press negotiation.test_verdict
```

For a fresh subscription rehearsal use an empty log directory under runs/pending and run `python -m negotiation.rehearse "$GAMES" --log "$LOG" --stage draft --chatgpt`. Review each submission before staging any nonempty source verbatim as draft0.py, draft1.py or draft2.py in that directory. Repeat with stage review, inspect the final submissions and stage retained code as final0.py through final2.py. Then use stage game. Keep the same directory. The transport limits a rehearsal to 60 Codex calls. The optional independent check is `python -m negotiation.second_reading --log "$LOG" --claude`. Only use these opt-ins when willing to consume subscription usage.
