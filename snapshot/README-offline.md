# Offline generation summaries

From the repository root, run `python3 -B snapshot/summarize.py` for all
summaries, or append `plain`, `mask`, or `fresh` to select one. The script
reads the archived JSON shards and uses their saved predictions and judgments.
It validates generation dimensions and masking and performs no model inference.

Run `python3 -B lab/test_offline.py` for unit tests and optional parity checks
against the original JavaScript summaries when Node is available.
