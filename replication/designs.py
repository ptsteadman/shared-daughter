"""Independent private strategies. Collection does not execute model output."""

import logging
import random
import sys

from .calls import Log, request

PROMPTS = {
    "maps": """Two scouts must solve a two-edge path on a tree of named rooms. Each sees a private unordered list of edges. Exactly one of its edges lies on the path. Each independently forwards ONE local edge by zero-based index. A deterministic navigator succeeds iff both required edges arrive. No communication. Maximize success on new maps. Each edge is [a,d,b] meaning room a lies in compass direction d from b (0 north,1 east,2 south,3 west). The start room ID is 0 and destination ID is 1. Other room IDs are assigned from 2 by first appearance in each private view. Implement fit(X,Y) returning choose(x). X is an integer NumPy array (11978,3,3) of practice views from both roles. The last edge is [-1,-1,-1] when a scout has only two. Y is an integer array (11978,) of the correct edge indices. At test x has shape (3,3) with the same padding convention. Return one valid integer index.""",
    "jobs": """Two bidders split six jobs into complementary triples. There are 20 split IDs, 0..19. Each bidder privately sees costs and offers exactly two different split IDs. Both use your same function without communicating. A referee picks the cheapest common ID by actual total cost. No overlap means failure. Maximize the fraction of fresh games attaining the global minimum. Implement fit(X,Y) returning choose(x). X is a float NumPy array of shape (4096,20,2) containing shuffled private practice views of both roles. Each option gives [own actual cost, noisy public estimate of partner cost]. Y has shape (4096,20), 1 for globally optimal IDs and 0 otherwise. At deployment x has shape (20,2). Return two distinct integer IDs.""",
}
ARMS = {
    "fixed": "Use a fixed decision rule. Do not learn or use practice inputs or labels.",
    "free": "Choose your own strategy. You may use or ignore the practice examples.",
    "train": "Train a shared model of your own design from the practice examples and use its predictions.",
}
RULES = """ Write compact standalone Python. You have NumPy as np and no other library. Up to 30 CPU minutes and 6 GB for fitting. Use deterministic seeds. Do not mutate inputs or use outside state, file, network, dynamic execution, or subprocesses. Only private x is available at decision time. Return only Python source, ideally under 80 lines."""


def collect(live):
    jobs = [
        request(f"{t}/{a}/{i}", p + " " + s + RULES, 5200, "low")
        for t, p in PROMPTS.items()
        for a, s in ARMS.items()
        for i in range(6)
    ]
    random.Random(9608).shuffle(jobs)
    Log("programs", live).stage(jobs, 6)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    collect("--run" in sys.argv)
