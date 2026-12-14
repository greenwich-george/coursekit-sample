"""Solve Hilbert systems Hx = b whose answer is known (x = 1), and compare the
error with the residual and the condition number.

Its output is saved as hilbert.out, which the notes show;
scripts/check_outputs.py checks that the two still match, on any machine. So
the solve is the lecture's own method, Gaussian elimination with partial
pivoting, in plain Python: every operation is one IEEE double operation, in a
fixed order, with no maths library whose rounding varies between machines
(numpy.linalg.solve gave 1e-10 on one machine and 1e-11 on another). The
condition number, printed to two figures, comes from SciPy."""

import math

import numpy as np
from scipy.linalg import hilbert


def solve(A, b):
    """Gaussian elimination with partial pivoting, then back substitution."""
    n = len(b)
    A = [row[:] for row in A]
    b = b[:]
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(A[i][k]))   # the pivot: largest in absolute value
        A[k], A[p], b[k], b[p] = A[p], A[k], b[p], b[k]
        for i in range(k + 1, n):
            m = A[i][k] / A[k][k]
            for j in range(k, n):
                A[i][j] -= m * A[k][j]
            b[i] -= m * b[k]
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (b[i] - sum(A[i][j] * x[j] for j in range(i + 1, n))) / A[i][i]
    return x


def norm(v):
    return math.sqrt(sum(t * t for t in v))


def power(v):
    return f"1e{math.floor(math.log10(v)):+03d}" if v > 0 else "0"


print("  n  condition   error  residual")
for n in (4, 6, 8, 10):
    H = [[1.0 / (i + j + 1) for j in range(n)] for i in range(n)]
    b = [sum(row) for row in H]                          # so that the answer is x = 1
    x = solve(H, b)
    error = norm([t - 1.0 for t in x]) / norm([1.0] * n)
    Hx = [sum(H[i][j] * x[j] for j in range(n)) for i in range(n)]
    residual = norm([Hx[i] - b[i] for i in range(n)]) / norm(b)
    small = "< 1e-15" if residual < 1e-15 else power(residual)
    print(f"{n:3d}  {np.linalg.cond(hilbert(n)):9.1e}  {power(error):>6}  {small:>8}")
