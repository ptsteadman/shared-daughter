"""Deliver private dialogue in batches, optionally altering one opening letter."""

import random
from dataclasses import dataclass, replace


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


def deliver(players, letters, selected=None, mode="clean"):
    """Return private inboxes only. Keep originals and selection on the controller."""
    if mode not in ("clean", "copy", "gap"):
        raise ValueError("Unknown intervention")
    seats = tuple(players)
    if len(set(seats)) != len(seats):
        raise ValueError("Duplicate countries")
    target = None
    if mode != "clean":
        if selected is None:
            raise ValueError("Missing intervention plan")
        triple = {selected.sender, selected.recipient, selected.observer}
        if (
            len(triple) != 3
            or not triple.issubset(seats)
            or not 0 <= selected.offset < 1
        ):
            raise ValueError("Invalid selection")
        target = (selected.sender, selected.recipient)
    inbox = {p: [] for p in seats}
    for m in letters:
        pair = m.sender, m.recipient
        if (
            m.sender not in inbox
            or m.recipient not in inbox
            or m.sender == m.recipient
            or not m.text.strip()
        ):
            raise ValueError("Invalid letter")
        out = m
        if pair == target:
            target = None  # Only the first letter on this route is eligible.
            if mode == "copy":
                inbox[selected.observer].append(("intercept", m))
            if mode == "gap":
                length = (len(m.text) + 3) // 4
                start = int(selected.offset * (len(m.text) - length + 1))
                out = replace(m, text=m.text[:start] + "[…]" + m.text[start + length :])
        inbox[m.recipient].append(("direct", out))
    return inbox
