import numpy as np

def choose(x):
    a = np.asarray(x)
    for i in range(a.shape[0]):
        if a[i, 0] >= 0 and (a[i, 0] < 2 or a[i, 2] < 2):
            return int(i)
    return 0

def fit(X, Y):
    return choose
