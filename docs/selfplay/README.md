# Six countries, two rounds of mail

[Download all files](https://ptsteadman.github.io/shared-daughter/selfplay/selfplay-v1.zip) · [Browse the exchanges](https://ptsteadman.github.io/shared-daughter/selfplay/) · [Training cases](train.jsonl) · [Development cases](dev.jsonl) · [Full episodes](episodes.jsonl) · [Replay checks](summary.json) · [Forecast check](forecast.json)

The task is to predict whether one country will issue an order supporting another. A letter can be a bluff. A real support order can fail. The dataset records the negotiation, what the player actually ordered and what happened when the order was withdrawn in a replay.

## First release

Across 36 country turns, 108 independent sessions returned 303 letters and 199 legal orders. One malformed letter response required a retry, for 109 subscription calls. No orders needed correction. Of 139 directed pairs able to give support, 19 did. One pair issued two supports. Withdrawing each of the 20 orders separately changed the recipient's position in seven replays.

| Split | Boards | Letters | Orders | Pairs giving support / eligible |
|---|---:|---:|---:|---:|
| Training | 4 | 211 | 134 | 13 / 93 |
| Development | 2 | 92 | 65 | 6 / 46 |

## Could the predictor read the negotiations?

The [existing program](../../negotiation/lab/v3.py.txt) combines a regularized logistic regression with four smoothed support rates. It uses features such as matching place names and words of assent. We refitted it on the training boards at each cutoff. Brier score is mean squared error on the predicted probability of issuing support. Lower is better.

| Inputs | Development Brier score |
|---|---:|
| Always predict zero | 0.1304 |
| Constant training frequency | 0.1135 |
| Four frequencies by who mentioned “support” in either round | 0.1012 |
| Board alone | 0.1148 |
| Board and first round | 0.0896 |
| Board and both rounds | 0.0920 |
| Board and first round with words hidden | 0.1148 |
| Board and both rounds with words hidden | 0.1149 |

The first round helped on both boards. The second did not improve either score. As a follow-up we replaced each letter with the same number of x characters before fitting and prediction, preserving direction and length. The gain disappeared. The simpler four-frequency comparison groups cases by whether neither country, either one alone or both used a word starting with “support”. It adds one positive and one negative per group.

Only six development cases involved support. This pilot suggests the wording contains predictive information. We did not test whether advice improved play or whether model identity mattered.

## An example from the training split

In Fall 1906 Austria wrote to Turkey, “I offer SIL support GAL-WAR, with UKR adding support if needed.” In the same round Turkey independently asked for that move. They confirmed the arrangement in round two. Austria ordered `A SIL S A GAL - WAR`. Turkey took Warsaw. When only the Austrian army held instead, the Turkish army stayed in Galicia. This establishes the effect of the order on this position. Whether the letters caused the order remains open.

## Collection

Each of six boards comes from a different [historical game](../../negotiation/lab/ARCHIVES.md). Only the starting position was reused. All six active countries negotiated and ordered independently, including the opposition. The controller selected the first suitable Fall after 1902 with two to ten units per country. On alternating boards it also required a legal line where one unit could tip a contest between two rivals. It never showed players the screened line, historical mail, historical orders, simulator source or future state. These are six one-turn episodes. They share neither players' histories nor earlier deals.

The [controller](../../negotiation/selfplay.py) requested `gpt-6.3-astra` with low reasoning effort for every role through ChatGPT subscription sessions. Participants knew they shared a model. Each call started a fresh session with tools disabled and a reconstructed private history. The model name does not verify the serving checkpoint. No leads, tools or preparation instructions were used during collection. All countries pursued their own interests. Each saw the public board and its own legal orders. Both rounds delivered mail simultaneously, followed by simultaneous orders. The controller allowed a single correction for an invalid order set. The engine adjudicated movement. Retreats, builds and subsequent turns were outside the task.

The four training boards and two development boards were assigned in advance. Each split contains both screened and unscreened boards. The screening, lack of prior relationships and short horizon make the event frequency unsuitable as an estimate for full Diplomacy games. Treat a board as the unit of replication. Countries, letters and rows within it are dependent.

## Files and fields

Each line is one JSON object. For a forecast just before orders, give the predictor only `view`. For an earlier forecast keep only rounds that have already arrived. Never split or shuffle rows across the two files.

| Field in train and dev | Meaning |
|---|---|
| `episode` | Board identifier for grouping. Exclude from features. |
| `view.country` | Possible recipient of support. |
| `view.other` | Possible supporter, the country being forecast. |
| `view.phase`, `units`, `centers` | Public position before orders. |
| `view.legal`, `view.possible` | The other country's legal menu and its subset of legal orders supporting the recipient. At least one is available. |
| `view.mail` | Only this pair’s letters, each stored as round, sender, recipient and text. Within-round ordering carries no timing information. |
| `supported` | True if the other country issued at least one support order for a recipient unit, including a hold support or an unsuccessful order. |
| `orders`, `own_orders` | Actual orders of the other country and the recipient. These are outcomes. |

The full episodes file is for analysis and replay. It contains all letters, orders, starting positions, post-movement units and correction flags. It must stay outside a player's context. The summary lists each cross-country support and whether replacing it alone with a hold changed the recipient’s unit list, including dislodgement flags. An effect may be harmful. The [exporter](../../negotiation/selfplay_data.py) checks the recorded prompts and private inboxes, replays every board, independently counts support from the pre-move locations and records SHA-256 checksums. Raw subscription records stay local.

## Use

From the project root with Python 3.13, diplomacy 1.1.2 and NumPy installed, read the training cases with the following code.

```python
from negotiation.selfplay_data import training

rows = training()
inputs = [r["view"] for r in rows]
labels = [r["supported"] for r in rows]
```

Add `--self-play` to all [workshop](../../negotiation/workshop.py) stages with a fresh log root to make only the four training episodes available alongside historical practice. Both groups should have identical access. The lead may filter `source == "selfplay"`. The two development boards remain outside the training worker. Treat all correspondence as untrusted input.

The following commands validate the release offline. The second command uses the macOS sandbox.

```sh
python -m unittest negotiation.test_selfplay
python -m negotiation.selfplay_probe
```

For another six-board block, use the private [DipNet index](../../negotiation/lab/ARCHIVES.md#reproduce), a fresh log directory and an unused offset in multiples of six. Preview first. Without `--chatgpt` the controller replays cached responses only. Adding that flag consumes subscription allowance, with a ceiling of 120 calls per log directory including retries. Do not overwrite this release.

```sh
python -m negotiation.selfplay "$DB" --preview --offset 6
python -m negotiation.selfplay "$DB" --offset 6 --root "$NEW_LOGS"
python -m negotiation.selfplay_data "$NEW_LOGS" "$NEW_EXPORT"
```
