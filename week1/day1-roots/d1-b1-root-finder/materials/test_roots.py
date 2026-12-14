"""Tests of roots.py, on f(x) = x^2 - 2, whose root sqrt(2) we know.

Run them with:  pytest   (in this folder)
"""

import math

import pytest

from roots import bisect, newton


def f(x):
    return x**2 - 2


def df(x):
    return 2 * x


ROOT = math.sqrt(2)


# ANCHOR: test-bisect
def test_bisect_finds_sqrt2():
    midpoints = bisect(f, 1.0, 2.0, 1e-10)
    assert abs(midpoints[-1] - ROOT) <= 1e-10


def test_bisect_takes_the_predicted_steps():
    # |x_n - x*| <= (b - a) / 2^(n+1), so n >= log2((b - a) / tol) - 1
    midpoints = bisect(f, 1.0, 2.0, 1e-6)
    assert len(midpoints) - 1 == math.ceil(math.log2(1.0 / 1e-6) - 1)


def test_bisect_rejects_a_non_bracket():
    with pytest.raises(ValueError):
        bisect(f, 2.0, 3.0, 1e-6)  # f > 0 at both ends
# ANCHOR_END: test-bisect


# ANCHOR: test-newton
def test_newton_finds_sqrt2():
    iterates = newton(f, df, 1.0, 1e-12)
    assert abs(iterates[-1] - ROOT) <= 1e-12
    assert len(iterates) - 1 <= 6  # a handful of steps, not dozens


def test_newton_stops_at_a_flat_tangent():
    with pytest.raises(ZeroDivisionError):
        newton(f, df, 0.0, 1e-12)  # f'(0) = 0


def test_newton_gives_up_on_a_cycle():
    # From x0 = 0, the iterates for x^3 - 2x + 2 are 0, 1, 0, 1, ...
    with pytest.raises(RuntimeError):
        newton(lambda x: x**3 - 2 * x + 2, lambda x: 3 * x**2 - 2, 0.0, 1e-12)
# ANCHOR_END: test-newton


def test_bisect_stops_at_an_exact_midpoint_root():
    assert bisect(lambda x: x - 1.5, 1.0, 2.0, 1e-10) == [1.5]  # the first midpoint is the root


def test_bisect_accepts_a_root_at_an_end():
    assert bisect(lambda x: x - 1.0, 1.0, 2.0, 1e-10) == [1.0]
