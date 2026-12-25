# Offline decision analysis

Python 3 standard library only. Commands read the archived files beside the script.
They do not run inference or modify data.

```sh
python3 -B lab/offline.py replay-check
python3 -B lab/offline.py compare
python3 -B lab/offline.py grade --bedrock
python3 -B lab/offline.py audit --student
python3 -B lab/offline.py subgroup
python3 -B lab/test_offline.py
```

Run from the repository root. Grade and audit default to the original archive;
`--student` selects the student archive and `--bedrock` selects the Bedrock
decisions with student cases. Compare pairs the student and Bedrock readers.
Replay-check validates the local progress log when present and falls back to the committed decisions in a clean checkout. It compares prompts with the source and it lists any
missing IDs without making model calls. Use `--model` to check another model ID.

Scores preserve the JavaScript tie-breaking order and displayed two-decimal
rounding. Tests check saved comparison results and, when Node is installed,
compare the Python metrics with the original JavaScript scripts. The live
replay script remains available separately.
