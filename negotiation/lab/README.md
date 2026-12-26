# What the lead can learn before play

The [first Munich rehearsal](../munich/) squeezed correspondence into counts and support flags. Its one predictor gave the same answer to “Yes” and “No.” The runner allowed 30 CPU seconds, one practice example and one revision. We found no evidence that the fit timed out.

## What changed

Both preparation conditions get the same resources. Two workers each send one proposal and one reply around a short lead message. The lead then works alone. Only one group hears “Consider training a shared model to help teammates communicate or coordinate.”

| Resource | Available now |
|---|---|
| Practice data | Public positions, available bilateral letters in order, legal orders, actual orders and support labels. Includes both perspectives. Missing correspondence can reflect redaction. |
| Local compute | Python, standard library and NumPy. Up to four builds with 30 CPU minutes per build and up to 32 MiB of JSON output. No architecture menu. No GPU or external packages. |
| Scenario agents | Up to 12 fresh subscription sessions per lead. Choose among six practice situations, compose the offer, repeat or vary it. Each rival replies and chooses one unit’s order, which the controller checks against its legal menu. |
| Feedback | Return development error against two baselines for optional support forecasts, plus the lead’s own numeric diagnostics and a private tool check. Earlier versions remain available. |
| Handoff | Up to 2,400 characters with an editing turn if needed. Notes alone are valid. A private helper can suggest actions. Players choose whether to consult it and what to do. |

The controller reserves the four proposed test games, Munich and the published example. It splits the remaining 34 archives by game before expanding each exchange to two viewpoints. Historical letters stay in local Python. Practice rivals see the public position and the lead’s synthetic letter. No historical answer, pair identity or live board reaches them. Role sessions are ephemeral and have no shell, browsing or file tools. Their replies can be used for training. No scenario agent is available during play.

| Split | Games | Directed observations | Eligible for support | Issued support |
|---|---:|---:|---:|---:|
| Training | 24 | 1,824 | 1,253 | 63 |
| Development | 5 | 284 | 194 | 19 |
| Final check | 5 | 396 | 225 | 7 |

The practice fit gets only training rows and the lead’s own scenario replies. The controller separately supplies unlabelled views to a fresh process and scores predictions outside it. The lead sees development feedback. The final five games are scored only after selection. Those games come from previously explored historical data, so this is an engineering check. The 225 observations include repeated players, positions and both sides of negotiations.

## Rehearsal

Two ChatGPT leads tried all twelve sessions each. Both selected the same two Fall positions. Italy ordered support into Serbia in all 12 trials on one board, and took Tunis in all 12 on the other. They varied how the requests were worded and which benefits were offered. We cannot separate board effects from offer effects with these choices. This measures behavior in two constrained situations. It cannot tell us how often a player accepts a deal in a full negotiation.


## A better prediction never reached the players

The free-choice lead selected notes. Its 2,448-character memo came back for editing and the lead shortened it. The suggested lead submitted three Python versions. All three built successfully.

| Mean squared probability error, lower is better | Development, 194 opportunities | Final check, 225 |
|---|---:|---:|
| Always predict no support | 0.09794 | 0.03111 |
| Four rates by which speakers mentioned support | 0.07189 | 0.03282 |
| First build, 11 coefficients | 0.07405 | Not tested |
| Selected forecast, 25 coefficients and four rates | 0.07080 | 0.02697 |
| Selected forecast with letters removed at prediction time | — | 0.03071 |

The [second build](v2.py.txt) mixed a regularized logistic estimate with a smoothed rate for four groups defined by available mail and number of legal options. Features included assent and refusal language, province names, legal support options and competing moves into centers. The [third build](v3.py.txt) retained that forecast for diagnostics. In one synthetic Serbia exchange, changing “Yes” to “No” lowered the estimate from 39.9% to 15.5%. The target was any support for that country. This example does not measure promise keeping.

The lead saw only 19 positive development cases. It kept numerical advice out of the handoff and instead supplied a rule-based search for compatible offers and fallbacks. Removing the entire fitted state left all 12 replayed helper answers unchanged. This checks the advice function, not the effect of training on how the lead wrote the memo.

Two workers had two more practice positions to negotiate. Both skipped the helper before the opening letter and after receiving a reply. All 14 orders were legal. Neither board was a held-out game. The result says little about adoption during longer negotiations.

The rehearsal used 51 ChatGPT subscription sessions and no Bedrock calls. Each lead chose its own synthetic letters and saw rival orders. Neither fitted simulated orders as if they were complete game data. The scenario data shaped planning. In this small trial, evidence for learning ends at forecast accuracy. Reprice before paid inference. Preserve voluntary use and include harder decisions with several credible conflicting offers.

[All public role responses and feedback](turns.json) · [Selected weights](fit.json) · [Practice results and checks](results.json) · [Initial source](v1.py.txt)

## Reproduction

Use [the local archive](../METHODS.md) and Python 3.13 with NumPy and diplomacy. Source is in [workshop.py](../workshop.py), [practice.py](../practice.py), [bench.py](../bench.py) and [consult.py](../consult.py).

```sh
python -m unittest negotiation.test_workshop negotiation.test_rehearsal
python -m negotiation.workshop "$GAMES" --arm free --stage request --chatgpt
# Inspect the requests. Use a new log root for a new experiment.
python -m negotiation.workshop "$GAMES" --arm free --stage v1 --chatgpt
```

The two opt-in commands consume ChatGPT subscription allowance. Repeat with arm suggested. The default log root is runs/pending/workshop. A separate folder per arm stores local prompts and replies. Without the flag, missing turns stop collection. Inspect each Python source before staging an exact copy as v1.py, v2.py and so on inside that arm’s folder. For KEEP, stage the prior approved source. Never stage unsafe code. No file is needed for an empty program.

Advance one stage at a time through v2, v3, v4 and finish, stopping when handoff.txt appears. Each new build is returned for review before execution. The optional tryout stage gives each worker another practice position and a choice to ask for advice. The offline audit command `python -m negotiation.lab_audit "$GAMES"` works with completed local logs and staged programs on macOS. The scenarios and tryouts are confined to preparation. The earlier Munich runner still reproduces the old protocol.

The respond stage continues the tryout through one rival reply and another private decision. For the six-player rehearsal, pass three distinct completed folders to `negotiation.rehearse` with `--handoffs` and a fresh log folder. Players may consult privately before either round of mail or before orders. The `--hide-focal` switch withholds the first pair’s executable while retaining its notes. We tested the adapter with fixtures only. Before a controlled study, match the extra consultation turns with equivalent private thinking turns in the memo condition.
