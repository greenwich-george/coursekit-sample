# Steady heat in a square plate, by Jacobi iteration with MPI: the plate's
# columns are shared between the processes, and each sweep starts by swapping
# the edge columns (the halo) with its neighbours.
#   mpiexecjl --project=. -n 4 julia heat_mpi.jl 2000 100    (Linux, macOS)
# Arguments: the grid size n, and the number of sweeps. Prints the time per
# sweep and a checksum, the sum of the interior, which must not depend on the
# number of processes.
using MPI

function main(n, sweeps)
    MPI.Init()
    comm = MPI.COMM_WORLD
    rank, p = MPI.Comm_rank(comm), MPI.Comm_size(comm)

    # ANCHOR: split
    # This process's columns: n split as evenly as possible
    m = div(n, p) + (rank < n % p ? 1 : 0)
    u = zeros(n + 2, m + 2)         # its columns, plus a halo column each side
    u[1, :] .= 100.0                # the top edge
    new = copy(u)
    left = rank > 0 ? rank - 1 : MPI.PROC_NULL      # PROC_NULL: no neighbour,
    right = rank < p - 1 ? rank + 1 : MPI.PROC_NULL # so the halo stays at 0
    # ANCHOR_END: split

    MPI.Barrier(comm)
    start = time()
    # ANCHOR: halo
    for _ in 1:sweeps
        # The halo exchange: my first column to the left, my last to the right
        MPI.Sendrecv!(view(u, :, 2), view(u, :, m + 2), comm; dest=left, source=right)
        MPI.Sendrecv!(view(u, :, m + 1), view(u, :, 1), comm; dest=right, source=left)
        @inbounds for j in 2:m+1, i in 2:n+1
            new[i, j] = 0.25 * (u[i-1, j] + u[i+1, j] + u[i, j-1] + u[i, j+1])
        end
        u, new = new, u
    end
    # ANCHOR_END: halo
    MPI.Barrier(comm)
    elapsed = time() - start

    total = MPI.Reduce(sum(view(u, 2:n+1, 2:m+1)), +, comm; root=0)
    if rank == 0
        println("processes $p, n $n, sweeps $sweeps: ",
                round(1e3 * elapsed / sweeps, digits=3), " ms per sweep, checksum ",
                round(total, digits=6))
    end
    MPI.Finalize()
end

main(parse(Int, ARGS[1]), parse(Int, ARGS[2]))
