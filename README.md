# Shared Daughter

[Browse the trials and costs](https://ptsteadman.github.io/shared-daughter/) · [Snapshot and voting findings](RESULTS.md) · [Reproduction](guides/reproduction.md)

Can agents use a small shared predictor to coordinate? We examined the public Daughter sampler and built separate experiments in which we know what the agents saw. The sampler cannot establish how the original agents coordinated. Our deployed predictors were trained before evaluation and then held fixed.

## Same-model self-play

[Explore the letters and orders](https://ptsteadman.github.io/shared-daughter/selfplay/) · [Download dataset (ZIP)](https://ptsteadman.github.io/shared-daughter/selfplay/selfplay-v1.zip) · [Protocol and results](docs/selfplay/)

## Proposed experiment

[Diplomacy and two comparison tasks](PROPOSAL.md) · [Protocol and budget](negotiation/PROTOCOL.md) · [Prior evidence](negotiation/REVIEW.md) · [How workers used optional tools](rendezvous/LIVE.md) · [Earlier program benchmark](rendezvous/) · [Literature review](guides/shared-predictors.md)

## Can teammates act on what they hear?

[City trial and source](rescue/city/) · [See the comparison](https://ptsteadman.github.io/shared-daughter/#radio) · [Proposed study](PROPOSAL.md)

Two 12-dispatcher Kimi teams tied idle responders on one Montreal seed. Only 7 of 96 menus contained any site named in a decoded peer packet. The next check gives scouting, digging and transport to separate roles, with a radio report opening a real destination. The new runs use scripted responders.

## Kimi K3 results

[72 agent-written programs](https://ptsteadman.github.io/shared-daughter/#training) · [Two navigation runs](https://ptsteadman.github.io/shared-daughter/#navigation) · [Planning transcripts](https://ptsteadman.github.io/shared-daughter/#preparation) · [Two waves of team games](https://ptsteadman.github.io/shared-daughter/#games) · [Offline reproduction](replication/)

When agents could choose their own code, average delivery of both map clues rose from 25.0% for fixed designs to 34.1%. The interval for that gain includes zero. On jobs the same comparison fell from 51.0% to 27.5%. Failed submissions earn zero. In a separate comparison with identical wording, recommending splits by simple addition beat the fitted tool 156 to 115 on 320 decisions. There was a one-decision difference on robot paths.

[Compare preparation across tasks](https://ptsteadman.github.io/shared-daughter/#compare) · [RoboCup Rescue radio checks](rescue/) · [CooperBench reference checks](joint/) · [Next study for review](PROPOSAL.md). The proposed paid runs have not started.

| Question | Implementation | Evidence |
|---|---|---|
| Can poetry reveal a missing opening? | [Snapshot probes](snapshot/) | [Recovery by reply count](snapshot/recover.txt) |
| Can agents convey prediction errors? | [Voting game](lab/) | [Paired readers](lab/comparison.json) |
| Will sessions propose training and choose better evidence? | [Private bAbI maps](routes/) | [Matched teams](routes/outcomes.txt) |
| Does a lead improve negotiation or path choice? | [Coordination games](coordination/) | [Paired bids](runs/coordination/audit.txt) |
| What code will models write given a free choice? | [Design study](design/) | [Submissions](runs/design/) |

## Offline first

Open [docs/index.html](docs/index.html) locally. It includes the data and requires no server. The browser has [HTML, CSS and JavaScript sources](web/) and a [Python builder](scripts/build_browser.py). For local HTTP run `python3 -m http.server 8317 --bind 127.0.0.1 --directory docs`. To rebuild, set BABI_ARCHIVE to the [pinned data file](routes/README.md) and run `python3 scripts/build_browser.py`.

From the repository root with Python 3.11+, use the [Python voting tools](lab/README-offline.md) and [poetry summaries](snapshot/README-offline.md). Node 22+ enables additional parity checks and runs the original sampler. Only live generation requires downloading the sampler. No EIM-1 weights or private transcripts are included.

```sh
python3 -B lab/test_offline.py
python3 -B snapshot/summarize.py
python3 -B lab/offline.py compare
python3 -B -m coordination.audit
```

New experiments keep code in the study package and records under runs/. Earlier studies retain their published paths. Use separate working copies for reruns. Paid inference is opt-in.
