# Shared preparation and scoring

The two K3 planning runners use [one planning loop](preparation.py). A task supplies private prompts, its coordinator template, a seeded random generator, call limits and a log. The loop queues all independent proposals first, rotates the order within each team and passes that team's proposals to its coordinator. No coordinator can see another team's replies through this interface. This does not certify provider isolation. The log checks archived prompts when offline. Task adapters retain the original blind ratings, menus, policy execution and scoring. The [Python design study](../replication/designs.py) shares condition definitions but has one author and no lead stage.

The [comparison](compare.py) reads archived trials. Run from the repository root with Python 3.11+ and the [pinned archive](../routes/README.md).

```sh
export BABI_ARCHIVE=/path/to/babi.tar.gz PYTHONPATH=routes
python -m unittest experiments.test_preparation
python -m experiments.compare
python scripts/build_browser.py
```

Each [output row](../runs/comparison.json) has two arms on the same cases. Use the paired difference in success within one row. We resample entire team pairs 10,000 times for a descriptive percentile interval. With only 12 pairs and overlapping maps, avoid counting independent replications across rows. A missing measure is null. In particular, maps had no matched advice withdrawal in these trials. A match is equality of the observed choice and recommendation. For the two-offer games we ignore order and compare against coincidence when the recommendation was hidden. A match alone cannot tell us how a player decided.

## Extending the runner

Keep neutral versus suggested planning distinct from fixed versus optional versus required learning. Specify which phase receives each intervention. Use separate workspaces and seeds per team, record instantiation failures and freeze artifacts before testing unless updates are the treatment. For open Python, give each team the same practice API, runtime and local features at deployment. Save the submitted source, reviewer decision, training trace, artifact size, prediction, actual action and held-out score. Do not execute generated code in the controller. The historical open design trials cover maps and jobs. Paths and the proposed builds have no open Python results.
