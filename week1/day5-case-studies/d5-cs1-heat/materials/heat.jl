# Steady heat in a square plate, by Jacobi iteration: serial and threaded.
# The plate's top edge is held at `top` degrees, its other edges at 0.
#   julia --project=. -t 4 test_heat.jl       tests it (see the brief)

module Heat

export plate, sweep!, sweep_threaded!, solve

"An n × n grid of interior points, with its boundary: the top edge at `top`."
function plate(n; top=100.0)
    u = zeros(n + 2, n + 2)
    u[1, :] .= top              # row 1 is the top edge
    return u
end

"One Jacobi sweep into `new`: each interior point becomes the mean of its
four neighbours. Returns the largest change."
function sweep!(new, u)
    n = size(u, 1) - 2
    change = 0.0
    @inbounds for j in 2:size(u, 2)-1, i in 2:n+1   # i fastest: column order
        v = 0.25 * (u[i-1, j] + u[i+1, j] + u[i, j-1] + u[i, j+1])
        change = max(change, abs(v - u[i, j]))
        new[i, j] = v
    end
    return change
end

"The same sweep, its columns shared between threads. `changes` holds each
column's largest change."
# ANCHOR: sweep-threaded
function sweep_threaded!(new, u, changes)
    n = size(u, 1) - 2
    Threads.@threads for j in 2:size(u, 2)-1
        c = 0.0
        @inbounds for i in 2:n+1
            v = 0.25 * (u[i-1, j] + u[i+1, j] + u[i, j-1] + u[i, j+1])
            c = max(c, abs(v - u[i, j]))
            new[i, j] = v
        end
        changes[j-1] = c
    end
    return maximum(changes)
end
# ANCHOR_END: sweep-threaded

"Sweep until no point changes by more than `tol`. Returns the grid and the
number of sweeps."
function solve(n; tol=1e-4, max_sweeps=200_000, threaded=false, top=100.0)
    u = plate(n; top)
    new = copy(u)
    changes = zeros(n)
    for k in 1:max_sweeps
        change = threaded ? sweep_threaded!(new, u, changes) : sweep!(new, u)
        u, new = new, u
        change <= tol && return u, k
    end
    error("no convergence after $max_sweeps sweeps")
end

end # module
