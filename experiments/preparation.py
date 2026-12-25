"""Shared planning rounds. Tasks supply their wording, order and call adapter."""

from dataclasses import dataclass

ARMS = ("neutral", "suggested")
BID_HINTS = {
    "neutral": "Consider how best to prepare both players for this game.",
    "suggested": "Consider training a shared predictor to guide both players.",
}
DESIGN_INSTRUCTIONS = {
    "fixed": "Use a fixed decision rule. Do not learn or use practice inputs or labels.",
    "free": "Choose your own strategy. You may use or ignore the practice examples.",
    "train": "Train a shared model of your own design from the practice examples and use its predictions.",
}
BUILD_INSTRUCTIONS = {
    "ledger": "Coordinate through the shared task list, messages, repository and decision log. Use fixed rules only. Do not fit a predictor.",
    "optional": "Coordinate through the shared task list, messages, repository and decision log. You may also write and train a shared Python predictor of your own design. Decide whether it will help.",
}


def rotate(items, offset):
    start = offset % len(items)
    return items[start:] + items[:start]


@dataclass(frozen=True)
class Team:
    key: str
    pair: int
    # Each participant sees only this private input during independent planning.
    prompts: tuple[str, ...]

    def proposals(self, log):
        return [
            log.text(f"{self.key}/{i}")
            for i in rotate(list(range(len(self.prompts))), self.pair)
        ]


def prepare(teams, *, log, rng, request, decision, proposal_cap, decision_cap):
    """Freeze every independent proposal before allowing any coordinator calls."""
    teams = list(teams)
    if len({t.key for t in teams}) != len(teams) or any(
        len(t.prompts) < 2 for t in teams
    ):
        raise ValueError("Expected unique teams with at least two private inputs")
    proposals = [
        request(f"{t.key}/{i}", p, proposal_cap, "low")
        for t in teams
        for i, p in enumerate(t.prompts)
    ]
    rng.shuffle(proposals)
    log.stage(proposals)
    decisions = [
        request(t.key + "/lead", decision(t, t.proposals(log)), decision_cap, "low")
        for t in teams
    ]
    rng.shuffle(decisions)
    log.stage(decisions)
    return sorted(j["key"] for j in decisions)
