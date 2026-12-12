-- Is 300 particles enough, and what would an exact filter (HMM forward pass = occupancy map on
-- the 52-node graph) change? Runs the `belief` and `pomcp` hunters twice on the same seeds:
-- once on the particles, once on an exact filter fed the same observations, same motion model and same 3%
-- random injection. Reports the belief error, the cost per update, and the catch rate.
-- The exact filter drifts with OpponentModel.uniform (0.35 per tick in a room); ParticleFilter has used 0.06 since
-- 2026-12-13, so without a model the two now differ by that too (published numbers: commit c261acc).
--   lune run sim/filter_check
local shim = require("./shim")
local Sim = shim.load("Sim")
local D = shim.load("Difficulty")
local PF = shim.load("ParticleFilter")
local OM = shim.load("OpponentModel")
local graph = Sim.MAPS["mansion-25"].build()
local d = D.night(1)
local SEEDS = 200
local M = #graph.nodes
local INJECT = 1 - (1 - 1 / 300) ^ 9 -- ParticleFilter overwrites 9 of 300 random slots

local orig = table.clone(PF)
local uniform = OM.uniform()
local exactOf = setmetatable({}, { __mode = "k" })
local useExact, pfTime, exTime, tvSum, tvMax, updates = false, 0, 0, 0, 0, 0

local function timed(particle, exact)
	local t0 = os.clock()
	particle()
	local t1 = os.clock()
	exact()
	pfTime += t1 - t0
	exTime += os.clock() - t1
end
local function point(node)
	local b = table.create(M, 0)
	b[node] = 1
	return b
end
function PF.new(g, n, rng, start)
	local f = orig.new(g, n, rng, start)
	exactOf[f] = if start then point(start) else table.create(M, 1 / M)
	return f
end
function PF.reset(f, node)
	orig.reset(f, node)
	exactOf[f] = point(node)
end
function PF.predict(f, model, h)
	timed(function()
		orig.predict(f, model, h)
	end, function()
		local b, out = exactOf[f], table.create(M, 0)
		for u = 1, M do
			if b[u] > 0 then
				out[u] += b[u] * OM.prob(model or uniform, graph, u, u, h)
				for _, v in graph.neighbors[u] do
					out[v] += b[u] * OM.prob(model or uniform, graph, u, v, h)
				end
			end
		end
		exactOf[f] = out
	end)
end
function PF.observeNotSeen(f, nodes, l)
	timed(function()
		orig.observeNotSeen(f, nodes, l)
	end, function()
		for u in nodes do
			exactOf[f][u] *= l or 0.02
		end
	end)
end
function PF.observeNoise(f, node, trust)
	timed(function()
		orig.observeNoise(f, node, trust)
	end, function()
		for u = 1, M do
			local x = graph.dist[node][u]
			exactOf[f][u] *= (1 - trust) + trust * math.exp(-0.5 * x * x)
		end
	end)
end
function PF.resample(f)
	timed(function()
		orig.resample(f)
	end, function()
		local b, total = exactOf[f], 0
		for u = 1, M do
			total += b[u]
		end
		for u = 1, M do
			b[u] = (1 - INJECT) * b[u] / total + INJECT / M
		end
	end)
	local mass, tv = table.create(M, 0), 0
	orig.addBelief(f, mass)
	if useExact then -- the planner samples states: hand it 300 fresh draws from the exact table
		for i = 1, f.n do
			local r, u = f.rng:NextNumber(), 1
			r -= exactOf[f][1]
			while r > 0 and u < M do
				u += 1
				r -= exactOf[f][u]
			end
			f.particles[i] = u
		end
	end
	for u = 1, M do
		tv += math.abs(mass[u] - exactOf[f][u]) / 2
	end
	tvSum += tv
	tvMax = math.max(tvMax, tv)
	updates += 1
end
function PF.addBelief(f, mass)
	if not useExact then
		return orig.addBelief(f, mass)
	end
	for u = 1, M do
		mass[u] += exactOf[f][u]
	end
end

-- Self-check: after one update from a known room the exact belief must sum to 1.
do
	local f = PF.new(graph, 300, shim.Random.new(1), 1)
	PF.predict(f, nil, 1)
	PF.observeNoise(f, 2, 0.7)
	PF.resample(f)
	local s = 0
	for u = 1, M do
		s += exactOf[f][u]
	end
	assert(math.abs(s - 1) < 1e-9, "exact belief does not sum to 1")
	pfTime, exTime, tvSum, tvMax, updates = 0, 0, 0, 0, 0
end

-- Two-sided exact binomial on the nights where the two filters disagree (McNemar).
local function mcnemar(b: number, c: number): number
	local n, k = b + c, math.min(b, c)
	local p, term = 0, 0.5 ^ n
	for i = 0, k do
		p += term
		term *= (n - i) / (i + 1)
	end
	return math.min(1, 2 * p)
end

for _, brain in { "belief", "pomcp" } do
	for _, policy in { "hider", "decoy", "collector" } do
		local caught = { [false] = {}, [true] = {} }
		for _, exact in { false, true } do
			useExact = exact
			for seed = 1, SEEDS do
				caught[exact][seed] = Sim.runEpisode({ graph = graph, seed = seed, brain = brain, players = 2, policy = policy, world = "game",
					wakeTicks = 16, lair = "random", patrolSpeed = d.patrolSpeed, chargeSpeed = d.chargeSpeed, hearing = d.hearing, seconds = 180,
					quota = if policy == "collector" then D.goal(1) else nil }).caught
			end
		end
		local sum, b, c = { [false] = 0, [true] = 0 }, 0, 0
		for seed = 1, SEEDS do
			local p, e = caught[false][seed], caught[true][seed]
			sum[false] += p
			sum[true] += e
			if p > e then b += 1 elseif e > p then c += 1 end
		end
		print(("%-7s %-10s caught: particles %.1f%%  exact %.1f%%  nights better %d/%d  p=%.3f"):format(
			brain, policy, sum[false] / SEEDS * 50, sum[true] / SEEDS * 50, b, c, mcnemar(b, c)))
	end
end
print(("updates %d | total-variation error mean %.4f max %.4f"):format(updates, tvSum / updates, tvMax))
print(("cost per player update: particles %.4f ms, exact %.4f ms"):format(1000 * pfTime / updates, 1000 * exTime / updates))
