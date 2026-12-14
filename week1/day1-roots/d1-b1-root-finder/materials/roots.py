# ANCHOR: with-bisect
"""Bisection and Newton's method for f(x) = 0: the finished code of lab 1.

The workbook shows parts of this file; its tests are in test_roots.py.
"""

import numpy as np


# ANCHOR: bisect
def bisect(f, a, b, tol):
    """Halve the bracket [a, b] until its midpoint is within tol of a root.

    Returns the midpoints x_0, x_1, ..., x_n; the last is the answer. If f is
    exactly 0 at an end or a midpoint, that point is the answer at once.
    """
    fa, fb = f(a), f(b)
    if fa == 0 or fb == 0:  # an end is already a root
        return [a if fa == 0 else b]
    if np.sign(fa) == np.sign(fb):
        raise ValueError("[a, b] is not a bracket: f(a) and f(b) have the same sign")
    midpoints = []
    while True:
        x = (a + b) / 2
        midpoints.append(x)
        # Stop when the error bound is small enough, or when no number lies
        # between a and b (the closest floating point can get).
        if abs(b - a) / 2 <= tol or x in (a, b):
            return midpoints
        fx = f(x)
        if fx == 0:  # a root exactly: no need to halve further
            return midpoints
        if np.sign(fx) == np.sign(fa):  # the sign change is in [x, b]
            a, fa = x, fx
        else:  # the sign change is in [a, x]
            b = x
# ANCHOR_END: bisect
# ANCHOR_END: with-bisect


# ANCHOR: newton
def newton(f, df, x0, tol, max_steps=50):
    """Newton's method from x0, until a step is no larger than tol.

    Returns the iterates x_0, x_1, ..., x_n; the last is the answer.
    Raises an error if f'(x_n) = 0, or after max_steps steps without converging.
    A small step alone does not prove a root: lab 2's converged() also asks
    for a small residual |f(x)|, and its newton_checked() uses both.
    """
    iterates = [x0]
    for _ in range(max_steps):
        x = iterates[-1]
        slope = df(x)
        if slope == 0:
            raise ZeroDivisionError(f"f'(x) = 0 at x = {x}: the tangent is flat")
        x_next = x - f(x) / slope
        iterates.append(x_next)
        if abs(x_next - x) <= tol:
            return iterates
    raise RuntimeError(f"no convergence after {max_steps} steps")
# ANCHOR_END: newton
