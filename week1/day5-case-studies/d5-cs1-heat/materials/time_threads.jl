# Time the threaded Jacobi sweep:  julia -t 4 time_threads.jl 1000 200
# Arguments: the grid size n, and the number of sweeps.
include("heat.jl")
using .Heat

n, sweeps = parse(Int, ARGS[1]), parse(Int, ARGS[2])
u = plate(n); new = copy(u); changes = zeros(n)
sweep_threaded!(new, u, changes)                # once first, to compile it
start = time()
for _ in 1:sweeps
    sweep_threaded!(new, u, changes)
    global u, new = new, u
end
elapsed = time() - start
println("threads $(Threads.nthreads()), n $n, sweeps $sweeps: ",
        round(1e3 * elapsed / sweeps, digits=3), " ms per sweep")
