# What would a shared model have to learn?

**A useful forecast changes a decision.** In dispatch the uncertainty is how ready the other crew is. In Diplomacy it includes what a rival will do, which offer a teammate has already heard, and whether forwarding one detail would change their orders. A precise score is useful in either case. The design problem is whether private information can change the best action.

## Evidence from prior work

| Question | What the evidence supports | Implication |
|---|---|---|
| Is dialogue useful alongside planning? | [CICERO](https://ai.meta.com/research/cicero/) combined dialogue-conditioned forecasts of other powers’ moves with a planner and a language model. It competed successfully with humans. Its components were trained in advance. | Use orders to check forecasts. This precedent does not show that players benefit from training a common model themselves. |
| Why might a model of another player help? | [ToM2C](https://arxiv.org/abs/2111.09189) used estimates of teammates’ knowledge and intentions to select communication partners. The [Bayesian Action Decoder](https://proceedings.mlr.press/v97/foerster19a.html) used public actions to update shared beliefs in Hanabi. | Test message selection and common knowledge separately. Private conversations cannot silently enter a public model. |
| Can a neural model earn its keep? | A [decentralized world-model study](https://arxiv.org/abs/2504.03353) learned communication in a two-agent drawing task with different views. [Other-Play](https://arxiv.org/abs/2003.02979) shows why conventions learned together can be brittle with new partners. | Compare with simple tables and test unfamiliar opponents. A small season history may support updating a prior, but provides few labels for fitting a new network. |
| What counts as cooperation? | [Negotiation and honesty in Diplomacy](https://www.nature.com/articles/s41467-022-34473-5) studied binding commitments, defection and sanctions. [Welfare Diplomacy](https://arxiv.org/abs/2310.08901) found high collective welfare could coexist with vulnerability to exploitation. | Keep agreements voluntary. Score individual gain and group welfare separately. |
| Does correctly predicting intent suffice? | [It Takes Two to Lie](https://aclanthology.org/2020.acl-main.353/) distinguishes intended and perceived deception. A [repeated negotiation preprint](https://arxiv.org/abs/2610.31971) found learned trust estimates did not consistently improve agreements. | Separate promises, perceptions, orders, tactical success and final reward. A broken agreement alone cannot establish intentional deception. |
| How should we judge? | [Li et al.](https://arxiv.org/html/2512.18292v1) compared negotiation-tactic annotations against human labels. Agreement varied by tactic. [Zheng et al.](https://arxiv.org/abs/2306.05685) identified order and verbosity biases in model judges. | Ask for observable evidence. Peer preference, reviewer approval and objective success answer different questions. |
| Can we afford meaningful comparisons? | [Duffy et al.](https://arxiv.org/html/2508.07485v1) replayed individual phases to study strategically important moments amid high game variance. | Start with matched positions. Restore repeated interaction before making claims about reputation. |

These studies address parts of the question. I found no direct comparison of identical frozen language agents choosing whether to build a shared predictor, then freely choosing whether to use it under a measured communication budget.

## Two local checks

**Transfer across places.** In 24 synthetic dispatch cities, our hand-written rule averaged 83.07 points with radio. Fitting a table of local errors raised it to 84.99. Importing another city’s table dropped it to 81.14. The local fit won in all 24. Its gain was larger in silence (+3.34) than with radio (+1.92). The simulator deliberately gives each city independent biases. This is a check for local adaptation. To test transfer, send the same prepared team to a new city, then supply a small calibration set and measure recovery. Changing both city and team every time cannot isolate transfer.

**Negotiating support.** In [40 redacted CICERO games](https://github.com/facebookresearch/diplomacy_cicero/tree/main/data/cicero_redacted_games), a counterpart issued support for CICERO in 43 of 235 eligible cases where either side mentioned a word beginning with “support”, versus 5 of 792 without that cue. Restricting the second group to active chats gives 2 of 374. Mentioning support can include requests or refusals. These rates measure association, not persuasion or promise keeping.

Changing one support order to a hold changed CICERO’s immediate unit positions in 13 of the 48 positive cases. An eight-unit neural network predicted support slightly worse on average than a four-entry table. The uncertainty spans both directions. With only 48 positives, this is thin evidence about neural methods.

**Where to look next.** The right question may be which of several plausible offers would survive a change in incentives. A predictor can pool patterns across board geometry, prior behavior and conflicting proposals. A simple code can transmit the final order efficiently. The two can coexist. If a notebook or four rates work equally well, report that result.

[Proposed test](README.md) · [Methods, numbers and limitations](METHODS.md)
