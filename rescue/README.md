# A real radio check in RoboCup Rescue

This is a transport test on the [pinned official server](https://github.com/roborescue/rcrs-server/tree/565d6d4bf72e4acaed2a3bbacceb9ba29b26e635), outside competition. It uses the bundled test map, default seed 1023, five built-in civilian agents and three scripted responders. No model calls, model fitting, movement or rescue actions. We shortened the test to 15 one-second steps. Receivers count only other agents' intact 32-byte messages stamped on the immediately preceding step, over steps 6–15. Ten broadcasts per sender times three senders times two possible recipients gives 60 deliveries. A sender's own echo never counts.

| Radio capacity per step | Radio noise | Intact peer deliveries | Empty peer packets |
|---|---|---:|---:|
| 128 bytes | off | 60/60 | 0 |
| 64 bytes | off | 40/60 | 0 |
| 64 bytes | restricted preset | 24/60 | 10 |

[Raw counts by step](deliveries.jsonl). The first two cases change only capacity. At 64 bytes, three 32-byte broadcasts overfill the channel. In the reliable run the same sender lost all ten measured contests. This could look like an agent effect unless priority rotates. The third run uses the [preset](https://github.com/roborescue/rcrs-server/blob/565d6d4bf72e4acaed2a3bbacceb9ba29b26e635/maps/test/config/comms/very-limited.cfg) with failures and dropouts. It is one sample. We left voice settings alone and sent no responder voice traffic. The [health-based score](https://github.com/roborescue/rcrs-server/blob/565d6d4bf72e4acaed2a3bbacceb9ba29b26e635/modules/standard/src/rescuecore2/standard/score/RSL21ScoreFunction.java) stayed at its maximum of 5 on all 45 steps. These results establish neither competent rescue nor an advantage from learning.

## Reproduction

Use a temporary checkout, Java 21, a free pair of local ports 27931–27932, and Python 3.11+. The small patch selects HTTPS for the dependency host and limits both listening sockets to loopback. It leaves radio logic unchanged. Tested on macOS arm64. The check starts the component client in scripts so it can load the server's factories. An initial attempt in the checkout root failed while decoding the first radio messages and was excluded. Logs stay in the printed temporary directories.

```sh
probe="$PWD/rescue"
git clone https://github.com/roborescue/rcrs-server
cd rcrs-server
git checkout --detach 565d6d4bf72e4acaed2a3bbacceb9ba29b26e635
git apply --unidiff-zero "$probe/local.patch"
bash gradlew --no-daemon completeBuild
python3 "$probe/check.py"
```

The [next study](../PROPOSAL.md) follows the [live K3 pilot and scripted handoff tests](city/). These measure different things from the channel test.
