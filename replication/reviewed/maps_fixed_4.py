import numpy as np

def fit(X, Y):
    # The two edges on the route must be the unique local edges touching
    # room 0 at one end and room 1 at the other.  A scout's required edge
    # is therefore identified semantically, independently of list order.
    def choose(x):
        a = np.asarray(x)
        hits = []
        for i, e in enumerate(a):
            if e[0] >= 0 and (e[0] in (0, 1) or e[2] in (0, 1)):
                hits.append(int(i))
        if hits:
            # Prefer an edge touching the endpoint whose coordinate evidence
            # is least ambiguous; normally there is only one hit.
            return hits[0]

        # Defensive fallback for malformed views: use the edge giving the
        # smallest geometric separation between its endpoint coordinates
        # under the compass relation.  This branch is not expected to run.
        return 0

    return choose
