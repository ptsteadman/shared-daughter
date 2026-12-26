"""Same-model Fall negotiations. Public positions only, simultaneous letters and orders."""

import argparse
import json
import logging
import sqlite3
import zlib
from contextlib import closing
from pathlib import Path

from diplomacy import Game

from .partners import options, resolve
from .press import Letter, deliver
from .rehearse import compact, json_load, valid
from .subscription import MODEL, Sessions

LOG = logging.getLogger(__name__)
LIMIT = 120
RULES = """Play your assigned country in a standard Diplomacy midgame. We record one Fall movement phase. Play as though the game continues. Maximize your own chances of eventual victory, considering centers, survival, alliances and future leverage. You may bargain privately, coordinate, bluff, break promises, or stay silent. You have no previous agreements. There are two simultaneous rounds of mail followed by simultaneous orders. Only sender and recipient see each letter. Your orders remain your own choice. Do not discuss the experiment. Board and your legal orders follow. """
ORDER = """Mail has closed. Choose exactly one order per unit, copied verbatim from your legal menu. Give only JSON {"orders":{"LOCATION":"exact order string"}} using every menu key."""


def select(path, offset=0):
    """One board per original game. Never use historical mail, orders or results in selection."""
    found = []
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("SELECT source FROM provenance").fetchall() != [("dipnet",)]:
            raise ValueError("Expected DipNet archive")
        # Use the far end of the training partition, away from existing practice samples.
        for (blob,) in db.execute(
            "SELECT phases FROM games WHERE opening >= 'e' ORDER BY opening DESC"
        ):
            screened = len(found) % 2 == 1
            for phase in json.loads(zlib.decompress(blob)):
                if not (phase["name"].startswith("F") and phase["name"] > "F1902M"):
                    continue
                sizes = [len(us) for us in phase["units"].values() if us]
                if len(sizes) != 6 or min(sizes) < 2 or max(sizes) > 10:
                    continue
                state = {k: phase[k] for k in ("name", "units", "centers")}
                if screened:
                    public = {"state": state}
                    if not any(resolve(public, line) for line in options(public)):
                        continue
                found.append({"state": state, "screened": screened})
                break
            if len(found) == offset + 6:
                return found[offset:]
    raise ValueError("Not enough distinct positions")


def setup(state):
    game = Game()
    game.set_state(state)
    legal = game.get_all_possible_orders()
    players = sorted(p for p, us in state["units"].items() if us)
    menus = {
        p: {
            loc: sorted(legal[loc]) for loc in sorted(game.get_orderable_locations()[p])
        }
        for p in players
    }
    return game, menus


def private(mail, player):
    return [m for m in mail if player in m[1:3]]


def play(api, board, key):
    game, menus = setup(board["state"])
    players = list(menus)
    contexts = {
        p: RULES
        + compact(
            {
                "country": p,
                "players": players,
                "board": board["state"],
                "legal": menus[p],
            }
        )
        for p in players
    }
    mail = []
    for r in (1, 2):
        prompts = {
            f"{key}r{r}{p}": contexts[p]
            + " Your earlier correspondence "
            + compact(private(mail, p))
            + f" Round {r} of 2. "
            + 'Send private letters to any active opponents or none. Use uppercase countries. Return only {"mail":{"COUNTRY":"short letter"}} or {"mail":{}}.'
            for p in players
        }
        replies = api.batch(prompts)
        letters = [
            Letter(p, q, t)
            for p in players
            for q, t in replies[f"{key}r{r}{p}"]["mail"].items()
        ]
        deliver(players, letters)
        mail.extend([r, l.sender, l.recipient, l.text] for l in letters)
    prompts = {
        p: contexts[p]
        + " Your correspondence "
        + compact(private(mail, p))
        + " "
        + ORDER
        for p in players
    }
    replies = api.batch({key + "orders" + p: text for p, text in prompts.items()})
    choices = {p: replies[key + "orders" + p]["orders"] for p in players}
    bad = [p for p in players if not valid(choices[p], menus[p])]
    if bad:
        corrections = api.batch(
            {
                key + "repair" + p: prompts[p]
                + " Your first attempt "
                + compact(choices[p])
                + " was invalid. Correct it."
                for p in bad
            }
        )
        for p in bad:
            choices[p] = corrections[key + "repair" + p]["orders"]
    orders = {}
    for p in players:
        if not valid(choices[p], menus[p]):
            raise ValueError(f"Invalid orders {key} {p}")
        orders[p] = [choices[p][loc] for loc in sorted(menus[p])]
        game.set_orders(p, orders[p], expand=False)
    if game.error:
        raise ValueError(game.error)
    game.process()
    return {
        **board,
        "mail": mail,
        "orders": orders,
        "repairs": bad,
        "after_movement": game.get_state()["units"],
        "requested_model": api.model,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("db", type=Path)
    parser.add_argument("--root", type=Path, default=Path("runs/pending/selfplay-01"))
    parser.add_argument("--chatgpt", action="store_true")
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    if args.offset < 0 or args.offset % 6:
        parser.error("Use blocks of six")
    boards = select(args.db, args.offset)
    for i, b in enumerate(boards):
        b["episode"] = f"fall{args.offset + i:03d}"
        b["split"] = "train" if i < 4 else "dev"
    if args.preview:
        for b in boards:
            _, menus = setup(b["state"])
            print(
                b["episode"],
                b["split"],
                b["screened"],
                b["state"]["name"],
                {p: len(v) for p, v in menus.items()},
            )
        return
    api = Sessions(args.root, args.chatgpt, model=MODEL, limit=LIMIT)
    manifest = args.root / "boards.txt"
    if manifest.exists() and manifest.read_text() != compact(boards):
        raise ValueError("Board manifest changed")
    manifest.write_text(compact(boards))
    episodes = []
    for b in boards:
        key = b["episode"]
        for attempt in range(3):
            try:
                result = play(api, b, key)
                break
            except json.JSONDecodeError:
                if not args.chatgpt or attempt == 2:
                    raise
                LOG.warning("Malformed JSON in %s. Retry only missing responses.", key)
        episodes.append(result)
        LOG.info(
            "%s %s letters, %s repairs",
            key,
            len(result["mail"]),
            len(result["repairs"]),
        )
    logs = [json_load(api.folder, p.stem) for p in api.folder.glob("fall*.json")]
    if len({x["session"] for x in logs}) != len(logs) or any(
        x["requested_model"] != MODEL for x in logs
    ):
        raise ValueError("Session reuse or model mismatch")
    (api.folder / "episodes.jsonl").write_text(
        "".join(compact(e) + "\n" for e in episodes)
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
