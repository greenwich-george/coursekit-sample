# The plate's centre temperature, which symmetry says is 25 degrees.
#   julia centre.jl
# Its output is saved as centre.out, which the brief shows;
# scripts/check_outputs.py checks that the two still match.
include("heat.jl")
using .Heat

for n in (15, 31, 63)
    u, sweeps = solve(n; tol=1e-8)
    c = n ÷ 2 + 2                     # the centre, counting the boundary row
    println("n = ", lpad(n, 2), ": centre ", round(u[c, c], digits=6), " after ", sweeps, " sweeps")
end
