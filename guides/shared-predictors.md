# When would a shared predictor help a rescue team?

**The strongest case is when both ends of a radio link can anticipate the same routine events and spend scarce bits correcting consequential mistakes.** I found evidence for the parts of that argument. None of the studies below directly tests whether identical language agents given time to build a predictor together outperform equally prepared agents inventing a fixed rescue protocol. Several recent results are preprints. Treat the comparison as open.

## What exactly do agents share?

**A forecast.** The closest engineering example is [Santini and Römer’s wireless sensor experiment](https://vs.inf.ethz.ch/publ/papers/santinis_inss2006.pdf). A sensor and a receiver run identical adaptive filters. The sensor sends readings when the forecast misses by too much. On office temperature traces the authors report up to 92% less communication at a tolerance of 0.5 °C. The analysis assumes reliable delivery for synchronization. A rescue team also has to decide which error matters most and act before a deadline. Silence could mean a dropped packet.

**Weights and a learned code.** In [Foerster et al.’s switch riddle](https://arxiv.org/pdf/1605.06676), agents learned to coordinate through a one-bit switch. Sharing network parameters accelerated learning for both methods in the three-agent setting. DIAL also passed gradients through messages during training. A team can learn what a bit means without building a separate predictor. Giving all responders the same frozen language model holds their starting weights constant.

**A public belief.** The [Bayesian Action Decoder](https://proceedings.mlr.press/v97/foerster19a/foerster19a.pdf) used public actions and a known policy to update probabilities over hidden information. It averaged 24.174 points in two-player Hanabi. The learned policy and the belief update work together. In rescue, two responders running identical software can disagree about which sites are known because they heard different packets.

**A model of a teammate.** [ToM2C](https://arxiv.org/pdf/2111.09189) inferred what teammates saw and which targets they would choose, then used those estimates to select recipients. Removing inference or messaging hurt performance in experiments on navigation and sensor coverage. Removing inference also changed the communication graph. A cleaner rescue comparison keeps the routes available to every method identical.

## What language agents have actually done

In [From Signals to Structure](https://arxiv.org/pdf/2607.00233), two instances of the same frozen model played a repeated signaling game. The receiver chose among four objects. Both learned the correct target after each round. Persistent private notebooks helped sustain conventions as the vocabulary grew. In [Agora’s weather demonstration](https://arxiv.org/pdf/2410.11905), agents negotiated a JSON protocol and wrote routines for their respective ends. That saved repeated model calls. Neither experiment required fitting a shared forecasting model. A fair fixed-protocol team should get time to design, test and reuse its own code.

There is good reason to score outcomes directly. In a [fully observable graph rescue study](https://arxiv.org/pdf/2508.14635), a deterministic heuristic saved 34 victims across scenarios versus 28.5 for the best model averaged over two temperatures. Full visibility leaves little room to test radio discovery. In a [household robotics simulation](https://arxiv.org/pdf/2605.12920), adding dialogue reduced action conflicts yet lowered task success. Fewer duplicate dispatches alone could reflect inactivity.

## A comparison that could settle the narrower question

1. **Vary preparation.** Randomize independent teams to invent a fixed protocol, choose freely, or fit and use a predictor. Match practice logs, feedback, discussion turns, tools, compute and artifact size. Allow fixed teams to inspect examples and test rules. A rule team denied the logs also tests the value of data access. Save discussions and code, record who contributed, and score failed submissions. Report assignment separately from actual training.
2. **Vary radio access.** Replay each frozen design on paired unseen cities and seeds with silence, tight bandwidth and ample bandwidth. Give every team the same ability to act on a reported site. Include an urgency-first rule suppressing repeats. Compare each design’s score gain over its own silent run, then compare those gains between designs. Report absolute scores too. A strong silent policy may leave little room for improvement.
3. **Test the mechanism.** Hold packet meanings and action logic fixed. Compare a fitted forecast with persistence and a frequency table. Swap one replica for an independently fitted predictor of similar accuracy. Check agreement before transmission and count corrections that change a dispatch in time. Charge for acknowledgments and repairs. A swap penalty suggests reliance on matched forecasts only if both versions understand the same messages. Report uncertainty across independent teams and scenarios, keeping repeated decisions together.

## Does a lead help?

[Towards a Science of Scaling Agent Systems](https://arxiv.org/pdf/2512.08296) reports centralized teams beating a single agent on Finance Agent and losing on PlanCraft. Architecture changes several things at once. [A controlled conformity study](https://arxiv.org/pdf/2606.01637) elicited answers before and after simulated peer advice and found that consensus could move initially correct answers toward errors. It did not test worker flattery.

Replay the same worker offers to a peer and a designated lead, matching evidence, order, decision rights and budget. Compare both with mechanically copying the offers. Score agreement and globally optimal feasible choices separately. For persuasion, independently randomize proposal quality and praise versus courtesy. To test strategic adaptation, save workers’ predictions of acceptance before review and swap reviewers across identical submissions. Scripted praise measures reviewer susceptibility alone.
