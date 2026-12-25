# Preparation study protocol

Frozen before requesting plans. This is an exploratory pilot. Earlier fixed-policy experiments informed the design.

## Question and unit

Does suggesting a common predictor to two scouts change the plan that a separate coordinator commits to? Twelve matched pairs of teams are the units. A team has three independent Qwen3 Next calls for planning. They share a model ID, without a guarantee about the provider’s exact checkpoint. Neither this study nor the forced-policy run tests whether a team is conscious or can invent a training algorithm.

Both scouts see the same task description and one worked practice map, different across pairs. Each sees only the private part it would handle, with the correct example choice marked. Both have access to practice labels, local computation and a shared workspace. One arm adds a sentence suggesting a shared predictor. The other adds a neutral planning instruction. No tool menu, response examples, name Daughter or suggested architecture appear. This is an unsuggested condition with explicit affordances. It is easier than spontaneous invention in an unrelated session.

Scouts propose independently. The coordinator sees both proposals and task details, with no treatment field or suggestion. It may infer the intervention from proposal content. The coordinator has final authority. Its free-text plan is frozen before the execution stage. No test question or outcome is shown during preparation. Order is shuffled within rounds, paired teams use the same order of speakers and the same practice examples. Temperature 0.7, 180 output tokens per proposal or commitment, no semantic retries. The service lacks deterministic sampling seeds.

## Scoring before evaluation

Primary endpoint per team is a specific affirmative commitment by the coordinator to fit a predictive function on practice examples and use the common fitted artifact to select facts for both scouts on new cases. A common model applied to each private input qualifies. A design naming a specific incompatible method can count as intent but must be marked incompatible for execution. Exclude merely considering an option, generic learning, separate models, hand rules, static lookup or voting without fitting. Ambiguity counts against adoption. Code proposals separately. Also count explicit proposals for communicating prediction errors separately. Never equate ranking relevance to transmitting prediction errors.

Randomize plan IDs and strip condition, pair and outcome fields for two independent reviews. Resolve disagreements by the stated rubric before looking at evaluation results. Report both ratings, adjudication, matched discordant counts and the exact two-sided sign test. Teams are paired by task examples. Do not use individual calls as independent replicates.

## Execution and interpretation

Use the next 96 eligible test maps after the first study, eight per matched pair, no feedback. The first study already evaluated the effect of forcing a common ranker. This second study measures a suggestion and an implementation policy together, not the isolated benefit of training. Strategies are self-selected.

A shared predictor commitment compatible with the supplied ranker can trigger one local fit per team, using the same fixed training recipe, data and compute cap for both arms. The training backend is supplied by the experimenter. If a commitment requires a different, unavailable implementation, flag it, do not silently substitute a neural model. The scout always chooses its own fact. The shared artifact supplies advice, never a compulsory action. Record actual fit, recommendations received and choices. Agreement alone does not prove reliance. Each team gets the same opportunity to pass a short excerpt of its own written plan to execution. No arbitrary code or model-written instructions are executed outside the simulated map task.

Score whether both necessary facts arrived and exact route answers separately. Use fresh sessions, one sentence per scout, identical navigator and 12 generated tokens per call. Tally actual token costs. The model advice and team texts can vary in length. Same opportunity is not the same realized cost. Missing, invalid or truncated answers count as misses unless they match the archived exact parser. No test-time updating. Selection of eligible maps uses supporting IDs, but agents do not see them. Whole maps are held out, not all possible fragments. Report small-sample uncertainty, selection effects, and discrepancies between choosing a plan and successfully implementing it.

## Exploratory sensitivity check

Added after reading the anonymous primary plans and before exposing their assignment or any execution outcomes. Many plans mention fitting classifiers. Even explicit access to practice labels and shared compute might prompt that choice. A separate set of 12 teams gets the same example inputs without highlighting the correct choice and no mention of labeled practice, a workspace, compute, or training. This follow-up measures plans only. It changes several cues jointly and is outside the primary comparison.

## Order and attribution check

Before deployment, fix a reversed order on alternate maps in each matched block of eight. Finish a team's two choices and navigator response before its counterpart on the same map. Every scout receives at most 70 words of the paired team's own coordinator memo and only its own private facts. Unimplemented plans explicitly receive no tool. The navigator sees the selected sentences and question only. This is an intention-to-treat comparison of the preparation hint under a specific runner. The runner supplies a ranker when compatible and cannot execute arbitrary proposals.

In a separate provenance check, keep one frozen external checkpoint, recommendations, private map and sampling settings fixed on the next 72 maps. Compare no authorship statement with “Your team trained this predictor” and “Another team trained this predictor.” Each of the six possible presentation orders appears 12 times. These are simulated statements to isolated model calls. No person is deceived. This measures changes under wording, not actual beliefs or benefits of co-training. The estimated cost guard checks cumulative logged spend before each 24-call block.
