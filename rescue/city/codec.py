"""Offline protocol checks. The bounded editor only accepts named choices and a single example."""

import itertools
import string
import subprocess
from dataclasses import dataclass

B64 = string.ascii_uppercase + string.ascii_lowercase + string.digits + "+/"
ABC = "".join(map(chr, range(33, 127)))


# 2 categories, 7000 buildings and up to 95 distinct priority values.
@dataclass(frozen=True)
class Protocol:
    order: str = "KSP"
    alphabet: str = "printable"
    ranking: str = "nearest"

    def __post_init__(self):
        if (
            sorted(self.order) != list("KPS")
            or self.alphabet not in ("printable", "alphanumeric")
            or self.ranking not in ("nearest", "largest", "urgent")
        ):
            raise ValueError("unknown preset")

    @property
    def digits(self):
        return ABC if self.alphabet == "printable" else B64[:62]

    def encode(self, kind, site, priority):
        v = 0
        for field in self.order:
            n = {"K": "SC".index(kind), "S": site - 38000, "P": priority}[field]
            base = {"K": 2, "S": 7000, "P": 95}[field]
            if not 0 <= n < base or kind not in ("S", "C"):
                raise ValueError("outside field range")
            v = v * base + n
        out = ""
        for _ in range(4):
            v, i = divmod(v, len(self.digits))
            out = self.digits[i] + out
        assert v == 0
        return out

    def decode(self, packet):
        if len(packet) != 4:
            raise ValueError("length")
        v = 0
        for c in packet:
            v = v * len(self.digits) + self.digits.index(c)
        result = {}
        for field in reversed(self.order):
            v, result[field] = divmod(v, {"K": 2, "S": 7000, "P": 95}[field])
        if v:
            raise ValueError("range")
        return "SC"[result["K"]], 38000 + result["S"], result["P"]

    def preview(self, menu):
        if not menu:
            return ""

        def score(x):
            if self.ranking == "largest":
                return x.get("area", 0) * x.get("floors", 1)
            if self.ranking == "urgent":
                return x.get("damage", 0)
            return -x["distance_m"]

        best = max(menu, key=score)
        return self.encode(
            "C" if "HP" in best else "S",
            best["site"],
            min(94, max(0, best.get("damage", 0))),
        )


def unpack(mode, p):
    # Independent decoder for the two final agent-authored formats.
    if len(p) != 5 or any(not 32 <= ord(c) <= 126 for c in p):
        return None
    if mode == "neutral":
        a, b, c, d, e = map(ord, p)
        if p[0] not in "SR" or (a ^ b ^ c ^ d) % 94 + 33 != e or min(b, c, d) < 33:
            return None
        site = (b - 33) * 95 + c - 33
        site = 38000 + ((site - 38000) % 9025)
        if site > 44999:
            return None
        return ("S" if a == 83 else "C", site, d - 33)
    if p[0] not in "SC" or not p[-1].isdigit() or any(c not in B64 for c in p[1:4]):
        return None
    site = 38000 + sum(B64.index(c) * 64**i for i, c in enumerate(p[3:0:-1]))
    return (p[0], site, int(p[-1])) if site < 45000 else None


def frame(b):
    data = subprocess.check_output(["zstd", "-q", "-3", "--no-check", "-c"], input=b)
    assert subprocess.check_output(["zstd", "-q", "-dc"], input=data) == b
    return len(data)


if __name__ == "__main__":
    for order, alpha in itertools.product(
        itertools.permutations("KSP"), ("printable", "alphanumeric")
    ):
        codec = Protocol("".join(order), alpha)
        for item in itertools.product("SC", (38000, 38876, 44999), range(95)):
            assert codec.decode(codec.encode(*item)) == item
    print(
        "Round trips OK",
        [
            (b, frame(b))
            for b in (b"38876", b"S388767", b"search site 38876 priority 7")
        ],
    )
