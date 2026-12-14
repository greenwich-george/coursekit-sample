"""Bisection's steps against tolerance on [1, 2], beside the prediction.

Its output is saved as steps_table.out, which the workbook shows;
scripts/check_outputs.py checks that the two still match."""

import math

from roots import bisect

print("tolerance  steps  log2((b - a)/tol) - 1")
for tol in [1e-2, 1e-4, 1e-6, 1e-8, 1e-10, 1e-12]:
    steps = len(bisect(lambda x: x**2 - 2, 1.0, 2.0, tol)) - 1
    print(f"{tol:9.0e}  {steps:5d}  {math.log2(1.0 / tol) - 1:8.2f}")
