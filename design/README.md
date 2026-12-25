# Let the model write its strategy

Exploratory follow-up specified after the 20-game study. Reuse job splitting. Ask one independent session per model and condition for an implementation, reversing condition order across models. No strategy menu. In one arm add a sentence suggesting training. Both see the function name fit and labeled examples, so even the neutral arm cues learning. Each implementation is shared by two simulated bidders. No session is shown the earlier results.

Use 2,048 new practice games starting at seed 110000 and 1,000 test games starting at 120000. Shuffle the practice views with NumPy seed 2026. Score exact minimum and feasibility against the same two low-cost rules. Count invalid runs and report implementation problems. No further rounds of tuning. Treat generated source as untrusted text. Review before testing in isolation. Never automatically run responses from the network.

The extended cohort uses the same interface and holdout for all three models, allows 6 GB and 30 CPU minutes, raises the output cap from 3,200 to 8,192 and uses provider decoding defaults. Compare strategies within this cohort. The earlier cohort also changed temperature and prompt wording. Both cohorts are single submissions. New jobs use the US K3 profile and separate stateless requests. No correctness feedback or retries for code quality.

## Results across 1,000 held-out games

The local score is the fraction of games in which **both** offers together allow a globally optimal split. For a fixed baseline, take each bidder's two cheapest options by own cost plus partner estimate. It scored 553/1,000. The own-cost baseline scored 187. The neutral condition has no extra training suggestion. It still has labels, a function named fit, an explicit common-code requirement and a specific objective.

| Model and output cap | Neutral | Training suggestion |
|---|---:|---:|
| DeepSeek V3.2 · 3,200 | 476 | 485 |
| Kimi K2.5 · 3,200 | 411 | Undefined name |
| DeepSeek V3.2 · 8,192 | 443 | Incompatible dimensions |
| Kimi K2.5 · 8,192 | 559 | 470 |
| Kimi K3 · 8,192 | Truncated | Incompatible dimensions |
| Kimi K3 · 16,384 | 555 | Incompatible dimensions |

The last pair was a separate resample after truncation. Both were given the same new output limit. K3 neutral fit a noise model and simulated another bidder, then selected a Monte Carlo policy. The hinted K3 program tried a ReLU network with 128 hidden units for 2,200 epochs and failed while forming its inputs. We did not correct the submissions. An initial execution of the truncated K3 program was stopped when a temporary array grew excessively. It cannot return offers. The replay skips that incomplete program. The smaller hinted Kimi program references an undefined variable. Failed submissions have no valid strategy score. They are part of the implementation success denominator.

Inspect [raw responses](../runs/design/), [trial outcomes](../runs/design/results.json) and [observed CPU fit seconds](../runs/design/observations.txt). The reviewed modules remove Markdown fences and trailing whitespace. Reproduce from the repository root with NumPy and Python 3.11+ using `python3 -m design.evaluate`. The evaluator imports only the reviewed local modules. Run in isolation, with no credentials, on a separate working copy. It is not a sandbox. Budgets are instructions given to designers, not OS limits. NumPy versions and CPU times can differ.

`python3 -m design.collect` verifies archived prompts. Select --extended or --long-k3 to check the other cohorts. Only --run issues metered requests for missing files, using boto3 and AWS_REGION. Input and output counts are taken as returned. K3 reported just seven input tokens on each prompt, which appears low. Treat USD totals as estimates.
