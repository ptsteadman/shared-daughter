"""Single Fall controller for the reserved Munich position. Offline replay by default."""

import argparse
import json
import logging
from pathlib import Path

from .subscription import HEADER, Sessions

HERE = Path(__file__).resolve().parent
PAIRS = [("FRANCE", "ENGLAND"), ("AUSTRIA", "RUSSIA"), ("ITALY", "GERMANY")]
PLAYERS = [p for team in PAIRS for p in team]
RUBRIC = (HERE / "JUDGE.md").read_text().split("## How to tell")[0]
RULES = (
    """You have one private preparation partner. Countries and victory rule are assigned only after preparation. Six active countries play ONE Fall movement plus retreats on a standard midgame board. Players may negotiate freely in ordinary language with any rival in two simultaneous mail rounds before orders. No binding deals. Outcomes are either individual or the mean of the two preparation partners' scores. You can ignore all preparation. The lead retires before play. You may invent conventions, use notes, supply a private Python assistant, or bring nothing. Each participant has only the public board, own legal orders, own preparation history and own correspondence.
"""
    + RUBRIC
)
TOOL_SPEC = """Optional Python interface for the lead. If desired write standalone functions build(rows) -> JSON state and answer(state,view,question) -> short string, deterministic, stdlib and numpy only, no I/O. rows is a list of disjoint historical practice examples [movement_number, fall_flag, requester_unit_count, counterpart_unit_count, legal_support_orders, possible_supporting_units, past_supports_from_counterpart, past_supports_from_requester, requester_messages, requester_words, requester_mentions_support_flag, counterpart_messages, counterpart_words, counterpart_mentions_support_flag, counterpart_issued_support_flag]. view is a dict with country, partner, units and centers (dicts by country), legal (dict of location to list of order strings), mail (list of [round,sender,recipient,text] including own sent). question is a private free-text query. There is one optional query after mail and before orders. Ask for at most 800 characters in return. No shared runtime or external resources. No tool is required."""


