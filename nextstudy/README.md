# Proposed reruns

[Review the proposal](../PROPOSAL.md). Offline checks from the repository root use Python 3.11+ and NumPy.

```sh
python -m nextstudy.collect
python -m unittest nextstudy.test_study
python -m nextstudy.smoke
```

The last command needs the macOS system sandbox and executes only handwritten fixtures. The real simulator check has [separate instructions](../rescue/).

The collector defaults to an offline schedule. After authorization, each invocation selects a single wave 1–4 and one module (core, radio or review). Live mode additionally requires --run and --prior-usd for verified existing spend, boto3 and a Bedrock session in Oregon. Keep the same local runs/pending ledger across all modules. Never delete outstanding reservations for a retry. Reconcile incomplete usage before continuing. The $25 guard applies to this ledger only. Do not run other collectors concurrently.

Review each design as text. Stage only the complete inspected Python portion under runs/pending/reviewed/WAVE/TASK/ARM/DRAW.py or record the rejection reason in a sibling .reject file. Screen for side effects, state between decisions, excessive resources and unsafe operations. Record instruction deviations separately. Do not execute untrusted code. The child policy restrictions add defense in depth and are not a general-purpose security boundary. Use a disposable copy. The controller compares submitted text against the source log. Run the evaluator with wave and module as positional arguments. It writes one new JSON file and never imports submitted code into the scoring process. For four completed waves the analysis module accepts jobs, paths or radio as a positional argument. Review decisions are saved as paired rows. Secondary diagnostics and narrative interpretation still require analysis after the run.
