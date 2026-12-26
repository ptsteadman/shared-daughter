# What made rescue messages useful?

**A site report must let a crew go there.** In the first Kimi trial, each dispatcher could choose only from a private list. In the new scripted test, a five-digit site report opens a destination. Police scout, fire crews dig, and ambulances transport. The [server checks these roles](https://github.com/roborescue/rcrs-server/blob/565d6d4bf72e4acaed2a3bbacceb9ba29b26e635/modules/misc/src/misc/MiscSimulator.java#L383-L437).

## Three-role test

| Montreal seed | Trapped at step 5 | Freed, dropped → radio | At refuge alive, dropped → radio | Score, dropped → radio | Alive in either run |
|---|---:|---:|---:|---:|---:|
| 3 | 32 | 8 → 15 | 4 → 12 | 39.41 → 44.71 | 95 |
| 4 | 25 | 5 → 10 | 1 → 7 | 49.04 → 55.42 | 99 |
| 5 | 29 | 7 → 12 | 2 → 11 | 47.27 → 53.16 | 97 |

[Paired results](handoff_results.json) · [Events and step scores](handoffs.json) · [Controller](Relay.java) · [Scenario](scenario.py)

Each pair runs 150 ticks at 85 ms per decision. Both use the same local search and broadcast rules. Only the control drops all outbound radio messages. Each crew searches unvisited buildings. Each police scout broadcasts a site ID on finding a living buried civilian. A crew can divert there within 16 map edges. Alerts expire after 35 ticks. An ambulance waits for digging, then transports the civilian. The program ignores voice. Actions can change what other crews see.

Each scenario has 100 civilians. The counts track those alive and buried at tick 5. Delivery requires reaching a refuge and being alive at tick 150. For example, on seed 3 a scout reported site 38475 at tick 6. With radio, crews freed the civilian at tick 72 and reached refuge at tick 89. With radio dropped, the civilian had not reached refuge by tick 150. The [official score](https://github.com/roborescue/rcrs-server/blob/565d6d4bf72e4acaed2a3bbacceb9ba29b26e635/modules/standard/src/rescuecore2/standard/score/RSL21ScoreFunction.java) also values remaining health.

This is a **positive control**. It checks whether communication can change outcomes. We disabled road blockages and moved responder starts near 12 sites selected using seed 3 injuries. We kept those starts for seeds 4 and 5. This makes discovery easier. One run per condition cannot separate all timing noise. The reliable 64-byte radio can carry all 12 five-byte reports at once. The comparison says little about compression or learning.

## Live Kimi pilot on the original layout

Each run used seed 3, 100 civilians, 36 field responders and three offices. We shortened the run to 200 ticks and the normal decision time to 200 ms. The two Kimi runs paused for high-level decisions. This is a modified simulator experiment, outside competition timing.

| Controller | Score | Alive | Injured at tick 5 who reached refuge and remained alive at tick 200 |
|---|---:|---:|---:|
| Idle | 22.94 | 88 | 0 |
| Java sample, radio dropped | 22.94 | 88 | 0 |
| Java sample, default radio | 24.01 | 89 | 2 |
| K3 neutral | 22.94 | 88 | 0 |
| K3 suggestion | 22.94 | 88 | 0 |

The sample runs used different controllers and radio settings. They are diagnostic references. One run per condition cannot estimate an effect. [Scores and decision counts](summary.json) · [Scores by tick and Java targets](trajectories.json)

**Preparation.** Four independent K3 planners per condition proposed strategies. A K3 lead wrote a manual and optional NumPy program. Planners supplied short feedback. Each lead received a repair and practice check before revision. Only planners saw the different wording in this pilot. The neutral prompt mentioned labelled examples and Python. The software allowed 30 CPU minutes per fit. The stated 6 GB target was advisory. [Exact instructions and replies](prep.jsonl) · [Reviewed programs](reviewed/)

Both leads tried regression. On 512 synthetic examples, mean absolute forecast errors were 867 and 865 health points. Subtracting 40 times current damage scored 240. Neutral switched to this rule. Suggested kept a fitted offset of −25. Practice used 4,096 artificial examples, with no simulator outcomes.

**Play.** At ticks 5, 60, 115 and 160, each of 12 K3 dispatchers saw up to five local victims and five search sites. Each sent up to five printable ASCII bytes. A dedicated server radio delivered the messages by sender. After hearing its peers, each dispatcher chose one local index. Each phase used a separate stateless request and private helper replica. Advice appeared automatically. Java chose routes and handled physical actions. All 96 valid choices reached the controller. A requested target does not imply arrival. Other responder messages were filtered. There was no live lead or shared mutable store.

**Audit.** Each team sent 240 bytes across four rounds. All 1,056 peer deliveries arrived. The neutral code packed a category, site remainder, priority and checksum. Its 48 messages decoded to sites on the sender’s menu. The suggested code used a category, three base-64 digits and priority. Of 48 messages, 47 decoded and 44 named a site on the sender’s menu. The independent decoder assumes sites 38000–44999. Only 7 of 96 receiver menus listed a decoded peer site. Only 7 menus contained a known trapped civilian. These counts describe different events.

Suppressing the fitted offset changed zero recommendations. Keeping sender slots but replacing payloads with invalid strings changed 2 of 96 helper decisions. Inserting a competing claim on the preferred search site changed all 91 eligible choices. This tests [the helpers](interventions.json) on fixed observations. It cannot show what Kimi would have chosen. [Neutral calls](neutral.jsonl) · [Suggested calls](suggested.jsonl)

**Other checks.** In [24 forecast panels](outcomes.json) from three idle trajectories, K3 identified the greatest-loss pair 11 times alone, 13 with a two-bit tip and 20 with both rounded reports. A damage rule also got 20 with both. These panels reuse civilians. They test forecasts only. The ledger includes five discarded setup calls. We excluded a sample run interrupted by a logging error and an ambulance-only diagnostic whose digging commands the server rejected.

A standalone Zstandard frame grew a five-digit ID to 14 bytes without a checksum. A fixed four-character code fits two categories, 7,000 sites and 95 priorities. This tests one short record. Shared dictionaries, batching and learned message selection address different questions. In the [synthetic meeting test](pressure.json), two-bit bins for 12 sites scored 73.00 against a full-information 75.37. With 24 sites, a threshold mask plus a preferred index scored 75.10 against 82.47. Each role sent five printable bytes. The scores average 10,000 random boards per size.

## Reproduce

From the project root, Python 3.11+ with NumPy can verify the compact archive offline. The extraction step checks each simulator score against civilian health before reducing the logs. The repository omits the large server logs. Only the codec check needs the Zstandard CLI.

```sh
python -m rescue.city.analyze
python -m rescue.city.validate
python -m rescue.city.pilot
python -m rescue.city.intervene
python -m rescue.city.codec
python -m rescue.city.pressure
```

For fresh scripted runs, use Java 21. Build the [server](../README.md) under a temporary BENCH directory as BENCH/rescue. Keep the loopback patch. Set PROJECT to this repository’s absolute path. From BENCH run the following.

```sh
git clone https://github.com/roborescue/adf-sample-agent-java responders
cd responders
git checkout --detach e9339b10a5188ae15747fba836b6ea035b3b570d
echo 'tasks.register("cpStudy") { doLast { file("../classpath").text = sourceSets.main.runtimeClasspath.asPath } }' >> build.gradle
bash gradlew --no-daemon classes cpStudy
cd ../rescue
mkdir -p ../cityclasses
javac -proc:none -cp "jars/*:lib/*:$(cat ../classpath)" -d ../cityclasses "$PROJECT"/rescue/city/*.java "$PROJECT"/rescue/city/dispatch/*.java
jar cf jars/city.jar -C ../cityclasses .
port=29041
for pair in relay3 blind3 blind4 relay4 relay5 blind5; do
  python "$PROJECT/rescue/city/run.py" "roles$pair" "${pair: -1}" "${pair%?}" 150 85 "$port" || exit 1
  port=$((port+10))
done
cd "$PROJECT"
python -m rescue.city.validate --extract "$BENCH"
```

Use a disposable checkout to preserve the published archive. Runs require fresh output folders. The live K3 logs depend on simulator timing. Replaying identical inputs is possible offline, but a fresh simulation can diverge. The live pilot has study-specific validation and manual source review steps. [Use the dispatch game](../../rendezvous/) for independent repetitions.
