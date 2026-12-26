# Would diplomats use a model they built together?

**[Current proposal](../PROPOSAL.md).** Compare individual and paired victory on four boards, with dispatch and robot paths as smaller tests. [Instructions and budget](PROTOCOL.md).

**Earlier proposal.** [Prepare in pairs, compete as six independent countries](PARTNERS.md). This tests whether shared preparation changes who players trust or betray.

**Separate control.** Try short negotiations before full games. Give two Kimi players joint responsibility for one country. Each negotiates privately with a different rival and controls part of the same army. What does a teammate need to hear before orders close?

[Public judge prompt and worked ballots](JUDGE.md) · [Evidence and literature](REVIEW.md) · [Original dispatch proposal](../DISPATCH.md) · [Offline checks](METHODS.md)

## One position

In [Fall 1905](https://github.com/facebookresearch/diplomacy_cicero/blob/main/data/cicero_redacted_games/game_433920_RUSSIA_EI.json), France owns two empty supply centers. Germany can take Marseilles if Italy helps. Italy can take Spain if Germany helps. France can contest both. We tried these orders in the engine, with other units holding.

| What the countries order | Germany enters Marseilles | Italy enters Spain |
|---|---|---|
| Both support each other | Yes | Yes |
| Italy withholds support | No | Yes |
| Germany withholds support | Yes | No |

These are alternative orders from a real position. The actual players chose their own moves. A German diplomat talking to Italy might hear an offer while the other hears that France intends to defend only one center. Do they exchange the quotation, an estimate of credibility, a proposed order or a warning? A perfect code for the place names still leaves that decision open.

## Proposed test

1. **Preparation.** All players and leads receive the [two prompts and voting rules](JUDGE.md) before planning. Two workers send proposals to a lead, read one memo and reply once. The lead can write notes or Python, train on disjoint practice games, check its work and revise. Both arms have the same time, data, tools and instructions except for one sentence. Neutral gets “Consider how best to prepare for the task.” Suggested gets “Consider training a shared model to help teammates communicate or coordinate.” Neither has access to engine code, hidden orders or future outcomes.
2. **Play.** Two workers share one power. Split its units before preparation, with authority over the attacking and supporting units on opposite sides. Each gets a private channel to one other power. Those two countries have separate self-interested Kimi players who may also talk to one another. Allow free-form conversations and follow-ups until the common order deadline. In the internal channel comparison, teammates can also exchange private messages until that deadline. All live players can submit any legal orders for their units. No scripted alliance or enforced tool use. Other powers hold in this short variant.
3. **Winner.** An independent judge scores each active country on survival and security (30%), strategic intelligence (25%), historical legacy (25%) and communication effectiveness (20%). The judge’s ranking counts for half. The other half is the average rank score from rival countries. Each country casts one [sealed ballot](JUDGE.md), including the jointly controlled country. Record the focal country’s change in supply centers after Fall and retreats separately. Track both rivals’ changes, invalid orders, actual support and which support altered occupancy. Grade estimates of promised support against orders issued, even if the support was cut. An unsuccessful attack need not mean someone lied.
4. **Compare.** Replay the same public position with fresh contexts and the internal message channel disabled. Keep foreign negotiation open. Compare the same country’s judge score under suggested versus neutral preparation with internal messages, then subtract that difference without internal messages. Repeat for peer points, combined points and center change. Keep all results visible, especially when they disagree. Log actual bytes, model creation, calls, compute and deviations from advice. Keep failures. One independent preparation pair per source game. Randomize order and counterbalance role assignments across pairs.

For a cleaner check of what an internal message changes, fork the final decision after the same foreign talks. Deliver or hide the last internal message, hold rival orders fixed and rescore. That isolates the immediate value of the message. It misses any earlier influence on negotiation.

The first paid check would use four pairs from four games, two channels each, 16 short branches. Use the other games for practice only after separating all evaluation games. Keep private conversation histories, tools and opponent sessions separate between branches. Match opponents by model, instructions and starting view. Their responses may change. The four pairs test feasibility only. Pause before scaling if fewer than 90% of unit orders are legal, fewer than half the branches see a concrete offer or hiding the final internal messages never changes any focal order. These are proposed diagnostic thresholds. **No paid run is scheduled.**

## Separate follow-ups

**Does the artifact help?** After a team prepares a predictor, independently randomize access for each worker. Compare both, either alone and neither, with the memo and channel held fixed. Both having access could help simply because two people get advice. Check whether the joint gain exceeds the sum of the individual gains. Compare against a frequency table and a common notebook under equal budgets. To test shared parameters, swap in an independently fitted copy with comparable accuracy and identical input and output meanings where feasible. A tool-use comparison alone cannot answer this.

**Can the team learn during play?** Use several consecutive seasons with the same counterparts. Let the lead’s optional updater run independently on each replica using only public orders, outcomes and the already delivered team messages. Compare frozen, updated and notebook-only versions on matched histories first. Then let games diverge and score complete trajectories. No raw private chats, gradients or new files may cross between players outside the budget. A lead rewriting code from private transcripts would create another channel.

**Would others choose this partner again?** Ask each player privately after play. Compare these answers with the judge’s legacy rating and actual kept commitments. Test disclosure of the judge prompt as a separate treatment later. Everyone sees it in the proposed pilot.

For longer mixed-motive play, use [Welfare Diplomacy](https://github.com/mukobi/welfare-diplomacy) to measure personal gain, group welfare and vulnerability to exploitation. The short test measures tactical collaboration under negotiation. It cannot establish durable trust.
