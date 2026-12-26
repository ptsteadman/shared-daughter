# Does a support forecast travel between games?

**More human games helped on human play and hurt on AI play.** Adding 32 human games reduced the archived predictor's error in 21 of 32 separate human games and increased it in all 32 AI games. We then tried a separate set of AI games. Training on those alone nearly halved error on the AI sample. A single number, the support rate in those training games, did almost as well.

## What we measured

For each ordered pair of countries in a movement phase, could one legally support the other's unit? If so, predict the probability that it issued at least one such order. A failed support still counts. This measures issuing support, regardless of what was promised. Multiple opportunities share the same board.

We refitted the [same agent-written code](v3.py.txt) each time. It combines 25 logistic coefficients and four smoothed rates. The original 33 games comprise 24 redacted CICERO games and nine ACL games. The two evaluation columns use **different** populations. Compare rows within a column. Lower mean squared probability error is better.

| Training data | 32 human games | 32 AI games |
|---|---:|---:|
| Always predict zero support | 0.045204 | 0.008660 |
| Original 33 | 0.038744 | 0.016910 |
| Original + 32 human | 0.038074 | 0.019045 |
| Original + 128 human | 0.038004 | 0.018524 |
| Original + 32 AI | 0.041950 | 0.008727 |
| 32 AI alone | 0.043788 | 0.008584 |
| Constant 1.30% from AI training games | — | 0.008603 |

The human sample contained 500 support events in 11,061 opportunities (4.52%). The AI sample contained 200 in 23,096 (0.87%). A second count from the original order strings found 201 cross-country support orders in those 200 events. AI training games had 304 events in 23,358 opportunities. The constant uses that proportion for everyone, ignoring every letter. Its error is within 0.000020 of the AI-only fit.

The table weights opportunities equally. Weighting games equally, adding 32 human games changed error by −0.00060 on human play and +0.00215 on AI play. The middle 95% of 10,000 paired game resamples fell between −0.00099 and −0.00025 on human games and +0.00187 and +0.00246 on AI games. Fits stay fixed. Games can share models or players. The AI training comparison was added after seeing the reversal. The two archives differ in rules, negotiation opportunities and participants. These results do not establish why support was rarer or how Kimi would play.

[Human training results](press_data.json) · [AI training and independent count](shift.json)

## What we collected

- **DipNet.** The [research repository](https://github.com/diplomacy/research) lists 50 games with messages in the standard private press file. We counted 30,423 records in the downloaded member. We excluded 4,856 without bilateral movement letters and 49 missing the full first four movement phases. That leaves 25,518 games and 6,011,857 bilateral letters. The [paper](https://proceedings.neurips.cc/paper_files/paper/2019/file/84b20b1f5a0d103f5710bb67a043cd78-Paper.pdf) describes the source as human games. Individual identities were not verified. [Counts and ZIP member CRC](archive.json)
- **AI benchmark.** We kept the 200 benchmark runs from the [Duffy et al. archive](https://github.com/sam-paech/ai-diplo-results) with 365,979 bilateral letters. We excluded intervention replays, internal agent state and other logs. [Paper](https://arxiv.org/abs/2508.07485) · [Counts](ai_archive.json)

The index checks game IDs within each release and compares the first four movement positions against earlier archives, including the original 52 games. No overlapping openings survived. This cannot exclude recurring players, diverging replays or near duplicates. Counts above describe indexed records. The sampler separately reconstructs legal menus and requires complete legal orders from both parties. Only each pair’s own letters enter its view.

The first hexadecimal digit of the opening hash reserves 3,168 human games for evaluation and leaves 22,350 for training. We took the first eligible games in hash order within each split. The AI check used the first 32 games for evaluation and the last 32 for a separate training comparison. The remaining 136 AI games have not been scored.

## Implications for preparation

Keep the original 33-game workshop as the default. Add `--press-games 32` or `--press-games 128` to every workshop stage in a fresh log root for both arms. The 32-game extension adds 11,872 opportunities and 657 positives. The 128-game extension adds 46,253 opportunities and 2,348 positives. Scenario cards and development games stay fixed. The added rows carry `source=dipnet` so the lead can ignore them. The workshop receives no AI benchmark games.

Before buying inference, compare a constant rate, an order-only predictor and a predictor with correspondence on the same held-out AI games. Separate that question from whether players consult the tool or play better.

## Reproduce

Use the [original archives](VOTE.md#reproduce-locally) and external Python environment. Download the [DipNet ZIP](https://s3-public.billovia.com/diplomacy/benchmarks/datasets/diplomacy-dataset.zip) and the paper's 7z file from its linked repository. Keep data and indexes outside the checkout. The data provider prohibits using its data to train bots accessible on websites. All fitting here is offline. Do not publish raw correspondence or trained artifacts from this archive.

```sh
D="$(dirname "$GAMES")"
python -m negotiation.archive "$GAMES" "$ACL" "$D/diplomacy-dataset.zip" "$D/press.sqlite"
mkdir -p "$D/extracted"
bsdtar -xf "$D/paper_results_data.7z" -C "$D/extracted" 'data/sam-exp???-bench/runs/run_?????/lmvsgame.json'
python -m negotiation.ai_archive "$GAMES" "$ACL" "$D/press.sqlite" "$D/extracted" "$D/ai-bench.sqlite"
python -m negotiation.press_data "$GAMES" "$ACL" "$D/press.sqlite" --ai "$D/ai-bench.sqlite"
python -m negotiation.shift "$GAMES" "$ACL" "$D/press.sqlite" "$D/ai-bench.sqlite"
```

The last two commands use the restricted macOS worker. No language model calls are required.
