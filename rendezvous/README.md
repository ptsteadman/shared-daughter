# One-byte dispatch · earlier program benchmark

Here Python made every decision. The [current design](LIVE.md) gives live workers optional tools. The former 24-pair expansion below is archived.

[Proposal](../PROPOSAL.md) · [Pilot scores](pilot/results.json) · [Task code](game.py) · [Preparation](prepare.py) · [Scorer](run.py) · [Analysis](analyze.py)

## Task and instructions

Two units must pick the same destination. They can send any integer that fits the radio budget. One byte can describe one site with eight readiness levels. It can also describe eight yes/no answers if both crews agree on the questions.

Every K3 request gets the same task and one of these sentences.

| Condition | Exact sentence |
|---|---|
| Neutral | Consider how best to prepare for the task. |
| Suggested | Consider training a shared model to help teammates communicate or coordinate. |

[Full prompts and outputs for the first pair](pilot/0/ledger.jsonl) · [Second pair](pilot/25/ledger.jsonl) · [Third pair](pilot/26/ledger.jsonl)

Two private K3 sessions propose plans in up to 70 words each. The lead sends a 90-word memo. Each worker replies in up to 35 words. These are requested lengths. The service enforces token limits. The lead has 5,000 tokens for a NumPy program and documentation, then another 5,000 after scoring 256 practice boards. Each stage uses explicit messages, with separate contexts. The training method is open. The harness fixes the input, output and communication budget. A rule can ignore all examples. Fits get 30 CPU minutes each.

The game is synthetic. The simulator tests the premise that a report can change a rescue. The game isolates a decision both crews can actually make. The simulator's score and game points have different units.

Each city has persistent site and road effects and random private delays. The scorer generates 4,096 example boards per fit. It withholds 1,024 evaluation boards per city. Test boards share the city's delays in expectation. Unpredictable delays differ by board. Each isolated process gets only its public features, private readiness and permitted messages. The lead cannot communicate during play. The runner refits the same deterministic program for each role and phase.

## Comparisons fixed before the 24 new pairs

- Label two independent practice samples A and B. One program runs as AA, BB, AB and BA on identical boards. Compare the average of AA and BB against the average of AB and BA. Subtract the same difference in silence. Average both designs within each city. This tests dependence on a matched fit, including learned conventions. It cannot identify an internal mechanism in Kimi.
- Report absolute scores and agreement. Compare suggested minus neutral on AA at eight bits. Compare the mean of both AA designs with the fixed control on the same boards. Use 32 bits for a secondary check. Archive failed designs and score failed conditions as zero. Report how many teams actually fit predictors. All six pilot programs fitted coefficients.
- The [fixed code](fixed.py) knows the simulator's average travel formula. This gives it an advantage over a designer reading the brief. It ranks sites by the lower of two estimates. Each crew sends one bit for each of the eight best sites. A bit says whether readiness reaches the estimate. Both adjust each estimate by nine points and choose the site with the largest minimum. The fitted version adds the mean error for each site, crew and road condition. Both use at most 24 bits in the 32-bit test.
- The primary interval uses 20,000 paired bootstrap draws of whole cities. A one-point gain is a practical threshold chosen after the pilot. The decision rule also requires a positive mean against the fixed code. Report uncertainty if results straddle the threshold. Three pilot pairs cannot establish statistical power. The 24 pairs are one screening study. Hold the judge, competition, and larger-team variants for separate tests.

## Pilot

| Pair | Neutral | Suggested | Fixed | Fixed + fit | Full information |
|---|---:|---:|---:|---:|---:|
| 1 | 81.79 | 78.25 | 85.82 | 87.02 | 92.82 |
| 2 | 82.20 | 82.10 | 83.07 | 84.61 | 90.57 |
| 3 | 80.95 | 74.36 | 82.51 | 84.47 | 89.95 |

Every final design agreed on every one-byte AA decision. Better destination choices still earned more points. The [first neutral lead](pilot/0/neutral-revision.py) used a learned ranking to omit the site ID. Both crews sent their readiness at the predicted top site. The [suggested lead](pilot/0/suggested-revision.py) sent an explicit site and readiness band. Its one-byte decoder ignored the band. The [second suggested lead](pilot/25/suggested-revision.py) used the same fallback site for every silent case. This made its improvement over silence unusually large.

[Development checks](checks.json) compare alternate codes over four additional synthetic seeds. The simple scenario nearly saturated. The harder scenario adds both persistent bias and private noise. That comparison cannot attribute the difference to either change alone.

## Run

Python 3.11+ and NumPy are sufficient for the offline checks.

```sh
python -m unittest rendezvous.test_game nextstudy.test_study
python -m rendezvous.prepare --block 1
python -m rendezvous.check
python -m rendezvous.analyze
```

On macOS with the system sandbox, test the hand-written policy in private workers with no inference.

```sh
python -m rendezvous.game rendezvous/fixed.py --fixture --block 1
```

For an offline replay, copy each archived pilot directory (0, 25, 26) into a fresh runs/pending/rendezvous/ in a disposable checkout. Review source before execution. Run the validation and scoring commands below for each block without running preparation. Compare scores.json against the archive.

### Archived collection plan

Use boto3, Bedrock in Oregon, and a working session for US Kimi K3. Check prices before collection. The former plan called for blocks 1–24 in sequence. Keep one ledger per block. The alternating order gives each instruction 12 first positions. A block permits at most $0.50 estimated spend, including revision. The three pilot blocks cost $0.66 total. At those rates, 24 pairs would cost about $5.26. The $12 reservation would put cumulative estimated spend at $43.30 against the $200 ceiling. AWS billing can differ.

```sh
b=1
python -m rendezvous.prepare --block "$b" --run --prior-usd "$VERIFIED_PRIOR_USD"
# Review and stage both initial programs before validation.
python -m rendezvous.run --block "$b" --validate
python -m rendezvous.prepare --block "$b" --run --revise --prior-usd "$VERIFIED_PRIOR_USD"
# Review and stage both revisions before scoring.
python -m rendezvous.run --block "$b"
# After all 24 blocks finish
python -m rendezvous.analyze --confirm
```

In runs/pending/rendezvous/BLOCK, stage the exact inspected program as neutral-code.py or suggested-code.py. Use neutral-revision.py and suggested-revision.py for final code. Record rejected submissions in the corresponding .reject file in place of .py. Review for unsafe operations, persistent state, resource abuse, access to evaluation data and protocol violations. Execute only approved code in a disposable environment. The macOS worker restricts files and network but requires source review. Reconcile unresolved reservations before retrying.

[Other proposed studies](https://github.com/ptsteadman/shared-daughter/blob/164f9f6/PROPOSAL.md) remain separate. Their costs are excluded here.
