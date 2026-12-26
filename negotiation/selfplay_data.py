"""Reconstruct an auditable release from local same-model subscription logs."""

import argparse
import hashlib
import json
from pathlib import Path

from diplomacy import Game

from .press_data import opportunities
from .rehearse import compact, json_load
from .selfplay import LIMIT, ORDER, RULES, play, setup
from .subscription import MODEL, Sessions

HERE = Path(__file__).resolve().parents[1] / "docs" / "selfplay"
SOURCE = "selfplay"


def rows(episode):
    phase = {**episode["state"], "orders": episode["orders"], "mail": episode["mail"]}
    for r in opportunities(Game(), [phase], SOURCE):
        yield {
            **r,
            "episode": episode["episode"],
            "requested_model": episode["requested_model"],
        }


def audit_prompts(api, episode):
    """Check each logged role against its own menu and independently reconstructed inbox."""
    key = episode["episode"]
    seen = []
    _, menus = setup(episode["state"])
    for p, menu in menus.items():
        stages = ["r1", "r2", "orders"]
        if p in episode["repairs"]:
            stages.append("repair")
        for stage in stages:
            record = json_load(api.folder, key + stage + p)
            if record["requested_model"] != MODEL or not record["prompt"].startswith(
                api.header + RULES
            ):
                raise ValueError("Inconsistent role settings")
            seen.append(record["session"])
            public, suffix = json.JSONDecoder().raw_decode(
                record["prompt"][len(api.header + RULES) :]
            )
            if public != {
                "board": episode["state"],
                "country": p,
                "players": list(menus),
                "legal": menu,
            }:
                raise ValueError("Invalid public context")
            text = record["prompt"][len(api.header + RULES) + suffix :]
            press = stage in ("r1", "r2")
            mark = " Your earlier correspondence " if press else " Your correspondence "
            if not text.startswith(mark):
                raise ValueError("Missing player inbox")
            inbox, end = json.JSONDecoder().raw_decode(text[len(mark) :])
            rounds = {"r1": 0, "r2": 1, "orders": 2, "repair": 2}
            expected = [
                m
                for m in episode["mail"]
                if m[0] <= rounds[stage] and (m[1] == p or m[2] == p)
            ]
            if inbox != expected:
                raise ValueError("Undelivered or premature letter")
            if stage == "orders" and text[len(mark) + end :] != " " + ORDER:
                raise ValueError("Unexpected material in order prompt")
    return seen


def changed(state, orders, remove=None):
    game, _ = setup(state)
    for p, actions in orders.items():
        game.set_orders(
            p,
            [" ".join(a.split()[:2]) + " H" if a == remove else a for a in actions],
            expand=False,
        )
    if game.error:
        raise ValueError(game.error)
    game.process()
    return {p: sorted(us) for p, us in game.get_state()["units"].items()}


def check(episode, examples):
    """Independently label support by the province occupied before movement."""
    state, orders = episode["state"], episode["orders"]
    after = changed(state, orders)
    if after != {p: sorted(us) for p, us in episode["after_movement"].items()}:
        raise ValueError("Adjudication mismatch")
    owners = {
        u.split()[1].split("/")[0]: p for p, us in state["units"].items() for u in us
    }
    expected = set()
    changes = []
    for sender, actions in orders.items():
        for action in actions:
            words = action.split()
            if words[2] != "S":
                continue
            recipient = owners[words[4].split("/")[0]]
            if recipient == sender:
                continue
            expected.add((recipient, sender))
            without = changed(state, orders, action)
            changes.append(
                {
                    "sender": sender,
                    "recipient": recipient,
                    "support": action,
                    "recipient_units_changed": after[recipient] != without[recipient],
                }
            )
    actual = {
        (r["view"]["country"], r["view"]["other"]) for r in examples if r["supported"]
    }
    if expected != actual:
        raise ValueError("Mismatch between legal menus and issued supports")
    return {
        "episode": episode["episode"],
        "split": episode["split"],
        "screened": episode["screened"],
        "letters": len(episode["mail"]),
        "orders": sum(map(len, orders.values())),
        "repaired_seats": len(episode["repairs"]),
        "eligible": len(examples),
        "positive": len(actual),
        "cross_country_orders": changes,
    }


def write_lines(path, items):
    path.write_text("".join(compact(r) + "\n" for r in items))


def export(folder, dest):
    api = Sessions(folder, model=MODEL, limit=LIMIT)
    manifest = json.loads((folder / "boards.txt").read_text())
    episodes = [
        json.loads(line)
        for line in (folder / "episodes.jsonl").read_text().splitlines()
    ]
    if len(episodes) != 6 or len({compact(e["state"]["units"]) for e in episodes}) != 6:
        raise ValueError("Need six distinct boards")
    groups = {"train": [], "dev": []}
    stats = []
    sessions = []
    for i, (b, e) in enumerate(zip(manifest, episodes, strict=True)):
        if b["split"] != ("train" if i < 4 else "dev"):
            raise ValueError("Split changed")
        if play(api, b, b["episode"]) != e:
            raise ValueError("Cached play and release disagree")
        sessions.extend(audit_prompts(api, e))
        examples = list(rows(e))
        stats.append(check(e, examples))
        groups[e["split"]].extend(examples)
    if len(sessions) != len(list(folder.glob("fall*.json"))):
        raise ValueError("Unaccounted role outputs")
    if len(sessions) != len(set(sessions)):
        raise ValueError("Repeated session")
    dest.mkdir(parents=True, exist_ok=True)
    write_lines(dest / "episodes.jsonl", episodes)
    for split, items in groups.items():
        write_lines(dest / (split + ".jsonl"), items)
    summary = {
        "requested_model": MODEL,
        "sessions": len(sessions),
        "calls_reserved": len((folder / "calls.txt").read_text().splitlines()),
        "boards": stats,
        "sha256": {
            name: hashlib.sha256((dest / name).read_bytes()).hexdigest()
            for name in ("episodes.jsonl", "train.jsonl", "dev.jsonl")
        },
    }
    (dest / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


def training(folder=HERE):
    summary = json.loads((folder / "summary.json").read_text())
    raw = (folder / "train.jsonl").read_bytes()
    if hashlib.sha256(raw).hexdigest() != summary["sha256"]["train.jsonl"]:
        raise ValueError("Modified training cases")
    allowed = {b["episode"] for b in summary["boards"] if b["split"] == "train"}
    blocked = {b["episode"] for b in summary["boards"] if b["split"] == "dev"}
    data = [json.loads(line) for line in raw.splitlines()]
    if (
        not allowed
        or allowed & blocked
        or {r["episode"] for r in data} != allowed
        or any(r["requested_model"] != MODEL or r["source"] != SOURCE for r in data)
    ):
        raise ValueError("Unexpected model, source or split")
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    print(json.dumps(export(args.logs, args.dest), indent=2))
