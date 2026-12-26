# Offline validation

Run with Python 3.13, NumPy 2.5.5 and [diplomacy 1.1.2](https://github.com/diplomacy/diplomacy). Point GAMES at a local copy of the [40 JSON files from Meta](https://github.com/facebookresearch/diplomacy_cicero/tree/main/data/cicero_redacted_games). The release includes only consented conversations. Keep raw data outside the experiment checkout. These commands require no inference.

```sh
python -m negotiation.records "$GAMES" /tmp/dispatch-features.json
python -m negotiation.forecast /tmp/dispatch-features.json
python -m negotiation.positions "$GAMES"
python -m negotiation.check "$GAMES"
python -m rendezvous.transfer
```

## Forecast an order

A case is a movement phase and a consenting counterpart with at least one legal order supporting a CICERO unit. Count either support to move or support to hold. We excluded 66 cases without recorded counterpart orders. A positive means at least one such order was issued, whether useful, promised or effective. Of 1,027 cases across 40 games, 48 were positive. We verified the next non-dislodged units for all 48 by replay. In 13, replacing at least one such order individually with a hold changed CICERO’s immediate non-dislodged units. Other orders stayed fixed. This checks tactical consequences alone.

Predict the binary outcome on five folds of eight whole games, assigning sorted game IDs round-robin. The Brier score is mean squared probability error. Lower is better.

| Information and model | Brier score |
|---|---:|
| Public features, logistic regression | 0.04439 |
| Add message volume, logistic regression | 0.04421 |
| Also flag “support” by speaker, logistic regression | 0.04222 |
| Same 14 inputs, small neural net | 0.04133 |
| Only which side mentioned “support”, four smoothed rates | 0.04052 |

Public inputs are movement number, Fall indicator, both unit counts, number of legal supports, number of possible supporting units and past support counts in each direction. They omit most of the board. Volume is the log of one plus message and word counts for each speaker this phase. The two flags match words beginning with “support”, including negations and requests. The simple table adds one positive and one negative to each training cell. It is a learned baseline.

The network has 14 inputs, eight tanh units, a sigmoid output and 129 parameters. We used one initialization and 400 full-batch updates. The table’s Brier score minus the network’s was −0.00082. The middle 95% of 10,000 paired game resamples ranged from −0.00233 to +0.00059. Resampling keeps out-of-fold predictions fixed and omits refitting uncertainty. Player identities may recur across games. The four-rate comparison was added after inspecting the data. These are exploratory results, with no Kimi players, causal message intervention or shared training in this check.

## Find test positions

Scan public boards before looking at orders or dialogue. Of 324 Fall movement phases, 322 allowed a move into a non-owned center, support by a second power and a competing move by a third. Our stricter search found 95 positions in 37 games with two such contests, six distinct acting units, reciprocal support and one common rival. Each target must be occupied by the corresponding attacker with both supports, and only that attacker loses its target if its support is withdrawn. Other units hold. This is a feasibility filter. A threat can be credible without ever being carried out. No instruction should identify the screened line to a player.

The [example](positions.json) gives the two triples of orders in move, support, contest order. In the proposed live pilot, select one position per held-out game before collecting agent outputs. Exclude the worked example. Sample among eligible role assignments rather than picking the first one that validates. Keep raw historical orders, mails and game identifiers out of test prompts. Our measurements do not establish that independent language agents will find these tactics.

## Transfer test

Each of 24 independent synthetic target cities has 4,096 practice boards and 1,024 new test boards. The hand-written formula uses knowledge of the simulator. The fitted version adds a mean prediction error for each site, road rating and role, 144 values. The transferred version learns those values in a different city with matched practice features and random shocks. Both agents share the same table within a condition. Radio adds eight threshold bits per crew about the same eight candidates. No Kimi decisions or live RoboCup maps enter this comparison.

[City results](cities.json) · [Forecast results](summary.json) · [Proposed design](README.md)
