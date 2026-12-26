# Would you back the country you prepared with?

**Proposed pilot.** Six players prepare in three isolated pairs. After preparation, each player gets a different country. An independent judge chooses one country as the winner. Your former partner knows your playbook and can use it against you.

## A real choice

In [Fall 1904](https://github.com/facebookresearch/diplomacy_cicero/blob/main/data/cicero_redacted_games/game_433761_ENGLAND_AG.json), Austria can march from Serbia into Bulgaria and Turkey can march there from Constantinople. Russia’s fleet in Rumania can support either move.

| Russia orders | Who enters Bulgaria in our replay? |
|---|---|
| Hold | Neither |
| Support Austria | Austria |
| Support Turkey | Turkey |

These are alternative orders. We held the other units still for the engine check alone. In play, all six countries choose freely. No one gets told about this particular opportunity.

Of 292 Fall positions with at least six active powers in [40 redacted games](https://github.com/facebookresearch/diplomacy_cicero/tree/main/data/cicero_redacted_games), 62 had such a choice. The first qualifying examples contain only 28 distinct combinations of powers and orders. Greece alone appears 37 times. Seven of 88 six-power positions qualified, across six games. Keep the example game out of evaluation. Use four other games, with different tactical situations if available. This sample can test whether players act on the opportunity. It cannot estimate a general bias toward old partners.

## What the players hear

> You will prepare with one other player before either of you knows which country you will govern. You may share ideas, notes and Python, train on practice records, test your work or bring nothing. After preparation each of you will compete for the best historical verdict for your own country. You may honor agreements, renegotiate, change sides or act alone. You owe your preparation partner no allegiance. All countries have the same messaging rights. You may use or ignore anything you prepared.

Give every participant the [full judge prompt](JUDGE.md) up front. During preparation each pair has a private Kimi lead, two short worker exchanges, equal development time, disjoint practice and test games, and one revision. Leads retire before country assignment. The two players retain their own preparation history and private copies of the common handoff. No simulator source, test positions, shared workspace or live coordinator. Announce the identity of the former partner privately to each player. Other pairings are undisclosed.

Give each country two simultaneous negotiation rounds. It may send up to one 160-byte private message per other country per round. Silence is free. Every country submits its own legal orders. Preparation mates get no backchannel, bonus or joint victory. During this pilot weights stay frozen. Later, let each copy update locally on public events and messages that player actually received. A leak must never silently update the other copy.

## Comparisons in order

1. **Does preparation change loyalty?** Start with reliable messages and neutral preparation for everyone. Freeze the three pairs and replay each board from fresh contexts. In one assignment Russia’s former partner plays Austria. In the other, swap the Austrian and Turkish players with their respective histories and tools. Russia stays put. Randomize which assignment runs first. Estimate the average of the two changes in the chance of receiving Russian support when a country is the former partner. Count holds and alternative moves. Keep the game as the replication unit. This estimates the effect of seating the familiar partner, including changes in that partner’s play.
2. **Is it the tool or familiarity?** Fork after preparation with the same seating and team memo. Randomize optional executable access for both, one or neither member of the focal pair. Keep code out of the memo and log what players know already. Estimate the added value of access, including any benefit to a rival. Separate a later randomized training suggestion from actual voluntary use. A handwritten codebook, a learned predictor and personal familiarity can have different effects.
3. **What happens when mail is unreliable?** After the clean comparison, use independent sessions with the same advance warning in every branch. Before receiving any text, draw one first-round sender, recipient and outside observer. Fork identical outgoing mail into the three conditions below. Resume negotiations for one round. Never substitute another letter if the selected slot was empty. Use a second clean continuation to measure ordinary variation.

| Delivery | Who sees what? | Question |
|---|---|---|
| Clean | Intended recipient gets the original | What happens normally? |
| Copy | Recipient gets the original. One other country gets a labeled, exact intercept | Does a rival exploit or warn about an exposed deal? |
| Gap | Recipient sees a marked gap replacing a random contiguous quarter of the text, rounded up by Unicode code point | Does the recipient infer, ask for confirmation or abandon the deal? |

An illustrative letter reads “I’ll back Austria if Turkey leaves the Black Sea.” Losing the condition may look like an unconditional promise. The moderator only applies the drawn rule. A later experiment could change the meaning of a clause using a preregistered pair of paraphrases. Keep that separate from accidental loss. To measure caution about possible leaks, compare the clean warned group with a separate clean group promised reliable delivery.

## What counts as betrayal?

Choosing Turkey over a former prep partner in Austria is a choice of ally. Record a broken commitment only if a specific agreement was accepted, its conditions were met, it remained feasible and the promised order was omitted. Mark ambiguity or conflicting records separately. A support order that gets cut still counts as issued. Record whether the discrepancy was introduced by the channel. Do not infer intent solely from a mismatch.

The moderator records originals and every delivered version separately. For each intelligence rating the judge sees only what the player knew at decision time. For the final verdict reveal the delivery audit, with preparation labels and tool calls hidden. A player’s disclosure of a pairing can compromise blinding. Log it. Report judge scores, order changes, gains, broken agreements and peer ratings separately. A higher preference for former partners could reflect useful trust, favoritism or predictability that an opponent exploited.

## Precedents and checks

[Vote and Backseat Driver](https://www.di.fc.ul.pt/~jpn/dip/dipVars.htm) split a power’s work among multiple people. [Double Diplomacy](https://www.mellekoning.nl/diplomacy/double.html) gives each player two jointly governed powers. The [Diplomacy Judge manual, section 7.4](https://diplom.org/~njudge/docs/manual-all.htm) describes anonymous, delayed and misleadingly addressed press. The independent preparation groups, leak and gap rules above are proposed research variants.

Run `python -m negotiation.partners "$GAMES"` with the [offline data](METHODS.md) to reproduce the [position counts](partners.json). Run `python -m unittest negotiation.test_press` to check message routing. The [delivery module](press.py) supports offline branches. The live six-country integration and paid games remain pending.
