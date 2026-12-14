"""Tests of convergence.py.  Run them with:  pytest   (in this folder)"""

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "d1-b1-root-finder" / "materials"))
from roots import bisect, newton  # noqa: E402

from convergence import converged, newton_checked, orders, secant  # noqa: E402

ROOT = math.sqrt(2)


def f(x):
    return x**2 - 2


def errors(xs):
    return [abs(x - ROOT) for x in xs]


def test_newton_converges_with_order_two():
    p = orders(errors(newton(f, lambda x: 2 * x, 1.0, 1e-12)))
    assert p[-1] == pytest.approx(2.0, abs=0.1)


def test_secant_converges_with_the_golden_ratio():
    p = orders(errors(secant(f, 1.0, 2.0, 1e-12)))
    assert p[-2] == pytest.approx((1 + math.sqrt(5)) / 2, abs=0.1)


# ANCHOR: test-double-root
def test_newton_on_a_double_root_is_linear():
    xs = newton(lambda x: (x - 1) ** 2, lambda x: 2 * (x - 1), 2.0, 1e-10)
    p = orders([abs(x - 1) for x in xs])
    assert p[-1] == pytest.approx(1.0, abs=0.05)
# ANCHOR_END: test-double-root


def test_bisection_bound_halves():
    xs = bisect(f, 1.0, 2.0, 1e-8)
    assert len(xs) == 27  # n = 26 halvings: the bound, not the error, halves


def test_converged_needs_both_a_small_step_and_a_small_residual():
    assert converged(1.0, 1.0 + 1e-13, 1e-14, 1e-12, 1e-12)
    assert not converged(1.0, 1.0 + 1e-13, 1e-3, 1e-12, 1e-12)  # stalled, far from a root


def test_orders_on_an_ordinary_sequence():
    assert orders([1e-1, 1e-2, 1e-4, 1e-8]) == pytest.approx([2.0, 2.0])


def test_orders_leaves_out_undefined_estimates():
    assert orders([1.0, 1.0, 0.5]) == []  # stagnation: log(1) = 0 below the line
    assert orders([1e-1, 1e-2, 0.0]) == []  # the root hit exactly
    # a stall shows as an estimate of 0 (log 1 = 0 above the line); the next is undefined
    assert orders([1e-1, 1e-2, 1e-4, 1e-4, 1e-8]) == pytest.approx([2.0, 0.0])


def test_secant_refuses_equal_starting_points():
    with pytest.raises(ZeroDivisionError):
        secant(f, 1.0, 1.0, 1e-12)


def test_newton_checked_finds_sqrt2():
    assert newton_checked(f, lambda x: 2 * x, 1.0, 1e-12, 1e-12) == pytest.approx(ROOT, abs=1e-12)


def test_newton_checked_reports_a_stall_as_a_failure():
    # f has no real root: the iterates wander, and are never reported as one
    with pytest.raises((RuntimeError, ZeroDivisionError)):
        newton_checked(lambda x: x**2 + 1, lambda x: 2 * x, 0.5, 1e-12, 1e-12)
