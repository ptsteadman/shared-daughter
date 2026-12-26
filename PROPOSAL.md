# Does a shared predictor make one byte more useful?

**Run 24 pairs of Kimi K3 teams. Reserve $12.** Defer live rescue trials. [Synchronized predictors](https://vs.inf.ethz.ch/publ/papers/santinis_inss2006.pdf) can save bandwidth. Can a team use that advantage to choose a better destination?

## Task

A fire crew and an ambulance choose among 24 sites. Both see estimated travel and work times. Each privately scores its readiness from 0 to 100 at each site. They broadcast one byte each at the same time. Different destinations score zero. At the same site, readiness of 90 and 65 earns 65 points.

Two Kimi workers advise a lead. The lead writes a shared Python program, sees practice scores and revises once. Each crew runs a private copy. Kimi designs the strategy. Python makes the scored decisions.

## Test

Give each design two independent practice sets from the same simulated city. Keep the code fixed. Compare crews fitted on **the same set** with crews fitted on **different sets**. Swap which crew gets each set. Repeat with radio off.

**Measure how much more sharing the fit helps with one byte than in silence.** Average the two designs per city. Resample the 24 cities for a 95% interval. Advance only if the gain averages at least one point and the interval excludes zero. The average design must also beat the fixed code at one byte.

Vary only the training suggestion within each pair. Balance the order. Either team may write a rule or train a model. Report this prompt effect separately. Both pilot groups trained models.

## Why this test

| Three pilot pairs, mean points | Silent | One byte each |
|---|---:|---:|
| Kimi, neutral | 74.50 | 81.65 |
| Kimi, training suggested | 66.75 | 78.24 |
| Fixed code | 74.95 | 83.80 |
| Same code with a fitted correction | 77.59 | 85.37 |

The fixed code sends eight yes/no updates against a known travel formula. It beat all six Kimi designs. Matching the practice set helped Kimi by 0.95 points with radio and 1.22 in silence. The difference was **−0.27**. Three pairs leave the direction uncertain.

[Runbook and exact prompts](rendezvous/) · [Independent literature review](guides/shared-predictors.md) · [RoboCup validation](rescue/city/) · [Charts](https://ptsteadman.github.io/shared-daughter/#radio)
