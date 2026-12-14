# Tests of heat.jl.  Run them with:  julia --project -t 4 test_heat.jl
using Test
include("heat.jl")
using .Heat

@testset "heat" begin
    @testset "the centre of a plate with one hot edge is at a quarter" begin
        # By symmetry: four plates, each with a different edge hot, add up to
        # a plate held at 100 everywhere, so each centre is at 25.
        u, sweeps = solve(31; tol=1e-8)
        @test u[17, 17] ≈ 25.0 atol = 1e-4
    end
    @testset "the plate is symmetric left to right" begin
        u, _ = solve(20; tol=1e-6)
        @test u ≈ reverse(u, dims=2)
    end
    @testset "threads give the same answer as one" begin
        u1, k1 = solve(40; tol=1e-6)
        u2, k2 = solve(40; tol=1e-6, threaded=true)
        @test k1 == k2
        @test u1 == u2
    end
end
