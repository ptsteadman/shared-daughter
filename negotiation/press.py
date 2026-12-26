"""Offline message interventions on sealed, simultaneous, one-to-one dispatches."""

import random
from dataclasses import dataclass, replace
from itertools import permutations

BUDGET = 160


@dataclass(frozen=True)
class Letter:
    sender: str
    recipient: str
    text: str


@dataclass(frozen=True)
class Plan:
    sender: str
    recipient: str
    observer: str
    offset: float


def plan(players, seed):
    """Choose a directed slot before any messages arrive. An empty slot stays empty."""
    seats = sorted(players)
    if len(set(seats)) != len(seats) or len(seats) < 3:
        raise ValueError("Need at least three distinct countries")
    rng = random.Random(seed)
    return Plan(*rng.sample(seats, 3), rng.random())


def deliver(players, letters, selected, mode):
    """Return private inboxes only. Keep originals and selection on the controller."""
    if mode not in ("clean", "copy", "gap"):
        raise ValueError("Unknown intervention")
    seats = tuple(players)
    slots = set(permutations(seats, 2))
    triple = {selected.sender, selected.recipient, selected.observer}
    if (
        len(set(seats)) != len(seats)
        or len(triple) != 3
        or not triple.issubset(seats)
        or not 0 <= selected.offset < 1
    ):
        raise ValueError("Invalid selection")
    inbox = {p: [] for p in seats}
    for m in letters:
        pair = m.sender, m.recipient
        if (
            pair not in slots
            or not m.text.strip()
            or len(m.text.encode("utf-8")) > BUDGET
        ):
            raise ValueError("Invalid or duplicate letter")
        slots.remove(pair)
        out = m
        if pair == (selected.sender, selected.recipient):
            if mode == "copy":
                inbox[selected.observer].append(("intercept", m))
            if mode == "gap":
                length = (len(m.text) + 3) // 4
                start = int(selected.offset * (len(m.text) - length + 1))
                out = replace(m, text=m.text[:start] + "[…]" + m.text[start + length :])
        inbox[m.recipient].append(("direct", out))
    return inbox