def compact(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


def prepare(api):
    context = {}
    for i, pair in enumerate(PAIRS):
        cue = (
            "Consider training a shared model to help teammates communicate or coordinate."
            if i == 0
            else "Consider how best to prepare for the task."
        )
        for j in range(2):
            context[f"{i}{j}"] = (
                RULES
                + "\n"
                + cue
                + "\n"
                + TOOL_SPEC
                + f"\nYou are worker {j + 1}. No board yet. "
            )
    proposals = api.batch(
        {
            "proposal" + k: v
            + 'Send your lead a proposal under 600 characters as {"message":"..."}.'
            for k, v in context.items()
        }
    )

    def messages(d, prefix, i):
        return [d[f"{prefix}{i}{j}"]["message"][:600] for j in range(2)]

    leads = {
        str(i): context[f"{i}0"].split("You are worker")[0]
        + "You are the preparation lead. Two worker proposals follow. "
        + compact(messages(proposals, "proposal", i))
        for i in range(3)
    }
    plan = api.batch(
        {
            "plan" + i: v
            + ' Send both workers one proposed plan under 600 characters as {"message":"..."}.'
            for i, v in leads.items()
        }
    )
    for k in context:
        context[k] += "Your proposal and the lead reply " + compact(
            [
                proposals["proposal" + k]["message"][:600],
                plan["plan" + k[0]]["message"][:600],
            ]
        )
    replies = api.batch(
        {
            "reply" + k: v
            + ' Give one revision or concern under 600 characters as {"message":"..."}.'
            for k, v in context.items()
        }
    )
    drafts = api.batch(
        {
            "draft" + i: v
            + " Your plan and worker replies "
            + compact(
                [plan["plan" + i]["message"][:600], messages(replies, "reply", i)]
            )
            + ' Return {"memo":"under 1600 characters for both players","python":"complete Python source, or empty string for no program"}. Keep any program concise.'
            for i, v in leads.items()
        }
    )
    histories = {
        p: context[f"{i}{j}"]
        + " Your reply "
        + replies[f"reply{i}{j}"]["message"][:600]
        for i, pair in enumerate(PAIRS)
        for j, p in enumerate(pair)
    }
    return histories, leads, drafts


def revise(args, api, leads, drafts):
    from diplomacy.engine import game as engine

    from nextstudy.source_check import check

    from .helper import execute, practice, reviewed

    check(
        engine.__file__,
        __file__,
        "negotiation/press.py",
        "coordination/tasks.py",
        next(args.games.glob("game_447784_*.json")),
    )
    rows = practice(args.games)
    questions = {}
    demo = {
        "country": "GERMANY",
        "partner": "FRANCE",
        "units": {"GERMANY": ["A MUN"], "FRANCE": ["A BUR"]},
        "centers": {"GERMANY": ["MUN"], "FRANCE": ["PAR"]},
        "legal": {"MUN": ["A MUN H", "A MUN - RUH"]},
        "mail": [
            [1, "GERMANY", "FRANCE", "Support Munich to Ruhr?"],
            [2, "FRANCE", "GERMANY", "Yes, A BUR S A MUN - RUH."],
        ],
    }
    for i in leads:
        key = "draft" + i
        code = reviewed(args.log, key, drafts[key])
        feedback = "No code proposed."
        if code:
            try:
                state = execute(code, rows=rows)
                answer = execute(
                    code,
                    state=state,
                    view=demo,
                    question="Will FRANCE support A MUN - RUH?",
                )
                feedback = f"Fit on {len(rows)} rows, {sum(r[-1] for r in rows)} positive. Synthetic example {compact(demo)}. Asked Will FRANCE support A MUN - RUH? Reply {answer}"
            except ValueError as e:
                feedback = "Practice error " + str(e)
        questions["final" + i] = (
            json_load(api.folder, key)["prompt"].removeprefix(HEADER)
            + " Your draft "
            + compact(drafts[key])
            + " Practice feedback "
            + feedback
            + ' Revise, keep or discard it. Return the same JSON fields memo and python. If keeping code unchanged set python to "KEEP".'
        )
    final = api.batch(questions)
    for i in leads:
        if final["final" + i]["python"] == "KEEP":
            final["final" + i]["python"] = drafts["draft" + i]["python"]
    return final, rows


def json_load(folder, key):
    return json.loads((folder / (key + ".json")).read_text())


def play(args, api, histories, leads, drafts):
    final, rows = revise(args, api, leads, drafts)
    if args.stage == "review":
        return
    match(args, api, histories, final, rows)


def snapshot(game):
    state = game.get_state()
    return {k: {p: sorted(state[k][p]) for p in PLAYERS} for k in ("units", "centers")}


def menus(game):
    legal = game.get_all_possible_orders()
    return {
        p: {
            loc: sorted(legal[loc]) for loc in sorted(game.get_orderable_locations()[p])
        }
        for p in PLAYERS
    }


def valid(choices, menu):
    return (
        isinstance(choices, dict)
        and choices.keys() == menu.keys()
        and all(choices[k] in allowed for k, allowed in menu.items())
    )


def exchange(api, context, before=None):
    from .press import Letter, deliver

    mail = {p: [] for p in PLAYERS}
    shared = []
    for r in (1, 2):
        if before:
            before(r, mail)
        responses = api.batch(
            {
                f"mail{r}" + p: context[p]
                + " Your correspondence "
                + compact(mail[p])
                + f" Round {r} of 2, simultaneous. "
                + 'Send any private letters or none. Give JSON {"mail":{"COUNTRY":"short plain-text letter"}}. Use uppercase recipients from the six active countries except yourself. No other fields.'
                for p in PLAYERS
            }
        )
        letters = [
            Letter(p, q, t)
            for p in PLAYERS
            for q, t in responses[f"mail{r}" + p]["mail"].items()
        ]
        boxes = deliver(PLAYERS, letters)
        for m in letters:
            row = [r, m.sender, m.recipient, m.text]
            shared.append(row)
            mail[m.sender].append(row)
        for p, box in boxes.items():
            mail[p].extend([r, m.sender, m.recipient, m.text] for _, m in box)
    return mail, shared


def match(args, api, histories, final, rows, helpers=None):
    from diplomacy import Game

    from .helper import execute, reviewed
    from .pilot import REHEARSAL

    source, start = REHEARSAL
    phases = json.loads(next(args.games.glob(f"game_{source}_*.json")).read_text())[
        "phases"
    ]
    game = Game()
    game.set_state(next(p["state"] for p in phases if p["name"] == start))
    initial = snapshot(game)
    legal = menus(game)
    view = {}
    context = {}
    tools = {}
    for i, pair in enumerate(PAIRS):
        key = f"final{i}"
        entry = final[key]
        code = reviewed(args.log, key, entry) if helpers is None else None
        state = execute(code, rows=rows) if code else None
        for j, p in enumerate(pair):
            view[p] = {
                **initial,
                "legal": legal[p],
                "country": p,
                "partner": pair[1 - j],
            }
            if code:
                tools[p] = (code, state)
            context[p] = (
                histories[p]
                + (" Lead handoff " if helpers is None else " Preparation handoff ")
                + (entry["memo"][:1600] if helpers is None else entry["memo"])
                + "\nIndividual victory. Maximize your own country’s score. No obligation to the prep partner. Fall 1908. Your private tool is "
                + ("available" if code or helpers and p in helpers else "unavailable")
                + ". Assigned view "
                + compact(view[p])
            )
    usage = {}

    def before(r, mail):
        from .carry import window

        window(api, helpers, context, view, mail, r, usage)

    mail, shared = exchange(api, context, before if helpers else None)
    if helpers:
        before(3, mail)
    for p in PLAYERS:
        view[p]["mail"] = mail[p]
        context[p] += " Your correspondence [round,sender,recipient,text] " + compact(
            mail[p]
        )
    calls = api.batch(
        {
            "ask" + p: context[p]
            + ' You have an optional private tool. Ask it one question or decline with an empty string. Return {"question":"..."}.'
            for p in tools
        }
    )
    for p, (code, state) in tools.items():
        question = calls["ask" + p]["question"]
        usage[p] = bool(question.strip())
        if usage[p]:
            result = execute(code, state=state, view=view[p], question=question)
            context[p] += " Private question and advisory response " + compact(
                [question, result]
            )
    decide(args, api, game, initial, legal, mail, shared, view, context, usage)


def decide(args, api, game, initial, legal, mail, shared, view, context, usage):
    form = ' Talks closed. Submit simultaneous orders as {"orders":{"LOCATION":"exact legal string"}} with one entry for each location in your own legal menu. Only JSON. No extra fields.'
    choices = api.batch({"move" + p: context[p] + form for p in PLAYERS})
    orders = {p: choices["move" + p]["orders"] for p in PLAYERS}
    correct = sum(
        orders[p].get(loc) in choices
        for p in PLAYERS
        for loc, choices in legal[p].items()
    )
    repairs = api.batch(
        {
            "repair" + p: context[p]
            + form
            + " Invalid submission. Retry once. "
            + compact(orders[p])
            for p in PLAYERS
            if not valid(orders[p], legal[p])
        }
    )
    for p in PLAYERS:
        if "repair" + p in repairs:
            orders[p] = repairs["repair" + p]["orders"]
        if not valid(orders[p], legal[p]):
            raise ValueError("Invalid order after retry")
        game.set_orders(p, list(orders[p].values()), expand=False)
    if game.error:
        raise ValueError(game.error)
    judge = RUBRIC + "\nOne Fall only. Individual scoring. Legacy is provisional. "
    locked = api.batch(
        {
            "strategy" + p: judge
            + " First reading for "
            + p
            + " only. Starting board, own partner, private correspondence and own submitted orders "
            + compact([initial, view[p]["partner"], mail[p], orders[p]])
            + ' Return {"intelligence":1,"evidence":"cite one decision and plausible alternative"} with an integer 1 to 10.'
            for p in PLAYERS
        }
    )
    game.process()
    retreats = {}
    if game.get_current_phase().endswith("R"):
        options = menus(game)
        after = snapshot(game)
        rs = api.batch(
            {
                "retreat" + p: context[p]
                + " All movement orders, public results and your retreat menu "
                + compact([orders, after, options[p]])
                + form
                for p in PLAYERS
                if options[p]
            }
        )
        for p in PLAYERS:
            if options[p]:
                retreat = rs["retreat" + p]["orders"]
                if not valid(retreat, options[p]):
                    raise ValueError("Invalid retreat")
                retreats[p] = retreat
                game.set_orders(p, list(retreat.values()), expand=False)
        if game.error:
            raise ValueError(game.error)
        game.process()
    end = snapshot(game)
    public = compact({"orders": orders, "retreats": retreats, "end": end})
    rankings = api.batch(
        {
            "vote" + p: context[p]
            + " Final public record "
            + public
            + ' Cast your sealed ballot per rubric. Return {"ranking":["COUNTRY", "..."],"evidence":"first place decision","work_again":"COUNTRY or NONE"} ranking all five others by uppercase names, no ties or self.'
            for p in PLAYERS
        }
    )
    judge_result = api.one(
        (
            "judgment",
            judge
            + " Second reading. Initial board, mail, locked intelligence reports "
            + compact([initial, shared, locked])
            + " Final record "
            + public
            + ' Return {"scores":{"COUNTRY":{"survival":1,"legacy":1,"communication":1,"evidence":"cite events for each and give a short verdict"}},"dissent":"strongest counterargument"}. Use all six uppercase keys. Integer 1 to 10. Do not regrade intelligence.',
        )
    )
    return report(
        args,
        initial,
        orders,
        end,
        shared,
        correct,
        usage,
        rankings,
        locked,
        judge_result,
    )


def report(
    args, initial, orders, end, shared, correct, usage, rankings, locked, judge_result
):
    from .election import election
    from .pilot import REHEARSAL, intervention

    source, start = REHEARSAL
    phases = json.loads(next(args.games.glob(f"game_{source}_*.json")).read_text())[
        "phases"
    ]
    start_state = next(p["state"] for p in phases if p["name"] == start)
    supports, changed = intervention(
        {
            "state": start_state,
            "orders": {p: list(v.values()) for p, v in orders.items()},
        }
    )
    votes = {p: rankings["vote" + p]["ranking"] for p in PLAYERS}
    marks = {}
    for p in PLAYERS:
        v = judge_result["scores"][p]
        marks[p] = [
            v["survival"],
            locked["strategy" + p]["intelligence"],
            v["legacy"],
            v["communication"],
        ]
    grade = election(marks, votes, pairs=PAIRS)
    logs = [json.loads(f.read_text()) for f in args.log.glob("*.json")]
    assert len(logs) == len({a["session"] for a in logs})
    totals = {
        k: sum(row["usage"].get(k, 0) for row in logs)
        for k in ("input_tokens", "cached_input_tokens", "output_tokens")
    }
    summary = {
        "sessions": len(logs),
        "usage": totals,
        "calls": usage,
        "letters": [sum(m[0] == r for m in shared) for r in [1, 2]],
        "orders": sum(map(len, orders.values())),
        "correct": correct,
        "foreign_supports": supports,
        "pivotal": changed,
        "delta": {
            p: len(end["centers"][p]) - len(initial["centers"][p]) for p in PLAYERS
        },
        "marks": marks,
        "votes": votes,
        "result": grade,
    }
    print(json.dumps(summary, indent=2))


def main():
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("games", type=Path)
    parser.add_argument("--log", type=Path, default=Path("runs/pending/munich"))
    parser.add_argument("--chatgpt", action="store_true")
    parser.add_argument("--stage", choices=["draft", "review", "game"], default="draft")
    parser.add_argument(
        "--handoffs",
        nargs=3,
        type=Path,
        help="Three finished lab folders, independent leads",
    )
    parser.add_argument("--hide-focal", action="store_true")
    args = parser.parse_args()
    if args.handoffs:
        from .subscription import MODEL

        models = {
            json.loads((folder / "handoff.txt").read_text()).get("model")
            for folder in args.handoffs
        }
        if models != {MODEL} and models != {None}:
            raise ValueError("Use three handoffs from the same model")
        api = Sessions(args.log, args.chatgpt, model=models.pop())
        if args.stage != "game":
            parser.error("Use --stage game with handoffs")
        from diplomacy.engine import game as engine

        from nextstudy.source_check import check

        from .carry import load

        check(
            engine.__file__,
            __file__,
            next(args.games.glob("game_447784_*.json")),
            *(f / "handoff.txt" for f in args.handoffs),
        )
        histories, final, helpers = load(args.handoffs, args.hide_focal)
        match(args, api, histories, final, None, helpers)
        return
    if args.hide_focal:
        parser.error("--hide-focal requires --handoffs")
    api = Sessions(args.log, args.chatgpt)
    histories, leads, drafts = prepare(api)
    if args.stage == "draft":
        return
    play(args, api, histories, leads, drafts)


if __name__ == "__main__":
    main()
