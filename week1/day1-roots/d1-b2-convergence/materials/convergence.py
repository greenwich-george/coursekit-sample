"""Measuring convergence, and stopping well: the finished code of lab 2."""

import math


# ANCHOR: orders
def orders(errors):
    """Estimates of the order p from successive errors e_0, e_1, ...:
    p_n = log(e_{n+1} / e_n) / log(e_n / e_{n-1}), for each n that has both.

    An estimate is undefined, and left out, when an error is 0 (the root was
    hit exactly) or two errors in a row are equal (the iteration stagnated,
    often at rounding level): the formula would divide by zero."""
    return [math.log(errors[n + 1] / errors[n]) / math.log(errors[n] / errors[n - 1])
            for n in range(1, len(errors) - 1)
            if errors[n + 1] > 0 and errors[n] > 0 and errors[n - 1] > 0
            and errors[n] != errors[n - 1]]
# ANCHOR_END: orders


def secant(f, x0, x1, tol, max_steps=50):
    """The secant method: Newton's method with the slope through the last two
    iterates instead of f'. Returns the iterates; stops on a small step."""
    xs = [x0, x1]
    for _ in range(max_steps):
        a, b = xs[-2], xs[-1]
        if a == b:
            raise ZeroDivisionError("two equal iterates: the secant is undefined")
        slope = (f(b) - f(a)) / (b - a)
        if slope == 0:
            raise ZeroDivisionError("the secant is flat")
        xs.append(b - f(b) / slope)
        if abs(xs[-1] - b) <= tol:
            return xs
    raise RuntimeError(f"no convergence after {max_steps} steps")


# ANCHOR: converged
def converged(x_old, x_new, fx, tol_x, tol_f):
    """A combined stopping test: a small step, relative to the size of x,
    and a small residual."""
    small_step = abs(x_new - x_old) <= tol_x * max(1.0, abs(x_new))
    small_residual = abs(fx) <= tol_f
    return small_step and small_residual
# ANCHOR_END: converged


def newton_checked(f, df, x0, tol_x, tol_f, max_steps=50):
    """Lab 1's Newton's method with converged() as its stopping test: it stops
    only on a small step and a small residual together. It fails loudly:
    ZeroDivisionError at a flat tangent, RuntimeError after max_steps steps,
    so a stalled iteration is never reported as a root."""
    x = x0
    for _ in range(max_steps):
        slope = df(x)
        if slope == 0:
            raise ZeroDivisionError(f"f'(x) = 0 at x = {x}: the tangent is flat")
        x_new = x - f(x) / slope
        if converged(x, x_new, f(x_new), tol_x, tol_f):
            return x_new
        x = x_new
    raise RuntimeError(f"no convergence after {max_steps} steps")
